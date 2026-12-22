#!/usr/bin/env python3
"""Verify a detached release signature against the existing HashBurst trust anchor."""
import argparse
import hashlib
import json
from pathlib import Path
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

PIN = "6ab39d078a95644e8efc569c307a9c373723b871c771d9381440c79aa6b7e10d"
RELEASES = {"v0.2.1": "hashburst-node-v021-signed-release-v1", "v0.2.2": "hashburst-node-v022-signed-release-v1"}


def required_assets(version):
    if version not in RELEASES:
        raise ValueError("unsupported Node release")
    return {f"HashBurst-Node-{version}.tar.gz", "manifest.json", "sbom.cdx.json", "provenance.json"}


def locked_version(entry):
    versions = [v for v in RELEASES if entry.get("asset") == f"HashBurst-Node-{v}.tar.gz"]
    if len(versions) != 1 or entry.get("tag") != versions[0]:
        raise ValueError("Node tag and archive mismatch")
    return versions[0]


# Compatibility name for historical v0.2.1 acceptance tests.
REQUIRED = required_assets("v0.2.1")

def verify(root, expected_commit, version="v0.2.1"):
    root = Path(root)
    required = required_assets(version)
    for name in ("hashburst-release-ed25519-public.pem", "release-payload.json", "release-payload.sig"):
        if (root / name).is_symlink() or not (root / name).is_file():
            raise ValueError("invalid signature sidecar")
    key = serialization.load_pem_public_key((root / "hashburst-release-ed25519-public.pem").read_bytes())
    if not isinstance(key, Ed25519PublicKey):
        raise ValueError("not Ed25519")
    der = key.public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
    if hashlib.sha256(der).hexdigest() != PIN:
        raise ValueError("untrusted release key")
    raw = (root / "release-payload.json").read_bytes()
    key.verify((root / "release-payload.sig").read_bytes(), raw)
    payload = json.loads(raw)
    if payload.get("schema") != RELEASES[version] or payload.get("release") != version or payload.get("source_commit") != expected_commit:
        raise ValueError("release binding mismatch")
    if len(expected_commit) != 40 or any(c not in "0123456789abcdef" for c in expected_commit):
        raise ValueError("full source commit required")
    if payload.get("automatic_production_apply") is not False or payload.get("public_distribution_authorized") is not True:
        raise ValueError("release policy mismatch")
    assets = payload["assets"]
    if set(assets) != required:
        raise ValueError("asset inventory mismatch")
    for name, digest in assets.items():
        path = root / name
        if path.is_symlink() or not path.is_file():
            raise ValueError("invalid asset")
        with path.open("rb") as stream:
            h=hashlib.sha256()
            for chunk in iter(lambda:stream.read(1024*1024),b""): h.update(chunk)
            if h.hexdigest() != digest:
                raise ValueError("asset digest mismatch: " + name)
    return payload

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--directory", type=Path, required=True)
    p.add_argument("--commit", required=True)
    p.add_argument("--version", choices=RELEASES, default="v0.2.1")
    a = p.parse_args()
    verify(a.directory, a.commit, a.version)
    print("NODE_" + a.version.replace(".", "").upper() + "_ED25519_RELEASE_VERIFIED=PASS")
