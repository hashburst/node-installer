#!/usr/bin/env python3
"""Headless bilingual local identity proof preview."""
import argparse,base64,getpass,json,os,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from lib import hik_protocols as hik,foundation_enrollment as enrollment
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--language",choices=["it","en"],default="it")
    p.add_argument("--output",required=True)
    p.add_argument("--terms",required=True,type=Path)
    p.add_argument("--database",type=Path)
    p.add_argument("--authority")
    p.add_argument("--issuer-public")
    a=p.parse_args()
    if a.authority:
        if not a.issuer_public or a.database:
            p.error("remote mode requires issuer public pin and no local database")
    elif not a.database:
        p.error("local preview requires database")
    import hashlib
    digest=hashlib.sha256(a.terms.read_bytes()).hexdigest()
    it=a.language=="it"
    print((("Adesione remota: " if it else "Remote acceptance: ") if a.authority else ("Anteprima locale, nessuna adesione effettiva. " if it else "Local preview, no actual enrollment. "))+digest)
    confirmation="ACCEPT" if a.authority else "PREVIEW"
    if input("Type "+confirmation+" to continue: ")!=confirmation:
        return
    password=getpass.getpass("Password: ")
    if password!=getpass.getpass("Repeat password: "):
        raise ValueError("password mismatch")
    identity=hik.generate()
    envelope=hik.seal(identity,password)
    restored=hik.unseal(envelope,password)
    if a.database and a.database.parent.stat().st_mode & 0o077:
        raise ValueError("database directory must be private")
    os.umask(0o077)
    key=Ed25519PrivateKey.from_private_bytes(hik.dec(restored["keys"]["foundation"]))
    public=key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw).hex()
    if a.authority:
        from lib.foundation_remote import enroll_remote
        # Persist recoverable key material before requesting issuance.
        fd=os.open(a.output,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,"w") as f:
            json.dump(envelope,f)
            f.flush()
            os.fsync(f.fileno())
        result=enroll_remote(a.authority,bytes.fromhex(a.issuer_public),key,public,digest,a.language)
        fd=os.open(a.output+".certificate.json",os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,"w") as f:
            json.dump(result,f)
        print(json.dumps(result))
        return
    store=enrollment.ChallengeStore(a.database)
    try:
        c=store.issue(public,digest,a.language)
        result=store.consume(c,key.sign(enrollment.message(c)))
    finally:
        store.close()
    fd=os.open(a.output,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"w") as f:
        json.dump(envelope,f)
    print(json.dumps(result))
if __name__=="__main__":
    main()
