"""Synthetic negative boundary tests, not official-browser acceptance."""
import http.client
import io
import tarfile
import tempfile
import threading
import unittest
from pathlib import Path

from lib.v221_webapp_runtime import ASSET, load_bundle, preview, unpack

INDEX = b'<div id="root"></div><script type="module" src="/web3/assets/app.js"></script>'
JS = b'export const value = 42;'


def archive(entries):
    data = io.BytesIO()
    with tarfile.open(fileobj=data, mode="w:gz") as output:
        for name, value in entries:
            item = tarfile.TarInfo(name)
            if value is None:
                item.type = tarfile.SYMTYPE
                item.linkname = "/etc/passwd"
                output.addfile(item)
            else:
                item.size = len(value)
                output.addfile(item, io.BytesIO(value))
    return data.getvalue()


class Runtime(unittest.TestCase):
    def setUp(self):
        self.entries = [("web3/index.html", INDEX), ("web3/assets/app.js", JS)]

    def test_exact_bytes_and_read_only(self):
        files = unpack(archive(self.entries))
        self.assertEqual(files["/web3/"], INDEX)
        self.assertEqual(files["/web3/assets/app.js"], JS)
        with self.assertRaises(TypeError):
            files["/web3/assets/app.js"] = b"changed"

    def test_unsafe_members(self):
        for entry in [("../escape.js", JS), ("/escape.js", JS),
                      ("web3/link.js", None), self.entries[0],
                      ("web3/.env", JS), ("web3/server.py", JS)]:
            with self.subTest(entry=entry[0]), self.assertRaises(ValueError):
                unpack(archive(self.entries + [entry]))

    def test_invalid_entry(self):
        for html in [b"<div></div>", INDEX.replace(b"/web3/", b"https://example.test/"),
                     INDEX.replace(b"app.js", b"missing.js"), INDEX+b"<script>alert(1)</script>"]:
            with self.subTest(html=html), self.assertRaises(ValueError):
                unpack(archive([("index.html", html), ("assets/app.js", JS)]))

    def test_unverified_cache_refused(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/ASSET
            path.write_bytes(archive(self.entries))
            with self.assertRaisesRegex(ValueError, "digest mismatch"):
                load_bundle(temp)
            path.unlink()
            path.symlink_to("/etc/passwd")
            with self.assertRaises(OSError):
                load_bundle(temp)

    def test_preview_http_boundary(self):
        with preview(unpack(archive(self.entries))) as server:
            thread = threading.Thread(target=server.serve_forever)
            thread.start()
            try:
                # Explicit close avoids retaining sockets between requests.
                def fetch(method, path, headers=None):
                    c = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=3)
                    try:
                        c.request(method, path, headers=headers or {})
                        response = c.getresponse()
                        return response.status, dict(response.getheaders()), response.read()
                    finally:
                        c.close()
                status, headers, body = fetch("GET", "/web3/")
                self.assertEqual((status, body), (200, INDEX))
                self.assertIn("connect-src 'self'", headers["Content-Security-Policy"])
                self.assertEqual(fetch("HEAD", "/web3/assets/app.js")[2], b"")
                self.assertEqual(fetch("GET", "/web3/assets/app.js")[2], JS)
                for path in ["/", "/web3/../index.html", "/web3/%2e%2e/index.html", "/web3/missing.js"]:
                    self.assertEqual(fetch("GET", path)[0], 404)
                self.assertEqual(fetch("GET", "/web3/", {"Host": "example.test"})[0], 400)
                self.assertEqual(fetch("POST", "/web3/")[0], 501)
            finally:
                server.shutdown()
                thread.join(5)


if __name__ == "__main__":
    unittest.main()
