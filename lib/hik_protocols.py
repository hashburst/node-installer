"""Separate personal protocol key material. No runtime import or wallet activation."""
import json,os,secrets
from cryptography.hazmat.primitives.asymmetric import ec,ed25519
from cryptography.hazmat.primitives.serialization import Encoding,PrivateFormat,PublicFormat,NoEncryption
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from lib.hik import enc,dec,derive

FORMAT="hik-protocol-material-preview-v2"
def generate():
    keys={}
    for role in ("foundation","tep","ipfs","ipns","connect"):
        k=ed25519.Ed25519PrivateKey.generate()
        keys[role]=enc(k.private_bytes(Encoding.Raw,PrivateFormat.Raw,NoEncryption()))
    keys["hvm"]=enc(ec.generate_private_key(ec.SECP256K1()).private_numbers().private_value.to_bytes(32,"big"))
    return {"keys":keys,"worker_id":secrets.token_hex(16),"worker_auth":secrets.token_hex(32)}
def validate(data):
    if set(data)!={"keys","worker_id","worker_auth"} or set(data["keys"]) not in ({"foundation","tep","ipfs","ipns","connect","hvm"},{"foundation","tep","ipfs","ipns","connect","hvm","tep_transport"}):
        raise ValueError("unexpected key scope")
    raw=[dec(v) for v in data["keys"].values()]
    if any(len(v)!=32 for v in raw) or len(set(raw))!=len(raw):
        raise ValueError("invalid or reused key")
    ec.derive_private_key(int.from_bytes(dec(data["keys"]["hvm"]),"big"),ec.SECP256K1())
    if len(bytes.fromhex(data["worker_id"]))!=16 or len(bytes.fromhex(data["worker_auth"]))!=32:
        raise ValueError("invalid worker material")
def seal(data,password):
    validate(data)
    salt,nonce=os.urandom(16),os.urandom(12)
    return {"format":FORMAT,"salt":enc(salt),"nonce":enc(nonce),"ciphertext":enc(AESGCM(derive(password,salt)).encrypt(nonce,json.dumps(data,sort_keys=True).encode(),FORMAT.encode()))}
def unseal(box,password):
    if set(box)!={"format","salt","nonce","ciphertext"} or box["format"]!=FORMAT:
        raise ValueError("invalid format")
    salt,nonce,cipher=map(dec,(box["salt"],box["nonce"],box["ciphertext"]))
    if len(salt)!=16 or len(nonce)!=12 or len(cipher)>65536:
        raise ValueError("invalid envelope")
    data=json.loads(AESGCM(derive(password,salt)).decrypt(nonce,cipher,FORMAT.encode()))
    validate(data)
    return data
