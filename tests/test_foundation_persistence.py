import tempfile,unittest
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
from lib.foundation_enrollment import ChallengeStore,message

class Persistence(unittest.TestCase):
    def test_restart_replay(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"challenge.db"
            k=Ed25519PrivateKey.generate()
            s=ChallengeStore(p)
            c=s.issue(k.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw).hex(),"ab"*32,"en")
            sig=k.sign(message(c))
            s.close()
            s=ChallengeStore(p)
            self.assertTrue(s.consume(c,sig)["proof_verified"])
            s.close()
            s=ChallengeStore(p)
            with self.assertRaises(ValueError):
                s.consume(c,sig)
            s.close()
