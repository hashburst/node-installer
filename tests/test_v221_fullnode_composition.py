"""Signed eight-role software inventory and refusal tests."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from lib import v221_fullnode_composition as m

class Composition(unittest.TestCase):
    def _fixture(self, root):
        assets = [
            {"repository": x} for x in
            ("hashburst/node", "hashburst/tep", "hashburst/mining-accelerator",
             "hashburst/HashBurst-Blockchain-WebApp-Core", "hashburst/HashburstMiner")
        ]
        for rel in (
            "node/HashBurst-Node-v0.2.2/hb_node.py",
            "node/HashBurst-Node-v0.2.2/release/production-policy-v0.2.2.json",
            "tep/tep-v1.0.0-mainnet.tar.gz",
            "mining-accelerator/HashBurst-Mining-Accelerator-0.1.4/accelerator.py",
            "HashburstMiner/HashburstMiner",
            "HashBurst-Blockchain-WebApp-Core/web3/index.html"):
            p = root/"prepared"/rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(b"\x7fELF\x02\x01"+b"\0"*12+b"\x3e\0" if rel.endswith("/HashburstMiner")
                          else b"fixture")
        (root/"prepared/PREPARED.json").write_text(json.dumps({
            "activation_authorized": False, "assets": assets
        }))
        (root/"distribution").mkdir()
        (root/"distribution/v221-artifact-lock.json").write_text(json.dumps({
            "activation_authorized": False, "assets": assets
        }))
        (root/"distribution/HASHBURST-NODE-INSTALLER-V2.2.1-COMPOSITION.json").write_text(json.dumps({
            "components": {"node": {"release": "v0.2.2"},
                           "hm1": {"state": "SIGNED_RELEASE_BOUND"},
                           "hvm": {"release": "v1.0.1-mainnet"}}
        }))
        for path in ("bin/hb-hvm-release", "bin/hb-hvm-service",
                     "systemd/hashburst-node.service", "systemd/hashburst-tep.service",
                     "systemd/hashburst-files.service", "hbfiles/hb_files.py",
                     "aggregator/hb_aggregator.py"):
            p = root/path
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("fixture")

    def test_inventory_and_fail_closed(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self._fixture(root)
            with patch.object(m, "ROOT", root):
                report = m.evaluate(root/"prepared")
                self.assertEqual(len(report["software_roles"]), 8)
                self.assertEqual(report["host_service_activation"], "NOT_TESTED")
                self.assertFalse(report["automatic_production_apply"])
                snapshot = {p.relative_to(root).as_posix():p.read_bytes()
                            for p in root.rglob("*") if p.is_file()}
                self.assertEqual(snapshot, {p.relative_to(root).as_posix():p.read_bytes()
                                            for p in root.rglob("*") if p.is_file()})
                receipt = root/"prepared/PREPARED.json"
                payload = json.loads(receipt.read_text())
                payload["activation_authorized"] = True
                receipt.write_text(json.dumps(payload))
                with self.assertRaisesRegex(ValueError, "receipt"):
                    m.evaluate(root/"prepared")
                payload["activation_authorized"] = False
                receipt.write_text(json.dumps(payload))
                (root/"prepared/HashburstMiner/HashburstMiner").write_bytes(b"not an executable")
                with self.assertRaisesRegex(ValueError, "architecture"):
                    m.evaluate(root/"prepared")

if __name__ == "__main__":
    unittest.main()
