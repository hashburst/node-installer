import unittest
from lib.v221_mainnet_bindings import CHAIN_ID, MainnetHold, hvm_health

def valid():
    return dict(ok=True,network="mainnet",chain_id=CHAIN_ID,role="observer",
                node_id="test-node",peer_id="test-peer",config_digest="a"*64,
                height=20,finalized_height=19,peer_count=2,
                p2p_enabled=True,reactor_status_fresh=True)

class MainnetInterfaceTests(unittest.TestCase):
    def test_application_health_is_not_signature_or_lifecycle(self):
        r=hvm_health(valid())
        self.assertEqual(r["application_health"],"PASS")
        self.assertEqual(r["signed_package"],"NOT_VERIFIED")
        self.assertEqual(r["start_stop_rollback"],"NOT_TESTED")
    def test_wrong_chain_genesis_state_peer_or_health_fails_closed(self):
        for changed in ({"network":"testnet"},{"chain_id":4735490},
                        {"chain_id":True},{"peer_count":0},
                        {"finalized_height":-1},{"finalized_height":21},
                        {"reactor_status_fresh":False},{"config_digest":"0"}):
            with self.subTest(changed=changed):
                with self.assertRaises(MainnetHold):
                    hvm_health(dict(valid(),**changed))
if __name__=="__main__":
    unittest.main()
