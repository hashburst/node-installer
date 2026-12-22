"""Verify and stage the published TEP checkpoint observer, not live federation.

The public release digest was independently admitted with GitHub build and SBOM
attestations. Offline consumers verify the exact bytes and nested inventories;
offline verification itself is not a new verification of GitHub attestations.
"""
from pathlib import Path, PurePosixPath
import argparse
import json
import os
import shutil

from lib.v221_ai1_release import load_json, read_file, require, sha
from lib.v221_tep_runtime import unpack

ROOT = Path(__file__).resolve().parents[1]
REPO = "hashburst/tep"
VERSION = "1.0.1-mainnet-observer"
INNER = f"tep-v{VERSION}.tar.gz"
BUNDLE = f"tep-v{VERSION}-bundle.tar.gz"
SOURCE = "7fe17c1b9cf8ea0373496af3e75d0afcd53f5e81"
DIGEST = "2a8572ceacb0e71e7100cb63fdab52994ec611ece4c086dff0067ef8167ca74e"
SIZE = 40878
URL = f"https://github.com/{REPO}/releases/download/v{VERSION}/{BUNDLE}"


def release_pin():
    lock = load_json((ROOT / "distribution/v221-artifact-lock.json").read_bytes())
    p = lock["tep_observer"]
    require(lock["activation_authorized"] is False
            and p["repository"] == REPO and p["tag"] == "v" + VERSION
            and p["asset"] == BUNDLE and p["source_commit"] == SOURCE
            and p["state"] == "attested_release_published"
            and p["source_ref"] == "refs/heads/main"
            and p["signer_workflow"] == ".github/workflows/mainnet-observer-candidate.yml"
            and p["live_federation_verified"] is False
            and p["size"] == SIZE
            and p["release_id"] == 493033182 and p["release_asset_id"] == 922239278
            and p["scope"] == "checkpoint-observer"
            and p["production_activation_authorized"] is False
            and p["sha256"] == DIGEST,
            "TEP observer release lock mismatch")
    require(sum(a["repository"] == REPO for a in lock["assets"]) == 1
            and next(a for a in lock["assets"] if a["repository"] == REPO)["tag"] == "v1.0.0-mainnet",
            "legacy TEP release binding changed")
    return p


def verify_release(bundle):
    pin = release_pin()
    raw = read_file(bundle, maximum=SIZE)
    require(len(raw) == pin["size"] and sha(raw) == pin["sha256"], "TEP observer release digest mismatch")
    outer = unpack(raw)
    require(set(outer) == {INNER, "sbom.spdx.json", "provenance.json", "release-manifest.json"},
            "TEP observer bundle membership mismatch")
    m = load_json(outer["release-manifest.json"])
    require(m == {"artifact": INNER, "artifact_sha256": sha(outer[INNER]),
                  "sbom_sha256": sha(outer["sbom.spdx.json"]),
                  "provenance_sha256": sha(outer["provenance.json"]),
                  "source_commit": SOURCE, "version": VERSION,
                  "scope": "checkpoint-observer", "production_activation": False,
                  "live_federation_verified": False}, "TEP observer manifest mismatch")
    require(load_json(outer["provenance.json"]) == {
        "schema": "hb-tep-provenance-v1", "repository": REPO, "source_commit": SOURCE,
        "workflow": "mainnet-observer-candidate.yml", "scope": "checkpoint-observer",
        "production_activation": False, "live_federation_verified": False},
        "TEP observer provenance mismatch")
    sbom = load_json(outer["sbom.spdx.json"])
    require(sbom["spdxVersion"] == "SPDX-2.3" and sbom["name"] == "HashBurst-TEP-" + VERSION
            and sbom["documentNamespace"] == f"https://github.com/{REPO}/sbom/{SOURCE}/{VERSION}",
            "TEP observer SBOM identity mismatch")
    files = unpack(outer[INNER])
    found = set()
    for entry in sbom["files"]:
        raw_name = entry["fileName"]
        name = PurePosixPath(raw_name).as_posix()
        require(raw_name == "./" + name and name in files and name not in found
                and entry["checksums"] == [{"algorithm": "SHA256","checksumValue": sha(files[name])}],
                "TEP observer SBOM file mismatch")
        found.add(name)
    require(found == set(files)
            and {"src/hashburst_tep/mainnet_observer.py", "tools/testnet_peer_v040.py",
                 "requirements-rc1.txt"}.issubset(files), "TEP observer inventory mismatch")
    return files


