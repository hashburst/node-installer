"""Negative trust/state boundaries and actual artifact/CLI smoke, never a production gate."""
import os
import secrets
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from lib.v221_node_acceptance import (ARCHIVE, ROOT, extract_enrollment, init_identity,
                                      isolated, journal_rows, node_cli, status,
                                      tree_snapshot, verified_package)


class NodeSignedAcceptanceTests(unittest.TestCase):
    def test_isolation_rejects_non_loopback_or_non_root(self):
        with patch("lib.v221_node_acceptance.os.geteuid", return_value=0), \
             patch("lib.v221_node_acceptance.socket.if_nameindex", return_value=[(1, "lo"), (2, "eth0")]):
            with self.assertRaises(ValueError):
                isolated()
        with patch("lib.v221_node_acceptance.os.geteuid", return_value=1000):
            with self.assertRaises(ValueError):
                isolated()

    def test_tree_rejects_symlink(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root/"symlink").symlink_to("/nonexistent")
            with self.assertRaises(ValueError):
                tree_snapshot(root)

    @unittest.skipUnless(os.environ.get("HB_NODE_RELEASE_CACHE"), "real locked artifacts unavailable")
    def test_signed_package_and_tampered_archive(self):
        cache = Path(os.environ["HB_NODE_RELEASE_CACHE"])
        verified_package(cache)
        with tempfile.TemporaryDirectory() as d:
            target = Path(d)
            for path in cache.iterdir():
                if path.is_file():
                    shutil.copyfile(path, target/path.name)
            archive = target/ARCHIVE
            with archive.open("ab") as f:
                f.write(b"tamper")
            with self.assertRaises(ValueError):
                verified_package(target)

    @unittest.skipUnless(os.environ.get("HB_NODE_ENROLLMENT_ZIP"), "pinned vendor source unavailable")
    def test_real_enrollment_and_tampered_vendor(self):
        raw = Path(os.environ["HB_NODE_ENROLLMENT_ZIP"]).read_bytes()
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            with self.assertRaises(ValueError):
                extract_enrollment(raw+b"tamper", root/"bad")
            self.assertFalse((root/"bad").exists())
            enroll = extract_enrollment(raw, root/"vendor")
            password = secrets.token_hex(32)
            node, public = init_identity(enroll, root, "node", password)
            self.assertTrue(node.is_dir() and public.is_file())

    @unittest.skipUnless(os.environ.get("HB_NODE_RELEASE_CACHE") and os.environ.get("HB_NODE_ENROLLMENT_ZIP"),
                         "real locked artifacts and vendor source unavailable")
    def test_real_cli_signed_control_and_rejection(self):
        import subprocess
        import sys
        raw = Path(os.environ["HB_NODE_ENROLLMENT_ZIP"]).read_bytes()
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            prepared = root/"prepared"
            subprocess.run([sys.executable, str(ROOT/"bin/hb-v221-prepare"), "--cache",
                            os.environ["HB_NODE_RELEASE_CACHE"], "--target", str(prepared)],
                           check=True, stdout=subprocess.DEVNULL)
            release = prepared/"node"/"HashBurst-Node-v0.2.2"
            enroll = extract_enrollment(raw, root/"vendor")
            pw, cpw = secrets.token_hex(32), secrets.token_hex(32)
            node, np = init_identity(enroll, root, "node", pw)
            controller, cp = init_identity(enroll, root, "controller", cpw)
            initial = tree_snapshot(node)
            data = status(release, node, np, enroll, pw)
            self.assertIs(data["control_plane"]["production_apply"], False)
            journal, intent = root/"control"/"journal.sqlite", root/"intent.json"
            node_cli(release, ["intent-create", "--state", controller, "--controller-public", cp,
                     "--node-public", np, "--out", intent], password=cpw)
            for i, rc, reason in [(0, 0, "accepted_read_only_probe"), (1, 3, "replay_detected")]:
                result = root/f"result-{i}.json"
                node_cli(release, ["intent-process", "--state", node, "--node-public", np,
                         "--controller-public", cp, "--intent", intent, "--journal", journal,
                         "--out", result], password=pw, expected_rc=rc)
                verified = node_cli(release, ["result-verify", "--controller-public", cp,
                                    "--node-public", np, "--result", result])
                self.assertEqual(verified["reason"], reason)
                self.assertIs(verified["production_apply"], False)
            self.assertEqual(len(journal_rows(journal)), 1)
            self.assertEqual(tree_snapshot(node), initial)


if __name__ == "__main__":
    unittest.main()
