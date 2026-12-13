"""Native libp2p Ed25519 key encoding for personal IPFS/IPNS keys.
Never replaces the Kubo daemon identity or private swarm key.
"""
import base64
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
from lib.hik import dec
from lib.hik_protocols import validate

def base58(raw):
    alphabet="123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
    n=int.from_bytes(raw,"big")
    out=""
    while n:
        n,r=divmod(n,58)
        out=alphabet[r]+out
    return "1"*(len(raw)-len(raw.lstrip(b"\x00")))+out

def personal_key(data,role):
    validate(data)
    if role not in ("ipfs","ipns"):
        raise ValueError("unsupported personal key role")
    seed=dec(data["keys"][role])
    public=Ed25519PrivateKey.from_private_bytes(seed).public_key().public_bytes(Encoding.Raw,PublicFormat.Raw)
    # libp2p protobuf: Type=Ed25519 (1), Data=seed || public.
    private=b"\x08\x01\x12\x40"+seed+public
    public_proto=b"\x08\x01\x12\x20"+public
    # Identity multihash of the inline public key.
    peer=base58(b"\x00\x24"+public_proto)
    return private,peer

def public_identity(data,role):
    _,peer=personal_key(data,role)
    return {"role":role,"peer_id":peer,"activation_authorized":False}
