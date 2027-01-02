"""Explicit production start for a signed v2.2.4 generation on an admitted host."""
import fcntl
import http.client
import json
import os
from pathlib import Path
import pwd
import re
import shutil
import stat
import subprocess
import time

from lib import v224_release as release, v223_runtime as runtime
from lib.v221_hvm_host_binding import verify_unit_text, RUNTIME_SHA
from lib.v221_mainnet_bindings import hvm_health
from lib.v221_legacy_contract import unique_object
from lib.v221_technical_release import require
from lib.v221_release_builder import sha, canonical

SITE = Path("/etc/hashburst-v224/site.json")
CONFIG = SITE.parent / "hvm.json"
# The signed HVM executable validates both paths before opening the ledger.
# It rejects custom state directories, symlink aliases and keys under /var.
STATE = Path("/var/lib/hashburst-hvm-mainnet-ingress")
KEY = Path("/etc/hashburst-hvm-mainnet-ingress/p2p.key")
SYSTEM = Path("/etc/systemd/system")
UNITS = ("hashburst-v224-hvm.service", "hashburst-v224-web3.service")
USER = "hashburst-v224"
NATIVE = "app/one/hashburst-mainnet"
HEX = re.compile("[0-9a-f]{64}")
# G7 test environment and the previous independent test vector.
TEST = {"e7e05608618c0825af3ab3f92b329d6fce0c083d2c39825025467439f36ff12e", "a5"*32,
        "9111be82f3791c0a4b56f5fb0b27e689cf5c5849dfc2d243970f2cb3cfa2c7db"}


def parse(raw):
    return json.loads(raw, object_pairs_hook=unique_object)


def pinned(path, digest):
    st = path.lstat()
    require(path.resolve(strict=True) == path and stat.S_ISREG(st.st_mode)
            and st.st_uid == 0 and not st.st_mode & 0o022 and st.st_size <= 1024**2,
            "trusted regular file required")
    raw = path.read_bytes()
    require(sha(raw) == digest, "site pin mismatch")
    return parse(raw)


def trusted_dir(path):
    st = path.lstat()
    require(path.resolve() == path and stat.S_ISDIR(st.st_mode) and not st.st_uid
            and not st.st_mode & 0o022, "trusted directory required")


def check_observer_paths(uid):
    """Check metadata only. Never generate, copy or replace a site's P2P key."""
    state = STATE.lstat()
    require(uid > 0 and STATE.resolve(strict=True) == STATE and stat.S_ISDIR(state.st_mode)
            and state.st_uid == uid and stat.S_IMODE(state.st_mode) == 0o700,
            "dedicated observer state required")
    parent = KEY.parent.lstat()
    require(KEY.parent.resolve(strict=True) == KEY.parent and stat.S_ISDIR(parent.st_mode)
            and parent.st_uid in (0, uid) and not parent.st_mode & 0o022,
            "dedicated observer key directory required")
    key = KEY.lstat()
    require(stat.S_ISREG(key.st_mode) and key.st_uid == uid and key.st_nlink == 1
            and key.st_size > 0 and stat.S_IMODE(key.st_mode) == 0o600,
            "provisioned observer key required")


