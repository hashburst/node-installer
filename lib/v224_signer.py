"""Rebuild and sign the reviewed main commit on the designated signing host."""
import argparse
import os
from pathlib import Path
import tempfile

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from lib import v224_release as r
from lib.v221_technical_release import private_read, require

KEY = Path("/etc/hashburst-release/release-ed25519.pem")
REPO = "https://github.com/hashburst/node-installer.git"


def check_main(commit):
    def git(*args):
        return r.git(r.ROOT,*args).decode().strip()
    require(git("rev-parse","HEAD") == git("rev-parse","origin/main") == commit
            and not git("status","--porcelain","--untracked-files=all","--ignored"),
            "clean pinned main checkout required")
    require(git("ls-remote","--refs",REPO,"refs/heads/main","refs/tags/"+r.VERSION)
            == commit + "\trefs/heads/main", "main changed or tag exists")


def attach(directory, approved, key):
    pub = key.public_key()
    require(isinstance(key, Ed25519PrivateKey)
            and r.previous.authority.fingerprint(pub)==r.previous.authority.PIN,
            "wrong signing authority")
    payloads = [(sig, (directory/p).read_bytes()) for p,sig in r.SIGNATURES]
    require(r.sha(payloads[0][1]) == approved, "unapproved payload")
    files = {r.PUBLIC:pub.public_bytes(serialization.Encoding.PEM,
                                      serialization.PublicFormat.SubjectPublicKeyInfo)}
    for sig,raw in payloads:
        files[sig] = key.sign(raw)
        pub.verify(files[sig],raw)
    for name,data in files.items():
        with (directory/name).open("xb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commit",required=True)
    parser.add_argument("--approved-payload-sha256",required=True)
    for name in ("input","observer-zip","personal-dist","tep","candidate","out"):
        parser.add_argument("--"+name,required=True,type=Path)
    opt = parser.parse_args()
    require(os.geteuid()==0, "designated signing host required")
    parent = opt.out.parent
    require(opt.out.is_absolute() and parent.resolve(strict=True)==parent
            and parent.stat().st_uid==0 and parent.stat().st_mode & 0o077==0
            and not os.path.lexists(opt.out), "new output under private directory required")
    check_main(opt.commit)
    with tempfile.TemporaryDirectory(dir=parent) as tmp:
        rebuilt = Path(tmp)/"public"
        args = (opt.commit,opt.input,opt.observer_zip,opt.personal_dist,opt.tep)
        doc = r.build(r.ROOT,rebuilt,*args)
        r._compare(opt.candidate,rebuilt,False)
        require(doc["productive"] is True and doc["production_activation"] is True and
                doc["production_activation_authorized"] is True
                and r.sha((rebuilt/"release-payload.json").read_bytes()) == opt.approved_payload_sha256,
                "reviewed production release required")
        check_main(opt.commit)
        key = serialization.load_pem_private_key(private_read(KEY,16384),password=None)
        attach(rebuilt,opt.approved_payload_sha256,key)
        del key
        r._compare(rebuilt,opt.candidate,True)
        r._trusted_stage(rebuilt,opt.commit,opt.approved_payload_sha256)
        require(not os.path.lexists(opt.out),"output appeared during signing")
        rebuilt.rename(opt.out)
    print("V224_REBUILD=PASS SIGNATURES=2 PUBLIC_FILES=11 PRODUCTION_HOSTS_STARTED=0")


if __name__=="__main__":
    main()
