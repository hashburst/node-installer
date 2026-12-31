"""Migration preview and the signed distribution share the same pins."""
import http.client
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from lib import v223_release as release, v223_runtime as runtime


class PersonalPreview(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        (self.root / "assets").mkdir()
        self.data = (release.ROOT / runtime.LOCK).read_bytes()
        self.spec = runtime.policy(self.data)
        self.meta = self.spec["personal_webapp"]
        for name in self.meta["files"]:
            (self.root / name).write_bytes(b"test")
            self.meta["files"][name] = 4
            self.spec["components"][runtime.PERSONAL + name]["sha256"] = release.sha(b"test")

    def test_pins(self):
        spec = runtime.policy(self.data)
        meta = spec["personal_webapp"]
        self.assertIs(meta["credential_activation"], False)
        self.assertIs(meta["payout_changes"], False)
        self.assertEqual(len(meta["files"]), 3)
        self.assertEqual({runtime.PERSONAL + n for n in meta["files"]},
                         {n for n in spec["components"] if n.startswith(runtime.PERSONAL)})
        with self.assertRaises(ValueError):
            runtime.personal_files(self.data, self.root)
        with self.assertRaises(ValueError):
            runtime.personal_files(self.data, None)

    def test_closed_inventory(self):
        with patch.object(runtime, "policy", return_value=self.spec):
            self.assertEqual(len(runtime.personal_files(self.data, self.root)), 3)
            extra = self.root / "assets" / "personal.json"
            extra.write_bytes(b"{}")
            with self.assertRaisesRegex(ValueError, "inventory"):
                runtime.personal_files(self.data, self.root)
            extra.unlink()
            p = self.root / "index.html"
            p.write_bytes(b"edit")
            with self.assertRaisesRegex(ValueError, "digest"):
                runtime.personal_files(self.data, self.root)
            p.unlink()
            p.symlink_to(next((self.root / "assets").iterdir()))
            with self.assertRaisesRegex(ValueError, "path"):
                runtime.personal_files(self.data, self.root)

    def test_loopback(self):
        with patch.object(runtime, "policy", return_value=self.spec):
            server = runtime.personal_server(self.data, self.root)
        with server:
            self.assertEqual(server.server_address[0], "127.0.0.1")
            (self.root / "index.html").write_bytes(b"changed")
            t = threading.Thread(target=server.serve_forever, daemon=True)
            t.start()
            try:
                for url, headers, status in (("/web3/", {}, 200), ("/", {}, 404),
                                             ("/web3/", {"Host": "invalid.example"}, 400)):
                    c = http.client.HTTPConnection(*server.server_address, timeout=5)
                    try:
                        c.request("GET", url, headers=headers)
                        r = c.getresponse()
                        self.assertEqual(r.status, status)
                        if status == 200:
                            self.assertEqual(r.read(), b"test")
                            self.assertIn("connect-src 'self'", r.getheader("Content-Security-Policy"))
                    finally:
                        c.close()
            finally:
                server.shutdown()
                t.join()
