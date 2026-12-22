"""Verify the official nested TEP bundle; exercise only its isolated testnet peer.

The published bundle contains a testnet peer executable, not an authorized
production node configuration. No federation, genesis mutation or enrollment.
"""
import contextlib
import hashlib
import http.client
import io
import os
import re
import secrets
import socket
import stat
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path, PurePosixPath

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from lib.v221_ai1_release import load_json, read_file, require, sha

ROOT = Path(__file__).resolve().parents[1]
REPO = "hashburst/tep"
TAG = "v1.0.0-mainnet"
SOURCE = "e9b47d28114d2c4dc7d622c1b9f2efbbd8fbbb52"
BUNDLE = "tep-v1.0.0-mainnet-bundle.tar.gz"
INNER = "tep-v1.0.0-mainnet.tar.gz"
PEER = "tools/testnet_peer_v040.py"
OUTER = {INNER, "sbom.spdx.json", "provenance.json", "release-manifest.json"}
MAX = 16 * 1024 * 1024
NODE_DOMAIN = b"HB-TEP-TESTNET-NODE-v1\x00"
CHALLENGE_DOMAIN = b"HB-TEP-TESTNET-CHALLENGE-v1\x00"


def unpack(raw):
    """Bounded in-memory tar parser, rejecting links and ambiguous names."""
    require(len(raw) <= MAX, "TEP archive size limit")
    files, seen, total = {}, set(), 0
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as archive:
        for member in archive:
            name = member.name
            require(not name.startswith("/") and "\\" not in name
                    and ".." not in name.split("/"), "unsafe TEP member")
            relative = PurePosixPath(name).as_posix()
            require(relative not in seen and len(seen) < 1024
                    and (member.isfile() or member.isdir()), "ambiguous TEP member")
            seen.add(relative)
            if member.isdir():
                continue
            require(relative != "." and all(re.fullmatch(r"[A-Za-z0-9._-]+", part)
                    and not part.startswith(".") for part in PurePosixPath(relative).parts),
                    "unsafe TEP file name")
            total += member.size
            require(0 <= member.size <= MAX and total <= MAX, "TEP expanded size limit")
            with archive.extractfile(member) as stream:
                data = stream.read(member.size + 1)
            require(len(data) == member.size, "TEP member length mismatch")
            files[relative] = data
    return files


def verify_release(cache):
    """Return exact official inner source files, digest- and inventory-bound."""
    lock = load_json((ROOT / "distribution/v221-artifact-lock.json").read_bytes())
    comp = load_json((ROOT / "distribution/HASHBURST-NODE-INSTALLER-V2.2.1-COMPOSITION.json").read_bytes())
    entries = [a for a in lock["assets"] if a["repository"] == REPO]
    require(lock["activation_authorized"] is False and len(entries) == 1, "TEP lock mismatch")
    entry, component = entries[0], comp["components"]["tep"]
    require(entry["asset"] == BUNDLE and entry["tag"] == component["release"] == TAG
            and component["repository"] == REPO and component["source_commit"] == SOURCE,
            "TEP source and version mismatch")
    raw = read_file(Path(cache) / BUNDLE)
    require(sha(raw) == entry["sha256"], "TEP bundle digest mismatch")
    outer = unpack(raw)
    require(set(outer) == OUTER, "TEP outer member set mismatch")
    manifest = load_json(outer["release-manifest.json"])
    require(manifest == {
        "artifact": INNER, "artifact_sha256": sha(outer[INNER]),
        "sbom_sha256": sha(outer["sbom.spdx.json"]),
        "provenance_sha256": sha(outer["provenance.json"]),
        "source_commit": SOURCE, "version": TAG.removeprefix("v")
    }, "TEP release manifest mismatch")
    provenance = load_json(outer["provenance.json"])
    require(provenance == {
        "builder": "github-actions-oidc", "repository": REPO,
        "schema": "hb-tep-provenance-v1", "source_commit": SOURCE,
        "workflow": "v100-g5-signed-bundle.yml"
    }, "TEP provenance mismatch")
    sbom = load_json(outer["sbom.spdx.json"])
    require(sbom["spdxVersion"] == "SPDX-2.3" and sbom["name"] == "HashBurst-TEP-v1.0.0-mainnet"
            and sbom["documentNamespace"] == "https://github.com/" + REPO + "/sbom/" + SOURCE,
            "TEP SBOM identity mismatch")
    files = unpack(outer[INNER])
    expected = {}
    for item in sbom["files"]:
        name = item["fileName"]
        require(name in files and name not in expected and item["checksums"] == [
            {"algorithm": "SHA256", "checksumValue": sha(files[name])}
        ], "TEP SBOM digest mismatch")
        expected[name] = True
    require(set(files) == set(expected) and PEER in files, "TEP SBOM inventory mismatch")
    return files


