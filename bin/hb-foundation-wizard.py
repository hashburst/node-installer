#!/usr/bin/env python3
"""Headless bilingual local identity proof preview."""
import argparse,base64,getpass,json,os,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from lib import hik,foundation_enrollment as enrollment

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--language",choices=["it","en"],default="it")
    p.add_argument("--output",required=True)
    p.add_argument("--terms",required=True,type=Path)
    a=p.parse_args()
    import hashlib
    digest=hashlib.sha256(a.terms.read_bytes()).hexdigest()
    it=a.language=="it"
    print(("Anteprima locale, nessuna adesione effettiva. " if it else "Local preview, no actual enrollment. ")+digest)
    if input("Type PREVIEW to continue: ")!="PREVIEW":
        return
    password=getpass.getpass("Password: ")
    if password!=getpass.getpass("Repeat password: "):
        raise ValueError("password mismatch")
    identity=hik.generate()
    envelope=hik.seal(identity,password)
    restored=hik.unseal(envelope,password)
    c=enrollment.challenge(base64.b64decode(restored["identity_public"]).hex(),digest,a.language)
    result=enrollment.verify(c,hik.sign(restored,enrollment.message(c)),c,set())
    fd=os.open(a.output,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"w") as f:
        json.dump(envelope,f)
    print(json.dumps(result))
if __name__=="__main__":
    main()
