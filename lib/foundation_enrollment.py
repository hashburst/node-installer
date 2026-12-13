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
