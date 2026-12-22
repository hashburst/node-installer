"""Acceptance of the signed Node package on disposable Linux state only.

No real enrollment, production service, network or mining operations.
The rollback predecessor is the verified v0.2.1 source, not a fake directory.
"""
import hashlib
import io
import json
import os
import secrets
import socket
import sqlite3
import stat
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

from lib.v221_ai1_release import load_json, read_file, require, sha
from lib.v221_node_runtime import install_node
from lib.v221_node_signature import verify, PIN

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "2a92da168bd64a274aa5fe0bdd34c351d441c424"
PREDECESSOR = "4d04740714a29d58e3aaf78f5c3adb2c957bce11"
ARCHIVE = "HashBurst-Node-v0.2.2.tar.gz"
ENROLLMENT = "vendor/enrollment/HashBurst-Enrollment-0.2.0-dev3.zip"
ENROLLMENT_SHA = "9c6ba3434f5a14dee2bb7bdd8e1b6e87f44418a47e03a0437feda147521ccd73"
PATH = "/usr/sbin:/usr/bin:/sbin:/bin"


def verified_package(cache):
    cache = Path(cache)
    lock = load_json((ROOT / "distribution/v221-artifact-lock.json").read_bytes())
    comp = load_json((ROOT / "distribution/HASHBURST-NODE-INSTALLER-V2.2.1-COMPOSITION.json").read_bytes())
    entries = [a for a in lock["assets"] if a["repository"] == "hashburst/node"]
    require(lock["activation_authorized"] is False and len(entries) == 1, "Node lock mismatch")
    entry, component = entries[0], comp["components"]["node"]
    require(entry["tag"] == component["release"] == "v0.2.2"
            and entry["source_commit"] == component["source_commit"] == SOURCE
            and component["public_key_der_sha256"] == PIN and entry["asset"] == ARCHIVE
            and entry["sha256"] == component["archive_sha256"], "Node composition mismatch")
    payload = verify(cache, SOURCE, "v0.2.2")
    require(payload["assets"][ARCHIVE] == entry["sha256"], "Node signed asset mismatch")
    manifest = load_json(read_file(cache/"manifest.json"))
    provenance = load_json(read_file(cache/"provenance.json"))
    require(manifest["schema"] == "hashburst-node-release-manifest-v1"
            and manifest["artifact"] == ARCHIVE and manifest["release"] == "v0.2.2"
            and manifest["source_commit"] == SOURCE and manifest["sha256"] == entry["sha256"]
            and manifest["size"] == (cache/ARCHIVE).stat().st_size
            and manifest["signature_required"] is True
            and manifest["automatic_production_apply"] is False, "Node release manifest mismatch")
    require(provenance["schema"] == "hashburst-node-release-provenance-v1"
            and provenance["source_repository"] == "https://github.com/hashburst/node"
            and provenance["source_commit"] == SOURCE and provenance["artifact_sha256"] == entry["sha256"]
            and provenance["sbom_sha256"] == payload["assets"]["sbom.cdx.json"]
            and provenance["signature_required"] is True, "Node provenance mismatch")
    return payload


def extract_enrollment(raw, target):
    """The ZIP is pinned to the official Node source SHA; verify all file hashes."""
    require(sha(raw) == ENROLLMENT_SHA, "enrollment vendor digest mismatch")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        files = {}
        total = 0
        for member in z.infolist():
            name = member.filename
            p = PurePosixPath(name)
            mode = (member.external_attr >> 16) & 0xFFFF
            require(not p.is_absolute() and ".." not in p.parts and "\\" not in name
                    and name == p.as_posix() and not member.is_dir()
                    and (stat.S_IFMT(mode) in (0, stat.S_IFREG))
                    and name not in files and len(files) < 64, "unsafe enrollment member")
            total += member.file_size
            require(total <= 1024*1024, "enrollment expanded size limit")
            data = z.read(member)
            require(len(data) == member.file_size, "enrollment size mismatch")
            files[name] = data
    checksums = {}
    for line in files["SHA256SUMS"].decode().splitlines():
        digest, name = line.split("  ", 1)
        require(name not in checksums and name in files and sha(files[name]) == digest,
                "enrollment member digest mismatch")
        checksums[name] = digest
    require(set(checksums) == set(files)-{"SHA256SUMS"}, "enrollment inventory mismatch")
    target.mkdir(mode=0o700)
    for name in ("hb_enroll.py", "identity.py", "enrollment.py", "wire.py"):
        (target/name).write_bytes(files[name])
        (target/name).chmod(0o600)
    return target/"hb_enroll.py"


