"""Offline preparation of one authorized CryptoMining registration snapshot.

No database/pool/network access, trust enrollment, or production authorization.
The receipt is an operator assertion about a consistent read-only capture,
not an independent source attestation. All inputs and output stay private.
"""
import hmac
import os
from pathlib import Path
import re
import tempfile

from lib import v221_ai1_release as ai1
from lib.v221_legacy_contract import parse_snapshot

COINS = {"BTC", "BCH", "DOGE", "LTC", "XMR", "DASH", "ETC", "RVN", "HBT"}
MAX_REFERENCES_PER_COIN = 64


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def private_root(root):
    root = Path(root).absolute()
    require(root.resolve(strict=True) == root and root.is_dir()
            and root.stat().st_uid == os.geteuid()
            and not root.stat().st_mode & 0o077, "private evidence directory required")
    return root


def read(root, name):
    return ai1.read_file(root / name, private=True)


def fields(obj, names):
    require(isinstance(obj, dict) and set(obj) == set(names.split()), "unexpected capture schema")


def matching_row(registration, rows):
    fields(registration, "signature apikey ai1_identity")
    for key in ("signature", "apikey"):
        require(isinstance(registration[key], str) and bool(registration[key]), "missing registration")
    require(isinstance(rows, list) and len(rows) == 1, "unique capture required")
    row = rows[0]
    fields(row, "user_id signature apikey hpc node")
    require(type(row["user_id"]) is int and row["user_id"] > 0, "invalid source user")
    for key in ("signature", "apikey"):
        require(isinstance(row[key], str)
                and hmac.compare_digest(row[key].encode(), registration[key].encode()),
                "registration mismatch")
    for key in ("hpc", "node"):
        require(type(row[key]) is int and row[key] in (0, 1), "invalid source license")
    types = [key for key in ("hpc", "node") if row[key]]
    require(bool(types), "no recognized license")
    return dict(signature=row["signature"], apikey=row["apikey"], type=types)


def wallet_reference(value):
    # This is a conservative lexical refusal boundary, not proof that a
    # value is a public address. Operator review and ownership evidence remain
    # mandatory. Reject familiar secret encodings without logging the value.
    require(isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9._:-]{1,256}", value)
            and not re.fullmatch(r"(?:0x)?[0-9a-fA-F]{64}", value)
            and not re.fullmatch(r"[5KL9c][1-9A-HJ-NP-Za-km-z]{50,51}", value)
            and not value.lower().startswith(("xprv", "yprv", "zprv", "tprv", "sprv")),
            "unsupported wallet reference format")


def wallet_references(wallets):
    # Reviewed legacy maps can contain a string or an ordered list of strings
    # per coin. Preserve exact type, order and multiplicity: the original
    # binding commits to the complete wallet object, not a normalized subset.
    require(isinstance(wallets, dict) and bool(wallets), "wallet references missing")
    require(set(wallets) <= COINS, "unsupported wallet reference format")
    for value in wallets.values():
        if isinstance(value, list):
            require(1 <= len(value) <= MAX_REFERENCES_PER_COIN,
                    "unsupported wallet reference format")
            for ref in value:
                wallet_reference(ref)
        else:
            wallet_reference(value)
    return wallets


def snapshot_bytes(root):
    root = private_root(root)
    registration = ai1.load_json(read(root, "registration.json"))
    row_raw = read(root, "r3-source-rows.json")
    wallet_raw = read(root, "r3-source-wallet-references.json")
    receipt = ai1.load_json(read(root, "r3-source-receipt.json"))
    fields(receipt, "schema source_kind capture_id consistent_capture wallet_references_reviewed "
                    "rows_sha256 wallet_sha256")
    require(receipt["schema"] == "hashburst-r3-source-capture-v1"
            and receipt["source_kind"] in ("verified_backup", "authorized_readonly_db")
            and isinstance(receipt["capture_id"], str)
            and re.fullmatch(r"[A-Za-z0-9._-]{1,128}", receipt["capture_id"])
            and receipt["consistent_capture"] is True
            and receipt["wallet_references_reviewed"] is True, "capture receipt required")
    require(receipt["rows_sha256"] == ai1.sha(row_raw)
            and receipt["wallet_sha256"] == ai1.sha(wallet_raw), "capture byte mismatch")
    row = matching_row(registration, ai1.load_json(row_raw))
    row["wallets"] = wallet_references(ai1.load_json(wallet_raw))
    raw = ai1.canonical([row])
    parse_snapshot(raw)
    return raw


def prepare(root):
    root = private_root(root)
    raw = snapshot_bytes(root)
    target = root / "snapshot.json"
    # Publish a complete new file atomically, never replace preexisting evidence.
    fd, temp = tempfile.mkstemp(prefix=".r3-capture-", dir=root)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.link(temp, target, follow_symlinks=False)
        fd = os.open(root, os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    finally:
        os.unlink(temp)
    return {"source_capture_shape_verified": True,
            "source_attestation_verified": False,
            "production_account_ownership_verified": False,
            "production_mining_tested": False,
            "automatic_production_apply": False, "production_operation_decision": "HOLD",
            "technical_release_decision": "NOT_EVALUATED"}
