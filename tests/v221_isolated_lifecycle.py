"""Real release components in an unprivileged private loopback sandbox.

This is a technical lifecycle increment, not a mainnet HVM/TEP acceptance.
The local Stratum peer and registry are fixtures; no real pool is contacted.
"""
import argparse
import contextlib
from http.client import HTTPConnection
import json
import os
from pathlib import Path
import secrets
import signal
import shutil
import stat
import socket
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time

from lib import v221_node_acceptance as node, v221_tep_runtime as tep
from lib import v221_webapp_runtime as web
from lib.v221_lifecycle import Lifecycle, Role
from lib.v221_ai1_release import require
from lib.hm1_adapter import NativeRuntime, linux_process_identity, read_config
from tests.hm1_real_runtime_acceptance import pool
from tests.test_foundation_hm1_adapter import fixture
from tests.test_r3_cryptomining_hm1 import Case

ROOT = Path(__file__).resolve().parents[1]


def isolated():
    tep.isolated()
    require(os.environ.get('HB_LIFECYCLE_SANDBOX') == '1', 'use isolated supervisor')
    status = Path('/proc/self/status').read_text()
    require('NoNewPrivs:\t1' in status and 'CapEff:\t0000000000000000' in status,
            'unprivileged no-new-privileges required')
    # The supervisor must mount these read-only or inaccessible, not merely
    # depend on Unix permission bits. Its private /tmp must be writable.
    for path in ('/etc', '/var/lib', '/usr', str(ROOT)):
        require(os.statvfs(path).f_flag & os.ST_RDONLY, 'read-only mount required: '+path)
    for path in ('/run/docker.sock', '/run/systemd/private', '/run/dbus/system_bus_socket'):
        try:
            info = os.stat(path)
            # systemd's inaccessible socket sentinel is itself a socket inode
            # with mode 000. Check access and mode, not inode type alone.
            require(not stat.S_ISSOCK(info.st_mode) or
                    (stat.S_IMODE(info.st_mode) == 0 and not os.access(path, os.W_OK)),
                    'host control socket exposed: '+path)
        except (FileNotFoundError, PermissionError):
            pass


def port():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        return sock.getsockname()[1]


def http(port, path, status=200):
    c = HTTPConnection('127.0.0.1', port, timeout=12)
    try:
        c.request('GET', path)
        r = c.getresponse()
        require(r.status == status, 'unexpected application HTTP status')
        raw = r.read(16 * 1024 * 1024 + 1)
        require(len(raw) <= 16 * 1024 * 1024, 'HTTP size bound')
        return raw
    finally:
        c.close()


def wait_probe(probe, process):
    end = time.monotonic() + 30
    while time.monotonic() < end:
        require(process.poll() is None, 'runtime exited during startup')
        try:
            if probe():
                return
        except OSError:
            pass
        time.sleep(.15)
    raise RuntimeError('application startup timeout')


@contextlib.contextmanager
def process(argv, cwd, env, output=subprocess.DEVNULL):
    child = subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                             stdout=output, stderr=output,
                             start_new_session=True)
    try:
        yield child
    finally:
        if child.poll() is None:
            os.killpg(child.pid, signal.SIGTERM)
            try:
                child.wait(timeout=12)
            except subprocess.TimeoutExpired:
                os.killpg(child.pid, signal.SIGKILL)
                child.wait(timeout=5)
        require(child.poll() is not None, 'process cleanup failed')
        try:
            os.killpg(child.pid, 0)
        except ProcessLookupError:
            pass
        else:
            raise RuntimeError('runtime process group remains')