def checked_source(path, expected):
    path = Path(path).resolve(strict=True)
    cmd = ["git", "-c", "safe.directory="+str(path), "-C", str(path)]
    env = {"PATH": PATH, "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null"}
    def git(*args):
        return subprocess.check_output(cmd+list(args), env=env, stderr=subprocess.DEVNULL, timeout=20)
    require(git("rev-parse", "HEAD").decode().strip() == expected
            and not git("status", "--porcelain", "--untracked-files=all"),
            "Node source checkout mismatch")
    return path, git


def isolated():
    require(os.geteuid() == 0 and socket.if_nameindex() == [(1, "lo")],
            "Node installation acceptance needs disposable root loopback namespace")


def tree_snapshot(root):
    root = Path(root)
    result = {}
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root).as_posix()
        require(not path.is_symlink(), "unexpected state or release symlink")
        mode = stat.S_IMODE(path.stat().st_mode)
        if path.is_file():
            result[relative] = (mode, sha(path.read_bytes()))
        elif path.is_dir():
            result[relative] = (mode, None)
        else:
            raise ValueError("unexpected state member")
    return result


def cli(script, args, *, password=None, repeat=False, src=None, expected_rc=0, label="cli"):
    """Drive the real interactive CLI over a private PTY; never echo or log secrets."""
    import pexpect
    env = {"PATH": PATH, "LANG": "C.UTF-8", "HOME": str(script.parent),
           "PYTHONDONTWRITEBYTECODE": "1"}
    if src is not None:
        env["PYTHONPATH"] = str(src)
    child = pexpect.spawn(sys.executable, ["-B", str(script)]+list(map(str,args)),
                          cwd=str(script.parent), env=env, encoding="utf-8",
                          echo=False, timeout=25)
    chunks, prompts = [], 0
    try:
        while True:
            result = child.expect([r"Passphrase della chiave locale \(minimo 16 caratteri\): ",
                                   r"Ripeti la passphrase: ", pexpect.EOF])
            chunks.append(child.before)
            if result == 2:
                break
            prompts += 1
            require(password is not None and prompts <= (2 if repeat else 1),
                    "unexpected private CLI prompt: "+label)
            child.sendline(password)
        child.close()
        require(child.exitstatus == expected_rc and child.signalstatus is None,
                "unexpected CLI exit status: "+label+" rc="+str(child.exitstatus))
        require(prompts == (2 if repeat else (1 if password is not None else 0)),
                "private CLI prompt count mismatch: "+label)
        output = "".join(chunks)
        if expected_rc not in (0, 3):
            return None
        start = output.find("{")
        require(start >= 0, "CLI JSON absent: "+label)
        data, _ = json.JSONDecoder().raw_decode(output[start:])
        return data
    finally:
        if child.isalive():
            child.close(force=True)


def init_identity(enroll, root, role, password):
    state = root/role
    public = root/(role+"-public.json")
    report = root/(role+"-report.json")
    status = cli(enroll, ["init", "--role", role, "--state", state,
                           "--public-out", public, "--report", report],
                 password=password, repeat=True, label=role+" init")
    require(status["identity_persistent"] is True and status["private_key_encrypted"] is True
            and status["identity_reopened_and_verified"] is True
            and status["created_new_identity"] is True and status["network_calls"] == 0,
            "official enrollment init failed")
    require(stat.S_IMODE((state/"private-key.pem").stat().st_mode) == 0o600,
            "private identity permissions")
    return state, public


def node_cli(release, args, **kwargs):
    return cli(release/"hb_node.py", args, src=release/"src", **kwargs)


