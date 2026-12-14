"""Explicit, signed mining configuration application with durable sequence consumption.
The local operator supplies a trusted renderer and runtime acknowledgement adapter.
"""
import json,time
from pathlib import Path
from lib.config_transaction import ConfigTransaction,atomic
from lib.mining_config import stage

def apply(root,target,intent,signature,trusted_public,worker,render,reload,observe,now=None):
    now=int(time.time()) if now is None else now
    tx=ConfigTransaction(root,target)
    # Separate private staging namespace; serialize the entire operation.
    staging=Path(root)/".hb-intents"
    staging.mkdir(mode=0o700,exist_ok=True)
    if staging.is_symlink() or staging.stat().st_mode & 0o077:
        raise ValueError("unsafe staging directory")
    import fcntl,os
    fd=os.open(staging/"apply.lock",os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,"r+") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        pending=staging/"runtime-pending"
        if pending.is_symlink(): raise ValueError("unsafe recovery marker")
        restored=tx.recover()
        if restored or pending.exists():
            reload()
            atomic(pending,b"recovered")
            pending.unlink()
            raise RuntimeError("interrupted configuration restored; fresh authorization required")
        stage(staging,intent,signature,trusted_public,worker,now)
        old=json.loads(tx.read(tx.target))
        new=render(old,intent)
        if not isinstance(new,dict): raise ValueError("renderer must return object")
        def verify(path):
            reload()
            result=observe()
            return (result.get("worker")==worker and result.get("pool")==intent["pool"]
                    and result.get("algorithm")==intent["algorithm"]
                    and result.get("healthy") is True
                    and type(result.get("sampled")) is int
                    and now<=result["sampled"]<=int(time.time())+30)
        atomic(pending,b"pending")
        try:
            result=tx.apply(json.dumps(new,sort_keys=True).encode(),verify)
        except Exception:
            reload()
            pending.unlink()
            raise
        pending.unlink()
        return result
