"""Portable *public* bootstrap inputs, independently bound to an official Installer.

No export of machine identity, credentials, validator keys, work dirs, or private
journals. An unsigned public-input archive is only a candidate. Its release
signature can be created only after the Installer itself is officially signed.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import tarfile
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from lib import v221_release_signing as release
from lib.v221_hvm_observer_stage import LEDGER_PINS, PROTOCOL_SHA
from lib.v221_mainnet_observer_lifecycle import HVM_RUNTIME_SHA
from lib.v221_tep_observer_release import BUNDLE
from lib.v221_ai1_release import MANIFEST
from lib.v221_node_signature import required_assets
from lib.v221_hm1_release import ASSETS, SIDECARS

ROOT=Path(__file__).resolve().parents[1]
ARCHIVE="HashBurst-v2.2.1-public-bootstrap.tar.gz"
RECEIPT="bootstrap-payload.json"
SIG="bootstrap-payload.sig"
MAX_BYTES=512*1024*1024
PUBLIC_NAMES={
    "app/checkpoint.public.json","app/protocol.freeze.json","app/tep-evidence.json",
    "app/tep-pins.json","app/tep-evidence-scope","app/enrollment.zip",
    "app/hvm-observer-identity","app/one/hashburst-mainnet",
} | {"var/lib/hashburst-hvm-mainnet-ingress/"+n for n in LEDGER_PINS}

def require(condition,message):
    if not condition: raise ValueError(message)

def sha(path):
    path=Path(path)
    require(path.is_file() and not path.is_symlink() and path.stat().st_size<=MAX_BYTES,"unsafe public input")
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""): h.update(chunk)
    return h.hexdigest()

def allowed():
    lock=json.loads((ROOT/"distribution/v221-artifact-lock.json").read_text())
    require(lock["activation_authorized"] is False,"lock policy")
    cache={x["asset"] for x in lock["assets"]} | set(required_assets("v0.2.2")) | set(ASSETS) | set(SIDECARS) | {
        BUNDLE,MANIFEST,"release-payload.json","release-payload.sig","hashburst-release-ed25519-public.pem"}
    require(all(re.fullmatch(r"[A-Za-z0-9._-]+",x) for x in cache),"invalid cache name")
    return PUBLIC_NAMES | {"app/cache/"+n for n in cache}

def canonical(obj):
    return (json.dumps(obj,sort_keys=True,separators=(",",":"))+"\n").encode()

def inventory(archive, target=None, expected=None):
    """Bounded, exact regular-file inventory; no generic tar extraction."""
    expected=set(expected if expected is not None else allowed())
    found={}; total=0
    with tarfile.open(archive, "r:gz") as t:
        for member in t:
            name=member.name
            require(name in expected and name not in found and member.isfile()
                    and not PurePosixPath(name).is_absolute() and ".." not in PurePosixPath(name).parts,
                    "archive input outside exact public allowlist")
            total+=member.size
            require(total<=MAX_BYTES,"public input size limit")
            raw=t.extractfile(member).read(member.size+1)
            require(len(raw)==member.size,"truncated input")
            found[name]=hashlib.sha256(raw).hexdigest()
            if target is not None:
                out=target/name; out.parent.mkdir(parents=True,exist_ok=True)
                with out.open("xb") as f: f.write(raw)
    require(found.keys()==expected,"public archive incomplete")
    return found

def public_pins(files):
    pins={"app/protocol.freeze.json":PROTOCOL_SHA,
          "app/one/hashburst-mainnet":HVM_RUNTIME_SHA,
          "app/enrollment.zip":"9c6ba3434f5a14dee2bb7bdd8e1b6e87f44418a47e03a0437feda147521ccd73",
          **{"var/lib/hashburst-hvm-mainnet-ingress/"+n:v for n,v in LEDGER_PINS.items()}}
    require(all(files.get(k)==v for k,v in pins.items()),"public ledger, runtime or enrollment bytes changed")
    for n in ("tep-evidence.json","tep-pins.json"):
        source=ROOT/"tests/evidence/tep-g7"/("public-evidence.json" if n=="tep-evidence.json" else "pins.json")
        require(files.get("app/"+n)==sha(source),"historical TEP evidence bytes mismatch")

def export_candidate(retained,out):
    old=Path(retained)/"root"
    require(old.resolve()==old and old.is_dir(),"canonical retained public root")
    out=Path(out)
    require(not out.exists() and not out.is_symlink(),"new public export directory required")
    out.mkdir(mode=0o700)
    try:
        # Never recurse through the retained host: select precisely named public files.
        with tarfile.open(out/ARCHIVE,"x:gz") as t:
            total=0
            for name in sorted(allowed()):
                p=old/name
                require(p.resolve()==p and p.is_file() and not p.is_symlink(),"missing/unsafe public input")
                total+=p.stat().st_size
                require(total<=MAX_BYTES,"input size exceeded")
                item=tarfile.TarInfo(name); item.size=p.stat().st_size
                item.mode=0o644; item.uid=item.gid=item.mtime=0
                with p.open("rb") as f: t.addfile(item,f)
        files=inventory(out/ARCHIVE); public_pins(files)
    except Exception:
        (out/ARCHIVE).unlink(missing_ok=True)
        out.rmdir()
        raise
    print("V221_PUBLIC_BOOTSTRAP_UNSIGNED_CANDIDATE=PASS")
    print("V221_PUBLIC_BOOTSTRAP_SIGNATURE=PENDING")

def payload(directory,installer,commit,*,pin=release.PIN):
    # The Installer signature admits only the private technical distribution;
    # independently bound portable bytes cannot authorize live activation.
    signed=release.verify(Path(installer),commit,pin=pin)
    archive=Path(directory)/ARCHIVE
    files=inventory(archive); public_pins(files)
    require(sha(archive)==signed["public_bootstrap_sha256"],"portable bytes differ from signer-admitted candidate")
    return {"schema":"hashburst-v221-portable-bootstrap-v1","source_commit":commit,
            "installer_archive_sha256":signed["assets"][release.ASSETS[0]],
            "public_archive_sha256":sha(archive),"files":files,
            "scope":"PRIVATE_NONPRODUCTIVE_HOST","automatic_production_apply":False,
            "production_activation_authorized":False}

def sign(directory,installer,commit,key,*,pin=release.PIN):
    directory=Path(directory); key=Path(key)
    obj=payload(directory,installer,commit,pin=pin)
    require(key.is_file() and not key.is_symlink() and key.stat().st_uid==os.geteuid()
            and not key.stat().st_mode & 0o077,"owner-only signing key required")
    private=serialization.load_pem_private_key(key.read_bytes(),password=None)
    require(isinstance(private,Ed25519PrivateKey) and release.fingerprint(private.public_key())==pin,"wrong release authority")
    raw=canonical(obj)
    created=[]
    try:
        for n,b in ((RECEIPT,raw),(SIG,private.sign(raw))):
            with (directory/n).open("xb") as f:
                created.append(directory/n); f.write(b); f.flush(); os.fsync(f.fileno())
        verify(directory,installer,commit,pin=pin)
    except Exception:
        for p in created: p.unlink(missing_ok=True)
        raise
    print("V221_PUBLIC_BOOTSTRAP_SIGNATURE=PASS")

def verify(directory,installer,commit,*,pin=release.PIN):
    directory=Path(directory); installer=Path(installer)
    wanted=payload(directory,installer,commit,pin=pin)
    raw=release.content(directory,RECEIPT,128*1024)
    sig=release.content(directory,SIG,64)
    key=serialization.load_pem_public_key(release.content(installer,release.PUBLIC,4096))
    require(isinstance(key,Ed25519PublicKey) and release.fingerprint(key)==pin and len(sig)==64,"wrong bootstrap authority")
    key.verify(sig,raw)
    require(json.loads(raw)==wanted,"public bootstrap contract mismatch")
    return wanted

def extract(directory,installer,commit,target):
    obj=verify(directory,installer,commit)
    found=inventory(Path(directory)/ARCHIVE,target)
    require(found==obj["files"],"public bootstrap changed during extraction")
    return obj

def verify_source_tree(installer,commit,source=ROOT):
    """Check the on-disk executable source against the signed inventory."""
    release.verify(installer,commit)
    expected=json.loads(release.content(installer,"manifest.json"))["files"]
    require(isinstance(expected,dict) and expected,"missing signed Installer inventory")
    for name,meta in expected.items():
        pp=PurePosixPath(name)
        require(not pp.is_absolute() and ".." not in pp.parts and str(pp)==name,"unsafe signed path")
        p=source/name
        require(p.resolve()==p and sha(p)==meta["sha256"],f"source differs from signed release: {name}")
    for directory in ("lib","bin","tests"):
        for p in (source/directory).rglob("*"):
            require(not p.is_symlink() and (p.is_dir() or p.relative_to(source).as_posix() in expected),
                    f"unlisted executable source: {p.relative_to(source).as_posix()}")

def extract_installer(installer,commit,target):
    """Copy exact officially signed archive, not the current Git workspace."""
    installer=Path(installer)
    release.verify(installer,commit)
    manifest=json.loads(release.content(installer,"manifest.json"))
    expected=manifest["files"]
    require(isinstance(expected,dict) and expected,"missing signed Installer inventory")
    found=set(); total=0; prefix="HashBurst-Node-Installer-v2.2.1/"
    with tarfile.open(installer/release.ASSETS[0],"r:gz") as t:
        for m in t:
            require(m.name.startswith(prefix),"wrong Installer archive root")
            name=m.name[len(prefix):]; pp=PurePosixPath(name)
            require(m.isfile() and name in expected and name not in found and not pp.is_absolute() and
                    ".." not in pp.parts and str(pp)==name,"unsafe Installer member")
            total+=m.size
            require(total<=128*1024*1024,"Installer size limit")
            data=t.extractfile(m).read(m.size+1)
            mode=expected[name]["mode"]
            require(len(data)==m.size and hashlib.sha256(data).hexdigest()==expected[name]["sha256"]
                    and mode in ("100644","100755"),"signed Installer bytes mismatch")
            out=target/name; out.parent.mkdir(parents=True,exist_ok=True)
            with out.open("xb") as f: f.write(data)
            out.chmod(0o555 if mode=="100755" else 0o444)
            found.add(name)
    require(found==set(expected),"signed Installer inventory incomplete")

def main():
    os.umask(0o077)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--operation",choices=("export","sign","verify"),required=True)
    p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--retained",type=Path)
    p.add_argument("--installer",type=Path)
    p.add_argument("--commit")
    p.add_argument("--key",type=Path)
    a=p.parse_args()
    if a.operation=="export":
        require(a.retained is not None,"retained source required")
        export_candidate(a.retained,a.directory)
    else:
        require(a.installer and a.commit,"signed Installer and exact commit required")
        if a.operation=="sign":
            require(a.key,"official key required"); sign(a.directory,a.installer,a.commit,a.key)
        else:
            verify(a.directory,a.installer,a.commit); print("V221_PUBLIC_BOOTSTRAP_INDEPENDENT_VERIFICATION=PASS")

if __name__=="__main__": main()
