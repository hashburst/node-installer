import unittest
from lib.legacy_adapter import FILES
from lib.legacy_distribution import VERSIONS, recognize
from lib.legacy_schema_adapter import normalize

class DistributionTests(unittest.TestCase):
    def test_observed_layouts(self):
        self.assertEqual(sum(map(len,VERSIONS.values())),27)
        for family, versions in VERSIONS.items():
            for version in versions:
                missing={"RainbowMiner/Config"}
                if family=="freeInstall":
                    missing.update(("RainbowMiner/setup.json","configs/common_data.json","configs/routines.json","configs/this_machine.json"))
                elif family=="mcm" and version=="3.2.5":
                    missing.add("RainbowMiner/setup.json")
                result=recognize(family,version,"hblite" if family=="freeInstall" else "hb",set(FILES)-missing)
                self.assertTrue(result["layout_matches"])
                self.assertFalse(result["installed_state_verified"])
                self.assertFalse(result["activation_authorized"])
    def test_unknown(self):
        with self.assertRaises(ValueError):
            recognize("mcm","9.0.0","hb",FILES)
    def test_normalize(self):
        result=normalize({"RainbowMiner/setup.json":b'{"WorkerName":"worker1"}',
                          "configs/common_data.json":b'{"nh_api_key":"secret","mining_wallet":"wallet"}'})
        self.assertEqual(result["worker_alias"],"worker1")
        self.assertNotIn("secret",str(result))
        self.assertFalse(result["registration_key_verified"])
    def test_duplicate(self):
        with self.assertRaises(ValueError):
            normalize({"RainbowMiner/setup.json":b'{"WorkerName":"a","WorkerName":"b"}'})
