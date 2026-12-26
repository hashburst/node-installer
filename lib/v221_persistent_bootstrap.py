"""Install and control a version-bound private persistent systemd runtime.

Explicit operator operations only. Never enable boot-time or productive apply.
The retained host acceptance supplies already admitted public runtime inputs.
"""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import stat
import subprocess
import sys
import time
from lib.config_transaction import atomic
from lib.v221_mainnet_observer_lifecycle import HVM_RUNTIME_SHA, HISTORICAL_G7_PINS
from lib.v221_hvm_observer_stage import LEDGER_PINS, PROTOCOL_SHA
from lib.v221_tep_observer_release import BUNDLE, verify_release
from lib.v221_tep_runtime import verify_release as verify_transport, PEER

ROOT=Path(__file__).resolve().parents[1]
ACCEPTED="7151485510e06492767171b893e4440b17e20184"
NAME=re.compile(r"hb-v221-persistent\.[A-Za-z0-9]{8,32}\Z")

def require(ok, message):
    if not ok: raise ValueError(message)

def sha(p):
    require(p.is_file() and not p.is_symlink(),"regular artifact required")
    h=hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""): h.update(chunk)
    return h.hexdigest()

def write(p,obj):
    atomic(p,(json.dumps(obj,sort_keys=True)+"\n").encode())

def load(p):
    require(p.is_file() and not p.is_symlink() and p.stat().st_size<=1024*1024,"unsafe state file")
    return json.loads(p.read_bytes())

def call(*args, timeout=60):
    return subprocess.check_output(args,timeout=timeout,text=True,stderr=subprocess.DEVNULL).strip()

def private_root(p, existing=True):
    p=Path(p)
    require(p.is_absolute() and p.parent==Path("/opt") and NAME.fullmatch(p.name),"dedicated /opt persistent workspace required")
    if existing:
        s=p.lstat()
        require(stat.S_ISDIR(s.st_mode) and s.st_uid==0 and not s.st_mode & 0o077,"root-only workspace required")
    else: require(not p.exists() and not p.is_symlink(),"workspace already exists")
    return p

def copy_file(src,dst,digest=None,mode=0o444):
    src,dst=Path(src),Path(dst)
    actual=sha(src)
    if digest is not None: require(actual==digest,"artifact digest mismatch")
    dst.parent.mkdir(parents=True,exist_ok=True)
    require(not dst.exists() and not dst.is_symlink(),"refuse copy overwrite")
    shutil.copyfile(src,dst); dst.chmod(mode)
    require(sha(dst)==actual,"copy digest mismatch")

def copy_tree(src,dst):
    require(src.is_dir() and not src.is_symlink(),"safe source directory required")
    dst.mkdir(mode=0o755)
    for p in sorted(src.iterdir()):
        d=dst/p.name
        if p.is_dir() and not p.is_symlink(): copy_tree(p,d)
        else: copy_file(p,d,mode=0o555 if p.stat().st_mode & 0o111 else 0o444)

