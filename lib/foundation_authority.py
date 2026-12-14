"""Issuer-side atomic enrollment. Trust and approved terms are operator configuration."""
import json, sqlite3, secrets, time
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from lib.foundation_enrollment import ChallengeStore, message, verify

class Authority(ChallengeStore):
    def __init__(self,path,issuer,pinned_public,approved_terms):
        if issuer.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw)!=pinned_public:
            raise ValueError("issuer trust mismatch")
        super().__init__(path)
        self.issuer=issuer
        self.approved_terms=dict(approved_terms)
        self.db.execute("CREATE TABLE IF NOT EXISTS membership (nonce TEXT PRIMARY KEY, serial TEXT UNIQUE, payload BLOB, signature BLOB, acceptance BLOB, revoked INTEGER DEFAULT 0)")
        self.db.commit()
    def issue(self,public_key,terms_sha256,language):
        if self.approved_terms.get(language)!=terms_sha256:
            raise ValueError("unapproved terms")
        return super().issue(public_key,terms_sha256,language)
    def enroll(self,c,signature):
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            row=self.db.execute("SELECT payload,used FROM challenges WHERE nonce=?",(c["nonce"],)).fetchone()
            if row is None or row[1] or self.approved_terms.get(c["language"])!=c["terms_sha256"]:
                raise ValueError("unapproved or consumed challenge")
            verify(c,signature,json.loads(row[0]),set())
            cert=dict(domain="hashburst-foundation-acceptance-v1",serial=secrets.token_hex(32),subject=c["public_key"],terms_sha256=c["terms_sha256"],language=c["language"],nonce=c["nonce"],issued=int(time.time()),activation_authorized=False)
            sig=self.issuer.sign(message(cert))
            self.db.execute("INSERT INTO membership(nonce,serial,payload,signature,acceptance) VALUES (?,?,?,?,?)",(c["nonce"],cert["serial"],message(cert),sig,signature))
            self.db.execute("UPDATE challenges SET used=1 WHERE nonce=?",(c["nonce"],))
        return cert,sig
    def revoke(self,serial):
        with self.db:
            if self.db.execute("UPDATE membership SET revoked=1 WHERE serial=?",(serial,)).rowcount!=1:
                raise ValueError("unknown certificate")
    def check(self,cert,sig):
        self.issuer.public_key().verify(sig,message(cert))
        row=self.db.execute("SELECT payload,signature,revoked FROM membership WHERE serial=?",(cert["serial"],)).fetchone()
        if row!=(message(cert),sig,0):
            raise ValueError("unknown or revoked certificate")
        return True
