"""Consume the exact released AI1 shadow executable; never activate a miner."""
import hashlib
import hmac
import io
import json
import os
import sqlite3
import stat
import subprocess
import sys
import tarfile
import tempfile
import time
from contextlib import closing
from pathlib import Path, PurePosixPath

from lib.v221_legacy_contract import unique_object

ROOT = Path(__file__).resolve().parents[1]
MAX_FILE = 16 * 1024 * 1024
MAX_HISTORY = 128 * 1024 * 1024
STEM = "HashBurst-Mining-Accelerator-0.1.4"
MANIFEST = STEM + ".manifest.json"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    # The official accelerator uses this exact serialization for profile and
    # worker identity digests. Never silently normalize algorithm or pool text.
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def load_json(raw):
    def invalid(_):
        raise ValueError("invalid JSON number")
    try:
        return json.loads(raw, object_pairs_hook=unique_object, parse_constant=invalid)
    except (UnicodeError, json.JSONDecodeError):
        raise ValueError("invalid JSON") from None


def read_file(path, *, private=False, maximum=MAX_FILE):
    path = Path(path)
    if private:
        check_private(path)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        st = os.fstat(stream.fileno())
        require(stat.S_ISREG(st.st_mode) and st.st_size <= maximum, "invalid bounded file")
        if private:
            require(st.st_uid == os.geteuid() and not st.st_mode & 0o077, "private file required")
        data = stream.read(maximum + 1)
        require(len(data) <= maximum, "file exceeds limit")
        return data


def check_private(path):
    path = Path(path).absolute()
    parent = path.parent
    require(parent.resolve(strict=True) == parent and parent.is_dir()
            and parent.stat().st_uid == os.geteuid() and not parent.stat().st_mode & 0o077,
            "private operator directory required")
    st = path.lstat()
    require(stat.S_ISREG(st.st_mode) and st.st_uid == os.geteuid() and not st.st_mode & 0o077,
            "private operator file required")


def pins():
    lock = load_json((ROOT / "distribution/v221-artifact-lock.json").read_bytes())
    comp = load_json((ROOT / "distribution/HASHBURST-NODE-INSTALLER-V2.2.1-COMPOSITION.json").read_bytes())
    items = [item for item in lock["assets"] if item["repository"] == "hashburst/mining-accelerator"]
    require(lock["activation_authorized"] is False and len(items) == 1, "AI1 lock mismatch")
    asset, component = items[0], comp["components"]["ai1"]
    require(asset["tag"] == component["release"] == "v0.1.4"
            and asset["asset"] == STEM + ".tar.gz"
            and asset["sha256"] == component["archive_sha256"]
            and component["repository"] == asset["repository"], "AI1 composition mismatch")
    return asset, component


def verify_release(cache):
    """Return verified source bytes, never execute a mutable extracted tree."""
    asset, component = pins()
    raw_archive = read_file(Path(cache) / asset["asset"])
    raw_manifest = read_file(Path(cache) / MANIFEST)
    require(sha(raw_archive) == asset["sha256"] and sha(raw_manifest) == component["manifest_sha256"],
            "AI1 release byte digest mismatch")
    manifest = load_json(raw_manifest)
    require(manifest["schema"] == "hashburst-mining-accelerator-release-manifest-v1"
            and manifest["version"] == "0.1.4" and manifest["mode"] == "shadow"
            and manifest["apply_supported"] is False, "AI1 release manifest mismatch")
    expected = manifest["files"]
    require(isinstance(expected, dict) and "accelerator.py" in expected and len(expected) <= 128,
            "AI1 manifest files invalid")
    files = {}
    total = 0
    with tarfile.open(fileobj=io.BytesIO(raw_archive), mode="r:gz") as archive:
        for member in archive:
            parts = PurePosixPath(member.name).parts
            require(member.isfile() and parts and parts[0] == STEM and ".." not in parts,
                    "AI1 unsafe archive member")
            relative = "/".join(parts[1:])
            require(relative in expected and relative not in files and member.size <= MAX_FILE,
                    "AI1 unexpected or duplicate member")
            total += member.size
            require(total <= MAX_FILE, "AI1 archive expanded limit")
            raw = archive.extractfile(member).read(member.size + 1)
            require(len(raw) == member.size and sha(raw) == expected[relative], "AI1 member digest mismatch")
            files[relative] = raw
    require(set(files) == set(expected), "AI1 missing archive members")
    return files


