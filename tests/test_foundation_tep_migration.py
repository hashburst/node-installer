import unittest
from lib.hik_protocols import generate,seal,unseal
from lib.tep_identity_adapter import add_transport

class MigrationTest(unittest.TestCase):
    def test_preserve_existing_identity(self):
        old=generate()
        new=add_transport(old)
        self.assertEqual(len(old["keys"]),6)
        self.assertEqual(len(new["keys"]),7)
        for k,v in old["keys"].items():
            self.assertEqual(new["keys"][k],v)
        self.assertEqual(new["worker_id"],old["worker_id"])
        self.assertEqual(new["worker_auth"],old["worker_auth"])
        self.assertEqual(add_transport(new),new)
        self.assertEqual(unseal(seal(new,"test password long"),"test password long"),new)
