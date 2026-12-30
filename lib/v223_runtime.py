"""Versioned overlay on the verified v2.2.2 input. No network or execution."""
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import zipfile

from lib.v221_legacy_contract import unique_object
from lib.v221_release_builder import sha
from lib.v221_technical_release import require

LOCK = "distribution/v223-runtime-lock.json"
LOCK_SHA = "ee4454befe117db9a7abea6a76b7ac9ab86dd4e9a06b5f92939a896ba68828ed"
CACHE_LOCK = "app/cache/v223-runtime-lock.json"
PLATFORMS = ("jammy-x64", "noble-x64")


def policy(data):
    require(sha(data) == LOCK_SHA, "v223 runtime lock mismatch")
    spec = json.loads(data, object_pairs_hook=unique_object)
    rbm = spec["rainbowminer"]
    require(spec["schema"] == "hb-v223-runtime-lock-1"
            and spec["automatic_production_apply"] is False
            and rbm["direct_apply"] is False and len(rbm["modules"]) == 109
            and len({a["name"] for a in rbm["assets"]}) == len(rbm["assets"]) == 11,
            "wrong v223 provider policy")
    return spec


def expected(data):
    return {**policy(data)["components"], CACHE_LOCK: dict(mode="100644", sha256=LOCK_SHA)}


def overlay(rows, data, archive):
    spec = policy(data)["observer"]
    name = spec["name"]
    target = "app/cache/" + name
    require(archive is not None, "pinned TEP CI zip required")
    p = Path(archive).absolute()
    require(p == p.resolve() and p.is_file() and p.stat().st_size <= 1024**2, "observer path")
    raw = p.read_bytes()
    require(sha(raw) == spec["zip_sha256"], "wrong observer CI artifact")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        require(sorted(z.namelist()) == sorted(["SHA256SUMS", name])
                and z.getinfo(name).file_size <= 1024**2, "observer inventory")
        observer = z.read(name)
    require(sha(observer) == spec["sha256"], "wrong observer bundle")
    result = [(n, m, observer if n == target else b) for n, m, b in rows]
    result.append((CACHE_LOCK, "100644", data))
    actual = {n: dict(mode=m, sha256=sha(b)) for n, m, b in result}
    require(len(actual) == len(result) and actual == expected(data), "v223 component inventory")
    return sorted(result)


def select(data, platform, extra):
    require(platform in PLATFORMS and type(extra) is bool, "unsupported provider profile")
    assets = policy(data)["rainbowminer"]["assets"]
    selected = [a for a in assets if platform in a["profiles"] and (a["kind"] == "base" or extra)]
    allowed = {"RainbowMiner", "CpuminerJayddee", "Xmrig", "Nanominer"}
    if extra:
        allowed.update({"BzMiner", "Gminer", "lolminer", "Rigel", "SrbMinerMulti"})
    require(len(selected) == len(allowed) and {a["provider"] for a in selected} == allowed,
            "incomplete provider selection")
    return selected


def _copy_verified(src, spec, out):
    fd = os.open(src, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as f:
        st = os.fstat(fd)
        require(stat.S_ISREG(st.st_mode) and st.st_size == spec["bytes"], "provider size")
        h = hashlib.sha256()
        size = 0
        while True:
            chunk = f.read(1024**2)
            if not chunk:
                break
            size += len(chunk)
            require(size <= spec["bytes"], "provider grew")
            h.update(chunk)
            if out is not None:
                out.write(chunk)
        require(size == spec["bytes"] and h.hexdigest() == spec["sha256"], "provider digest")


def providers(data, platform, extra, cache, target=None):
    """Only copy when called inside the verified stage transaction."""
    root = Path(cache).absolute()
    require(root.resolve() == root and root.is_dir(), "provider cache path")
    selected = select(data, platform, extra)
    if target is not None:
        target.mkdir(mode=0o700)
    for spec in selected:
        src = root / spec["name"]
        if target is None:
            _copy_verified(src, spec, None)
        else:
            dest = target / spec["name"]
            with dest.open("xb") as f:
                _copy_verified(src, spec, f)
            dest.chmod(0o400)
            _copy_verified(dest, spec, None)
    return dict(platform=platform, extra=extra, provider_files={a["name"]: a["sha256"] for a in selected},
                bytes=sum(a["bytes"] for a in selected), mining_started=False)
