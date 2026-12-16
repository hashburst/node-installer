"""Contract and negative tests; only isolated-probe runs the released peer."""
import hashlib
import io
import json
import os
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from lib import v221_tep_runtime as tep

CACHE = os.environ.get("HB_TEP_RELEASE_CACHE")


def archive(rows):
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w:gz") as t:
        for name, data in rows:
            i = tarfile.TarInfo(name)
            if data is None:
                i.type = tarfile.SYMTYPE
                i.linkname = "/outside"
                t.addfile(i)
            else:
                i.size = len(data)
                t.addfile(i, io.BytesIO(data))
    return out.getvalue()


class Boundaries(unittest.TestCase):
    def test_archive_members(self):
        self.assertEqual(tep.unpack(archive([("./tools/peer.py", b"fixture")])),
                         {"tools/peer.py": b"fixture"})
        for rows in ([("../escape", b"x")], [("/absolute", b"x")], [("link", None)],
                     [("a", b"x"), ("./a", b"y")], [("a\\b", b"x")]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                tep.unpack(archive(rows))

    def test_signed_challenge(self):
        signer = Ed25519PrivateKey.generate()
        key = signer.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
        node = hashlib.sha3_256(tep.NODE_DOMAIN + key).digest()
        nonce = bytes(range(32))
        health = {"ok": True, "profile": "v0.4.0-testnet", "node_id": node.hex(),
                  "public_key": key.hex()}
        proof = {"node_id": node.hex(), "public_key": key.hex(), "challenge": nonce.hex(),
                 "signature": signer.sign(tep.CHALLENGE_DOMAIN+node+nonce).hex()}
        self.assertEqual(tep.verify_challenge(health, proof, nonce), node.hex())
        with self.assertRaises(ValueError):
            tep.verify_challenge(health, proof, bytes(32))
        with self.assertRaises(InvalidSignature):
            tep.verify_challenge(health, dict(proof, signature="00"*64), nonce)
        with self.assertRaises(ValueError):
            tep.verify_challenge(dict(health, profile="mainnet"), proof, nonce)
        with self.assertRaises(ValueError):
            tep.verify_challenge(dict(health, node_id="00"*32), proof, nonce)

    def test_namespace_refusal(self):
        with patch.object(tep.socket, "if_nameindex", return_value=[(1, "lo"), (2, "eth0")]), self.assertRaises(ValueError):
            tep.isolated()
        with patch.object(tep.socket, "if_nameindex", return_value=[(1, "lo")]), patch.object(tep.os, "geteuid", return_value=0), self.assertRaises(ValueError):
            tep.isolated()


@unittest.skipUnless(CACHE, "official locked release cache required")
class OfficialBundle(unittest.TestCase):
    def test_real_inventory(self):
        files = tep.verify_release(Path(CACHE))
        self.assertEqual(len(files), 49)
        self.assertIn(tep.PEER, files)

    def test_outer_digest_refusal(self):
        with tempfile.TemporaryDirectory() as d:
            raw = (Path(CACHE)/tep.BUNDLE).read_bytes()
            (Path(d)/tep.BUNDLE).write_bytes(raw+b"tampered")
            with self.assertRaisesRegex(ValueError, "bundle digest"):
                tep.verify_release(d)

    def test_nested_manifest_and_sbom_refusal(self):
        raw = (Path(CACHE)/tep.BUNDLE).read_bytes()
        outer = tep.unpack(raw)
        for modify_manifest in (True, False):
            with self.subTest(modify_manifest=modify_manifest), tempfile.TemporaryDirectory() as d:
                root = Path(d)
                (root/"distribution").mkdir()
                changed = dict(outer)
                if modify_manifest:
                    changed[tep.INNER] += b"tampered"
                else:
                    sbom = json.loads(changed["sbom.spdx.json"])
                    sbom["files"][0]["checksums"][0]["checksumValue"] = "0"*64
                    changed["sbom.spdx.json"] = json.dumps(sbom).encode()
                    manifest = json.loads(changed["release-manifest.json"])
                    manifest["sbom_sha256"] = tep.sha(changed["sbom.spdx.json"])
                    changed["release-manifest.json"] = json.dumps(manifest).encode()
                corrupt = archive(changed.items())
                (root/tep.BUNDLE).write_bytes(corrupt)
                lock = json.loads((tep.ROOT/"distribution/v221-artifact-lock.json").read_text())
                next(a for a in lock["assets"] if a["repository"] == tep.REPO)["sha256"] = tep.sha(corrupt)
                (root/"distribution/v221-artifact-lock.json").write_text(json.dumps(lock))
                name = "HASHBURST-NODE-INSTALLER-V2.2.1-COMPOSITION.json"
                (root/"distribution"/name).write_bytes((tep.ROOT/"distribution"/name).read_bytes())
                with patch.object(tep, "ROOT", root), self.assertRaisesRegex(
                        ValueError, "manifest mismatch" if modify_manifest else "SBOM digest mismatch"):
                    tep.verify_release(root)
