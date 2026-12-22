"""Verify the merged TEP observer candidate separately from released transport.

The candidate verifier never stages executable files, authorizes a release, or
asserts live federation. A separately verified published release is required
before promotion into the Installer's active artifact lock or a host role.
"""
from pathlib import Path, PurePosixPath
import argparse
import re

from lib.v221_ai1_release import load_json, read_file, require, sha
from lib.v221_tep_runtime import unpack

ROOT = Path(__file__).resolve().parents[1]
REPO = "hashburst/tep"
VERSION = "1.0.1-mainnet-observer"
INNER = f"tep-v{VERSION}.tar.gz"
BUNDLE = f"tep-v{VERSION}-bundle.tar.gz"
SOURCE = "7fe17c1b9cf8ea0373496af3e75d0afcd53f5e81"


def candidate_pin():
    lock = load_json((ROOT / "distribution/v221-artifact-lock.json").read_bytes())
    p = lock["tep_observer_candidate"]
    require(lock["activation_authorized"] is False
            and p["repository"] == REPO and p["tag"] == "v" + VERSION
            and p["asset"] == BUNDLE and p["source_commit"] == SOURCE
            and p["state"] == "ci_candidate_not_admitted_as_release"
            and p["scope"] == "checkpoint-observer"
            and p["production_activation_authorized"] is False
            and re.fullmatch(r"[a-f0-9]{64}", p["sha256"]),
            "TEP observer candidate lock mismatch")
    require(sum(a["repository"] == REPO for a in lock["assets"]) == 1
            and next(a for a in lock["assets"] if a["repository"] == REPO)["tag"] == "v1.0.0-mainnet",
            "legacy TEP release binding changed")
    return p


def verify_candidate(bundle):
    pin = candidate_pin()
    raw = read_file(bundle)
    require(sha(raw) == pin["sha256"], "TEP observer candidate digest mismatch")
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


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    args = parser.parse_args()
    verify_candidate(args.bundle)
    print("V221_TEP_MERGED_OBSERVER_CANDIDATE_BYTES=PASS")
    print("V221_TEP_OBSERVER_INDEPENDENT_ATTESTATION=NOT_TESTED")
    print("V221_TEP_OBSERVER_OFFICIAL_RELEASE_BINDING=HOLD")
    print("V221_ONE_PASS_RELEASE_AUTHORIZED=NO")
