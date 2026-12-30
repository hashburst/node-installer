"""Non-activating Linux host probes. The existing transport and native services stay up."""
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import subprocess
import tarfile
import tempfile
import zipfile

TEP_COMMIT = 'e6dfbc5be1360d61cb42ad800989928b1afe315e'
TEP_TEST_SHA = 'c3e399ebad41630906a9b6ad7d134a1ff03248e7d12761bd7700cb8bfc1631c1'
HM1_SHA = 'a4815e3bb2baf65c24e5d14bd9ee43ddc8c292c055e34408a55436561036198b'
# Ubuntu Jammy amd64 libhwloc15 2.7.0-2ubuntu1. Additional builds require separate review.
LIB_SHA = '2efe6e32d0d3454b2bce0d3b8cd437f48691475717be4b431f96bcc2d4d9bc54'
LOCK_SHA = '0d4523bdd39eae16054c5b14dc73663e7fd0a387424528cec5e4a10c8e00740c'
TEP_MAIN = b'''"""Private-network conformance on the target host. Synthetic inputs only."""
import sys,os,unittest,io,json
from pathlib import Path
if os.geteuid()==0 or {line.split(':',1)[0].strip() for line in Path('/proc/net/dev').read_text().splitlines()[2:]}!={'lo'}:
    raise SystemExit(75)
sys.path[:0]=[sys.argv[0]+'/src',sys.argv[0]+'/tests']
import test_ledger_discovery as directory
import test_ledger_discovery_broker as broker
suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromTestCase(t)
                         for t in (directory.TestDirectory,broker.TestRelay))
r=unittest.TextTestRunner(stream=io.StringIO()).run(suite)
print(json.dumps(dict(tests=r.testsRun,failures=len(r.failures),errors=len(r.errors),
          skipped=len(r.skipped),isolated=True,scope='synthetic')))
'''


def require(ok, code):
    if not ok:
        raise ValueError(code)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_regular(path, limit):
    path = Path(path)
    require(path.is_absolute() and path.resolve() == path, 'INDIRECT_INPUT')
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), 'rb') as f:
        st = os.fstat(f.fileno())
        require(stat.S_ISREG(st.st_mode) and 0 < st.st_size <= limit, 'INPUT_SIZE')
        data = f.read(st.st_size + 1)
        require(len(data) == st.st_size, 'INPUT_CHANGED')
        return data


def build_tep_test(source):
    """Build the deterministic probe from an external TEP checkout, without importing it."""
    source = Path(source).absolute()
    base = source / 'src/hashburst_tep'
    names = {str(p.relative_to(source)) for p in base.rglob('*.py')
             if p.name not in ('orchestrator.py', 'supply_chain.py', 'testnet.py')}
    names.update(('tests/test_mainnet_live.py', 'tests/test_ledger_discovery.py',
                  'tests/test_ledger_discovery_broker.py'))
    require(len(names) == 43, 'TEP_SOURCE_INVENTORY')
    output = io.BytesIO()
    with zipfile.ZipFile(output, 'w') as archive:
        for name in sorted(names | {'__main__.py'}):
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.external_attr = 0o100644 << 16
            data = TEP_MAIN if name == '__main__.py' else read_regular(source / name, 262144)
            archive.writestr(info, data)
    result = output.getvalue()
    require(digest(result) == TEP_TEST_SHA, 'TEP_TEST_PIN')
    return result


def verified_hm1(cache, lock_path):
    """Consume only the independently signed Linux software for a version check."""
    from lib import v221_hm1_release as official
    raw = read_regular(lock_path, 65536)
    require(digest(raw) == LOCK_SHA, 'COMPONENT_LOCK')
    entry, = [x for x in json.loads(raw)['assets'] if x['asset'] == official.ARCHIVE]
    source = Path(cache).absolute()
    with tempfile.TemporaryDirectory() as d:
        local = Path(d)
        for name in official.ASSETS | official.SIDECARS:
            (local / name).write_bytes(read_regular(source / name, 32 * 1024**2))
        official.verify(local, entry)
        with tarfile.open(local / official.ARCHIVE, 'r:gz') as archive:
            image = archive.extractfile('HashburstMiner').read()
    require(digest(image) == HM1_SHA, 'HM1_IMAGE')
    return image