def _snapshot_history(history, destination):
    history = Path(history).absolute()
    check_private(history)
    for extra in ("-wal", "-shm"):
        path = Path(str(history) + extra)
        if path.exists() or path.is_symlink():
            check_private(path)
    require(history.stat().st_size <= MAX_HISTORY, "AI1 history size limit")
    deadline = time.monotonic() + 10
    def progress(_status, remaining, total):
        require(time.monotonic() < deadline and total * page_size <= MAX_HISTORY,
                "AI1 history snapshot limit")
    with closing(sqlite3.connect(history.as_uri() + "?mode=ro", uri=True, timeout=3)) as src:
        src.execute("PRAGMA query_only=ON")
        src.execute("PRAGMA trusted_schema=OFF")
        page_size = src.execute("PRAGMA page_size").fetchone()[0]
        require(src.execute("PRAGMA page_count").fetchone()[0] * page_size <= MAX_HISTORY,
                "AI1 history size limit")
        with closing(sqlite3.connect(destination)) as dst:
            src.backup(dst, pages=64, progress=progress, sleep=0.05)
    with closing(sqlite3.connect(destination)) as db:
        db.execute("PRAGMA trusted_schema=OFF")
        require(db.execute("PRAGMA quick_check").fetchall() == [("ok",)], "AI1 history corrupt")
        rows = db.execute("SELECT id,salt FROM local_identity").fetchall()
        require(len(rows) == 1 and rows[0][0] == 1 and isinstance(rows[0][1], bytes)
                and len(rows[0][1]) == 32, "AI1 history identity invalid")
        return rows[0][1]


def recommend(cache, history, policy, market, identity):
    """Run official CLI against a read-only snapshot of private local history.

    Caller supplies measured historical data and current market observation.
    No synthetic telemetry or remote retrieval is performed by this adapter.
    """
    require(isinstance(identity, (list, tuple)) and len(identity) == 3
            and all(isinstance(x, str) and 0 < len(x) <= 256 for x in identity),
            "AI1 worker identity incomplete")
    files = verify_release(cache)
    with tempfile.TemporaryDirectory(prefix="hb-ai1-") as directory:
        root = Path(directory)
        script = root / "accelerator.py"
        script.write_bytes(files["accelerator.py"])
        salt = _snapshot_history(history, root / "history.sqlite")
        worker = hmac.new(salt, canonical(list(identity)), hashlib.sha256).hexdigest()
        (root / "policy.json").write_bytes(canonical(policy))
        (root / "market.json").write_bytes(canonical(market))
        try:
            subprocess.run([sys.executable, "-I", "-B", str(script), "recommend",
                            "--db", str(root / "history.sqlite"), "--policy", str(root / "policy.json"),
                            "--market", str(root / "market.json"), "--out", str(root / "report.json")],
                           cwd=root, env={"LANG": "C.UTF-8"}, stdin=subprocess.DEVNULL,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True, timeout=45)
        except (OSError, subprocess.SubprocessError):
            raise ValueError("official AI1 shadow execution failed") from None
        report = load_json(read_file(root / "report.json"))
    require(report.get("schema") == "hashburst-accelerator-shadow-v1"
            and report.get("mode") == "shadow" and report.get("apply_supported") is False
            and report.get("policy_sha256") == sha(canonical(policy))
            and report.get("market_observation_sha256") == sha(canonical(market)),
            "AI1 report provenance mismatch")
    return worker, report
