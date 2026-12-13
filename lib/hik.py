"""Local HIK prototype. No infrastructure keys or network operations."""
import base64
import json
import os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.argon2 import Argon2id
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PrivateFormat, NoEncryption

# Versioned preview; legacy experimental envelopes are not silently reinterpreted.
FORMAT = "hik-argon2id-preview-v1"
def enc(b):
    return base64.b64encode(b).decode("ascii")
def dec(s):
    return base64.b64decode(s, validate=True)
def derive(password, salt):
    if not isinstance(password, str) or len(password) < 12:
        raise ValueError("password must contain at least 12 characters")
    return Argon2id(salt=salt, length=32, iterations=3, lanes=4, memory_cost=65536).derive(password.encode())
def generate():
    key = Ed25519PrivateKey.generate()
    return {"identity_private": enc(key.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())),
            "identity_public": enc(key.public_key().public_bytes(Encoding.Raw, __import__("cryptography.hazmat.primitives.serialization", fromlist=["PublicFormat"]).PublicFormat.Raw))}
def seal(identity, password):
    if set(identity) != {"identity_private", "identity_public"}:
        raise ValueError("only personal identity keys supported")
    salt, nonce = os.urandom(16), os.urandom(12)
    return {"format": FORMAT, "salt": enc(salt), "nonce": enc(nonce),
            "ciphertext": enc(AESGCM(derive(password,salt)).encrypt(nonce,json.dumps(identity).encode(),FORMAT.encode()))}
def unseal(envelope, password):
    if set(envelope) != {"format","salt","nonce","ciphertext"} or envelope["format"] != FORMAT:
        raise ValueError("unsupported envelope")
    salt, nonce, ciphertext = map(dec,(envelope["salt"],envelope["nonce"],envelope["ciphertext"]))
    if len(salt)!=16 or len(nonce)!=12 or len(ciphertext)>65536:
        raise ValueError("invalid envelope")
    identity=json.loads(AESGCM(derive(password,salt)).decrypt(nonce,ciphertext,FORMAT.encode()))
    if set(identity)!={"identity_private","identity_public"}:
        raise ValueError("invalid identity")
    key=Ed25519PrivateKey.from_private_bytes(dec(identity["identity_private"]))
    from cryptography.hazmat.primitives.serialization import PublicFormat
    if key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw)!=dec(identity["identity_public"]):
        raise ValueError("identity mismatch")
    return identity
def sign(identity, challenge):
    return Ed25519PrivateKey.from_private_bytes(dec(identity["identity_private"])).sign(challenge)
