import tempfile, unittest
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from lib.foundation_certificates import Registry

class CertificateTest(unittest.TestCase):
    def test_persistent_revocation(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"registry.db"
            k=Ed25519PrivateKey.generate()
            r=Registry(p)
            c,s=r.issue(k,"ab"*32)
            self.assertTrue(r.verify(k.public_key(),c,s))
            r.revoke(c["serial"])
            r.close()
            r=Registry(p)
            with self.assertRaises(ValueError):
                r.verify(k.public_key(),c,s)
            r.close()
