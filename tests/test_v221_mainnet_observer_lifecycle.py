"""Contract tests and real published TEP observer on archived G7 evidence.

No HVM runtime, actual mainnet federation or host namespace claim in CI.
"""
import contextlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from lib import v221_mainnet_observer_lifecycle as m
from lib.v221_lifecycle import Lifecycle, Role


class Contracts(unittest.TestCase):
    def config(self):
        cp = {"chain_id": 4735489, "checkpoint_height": 8, "genesis_hash": "1"*64,
              "checkpoint_hash": "2"*64, "validator_peer_ids": ["12D3KooW"+c*42 for c in "ABCD"]}
        proto = {"chain_id": 4735489, "mainnet_bootstrap_end": 8, "consensus_activation_height": 9}
        return cp, proto, "12D3KooW"+"E"*42

    def test_isolated_config_never_uses_validator_key(self):
        cp, proto, peer = self.config()
        obj = m.render_hvm_config(cp, proto, peer)
        self.assertEqual(obj["role"], "observer")
        self.assertEqual(obj["validator_id"], "")
        self.assertEqual(obj["consensus_key_file"], "")
        self.assertEqual(obj["data_dir"], "/var/lib/hashburst-hvm-mainnet-ingress")
        self.assertTrue(all(x.startswith("/ip4/127.0.0.1/tcp/31318/p2p/") for x in obj["bootnodes"]))

    def test_reject_reused_validator_and_wrong_chain(self):
        cp, proto, peer = self.config()
        with self.assertRaises(ValueError):
            m.render_hvm_config(cp, proto, cp["validator_peer_ids"][0])
        with self.assertRaises(ValueError):
            m.render_hvm_config(cp, dict(proto, chain_id=4735490), peer)

    def test_hvm_health_binds_identity_checkpoint_and_no_mining(self):
        _, _, peer = self.config()
        pin = "2"*64
        obj = dict(ok=True, network="mainnet", chain_id=4735489, role="observer",
                   node_id="hb-r4-isolated-observer", peer_id=peer, config_digest=pin,
                   height=8, finalized_height=8, peer_count=0, p2p_enabled=True,
                   reactor_status_fresh=True, mining_active=False)
        self.assertTrue(m.hvm_health(obj, peer, pin))
        for key, value in [("mining_active", True), ("peer_count", 1), ("height", 9),
                           ("peer_id", "foreign"), ("config_digest", "wrong"), ("role", "validator"),
                           ("finalized_height", -1), ("reactor_status_fresh", False)]:
            self.assertFalse(m.hvm_health(dict(obj, **{key: value}), peer, pin))

    def test_tep_health_does_not_claim_federation(self):
        pins = ("a"*64, "b"*64, "c"*64)
        obj = dict(status="ok", role="checkpoint-observer", canonical_checkpoint_verified=True,
                   network_connected=False, live_federation_verified=False, validator_active=False,
                   evidence_sha256=pins[0], genesis_id=pins[1], checkpoint_id=pins[2], finalized_count=1)
        self.assertTrue(m.tep_health(obj, pins))
        for key, value in [("network_connected", True), ("validator_active", True),
                           ("live_federation_verified", True), ("checkpoint_id", "wrong")]:
            self.assertFalse(m.tep_health(dict(obj, **{key: value}), pins))


@unittest.skipUnless(os.environ.get("HB_TEP_OBSERVER_ROOT"),
                     "dedicated official TEP release workflow executes real process test")
