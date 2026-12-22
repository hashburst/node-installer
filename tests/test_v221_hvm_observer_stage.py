import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from lib import v221_hvm_observer_stage as m


class HvmStageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "source"
        self.source.mkdir()
        (self.source / "ledger").mkdir()
        self.checkpoint = {"chain_id": 4735489, "checkpoint_height": 8,
                           "genesis_hash": "a"*64, "checkpoint_hash": "b"*64,
                           "validator_set": {"validators": [{"peer_id": str(i)} for i in range(4)]}}
        (self.source / "CHECKPOINT.json").write_text(json.dumps(self.checkpoint))
        self.proto = self.root / "protocol.json"
        self.proto.write_text(json.dumps({"chain_id": 4735489, "mainnet_bootstrap_end": 8,
                                          "consensus_activation_height": 9}))
        pins = {}
        for name in m.LEDGER_PINS:
            p = self.source / "ledger" / name
            p.write_bytes(name.encode())
            pins[name] = hashlib.sha256(name.encode()).hexdigest()
        self.addCleanup(patch.stopall)
        patch.object(m, "LEDGER_PINS", pins).start()
        patch.object(m, "PROTOCOL_SHA", hashlib.sha256(self.proto.read_bytes()).hexdigest()).start()
        self.dest = self.root / "stage"

    def test_only_public_allowlist_copied(self):
        (self.source / "ledger" / "consensus.key").write_text("synthetic secret")
        receipt = m.stage(self.source, self.proto, self.dest)
        self.assertEqual(set(x.name for x in (self.dest / "state").iterdir()), set(m.LEDGER_PINS))
        self.assertFalse(receipt["private_key_copied"])
        self.assertEqual(receipt["native_replay"], "NOT_TESTED")

    def test_mutated_ledger_refused(self):
        (self.source / "ledger" / "blockchain.idx").write_bytes(b"tampered")
        with self.assertRaises(ValueError):
            m.stage(self.source, self.proto, self.dest)
        self.assertFalse(self.dest.exists())

    def test_mutated_protocol_refused(self):
        self.proto.write_bytes(b"tampered")
        with self.assertRaises(ValueError):
            m.stage(self.source, self.proto, self.dest)

    def test_wrong_checkpoint_refused(self):
        self.checkpoint["checkpoint_height"] = 0
        (self.source / "CHECKPOINT.json").write_text(json.dumps(self.checkpoint))
        with self.assertRaises(ValueError):
            m.stage(self.source, self.proto, self.dest)

    def test_symlink_refused(self):
        target = self.source / "ledger" / "blockchain.idx"
        external = self.root / "index"
        target.rename(external)
        target.symlink_to(external)
        with self.assertRaises(ValueError):
            m.stage(self.source, self.proto, self.dest)

    def test_existing_destination_preserved(self):
        self.dest.mkdir()
        (self.dest / "keep").write_text("existing")
        with self.assertRaises(ValueError):
            m.stage(self.source, self.proto, self.dest)
        self.assertEqual((self.dest / "keep").read_text(), "existing")


if __name__ == "__main__":
    unittest.main()
