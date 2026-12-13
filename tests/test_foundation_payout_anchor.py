import unittest
from lib.payout_anchor import record_arguments
class AnchorTest(unittest.TestCase):
    def test_gate(self):
        o=dict(state="confirmed",confirmations=6,network="11"*32,txid="22"*32,index=0,amount_atomic=100,block="33"*32,script_sha256="44"*32)
        args=record_arguments(o,"55"*32,"66"*32,6)
        self.assertEqual(len(args),7)
        self.assertEqual(args[5],100)
        self.assertEqual(args,record_arguments(o,"55"*32,"66"*32,6))
        for state in ("pending","reorg"):
            with self.assertRaises(ValueError):
                record_arguments(dict(o,state=state),"55"*32,"66"*32,6)
