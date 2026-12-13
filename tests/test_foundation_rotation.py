import tempfile,unittest
from pathlib import Path
from lib.worker_rotation import Rotation
class RotationTest(unittest.TestCase):
    def test_order_and_resume(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"r.db"
            r=Rotation(p)
            rid=r.stage("worker","old","new")
            with self.assertRaises(ValueError):
                r.advance(rid,"accounted","ab"*32)
            r.advance(rid,"staged","ab"*32)
            r.close()
            r=Rotation(p)
            r.advance(rid,"acknowledged","cd"*32)
            self.assertEqual(r.advance(rid,"accounted","ef"*32),"complete")
            r.close()
