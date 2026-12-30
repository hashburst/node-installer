"""Offline contract tests. No miner, service, network or signing authority."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from lib import v223_release as release, v223_runtime as runtime


class TestRuntime(unittest.TestCase):
    def setUp(self):
        self.data = (release.ROOT / runtime.LOCK).read_bytes()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()

    def test_platform(self):
        for platform in runtime.PLATFORMS:
            for extra in (False, True):
                files = runtime.select(self.data, platform, extra)
                self.assertEqual(len(files), 9 if extra else 4)
                self.assertTrue(all(platform in x["profiles"] for x in files))
                self.assertEqual(sum(platform in x["name"] for x in files), 2)
        with self.assertRaises(ValueError):
            runtime.select(self.data, "unknown", False)

    def test_lock(self):
        with self.assertRaises(ValueError):
            runtime.select(self.data + b" ", "jammy-x64", True)
        spec = runtime.policy(self.data)
        before = json.loads((release.ROOT/release.LOCK).read_bytes())["tep_observer"]
        now = spec["observer"]
        self.assertNotEqual(now["sha256"], before["sha256"])
        self.assertFalse(now["live_federation_verified"])
        self.assertEqual(spec["components"]["app/cache/"+now["name"]]["sha256"], now["sha256"])
        self.assertEqual(len(runtime.expected(self.data)), 21)

    def test_old_artifact_and_symlink_refused(self):
        p = self.root / "artifact"
        p.write_bytes(b"old")
        with self.assertRaisesRegex(ValueError, "artifact"):
            runtime.overlay([], self.data, p)
        link = self.root / "link"
        link.symlink_to(p)
        with self.assertRaisesRegex(ValueError, "path"):
            runtime.overlay([], self.data, link)

    def test_no_follow_and_bad_content(self):
        p = self.root / "archive"
        p.write_bytes(b"1")
        s = dict(bytes=1, sha256=release.sha(b"2"))
        with self.assertRaisesRegex(ValueError, "digest"):
            runtime._copy_verified(p, s, None)
        link = self.root / "link"
        link.symlink_to(p)
        with self.assertRaises(OSError):
            runtime._copy_verified(link, s, None)

    def test_transactional_cache(self):
        content = self.root / "fixture.tar.gz"
        rows = [(runtime.CACHE_LOCK, "100644", self.data)]
        release.previous.pack(content, rows)
        p = self.root / "archive"
        spec = dict(name=p.name, bytes=2, sha256=release.sha(b"ok"))
        args = (content.read_bytes(), release._inventory(rows), self.root, "a"*40, "b"*64,
                ("jammy-x64", False, self.root))
        sentinel = self.root / "current"
        sentinel.write_bytes(b"unchanged")
        with patch.object(runtime, "select", return_value=[spec]):
            p.write_bytes(b"no")
            before = set(self.root.iterdir())
            with self.assertRaisesRegex(ValueError, "digest"):
                release._stage(*args)
            self.assertEqual(set(self.root.iterdir()), before)
            p.write_bytes(b"ok")
            target = release._stage(*args)
            dest = target / "providers" / p.name
            self.assertEqual(dest.read_bytes(), b"ok")
            self.assertEqual(dest.stat().st_mode & 0o777, 0o400)
            receipt = json.loads((target / "staged.json").read_bytes())
            self.assertFalse(receipt["provider_profile"]["mining_started"])
            self.assertFalse(receipt["production_activation"])
            with self.assertRaises(FileExistsError):
                release._stage(*args)
            self.assertEqual(sentinel.read_bytes(), b"unchanged")
            self.assertEqual(dest.read_bytes(), b"ok")
