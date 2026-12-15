"""Durable rollback for one existing private miner configuration.
Does not authorize service changes or modify pool accounts.
"""
import os,json,hashlib,stat,fcntl,tempfile
from pathlib import Path
from contextlib import contextmanager

def digest(data):
    return hashlib.sha256(data).hexdigest()

def atomic(path,data):
    fd,tmp=tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as f:
            f.write(data); f.flush(); os.fsync(f.fileno())
        os.replace(tmp,path)
        d=os.open(path.parent,os.O_DIRECTORY)
        try: os.fsync(d)
        finally: os.close(d)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

class ConfigTransaction:
    def __init__(self,root,target):
        self.root=Path(root).resolve(strict=True)
        self.target=Path(target)
        if not self.target.is_absolute() or self.target.resolve()!=self.target or self.target.parent!=self.root:
            raise ValueError("target must be directly inside private directory")
        if self.root.stat().st_mode & 0o077:
            raise ValueError("private directory required")
        if self.target.name.startswith(".hb-"):
            raise ValueError("reserved name")
        self.journal=self.root/".hb-transaction.json"
        self.backup=self.root/".hb-backup"
    @contextmanager
    def lock(self):
        fd=os.open(self.root/".hb-lock",os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
        with os.fdopen(fd,"r+") as f:
            fcntl.flock(f,fcntl.LOCK_EX)
            yield
    def read(self,path):
        fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
        with os.fdopen(fd,"rb") as f:
            s=os.fstat(f.fileno())
            if not stat.S_ISREG(s.st_mode) or s.st_mode & 0o077 or s.st_size>1048576:
                raise ValueError("private bounded regular file required")
            return f.read(1048577)
    def save(self,state):
        atomic(self.journal,json.dumps(state,sort_keys=True).encode())
    def recover_locked(self):
        if not self.journal.exists(): return False
        state=json.loads(self.read(self.journal))
        if state["target"]!=self.target.name: raise ValueError("transaction target mismatch")
        if state["phase"] in ("committed","restored"): return False
        if state["phase"]!="prepared": raise ValueError("unknown transaction phase")
        old=self.read(self.backup)
        if digest(old)!=state["before"]: raise ValueError("backup digest mismatch")
        current=digest(self.read(self.target))
        if current not in (state["before"],state["after"]): raise ValueError("external configuration change")
        atomic(self.target,old)
        state["phase"]="restored"; self.save(state)
        return True
    def recover(self):
        with self.lock(): return self.recover_locked()
    def apply(self,new,verify,*,expected_before=None):
        if not isinstance(new,bytes) or len(new)>1048576: raise ValueError("invalid configuration")
        with self.lock():
            self.recover_locked()
            old=self.read(self.target)
            if expected_before is not None and digest(old)!=expected_before:
                raise ValueError("configuration changed before transaction")
            atomic(self.backup,old)
            state=dict(target=self.target.name,before=digest(old),after=digest(new),phase="prepared")
            self.save(state)
            try:
                atomic(self.target,new)
                if verify(self.target) is not True: raise RuntimeError("configuration verification failed")
                if digest(self.read(self.target))!=state["after"]: raise RuntimeError("configuration changed")
                state["phase"]="committed"; self.save(state)
            except Exception:
                self.recover_locked()
                raise
            return state
