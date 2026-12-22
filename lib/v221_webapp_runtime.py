"""Digest-bound, read-only WebApp Core preview on loopback; never deploys."""
import hashlib
import io
import json
import mimetypes
import os
import re
import stat
import tarfile
from html.parser import HTMLParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path, PurePosixPath
from types import MappingProxyType

ROOT = Path(__file__).resolve().parents[1]
REPO = "hashburst/HashBurst-Blockchain-WebApp-Core"
ASSET = "hashburst-webapp-2.0.0-web3.tar.gz"
TAG = "v2.0.0"
SOURCE = "e3998718adcb936d1c76d2e030d977fbcd3ab36b"
MAX = 16 * 1024 * 1024
BASE = "/web3/"
ALLOWED = {".html", ".js", ".css", ".png", ".jpg", ".jpeg", ".gif",
           ".svg", ".ico", ".webp", ".woff", ".woff2", ".ttf", ".json", ".txt"}
CSP = ("default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
       "img-src 'self' data:; font-src 'self'; connect-src 'self'; "
       "base-uri 'none'; form-action 'none'; frame-ancestors 'none'")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


class Entry(HTMLParser):
    def __init__(self):
        super().__init__()
        self.modules, self.references, self.roots = [], [], 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "div" and attrs.get("id") == "root":
            self.roots += 1
        if tag == "script":
            src = attrs.get("src")
            require(src is not None, "inline script not permitted")
            self.references.append(src)
            if attrs.get("type") == "module":
                self.modules.append(src)
        if tag == "link" and attrs.get("rel") in ("stylesheet", "modulepreload", "preload"):
            self.references.append(attrs.get("href"))


def unpack(raw):
    """Parse only bounded regular static files, never extract to disk."""
    files, seen, total = {}, set(), 0
    require(len(raw) <= MAX, "archive too large")
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as archive:
        for member in archive:
            require(len(seen) < 4096, "archive member limit")
            rawname = member.name
            require(not rawname.startswith("/") and "\\" not in rawname
                    and ".." not in rawname.split("/"), "unsafe archive path")
            name = PurePosixPath(rawname)
            require(name not in seen and (member.isfile() or member.isdir()),
                    "duplicate or unsafe archive member")
            seen.add(name)
            if member.isdir():
                continue
            require(name.parts and all(re.fullmatch(r"[A-Za-z0-9._-]+", part)
                    and not part.startswith(".") for part in name.parts),
                    "unsafe static file name")
            require(name.suffix.lower() in ALLOWED and 0 <= member.size <= MAX,
                    "non-static archive member")
            total += member.size
            require(total <= MAX, "expanded archive too large")
            with archive.extractfile(member) as stream:
                data = stream.read(member.size + 1)
            require(len(data) == member.size, "archive member length mismatch")
            files[name] = data
    indexes = [p for p in files if p.name == "index.html"]
    require(len(indexes) == 1, "unique WebApp index required")
    root = indexes[0].parent
    require(all(p.is_relative_to(root) for p in files), "unexpected files outside WebApp root")
    public = {BASE + p.relative_to(root).as_posix(): data for p, data in files.items()}
    parser = Entry()
    parser.feed(public[BASE + "index.html"].decode("utf-8"))
    require(parser.roots == 1 and len(parser.modules) >= 1, "Vite application entry missing")
    require(all(isinstance(ref, str) and ref in public for ref in parser.references),
            "missing or off-origin entry reference")
    require(all(ref.endswith(".js") for ref in parser.modules), "module must be JavaScript")
    public[BASE] = public[BASE + "index.html"]
    return MappingProxyType(public)


def load_bundle(cache):
    lock = json.loads((ROOT / "distribution/v221-artifact-lock.json").read_text())
    composition = json.loads((ROOT / "distribution/HASHBURST-NODE-INSTALLER-V2.2.1-COMPOSITION.json").read_text())
    matches = [a for a in lock["assets"] if a["repository"] == REPO]
    require(lock["activation_authorized"] is False and len(matches) == 1,
            "inactive WebApp lock required")
    asset = matches[0]
    comp = composition["components"]["webapp_core"]
    require(asset["asset"] == ASSET and asset["tag"] == comp["release"] == TAG
            and comp["source_commit"] == SOURCE and comp["repository"] == REPO
            and re.fullmatch(r"[a-f0-9]{64}", asset["sha256"]), "WebApp composition mismatch")
    fd = os.open(Path(cache) / ASSET, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        require(stat.S_ISREG(info.st_mode) and info.st_size <= MAX, "invalid archive file")
        raw = stream.read(MAX + 1)
    require(len(raw) <= MAX and hashlib.sha256(raw).hexdigest() == asset["sha256"],
            "WebApp artifact digest mismatch")
    return unpack(raw)


def preview(files, port=0):
    """Serve the verified in-memory bytes, without state or filesystem access."""
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_GET(self):
            self._send(True)

        def do_HEAD(self):
            self._send(False)

        def _send(self, body):
            if self.headers.get("Host") != "127.0.0.1:" + str(self.server.server_port):
                self.send_error(400)
                return
            data = files.get(self.path)
            if data is None:
                self.send_error(404)
                return
            suffix = PurePosixPath(self.path).suffix
            mime = ("text/html; charset=utf-8" if self.path == BASE or suffix == ".html"
                    else "text/javascript" if suffix == ".js"
                    else mimetypes.guess_type(self.path)[0] or "application/octet-stream")
            self.send_response(200)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Security-Policy", CSP)
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            if body:
                self.wfile.write(data)

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)