def status(release, state, public, enroll, password):
    data = node_cli(release, ["status", "--state-path", state, "--node-public", public,
                        "--enrollment-cli", enroll, "--enrollment-python", sys.executable],
                   password=password, label="status")
    require(data["schema"] == "hb-node-runtime-status-v1"
            and data["node_id"] == load_json(public.read_bytes())["key_id"]
            and data["identity"]["state_path"] == str(state)
            and data["identity"]["state_path_source"] == "cli"
            and data["identity"]["persistent"] is True
            and data["identity"]["encrypted"] is True
            and data["identity"]["enrollment_confirmed"] is False
            and data["control_plane"]["production_apply"] is False
            and data["safety"] == {"network_calls": 0, "miner_configuration_modified": False,
                                   "history_or_policy_modified": False}, "Node runtime status boundary")
    return data


def package_run(source, name, runtime, state, rc=0):
    script = source/"packaging"/name
    require(script.is_file() and not script.is_symlink(), "official package script missing")
    result = subprocess.run(["/bin/sh", str(script), str(runtime)], cwd=source,
                            env={"PATH": PATH, "HB_NODE_STATE": str(state),
                                 "PYTHONDONTWRITEBYTECODE":"1"},
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)
    require(result.returncode == rc, "official package operation failed: "+name+" rc="+str(result.returncode))


def verify_installed(source, release):
    for name in ("hb_node.py", "src", "config", "schemas", "release"):
        src, dst = source/name, release/name
        if src.is_file():
            require(src.read_bytes() == dst.read_bytes(), "installed byte mismatch")
        else:
            # Git checkout modes and verified archive modes may differ; compare
            # exact copied contents and all file/directory permissions.
            require(tree_snapshot(src) == tree_snapshot(dst), "installed tree mismatch")


def journal_rows(path):
    with sqlite3.connect(path.as_uri()+"?mode=ro", uri=True) as db:
        return db.execute("SELECT intent_id,intent_sha256,consumed_at FROM consumed_intents ORDER BY intent_id").fetchall()


