"""SHA-bound local conformance execution, not a production deploy engine."""
import os, re, sqlite3, subprocess, sys
from pathlib import Path

def run(root, database, expected):
    root=Path(root).resolve()
    if not re.fullmatch(r"[0-9a-f]{40}",expected):
        raise ValueError("full commit required")
    def check():
        head=subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()
        dirty=subprocess.check_output(["git","-C",str(root),"status","--porcelain","--untracked-files=all"],text=True)
        if head!=expected or dirty:
            raise ValueError("checkout mismatch or dirty tree")
    check()
    database=Path(database).resolve()
    if database.is_relative_to(root):
        raise ValueError("checkpoint must be outside checkout")
    if database.parent.stat().st_mode & 0o077:
        raise ValueError("private checkpoint directory required")
    os.umask(0o077)
    db=sqlite3.connect(database,timeout=10)
    try:
        db.execute("CREATE TABLE IF NOT EXISTS checks (sha TEXT, stage TEXT, PRIMARY KEY(sha,stage))")
        db.commit()
        stages=[("foundation-tests",[sys.executable,"-m","unittest","discover","-s","tests","-p","test_foundation_*.py"]),("legacy-plan",[sys.executable,"bin/hb-orchestrator.py","plan"])]
        for stage,cmd in stages:
            check()
            with db:
                db.execute("BEGIN IMMEDIATE")
                if db.execute("SELECT 1 FROM checks WHERE sha=? AND stage=?",(expected,stage)).fetchone():
                    continue
                subprocess.run(cmd,cwd=root,check=True,env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"})
                check()
                db.execute("INSERT INTO checks VALUES (?,?)",(expected,stage))
        return {"sha":expected,"local_conformance":True,"production_apply":False}
    finally:
        db.close()
