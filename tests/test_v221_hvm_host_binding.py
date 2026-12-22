import tempfile
import unittest
from pathlib import Path
from lib.v221_hvm_host_binding import BindingHold, verify_unit_text

class HvmHostUnitTests(unittest.TestCase):
    def config(self):
        return dict(schema=1,network="mainnet",role="observer",node_id="test-node",
                    checkpoint_height=10,protocol={"chain_id":4735489},
                    rpc_listen="127.0.0.1:18019",p2p_port=31317)
    def unit(self):
        return ("[Unit]\nDescription=HVM\n[Service]\n"
                "ExecStart=/opt/hvm/releases/v1.0.1-mainnet/hashburst-mainnet -config /etc/hvm/mainnet.json\n"
                "Environment=HASHBURST_CHAIN_ID=4735489\n"
                "Environment=HASHBURST_CONFIG=/etc/hvm/mainnet.json\n"
                "NoNewPrivileges=true\nProtectSystem=strict\n")
    def check(self,unit=None,cfg=None):
        return verify_unit_text(self.unit() if unit is None else unit,
                                "/opt/hvm/releases/v1.0.1-mainnet/hashburst-mainnet",
                                "/etc/hvm/mainnet.json",
                                self.config() if cfg is None else cfg)
    def test_exact_unit_binding_does_not_claim_startup(self):
        r=self.check()
        self.assertEqual(r["hvm_canonical_mainnet_unit"],"PASS")
        self.assertFalse(r["hvm_service_started"])
        self.assertEqual(r["hvm_start_stop_rollback"],"NOT_TESTED")
    def test_wrong_start_argument_refused(self):
        with self.assertRaises(BindingHold):
            self.check(self.unit().replace(" -config ", " --other-flag "))
    def test_wrong_config_chain_refused(self):
        c=self.config();c["protocol"]["chain_id"]=4735490
        with self.assertRaises(BindingHold):
            self.check(cfg=c)
    def test_unprovisioned_checkpoint_refused(self):
        c=self.config();c["checkpoint_height"]=0
        with self.assertRaises(BindingHold):
            self.check(cfg=c)
    def test_wrong_rpc_refused(self):
        c=self.config();c["rpc_listen"]="0.0.0.0:18019"
        with self.assertRaises(BindingHold):
            self.check(cfg=c)
    def test_unsigned_service_unit_cannot_count_as_release(self):
        self.assertEqual(self.check()["hvm_canonical_mainnet_unit"],"PASS")
        self.assertNotIn("hvm_software_signing",self.check())

if __name__=="__main__":
    unittest.main()
