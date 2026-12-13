"""Local certificate registry preview; issuer trust is supplied externally."""
import sqlite3, secrets, time
from lib.foundation_enrollment import message

class Registry:
    def __init__(self,path):
        self.db=sqlite3.connect(path)
        self.db.execute("CREATE TABLE IF NOT EXISTS certificates (serial TEXT PRIMARY KEY, payload BLOB NOT NULL, signature BLOB NOT NULL, revoked INTEGER NOT NULL DEFAULT 0)")
        self.db.commit()
    def issue(self,issuer,subject,ttl=86400):
        if len(bytes.fromhex(subject))!=32 or not 0<ttl<=86400:
            raise ValueError("invalid subject or lifetime")
        c=dict(domain="hashburst-certificate-preview-v1",serial=secrets.token_hex(32),subject=subject,expires=int(time.time())+ttl,activation_authorized=False)
        sig=issuer.sign(message(c))
        with self.db:
            self.db.execute("INSERT INTO certificates(serial,payload,signature) VALUES (?,?,?)",(c["serial"],message(c),sig))
        return c,sig
    def verify(self,issuer_public,c,sig):
        issuer_public.verify(sig,message(c))
        row=self.db.execute("SELECT payload,signature,revoked FROM certificates WHERE serial=?",(c["serial"],)).fetchone()
        if row!=(message(c),sig,0) or c["expires"]<=time.time() or c["domain"]!="hashburst-certificate-preview-v1":
            raise ValueError("certificate unavailable")
        return True
    def revoke(self,serial):
        with self.db:
            if self.db.execute("UPDATE certificates SET revoked=1 WHERE serial=?",(serial,)).rowcount!=1:
                raise ValueError("unknown certificate")
    def close(self):
        self.db.close()
