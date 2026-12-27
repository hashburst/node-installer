"""Offline v2.2.2 signer. Rebuild, match CI and inspect the exact private host run."""
import argparse
import json
import os
from pathlib import Path
import re
import tempfile

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from lib import v221_persistent_bootstrap as host
from lib import v221_r4_final_evidence as isolated
from lib import v221_technical_release as history
from lib import v222_release as r
from lib.v221_legacy_contract import unique_object
from lib.v221_technical_release import private_read, require


def read_json(raw):
    return json.loads(raw, object_pairs_hook=unique_object)


def verify_prior(raw):
    prior = read_json(raw.splitlines()[0])
    require(prior.get("schema") == "hashburst-v221-isolated-host-evidence-v1"
            and prior.get("tested_commit") == isolated.ACCEPTED
            and prior.get("tested_tree") == "ad8d9c4c3c26c9b8ed0257becba00f105c75756d"
            and prior.get("markers") == isolated.REQUIRED
            and prior.get("scope") == "ISOLATED_NINE_ROLE_HOST"
            and prior.get("isolated_host_lifecycle") == "PASS"
            and prior.get("release_authorized") is False
            and prior.get("automatic_production_apply") is False, "invalid upstream isolated receipt")


def check_records(commit, logs, controller, status, stage):
    history.markers(logs["stage"], history.STAGE)
    history.markers(logs["acceptance"], history.PERSISTENT)
    verify_prior(logs["isolated"])
    require(stage == {"phase": "STAGED", "source_commit": commit}, "incomplete staging")
    require(controller.get("schema") == "hb-v221-persistent-controller-v1"
            and controller.get("source_commit") == commit
            and controller.get("source_origin") == "RETAINED_ACCEPTANCE"
            and controller.get("phase") == "REMOVED" and controller.get("current") == "two"
            and controller.get("candidate") is None and controller.get("failure") == "WEBAPP_BIND_CONFLICT"
            and controller.get("automatic_production_apply") is False, "wrong host run or incomplete rollback")
    require(status.get("schema") == "hb-v221-persistent-runtime-v1"
            and status.get("phase") == "STOPPED" and status.get("generation") == "two"
            and status.get("active_roles") == 0 and status.get("standby_roles") == ["hm1", "ai1"]
            and status.get("automatic_production_apply") is False
            and re.fullmatch("[a-f0-9]{32}", controller.get("token", ""))
            and status.get("token") == controller["token"]
            and re.fullmatch("[a-f0-9]{64}", controller.get("identity_digest", ""))
            and status.get("identity_digest") == controller["identity_digest"], "runtime status mismatch")


def host_proof(evidence, manifest):
    ws = host.private_root(Path(private_read(evidence/"workspace", 512).decode().strip()))
    runtime = ws/"root"
    logs = {"stage": private_read(evidence/"stage.log"),
            "acceptance": private_read(evidence/"acceptance.log"),
            "isolated": private_read(evidence/"isolated.json"),
            "state": private_read(ws/"controller.json"),
            "status": private_read(runtime/"work/persistent-status.json", owner=65534),
            "transaction": private_read(ws/"stage-transaction.json")}
    state = read_json(logs["state"])
    check_records(manifest["source_commit"], logs, state, read_json(logs["status"]), read_json(logs["transaction"]))
    unit = Path("/etc/systemd/system")/host.unit_name(ws)
    require(not unit.exists() and not unit.is_symlink() and host.sha(ws/"unit.service") == state["unit_sha256"]
            and host.public_inventory(runtime) == state["public_inventory"], "managed unit or inventory mismatch")
    for name, digest in manifest["public_files"].items():
        p = runtime/name
        require(p.resolve() == p and host.sha(p) == digest, "portable input differs from accepted run")
    for name, entry in manifest["files"].items():
        p = runtime/"app/installer"/name
        require(p.resolve() == p and host.sha(p) == entry["sha256"]
                and bool(p.stat().st_mode & 0o111) == (entry["mode"] == "100755"), "staged source differs")
    return dict(schema="hashburst-v222-private-proof-v1", source_commit=manifest["source_commit"],
                source_tree=manifest["source_tree"], archive_sha256=manifest["archive_sha256"],
                public_archive_sha256=manifest["public_archive_sha256"],
                evidence={n: r.sha(b) for n, b in logs.items()}, **r.SCOPE)


def write_once(path, data):
    with path.open("xb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())


def add_signatures(directory, commit, key):
    pub = key.public_key()
    require(isinstance(key, Ed25519PrivateKey) and r.authority.fingerprint(pub) == r.authority.PIN,
            "wrong signing authority")
    release, bootstrap = r.payloads(directory, commit)
    write_once(directory/r.authority.PUBLIC,
               pub.public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))
    for raw, name, sig in ((release, r.authority.PAYLOAD, r.authority.SIG),
                           (bootstrap, r.inputs.RECEIPT, r.inputs.SIG)):
        write_once(directory/name, raw)
        write_once(directory/sig, key.sign(raw))
    r.verify(directory, commit)


def match_ci(ci, rebuilt):
    require(ci.is_dir() and not ci.is_symlink() and {p.name for p in ci.iterdir()} == set(r.UNSIGNED),
            "expected six candidate files only")
    for n in r.UNSIGNED:
        require(r.inputs.sha(ci/n) == r.inputs.sha(rebuilt/n), "CI rebuild differs: " + n)


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("compare", "sign"))
    parser.add_argument("--commit", required=True)
    parser.add_argument("--ci", type=Path, required=True)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--evidence", type=Path)
    parser.add_argument("--key", type=Path)
    parser.add_argument("--out", type=Path)
    a = parser.parse_args()
    require(os.geteuid() == 0, "use the designated signing host")
    require(r.git(r.ROOT, "rev-parse", "refs/remotes/origin/main").decode().strip() == a.commit,
            "signer requires fetched main commit")
    require(not r.git(r.ROOT, "status", "--porcelain", "--untracked-files=all").strip(),
            "use an isolated clean checkout")
    if a.operation == "sign":
        require(a.out and a.key and a.evidence, "output, key and evidence required")
        require(a.out.is_absolute() and a.out.parent.resolve(strict=True) == a.out.parent
                and a.out.parent.stat().st_uid == 0 and not a.out.parent.stat().st_mode & 0o077
                and not a.out.exists() and not a.out.is_symlink(), "new output under private directory required")
    with tempfile.TemporaryDirectory(dir=a.out.parent if a.operation == "sign" else None) as temp:
        rebuilt = Path(temp)/"release"
        manifest = r.build(r.ROOT, a.commit, a.input, rebuilt)
        match_ci(a.ci, rebuilt)
        print("V222_CI_REBUILD_MATCH=PASS")
        if a.operation == "compare":
            return
        proof = host_proof(a.evidence, manifest)
        print("V222_PRIVATE_HOST_REVALIDATED=PASS")
        key = serialization.load_pem_private_key(private_read(a.key, 16384), password=None)
        add_signatures(rebuilt, a.commit, key)
        a.out.mkdir(mode=0o700)
        write_once(a.out/"private-receipt.json", r.canonical(proof))
        rebuilt.rename(a.out/"public")
    print("V222_DUAL_ED25519_SIGNATURE=PASS")
    print("V222_PUBLICATION=NOT_PERFORMED")
    print("PRODUCTION_ACTIVATION=NO")


if __name__ == "__main__":
    main()
