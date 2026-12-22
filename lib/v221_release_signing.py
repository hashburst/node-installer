"""Sign and independently verify the exact Installer v2.2.1 release payload.

The official private key is never copied or logged. Signing runs only on the
authorized signer and does not imply host activation or user-account migration.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

PIN = "6ab39d078a95644e8efc569c307a9c373723b871c771d9381440c79aa6b7e10d"
ASSETS = ("HashBurst-Node-Installer-v2.2.1.tar.gz", "manifest.json", "provenance.json", "sbom.spdx.json", "SHA256SUMS")
SIG = "release-payload.sig"
PUBLIC = "hashburst-release-ed25519-public.pem"
PAYLOAD = "release-payload.json"

def sha(blob):
    return hashlib.sha256(blob).hexdigest()

def content(root, name, limit=128*1024*1024):
    p = Path(root)/name
    if not p.is_file() or p.is_symlink() or p.stat().st_size > limit:
        raise ValueError("untrusted release asset: " + name)
    return p.read_bytes()

def unsigned(root, commit):
    if not re.fullmatch(r"[a-f0-9]{40}", commit):
        raise ValueError("full source commit required")
    root = Path(root)
    manifest = json.loads(content(root, "manifest.json"))
    provenance = json.loads(content(root, "provenance.json"))
    if (manifest.get("fullnode_host_lifecycle_acceptance") != "PASS"
            or manifest.get("technical_distribution_gate") is not True):
        raise ValueError("Full Node host lifecycle acceptance not verified")
    if (manifest.get("schema") != "hashburst-installer-v221-release-manifest-v1"
            or manifest.get("version") != "v2.2.1"
            or manifest.get("source_commit") != commit
            or manifest.get("automatic_production_apply") is not False
            or manifest.get("archive") != ASSETS[0]
            or manifest.get("archive_sha256") != sha(content(root, ASSETS[0]))
            or provenance.get("schema") != "hashburst-installer-v221-release-provenance-v1"
            or provenance.get("source_commit") != commit
            or provenance.get("source_tree") != manifest.get("source_tree")
            or provenance.get("archive_sha256") != manifest["archive_sha256"]):
        raise ValueError("release provenance or policy mismatch")
    expected = "".join(sha(content(root, name)) + "  " + name + "\n"
                       for name in sorted(ASSETS[:-1]))
    if content(root, "SHA256SUMS") != expected.encode():
        raise ValueError("official checksum inventory mismatch")
    return {name: sha(content(root, name)) for name in ASSETS}

def fingerprint(public):
    return sha(public.public_bytes(serialization.Encoding.DER,
                                   serialization.PublicFormat.SubjectPublicKeyInfo))

def verify(root, commit, *, pin=PIN):
    assets = unsigned(root, commit)
    key = serialization.load_pem_public_key(content(root, PUBLIC, 4096))
    if not isinstance(key, Ed25519PublicKey) or fingerprint(key) != pin:
        raise ValueError("untrusted Installer signing key")
    raw = content(root, PAYLOAD, 16384)
    sig = content(root, SIG, 64)
    if len(sig) != 64:
        raise ValueError("invalid signature length")
    key.verify(sig, raw)
    payload = json.loads(raw)
    if payload != {
        "schema": "hashburst-installer-v221-signed-release-v1",
        "release": "v2.2.1", "source_commit": commit,
        "assets": assets, "automatic_production_apply": False,
        "distribution_scope": "TECHNICAL_SOFTWARE_ONLY",
        "service_activation_authorized": False
    }:
        raise ValueError("signed Installer release contract mismatch")
    return payload

def sign(root, key_path, commit, *, pin=PIN):
    root, key_path = Path(root), Path(key_path)
    assets = unsigned(root, commit)
    if any((root/name).exists() or (root/name).is_symlink()
           for name in (PUBLIC, PAYLOAD, SIG)):
        raise ValueError("refusing to overwrite an existing signature")
    st = key_path.lstat()
    if (not stat.S_ISREG(st.st_mode) or st.st_uid != os.geteuid()
            or st.st_mode & 0o077):
        raise ValueError("private signing key must be owner-only")
    private = serialization.load_pem_private_key(key_path.read_bytes(), password=None)
    if not isinstance(private, Ed25519PrivateKey) or fingerprint(private.public_key()) != pin:
        raise ValueError("official signer trust anchor mismatch")
    payload = {
        "schema": "hashburst-installer-v221-signed-release-v1",
        "release": "v2.2.1", "source_commit": commit,
        "assets": assets, "automatic_production_apply": False,
        "distribution_scope": "TECHNICAL_SOFTWARE_ONLY",
        "service_activation_authorized": False
    }
    raw = (json.dumps(payload, sort_keys=True, separators=(",", ":")) + "\n").encode()
    public_bytes = private.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
    created = []
    try:
        for name, blob in ((PUBLIC, public_bytes), (PAYLOAD, raw), (SIG, private.sign(raw))):
            fd = os.open(root/name, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
            created.append(root/name)
            with os.fdopen(fd, "wb") as stream:
                stream.write(blob); stream.flush(); os.fsync(stream.fileno())
        verify(root, commit, pin=pin)
    except Exception:
        for path in created:
            path.unlink(missing_ok=True)
        raise
    print("V221_OFFICIAL_ED25519_SIGNATURE=PASS")
    return payload

if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--key", type=Path, help="official Ed25519 private PEM; required only for --sign")
    parser.add_argument("--sign", action="store_true")
    args = parser.parse_args()
    if args.sign:
        if not args.key:
            parser.error("--key required to sign")
        sign(args.directory, args.key, args.commit)
    else:
        verify(args.directory, args.commit)
        print("V221_INDEPENDENT_OFFICIAL_SIGNATURE=PASS")
