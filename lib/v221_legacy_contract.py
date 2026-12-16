"""Validate the download_list v9 contract locally; never authorize accounts."""
import json
from pathlib import Path

def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON field")
        result[key] = value
    return result

def parse_snapshot(raw):
    """Return private records plus aggregate validation; never log raw records."""
    def invalid_constant(_):
        raise ValueError("invalid legacy JSON number")
    try:
        rows = json.loads(raw, object_pairs_hook=unique_object, parse_constant=invalid_constant)
    except (UnicodeError, json.JSONDecodeError):
        raise ValueError("invalid legacy JSON") from None
    if not isinstance(rows, list):
        raise ValueError("expected legacy list")
    signatures, keys = set(), set()
    counts = dict(records=0, hpc=0, node=0, missing_wallet=0,
                  missing_credentials=0, duplicate_signature=0, duplicate_apikey=0)
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"signature", "apikey", "type", "wallets"}:
            raise ValueError("invalid legacy record shape")
        signature, key, types, wallets = (row[k] for k in ("signature", "apikey", "type", "wallets"))
        if not isinstance(signature, str) or not isinstance(key, str):
            raise ValueError("invalid credential type")
        if not isinstance(types, list) or any(t not in ("hpc", "node") for t in types) or len(set(types)) != len(types):
            raise ValueError("invalid license types")
        if not isinstance(wallets, dict):
            raise ValueError("invalid wallet object")
        counts["records"] += 1
        counts["hpc"] += int("hpc" in types)
        counts["node"] += int("node" in types)
        counts["missing_wallet"] += int(not wallets)
        counts["missing_credentials"] += int(not signature or not key)
        counts["duplicate_signature"] += int(bool(signature) and signature in signatures)
        counts["duplicate_apikey"] += int(bool(key) and key in keys)
        signatures.add(signature)
        keys.add(key)
    return rows, {"schema": "hashburst-legacy-snapshot-validation-v1", **counts,
                  "activation_authorized": False, "ownership_verified": False}

def validate_snapshot(path):
    return parse_snapshot(Path(path).read_bytes())[1]
