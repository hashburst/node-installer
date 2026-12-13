import base64,json,unittest
from pathlib import Path
from cryptography.exceptions import InvalidTag
from lib import hik,foundation_enrollment as e,legacy_adapter as l

class Preview(unittest.TestCase):
    def test_roundtrip_and_replay(self):
        identity=hik.generate()
        box=hik.seal(identity,"test-only-password-123")
        self.assertEqual(hik.unseal(box,"test-only-password-123"),identity)
        with self.assertRaises(InvalidTag):
            hik.unseal(box,"wrong-password-123")
        c=e.challenge(base64.b64decode(identity["identity_public"]).hex(),"ab"*32,"it")
        sig=hik.sign(identity,e.message(c))
        used=set()
        self.assertFalse(e.verify(c,sig,c,used)["membership_issued"])
        with self.assertRaises(ValueError):
            e.verify(c,sig,c,used)
    def test_hold(self):
        matrix=json.loads(Path("docs/foundation/legacy-full-node-matrix.json").read_text())
        for mode in ("clean-install","legacy-upgrade","federation","rotation"):
            self.assertEqual(l.plan(matrix,mode,{})["decision"],"HOLD")
