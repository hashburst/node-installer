import unittest,tempfile,json,time,hashlib
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
from lib.foundation_enrollment import message
from lib.mining_runtime import provision

class RuntimeTest(unittest.TestCase):
    def test_signed_apply_rollback_replay(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"setup.json"
            old={"WorkerName":"rig","Wallet":"keep","APIKey":"keep","Config":{"Pools":["NiceHash","ViaBTC"]}}
            p.write_text(json.dumps(old));p.chmod(0o600)
            now=int(time.time())
            policy=dict(worker="w",alias="rig",worker_digest="digest",credential_ref="local",
                        profiles={"p":{"pool":"ViaBTC","algorithm":"sha256"}},algorithms=["sha256"])
            report=dict(schema="hashburst-accelerator-shadow-v1",mode="shadow",apply_supported=False,
                        created_at=now,expires_at=now+60,decisions=[dict(worker="digest",action="recommend_profile",candidate_profile="p")])
            binding=hashlib.sha256(message(dict(worker="w",alias="rig",credential="local",report=report))).hexdigest()
            intent=dict(domain="hashburst-mining-config-v1",worker="w",sequence=1,expires=now+60,
                        pool="ViaBTC",algorithm="sha256",credential_ref=binding)
            key=Ed25519PrivateKey.generate()
            pub=key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw)
            calls=[]
            class Service:
                def verify(self): return True
                def restart(self):
                    calls.append(json.loads(p.read_text())["Config"]["Pools"])
                    return True
            def run(healthy):
                return provision(d,p,intent,key.sign(message(intent)),pub,policy=policy,report=report,
                    service=Service(),observe=lambda:dict(worker="w",pool="ViaBTC",algorithm="sha256",healthy=healthy,sampled=now),now=now)
            with self.assertRaises(RuntimeError):run(False)
            self.assertEqual(json.loads(p.read_text()),old)
            self.assertEqual(calls,[["ViaBTC"],["NiceHash","ViaBTC"]])
            with self.assertRaises(ValueError):run(True)
            intent["sequence"]=2
            self.assertEqual(run(True)["phase"],"committed")
            self.assertEqual(json.loads(p.read_text())["Wallet"],"keep")