def _write(base, name, data, mode):
    path = base / name
    with path.open('xb') as f:
        f.write(data)
    path.chmod(mode)
    require(read_regular(path, len(data)) == data, 'READBACK')
    return path


def _isolated(argv):
    """All tests run without privilege inside a disposable loopback-only namespace."""
    opts = ('DynamicUser=yes', 'PrivateNetwork=yes', 'PrivateTmp=yes', 'NoNewPrivileges=yes',
            'ProtectHome=yes', 'ProtectSystem=strict', 'PrivateDevices=yes',
            'ProtectKernelTunables=yes', 'ProtectKernelModules=yes', 'ProtectControlGroups=yes',
            'RestrictNamespaces=yes', 'RestrictSUIDSGID=yes', 'CapabilityBoundingSet=',
            'RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6', 'RuntimeMaxSec=55s',
            'TasksMax=80', 'MemoryMax=512M', 'CPUQuota=100%', 'UMask=0077', 'WorkingDirectory=/')
    cmd = ['/usr/bin/systemd-run', '--quiet', '--wait', '--collect', '--pipe',
           '--no-ask-password', '--service-type=exec']
    cmd.extend('--property=' + setting for setting in opts)
    result = subprocess.run(cmd + argv, stdin=subprocess.DEVNULL, capture_output=True,
                            timeout=80, env={'PATH':'/usr/bin:/bin', 'LC_ALL':'C'})
    if result.returncode:
        # Never include arbitrary process output or host paths in the report.
        err = result.stderr
        if b'cryptography' in err and b'ModuleNotFoundError' in err:
            raise ValueError('PYTHON_CRYPTOGRAPHY_REQUIRED')
        if b'GLIBC_' in err or b'error while loading shared libraries' in err:
            raise ValueError('ABI_MISMATCH')
        if b'Permission denied' in err:
            raise ValueError('EXECUTION_DENIED')
        raise ValueError('PRIVATE_UNIT_FAILED_' + str(result.returncode))
    return result.stdout


def probe(kind, image, library=None):
    if kind == 'tep':
        require(library is None and digest(image) == TEP_TEST_SHA, 'TEP_TEST_PIN')
    elif kind == 'hm1':
        require(digest(image) == HM1_SHA, 'HM1_IMAGE')
        require(library is not None and digest(library) == LIB_SHA, 'UNREVIEWED_HWLOC')
    else:
        raise ValueError('UNKNOWN_PROBE')
    root = Path('/run' if kind == 'tep' else '/opt')
    require(os.geteuid() == 0 and root.resolve() == root and root.stat().st_uid == 0
            and not root.stat().st_mode & 0o022, 'ROOT_REQUIRED')
    with tempfile.TemporaryDirectory(dir=root, prefix='hb-v223-check-') as name:
        base = Path(name)
        if kind == 'tep':
            app = _write(base, 'probe.pyz', image, 0o444)
            base.chmod(0o711)
            raw = _isolated(['/usr/bin/python3', '-I', '-B', str(app)])
            data = json.loads(raw)
            require(data == dict(tests=15, failures=0, errors=0, skipped=0, isolated=True,
                                 scope='synthetic'), 'TEP_ISOLATED_TESTS')
            result = dict(tep_commit=TEP_COMMIT, tests=15, mode='SYNTHETIC_TEP',
                          live_federation_verified=False)
        else:
            app = _write(base, 'HashburstMiner', image, 0o555)
            lib = _write(base, 'libhwloc.so.15', library, 0o444)
            base.chmod(0o711)
            loader = ['/lib64/ld-linux-x86-64.so.2', '--library-path', str(base)]
            linked = _isolated(loader + ['--list', str(app)])
            require(b'libhwloc.so.15 => ' + os.fsencode(lib) + b' ' in linked and
                    b'not found' not in linked, 'WRONG_LIBRARY_RESOLUTION')
            _isolated(loader + [str(app), '--version'])
            result = dict(mode='SIGNED_HM1_VERSION', native_sha256=LIB_SHA, executable_sha256=HM1_SHA,
                          loader='PRIVATE_HWLOC', version_exit=0, mining_started=False)
    require(not os.path.lexists(name), 'PROBE_CLEANUP')
    return dict(result, cleaned=True, production_activation=False)