def check_site(s, cfg, protocol, payload):
    common = {"schema","profile","release_sha256","config_sha256","min_finalized_height"}
    full = s.get("profile") == "full-node"
    epoch = s.get("schema") == "hb-production-site-g4-v2"
    if epoch:
        from lib import tep_epoch
        tep_epoch.validate_site(s)
        common |= tep_epoch.FIELDS
    require((epoch or s.get("schema") == "hb-production-site-v1") and s["release_sha256"] == payload
            and s["profile"] in ("full-node","observer")
            and set(s) == (common | {"tep_network","tep_address"} if full else common),
            "site profile or release mismatch")
    if full and not epoch:
        for x in (s["tep_network"],s["tep_address"]):
            require(HEX.fullmatch(x) and int(x,16) and x not in TEST, "TEP production identity required")
    require(cfg.get("role") == "observer" and not cfg.get("validator_id")
            and not cfg.get("consensus_key_file") and cfg.get("protocol") == protocol
            and cfg.get("data_dir") == str(STATE) and cfg.get("p2p_key_file") == str(KEY)
            and cfg.get("node_id") and cfg.get("peer_id") and cfg.get("bootnodes")
            and isinstance(cfg["bootnodes"],list)
            and all(isinstance(peer,str) and peer and not peer.startswith(
                ("/ip4/127.", "/ip4/0.0.0.0/", "/ip6/::1/")) for peer in cfg["bootnodes"])
            and type(s["min_finalized_height"]) is int
            and s["min_finalized_height"] >= cfg["checkpoint_height"] >= 1,
            "provisioned mainnet observer required")


def check_tep(r, s, now):
    if s.get("schema") == "hb-production-site-g4-v2":
        from lib import tep_epoch
        tep_epoch.validate_snapshot(r,s)
    require(r["dns_source"] == "tep_ledger_live" and r["network_id"] == s["tep_network"]
            and HEX.fullmatch(r["checkpoint_id"]) and r["checkpoint_id"] not in TEST
            and int(r["checkpoint_id"],16) > 0 and type(r["observed_at"]) is int
            and type(r["expires_at"]) is int and r["observed_at"] <= now < r["expires_at"]
            and r["expires_at"]-r["observed_at"] == 30, "live TEP checkpoint required")
    rows = r["members"]
    require(type(rows) is list and type(r["registered"]) is int and type(r["confirmed"]) is int
            and len(rows) == r["registered"] and all(
                set(m) == {"address","confirmed"} and HEX.fullmatch(m["address"])
                and type(m["confirmed"]) is bool for m in rows), "invalid TEP membership")
    active = {m["address"] for m in rows if m["confirmed"]}
    require(len({m["address"] for m in rows}) == len(rows) and len(active) == r["confirmed"]
            and s["tep_address"] in active and len(active) >= 2, "TEP membership or remote peer missing")


def get(port, path, limit=1024**2):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        conn.request("GET", path)
        response = conn.getresponse()
        data = response.read(limit+1)
        require(response.status == 200 and len(data) <= limit, "local service unavailable")
        return data
    finally:
        conn.close()


def dependencies(site):
    if site["profile"] == "observer":
        return
    # The locally admitted TEP reader verifies the ledger and proofs. This
    # client consumes its current result, never a transport or static fallback.
    check_tep(parse(get(48009, "/v1/tep/registry")), site, time.time())
    files = parse(get(8091, "/health"))
    require(files["status"] == "ok" and files["dependency_mode"] == "normal"
            and files["ipfs_private"] is True and files["capacity"]["available"] is True,
            "HB Files or private IPFS unavailable")
    summary = parse(get(8094, "/api/network/storage"))
    n = summary["network"]["storage_nodes_online"]
    require(type(n) is int and n > 0, "storage aggregator unavailable")


