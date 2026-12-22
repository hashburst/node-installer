"""Reproduce the public historical G7 observer envelope from pinned CI ZIPs."""
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

from lib.v221_mainnet_observer_lifecycle import HISTORICAL_G7_PINS
from hashburst_tep.encoding import loads
from hashburst_tep.checkpoint import Checkpoint
from hashburst_tep.federation import Validator, ValidatorSet, QuorumCertificate, FinalityVote, verify_qc
from hashburst_tep.mainnet_observer import verify_evidence

ARTIFACTS = {
    "contract": ("e1a63bb1c4ea2f0faca139f7fcd230d1cff1851ff2e1689844bf47a076a7c553", 1155),
    "qc": ("ab9652ed1909f75dcfb505b5f5e51617219e28cb1a7fe54be2bad114b3e80549", 936),
}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def read_artifact(root, name):
    p = Path(root) / (name + ".zip")
    pin, length = ARTIFACTS[name]
    require(p.is_file() and not p.is_symlink() and p.stat().st_size == length,
            "historical public artifact size/path mismatch")
    require(sha256(p.read_bytes()).hexdigest() == pin, "historical artifact digest mismatch")
    with ZipFile(p) as z:
        require(z.namelist() == [name + ".json"] and z.infolist()[0].file_size < 16384,
                "unexpected historical artifact contents")
        return json.loads(z.read(name + ".json"))


def derive(root):
    c, q = (read_artifact(root, n) for n in ("contract", "qc"))
    g = loads(bytes.fromhex(c["canonical_genesis"]))
    require(c["network_id"] == q["network_id"] and c["vdf_params_hash"] == q["vdf_params_hash"]
            and sorted(c["validators"], key=lambda v: v["validator_id"]) == q["validators"],
            "G7 contract/QC mismatch")
    vs = ValidatorSet(c["validator_set_version"], tuple(
        Validator(bytes.fromhex(v["validator_id"]), bytes.fromhex(v["public_key"])) for v in c["validators"]))
    require(vs.digest().hex() == c["validator_set_digest"], "G7 validator digest mismatch")
    qc = QuorumCertificate(q["validator_set_version"], vs.digest(), bytes.fromhex(q["network_id"]),
        q["count"], bytes.fromhex(q["block_id"]), tuple(
            FinalityVote(bytes.fromhex(v["validator_id"]), bytes.fromhex(v["signature"])) for v in q["votes"]))
    require(verify_qc(qc, vs), "G7 original validator signatures rejected")
    cp = Checkpoint(bytes.fromhex(q["network_id"]), q["count"], bytes.fromhex(q["h"]),
        bytes.fromhex(q["block_id"]), bytes.fromhex(q["vdf_params_hash"]),
        q["validator_set_version"], qc.digest())
    require(cp.checkpoint_id().hex() == HISTORICAL_G7_PINS[2], "G7 independently certified checkpoint mismatch")
    obj = {"schema": "hb-tep-mainnet-observer-evidence-v1", "genesis": {
        "network_id": c["network_id"], "chain_id": c["chain_id"], "protocol_version": g[3],
        "validator_set_version": c["validator_set_version"],
        "validators": [{"id": v["validator_id"], "public_key": v["public_key"]} for v in c["validators"]],
        "consensus": {"numerator": g[6][1], "denominator": g[6][2], "max_clock_skew_seconds": g[6][3]},
        "vdf": {"suite": g[7][1].decode("ascii"), "discriminant_bits": g[7][2], "iterations": g[7][3]}},
        "checkpoint": cp.encode().hex(), "qc": {"validator_set_version": q["validator_set_version"],
            "validator_set_digest": c["validator_set_digest"], "network_id": q["network_id"],
            "count": q["count"], "block_id": q["block_id"],
            "votes": [{"id": v["validator_id"], "signature": v["signature"]} for v in q["votes"]]}}
    raw = (json.dumps(obj, sort_keys=True, separators=(",", ":")) + "\n").encode()
    verify_evidence(raw, *HISTORICAL_G7_PINS)
    return raw
