import hashlib, importlib.machinery, importlib.util, json, pathlib, tempfile, unittest
R=pathlib.Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('stage',str(R/'bin/hb-v221-stage'))
spec=importlib.util.spec_from_loader(loader.name,loader); m=importlib.util.module_from_spec(spec); loader.exec_module(m)
class StageTests(unittest.TestCase):
    def test_digest(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'asset'; p.write_bytes(b'good'); h=hashlib.sha256(b'good').hexdigest(); m.verify(p,h)
            p.write_bytes(b'bad')
            with self.assertRaises(ValueError): m.verify(p,h)
    def test_lock(self):
        d=json.loads(m.LOCK.read_text()); self.assertFalse(d['activation_authorized']); self.assertEqual(len(d['assets']),4)
    def test_missing(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError,'release digest not pinned'): m.stage(d)
            self.assertEqual(list(pathlib.Path(d).iterdir()),[])
if __name__=='__main__': unittest.main()
