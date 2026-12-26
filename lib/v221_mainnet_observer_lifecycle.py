"""Private host acceptance of signed HVM and the published canonical TEP observer.

Uses the same transactional Lifecycle engine as the seven-role acceptance.
No live peer, validator, mining, wallet, DNS, policy or release activation.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
from http.client import HTTPConnection
import json
import os
from pathlib import Path
import re
import signal
import socket
import stat
import subprocess
import sys
import time

from lib.v221_lifecycle import Lifecycle, Role
from lib.v221_hvm_observer_stage import LEDGER_PINS, PROTOCOL_SHA, digest, require

HVM_RUNTIME_SHA = "180c95e92d150cec96e08fc03a938e3c3bd6f903a7e08666df1ffcc6c3a6f296"
TEP_RELEASE_SHA = "7fe17c1b9cf8ea0373496af3e75d0afcd53f5e81"
TEP_RELEASE_DIGEST = "2a8572ceacb0e71e7100cb63fdab52994ec611ece4c086dff0067ef8167ca74e"
HISTORICAL_G7_PINS = (
    "bf7f3929f43f03a7237a296f97b26af42a4dfc7282b0bc8ba63f2267034ded26",
    "d92f2415c63da988bd8f721e82b9b82c98bdcbcfdaeb6aa4c2090f22408262e7",
    "9111be82f3791c0a4b56f5fb0b27e689cf5c5849dfc2d243970f2cb3cfa2c7db",
)
STATE = Path("/var/lib/hashburst-hvm-mainnet-ingress")
KEYDIR = Path("/etc/hashburst-hvm-mainnet-ingress")
KEY = KEYDIR / "p2p.key"
WORK = Path("/work")
APP = Path("/app")
HVM_PORT = 18019
TEP_PORT = 18771
CHECKPOINT_HEIGHT = 8


class ExpectedBindFailure(RuntimeError):
    pass


def private_environment():
    require(os.geteuid() == 65534 and {x[1] for x in socket.if_nameindex()} == {"lo"},
            "isolated, unprivileged loopback environment required")
    status = Path("/proc/self/status").read_text()
    require("NoNewPrivs:\t1" in status and "CapEff:\t0000000000000000" in status,
            "capabilities not empty or no-new-privileges absent")
    require((APP / "HB-R4-PRIVATE-ROOT").read_text().strip() == "hb-r4-observer-jail-v1",
            "dedicated root marker missing")
    for path in ("/usr", "/app", "/etc"):
        require(os.statvfs(path).f_flag & os.ST_RDONLY,
                "read-only mount missing: " + path)
    for path in ("/run/docker.sock", "/run/systemd/private", "/run/dbus/system_bus_socket",
                 "/var/lib/hashburst-hvm-mainnet"):
        require(not Path(path).exists(), "unexpected host state or control socket")


def read_json(path, limit=1024*1024):
    p = Path(path)
    require(p.is_file() and not p.is_symlink() and p.stat().st_size <= limit,
            "missing or excessive JSON input")
    return json.loads(p.read_bytes())


def render_hvm_config(cp, protocol, peer_id):
    require(cp["chain_id"] == 4735489 and cp["checkpoint_height"] == CHECKPOINT_HEIGHT
            and protocol["chain_id"] == 4735489
            and protocol["mainnet_bootstrap_end"] == CHECKPOINT_HEIGHT
            and protocol["consensus_activation_height"] == CHECKPOINT_HEIGHT + 1,
            "HVM checkpoint/protocol mismatch")
    ids = cp["validator_peer_ids"]
    require(len(ids) == len(set(ids)) == 4 and peer_id not in ids,
            "observer must use a separate P2P identity")
    for i in [*ids, peer_id]:
        require(isinstance(i, str) and re.fullmatch(r"[1-9A-HJ-NP-Za-km-z]{20,128}", i),
                "invalid public peer ID")
    for field in ("genesis_hash", "checkpoint_hash"):
        require(re.fullmatch(r"[a-f0-9]{64}", cp[field]), "invalid HVM hash")
    # These are intentionally non-routable laboratory endpoint mappings to
    # actual R6 validator peer IDs. No listener is started at 31318. The
    # runtime still uses canonical mainnet protocol and ledger, not a simulator.
    return {"schema": 1, "network": "mainnet", "node_id": "hb-r4-isolated-observer",
            "role": "observer", "data_dir": str(STATE), "rpc_listen": "127.0.0.1:18019",
            "p2p_listen_ip": "127.0.0.1", "p2p_port": 31317, "peer_id": peer_id,
            "p2p_key_file": str(KEY), "validator_id": "", "consensus_key_file": "",
            "genesis_hash": cp["genesis_hash"], "checkpoint_height": CHECKPOINT_HEIGHT,
            "checkpoint_hash": cp["checkpoint_hash"],
            "bootnodes": [f"/ip4/127.0.0.1/tcp/31318/p2p/{i}" for i in ids],
            "protocol": protocol}


def http_health(port):
    c = HTTPConnection("127.0.0.1", port, timeout=2)
    try:
        c.request("GET", "/health")
        response = c.getresponse()
        raw = response.read(1024*1024 + 1)
        require(response.status == 200 and len(raw) <= 1024*1024,
                "application health status/size")
        return json.loads(raw)
    finally:
        c.close()


def hvm_health(obj, peer, config_digest):
    return (obj.get("ok") is True and obj.get("network") == "mainnet"
            and obj.get("chain_id") == 4735489 and obj.get("role") == "observer"
            and obj.get("node_id") == "hb-r4-isolated-observer"
            and obj.get("peer_id") == peer and obj.get("config_digest") == config_digest
            and type(obj.get("height")) is int and obj["height"] == CHECKPOINT_HEIGHT
            and type(obj.get("finalized_height")) is int
            and 0 <= obj["finalized_height"] <= obj["height"]
            and obj.get("peer_count") == 0 and obj.get("p2p_enabled") is True
            and obj.get("reactor_status_fresh") is True and obj.get("mining_active") is False)


def tep_health(obj, pins):
    return (obj.get("status") == "ok" and obj.get("role") == "checkpoint-observer"
            and obj.get("canonical_checkpoint_verified") is True
            and obj.get("network_connected") is False
            and obj.get("live_federation_verified") is False
            and obj.get("validator_active") is False
            and obj.get("evidence_sha256") == pins[0]
            and obj.get("genesis_id") == pins[1] and obj.get("checkpoint_id") == pins[2]
            and type(obj.get("finalized_count")) is int and obj["finalized_count"] > 0)


def wait_health(probe, process, timeout=120, label="runtime"):
    end = time.monotonic() + timeout
    last = "predicate false"
    while time.monotonic() < end:
        require(process.poll() is None, f"{label}: native process exited before health")
        try:
            if probe():
                return
            last = "predicate false"
        except (OSError, ValueError, TypeError) as exc:
            last = type(exc).__name__
        time.sleep(.25)
    raise RuntimeError(f"{label}: application health did not establish ({last})")


def live_group_members(pgid):
    """Linux process group membership; zombies are not executing processes."""
    live = []
    for path in Path("/proc").glob("[0-9]*/stat"):
        try:
            # comm can contain spaces/parentheses; fields follow its final ')'.
            fields = path.read_text().rsplit(")", 1)[1].split()
            if int(fields[2]) == pgid and fields[0] not in ("Z", "X"):
                live.append(int(path.parent.name))
        except (FileNotFoundError, ProcessLookupError, IndexError, ValueError):
            continue
    return live


def terminate_group(child, require_graceful=False):
    pgid=child.pid
    def send(sig):
        try:
            os.killpg(pgid,sig)
        except ProcessLookupError:
            pass
    if child.poll() is None or live_group_members(pgid):
        send(signal.SIGTERM)
    end=time.monotonic()+45
    while time.monotonic()<end:
        child.poll()  # reap the direct child even if it already exited
        if child.returncode is not None and not live_group_members(pgid):
            if require_graceful:
                require(child.returncode==0,"native graceful stop exit mismatch")
            return
        time.sleep(.1)
    send(signal.SIGKILL)
    end=time.monotonic()+10
    while time.monotonic()<end:
        child.poll()
        if child.returncode is not None and not live_group_members(pgid):
            raise RuntimeError("runtime required forced termination")
        time.sleep(.1)
    raise RuntimeError("live runtime process group remains")


@contextlib.contextmanager
def process(argv, log, env=None, require_graceful=False):
    with open(log, "xb") as stream:
        child = subprocess.Popen(argv, cwd=WORK, env=env, stdin=subprocess.DEVNULL,
                                 stdout=stream, stderr=stream, start_new_session=True)
        primary=None
        try:
            yield child
        except BaseException as exc:
            primary=exc
            raise
        finally:
            try:
                terminate_group(child,require_graceful)
            except Exception as cleanup:
                if primary is None:
                    raise
                # Preserve the original application error; report cleanup
                # separately. The controller still verifies the systemd cgroup.
                print(f"RUNTIME_CLEANUP=HOLD error={type(cleanup).__name__}",file=sys.stderr,flush=True)
                if hasattr(primary,"add_note"):
                    primary.add_note("Runtime group cleanup failed; inspect managed cgroup.")

def no_listener(port):
    with socket.socket() as sock:
        sock.settimeout(1)
        return sock.connect_ex(("127.0.0.1", port)) != 0


@contextlib.contextmanager
def reserved_port(port):
    with socket.socket() as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind(("127.0.0.1", port))
        sock.listen()
        yield


def persistent(paths):
    return {str(p): digest(p) for p in paths}


def native_check(binary, config, log, provision=False):
    argv = [str(binary), "-config", str(config), "-provision" if provision else "-check"]
    with open(log, "xb") as stream:
        subprocess.run(argv, cwd=WORK, stdin=subprocess.DEVNULL, stdout=stream, stderr=stream,
                       check=True, timeout=300)
    # This marker is emitted by the official binary after native replay.
    found = re.findall(r"MAINNET_STATE_OK digest=([0-9a-f]{64}) height=([0-9]+)", log.read_text())
    require(len(found) == 1 and int(found[0][1]) == CHECKPOINT_HEIGHT,
            "canonical native replay marker mismatch")
    return found[0][0]


class HVMObserver:
    def __init__(self, *, inject_bind_failure=True):
        self.counter = 0
        self.inject_bind_failure = inject_bind_failure
        self.binaries = {name: APP / name / "hashburst-mainnet" for name in ("one", "two", "failed")}
        for binary in self.binaries.values():
            require(digest(binary) == HVM_RUNTIME_SHA and os.access(binary, os.X_OK),
                    "signed HVM runtime bytes changed")
        for name, pin in LEDGER_PINS.items():
            require(digest(STATE / name) == pin, "R6 staged ledger changed")
        require(digest(APP / "protocol.freeze.json") == PROTOCOL_SHA, "HVM protocol changed")
        require(not KEY.exists() and not (STATE / "runtime.pin").exists(),
                "fresh isolated identity/state required")
        p = subprocess.run([str(APP / "hvm-observer-identity"), "-key", str(KEY)],
                           cwd=WORK, check=True, text=True, capture_output=True, timeout=30)
        self.peer = p.stdout.strip()
        require(stat.S_IMODE(KEY.stat().st_mode) == 0o600, "observer key mode")
        cp = read_json(APP / "checkpoint.public.json")
        self.config = WORK / "hvm.json"
        with self.config.open("x") as stream:
            json.dump(render_hvm_config(cp, read_json(APP / "protocol.freeze.json"), self.peer), stream)
        self.pin = native_check(self.binaries["one"], self.config, WORK / "hvm-provision.log", True)
        require(native_check(self.binaries["one"], self.config, WORK / "hvm-check.log") == self.pin,
                "native replay after provisioning changed pin")
        self.paths = [KEY, self.config, STATE / "runtime.pin", *[STATE / n for n in LEDGER_PINS],
                      STATE / "consensus-votes.jsonl", STATE / "consensus-bft-signatures.jsonl"]
        for n in ("consensus-votes.jsonl", "consensus-bft-signatures.jsonl"):
            require((STATE / n).stat().st_size == 0, "observer must not vote or sign")
        self.before = persistent(self.paths)
        print("V221_HVM_NATIVE_REPLAY=PASS", flush=True)

    def continuity(self):
        return persistent(self.paths)

    @contextlib.contextmanager
    def role(self, generation):
        self.counter += 1
        log = WORK / f"hvm-{generation}-{self.counter}.log"
        argv = [str(self.binaries[generation]), "-config", str(self.config)]
        if generation == "failed" and self.inject_bind_failure:
            with reserved_port(HVM_PORT):
                with process(argv, log) as p:
                    try:
                        rc = p.wait(timeout=120)
                    except subprocess.TimeoutExpired as e:
                        raise RuntimeError("native bind failure not established") from e
                    require(rc != 0 and "address already in use" in log.read_text().lower(),
                            "actual HVM bind failure not verified")
            raise ExpectedBindFailure("native HVM port conflict observed")
        require(no_listener(HVM_PORT), "unexpected existing HVM listener")
        with process(argv, log, require_graceful=True) as p:
            def check():
                return p.poll() is None and hvm_health(http_health(HVM_PORT), self.peer, self.pin)
            wait_health(check, p)
            yield check
        require(no_listener(HVM_PORT), "HVM listener survives stop")

    def final_check(self):
        require(native_check(self.binaries["one"], self.config, WORK / "hvm-final-check.log") == self.pin,
                "native replay after rollback changed pin")
        require(self.continuity() == self.before, "HVM identity/ledger/journal changed")


class TEPObserver:
    """Canonical checkpoint observer; requires independent public evidence pins."""
    def __init__(self, evidence, pins, state, logs, port=TEP_PORT, source=APP / "tep" / "src"):
        from hashburst_tep.mainnet_observer import ObserverState
        require(len(pins) == 3 and all(re.fullmatch(r"[a-f0-9]{64}", p) for p in pins),
                "independent TEP pins required")
        self.evidence, self.pins, self.state, self.logs = Path(evidence), tuple(pins), Path(state), Path(logs)
        self.port, self.source, self.count = port, Path(source), 0
        obj = ObserverState(self.state, self.evidence, self.pins)
        try:
            require(tep_health(obj.health(), self.pins), "canonical TEP evidence admission health")
        finally:
            obj.close()

    def continuity(self):
        return persistent([self.state / "accepted-checkpoint.json", self.evidence])

    @contextlib.contextmanager
    def role(self, generation):
        self.count += 1
        args = [sys.executable, "-B", "-m", "hashburst_tep.mainnet_observer",
                "--evidence", str(self.evidence), "--state-dir", str(self.state),
                "--evidence-sha256", self.pins[0], "--genesis-id", self.pins[1],
                "--checkpoint-id", self.pins[2], "--port", str(self.port)]
        env = dict(os.environ, PYTHONPATH=str(self.source), PYTHONDONTWRITEBYTECODE="1")
        require(no_listener(self.port), "unexpected TEP listener")
        # Work directory is private and fixed by the host supervisor.
        with process(args, self.logs / f"tep-{generation}-{self.count}.log", env=env) as p:
            def check():
                return p.poll() is None and tep_health(http_health(self.port), self.pins)
            wait_health(check, p)
            yield check
        require(no_listener(self.port), "TEP listener survives stop")

    @contextlib.contextmanager
    def staged_role(self, generation, target):
        from lib.v221_tep_observer_release import BUNDLE, validate_staged
        target = Path(target)
        validate_staged(target / BUNDLE, target / "tep-observer")
        self.source = target / "tep-observer" / "src"
        with self.role(generation) as probe:
            yield probe


class JointObservers:
    """Concrete HVM and TEP adapters for the one-graph isolated host acceptance."""
    def __init__(self):
        private_environment()
        require(read_json(APP / "tep" / "RELEASE.json") == {
            "source_commit": TEP_RELEASE_SHA, "sha256": TEP_RELEASE_DIGEST,
            "scope": "checkpoint-observer", "production_activation": False,
            "live_federation_verified": False}, "TEP official release receipt mismatch")
        t = read_json(APP / "tep-pins.json")
        require(set(t) == {"evidence_sha256", "genesis_id", "checkpoint_id"},
                "unexpected TEP pin fields")
        pins = (t["evidence_sha256"], t["genesis_id"], t["checkpoint_id"])
        require((APP / "tep-evidence-scope").read_text().strip() == "historical-g7"
                and pins == HISTORICAL_G7_PINS, "joint acceptance requires admitted archived G7 evidence")
        # A late WebApp bind conflict exercises rollback of every earlier
        # role, rather than failing before the downstream roles start.
        self.hvm = HVMObserver(inject_bind_failure=False)
        self.tep = TEPObserver(APP / "tep-evidence.json", pins, WORK / "tep-state", WORK)
        self.initial = self.continuity()

    def roles(self, generations):
        def observer_role(generation):
            return self.tep.staged_role(generation, generations[generation])
        return (Role("hvm-mainnet-observer", (), self.hvm.role),
                Role("tep-canonical-checkpoint-observer", ("hvm-mainnet-observer",), observer_role))

    def continuity(self):
        return {"hvm": self.hvm.continuity(), "tep": self.tep.continuity()}

    def final_check(self):
        self.hvm.final_check()
        require(self.continuity() == self.initial and no_listener(HVM_PORT) and no_listener(TEP_PORT),
                "joint observer stop or state continuity failure")


def run_joint():
    from tests.v221_isolated_lifecycle import run as run_graph
    observers = JointObservers()
    root = WORK / "fullnode"
    root.mkdir(mode=0o700)
    run_graph(APP / "cache", APP / "enrollment.zip", root, observers=observers)
    print("V221_ONE_PASS_RELEASE_AUTHORIZED=NO", flush=True)


def run():
    private_environment()
    hvm = HVMObserver()
    roles = [Role("hvm-mainnet-observer", (), hvm.role)]
    pins_path = APP / "tep-pins.json"
    tep = None
    tep_scope = None
    if pins_path.exists():
        require(read_json(APP / "tep" / "RELEASE.json") == {
            "source_commit": TEP_RELEASE_SHA, "sha256": TEP_RELEASE_DIGEST,
            "scope": "checkpoint-observer", "production_activation": False,
            "live_federation_verified": False}, "TEP official release receipt mismatch")
        t = read_json(pins_path)
        require(set(t) == {"evidence_sha256", "genesis_id", "checkpoint_id"}, "unexpected TEP pin fields")
        pins = (t["evidence_sha256"], t["genesis_id"], t["checkpoint_id"])
        tep_scope = (APP / "tep-evidence-scope").read_text().strip()
        require(tep_scope in ("historical-g7", "operator-pinned"), "unsupported TEP evidence scope")
        if tep_scope == "historical-g7":
            require(pins == HISTORICAL_G7_PINS, "historical G7 evidence pins differ")
        tep = TEPObserver(APP / "tep-evidence.json", pins, WORK / "tep-state", WORK)
        print("V221_TEP_EVIDENCE_SCOPE=" + tep_scope, flush=True)
        roles.append(Role("tep-canonical-checkpoint-observer", ("hvm-mainnet-observer",), tep.role))
    else:
        print("V221_CANONICAL_TEP_MAINNET_EVIDENCE=HOLD", flush=True)

    def continuity():
        return {"hvm": hvm.continuity(), "tep": tep.continuity() if tep else None}
    journal = WORK / "journal"
    journal.mkdir(mode=0o700)
    initial = continuity()
    life = Lifecycle(journal, roles, continuity)
    with life.session():
        life.activate("one")
        life.activate("two")
        try:
            life.activate("failed")
        except ExpectedBindFailure:
            require(life.current == "two" and life.health() and continuity() == initial,
                    "same-generation rollback not verified")
        else:
            raise RuntimeError("native bind fault not injected")
        life.stop()
    hvm.final_check()
    require(continuity() == initial and no_listener(HVM_PORT)
            and (not tep or no_listener(TEP_PORT)), "post-stop continuity")
    print("V221_HVM_SIGNED_MAINNET_ISOLATED_LIFECYCLE=PASS", flush=True)
    print("V221_HVM_REAL_BIND_FAILURE_ROLLBACK=PASS", flush=True)
    print("V221_HVM_OBSERVER_IDENTITY_LEDGER_CONTINUITY=PASS", flush=True)
    print("V221_CANONICAL_TEP_CHECKPOINT_LIFECYCLE=" + ("PASS" if tep else "HOLD"), flush=True)
    if tep_scope == "historical-g7":
        print("V221_TEP_HISTORICAL_G7_CHECKPOINT_LIFECYCLE=PASS", flush=True)
    print("V221_HVM_CONNECTED_MAINNET=NOT_TESTED", flush=True)
    print("V221_TEP_LIVE_FEDERATION=NOT_TESTED", flush=True)
    print("V221_FULLNODE_MAINNET_HOST_LIFECYCLE=HOLD", flush=True)
    print("V221_ONE_PASS_RELEASE_AUTHORIZED=NO", flush=True)
    print("PRODUCTION_ACTIVATION=NO", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--joint", action="store_true")
    args = parser.parse_args()
    if args.joint:
        # Run through the canonical module name so the graph's concrete type
        # guard also succeeds when the entry point is invoked with python -m.
        from lib.v221_mainnet_observer_lifecycle import run_joint as canonical_joint
        canonical_joint()
    else:
        run()
