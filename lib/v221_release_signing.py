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
import tarfile
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from lib import v221_technical_release as technical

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
    expected_scope = technical.manifest_fields(True)
    if any(manifest.get(k) != v or type(manifest.get(k)) is not type(v) for k,v in expected_scope.items()):
        raise ValueError("private host technical distribution scope not verified")
    rd=manifest.get("technical_acceptance_record_sha256")
    if (not isinstance(rd,str) or not re.fullmatch(r"[a-f0-9]{64}",rd)
            or manifest.get("files",{}).get(technical.RECORD,{}).get("sha256")!=rd
            or provenance.get("technical_acceptance_record_sha256")!=rd):
        raise ValueError("technical acceptance record binding mismatch")
    with tarfile.open(root/ASSETS[0],"r:gz") as archive:
        members=[m for m in archive if m.name=="HashBurst-Node-Installer-v2.2.1/"+technical.RECORD]
        if len(members)!=1 or not members[0].isfile() or members[0].size>16384:
            raise ValueError("archive acceptance record missing or unsafe")
        record=archive.extractfile(members[0]).read(16385)
        if sha(record)!=rd or json.loads(record)!=technical.declaration():
            raise ValueError("archive acceptance record mismatch")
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

def signed_payload(commit,assets,portable_digest):
    if not isinstance(portable_digest,str) or not re.fullmatch(r"[a-f0-9]{64}",portable_digest):
        raise ValueError("public bootstrap digest required")
    return {"schema":"hashburst-installer-v221-signed-release-v2", "release":"v2.2.1",
            "source_commit":commit, "assets":assets, "automatic_production_apply":False,
            "distribution_scope":"TECHNICAL_SOFTWARE_ONLY", "service_activation_authorized":False,
            "accepted_runtime_commit":technical.BASE, "accepted_runtime_tree":technical.TREE,
            "technical_host_evidence":"REVALIDATED_AT_SIGNER", "public_bootstrap_sha256":portable_digest,
            "private_persistent_host_lifecycle":"PASS", "fullnode_host_lifecycle_acceptance":"HOLD",
            "hvm_connected_mainnet":"NOT_TESTED", "tep_live_federation":"NOT_TESTED"}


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
    if payload != signed_payload(commit,assets,payload.get("public_bootstrap_sha256")):
        raise ValueError("signed Installer release contract mismatch")
    return payload


def sign(root, key_path, commit, *, host_inputs=None, receipt_path=None, pin=PIN):
    root, key_path = Path(root), Path(key_path)
    assets = unsigned(root, commit)
    if any((root/name).exists() or (root/name).is_symlink()
           for name in (PUBLIC, PAYLOAD, SIG)):
        raise ValueError("refusing to overwrite an existing signature")
    if host_inputs is None or len(host_inputs)!=4 or not all(host_inputs) or receipt_path is None:
        raise ValueError("retained private host evidence and private receipt path required")
    receipt_path=Path(receipt_path)
    parent=receipt_path.parent.stat()
    if (not receipt_path.is_absolute() or receipt_path.exists() or receipt_path.is_symlink()
            or receipt_path.parent.resolve()!=receipt_path.parent or receipt_path.is_relative_to(root.resolve())
            or parent.st_uid!=os.geteuid() or parent.st_mode & 0o077):
        raise ValueError("new private receipt outside public release directory required")
    proof=technical.host_proof(*host_inputs)
    st = key_path.lstat()
    if (not stat.S_ISREG(st.st_mode) or st.st_uid != os.geteuid()
            or st.st_mode & 0o077):
        raise ValueError("private signing key must be owner-only")
    private = serialization.load_pem_private_key(key_path.read_bytes(), password=None)
    if not isinstance(private, Ed25519PrivateKey) or fingerprint(private.public_key()) != pin:
        raise ValueError("official signer trust anchor mismatch")
    payload=signed_payload(commit,assets,proof["portable_archive_sha256"])
    # The private evidence receipt is retained on the signer only; no private
    # log, identity digest, local path or journal is in the public assets.
    fd=os.open(receipt_path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,"wb") as stream:
        stream.write(technical.canonical(proof)); stream.flush(); os.fsync(stream.fileno())
    print("V221_TECHNICAL_HOST_EVIDENCE=PASS")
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
    parser.add_argument("--host-source",type=Path)
    parser.add_argument("--host-workspace",type=Path)
    parser.add_argument("--isolated-evidence",type=Path)
    parser.add_argument("--portable-directory",type=Path)
    parser.add_argument("--private-receipt",type=Path)
    args = parser.parse_args()
    if args.sign:
        if not args.key:
            parser.error("--key required to sign")
        sign(args.directory,args.key,args.commit,host_inputs=(args.host_source,args.host_workspace,args.isolated_evidence,args.portable_directory),receipt_path=args.private_receipt)
    else:
        verify(args.directory, args.commit)
        print("V221_INDEPENDENT_OFFICIAL_SIGNATURE=PASS")
