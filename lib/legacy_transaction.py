"""Inactive legacy configuration migration. Source must be quiesced by operator.
Never executes legacy code, replaces live configuration, or activates services.
Inactive candidate contains credentials; backup is authenticated and encrypted.
"""
import os, stat, json, hashlib, tempfile, shutil, fcntl
from pathlib import Path
from lib.legacy_adapter import FILES, FAMILIES
from lib.config_transaction import atomic
from lib.hik import derive,enc,dec
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

def sync_dir(p):
    fd=os.open(p,os.O_DIRECTORY)
    try: os.fsync(fd)
    finally: os.close(fd)

def inventory(root):
    root=Path(root)
    if root.is_symlink() or not root.is_dir(): raise ValueError("invalid root")
    result={}
    def visit(p):
        s=p.lstat()
        if stat.S_ISDIR(s.st_mode):
            for child in sorted(p.iterdir()): visit(child)
        elif stat.S_ISREG(s.st_mode) and s.st_nlink==1:
            fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
            with os.fdopen(fd,"rb") as f:
                a=os.fstat(f.fileno())
                if not stat.S_ISREG(a.st_mode) or a.st_size>16*1024*1024: raise ValueError("invalid file")
                data=f.read(16*1024*1024+1)
                b=os.fstat(f.fileno())
                if (a.st_size,a.st_mtime_ns,a.st_ino)!=(b.st_size,b.st_mtime_ns,b.st_ino) or len(data)!=a.st_size: raise ValueError("source changed")
            result[str(p.relative_to(root))]=data
            if len(result)>4096 or sum(map(len,result.values()))>128*1024*1024: raise ValueError("snapshot limit")
        else: raise ValueError("unsupported legacy entry")
    for name in FILES:
        p=root
        for part in Path(name).parts:
            p=p/part
            if p.is_symlink(): raise ValueError("symlink")
        if not p.exists(): raise ValueError("required configuration missing")
        visit(p)
    return result

def hashes(files):
    return {k:hashlib.sha256(v).hexdigest() for k,v in sorted(files.items())}

def write_snapshot(root, files):
    root.mkdir(mode=0o700)
    for name,data in files.items():
        p=root/name
        p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
        atomic(p,data)
    for p in sorted(root.rglob("*"),reverse=True):
        if p.is_dir(): sync_dir(p)
    sync_dir(root)

BACKUP_FORMAT=b"hashburst-legacy-backup-v1"
def seal_backup(files,receipt,password):
    salt,nonce=os.urandom(16),os.urandom(12)
    raw=json.dumps({"receipt":receipt,"files":{k:enc(v) for k,v in files.items()}},sort_keys=True).encode()
    return BACKUP_FORMAT+b"\n"+salt+nonce+AESGCM(derive(password,salt)).encrypt(nonce,raw,BACKUP_FORMAT)

def open_backup(path,password):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as f:
        s=os.fstat(f.fileno())
        if not stat.S_ISREG(s.st_mode) or s.st_mode & 0o077 or s.st_uid!=os.geteuid() or s.st_size>192*1024*1024:
            raise ValueError("unsafe encrypted backup")
        raw=f.read(192*1024*1024+1)
    prefix=BACKUP_FORMAT+b"\n"
    if not raw.startswith(prefix) or len(raw)<len(prefix)+44: raise ValueError("invalid backup format")
    raw=raw[len(prefix):]
    data=json.loads(AESGCM(derive(password,raw[:16])).decrypt(raw[16:28],raw[28:],BACKUP_FORMAT))
    files={k:dec(v) for k,v in data["files"].items()}
    for name in files:
        p=Path(name)
        if p.is_absolute() or ".." in p.parts or str(p)!=name or not any(name==x or name.startswith(x+"/") for x in FILES):
            raise ValueError("unsafe backup path")
    receipt=data["receipt"]
    if receipt.get("schema")!="hashburst-inactive-legacy-migration-v1" or receipt.get("activation_authorized") is not False or hashes(files)!=receipt["files"]:
        raise ValueError("backup integrity")
    return files,receipt

def migrate(source, workspace, family, version, verify, *, password):
    """Prepare a private inactive generation; verify callback must not activate it.
    Family/version are operator labels, not authenticated historical provenance.
    Failed/interrupted preparations never replace the source or active generation.
    """
    source=Path(source).absolute(); workspace=Path(workspace).absolute()
    if family not in FAMILIES or not isinstance(version,str) or not version or len(version)>64: raise ValueError("invalid family/version")
    if source.resolve()!=source or workspace.resolve()!=workspace or source==workspace or source in workspace.parents or workspace in source.parents: raise ValueError("unsafe paths")
    if not workspace.is_dir() or workspace.stat().st_mode & 0o077 or workspace.stat().st_uid!=os.geteuid(): raise ValueError("private workspace required")
    fd=os.open(workspace/".migration-lock",os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,"r+") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        files=inventory(source)
        expected=hashes(files)
        stage=Path(tempfile.mkdtemp(prefix="pending-",dir=workspace))
        try:
            receipt=dict(schema="hashburst-inactive-legacy-migration-v1",family=family,version=version,files=expected,activation_authorized=False,verified_family_version=False)
            atomic(stage/"backup.hbenc",seal_backup(files,receipt,password))
            restored,authenticated=open_backup(stage/"backup.hbenc",password)
            if hashes(restored)!=expected or authenticated!=receipt: raise ValueError("backup mismatch")
            write_snapshot(stage/"candidate",files)
            if verify(stage/"candidate") is not True: raise RuntimeError("candidate rejected")
            if hashes(inventory(stage/"candidate"))!=expected or hashes(inventory(source))!=expected: raise ValueError("configuration changed")
            atomic(stage/"receipt.json",json.dumps(receipt,sort_keys=True).encode())
            final=workspace/("generation-"+stage.name.removeprefix("pending-"))
            if final.exists(): raise FileExistsError(final)
            os.rename(stage,final)
            sync_dir(workspace)
            return final
        except BaseException:
            if stage.exists(): shutil.rmtree(stage)
            sync_dir(workspace)
            raise

def restore_inactive(generation, destination, *, password):
    generation=Path(generation).absolute(); destination=Path(destination).absolute()
    if generation.resolve()!=generation or destination.resolve()!=destination or destination.exists(): raise ValueError("unsafe restore")
    for p in (generation,destination.parent):
        if not p.is_dir() or p.stat().st_mode & 0o077 or p.stat().st_uid!=os.geteuid(): raise ValueError("private directory required")
    files,receipt=open_backup(generation/"backup.hbenc",password)
    stage=Path(tempfile.mkdtemp(prefix="restore-",dir=destination.parent))
    try:
        write_snapshot(stage/"data",files)
        if hashes(inventory(stage/"data"))!=receipt["files"]: raise ValueError("restore mismatch")
        if destination.exists(): raise FileExistsError(destination)
        os.rename(stage/"data",destination)
        sync_dir(destination.parent)
    finally: shutil.rmtree(stage)
