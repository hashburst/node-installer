from unittest.mock import patch
# Include HM1 signature boundaries in the existing Installer CI invocation.
from tests.test_v221_hm1_release import HM1ReleaseTests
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
        d=json.loads(m.LOCK.read_text()); self.assertFalse(d['activation_authorized']); self.assertEqual(len(d['assets']),5); self.assertEqual({a['repository'] for a in d['assets']}, {'hashburst/node','hashburst/tep','hashburst/mining-accelerator','hashburst/HashBurst-Blockchain-WebApp-Core','hashburst/HashburstMiner'})
    def test_missing(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(FileNotFoundError,'HashBurst-Node-v0.2.2.tar.gz'): m.stage(d)
            self.assertEqual(list(pathlib.Path(d).iterdir()),[])
    def test_unpinned(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d)
            lock=json.loads(m.LOCK.read_text())
            lock['assets'][0]['sha256']=None
            fixture=root/'lock.json'
            fixture.write_text(json.dumps(lock))
            cache=root/'cache'
            with patch.object(m,'LOCK',fixture):
                with self.assertRaisesRegex(ValueError,'release digest not pinned'):
                    m.stage(cache)
            self.assertEqual(list(cache.iterdir()),[])
if __name__=='__main__': unittest.main()
