import unittest
from lib import hik_protocols as h
class Protocols(unittest.TestCase):
    def test_roundtrip(self):
        data=h.generate()
        self.assertEqual(h.unseal(h.seal(data,"test-password-only-123"),"test-password-only-123"),data)
    def test_reuse_rejected(self):
        data=h.generate()
        data["keys"]["tep"]=data["keys"]["foundation"]
        with self.assertRaises(ValueError):
            h.validate(data)
