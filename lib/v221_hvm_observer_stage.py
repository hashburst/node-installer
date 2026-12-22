"""Stage the previously accepted public mainnet bootstrap ledger, not live validator state.

No service starts; no validator keys or journals copied. The signed HVM binary
must replay and provision this candidate in an isolated namespace before it
can count as an observer lifecycle gate.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import tempfile

R6_ROOT = Path("/var/lib/hashburst-actions/mainnet-evidence/founder-signed-checkpoints/run-42514933956")
R6_RUN = 42514933956
# Public digests recorded together by R7B run 42602837155, job 129111265782,
# when consuming the accepted R6 ledger (before its runtime diagnostic failure).
LEDGER_PINS = {
    "blockchain.dat": "5f6fbaf01b7336f0035c7b74a50fe257145d9c62ea7bdf93d6aa69a99cc54ebd",
    "blockchain.idx": "8a47d6bd25e51a8e57d0af524f313cefa258b8b4ced11590327c41449f6a34f2",
}
PROTOCOL_SHA = "d7a94a6bdeaabc9409b03599de1bf0da69876df611a556278f3fbc58ffe521dd"
SOURCE = "95c1317d5095221b1f0609dac54484c129f513e3"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def regular(path):
    path = Path(path)
    require(path.is_absolute() and path.resolve(strict=True) == path,
            "noncanonical or symbolic input")
    require(stat.S_ISREG(path.lstat().st_mode), "nonregular input")
    return path


def digest(path):
    h = hashlib.sha256()
    with regular(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def inspect_checkpoint(raw):
    obj = json.loads(raw)
    require(obj.get("chain_id") == 4735489 and type(obj.get("checkpoint_height")) is int
            and obj["checkpoint_height"] == 8,
            "R6 signed mainnet bootstrap boundary mismatch")
    for field in ("genesis_hash", "checkpoint_hash"):
        require(isinstance(obj.get(field), str) and re.fullmatch(r"[a-f0-9]{64}", obj[field]),
                "R6 checkpoint hash missing")
    vals = obj["validator_set"]["validators"]
    require(isinstance(vals, list) and len(vals) == 4, "R6 validator set mismatch")
    ids = {x["peer_id"] for x in vals}
    require(len(ids) == 4 and all(isinstance(x, str) and x for x in ids),
            "R6 distinct public peer IDs required")
    return {key: obj[key] for key in ("chain_id", "checkpoint_height", "genesis_hash", "checkpoint_hash")} | {"validator_peer_ids": sorted(ids)}


def stage(source, protocol, destination):
    source, protocol, destination = map(Path, (source, protocol, destination))
    require(source.is_absolute() and source.resolve(strict=True) == source and source.is_dir(),
            "canonical R6 directory required")
    require(destination.is_absolute() and destination.parent.resolve(strict=True) == destination.parent
            and not destination.exists() and not destination.is_symlink(),
            "new absolute staging destination required")
    # Require private parent so the transactional rename cannot replace foreign
    # state through a competing untrusted writer.
    parent = destination.parent.stat()
    require(parent.st_uid == os.geteuid() and stat.S_IMODE(parent.st_mode) == 0o700,
            "staging parent must be private")
    proto = regular(protocol).read_bytes()
    require(hashlib.sha256(proto).hexdigest() == PROTOCOL_SHA, "official protocol digest mismatch")
    cfg = json.loads(proto)
    require(cfg["chain_id"] == 4735489 and cfg["mainnet_bootstrap_end"] == 8
            and cfg["consensus_activation_height"] == 9, "mainnet protocol pin mismatch")
    checkpoint = regular(source / "CHECKPOINT.json").read_bytes()
    public_checkpoint = inspect_checkpoint(checkpoint)
    for name, pin in LEDGER_PINS.items():
        require(digest(source / "ledger" / name) == pin, "R6 ledger digest mismatch: " + name)
    work = Path(tempfile.mkdtemp(prefix=".hvm-r6-", dir=destination.parent))
    try:
        # Only allowlisted public chain artifacts, not runtime identity state.
        (work / "state").mkdir(mode=0o700)
        for name, pin in LEDGER_PINS.items():
            dest = work / "state" / name
            shutil.copyfile(regular(source / "ledger" / name), dest)
            dest.chmod(0o600)
            require(digest(dest) == pin and digest(source / "ledger" / name) == pin,
                    "R6 ledger changed during copy: " + name)
        for name, data in (("checkpoint.public.json", json.dumps(public_checkpoint, sort_keys=True).encode()+b"\n"), ("protocol.freeze.json", proto)):
            p = work / name
            p.write_bytes(data)
            p.chmod(0o600)
        receipt = {"schema": "hb-v221-hvm-r6-public-stage-v1", "r6_run": R6_RUN,
                   "hvm_source": SOURCE, "ledger": LEDGER_PINS, "protocol_sha256": PROTOCOL_SHA,
                   "checkpoint_metadata_sha256": hashlib.sha256(checkpoint).hexdigest(),
                   "native_replay": "NOT_TESTED", "host_lifecycle": "NOT_TESTED",
                   "private_key_copied": False, "production_activation": False}
        (work / "receipt.json").write_text(json.dumps(receipt, sort_keys=True) + "\n")
        (work / "receipt.json").chmod(0o600)
        require(not destination.exists() and not destination.is_symlink(), "destination appeared")
        work.rename(destination)
        return receipt
    finally:
        if work.exists():
            shutil.rmtree(work)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", required=True, type=Path)
    parser.add_argument("--destination", required=True, type=Path)
    args = parser.parse_args()
    stage(R6_ROOT, args.protocol, args.destination)
    print("V221_HVM_R6_PUBLIC_LEDGER_STAGE=PASS")
    print("V221_HVM_NATIVE_REPLAY=NOT_TESTED")
    print("V221_HVM_MAINNET_HOST_LIFECYCLE=HOLD")
    print("PRODUCTION_ACTIVATION=NO")


if __name__ == "__main__":
    main()
