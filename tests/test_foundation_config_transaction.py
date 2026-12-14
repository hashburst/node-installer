import unittest,tempfile,os
from pathlib import Path
from lib.config_transaction import ConfigTransaction

class ConfigTransactionTest(unittest.TestCase):
    def test_apply_and_rollback(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"miner.json"
            p.write_bytes(b"old");p.chmod(0o600)
            t=ConfigTransaction(d,p)
            with self.assertRaises(RuntimeError): t.apply(b"new",lambda p:False)
            self.assertEqual(p.read_bytes(),b"old")
            self.assertEqual(t.apply(b"new",lambda p:p.read_bytes()==b"new")["phase"],"committed")
            self.assertFalse(t.recover())
    def test_interrupted_apply(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"miner.json"
            p.write_bytes(b"old");p.chmod(0o600)
            t=ConfigTransaction(d,p)
            def interrupted(p): raise KeyboardInterrupt()
            with self.assertRaises(KeyboardInterrupt): t.apply(b"new",interrupted)
            self.assertEqual(p.read_bytes(),b"new")
            self.assertTrue(ConfigTransaction(d,p).recover())
            self.assertEqual(p.read_bytes(),b"old")