class CanonicalTEPProcess(unittest.TestCase):
    def test_historical_g7_real_checkpoint_observer_process(self):
        root = Path(os.environ["HB_TEP_OBSERVER_ROOT"]).resolve()
        evidence = Path(__file__).parent / "evidence/tep-g7/public-evidence.json"
        pins = json.loads((evidence.parent / "pins.json").read_text())
        self.assertEqual((pins["evidence_sha256"], pins["genesis_id"], pins["checkpoint_id"]),
                         m.HISTORICAL_G7_PINS)
        from hashburst_tep.mainnet_observer import verify_evidence
        from lib.v221_tep_g7_evidence import derive
        self.assertEqual(derive(evidence.parent), evidence.read_bytes())
        record = verify_evidence(evidence.read_bytes(), *m.HISTORICAL_G7_PINS)
        self.assertEqual(record["finalized_count"], 9001)
        import socket
        with tempfile.TemporaryDirectory() as d:
            work = Path(d)
            with socket.socket() as sock:
                sock.bind(("127.0.0.1", 0))
                port = sock.getsockname()[1]
            with patch.object(m, "WORK", work):
                tep = m.TEPObserver(evidence.resolve(), m.HISTORICAL_G7_PINS, work/"state", work,
                                    port, root/"src")
                prior = tep.continuity()
                for generation in ("one", "two"):
                    with tep.role(generation) as probe:
                        self.assertTrue(probe())
                        self.assertEqual(m.http_health(port)["finalized_count"], 9001)
                self.assertEqual(tep.continuity(), prior)
                self.assertTrue(m.no_listener(port))

    @unittest.skipUnless(os.environ.get("HB_TEP_OBSERVER_BUNDLE"), "published bundle required")
    def test_generation_bound_process_and_tamper_rollback(self):
        from lib import v221_tep_observer_release as release
        import socket
        import shutil
        source = Path(os.environ["HB_TEP_OBSERVER_BUNDLE"])
        evidence = (Path(__file__).parent / "evidence/tep-g7/public-evidence.json").resolve()
        with tempfile.TemporaryDirectory() as d:
            work = Path(d)
            generations = {}
            for name in ("one", "two", "failed"):
                generation = work / name
                generation.mkdir()
                shutil.copyfile(source, generation / release.BUNDLE)
                release.stage_release(generation / release.BUNDLE, generation / "tep-observer")
                generations[name] = generation
            broken = generations["failed"] / "tep-observer/src/hashburst_tep/mainnet_observer.py"
            broken.chmod(0o644)
            broken.write_text("invalid candidate")
            broken.chmod(0o444)
            with socket.socket() as sock:
                sock.bind(("127.0.0.1", 0))
                port = sock.getsockname()[1]
            with patch.object(m, "WORK", work):
                tep = m.TEPObserver(evidence, m.HISTORICAL_G7_PINS, work/"state", work,
                                    port, generations["one"]/"tep-observer/src")
                initial = tep.continuity()
                journal = work/"journal"
                journal.mkdir(mode=0o700)
                life = Lifecycle(journal, [
                    Role("tep-observer", (), lambda name: tep.staged_role(name, generations[name]))],
                    tep.continuity)
                with life.session():
                    life.activate("one")
                    life.activate("two")
                    with self.assertRaisesRegex(ValueError, "stage bytes changed"):
                        life.activate("failed")
                    self.assertEqual(life.current, "two")
                    self.assertTrue(life.health())
                    self.assertEqual(tep.continuity(), initial)
                self.assertTrue(m.no_listener(port))
                self.assertEqual(tep.continuity(), initial)

    def test_real_observer_with_lifecycle_and_dependent_bind_fault(self):
        root = Path(os.environ["HB_TEP_OBSERVER_ROOT"]).resolve()
        evidence = Path(__file__).parent / "evidence/tep-g7/public-evidence.json"
        with tempfile.TemporaryDirectory() as d:
            work = Path(d)
            source = evidence.resolve()
            pins = m.HISTORICAL_G7_PINS
            import socket
            with socket.socket() as sock:
                sock.bind(("127.0.0.1", 0))
                port = sock.getsockname()[1]
            with socket.socket() as sock:
                sock.bind(("127.0.0.1", 0))
                fault_port = sock.getsockname()[1]
            with patch.object(m, "WORK", work):
                tep = m.TEPObserver(source, pins, work / "state", work, port, root / "src")
                @contextlib.contextmanager
                def dependent(generation):
                    # An ordinary dependent role binding a real private socket;
                    # this does not stand in for HVM or claim native HVM behavior.
                    if generation == "failed":
                        with m.reserved_port(fault_port):
                            with socket.socket() as denied:
                                denied.bind(("127.0.0.1", fault_port))
                    with m.reserved_port(fault_port):
                        yield lambda: True
                journal = work / "journal"
                journal.mkdir(mode=0o700)
                life = Lifecycle(journal, [
                    Role("tep", (), tep.role), Role("dependent-test-socket", ("tep",), dependent)],
                    tep.continuity)
                previous = tep.continuity()
                with life.session():
                    life.activate("one")
                    life.activate("two")
                    with self.assertRaises(OSError):
                        life.activate("failed")
                    self.assertEqual(life.current, "two")
                    self.assertTrue(life.health())
                    self.assertEqual(tep.continuity(), previous)
                    life.stop()
                self.assertTrue(m.no_listener(port))
                self.assertEqual(tep.continuity(), previous)
