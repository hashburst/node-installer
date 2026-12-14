import tempfile,unittest
from cryptography.exceptions import InvalidTag
PASSWORD='fixture-only-password'
from pathlib import Path
from lib.legacy_adapter import FILES,FAMILIES
from lib.legacy_transaction import migrate,restore_inactive,inventory

class LegacyTransactionTest(unittest.TestCase):
    def test_all_family_labels_restore_and_rejection(self):
        for family in FAMILIES:
            with self.subTest(family=family), tempfile.TemporaryDirectory() as d:
                root=Path(d); source=root/"legacy"; source.mkdir()
                work=root/"work"; work.mkdir(mode=0o700)
                for name in FILES:
                    p=source/name
                    if name.endswith("/Config"): p=p/"pool.json"
                    p.parent.mkdir(parents=True,exist_ok=True)
                    p.write_bytes(b'{"wallet":"fixture","apikey":"fixture","WorkerName":"fixture"}')
                old=inventory(source)
                with self.assertRaises(RuntimeError): migrate(source,work,family,"fixture",lambda p:False,password=PASSWORD)
                self.assertEqual(inventory(source),old)
                self.assertFalse(list(work.glob("generation-*")))
                def interrupt(p): raise KeyboardInterrupt
                with self.assertRaises(KeyboardInterrupt): migrate(source,work,family,"fixture",interrupt,password=PASSWORD)
                self.assertFalse(list(work.glob("pending-*")))
                g=migrate(source,work,family,"fixture",lambda p:inventory(p)==old,password=PASSWORD)
                restore_inactive(g,work/"restored",password=PASSWORD)
                self.assertEqual(inventory(work/"restored"),old)
                self.assertEqual(inventory(source),old)
                self.assertFalse((g/"backup").exists())
                with self.assertRaises(InvalidTag): restore_inactive(g,work/"wrong",password="wrong-password-123")
                self.assertFalse((work/"wrong").exists())
                backup=g/"backup.hbenc"
                raw=backup.read_bytes()
                backup.write_bytes(raw[:-1]+bytes([raw[-1]^1]))
                with self.assertRaises(InvalidTag): restore_inactive(g,work/"bad",password=PASSWORD)
                self.assertFalse((work/"bad").exists())
                (source/FILES[0]).unlink()
                (source/FILES[0]).symlink_to("/etc/passwd")
                with self.assertRaises(ValueError): migrate(source,work,family,"fixture",lambda p:True,password=PASSWORD)
