import tempfile,unittest
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
from lib.foundation_authority import Authority
from lib.foundation_enrollment import message

class AuthorityTest(unittest.TestCase):
    def test_atomic_acceptance(self):
        with tempfile.TemporaryDirectory() as d:
            issuer,user=Ed25519PrivateKey.generate(),Ed25519PrivateKey.generate()
            pub=lambda k:k.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw)
            a=Authority(Path(d)/"db",issuer,pub(issuer),{"it":"ab"*32})
            with self.assertRaises(ValueError):
                a.issue(pub(user).hex(),"cd"*32,"it")
            c=a.issue(pub(user).hex(),"ab"*32,"it")
            sig=user.sign(message(c))
            cert,s=a.enroll(c,sig)
            self.assertTrue(a.check(cert,s))
            with self.assertRaises(ValueError):
                a.enroll(c,sig)
            a.revoke(cert["serial"])
            with self.assertRaises(ValueError):
                a.check(cert,s)
            a.close()
