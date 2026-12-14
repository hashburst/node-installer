#!/usr/bin/env python3
"""Run mandatory native tests against explicitly pinned local binaries."""
import argparse,hashlib,os,subprocess,sys
from pathlib import Path
def main():
    p=argparse.ArgumentParser()
    for name in ("kubo","bitcoind","bitcoin-cli"):
        p.add_argument("--"+name,required=True)
        p.add_argument("--"+name+"-sha256",required=True)
    a=p.parse_args()
    env=dict(os.environ)
    for name,var in (("kubo","HB_KUBO"),("bitcoind","HB_BITCOIND"),("bitcoin_cli","HB_BITCOIN_CLI")):
        path=Path(getattr(a,name)).resolve(strict=True)
        with path.open("rb") as f: digest=hashlib.file_digest(f,"sha256").hexdigest()
        if digest!=getattr(a,name+"_sha256") or not os.access(path,os.X_OK):
            raise SystemExit("binary verification failed: "+name)
        env[var]=str(path)
    root=Path(__file__).resolve().parent.parent
    env["PYTHONDONTWRITEBYTECODE"]="1"
    for test,marker in (("test_native_kubo.py","NATIVE_KUBO_KEYS_AND_CONTENT=PASS"),("test_native_bitcoin.py","NATIVE_BITCOIN_REGTEST_RECONCILIATION=PASS")):
        result=subprocess.run([sys.executable,"-m","unittest","discover","-s","tests","-p",test],cwd=root,env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=600)
        print(result.stdout,end="")
        if result.returncode or marker not in result.stdout.splitlines():
            raise SystemExit("native acceptance failed: "+test)
    print("NATIVE_ACCEPTANCE=PASS")
if __name__=="__main__":main()