def control(*args):
    p = subprocess.run(["/usr/bin/systemctl", "--no-pager", *args], timeout=60, check=True,
                       env={"PATH":"/usr/sbin:/usr/bin:/sbin:/bin","LANG":"C"},
                       stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    return p.stdout.decode().strip()


def unit_texts(root, cfg):
    common = """[Unit]
After=network-online.target
Wants=network-online.target
[Service]
Type=exec
NoNewPrivileges=true
ProtectSystem=strict
ProtectHome=true
PrivateTmp=true
PrivateDevices=true
ProtectKernelTunables=true
ProtectControlGroups=true
UMask=0077
Restart=on-failure
RestartSec=10
"""
    install = "\n[Install]\nWantedBy=multi-user.target\n"
    native = common + f"""User={USER}
ReadWritePaths={STATE}
Environment=HASHBURST_CHAIN_ID=4735489
Environment=HASHBURST_CONFIG={CONFIG}
ExecStart={root/NATIVE} -config {CONFIG}
""" + install
    verify_unit_text(native, root/NATIVE, CONFIG, cfg)
    web = common + f"""DynamicUser=true
IPAddressDeny=any
IPAddressAllow=localhost
ExecStart=/usr/bin/python3 -I -B {root}/serve.py
""" + install
    return dict(zip(UNITS, (native.encode(),web.encode())))


def write_new(path, data, mode):
    with path.open("xb") as f:
        try:
            f.write(data)
            f.flush()
            os.fchmod(f.fileno(), mode)
            os.fsync(f.fileno())
        except BaseException:
            path.unlink()
            raise


def materialize(root, staged, inventory, manifest):
    # Copy only the signed runtime, validated UI and loopback server.
    root.mkdir(mode=0o700)
    try:
        for name, spec in inventory.items():
            if name == NATIVE or name.startswith(runtime.PERSONAL):
                data = (staged/name).read_bytes()
                require(sha(data) == spec["sha256"], "stage content changed")
                dst = root/name
                dst.parent.mkdir(parents=True, exist_ok=True)
                write_new(dst, data, 0o555 if name == NATIVE else 0o444)
        for src, dst in (("lib/v221_webapp_runtime.py","server.py"),("lib/v223_web.py","serve.py")):
            data = (release.ROOT/src).read_bytes()
            require(sha(data) == manifest["files"][src]["sha256"], "server source mismatch")
            write_new(root/dst, data, 0o444)
        for p in root.rglob("*"):
            if p.is_dir():
                p.chmod(0o755)
        root.chmod(0o755)
    except BaseException:
        shutil.rmtree(root)
        raise


def bound(unit, path):
    show = control("show", unit, "--property=FragmentPath,MainPID,ActiveState,DropInPaths,NeedDaemonReload")
    d = dict(line.split("=", 1) for line in show.splitlines() if "=" in line)
    require(d["FragmentPath"] == str(path) and d["NeedDaemonReload"] == "no"
            and d["ActiveState"] == "active" and not d.get("DropInPaths")
            and int(d["MainPID"]) > 1, "unit binding failed")
    return int(d["MainPID"])


def probe(root, site, cfg, inventory):
    hpid, wpid = (bound(u, SYSTEM/u) for u in UNITS)
    require(pinned(CONFIG,site["config_sha256"]) == cfg, "configuration changed")
    require(Path(f"/proc/{hpid}/exe").resolve() == root/NATIVE, "wrong HVM process")
    require(str(root/"serve.py").encode() in Path(f"/proc/{wpid}/cmdline").read_bytes().split(b"\0"),
            "wrong Web3 process")
    health = parse(get(18019, "/health", 65536))
    hvm_health(health)
    require(health["role"] == "observer" and health["peer_id"] == cfg["peer_id"]
            and health["node_id"] == cfg["node_id"]
            and health["finalized_height"] >= site["min_finalized_height"], "observer not ready")
    for path, spec in inventory.items():
        if path.startswith(runtime.PERSONAL):
            url = "/web3/" + path.removeprefix(runtime.PERSONAL)
            require(sha(get(48723, url)) == spec["sha256"], "Web3 response changed")
    dependencies(site)
    return health["finalized_height"]


def transaction(units, test, receipt):
    started, enabled, created = [], [], []
    try:
        for u, data in units.items():
            write_new(SYSTEM/u, data, 0o644)
            created.append(u)
        control("daemon-reload")
        for u in units:
            attrs = control("show",u,"--property=FragmentPath,DropInPaths")
            record = dict(l.split("=",1) for l in attrs.splitlines() if "=" in l)
            require(record["FragmentPath"] == str(SYSTEM/u) and not record.get("DropInPaths"),
                    "unit replaced or overridden")
            started.append(u)
            control("start", u)
        deadline = time.monotonic() + 180
        while True:
            try:
                test()
                break
            except (OSError, ValueError, http.client.HTTPException):
                if time.monotonic() >= deadline:
                    raise
                time.sleep(3)
        for u in units:
            enabled.append(u)
            control("enable",u)
        result = receipt(test())
        return result
    except BaseException:
        issues = []
        for action, names in (("disable", enabled), ("stop", started)):
            for u in reversed(names):
                try:
                    control(action,u)
                except Exception:
                    issues.append(u)
        for u in reversed(created):
            try:
                if u not in issues and (SYSTEM/u).read_bytes() == units[u]:
                    (SYSTEM/u).unlink()
                else:
                    issues.append(u)
            except Exception:
                issues.append(u)
        if created:
            control("daemon-reload")
        require(not issues,"rollback incomplete, inspect dedicated units")
        raise


def activate(folder, commit, approved, site_pin):
    require(os.geteuid()==0 and Path("/run/systemd/system").is_dir(), "systemd host and root required")
    for folder_path in (SYSTEM, Path("/opt"), SITE.parent):
        trusted_dir(folder_path)
    site = pinned(SITE, site_pin)
    require(site.get("profile") != "full-node" or site.get("schema") == "hb-production-site-g4-v2",
            "G4 signed ledger profile required")
    cfg = pinned(CONFIG, site["config_sha256"])
    require(release.SCOPE["production_activation"] is True and release.SCOPE["productive"] is True
            and release.SCOPE["production_activation_authorized"] is True, "activation policy")
    content, inventory = release._trusted_stage(folder, commit, approved)
    manifest = parse((Path(folder)/"manifest.json").read_bytes())
    release_bytes = (Path(folder)/"release-payload.json").read_bytes()
    require(sha(release_bytes) == approved and sha(canonical(manifest)) ==
            parse(release_bytes)["assets"]["manifest.json"], "changed release")
    require(inventory[NATIVE]["sha256"] == RUNTIME_SHA, "HVM pin")
    check_observer_paths(pwd.getpwnam(USER).pw_uid)
    root = Path("/opt") / ("hashburst-v224-" + commit)
    units = unit_texts(root, cfg)
    with Path("/run/hb-v223-activate.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        # A previous ingress may own this same canonical ledger even while idle.
        require(control("show","hashburst-hvm-mainnet-ingress.service",
                        "--property=LoadState","--value")=="not-found",
                "existing mainnet ingress refused")
        for u in units:
            require(not os.path.lexists(SYSTEM/u) and
                    control("show",u,"--property=LoadState","--value")=="not-found",
                    "existing service refused")
        require(not os.path.lexists(root), "generation exists")
        import tempfile
        with tempfile.TemporaryDirectory(dir="/opt") as d:
            staged = release._stage(content, inventory, Path(d), commit, approved)
            check_site(site, cfg, parse((staged/"app/protocol.freeze.json").read_bytes()), approved)
            dependencies(site)
            materialize(root, staged, inventory, manifest)
        def record(height):
            require(pinned(SITE, site_pin) == site, "site changed")
            require(all((SYSTEM/u).read_bytes() == units[u] for u in UNITS), "units changed")
            for u in UNITS:
                require(control("is-enabled",u)=="enabled", "boot persistence required")
            result = dict(production_activation=True, productive=True, profile=site["profile"],
                          source_commit=commit, site_sha256=site_pin, release_payload_sha256=approved,
                          finalized_height=height, services_started=list(UNITS),
                          mining_started=False, credentials_rotated=False, observed_at=int(time.time()))
            write_new(root/"activated.json", canonical(result), 0o600)
            return result
        try:
            return transaction(units, lambda: probe(root, site, cfg, inventory), record)
        except BaseException:
            if all(not os.path.lexists(SYSTEM/u) for u in UNITS):
                shutil.rmtree(root)
            raise
