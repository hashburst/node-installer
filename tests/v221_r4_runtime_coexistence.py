"""One loopback namespace, five real components, no configuration apply.

Node v0.2.2 is signed; TEP is its bundled testnet peer, WebApp is its released
browser build, AI1 is official shadow, and HM1 is the accepted source build.
Pool, economic, registration and payout inputs are disposable fixtures.
No upgrade/rollback, production enrollment, productive mining or ownership
claim is made by this new cross-runtime gate.
"""
import contextlib
import os
import re
from pathlib import Path
import secrets
import select
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading

from lib import v221_node_acceptance as node, v221_tep_runtime as tep
from lib import v221_webapp_runtime as web
from lib.hm1_adapter import NativeRuntime, linux_process_identity, read_config
from lib.v221_ai1_release import require
from lib.v221_node_runtime import install_node
from tests.hm1_real_runtime_acceptance import pool
from tests.test_foundation_hm1_adapter import fixture
from tests.test_r3_cryptomining_hm1 import Case

ROOT = Path(__file__).resolve().parents[1]


def peer_and_browser(cache):
    """Unprivileged TEP and browser stay live across the parent observations."""
    tep.isolated()
    from playwright.sync_api import sync_playwright
    chrome = shutil.which("google-chrome") or shutil.which("chromium")
    require(chrome is not None, "real browser unavailable")
    with tempfile.TemporaryDirectory(prefix="hb-r4-public-") as directory:
        root = Path(directory)
        script = root / "peer.py"
        script.write_bytes(tep.verify_release(cache)[tep.PEER])
        script.chmod(0o500)
        state = root / "tep-state"
        state.mkdir(mode=0o700)
        with tep._peer(script, state, with_port=True) as (identity, port):
            before = node.tree_snapshot(state)
            with web.preview(web.load_bundle(cache)) as server:
                thread = threading.Thread(target=server.serve_forever, daemon=True)
                thread.start()
                try:
                    with sync_playwright() as playwright:
                        browser = playwright.chromium.launch(executable_path=chrome, headless=True,
                            args=["--disable-background-networking"])
                        try:
                            context = browser.new_context(service_workers="block")
                            page = context.new_page()
                            errors = []
                            page.on("pageerror", lambda _: errors.append("runtime exception"))
                            origin = "http://127.0.0.1:%d" % server.server_port
                            response = page.goto(origin+"/web3/", wait_until="domcontentloaded")
                            require(response is not None and response.status == 200, "WebApp load failed")
                            nav = page.locator("nav")
                            nav.wait_for(timeout=20000)
                            nav.get_by_role("button", name=re.compile("Testnet")).click()
                            page.get_by_text("4735490", exact=True).wait_for()
                            print("READY", flush=True)
                            # Parent holds the native HM1, executes AI1 advisory and
                            # observes the signed Node identity while TEP/browser live.
                            require(sys.stdin.readline() == "RECHECK\n", "R4 handshake interrupted")
                            nonce = secrets.token_bytes(32)
                            health = tep.request(port, "/health")
                            proof = tep.request(port, "/challenge",
                                ('{"challenge":"'+nonce.hex()+'"}').encode())
                            require(tep.verify_challenge(health, proof, nonce) == identity
                                    and tep.request(port, "/genesis") == {"node_id": identity, "bound": False}
                                    and node.tree_snapshot(state) == before,
                                    "TEP identity/state changed during integrated observation")
                            nav.get_by_role("button", name=re.compile("Mainnet")).click()
                            page.get_by_text("4735489", exact=True).wait_for()
                            require(not errors, "browser runtime exception")
                            context.close()
                            print("RECHECKED", flush=True)
                        finally:
                            browser.close()
                finally:
                    server.shutdown()
                    thread.join(5)


def expect_line(child, expected, timeout):
    ready, _, _ = select.select([child.stdout], [], [], timeout)
    require(bool(ready) and child.stdout.readline().strip() == expected,
            "R4 child handshake failed: "+expected)


@contextlib.contextmanager
def public_components(cache, user):
    # The browser and TEP must be unprivileged; root holds only the disposable
    # Node install and test harness. No private state is passed to the child.
    child = subprocess.Popen(["runuser", "-u", user, "--", sys.executable, "-B", "-u",
        "-m", "tests.v221_r4_runtime_coexistence", "--public", str(cache)],
        cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        text=True, start_new_session=True)
    try:
        expect_line(child, "READY", 60)
        yield child
        require(child.wait(timeout=20) == 0, "R4 public child failed")
    finally:
        if child.poll() is None:
            child.stdin.close()
            try:
                child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(child.pid, signal.SIGTERM)
                try:
                    child.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    os.killpg(child.pid, signal.SIGKILL)
                    child.wait()
        child.stdout.close()
        if not child.stdin.closed:
            child.stdin.close()


