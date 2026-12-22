#!/usr/bin/env python3
"""Build a reproducible Installer v2.2.1 source distribution from exact Git bytes.

This does not sign, publish, activate services or claim full-node acceptance.
"""
import argparse
import gzip
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import tarfile

VERSION = "v2.2.1"
ARCHIVE = "HashBurst-Node-Installer-v2.2.1.tar.gz"

def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], timeout=30)

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n").encode()

def entries(root, commit):
    if git(root, "rev-parse", "HEAD").decode().strip() != commit:
        raise ValueError("source HEAD mismatch")
    if git(root, "status", "--porcelain", "--untracked-files=no").strip():
        raise ValueError("dirty tracked source refused")
    raw = git(root, "ls-tree", "-r", "-z", commit)
    inventory = []
    total = 0
    for row in raw.split(b"\0"):
        if not row:
            continue
        metadata, raw_path = row.split(b"\t", 1)
        mode, kind, oid = metadata.decode().split()
        path = raw_path.decode("utf-8")
        if path.startswith("archive/"):
            # Versioned historical binaries remain in Git but are not duplicated
            # into the current release artifact.
            continue
        parts = PurePosixPath(path)
        if (kind != "blob" or mode not in ("100644", "100755")
                or parts.is_absolute() or ".." in parts.parts or "\\" in path
                or not path or any(part in (".", "") for part in parts.parts)):
            raise ValueError("unsupported Git tree entry: " + path)
        data = git(root, "cat-file", "blob", oid)
        total += len(data)
        if len(data) > 64 * 1024 * 1024 or total > 128 * 1024 * 1024:
            raise ValueError("release size boundary")
        inventory.append((path, mode, data))
    if not inventory:
        raise ValueError("empty source tree")
    inventory.sort(key=lambda t: t[0])
    return inventory

def build(root, out, commit):
    root, out = Path(root).resolve(strict=True), Path(out).absolute()
    if not re.fullmatch(r"[a-f0-9]{40}", commit):
        raise ValueError("full source commit required")
    if out.exists() or out.is_symlink():
        raise ValueError("output must not preexist")
    data = entries(root, commit)
    composition = dict((path, contents) for path, _, contents in data).get(
        "distribution/HASHBURST-NODE-INSTALLER-V2.2.1-COMPOSITION.json")
    if composition is None:
        raise ValueError("composition record missing")
    policy = json.loads(composition)["policy"]
    if (policy["automatic_production_apply"] is not False
            or policy["new_full_node_architecture"] is not False
            or policy["preserve_hvm"] is not True
            or policy["preserve_hb_files"] is not True):
        raise ValueError("distribution policy boundary violated")
    declared = dict((p, b) for p, _, b in data).get(
        "distribution/V221-FULLNODE-TECHNICAL-ACCEPTANCE.json")
    acceptance_ready = False
    if declared is not None:
        acceptance = json.loads(declared)
        required = ("hvm_signed_runtime", "tep_mainnet_host_runtime",
                    "node_signed_runtime", "ai1_shadow", "hm1_signed_native",
                    "hb_files_runtime", "aggregator_runtime", "webapp_static",
                    "integrated_host_start_stop_rollback")
        acceptance_ready = (acceptance.get("schema") ==
            "hashburst-v221-fullnode-operational-acceptance-v1"
            and all(acceptance.get(k) == "PASS" for k in required)
            and acceptance.get("automatic_production_apply") is False)
    out.mkdir(mode=0o700, parents=True)
    package = out / ARCHIVE
    try:
        with package.open("xb") as target:
            with gzip.GzipFile(fileobj=target, mode="wb", filename="", mtime=0) as zipper:
                with tarfile.open(fileobj=zipper, mode="w", format=tarfile.PAX_FORMAT) as archive:
                    for path, mode, content in data:
                        item = tarfile.TarInfo("HashBurst-Node-Installer-v2.2.1/" + path)
                        item.mode = 0o755 if mode == "100755" else 0o644
                        item.uid = item.gid = item.mtime = 0
                        item.uname = item.gname = ""
                        item.size = len(content)
                        archive.addfile(item, io.BytesIO(content))
        manifest = {
            "schema": "hashburst-installer-v221-release-manifest-v1",
            "version": VERSION,
            "source_commit": commit,
            "source_tree": git(root, "rev-parse", "HEAD^{tree}").decode().strip(),
            "archive": ARCHIVE,
            "archive_sha256": sha(package.read_bytes()),
            "files": {p: {"mode": m, "sha256": sha(b)} for p, m, b in data},
            "automatic_production_apply": False,
            "fullnode_host_lifecycle_acceptance": "PASS" if acceptance_ready else "NOT_TESTED",
            "technical_distribution_gate": bool(acceptance_ready),
        }
        (out / "manifest.json").write_bytes(canonical(manifest))
        provenance = {
            "schema": "hashburst-installer-v221-release-provenance-v1",
            "source_repository": "https://github.com/hashburst/node-installer",
            "source_commit": commit,
            "source_tree": manifest["source_tree"],
            "archive_sha256": manifest["archive_sha256"],
            "builder": "tools/build_v221_release.py",
        }
        (out / "provenance.json").write_bytes(canonical(provenance))
        sbom = {
            "spdxVersion": "SPDX-2.3",
            "name": "HashBurst-Node-Installer-v2.2.1",
            "creationInfo": {"creators": ["Tool: build_v221_release.py"]},
            "files": [{"fileName": p, "checksums": [{"algorithm": "SHA256", "checksumValue": sha(b)}]}
                      for p, _, b in data],
        }
        (out / "sbom.spdx.json").write_bytes(canonical(sbom))
        names = [ARCHIVE, "manifest.json", "provenance.json", "sbom.spdx.json"]
        (out / "SHA256SUMS").write_text("".join(
            sha((out / name).read_bytes()) + "  " + name + "\n" for name in sorted(names)))
    except Exception:
        import shutil
        shutil.rmtree(out)
        raise
    print("V221_REPRODUCIBLE_SOURCE_ARCHIVE=PASS")
    print("SOURCE_COMMIT=" + commit)
    print("ARCHIVE_SHA256=" + manifest["archive_sha256"])

if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--commit", required=True)
    args = parser.parse_args()
    build(args.root, args.out, args.commit)