def isolated():
    require(socket.if_nameindex() == [(1, "lo")], "TEP runtime requires loopback-only network namespace")
    require(os.geteuid() != 0, "TEP runtime must be unprivileged")


def request(port, path, body=None, status=200):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
    try:
        conn.request("GET" if body is None else "POST", path,
                     body=body, headers={"Content-Type": "application/json"})
        response = conn.getresponse()
        require(response.status == status, "unexpected TEP HTTP status")
        raw = response.read(65537)
        require(len(raw) <= 65536, "TEP response too large")
        return load_json(raw)
    finally:
        conn.close()


def verify_challenge(health, proof, nonce):
    require(health.get("ok") is True and health.get("profile") == "v0.4.0-testnet",
            "TEP testnet health profile mismatch")
    key = bytes.fromhex(health["public_key"])
    node = hashlib.sha3_256(NODE_DOMAIN + key).digest()
    require(len(nonce) == len(key) == 32 and health["node_id"] == node.hex()
            and proof["public_key"] == key.hex() and proof["node_id"] == node.hex()
            and proof["challenge"] == nonce.hex(), "TEP challenge binding mismatch")
    Ed25519PublicKey.from_public_bytes(key).verify(bytes.fromhex(proof["signature"]),
                                                    CHALLENGE_DOMAIN + node + nonce)
    return node.hex()


@contextlib.contextmanager
def _peer(script, state, *, with_port=False):
    isolated()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    proc = subprocess.Popen([sys.executable, "-I", "-B", str(script), "--listen", "127.0.0.1",
                             "--port", str(port), "--state", str(state)],
                            cwd=script.parent, env={"LANG": "C.UTF-8"},
                            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        until = time.monotonic() + 10
        while True:
            require(proc.poll() is None and time.monotonic() < until, "TEP peer startup failed")
            try:
                health = request(port, "/health")
                break
            except OSError:
                time.sleep(0.1)
        nonce = secrets.token_bytes(32)
        proof = request(port, "/challenge", ('{"challenge":"'+nonce.hex()+'"}').encode())
        node = verify_challenge(health, proof, nonce)
        require(request(port, "/challenge", b'{"challenge":"00"}', 400).get("error"),
                "TEP accepted invalid nonce")
        require(request(port, "/genesis") == {"node_id": node, "bound": False},
                "unexpected TEP production binding")
        require(proc.poll() is None, "TEP peer exited")
        yield (node, port) if with_port else node
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


def isolated_probe(cache):
    """Real bundled peer, disposable state, signed health and restart continuity."""
    isolated()
    files = verify_release(cache)
    with tempfile.TemporaryDirectory(prefix="hb-tep-isolated-") as directory:
        root = Path(directory)
        runtime = root / "runtime"
        runtime.mkdir(mode=0o700)
        script = runtime / "peer.py"
        script.write_bytes(files[PEER])
        script.chmod(0o500)
        first, second = root / "state-a", root / "state-b"
        first.mkdir(mode=0o700)
        second.mkdir(mode=0o700)
        with _peer(script, first) as node:
            key = first / "testnet-ed25519.key"
            require(stat.S_IMODE(key.stat().st_mode) == 0o600 and not key.is_symlink(),
                    "TEP private identity mode mismatch")
            before = sha(key.read_bytes())
        with _peer(script, first) as restarted:
            require(node == restarted and sha(key.read_bytes()) == before,
                    "TEP identity restart continuity mismatch")
        with _peer(script, second) as separate:
            require(node != separate, "TEP separate state reused identity")
        require(set(p.name for p in first.iterdir()) == set(p.name for p in second.iterdir())
                == {"testnet-ed25519.key"}, "unexpected TEP persistent writes")
        require(script.read_bytes() == files[PEER] and set(p.name for p in runtime.iterdir()) == {"peer.py"},
                "TEP executable modified")