def run_acceptance(cache, official_source, predecessor):
    isolated()
    verified_package(cache)
    official, git = checked_source(official_source, SOURCE)
    prior, _ = checked_source(predecessor, PREDECESSOR)
    with tempfile.TemporaryDirectory(prefix="hb-node-v022-isolated-") as directory:
        root = Path(directory)
        os.umask(0o077)
        enroll = extract_enrollment(git("show", SOURCE+":"+ENROLLMENT), root/"enroll")
        prepared = root/"prepared"
        subprocess.run([sys.executable, str(ROOT/"bin/hb-v221-prepare"), "--cache", str(cache),
                        "--target", str(prepared)], check=True, stdout=subprocess.DEVNULL, timeout=60)
        source = prepared/"node"/"HashBurst-Node-v0.2.2"
        require(source.is_dir() and not source.is_symlink(), "prepared signed Node package missing")
        runtime, state = root/"runtime", root/"state"
        state.mkdir(mode=0o700)
        identities = state/"identities"
        identities.mkdir(mode=0o700)
        npw, cpw = secrets.token_hex(32), secrets.token_hex(32)
        ns, np = init_identity(enroll, identities, "node", npw)
        cs, cp = init_identity(enroll, identities, "controller", cpw)
        identity_before = tree_snapshot(identities)

        # Real official predecessor tag source; v0.2.0 distribution remains
        # unauthorized. Install only in this disposable sandbox.
        package_run(prior, "install-v0.2.1.sh", runtime, state)
        previous = runtime/"releases/v0.2.1"
        require((runtime/"current").resolve() == previous, "predecessor selection failed")
        verify_installed(prior, previous)
        previous_before = tree_snapshot(previous)
        status(previous, ns, np, enroll, npw)
        journal = state/"control"/"anti-replay.sqlite"
        output = root/"output"
        output.mkdir(mode=0o700)

        def create(release, name, ttl=300):
            path = output/(name+".json")
            node_cli(release, ["intent-create", "--state", cs, "--controller-public", cp,
                "--node-public", np, "--out", path, "--ttl", ttl],
                password=cpw, label="intent create")
            return path

        def process(release, intent, name, reason, rc):
            path = output/(name+".json")
            node_cli(release, ["intent-process", "--state", ns, "--node-public", np,
              "--controller-public", cp, "--intent", intent, "--journal", journal, "--out", path],
              password=npw, expected_rc=rc, label="intent process")
            verified = node_cli(release, ["result-verify", "--controller-public", cp,
                "--node-public", np, "--result", path], label="result verify")
            require(verified["result"] == ("ACK" if rc == 0 else "NACK")
                    and verified["reason"] == reason and verified["production_apply"] is False
                    and verified["network_calls"] == 0 and verified["miner_configuration_modified"] is False
                    and verified["history_or_policy_modified"] is False
                    and verified["intent_sha256"] == sha(intent.read_bytes()), "signed result mismatch")
            return verified

        first = create(previous, "prior-intent")
        process(previous, first, "prior-ack", "accepted_read_only_probe", 0)
        prior_rows = journal_rows(journal)
        require(len(prior_rows) == 1, "initial journal not persisted")
        prior_state = tree_snapshot(state)
        current = install_node(source, runtime, state, version="v0.2.2")
        installed = current.resolve()
        require(installed == runtime/"releases/v0.2.2" and tree_snapshot(state) == prior_state,
                "upgrade modified persistent state")
        verify_installed(source, installed)
        installed_before = tree_snapshot(installed)
        policy = load_json((installed/"release/production-policy-v0.2.2.json").read_bytes())
        require(policy["automatic_production_apply"] is False and policy["production_apply_eligible"] is False,
                "production apply policy violation")
        live_status = status(installed, ns, np, enroll, npw)
        process(installed, first, "upgrade-replay", "replay_detected", 3)
        second = create(installed, "new-intent")
        process(installed, second, "new-ack", "accepted_read_only_probe", 0)
        expired = create(installed, "expired-intent", ttl=-60)
        process(installed, expired, "expired-nack", "intent_expired_or_not_yet_valid", 3)
        tampered = output/"tampered.json"
        wrong = load_json(second.read_bytes())
        wrong["payload"]["production_apply"] = True
        tampered.write_text(json.dumps(wrong))
        process(installed, tampered, "tampered-nack", "invalid Ed25519 control signature", 3)
        rows = journal_rows(journal)
        require(len(rows) == 2 and all(r in rows for r in prior_rows), "journal continuity mismatch")
        require(tree_snapshot(identities) == identity_before, "identity state modified")
        before_rollback = tree_snapshot(state)
        # Interruption fixture verifies official rollback refuses crossing a
        # pending operation. Remove only this disposable test fixture.
        pending = state/"exploration"/"explore-acceptance"
        pending.mkdir()
        (pending/"pre-state.json").write_text("{}")
        pending_before = tree_snapshot(state)
        package_run(source, "rollback-v0.2.2.sh", runtime, state, rc=5)
        require(current.resolve() == installed and tree_snapshot(state) == pending_before,
                "blocked rollback modified state")
        (pending/"pre-state.json").unlink()
        pending.rmdir()
        require(tree_snapshot(state) == before_rollback, "fixture cleanup mutated state")
        package_run(source, "rollback-v0.2.2.sh", runtime, state)
        require(current.resolve() == previous and tree_snapshot(state) == before_rollback,
                "rollback mutated persistent state")
        status(previous, ns, np, enroll, npw)
        process(previous, second, "rollback-replay", "replay_detected", 3)
        require(journal_rows(journal) == rows and tree_snapshot(state) == before_rollback,
                "anti-replay or identity changed after rollback")
        require(tree_snapshot(previous) == previous_before and tree_snapshot(installed) == installed_before,
                "release tree modified during acceptance")
        # A re-install of an existing release is refused by the official script.
        # It must leave the rolled-back selection and state untouched.
        package_run(source, "install-v0.2.2.sh", runtime, state, rc=4)
        require(current.resolve() == previous and tree_snapshot(state) == before_rollback,
                "duplicate install modified selection or state")
        metadata_ok = (live_status["version"] == "0.2.2"
                       and live_status["control_plane"]["signed_intents"] is True)
        return metadata_ok, live_status["version"], live_status["control_plane"]["signed_intents"]
