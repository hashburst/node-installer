import unittest,tempfile
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
from lib.foundation_enrollment import message
from lib.mining_config import stage

class MiningConfigTest(unittest.TestCase):
    def test_signed_staging(self):
        key=Ed25519PrivateKey.generate()
        pub=key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw)
        intent=dict(domain="hashburst-mining-config-v1",worker="worker1",sequence=1,expires=200,pool="ViaBTC",algorithm="SHA256d",credential_ref="local-pool")
        with tempfile.TemporaryDirectory() as d:
            sig=key.sign(message(intent))
            self.assertFalse(stage(d,intent,sig,pub,"worker1",100)["activation_authorized"])
            with self.assertRaises(ValueError): stage(d,intent,sig,pub,"worker1",100)
            with self.assertRaises(ValueError): stage(d,intent,sig,pub,"worker2",100)
            with self.assertRaises(ValueError): stage(d,intent,sig,pub,"worker1",201)
