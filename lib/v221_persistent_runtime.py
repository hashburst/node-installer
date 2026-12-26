"""Nonproductive persistent host graph. All network access stays in a private jail.

The signed miner and advisor are installed and verified, but are never started
as productive roles without stakeholder configuration. No test fixture is used.
"""
import contextlib
import errno
import hashlib
from http.client import HTTPConnection
import json
import os
from pathlib import Path
import secrets
import signal
import socket
import subprocess
import sys
import threading
import time
from lib import v221_mainnet_observer_lifecycle as obs
from lib import v221_node_acceptance as node
from lib import v221_tep_runtime as tep
from lib import v221_webapp_runtime as web
from lib.v221_ai1_release import require, STEM
from lib.config_transaction import atomic

APP, WORK = Path("/app"), Path("/work")
CACHE = APP / "cache"

def read(path):
    return json.loads(Path(path).read_text())

def write(path, value):
    atomic(Path(path), (json.dumps(value, sort_keys=True)+"\n").encode())

def freeport():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        return sock.getsockname()[1]

class ProbeHTTPError(ValueError):
    def __init__(self,status,expected):
        self.status=status
        super().__init__(f"application HTTP status mismatch: expected {expected}, got {status}")


def http(port,path,code=200,timeout=10):
    c=HTTPConnection("127.0.0.1",port,timeout=timeout)
    try:
        c.request("GET",path)
        r=c.getresponse()
        if r.status!=code: raise ProbeHTTPError(r.status,code)
        b=r.read(16*1024*1024+1)
        require(len(b)<=16*1024*1024,"application response too large")
        return b
    finally:
        c.close()

def files_health(port,diagnostic=False):
    for path, code in (("/health",200),("/api/public/storage-summary",200),("/api/files",401)):
        started=time.monotonic()
        observed={}
        try:
            payload=json.loads(http(port,path,code,timeout=10))
            require(isinstance(payload,dict),"HB Files JSON object required")
            observed["http_status"]=code
            # Only known non-sensitive fields are logged, and unexpected
            # strings are reduced to a boolean rather than echoed.
            if path=="/health":
                capacity=payload.get("capacity") or {}
                storage=payload.get("storage") or {}
                observed.update(status_ok=payload.get("status")=="ok",
                    isolated=payload.get("dependency_mode")=="isolated",
                    local_capacity_available=capacity.get("available") is True,
                    ipfs_disabled=payload.get("ipfs_private") is False,
                    quota_gb=capacity.get("physical_total_gb") if type(capacity.get("physical_total_gb")) in (int,float) else None)
                require(payload.get("status")=="ok" and payload.get("dependency_mode")=="isolated"
                        and payload.get("ipfs_private") is False
                        and payload.get("ipfs_readiness")=="not-configured"
                        and payload.get("tep_discovery")=="not-configured"
                        and capacity.get("available") is True
                        and capacity.get("physical_total_gb")==1
                        and isinstance(storage.get("free_gb"),(int,float))
                        and storage["free_gb"]>=0,"HB Files local health contract")
            elif path=="/api/public/storage-summary":
                observed.update(available=payload.get("available") is True,
                    node_id_matches=payload.get("node_id")=="private-storage",
                    logical_quota=payload.get("capacity_source")=="logical",
                    quota_gb=payload.get("capacity_total_gb") if type(payload.get("capacity_total_gb")) in (int,float) else None,
                    used_gb=payload.get("used_gb") if type(payload.get("used_gb")) in (int,float) else None)
                require(payload.get("available") is True and payload.get("node_id")=="private-storage"
                        and payload.get("role")=="secondary" and payload.get("capacity_source")=="logical"
                        and payload.get("capacity_total_gb")==1
                        and isinstance(payload.get("used_gb"),(int,float))
                        and payload["used_gb"]>=0,"HB Files local quota contract")
            else:
                require(payload.get("error")=="Unauthorized","HB Files authentication contract")
        except (OSError,ValueError,TypeError,AttributeError) as exc:
            if isinstance(exc,ProbeHTTPError): observed["http_status"]=exc.status
            print(json.dumps({"role":"HB_FILES","endpoint":path,"expected_http":code,
                "result":"FAIL","error":type(exc).__name__,"observed":observed,
                "elapsed_ms":round((time.monotonic()-started)*1000)}),flush=True)
            raise
        if diagnostic:
            print(json.dumps({"role":"HB_FILES","endpoint":path,"expected_http":code,
                "result":"PASS","observed":observed,"elapsed_ms":round((time.monotonic()-started)*1000)}),flush=True)
    return True

