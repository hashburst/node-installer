import unittest
from lib.hik_protocols import generate
from lib.ipfs_identity_adapter import personal_key,public_identity
from lib.hik import dec

class IPFSIdentityTest(unittest.TestCase):
    def test_scoped_keys(self):
        data=generate()
        private,peer=personal_key(data,"ipns")
        self.assertEqual(private[:4],bytes.fromhex("08011240"))
        self.assertEqual(private[4:36],dec(data["keys"]["ipns"]))
        self.assertEqual(len(private),68)
        self.assertTrue(peer.startswith("12D3KooW"))
        self.assertNotEqual(peer,public_identity(data,"ipfs")["peer_id"])
        self.assertEqual(peer,public_identity(data,"ipns")["peer_id"])
        with self.assertRaises(ValueError):
            personal_key(data,"foundation")
