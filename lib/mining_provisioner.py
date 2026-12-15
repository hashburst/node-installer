"""Explicit, signed mining configuration application with durable sequence consumption.
The local operator supplies a trusted renderer and runtime acknowledgement adapter.
"""
import json,time,os,fcntl
from contextlib import contextmanager
from pathlib import Path
from lib.config_transaction import ConfigTransaction,atomic,digest
from lib.mining_config import stage

@contextmanager
def locked(root,target):
    tx=ConfigTransaction(root,target)
    staging=tx.root/".hb-intents"
    staging.mkdir(mode=0o700,exist_ok=True)
    if staging.is_symlink() or staging.stat().st_mode & 0o077 or staging.stat().st_uid!=os.geteuid():
        raise ValueError("unsafe staging directory")
    fd=os.open(staging/"apply.lock",os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,"r+") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        pending=staging/"runtime-pending"
        if pending.is_symlink(): raise ValueError("unsafe recovery marker")
        yield tx,staging,pending

def clear_pending(pending):
    pending.unlink()
    fd=os.open(pending.parent,os.O_DIRECTORY)
    try: os.fsync(fd)
    finally: os.close(fd)

def recover_locked(tx,pending,reload):
    # Persist recovery obligation before restoring configuration.
    if not pending.exists():
        with tx.lock():
            if not tx.journal.exists(): return False
            state=json.loads(tx.read(tx.journal))
            if state["target"]!=tx.target.name: raise ValueError("transaction target mismatch")
            if state["phase"] in ("committed","restored"): return False
            if state["phase"]!="prepared": raise ValueError("unknown transaction phase")
            atomic(pending,b"recovery-required")
    tx.recover()
    reload()
    clear_pending(pending)
    return True

def recover(root,target,reload):
    """Recover without a fresh AI1 report or signed mining intent."""
    with locked(root,target) as (tx,staging,pending):
        return recover_locked(tx,pending,reload)

def apply(root,target,intent,signature,trusted_public,worker,render,reload,observe,now=None):
    now=int(time.time()) if now is None else now
    with locked(root,target) as (tx,staging,pending):
        if recover_locked(tx,pending,reload):
            raise RuntimeError("interrupted configuration reconciled; fresh authorization required")
        stage(staging,intent,signature,trusted_public,worker,now)
        old_bytes=tx.read(tx.target)
        old=json.loads(old_bytes)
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
            result=tx.apply(json.dumps(new,sort_keys=True).encode(),verify,expected_before=digest(old_bytes))
        except Exception:
            reload()
            clear_pending(pending)
            raise
        clear_pending(pending)
        return result