def ensure_cached(cache, fetch=False):
    """Acquire the pinned public archive without overwriting existing bytes."""
    from urllib.request import urlopen
    import tempfile
    cache = Path(cache)
    target = cache / BUNDLE
    if not target.exists() and not target.is_symlink():
        if not fetch:
            raise FileNotFoundError(BUNDLE)
        with tempfile.NamedTemporaryFile(dir=cache, delete=False) as file:
            tmp = Path(file.name)
            try:
                with urlopen(URL, timeout=60) as response:
                    require(response.geturl().startswith("https://"), "observer download scheme")
                    data = response.read(SIZE + 1)
                require(len(data) == SIZE and sha(data) == DIGEST, "observer download mismatch")
                file.write(data)
                file.flush()
                verify_release(tmp)
                os.link(tmp, target)
            finally:
                tmp.unlink(missing_ok=True)
    verify_release(target)
    return target


def stage_receipt():
    return {"source_commit": SOURCE, "sha256": DIGEST,
            "scope": "checkpoint-observer", "production_activation": False,
            "live_federation_verified": False}


def validate_staged(bundle, destination):
    """Re-check staged sources against the pinned archive before selecting a generation."""
    files = verify_release(bundle)
    dest = Path(destination)
    require(dest.is_dir() and not dest.is_symlink() and not dest.stat().st_mode & 0o222, "observer stage missing or writable")
    expected = {name: data for name, data in files.items() if name.startswith("src/hashburst_tep/")}
    expected["RELEASE.json"] = (json.dumps(stage_receipt(), sort_keys=True) + "\n").encode()
    observed = {}
    for p in dest.rglob("*"):
        require(not p.is_symlink() and not p.stat().st_mode & 0o222, "observer stage symlink or writable entry")
        if p.is_file():
            observed[p.relative_to(dest).as_posix()] = read_file(p)
        else:
            require(p.is_dir(), "observer stage nonregular entry")
    require(observed == expected, "observer stage bytes changed")
    return stage_receipt()


def stage_release(bundle, destination):
    """Populate an absent destination with exact verified source, never run it."""
    files = verify_release(bundle)
    dest = Path(destination).absolute()
    parent = dest.parent
    require(parent.resolve(strict=True) == parent and parent.is_dir()
            and parent.stat().st_uid == os.geteuid()
            and not parent.stat().st_mode & 0o022, "trusted stage parent required")
    require(not dest.exists() and not dest.is_symlink(), "stage already exists")
    dest.mkdir(mode=0o700)  # exclusive creation; no existing tree is modified
    try:
        # Only the canonical Python package is admitted into the runtime tree.
        for name, data in sorted(files.items()):
            if not name.startswith("src/hashburst_tep/"):
                continue
            out = dest / name
            out.parent.mkdir(parents=True, exist_ok=True)
            with out.open("xb") as f:
                f.write(data)
            out.chmod(0o444)
        receipt = stage_receipt()
        (dest / "RELEASE.json").write_text(json.dumps(receipt, sort_keys=True) + "\n")
        (dest / "RELEASE.json").chmod(0o444)
        for directory in sorted((p for p in dest.rglob("*") if p.is_dir()), reverse=True):
            directory.chmod(0o555)
        dest.chmod(0o555)
    except BaseException:
        dest.chmod(0o700)
        for directory in dest.rglob("*"):
            if directory.is_dir():
                directory.chmod(0o700)
        shutil.rmtree(dest)
        raise
    return dest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--stage", type=Path)
    args = parser.parse_args()
    if args.stage:
        stage_release(args.bundle, args.stage)
        print("V221_TEP_OFFICIAL_OBSERVER_SOURCE_STAGED=PASS")
    else:
        verify_release(args.bundle)
    print("V221_TEP_OBSERVER_OFFICIAL_RELEASE_BYTES=PASS")
    print("V221_TEP_OBSERVER_OFFLINE_ATTESTATION_RECHECK=NOT_TESTED")
    print("V221_TEP_LIVE_FEDERATION=NOT_TESTED")
    print("PRODUCTION_ACTIVATION=NO")
