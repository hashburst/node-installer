"""Adapter to the installed native TEP package; no network activation."""
from cryptography.hazmat.primitives.asymmetric import ed25519,x25519
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat,PrivateFormat,NoEncryption
from lib.hik import enc,dec
from lib.hik_protocols import validate

def add_transport(data):
    validate(data)
    if "tep_transport" in data["keys"]:
        return data
    result={**data,"keys":dict(data["keys"])}
    result["keys"]["tep_transport"]=enc(x25519.X25519PrivateKey.generate().private_bytes(Encoding.Raw,PrivateFormat.Raw,NoEncryption()))
    validate(result)
    return result

def native_identity(data,network_id):
    from hashburst_tep.identity import PeerIdentity
    validate(data)
    signing=ed25519.Ed25519PrivateKey.from_private_bytes(dec(data["keys"]["tep"]))
    transport=x25519.X25519PrivateKey.from_private_bytes(dec(data["keys"]["tep_transport"]))
    public=lambda key:key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw)
    identity=PeerIdentity(public(signing),public(transport))
    return {"identity_id":identity.identity_id().hex(),"ledger_address":identity.ledger_address(network_id).hex(),"signing_public":public(signing).hex(),"transport_public":public(transport).hex()}