def hvm():
    if not obs.KEY.exists():
        return obs.HVMObserver(inject_bind_failure=False)
    # Resume an existing real observer, never re-provision its identity.
    obj=obs.HVMObserver.__new__(obs.HVMObserver)
    obj.counter=time.time_ns()
    obj.inject_bind_failure=False
    obj.binaries={g:APP/g/"hashburst-mainnet" for g in ("one","two","failed")}
    for p in obj.binaries.values():
        require(obs.digest(p)==obs.HVM_RUNTIME_SHA,"HVM runtime mismatch")
    for n,pin in obs.LEDGER_PINS.items():
        require(obs.digest(obs.STATE/n)==pin,"public ledger changed")
    require(obs.digest(APP/"protocol.freeze.json")==obs.PROTOCOL_SHA,"protocol mismatch")
    require(obs.KEY.is_file() and not obs.KEY.is_symlink() and obs.KEY.stat().st_mode & 0o777==0o600,
            "private local observer key required")
    obj.config=WORK/"hvm.json"
    cfg=read(obj.config)
    obj.peer=cfg["peer_id"]
    require(cfg==obs.render_hvm_config(read(APP/"checkpoint.public.json"),read(APP/"protocol.freeze.json"),obj.peer),
            "stored observer configuration mismatch")
    obj.pin=obs.native_check(obj.binaries["one"],obj.config,WORK/f"hvm-resume-{time.time_ns()}.log")
    obj.paths=[obs.KEY,obj.config,obs.STATE/"runtime.pin",*[obs.STATE/n for n in obs.LEDGER_PINS],
               obs.STATE/"consensus-votes.jsonl",obs.STATE/"consensus-bft-signatures.jsonl"]
    require(all((obs.STATE/n).stat().st_size==0 for n in ("consensus-votes.jsonl","consensus-bft-signatures.jsonl")),
            "observer consensus activity forbidden")
    obj.before=obs.persistent(obj.paths)
    return obj

def ctl_identity(state):
    state.mkdir(mode=0o700,exist_ok=True)
    enroll=state/"enroll/hb_enroll.py"
    if not enroll.exists():
        enroll=node.extract_enrollment((APP/"enrollment.zip").read_bytes(),state/"enroll")
    pwfile=state/"local-passphrase"
    if not pwfile.exists():
        # This is solely a private machine identity, not a stakeholder enrollment.
        with pwfile.open("x") as f: f.write(secrets.token_hex(32))
        pwfile.chmod(0o600)
        node.init_identity(enroll,state,"node",pwfile.read_text())
    require(pwfile.is_file() and not pwfile.is_symlink() and pwfile.stat().st_mode & 0o777==0o600,
            "local machine identity passphrase permissions")
    return state/"node",state/"node-public.json",enroll,pwfile.read_text()

