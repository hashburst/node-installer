"""Run only with the pinned real HM1 binary inside an isolated loopback namespace.

The local stratum peers supply synthetic jobs, not production shares or payouts.
No HTTP responses are simulated; all summary evidence comes from HM1 itself.
"""
import contextlib
import json
import os
import re
import secrets
import signal
import socket
import socketserver
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from lib.config_transaction import atomic
from lib.foundation_enrollment import message
from lib.hm1_adapter import NativeRuntime, collect, linux_process_identity, read_config
from lib.mining_runtime import provision_hm1
from tests.test_foundation_hm1_adapter import fixture, signed


@contextlib.contextmanager
def pool(*, respond):
    logins = threading.Event()
    violation = threading.Event()
    response_sent = threading.Event()

    class Handler(socketserver.StreamRequestHandler):
        def handle(self):
            self.connection.settimeout(45)
            try:
                request = json.loads(self.rfile.readline(65536))
                params = request.get("params", {})
                if (request.get("method") != "login" or
                        params.get("login") != "fixture-local-only" or
                        params.get("pass") != "fixture-placeholder" or
                        params.get("rigid") != "hm1-fixture" or
                        "rx/0" not in params.get("algo", [])):
                    violation.set()
                    return
                logins.set()
                if respond:
                    # Synthetic RandomX job with a deterministic non-chain seed.
                    # Never acknowledge or forward submissions. The algorithm is
                    # the same one as the accepted upstream HM1 startup test.
                    job = dict(job_id="isolated-job", blob="0c" + "00"*75,
                               target="0100000000000000", algo="rx/0", height=1,
                               seed_hash="01"*32)
                    result = dict(id="fixture-session", status="OK", job=job,
                                  extensions=["algo"])
                    self.wfile.write(message({"id": request["id"], "jsonrpc": "2.0",
                                              "error": None, "result": result}) + b"\n")
                    self.wfile.flush()
                    response_sent.set()
                while self.rfile.readline(65536):
                    # No valid share or other payment is ever accepted.
                    pass
            except (OSError, ValueError):
                return

    class Server(socketserver.ThreadingTCPServer):
        daemon_threads = True

    with Server(("127.0.0.1", 0), Handler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield ("127.0.0.1:" + str(server.server_address[1]), logins, violation, response_sent)
        finally:
            server.shutdown()
            thread.join(3)


def diagnostics(root, peers, proc):
    # Report only fixed categories/counters from this isolated run, never the
    # raw native API body, miner log, access token or credentials.
    log_path = root/"native-private.log"
    log = log_path.read_text(errors="replace")[-65536:] if log_path.exists() else ""
    log = re.sub(r"\x1b\[[0-9;]*m", "", log)
    categories = ("incompatible/disabled algorithm", "unsupported algorithm",
                  "JSON decode failed", "new job", "use pool", "connect error",
                  "read error", "HTTP API", "configuration saved", "configuration file")
    print("HM1_NATIVE_DIAGNOSTICS=" + json.dumps({
        "process_running": proc.poll() is None,
        "login_seen": [peer[1].is_set() for peer in peers],
        "synthetic_response_sent": [peer[3].is_set() for peer in peers],
        "fixture_boundary_violation": [peer[2].is_set() for peer in peers],
        "login_error_codes": re.findall(r"login error code: (-?\d+)", log),
        "miner_log_categories": [category for category in categories if category in log],
    }, sort_keys=True), flush=True)


def main(binary):
    # Fail closed even if invoked outside the intended CI isolation wrapper.
    assert socket.if_nameindex() == [(1, "lo")], "loopback-only network namespace required"
    binary = Path(binary).resolve(strict=True)
    with tempfile.TemporaryDirectory() as temp, contextlib.ExitStack() as stack:
        root = Path(temp)
        first, second, dead = (stack.enter_context(pool(respond=value)) for value in (True, True, False))
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        token = secrets.token_hex(24)
        config, policy, report = fixture(port, token, urls=(first[0], second[0], dead[0]), algorithm="rx/0")
        config["cpu"]["rx"] = [-1]
        config["randomx"]["mode"] = "light"
        config["log-file"] = str(root/"native-private.log")
        config["colors"] = False
        policy["profiles"]["bad"] = dict(pool="Zpool", algorithm="rx/0", endpoint=dead[0])
        target = root/"hm1.json"
        atomic(target, message(config))
        key = Ed25519PrivateKey.generate()
        public = key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
        with (root/"miner.log").open("wb") as out:
            proc = subprocess.Popen([str(binary), "-c", str(target)], stdout=out, stderr=out,
                                    start_new_session=True)
            try:
                runtime = NativeRuntime(lambda: linux_process_identity(proc.pid, binary, target), timeout=20)
                original = linux_process_identity(proc.pid, binary, target)
                runtime.bind()
                baseline = runtime.acknowledge(root, target)
                assert first[1].is_set() and baseline["healthy"] and baseline["accepted"] == 0
                wrong = json.loads(target.read_bytes())
                wrong["http"]["access-token"] = secrets.token_hex(24)
                try:
                    collect(wrong)
                except ValueError:
                    pass
                else:
                    raise AssertionError("real HM1 accepted invalid API token")

                def run(seq, advisory):
                    intent, signature = signed(read_config(root,target), policy, advisory, key, seq)
                    return provision_hm1(root, target, intent, signature, public,
                                         policy=policy, report=advisory, runtime=runtime)

                result = run(1, report)
                assert result["phase"] == "committed" and second[1].is_set()
                assert linux_process_identity(proc.pid,binary,target) == original
                after = runtime.sample(read_config(root,target))
                assert after["healthy"] and after["endpoint"] == second[0] and after["uptime"] >= baseline["uptime"]
                expected = json.loads(message(config))
                expected["pools"][0]["enabled"] = False
                expected["pools"][1]["enabled"] = True
                assert read_config(root,target) == expected
                before_rollback = target.read_bytes()
                bad_report = dict(report, decisions=[dict(worker="fixture-digest", action="recommend_profile",
                                                           candidate_profile="bad")])
                try:
                    run(2, bad_report)
                except RuntimeError as err:
                    assert "acknowledgement timed out" in str(err), "unexpected failure path"
                else:
                    raise AssertionError("unacknowledged real HM1 configuration committed")
                assert dead[1].is_set(), "real HM1 did not attempt the candidate route"
                assert target.read_bytes() == before_rollback
                assert not (root/".hb-intents/runtime-pending").exists()
                restored = runtime.sample(read_config(root,target))
                assert restored["healthy"] and restored["endpoint"] == second[0]
                assert restored["accepted"] == 0 and linux_process_identity(proc.pid,binary,target) == original
                assert all(not peer[2].is_set() for peer in (first,second,dead))
                print("HM1_LOCAL_NATIVE_SIGNED_RELOAD_ROLLBACK=PASS")
                print("HM1_PRODUCTIVE_MINING=NOT_AUTHORIZED_NOT_TESTED")
            except Exception:
                diagnostics(root, (first,second,dead), proc)
                raise
            finally:
                if proc.poll() is None:
                    os.killpg(proc.pid, signal.SIGTERM)
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    os.killpg(proc.pid, signal.SIGKILL)
                    proc.wait()


if __name__ == "__main__":
    main(sys.argv[1])
