"""Reconcile a retained, completed nine-role host test without restarting it.

The result is a scope-limited evidence receipt, not a release authorization.
No private key, runtime provisioning, live connection or systemd write is used.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

ACCEPTED = "7151485510e06492767171b893e4440b17e20184"
TEP_DIGEST = "2a8572ceacb0e71e7100cb63fdab52994ec611ece4c086dff0067ef8167ca74e"
HVM_DIGEST = "180c95e92d150cec96e08fc03a938e3c3bd6f903a7e08666df1ffcc6c3a6f296"
ROLES = ("hvm-mainnet-observer", "tep-canonical-checkpoint-observer", "node",
         "tep-testnet", "hm1", "ai1-shadow", "hb-files", "aggregator", "webapp")
REQUIRED = {
    "V221_HVM_OFFICIAL_SIGNED_RUNTIME_BOUND": "PASS",
    "V221_HVM_IDENTITY_HELPER_SOURCE_BOUND": "PASS",
    "V221_TEP_CANONICAL_OBSERVER_RELEASE_BOUND": "PASS",
    "V221_TEP_OBSERVER_OFFICIAL_RELEASE_BYTES": "PASS",
    "V221_ARTIFACT_DIGESTS": "PASS",
    "V221_HVM_NATIVE_REPLAY": "PASS",
    "V221_ISOLATED_NINE_ROLE_LIFECYCLE": "PASS",
    "V221_FULLNODE_ISOLATED_HOST_START_STOP_ROLLBACK": "PASS",
    "V221_SAME_RELEASE_GENERATION_CONTINUITY": "PASS",
    "V221_REAL_BIND_FAILURE_ROLLBACK": "PASS",
    "V221_PREEXISTING_HASHBURST_SYSTEMD_CONTINUITY": "PASS",
    "R4_MAINNET_HOST_EXIT": "0",
    "V221_HVM_CONNECTED_MAINNET": "NOT_TESTED",
    "V221_TEP_LIVE_FEDERATION": "NOT_TESTED",
    "V221_FULLNODE_HOST_LIFECYCLE_ACCEPTANCE": "HOLD",
    "V221_ONE_PASS_RELEASE_AUTHORIZED": "NO",
    "PRODUCTION_ACTIVATION": "NO",
}

def read(path, limit=32*1024*1024):
    path = Path(path)
    if path.is_symlink() or not path.is_file() or path.stat().st_size > limit:
        raise ValueError("missing, unsafe or excessive evidence file")
    return path.read_bytes()

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def markers(raw):
    found = {}
    for line in raw.decode("utf-8").splitlines():
        # A terminal control sequence or extra whitespace is not a marker.
        match = re.fullmatch(r"([A-Z0-9_]+)=([A-Z0-9_]+)", line)
        if match and match[1] in REQUIRED:
            found.setdefault(match[1], set()).add(match[2])
    if any(found.get(k) != {v} for k, v in REQUIRED.items()):
        raise ValueError("missing or conflicting host marker")
    return dict(REQUIRED)

def expected_events():
    events = []
    def start(g, count=len(ROLES)):
        for role in ROLES[:count]:
            events.extend([["start-intent", role, g], ["healthy", role, g]])
    def stop(count=len(ROLES)):
        for role in reversed(ROLES[:count]):
            events.extend([["stop-intent", role], ["stopped", role]])
    start("one"); stop()
    start("two"); stop()
    start("failed", len(ROLES)-1)
    events.append(["start-intent", ROLES[-1], "failed"])
    stop(len(ROLES)-1)
    start("two"); stop()
    return events

def verify_journal(raw):
    obj = json.loads(raw)
    if (obj.get("schema") != "hb-v221-isolated-lifecycle-v1"
            or obj.get("state") != "STOPPED" or obj.get("current") is not None
            or obj.get("candidate") is not None
            or obj.get("automatic_production_apply") is not False
            or obj.get("events") != expected_events()):
        raise ValueError("nine-role journal transition sequence mismatch")

def check_source(source):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(source), *args], timeout=30)
    if (git("rev-parse", "HEAD").decode().strip() != ACCEPTED
            or git("status", "--porcelain", "--untracked-files=no").strip()):
        raise ValueError("tested Installer source mismatch")
    return git("rev-parse", "HEAD^{tree}").decode().strip()

def reconcile(source, work, log):
    source, work = Path(source), Path(work)
    if not source.is_dir() or source.is_symlink() or not work.is_dir() or work.is_symlink():
        raise ValueError("invalid private evidence directories")
    tree = check_source(source)
    raw = read(log)
    values = markers(raw)
    log_lines = raw.decode("utf-8").splitlines()
    if log_lines.count("R4_MAINNET_PRIVATE_WORKDIR_RETAINED="+str(work.resolve())) != 1:
        raise ValueError("host log does not bind retained work directory")
    before, after = read(work/"before", 1024*1024), read(work/"after", 1024*1024)
    if not before or before != after:
        raise ValueError("pre-existing systemd snapshot continuity mismatch")
    journal = read(work/"root/work/fullnode/journal/lifecycle.json", 1024*1024)
    verify_journal(journal)
    tep = read(work/"tep-v1.0.1-mainnet-observer-bundle.tar.gz")
    hvm = read(work/"root/app/one/hashburst-mainnet", 128*1024*1024)
    if digest(tep) != TEP_DIGEST or digest(hvm) != HVM_DIGEST:
        raise ValueError("retained official runtime digest mismatch")
    for generation in ("two", "failed"):
        if digest(read(work/"root/app"/generation/"hashburst-mainnet", 128*1024*1024)) != HVM_DIGEST:
            raise ValueError("HVM generation digest mismatch")
    return {
        "schema": "hashburst-v221-isolated-host-evidence-v1",
        "tested_commit": ACCEPTED, "tested_tree": tree,
        "scope": "ISOLATED_NINE_ROLE_HOST",
        "isolated_host_lifecycle": "PASS",
        "evidence_digests": {"host_log": digest(raw), "lifecycle_journal": digest(journal),
                             "systemd_snapshot": digest(before)},
        "official_runtime_digests": {"hvm": HVM_DIGEST, "tep_observer": TEP_DIGEST},
        "markers": values, "automatic_production_apply": False,
        "persistent_bootstrap": "NOT_TESTED",
        "connected_hvm_mainnet": "NOT_TESTED", "tep_live_federation": "NOT_TESTED",
        "fullnode_host_lifecycle_acceptance": "HOLD",
        "release_authorized": False,
    }

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--workdir", type=Path, required=True)
    p.add_argument("--log", type=Path, required=True)
    a = p.parse_args()
    try:
        result = reconcile(a.source, a.workdir, a.log)
    except (OSError, ValueError, subprocess.SubprocessError) as err:
        # Never echo the host log, private files or credentials.
        print("V221_R4_FINAL_RETAINED_EVIDENCE=HOLD")
        print("REASON=EVIDENCE_UNAVAILABLE_OR_INVALID")
        raise SystemExit(2)
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))
    print("V221_R4_FINAL_RETAINED_EVIDENCE=PASS")
    print("V221_FULLNODE_HOST_LIFECYCLE_ACCEPTANCE=HOLD")
    print("V221_ONE_PASS_RELEASE_AUTHORIZED=NO")
    print("PRODUCTION_ACTIVATION=NO")