def integrated(cache, official_source, binary, user):
    node.isolated()
    cache, binary = Path(cache).resolve(strict=True), Path(binary).resolve(strict=True)
    node.verified_package(cache)
    _, git = node.checked_source(official_source, node.SOURCE)
    with tempfile.TemporaryDirectory(prefix="hb-r4-private-") as directory, contextlib.ExitStack() as stack:
        root = Path(directory)
        old_umask = os.umask(0o077)
        stack.callback(os.umask, old_umask)
        prepared = root / "prepared"
        subprocess.run([sys.executable, "-B", str(ROOT/"bin/hb-v221-prepare"), "--cache",
            str(cache), "--target", str(prepared)], check=True, stdout=subprocess.DEVNULL, timeout=60)
        prepared_before = node.tree_snapshot(prepared)
        source = prepared/"node"/"HashBurst-Node-v0.2.2"
        runtime, state = root/"runtime", root/"node-state"
        state.mkdir(mode=0o700)
        enroll = node.extract_enrollment(git("show", node.SOURCE+":"+node.ENROLLMENT), root/"enroll")
        pw = secrets.token_hex(32)
        ns, np = node.init_identity(enroll, state, "node", pw)
        installed = install_node(source, runtime, state, version="v0.2.2").resolve()
        node.verify_installed(source, installed)
        initial = node.status(installed, ns, np, enroll, pw)
        state_before = node.tree_snapshot(state)
        runtime_before = node.tree_snapshot(installed)
        hm1 = root/"hm1-state"
        hm1.mkdir(mode=0o700)
        first = stack.enter_context(pool(respond=True))
        second = stack.enter_context(pool(respond=False))
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        cfg, _, _ = fixture(port, secrets.token_hex(24), urls=(first[0], second[0]), algorithm="rx/0")
        cfg["cpu"]["rx"] = [-1]
        cfg["randomx"]["mode"] = "light"
        cfg["colors"] = False
        cfg["log-file"] = str(hm1/"private.log")
        case = Case(hm1, cache, cfg)
        config_before = case.target.read_bytes()
        registration_before = case.snapshot.read_bytes()
        history_before = case.history.read_bytes()
        with (hm1/"miner.log").open("wb") as out, public_components(cache, user) as child:
            proc = subprocess.Popen([str(binary), "-c", str(case.target)], stdout=out,
                                    stderr=out, start_new_session=True)
            try:
                identity = lambda: linux_process_identity(proc.pid, binary, case.target)
                initial_process = identity()
                miner = NativeRuntime(identity, timeout=20)
                miner.bind()
                require(miner.acknowledge(hm1, case.target)["healthy"] and first[1].is_set(),
                        "real HM1 did not acknowledge original route")
                # Execute AI1 only after the actual runtime is healthy; use the
                # signed fixture binding, but do not sign or apply a mining intent.
                plan = case.plan()
                require(plan["activation_authorized"] is False
                        and plan["intent_fields"]["pool"] == "ViaBTC"
                        and plan["seal"]["payload"]["report"]["mode"] == "shadow",
                        "AI1 shadow boundary mismatch")
                observed = node.status(installed, ns, np, enroll, pw)
                require(initial["node_id"] == observed["node_id"]
                        and observed["control_plane"]["production_apply"] is False,
                        "Node control boundary changed")
                child.stdin.write("RECHECK\n")
                child.stdin.flush()
                expect_line(child, "RECHECKED", 45)
                sample = miner.sample(read_config(hm1, case.target))
                require(sample["healthy"] and sample["endpoint"] == first[0]
                        and sample["accepted"] == 0 and identity() == initial_process
                        and not second[1].is_set() and not any(p[2].is_set() for p in (first,second))
                        and case.target.read_bytes() == config_before
                        and case.snapshot.read_bytes() == registration_before
                        and case.history.read_bytes() == history_before
                        and not (hm1/".hb-intents").exists(),
                        "shadow observation changed native miner or route")
                require(node.tree_snapshot(state) == state_before
                        and node.tree_snapshot(installed) == runtime_before
                        and node.tree_snapshot(prepared) == prepared_before
                        and (runtime/"current").resolve() == installed,
                        "cross-runtime persistent state or verified generation changed")
            finally:
                if proc.poll() is None:
                    os.killpg(proc.pid, signal.SIGTERM)
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    os.killpg(proc.pid, signal.SIGKILL)
                    proc.wait()
    print("R4_FIVE_RUNTIME_ISOLATED_COEXISTENCE=PASS")
    print("R4_CROSS_RUNTIME_STATE_AND_SHADOW_PRESERVATION=PASS")
    print("R4_PRODUCTION_ACCOUNT_PAYOUT_AND_DEPLOYMENT=NOT_TESTED")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--public":
        peer_and_browser(Path(sys.argv[2]))
    elif len(sys.argv) == 5:
        integrated(*sys.argv[1:])
    else:
        raise SystemExit("usage: python -m tests.v221_r4_runtime_coexistence CACHE NODE_SOURCE HM1_BINARY RUNNER_USER")
