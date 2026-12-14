"""Local enrollment proof verification; no membership issuance authority."""
import json, secrets, time
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

def challenge(public_key, terms_sha256, language):
    if language not in ("it","en") or len(bytes.fromhex(terms_sha256)) != 32:
        raise ValueError("invalid terms")
    if len(bytes.fromhex(public_key)) != 32:
        raise ValueError("invalid public key")
    return dict(domain="hashburst-enrollment-preview-v1", public_key=public_key,
                terms_sha256=terms_sha256, language=language,
                nonce=secrets.token_hex(32), expires=int(time.time())+300)

def message(c):
    return json.dumps(c,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()

def verify(c, signature, expected, consumed):
    if c != expected or c["domain"] != "hashburst-enrollment-preview-v1":
        raise ValueError("challenge mismatch")
    if c["expires"] <= time.time() or c["nonce"] in consumed:
        raise ValueError("expired or replayed")
    Ed25519PublicKey.from_public_bytes(bytes.fromhex(c["public_key"])).verify(signature,message(c))
    consumed.add(c["nonce"])
    return {"proof_verified":True,"membership_issued":False,"activation_authorized":False}

class ChallengeStore:
    """Persistent single-use challenges; database must be in a private directory."""
    def __init__(self, path):
        import sqlite3
        self.db = sqlite3.connect(path, timeout=10)
        self.db.execute("CREATE TABLE IF NOT EXISTS challenges (nonce TEXT PRIMARY KEY, payload BLOB NOT NULL, used INTEGER NOT NULL DEFAULT 0)")
        self.db.commit()
    def issue(self, public_key, terms_sha256, language):
        c = challenge(public_key, terms_sha256, language)
        with self.db:
            self.db.execute("INSERT INTO challenges(nonce,payload) VALUES (?,?)",(c["nonce"],message(c)))
        return c
    def consume(self,c,signature):
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            row=self.db.execute("SELECT payload,used FROM challenges WHERE nonce=?",(c["nonce"],)).fetchone()
            if row is None or row[1]:
                raise ValueError("unknown or consumed challenge")
            result=verify(c,signature,json.loads(row[0]),set())
            self.db.execute("UPDATE challenges SET used=1 WHERE nonce=?",(c["nonce"],))
        return result
    def close(self):
        self.db.close()