def run(cache, enrollment_zip, root, *, observers=None):
    isolated()
    root = Path(root)
    if observers is not None:
        # Only the concrete, private HVM/TEP adapter from the joint host
        # acceptance may extend this graph. No evidence marker from a mock.
        from lib.v221_mainnet_observer_lifecycle import JointObservers
        require(type(observers) is JointObservers, 'real joint observers required')
    env = dict(PATH='/usr/sbin:/usr/bin:/sbin:/bin', HOME=str(root), LANG='C.UTF-8',
               PYTHONDONTWRITEBYTECODE='1', TMPDIR=str(root))
    # The privileged launcher may supply a verified APT hwloc library under
    # its transient /run directory. Preserve that path ONLY inside this
    # already isolated service, never in the root launcher or host units.
    native_path = os.environ.get("LD_LIBRARY_PATH", "")
    if native_path:
        native_root = Path(native_path)
        require(native_root.is_dir() and native_root.is_absolute()
                and len(native_root.parts) == 8
                and native_root.parts[1] == "opt"
                and native_root.parts[2].startswith("hb-v221-native.")
                and native_root.parts[3:] ==
                ("native", "extracted", "usr", "lib", "x86_64-linux-gnu"),
                "unexpected native library search path")
        require(os.statvfs(native_path).f_flag & os.ST_RDONLY,
                "native library source is not read-only")
        env["LD_LIBRARY_PATH"] = native_path
    # Three separately prepared immutable generations of the same official
    # release. This is a generation transition, not a new-version upgrade.
    node.verified_package(cache)
    generations = {}
    for name in ('one', 'two', 'failed'):
        target = root/name
        subprocess.run([sys.executable, '-B', str(ROOT/'bin/hb-v221-prepare'),
                        '--cache', str(cache), '--target', str(target)] + (['--with-observer'] if observers else []),
                       check=True, env=env, timeout=90)
        for component in ('hbfiles','aggregator'):
            shutil.copytree(ROOT/component, target/component)
        binary = target/'HashburstMiner/HashburstMiner'
        dependencies = subprocess.run(['/usr/bin/ldd', str(binary)], env=env, text=True,
                                      capture_output=True, timeout=15, check=False)
        if dependencies.returncode:
            # Diagnostic of an official public binary on an ephemeral runner;
            # output is library paths only, never workload/user credentials.
            print('V221_HM1_LDD_EXIT='+str(dependencies.returncode),flush=True)
            print('V221_HM1_LDD_STDOUT='+repr(dependencies.stdout[-4096:]),flush=True)
            print('V221_HM1_LDD_STDERR='+repr(dependencies.stderr[-2048:]),flush=True)
            raise RuntimeError('verified HM1 native runtime ldd failed')
        missing = [line.split()[0] for line in dependencies.stdout.splitlines() if '=> not found' in line]
        require(not missing, 'missing official HM1 native dependencies: '+','.join(missing))
        subprocess.run([str(binary),'--version'], env=env, cwd=target,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True, timeout=15)
        generations[name] = target
    state = root/'state'
    state.mkdir()
    tepstate = state/'tep'
    tepstate.mkdir()
    nodestate = state/'node'
    nodestate.mkdir()
    filesstate = state/'files'
    filesstate.mkdir()
    hmstate = state/'hm1'
    hmstate.mkdir()
    enroll = node.extract_enrollment(Path(enrollment_zip).read_bytes(), state/'enroll')
    pw = secrets.token_hex(32)
    ns, np = node.init_identity(enroll, nodestate, 'node', pw)
    script = root/'peer.py'
    script.write_bytes(tep.verify_release(cache)[tep.PEER])
    # Generate only disposable identity before switching, so continuity is
    # about existing state rather than legitimate initial provisioning.
    with tep._peer(script, tepstate) as tep_id:
        require(bool(tep_id), 'TEP initial identity absent')
    programs = {}
    for g,p in generations.items():
        peer = p/'tep-peer.py'
        peer.write_bytes(script.read_bytes())
        programs[g] = peer
    snapshots = {g: node.tree_snapshot(p) for g,p in generations.items()}
    files_port, agg_port, miner_port = port(), port(), port()
    require(len({files_port, agg_port, miner_port}) == 3, 'ephemeral port collision')
    registry = filesstate/'list.json'
    registry.write_text('[]')
    nodes = root/'storage-nodes.json'
    nodes.write_text(json.dumps({'nodes':[{'name':'isolated-storage', 'url':f'http://127.0.0.1:{files_port}',
                                        'capacity_class':'committable', 'role':'secondary'}]}))
    files_env = dict(env, HB_FILES_STORAGE=str(filesstate/'data'), HB_FILES_META=str(filesstate/'meta'),
                     HB_FILES_LOG=str(root/'files.log'), HB_LIST_JSON_PATH=str(registry),
                     HB_FILES_GRANTS=str(filesstate/'grants.json'), STORAGE_DIR=str(filesstate/'data'),
                     HB_STORAGE_BACKEND='disk', HB_CAPACITY_LIMIT_GB='1', HB_STORAGE_ROLE='secondary',
                     HB_ZFS_DATASET='hb-isolated-nonexistent', NODE_ID='isolated-storage',
                     HB_ADMIN_SECRET=secrets.token_hex(32), HB_FILES_BIND='127.0.0.1',
                     HB_REPL_HOOK_ENABLED='0', HB_IPFS_PRIVATE_API='http://127.0.0.1:1',
                     TEP_PUBKEY='', EXTERNAL_IP='127.0.0.1')

    @contextlib.contextmanager
    def files_role(g):
        cwd = generations[g]/'hbfiles'
        # The preserved v2.2.0 modules have two hardcoded paths.
        # Bind only these configuration constants, not any runtime behavior.
        launch = ('import os; from pathlib import Path; import hb_files; '
                  'hb_files.LOG_FILE=Path(os.environ["HB_FILES_LOG"]); '
                  'hb_files.hb_capacity.GRANTS_FILE=Path(os.environ["HB_FILES_GRANTS"]); hb_files.main()')
        with process([sys.executable, '-B', '-c', launch, '--port', str(files_port)], cwd, files_env) as p:
            def check():
                health = json.loads(http(files_port, '/health'))
                summary = json.loads(http(files_port, '/api/public/storage-summary'))
                http(files_port, '/api/files', 401)
                return (p.poll() is None and health['status']=='ok' and summary['available'] is True
                        and summary['node_id']=='isolated-storage' and summary['role']=='secondary'
                        and summary['capacity_total_gb']==1)
            wait_probe(check,p)
            yield check

    @contextlib.contextmanager
    def aggregator(g):
        cwd = generations[g]/'aggregator'
        with process([sys.executable,'-B',str(cwd/'hb_aggregator_server.py')], cwd,
                     dict(env, HB_STORAGE_NODES=str(nodes), HB_AGGREGATOR_PORT=str(agg_port),
                          HB_AGGREGATOR_TIMEOUT='10')) as p:
            def check():
                data = json.loads(http(agg_port, '/api/network/storage'))
                return (p.poll() is None and data['available'] is False
                        and data['accounting_status']=='primary-unavailable'
                        and data['network']['storage_nodes_online']==1
                        and data['network']['free_sellable_gb'] is None
                        and data['nodes'][0]['node_id']=='isolated-storage')
            wait_probe(check,p)
            yield check

    with files_role('one') as check:
        require(check(), 'HB-Files disposable bootstrap failed')
    # Existing tenant metadata (including its secret) must survive all switches.
    with contextlib.ExitStack() as stack:
        first = stack.enter_context(pool(respond=True))
        second = stack.enter_context(pool(respond=False))
        config,_,_ = fixture(miner_port, secrets.token_hex(24), urls=(first[0],second[0]), algorithm='rx/0')
        config['cpu']['rx'] = [-1]
        config['randomx']['mode'] = 'light'
        config['colors'] = False
        config['log-file'] = str(root/'hm1-private.log')
        case = Case(hmstate, cache, config)
        # Only the disposable fixture database: close its WAL before the
        # strict all-file snapshot, so read-only SQLite access cannot create
        # ephemeral -shm/-wal files. Never migrate a real worker history.
        with contextlib.closing(sqlite3.connect(case.history)) as db:
            require(db.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()[0]==0, "fixture WAL busy")
            require(db.execute("PRAGMA journal_mode=DELETE").fetchone()[0]=="delete", "fixture journal mode")
        expected = node.status(generations['one']/'node/HashBurst-Node-v0.2.2', ns,np,enroll,pw)['node_id']
        @contextlib.contextmanager
        def node_role(g):
            def check():
                r = node.status(generations[g]/'node/HashBurst-Node-v0.2.2', ns,np,enroll,pw)
                return r['node_id']==expected and r['control_plane']['production_apply'] is False
            yield check

        @contextlib.contextmanager
        def tep_role(g):
            with tep._peer(programs[g], tepstate, with_port=True) as (identity,p):
                def check():
                    nonce = secrets.token_bytes(32)
                    proof = tep.request(p,'/challenge',json.dumps({'challenge':nonce.hex()}).encode())
                    return (tep.verify_challenge(tep.request(p,'/health'),proof,nonce)==identity==tep_id
                            and tep.request(p,'/genesis')=={'node_id':identity,'bound':False})
                yield check

        @contextlib.contextmanager
        def hm1_role(g):
            binary = generations[g]/'HashburstMiner/HashburstMiner'
            first[1].clear()
            with (root/'hm1-output.private').open('wb') as out, process([str(binary),'-c',str(case.target)], hmstate, env, out) as p:
                ident = lambda: linux_process_identity(p.pid, binary, case.target)
                native = NativeRuntime(ident, timeout=25)
                native.bind()
                try:
                    require(native.acknowledge(hmstate,case.target)['healthy'], 'HM1 health acknowledgement failed')
                except Exception:
                    raw = (root/'hm1-output.private').read_text(errors='replace')[-65536:].lower()
                    print('HM1_START_DIAGNOSTICS='+json.dumps({'exit_code':p.poll(),
                        'categories':[v for v in ('error while loading shared libraries','permission denied',
                        'failed to initialize','no active pools','randomx','huge pages','new job',
                        'failed to bind','hwloc','config') if v in raw]}),flush=True)
                    raise
                original = ident()
                def check():
                    sample = native.sample(read_config(hmstate,case.target))
                    return (p.poll() is None and ident()==original and sample['healthy'] and sample['accepted']==0
                            and sample['endpoint']==first[0] and first[1].is_set()
                            and not second[1].is_set() and not first[2].is_set() and not second[2].is_set())
                yield check

        @contextlib.contextmanager
        def ai1_role(g):
            def check():
                result = case.plan()
                return (result['activation_authorized'] is False
                        and result['seal']['payload']['report']['mode']=='shadow'
                        and result['intent_fields']['pool']=='ViaBTC'
                        and not (hmstate/'.hb-intents').exists())
            yield check

        @contextlib.contextmanager
        def web_role(g):
            assets = web.load_bundle(cache)
            # Serve only exact bytes of the selected generation.
            webroot = generations[g]/'HashBurst-Blockchain-WebApp-Core/hashburst-webapp-2.0.0'
            for k,v in assets.items():
                relative = k.removeprefix('/web3/') or 'index.html'
                require((webroot/relative).read_bytes()==v,'WebApp generation bytes mismatch')
            # Real bind failure in the candidate with a disposable occupied
            # loopback socket. No other unit or artifact is modified.
            with contextlib.ExitStack() as resources:
                occupied = None
                if g=='failed':
                    occupied = resources.enter_context(socket.socket())
                    occupied.bind(('127.0.0.1', 0))
                    occupied.listen(1)
                server = resources.enter_context(web.preview(assets, occupied.getsockname()[1] if occupied else 0))
                worker = threading.Thread(target=server.serve_forever, daemon=True)
                worker.start()
                try:
                    def check():
                        return worker.is_alive() and all(http(server.server_port,k)==v for k,v in assets.items())
                    yield check
                finally:
                    server.shutdown()
                    worker.join(5)
                    require(not worker.is_alive(), 'WebApp thread did not terminate')

        observer_roles = () if observers is None else observers.roles(generations)
        node_dependencies = tuple(r.name for r in observer_roles)
        roles = [*observer_roles, Role('node',node_dependencies,node_role), Role('tep-testnet',('node',),tep_role),
                 Role('hm1',('node',),hm1_role), Role('ai1-shadow',('hm1',),ai1_role),
                 Role('hb-files',(),files_role), Role('aggregator',('hb-files',),aggregator),
                 Role('webapp',('tep-testnet','aggregator'),web_role)]
        before = node.tree_snapshot(state)
        def state_continuity():
            current = node.tree_snapshot(state)
            if current != before:
                # Paths are generated solely by this isolated synthetic run.
                # Never report contents, hashes, keys, or credentials.
                changed = sorted(k for k in current.keys() | before.keys() if current.get(k)!=before.get(k))
                print("V221_DISPOSABLE_STATE_DIFF="+json.dumps(changed),flush=True)
            return current
        def continuity():
            return (state_continuity(), observers.continuity()) if observers else state_continuity()
        baseline = continuity()
        journal = root/'journal' 
        journal.mkdir(mode=0o700)
        with Lifecycle(journal,roles,continuity).session() as ctl:
            require(ctl.activate('one') and ctl.health(), 'generation one health')
            require(ctl.activate('two') and ctl.health(), 'generation two health')
            try:
                ctl.activate('failed')
            except OSError as err:
                import errno
                require(err.errno==errno.EADDRINUSE, 'unexpected candidate failure')
            else:
                raise RuntimeError('occupied endpoint unexpectedly started')
            require(ctl.current=='two' and ctl.health(), 'prior generation not recovered')
            require(json.loads(ctl.journal.read_text())['state']=='ROLLED_BACK','rollback journal absent')
            require(continuity()==baseline, 'persistent state changed')
        require(continuity()==baseline,'state changed at stop')
        require(all(node.tree_snapshot(p)==snapshots[g] for g,p in generations.items()), 'release generation changed')
        require(not first[2].is_set() and not second[1].is_set(), 'fixture route boundary violated')
    if observers is not None:
        observers.final_check()
        expected = ("hvm-mainnet-observer", "tep-canonical-checkpoint-observer",
                    "node", "tep-testnet", "hm1", "ai1-shadow", "hb-files", "aggregator", "webapp")
        require(tuple(r.name for r in roles) == expected, "complete nine-role graph required")
        print('V221_ISOLATED_NINE_ROLE_LIFECYCLE=PASS')
        print('V221_FULLNODE_ISOLATED_HOST_START_STOP_ROLLBACK=PASS')
        print('V221_HVM_CONNECTED_MAINNET=NOT_TESTED')
        print('V221_TEP_LIVE_FEDERATION=NOT_TESTED')
    else:
        print('V221_ISOLATED_SEVEN_ROLE_LIFECYCLE=PASS')
        print('V221_HVM_SIGNED_MAINNET_LIFECYCLE=HOLD')
        print('V221_CANONICAL_TEP_MAINNET_LIFECYCLE=HOLD')
    print('V221_SAME_RELEASE_GENERATION_CONTINUITY=PASS')
    print('V221_REAL_BIND_FAILURE_ROLLBACK=PASS')
    print('V221_FULLNODE_HOST_LIFECYCLE_ACCEPTANCE=HOLD')
    print('PRODUCTION_ACTIVATION=NO')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache',type=Path,required=True)
    parser.add_argument('--enrollment-zip',type=Path,required=True)
    args = parser.parse_args()
    os.umask(0o077)
    with tempfile.TemporaryDirectory(prefix='hb-r4-life-') as tmp:
        run(args.cache,args.enrollment_zip,Path(tmp))
