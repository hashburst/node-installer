"""Prepare deterministic HVM evidence arguments; never broadcast transactions."""
from hashlib import sha256
from lib.foundation_enrollment import message

def record_arguments(observation,asset,recipient_commitment,minimum):
    if observation.get("state")!="confirmed" or type(minimum) is not int or minimum<1 or observation.get("confirmations",0)<minimum:
        raise ValueError("unconfirmed payout")
    def b32(v):
        b=bytes.fromhex(v)
        if len(b)!=32 or not any(b): raise ValueError("invalid commitment")
        return b
    index=observation["index"]
    amount=observation["amount_atomic"]
    if type(index) is not int or not 0<=index<2**256 or type(amount) is not int or not 0<amount<2**256:
        raise ValueError("invalid output")
    b32(observation["block"])
    b32(observation["script_sha256"])
    return (b32(observation["network"]),b32(observation["txid"]),index,b32(asset),b32(recipient_commitment),amount,sha256(message(observation)).digest())
