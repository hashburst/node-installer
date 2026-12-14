"""Stage signed, target-bound mining configuration without changing payout wallets."""
import json,os,tempfile,pathlib,time
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from lib.foundation_enrollment import message

def stage(root, intent, signature, trusted_public, worker, now=None):
    now=int(time.time()) if now is None else now
    Ed25519PublicKey.from_public_bytes(trusted_public).verify(signature,message(intent))
    if set(intent)!={"domain","worker","sequence","expires","pool","algorithm","credential_ref"} or intent["domain"]!="hashburst-mining-config-v1" or intent["worker"]!=worker:
        raise ValueError("intent binding mismatch")
    if type(intent["sequence"]) is not int or intent["sequence"]<1 or type(intent["expires"]) is not int or not now<intent["expires"]<=now+3600:
        raise ValueError("invalid intent lifetime")
    if intent["pool"] not in ("NiceHash","ViaBTC","Nanopool","Zpool") or not all(isinstance(intent[k],str) and intent[k] and len(intent[k])<=128 for k in ("algorithm","credential_ref")):
        raise ValueError("invalid configuration")
    root=pathlib.Path(root)
    if root.is_symlink() or not root.is_dir() or root.stat().st_mode & 0o077:
        raise ValueError("private staging directory required")
    import fcntl
    fd=os.open(root/"lock",os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,"r+") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        target=root/"pending.json"
        if target.is_symlink(): raise ValueError("unsafe staging target")
        if target.exists() and json.loads(target.read_text())["intent"]["sequence"]>=intent["sequence"]:
            raise ValueError("replayed sequence")
        record={"intent":intent,"signature":signature.hex(),"activation_authorized":False}
        fd,tmp=tempfile.mkstemp(dir=root)
        try:
            with os.fdopen(fd,"wb") as out:
                out.write(message(record));out.flush();os.fsync(out.fileno())
            os.replace(tmp,target)
            d=os.open(root,os.O_DIRECTORY)
            try: os.fsync(d)
            finally: os.close(d)
        finally:
            if os.path.exists(tmp): os.unlink(tmp)
        return record
