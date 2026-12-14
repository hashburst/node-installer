import unittest
from unittest.mock import patch
from lib.rainbowminer_adapter import render_setup
from lib.ai1_adapter import candidate
from lib.systemd_mining import MiningService

class RuntimeAdapters(unittest.TestCase):
    def test_preserve(self):
        old = {"WorkerName":"rig", "Wallet":"wallet", "APIKey":"secret",
               "Config":{"Pools":["NiceHash","ViaBTC"],"Coins":["BTC"]}}
        intent = {"pool":"ViaBTC","algorithm":"SHA256","credential_ref":"local"}
        new = render_setup(old,intent,worker_alias="rig",credential_ref="local",algorithms={"SHA256"})
        self.assertEqual(new["Config"]["Pools"],["ViaBTC"])
        new["Config"]["Pools"] = old["Config"]["Pools"]
        self.assertEqual(new,old)
        with self.assertRaises(ValueError):
            render_setup(old,intent,worker_alias="other",credential_ref="local",algorithms={"SHA256"})

    def test_shadow(self):
        report = {"schema":"hashburst-accelerator-shadow-v1","mode":"shadow",
                  "apply_supported":False,"created_at":10,"expires_at":20,
                  "decisions":[{"worker":"digest","action":"recommend_profile","candidate_profile":"p"}]}
        self.assertFalse(candidate(report,worker_digest="digest",now=15)["activation_authorized"])
        with self.assertRaises(ValueError):
            candidate(report,worker_digest="digest",now=20)

    @patch("lib.systemd_mining.subprocess.run")
    def test_service(self, run):
        self.assertTrue(MiningService("rainbowminer.service").restart())
        self.assertEqual(run.call_count,2)
        with self.assertRaises(ValueError):
            MiningService("--help.service")
