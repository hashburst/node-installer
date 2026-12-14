import unittest,tempfile,json,time
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
from lib.foundation_enrollment import message
from lib.mining_provisioner import apply

class ProvisionerTest(unittest.TestCase):
    def test_apply_and_failed_ack(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"miner.json"
            p.write_text('{"pool":"old"}');p.chmod(0o600)
            k=Ed25519PrivateKey.generate()
            pub=k.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw)
            now=int(time.time())
            intent=dict(domain="hashburst-mining-config-v1",worker="w",sequence=1,expires=now+60,pool="ViaBTC",algorithm="sha256",credential_ref="local")
            calls=[]
            def run(healthy):
                return apply(d,p,intent,k.sign(message(intent)),pub,"w",
                    lambda old,i:{**old,"pool":i["pool"]},
                    lambda:calls.append(json.loads(p.read_text())["pool"]),
                    lambda:dict(worker="w",pool="ViaBTC",algorithm="sha256",healthy=healthy,sampled=now),now)
            with self.assertRaises(RuntimeError):run(False)
            self.assertEqual(calls,["ViaBTC","old"])
            with self.assertRaises(ValueError):run(True)
            intent["sequence"]=2
            self.assertEqual(run(True)["phase"],"committed")
