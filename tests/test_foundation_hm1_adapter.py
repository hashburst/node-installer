"""HTTP fixtures only: these tests are NOT runtime acceptance."""
import copy
import http.server
import json
import secrets
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from lib.config_transaction import ConfigTransaction, atomic, digest
from lib.foundation_enrollment import message
from lib.hm1_adapter import NativeRuntime, collect, preflight, read_config, render_config
from lib.mining_runtime import provision_hm1


def fixture(port, token, urls=("127.0.0.1:3333", "127.0.0.1:4444"), algorithm="cn/0"):
    config = {"autosave": False, "watch": True, "donate-level": 0, "donate-over-proxy": 0,
              "cpu": {"enabled": True, "huge-pages": False, "max-threads-hint": 1},
              "randomx": {"rdmsr": False, "wrmsr": False},
              "api": {"worker-id": "hm1-fixture"},
              "http": {"enabled": True, "restricted": True, "host": "127.0.0.1",
                       "port": port, "access-token": token},
              "pools": [{"enabled": i == 0, "url": url, "algo": algorithm,
                         "user": "fixture-local-only", "pass": "fixture-placeholder",
                         "rig-id": "hm1-fixture", "tls": False}
                        for i, url in enumerate(urls)]}
    policy = dict(worker="worker-1", alias="hm1-fixture", worker_digest="fixture-digest",
                  credential_ref="fixture-local-credential", algorithms=[algorithm],
                  profiles={"next": dict(pool="ViaBTC", algorithm=algorithm, endpoint=urls[1]),
                            "prior": dict(pool="NiceHash", algorithm=algorithm, endpoint=urls[0])})
    now = int(time.time())
    report = dict(schema="hashburst-accelerator-shadow-v1", mode="shadow", apply_supported=False,
                  created_at=now, expires_at=now+300,
                  decisions=[dict(worker="fixture-digest", action="recommend_profile", candidate_profile="next")])
    return config, policy, report


def signed(config, policy, report, key, seq):
    plan = preflight(config, policy=policy, report=report)
    intent = dict(domain="hashburst-mining-config-v1", worker=plan["worker"], sequence=seq,
                  expires=report["expires_at"], pool=plan["pool"], algorithm=plan["algorithm"],
                  credential_ref=plan["credential_ref"])
    return intent, key.sign(message(intent))


class BoundaryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.target = self.root / "hm1.json"
        self.key = Ed25519PrivateKey.generate()
        self.public = self.key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
        self.token = secrets.token_hex(24)
        self.fail_route = None
        self.fail_all = False
        self.donation = 0
        self.pid = (123, 12345)
        self.counter = 0
        outer = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def do_GET(self):
                if self.path != "/2/summary" or self.headers.get("Authorization") != "Bearer " + outer.token:
                    self.send_error(401)
                    return
                cfg = json.loads(outer.target.read_bytes())
                route = next(p for p in cfg["pools"] if p["enabled"])
                healthy = not outer.fail_all and route["url"] != outer.fail_route
                data = dict(worker_id=cfg["api"]["worker-id"], donate_level=outer.donation, uptime=10,
                            connection=dict(pool=route["url"], algo=route["algo"],
                                            uptime_ms=123 if healthy else 0, diff=200 if healthy else 0),
                            results=dict(shares_good=0, shares_total=outer.counter))
                body = json.dumps(data).encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(thread.join, 3)
        self.addCleanup(server.shutdown)
        self.config, self.policy, self.report = fixture(server.server_port, self.token)
        atomic(self.target, message(self.config))
        self.runtime = NativeRuntime(lambda: self.pid, timeout=1.5)

    def invoke(self, seq=1, **overrides):
        intent, sig = signed(json.loads(self.target.read_bytes()), self.policy, self.report, self.key, seq)
        arguments = dict(policy=self.policy, report=self.report, runtime=self.runtime)
        arguments.update(overrides)
        return provision_hm1(self.root, self.target, intent, sig, self.public, **arguments)

    def test_render_preserves_everything_but_enable_flags(self):
        self.config["wallet"] = "untouched-wallet-fixture"
        plan = preflight(self.config, policy=self.policy, report=self.report)
        intent, _ = signed(self.config, self.policy, self.report, self.key, 1)
        result = render_config(self.config, intent, plan)
        expected = copy.deepcopy(self.config)
        expected["pools"][0]["enabled"] = False
        expected["pools"][1]["enabled"] = True
        self.assertEqual(result, expected)
        self.assertTrue(self.config["pools"][0]["enabled"])
        self.assertFalse(plan["activation_authorized"])

    def test_authenticated_summary_and_negative_schema(self):
        self.assertTrue(collect(self.config)["healthy"])
        wrong = copy.deepcopy(self.config)
        wrong["http"]["access-token"] = "wrong" * 6
        with self.assertRaises(ValueError):
            collect(wrong)
        self.donation = 1
        with self.assertRaises(ValueError):
            collect(self.config)
        self.donation = 0
        self.counter = -1
        with self.assertRaises(ValueError):
            collect(self.config)

    def test_signed_apply_acknowledge_and_replay(self):
        intent, sig = signed(self.config, self.policy, self.report, self.key, 1)
        def run():
            return provision_hm1(self.root, self.target, intent, sig, self.public,
                                 policy=self.policy, report=self.report, runtime=self.runtime)
        self.assertEqual(run()["phase"], "committed")
        self.assertFalse(json.loads(self.target.read_bytes())["pools"][0]["enabled"])
        with self.assertRaisesRegex(ValueError, "replayed"):
            run()

    def test_bad_signature_expired_and_stale_configuration(self):
        intent, sig = signed(self.config, self.policy, self.report, self.key, 1)
        def run(intent, sig):
            return provision_hm1(self.root, self.target, intent, sig, self.public,
                                 policy=self.policy, report=self.report, runtime=self.runtime)
        from cryptography.exceptions import InvalidSignature
        with self.assertRaises(InvalidSignature):
            run(intent, bytes(64))
        expired = dict(intent, expires=int(time.time())-1)
        with self.assertRaisesRegex(ValueError, "lifetime"):
            run(expired, self.key.sign(message(expired)))
        changed = copy.deepcopy(self.config)
        changed["pools"][1]["pass"] = "different-local-fixture"
        atomic(self.target, message(changed))
        with self.assertRaisesRegex(ValueError, "binding"):
            run(intent, sig)
        self.assertEqual(json.loads(self.target.read_bytes()), changed)

    def test_timeout_rolls_back_bytes_and_confirms_restored_route(self):
        before = self.target.read_bytes()
        self.fail_route = self.config["pools"][1]["url"]
        with self.assertRaisesRegex(RuntimeError, "acknowledgement timed out"):
            self.invoke()
        self.assertEqual(self.target.read_bytes(), before)
        self.assertFalse((self.root/".hb-intents/runtime-pending").exists())
        self.assertTrue(self.runtime.sample(read_config(self.root,self.target))["healthy"])
        with self.assertRaisesRegex(ValueError, "replayed"):
            self.invoke()
        self.fail_route = None
        self.assertEqual(self.invoke(2)["phase"], "committed")

    def test_rollback_ack_failure_keeps_marker_and_recovers_before_report(self):
        before = self.target.read_bytes()
        original = self.runtime.acknowledge
        calls = 0
        def fail_after_baseline(root, target):
            nonlocal calls
            calls += 1
            if calls == 1:
                return original(root, target)
            raise RuntimeError("fixture acknowledgement failed")
        with patch.object(self.runtime, "acknowledge", side_effect=fail_after_baseline):
            with self.assertRaisesRegex(RuntimeError, "fixture acknowledgement"):
                self.invoke()
        self.assertEqual(self.target.read_bytes(), before)
        marker = self.root/".hb-intents/runtime-pending"
        self.assertTrue(marker.exists())
        with self.assertRaisesRegex(RuntimeError, "fresh authorization"):
            provision_hm1(self.root, self.target, {}, b"", b"", policy={}, report={},
                          runtime=self.runtime)
        self.assertFalse(marker.exists())

    def test_fail_closed_config_and_policy_variants(self):
        for change in (
            lambda c: c.update(watch=False),
            lambda c: c.update(autosave=True),
            lambda c: c.update({"donate-level": 1}),
            lambda c: c["http"].update(host="0.0.0.0"),
            lambda c: c["http"].update(restricted=False),
            lambda c: c["pools"][1].update(enabled=True),
            lambda c: c["pools"][1].update(url=c["pools"][0]["url"]),
            lambda c: c["api"].update({"worker-id": "wrong"}),
            lambda c: c["pools"][1].update(algo="rx/0"),
            lambda c: c["pools"][1].update(user="different-wallet-fixture")):
            with self.subTest(change=change):
                config = copy.deepcopy(self.config)
                change(config)
                with self.assertRaises(ValueError):
                    preflight(config, policy=self.policy, report=self.report)
        expired = dict(self.report, expires_at=int(time.time())-1)
        with self.assertRaises(ValueError):
            preflight(self.config, policy=self.policy, report=expired)
        atomic(self.target, b'{"a":1,"a":2}')
        with self.assertRaisesRegex(ValueError, "duplicate"):
            read_config(self.root, self.target)

    def test_process_change_rejected(self):
        self.runtime.bind()
        self.pid = (123, 999)
        with self.assertRaisesRegex(RuntimeError, "process changed"):
            self.runtime.sample(self.config)

    def test_transaction_rejects_stale_before_digest(self):
        tx = ConfigTransaction(self.root,self.target)
        before = self.target.read_bytes()
        atomic(self.target, b'{"external":true}')
        with self.assertRaisesRegex(ValueError, "changed before"):
            tx.apply(b'{"new":true}', lambda _: True, expected_before=digest(before))
        self.assertEqual(self.target.read_bytes(), b'{"external":true}')


if __name__ == "__main__":
    unittest.main()