def public_inventory(j):
    inventory=[]
    for base in (j/"app",j/"opt"):
        for p in sorted(base.rglob("*")):
            if p==j/"app/selection.json": continue
            require(not p.is_symlink(),"unexpected runtime symlink")
            mode=stat.S_IMODE(p.stat().st_mode)
            require(not mode & 0o022,"runtime entry not owner-controlled")
            if p.is_file(): inventory.append([str(p.relative_to(j)),mode,sha(p)])
            elif p.is_dir(): inventory.append([str(p.relative_to(j)),mode,None])
            else: raise ValueError("unexpected runtime node")
    return hashlib.sha256(json.dumps(inventory,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def unit_name(root):
    return root.name.replace(".","-")+".service"

def unit_text(root, native=""):
    j=root/"root"
    require(not native or re.fullmatch(r"/opt/hb-v221-native\.[A-Za-z0-9]+/native/extracted/usr/lib/x86_64-linux-gnu",native),
            "unexpected native library path")
    return f"""[Unit]
Description=HashBurst v2.2.1 private persistent runtime (nonproductive)
[Service]
Type=exec
RootDirectory={j}
WorkingDirectory=/app/installer
BindReadOnlyPaths=/usr:/usr
MountAPIVFS=yes
PrivateNetwork=yes
PrivateMounts=yes
PrivateDevices=yes
PrivateTmp=yes
ProtectSystem=strict
ProtectHome=yes
ReadWritePaths=+/work +/var/lib/hashburst-hvm-mainnet-ingress +/etc/hashburst-hvm-mainnet-ingress
NoNewPrivileges=yes
CapabilityBoundingSet=
User=65534
Group=65534
UMask=0077
KillMode=mixed
TimeoutStopSec=150s
Restart=no
TasksMax=256
CPUQuota=200%
MemoryMax=4G
Environment=HOME=/work TMPDIR=/work PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/app/installer:/app/tep/src HB_LIFECYCLE_SANDBOX=1
{f'Environment=LD_LIBRARY_PATH={native}' if native else ''}
ExecStart=/usr/bin/python3 -B -m lib.v221_persistent_runtime
"""

def verify_native_hwloc():
    result=subprocess.run(["/usr/bin/python3","-B","-c",
                           "import ctypes; ctypes.CDLL('libhwloc.so.15')"],
                          capture_output=True,timeout=10)
    require(result.returncode==0,
            "libhwloc.so.15 unavailable; install ABI-compatible libhwloc15 (Debian/Ubuntu) before staging")


def verify_host(*,portable=False):
    import platform
    require(platform.system()=="Linux" and sys.version_info >= (3,10) and platform.machine()=="x86_64",
            "Linux x86_64 and Python >=3.10 required")
    # The observer/Node graph needs Ed25519 and PTY support, not Argon2id.
    subprocess.run(["/usr/bin/python3","-B","-c",
        "import pexpect; from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey; k=Ed25519PrivateKey.generate(); k.public_key().verify(k.sign(b'preflight'),b'preflight')"],
        check=True,timeout=20)
    require(Path("/run/systemd/system").is_dir(),"running systemd required")
    require(Path("/sys/fs/cgroup/cgroup.controllers").is_file(),"cgroup v2 required")
    require("noexec" not in call("findmnt","-no","OPTIONS","-T","/opt").split(","),
            "executable /opt filesystem required")
    for n in ("bin","sbin","lib","lib64"):
        require(Path("/"+n).resolve()==Path("/usr/"+n),"merged /usr required")
    if portable:
        verify_native_hwloc()
        print("V221_PERSISTENT_PORTABLE_HWLOC=PASS",flush=True)
    print("V221_PERSISTENT_HOST_DEPENDENCIES=PASS",flush=True)

def stage(root,retained,evidence,commit,portable=None,installer=None):
    require(re.fullmatch(r"[a-f0-9]{40}",commit) is not None,"exact source SHA required")
    root=private_root(root,False)
    verify_host(portable=portable is not None)
    if portable is not None:
        require(installer is not None and retained is None and evidence is None,"signed portable source is exclusive")
        import tempfile
        from lib.v221_portable_bootstrap import extract, verify_source_tree
        verify_source_tree(installer,commit,ROOT)
        with tempfile.TemporaryDirectory(prefix="hb-v221-public-",dir="/opt") as d:
            old=Path(d)
            extract(portable,installer,commit,old)
            # No retained host directory, previous private machine identity, or Git dependency.
            return stage_jail(root,old,commit,installer)
    require(installer is None and retained is not None and evidence is not None,"retained acceptance input required")
    require(call("git","-C",str(ROOT),"rev-parse","HEAD")==commit and not call("git","-C",str(ROOT),"status","--porcelain","--untracked-files=no"),"source checkout mismatch")
    retained=Path(retained)
    require(retained.parent==Path("/opt") and retained.name.startswith("hb-v221-mainnet.") and retained.resolve()==retained,"retained host jail required")
    ev=json.loads(Path(evidence).read_text().splitlines()[0])
    require(ev["tested_commit"]==ACCEPTED and ev["isolated_host_lifecycle"]=="PASS" and
            ev["automatic_production_apply"] is False and ev["release_authorized"] is False,
            "prior scope-limited acceptance required")
    old=retained/"root"
    require(old.is_dir() and not old.is_symlink(),"retained jail absent")
    return stage_jail(root,old,commit)

def stage_jail(root,old,commit,installer=None):
    # Reserve the exact fresh workspace; retain an auditable partial staging
    # transaction on failure without installing a unit or reusing its contents.
    root=private_root(root,False)
    options=[p for p in (old/"opt").glob("hb-v221-native.*") if (p/"native/extracted").is_dir()]
    require(len(options)<=1,"ambiguous native sidecar")
    if installer is None and not options:
        verify_native_hwloc()
    root.mkdir(mode=0o700)
    receipt=root/"stage-transaction.json"
    write(receipt,{"phase":"STAGING","source_commit":commit})
    try:
        _stage_jail(root,old,commit,installer)
    except Exception as exc:
        write(receipt,{"phase":"HOLD_STAGE_FAILED","source_commit":commit,
                       "failure_class":type(exc).__name__})
        print("V221_PERSISTENT_STAGE=HOLD_STAGE_FAILED",flush=True)
        print("Retained staging evidence: "+str(root),flush=True)
        raise
    write(receipt,{"phase":"STAGED","source_commit":commit})


def _stage_jail(root,old,commit,installer=None):
    # Only public bytes are copied, not the earlier private identity or worker state.
    j=root/"root"; j.mkdir(mode=0o755)
    for p in ("usr","etc","var/lib","app","run","proc","sys","dev","tmp","opt"):
        (j/p).mkdir(mode=0o755,parents=True,exist_ok=True)
    for n in ("bin","sbin","lib","lib64"):
        require(Path("/"+n).resolve()==Path("/usr/"+n),"merged /usr required")
        (j/n).symlink_to("usr/"+n)
    # Minimal local sandbox files, never copy host account databases.
    for n,data in {
      "passwd":"root:x:0:0:root:/root:/usr/sbin/nologin\nnobody:x:65534:65534:observer:/work:/usr/sbin/nologin\n",
      "group":"root:x:0:\nnogroup:x:65534:\n",
      "hosts":"127.0.0.1 localhost\n::1 localhost\n",
      "nsswitch.conf":"hosts: files\npasswd: files\ngroup: files\n",
    }.items():
        (j/"etc"/n).write_text(data); (j/"etc"/n).chmod(0o444)
    for p in ("work","var/lib/hashburst-hvm-mainnet-ingress","etc/hashburst-hvm-mainnet-ingress"):
        d=j/p; d.mkdir(mode=0o700); os.chown(d,65534,65534)
    for n,pin in LEDGER_PINS.items():
        p=j/"var/lib/hashburst-hvm-mainnet-ingress"/n
        copy_file(old/"var/lib/hashburst-hvm-mainnet-ingress"/n,p,pin,0o600); os.chown(p,65534,65534)
    for n in ("checkpoint.public.json","tep-evidence.json","tep-pins.json","tep-evidence-scope","enrollment.zip"):
        copy_file(old/"app"/n,j/"app"/n)
    (j/"app/HB-R4-PRIVATE-ROOT").write_text("hb-r4-observer-jail-v1\n")
    (j/"app/HB-R4-PRIVATE-ROOT").chmod(0o444)
    copy_file(old/"app/protocol.freeze.json",j/"app/protocol.freeze.json",PROTOCOL_SHA)
    copy_file(old/"app/hvm-observer-identity",j/"app/hvm-observer-identity",mode=0o555)
    from lib.v221_portable_bootstrap import allowed
    (j/"app/cache").mkdir(mode=0o755)
    for n in sorted(x for x in allowed() if x.startswith("app/cache/")):
        copy_file(old/n,j/n)
    cache=j/"app/cache"
    verify_release(cache/BUNDLE)
    from lib.v221_tep_observer_release import stage_release
    stage_release(cache/BUNDLE,j/"app/tep")
    (j/"app/installer").mkdir(mode=0o755)
    if installer is not None:
        from lib.v221_portable_bootstrap import extract_installer
        extract_installer(installer,commit,j/"app/installer")
    else:
        # Exact Git source, safe regular-file extraction also on Python 3.10.
        import io, tarfile
        raw=subprocess.check_output(["git","-C",str(ROOT),"archive",commit],timeout=60)
        with tarfile.open(fileobj=io.BytesIO(raw)) as t:
            for m in t:
                pp=Path(m.name)
                require((m.isfile() or m.isdir()) and not pp.is_absolute() and ".." not in pp.parts,"unsafe Git source entry")
                out=j/"app/installer"/pp
                if m.isdir(): out.mkdir(parents=True,exist_ok=True)
                else:
                    out.parent.mkdir(parents=True,exist_ok=True)
                    with out.open("xb") as f: shutil.copyfileobj(t.extractfile(m),f)
                    out.chmod(0o555 if m.mode & 0o111 else 0o444)
    for p in (j/"app/installer").rglob("*"):
        p.chmod(0o555 if p.is_dir() or p.stat().st_mode & 0o111 else 0o444)
    gen=j/"app/generations"; gen.mkdir(mode=0o755)
    transport=verify_transport(cache)[PEER]
    for g in ("one","two","failed"):
        copy_file(old/"app/one/hashburst-mainnet",j/"app"/g/"hashburst-mainnet",HVM_RUNTIME_SHA,0o555)
        subprocess.run([sys.executable,"-B",str(j/"app/installer/bin/hb-v221-prepare"),"--cache",str(cache),"--target",str(gen/g),"--with-observer"],check=True,timeout=180)
        for n in ("hbfiles","aggregator"):
            copy_tree(j/"app/installer"/n,gen/g/n)
        (gen/g/"tep-peer.py").write_bytes(transport)
        for p in (gen/g).rglob("*"):
            require(not p.is_symlink(),"unexpected generation symlink")
            p.chmod(0o555 if p.is_dir() or p.stat().st_mode & 0o111 else 0o444)
        (gen/g).chmod(0o555)
    # Reuse the public, previously verified private hwloc sidecar if needed.
    native=""
    # Cross-host bundles deliberately omit the Ubuntu-24.04-specific sidecar.
    # Require the target's own ABI-compatible library for the portable path.
    if installer is not None:
        verify_native_hwloc()  # recheck immediately before the final inventory
    options=[p for p in (old/"opt").glob("hb-v221-native.*") if (p/"native/extracted").is_dir()]
    require(len(options)<=1,"ambiguous native sidecar")
    if options:
        from lib.v221_hwloc_sidecar import verify_tree
        src=Path(verify_tree(options[0]/"native/extracted"))
        library=(src/"libhwloc.so.15").resolve(strict=True)
        require(library.is_relative_to(options[0].resolve()),"native library escape")
        native="/opt/"+options[0].name+"/native/extracted/usr/lib/x86_64-linux-gnu"
        copy_file(library,j/native.lstrip("/")/"libhwloc.so.15")
    # umask 077 is intentional for the operator workspace, but public paths
    # inside the chroot must be traversable by the unprivileged service.
    for p in (j,j/"etc",j/"var",j/"var/lib",j/"usr",j/"run",j/"proc",j/"sys",j/"dev",j/"tmp"):
        p.chmod(0o755)
    for base in (j/"app",j/"opt"):
        base.chmod(0o755)
        for p in base.rglob("*"):
            if p.is_dir(): p.chmod(0o555)
    unit=unit_text(root,native)
    (root/"unit.service").write_text(unit)
    write(root/"controller.json",{"schema":"hb-v221-persistent-controller-v1","source_commit":commit,
          "source_origin":"SIGNED_RELEASE" if installer is not None else "RETAINED_ACCEPTANCE",
          "unit_sha256":sha(root/"unit.service"),"public_inventory":public_inventory(j),"current":None,"previous":None,"phase":"STAGED",
          "automatic_production_apply":False})
    print("V221_PERSISTENT_GENERATIONS_STAGED=PASS",flush=True)

class Controller:
    def __init__(self,root):
        self.root=private_root(root)
        self.unit=unit_name(root)
        self.unitpath=Path("/etc/systemd/system")/self.unit
        self.journal=self.root/"controller.json"
        self.statusfile=self.root/"root/work/persistent-status.json"
        self.state=load(self.journal)
        require(self.state["automatic_production_apply"] is False and sha(self.root/"unit.service")==self.state["unit_sha256"],"controller binding")
        stage_receipt=self.root/"stage-transaction.json"
        if stage_receipt.exists():
            receipt=load(stage_receipt)
            require(receipt.get("phase")=="STAGED" and receipt.get("source_commit")==self.state["source_commit"],
                    "staging transaction incomplete")
    def record(self,phase,**kw):
        self.state.update(phase=phase,**kw); write(self.journal,self.state)
    def system(self,*args,timeout=180):
        return call("systemctl",*args,timeout=timeout)
    def installed(self):
        require(self.unitpath.is_file() and not self.unitpath.is_symlink() and sha(self.unitpath)==self.state["unit_sha256"],"managed unit binding")
    def install(self):
        require(self.state["phase"]=="STAGED","not staged")
        require(not self.unitpath.exists() and not self.unitpath.is_symlink(),"unit already exists")
        probe=subprocess.run(["systemctl","show",self.unit,"-p","LoadState","--value"],text=True,capture_output=True,timeout=30)
        require(probe.returncode in (0,1) and probe.stdout.strip()=="not-found","unit name already loaded or systemd unavailable")
        with self.unitpath.open("xb") as f: f.write((self.root/"unit.service").read_bytes()); f.flush(); os.fsync(f.fileno())
        self.unitpath.chmod(0o644)
        self.system("daemon-reload")
        self.installed()
        self.record("STOPPED")
    def poll(self,token,generation,timeout=240):
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            active=self.system("show",self.unit,"-p","ActiveState","--value")
            if active=="failed" or active=="inactive": raise RuntimeError("runtime failed before readiness")
            pid=self.system("show",self.unit,"-p","MainPID","--value")
            if self.statusfile.exists():
                s=load(self.statusfile)
                if (s.get("token")==token and s.get("generation")==generation and s.get("phase")=="ACTIVE" and
                    str(s.get("pid"))==pid and active=="active" and s.get("active_roles")==7 and
                    s.get("standby_roles")==["hm1","ai1"] and s.get("automatic_production_apply") is False):
                    return s["identity_digest"]
            time.sleep(1)
        raise RuntimeError("application readiness timeout")
    def start(self,generation,expected=None):
        require(generation in ("one","two","failed"),"invalid generation")
        self.installed()
        require(public_inventory(self.root/"root")==self.state["public_inventory"],"staged runtime inventory changed")
        token=secrets.token_hex(16)
        selection=self.root/"root/app/selection.json"
        write(selection,{"generation":generation,"token":token})
        selection.chmod(0o444)
        self.record("STARTING",candidate=generation,token=token)
        self.system("start",self.unit)
        result=self.poll(token,generation)
        require(expected is None or expected==result,"persistent identity changed")
        return result
    def check_inactive_cgroup(self):
        require(self.system("show",self.unit,"-p","ActiveState","--value")=="inactive","managed unit stop incomplete")
        require(self.system("show",self.unit,"-p","MainPID","--value")=="0","managed process remains")
        require(Path("/sys/fs/cgroup/cgroup.controllers").is_file(),"cgroup v2 inspection required")
        expected="/system.slice/"+self.unit
        actual=self.system("show",self.unit,"-p","ControlGroup","--value")
        require(actual in ("",expected),"unexpected managed cgroup")
        group=Path("/sys/fs/cgroup")/expected.lstrip("/")
        if group.exists():
            for procfile in [group/"cgroup.procs",*group.rglob("*/cgroup.procs")]:
                try:
                    require(not procfile.read_text().strip(),"managed cgroup has live processes")
                except FileNotFoundError:
                    pass

    def stop(self,clean=True):
        self.installed()
        self.system("stop",self.unit)
        if not clean and self.system("show",self.unit,"-p","ActiveState","--value")=="failed":
            self.system("reset-failed",self.unit)
        self.check_inactive_cgroup()
        if clean:
            s=load(self.statusfile)
            require(s.get("phase")=="STOPPED" and s.get("token")==self.state["token"] and
                    s.get("identity_digest")==self.state["identity_digest"],"graceful application stop unverified")
    def switch(self,generation):
        require(self.state["phase"] in ("STOPPED","ACTIVE","ROLLED_BACK"),"interrupted transaction requires review")
        prior=self.state["current"]
        identity=self.state.get("identity_digest")
        active=self.state["phase"] in ("ACTIVE","ROLLED_BACK")
        if active and prior==generation:
            require(self.poll(self.state["token"],generation,timeout=15)==identity,"active identity mismatch")
            return
        if active:
            self.record("STOPPING")
            self.stop()
        try:
            digest=self.start(generation,identity)
            self.record("ACTIVE",current=generation,previous=prior,identity_digest=digest,candidate=None)
        except Exception as primary:
            failure="RUNTIME_"+type(primary).__name__
            if self.statusfile.exists():
                try:
                    status=load(self.statusfile)
                    if status.get("token")==self.state.get("token") and status.get("phase")=="FAILED":
                        failure=status.get("reason") or failure
                except (ValueError,OSError):
                    pass
            self.record("ROLLBACK_INTENT",candidate=generation,failure=failure)
            try:
                self.stop(clean=False)
                if prior is not None and identity is not None:
                    digest=self.start(prior,identity)
                    self.record("ROLLED_BACK",current=prior,identity_digest=digest,candidate=None)
                else:
                    self.record("HOLD_START_FAILED")
            except Exception as cleanup:
                self.record("HOLD_ROLLBACK_FAILED",cleanup_failure="RUNTIME_"+type(cleanup).__name__)
                raise primary from cleanup
            raise

    def recover(self):
        """Review an unsuccessful first start, without overwriting identities."""
        require(self.state["phase"]=="HOLD_START_FAILED" and self.state.get("current") is None
                and self.state.get("previous") is None and self.state.get("identity_digest") is None,
                "only unsuccessful first start can be recovered")
        self.installed()
        require(public_inventory(self.root/"root")==self.state["public_inventory"],"staged runtime inventory changed")
        selection=load(self.root/"root/app/selection.json")
        require(selection.get("generation")==self.state.get("candidate") and
                selection.get("token")==self.state.get("token"),"failed selection binding")
        # No process may be running in this dedicated unit; stop() is not used
        # to terminate an unexpected running service during recovery.
        self.check_inactive_cgroup()
        prior={"candidate":self.state["candidate"],"failure":self.state.get("failure"),
               "reviewed_at":int(time.time())}
        history=self.state.get("recovery_history",[])
        require(isinstance(history,list) and len(history)<32,"recovery history limit; operator review required")
        self.record("STOPPED",candidate=None,recovery_history=history+[prior])
        print("V221_PERSISTENT_FIRST_START_RECOVERY=PASS")

    def halt(self):
        require(self.state["phase"] in ("ACTIVE","ROLLED_BACK"),"no active managed generation")
        self.record("STOPPING")
        self.stop()
        self.record("STOPPED")
    def remove(self):
        require(self.state["phase"]=="STOPPED","stop acceptance required before removing own unit")
        self.installed()
        require(self.system("show",self.unit,"-p","ActiveState","--value")=="inactive","unit active")
        self.unitpath.unlink()
        self.system("daemon-reload")
        self.record("REMOVED")

def snapshot(exclude):
    units=call("systemctl","list-units","--all","--type=service,timer","--no-legend","--plain","--no-pager")
    result={}
    for line in units.splitlines():
        name=line.split()[0]
        if name==exclude or not name.startswith(("hashburst","hb-")): continue
        typ=call("systemctl","show",name,"-p","Type","--value")
        props="Id,Type,ActiveState,SubState,Result,ExecMainStatus,NRestarts,TriggeredBy" if typ=="oneshot" else "Id,ActiveState,SubState,MainPID,InvocationID"
        result[name]=call("systemctl","show",name,"--property="+props)
    return result

def acceptance(c):
    before=snapshot(c.unit)
    c.install()
    c.switch("one")
    ident=c.state["identity_digest"]
    c.halt()
    c.switch("one")
    require(c.state["identity_digest"]==ident,"restart identity")
    c.switch("two")
    require(c.state["identity_digest"]==ident,"generation identity")
    try: c.switch("failed")
    except Exception:
        require(c.state["phase"]=="ROLLED_BACK" and c.state["current"]=="two" and c.state["identity_digest"]==ident and c.state.get("failure")=="WEBAPP_BIND_CONFLICT","failed generation rollback")
    else: raise RuntimeError("occupied WebApp port did not fail")
    c.halt()
    c.remove()
    require(snapshot(c.unit)==before,"pre-existing service continuity changed")
    print("V221_PERSISTENT_PRIVATE_SYSTEMD_START_STOP_RESTART=PASS")
    print("V221_PERSISTENT_GENERATION_ROLLBACK=PASS")
    print("V221_PERSISTENT_IDENTITY_CONTINUITY=PASS")
    print("V221_PREEXISTING_HASHBURST_SYSTEMD_CONTINUITY=PASS")
    print("V221_PERSISTENT_ACTIVE_ROLES=7")
    print("V221_HM1_AI1_PRODUCTION=NOT_AUTHORIZED")
    print("V221_HVM_CONNECTED_MAINNET=NOT_TESTED")
    print("V221_TEP_LIVE_FEDERATION=NOT_TESTED")
    print("V221_FULLNODE_HOST_LIFECYCLE_ACCEPTANCE=HOLD")
    print("PRODUCTION_ACTIVATION=NO")

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--workspace",type=Path,required=True)
    p.add_argument("--operation",choices=("stage","install","start","switch","rollback","stop","remove","status","acceptance","recover"),required=True)
    p.add_argument("--retained",type=Path); p.add_argument("--evidence",type=Path); p.add_argument("--commit")
    p.add_argument("--portable-directory",type=Path); p.add_argument("--release-directory",type=Path)
    p.add_argument("--generation",choices=("one","two"),default="one")
    a=p.parse_args(argv)
    require(os.geteuid()==0,"root operator required")
    if a.operation=="stage":
        require(a.commit and ((a.retained and a.evidence and not a.portable_directory and not a.release_directory)
                    or (a.portable_directory and a.release_directory and not a.retained and not a.evidence)),
                "exact source with retained evidence or official signed portable artifacts required")
        stage(a.workspace,a.retained,a.evidence,a.commit,a.portable_directory,a.release_directory); return
    root=private_root(a.workspace)
    fd=os.open(root/"lock",os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,"w") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        c=Controller(root)
        if a.operation=="recover": c.recover()
        elif a.operation=="acceptance":
            try: acceptance(c)
            except Exception:
                if c.unitpath.exists():
                    c.installed()
                    c.stop(clean=False)
                c.record("HOLD_ACCEPTANCE_FAILED")
                raise
        elif a.operation=="install": c.install()
        elif a.operation in ("start","switch"): c.switch(a.generation)
        elif a.operation=="rollback":
            prior=c.state.get("previous")
            require(prior in ("one","two"),"no verified previous generation")
            c.switch(prior)
        elif a.operation=="stop": c.halt()
        elif a.operation=="remove": c.remove()
        elif a.operation=="status":
            actual=c.system("show",c.unit,"-p","ActiveState","--value") if c.unitpath.exists() else "not-installed"
            print(json.dumps(dict({k:v for k,v in c.state.items() if k!="token"},systemd_active_state=actual),sort_keys=True))
    print("V221_PERSISTENT_OPERATION=PASS")