def serve(generation):
    obs.private_environment()
    require(generation in ("one","two","failed"),"invalid generation")
    base=APP/"generations"/generation
    from lib.v221_tep_observer_release import BUNDLE,validate_staged
    validate_staged(base/BUNDLE,base/"tep-observer")
    state=WORK/"persistent"
    state.mkdir(mode=0o700,exist_ok=True)
    status=WORK/"persistent-status.json"
    token=read(APP/"selection.json")["token"]
    def report(phase, **kw):
        write(status,dict(schema="hb-v221-persistent-runtime-v1",phase=phase,generation=generation,
                          token=token,pid=os.getpid(),automatic_production_apply=False,**kw))
    report("STARTING")
    stop=threading.Event()
    signal.signal(signal.SIGTERM,lambda *_:stop.set())
    signal.signal(signal.SIGINT,lambda *_:stop.set())
    h=hvm()
    pins=read(APP/"tep-pins.json")
    pins=tuple(pins[k] for k in ("evidence_sha256","genesis_id","checkpoint_id"))
    require(pins==obs.HISTORICAL_G7_PINS,"canonical TEP checkpoint pins")
    t=obs.TEPObserver(APP/"tep-evidence.json",pins,state/"tep-observer",WORK,source=base/"tep-observer/src")
    t.count=time.time_ns()
    ns,np,enroll,pw=ctl_identity(state/"node")
    release=base/"node/HashBurst-Node-v0.2.2"
    def node_ok():
        return node.status(release,ns,np,enroll,pw)["control_plane"]["production_apply"] is False
    require(node_ok(),"signed Node control status")
    policy=read(release/"release/production-policy-v0.2.2.json")
    require(policy["automatic_production_apply"] is False,"policy refused")
    # Only signed native executable startup and advisor CLI capability, no mining.
    env=dict(os.environ,PATH="/usr/sbin:/usr/bin:/sbin:/bin",PYTHONDONTWRITEBYTECODE="1")
    for command in ([str(base/"HashburstMiner/HashburstMiner"),"--version"],
                    [sys.executable,"-B",str(base/"mining-accelerator"/STEM/"accelerator.py"),"--help"]):
        subprocess.run(command,env=env,cwd=WORK,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL,timeout=25,check=True)
    filesstate=state/"files"
    filesstate.mkdir(mode=0o700,exist_ok=True)
    cred=filesstate/"admin-secret"
    if not cred.exists(): cred.write_text(secrets.token_hex(32)); cred.chmod(0o600)
    registry=filesstate/"registry.json"
    if not registry.exists(): registry.write_text("[]")
    fp,ap=freeport(),freeport()
    require(fp!=ap,"port collision")
    nodes=WORK/"persistent-storage-nodes.json"
    write(nodes,{"nodes":[{"name":"private-storage","url":f"http://127.0.0.1:{fp}",
                           "capacity_class":"committable","role":"secondary"}]})
    fe=dict(env,HB_FILES_STORAGE=str(filesstate/"data"),HB_FILES_META=str(filesstate/"meta"),
            HB_FILES_LOG=str(WORK/"persistent-files.log"),HB_LIST_JSON_PATH=str(registry),
            HB_FILES_GRANTS=str(filesstate/"grants.json"),STORAGE_DIR=str(filesstate/"data"),
            HB_STORAGE_BACKEND="disk",HB_CAPACITY_LIMIT_GB="1",HB_STORAGE_ROLE="secondary",
            HB_FILES_DEPENDENCY_MODE="isolated",
            HB_ZFS_DATASET="hb-private-nonexistent",NODE_ID="private-storage",
            HB_ADMIN_SECRET=cred.read_text(),HB_FILES_BIND="127.0.0.1",HB_REPL_HOOK_ENABLED="0",
            HB_IPFS_PRIVATE_API="http://127.0.0.1:1",TEP_PUBKEY="",EXTERNAL_IP="127.0.0.1")
    # Actual legacy transport protocol, in the same private namespace.
    transport=base/"tep-peer.py"
    require(transport.read_bytes()==tep.verify_release(CACHE)[tep.PEER],"transport source binding")
    transportstate=state/"transport"
    transportstate.mkdir(mode=0o700,exist_ok=True)
    assets=web.load_bundle(CACHE)
    webroot=base/"HashBurst-Blockchain-WebApp-Core/hashburst-webapp-2.0.0"
    for k,v in assets.items():
        require((webroot/(k.removeprefix("/web3/") or "index.html")).read_bytes()==v,"WebApp bytes mismatch")
    identity_paths=[state/"transport/testnet-ed25519.key",obs.KEY,obs.STATE/"runtime.pin",*[obs.STATE/n for n in obs.LEDGER_PINS],
                    np,ns/"private-key.pem",state/"node/local-passphrase",
                    t.state/"accepted-checkpoint.json",cred]
    def continuity():
        return hashlib.sha256(json.dumps({str(p):obs.digest(p) for p in identity_paths},sort_keys=True).encode()).hexdigest()
    with contextlib.ExitStack() as stack:
        hp=stack.enter_context(h.role(generation))
        tp=stack.enter_context(t.role(generation))
        # TEP transport is managed independently of canonical observer.
        tid,port=stack.enter_context(tep._peer(transport,transportstate,with_port=True))
        def transport_ok():
            nonce=secrets.token_bytes(32)
            return tep.verify_challenge(tep.request(port,"/health"),
                tep.request(port,"/challenge",json.dumps({"challenge":nonce.hex()}).encode()),nonce)==tid
        launch=('import os; from pathlib import Path; import hb_files; '
                'hb_files.LOG_FILE=Path(os.environ["HB_FILES_LOG"]); '
                'hb_files.hb_capacity.GRANTS_FILE=Path(os.environ["HB_FILES_GRANTS"]); hb_files.main()')
        fe["PYTHONPATH"]=str(base/"hbfiles")
        f=stack.enter_context(obs.process([sys.executable,"-B","-c",launch,"--port",str(fp)],
                                         WORK/f"files-{time.time_ns()}.log",env=fe))
        files_ready=False
        def files_ok():
            nonlocal files_ready
            ready=f.poll() is None and files_health(fp,diagnostic=not files_ready)
            files_ready=ready
            return ready
        try:
            obs.wait_health(files_ok,f,label="HB_FILES")
        except Exception:
            report("FAILED",reason="HB_FILES_HEALTH")
            raise
        a=stack.enter_context(obs.process([sys.executable,"-B",str(base/"aggregator/hb_aggregator_server.py")],
                            WORK/f"aggregator-{time.time_ns()}.log",env=dict(env,HB_STORAGE_NODES=str(nodes),
                            HB_AGGREGATOR_PORT=str(ap),HB_AGGREGATOR_TIMEOUT="10")))
        def agg_ok():
            r=json.loads(http(ap,"/api/network/storage",timeout=15))
            return a.poll() is None and r["accounting_status"]=="primary-unavailable" and r["network"]["storage_nodes_online"]==1
        try:
            obs.wait_health(agg_ok,a,label="AGGREGATOR")
        except Exception:
            report("FAILED",reason="AGGREGATOR_HEALTH")
            raise
        # Deliberate last-role failure only in the explicitly designated isolated acceptance generation.
        occupied=None
        if generation=="failed":
            occupied=stack.enter_context(socket.socket())
            occupied.bind(("127.0.0.1",0)); occupied.listen(1)
        try:
            server=stack.enter_context(web.preview(assets,occupied.getsockname()[1] if occupied else 0))
        except OSError as exc:
            if generation=="failed" and exc.errno==errno.EADDRINUSE:
                report("FAILED",reason="WEBAPP_BIND_CONFLICT")
            raise
        worker=threading.Thread(target=server.serve_forever,daemon=True); worker.start()
        def shutdown():
            server.shutdown(); worker.join(10)
            require(not worker.is_alive(),"WebApp shutdown incomplete")
        stack.callback(shutdown)
        def health():
            return all(fn() for fn in (hp,tp,node_ok,transport_ok,files_ok,agg_ok)) and worker.is_alive() and all(http(server.server_port,k)==v for k,v in assets.items())
        require(health(),"persistent graph health")
        initial=continuity()
        report("ACTIVE",identity_digest=initial,active_roles=7,standby_roles=["hm1","ai1"])
        while not stop.wait(10):
            require(health() and continuity()==initial,"persistent graph health or identity changed")
            report("ACTIVE",identity_digest=initial,active_roles=7,standby_roles=["hm1","ai1"])
    require(continuity()==initial and h.continuity()==h.before,"persistent identity changed on stop")
    report("STOPPED",identity_digest=initial,active_roles=0,standby_roles=["hm1","ai1"])

if __name__=="__main__":
    os.umask(0o077)
    selection=read(APP/"selection.json")
    try:
        serve(selection["generation"])
    except Exception as exc:
        status=WORK/"persistent-status.json"
        existing=read(status) if status.exists() else {}
        if existing.get("token")!=selection["token"] or existing.get("phase")!="FAILED":
            write(status,dict(schema="hb-v221-persistent-runtime-v1",phase="FAILED",
                generation=selection["generation"],token=selection["token"],pid=os.getpid(),
                automatic_production_apply=False,reason="RUNTIME_"+type(exc).__name__))
        raise
