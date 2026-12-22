import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from lib import v221_tep_observer_release as observer

class ObserverReleaseTests(unittest.TestCase):
    def test_release_pin_no_activation(self):
        pin = observer.release_pin()
        self.assertEqual(pin["state"], "attested_release_published")
        self.assertFalse(pin["production_activation_authorized"])

    def test_wrong_bytes(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / observer.BUNDLE
            p.write_bytes(b"not the candidate")
            with self.assertRaisesRegex(ValueError, "digest mismatch"):
                observer.verify_release(p)

    def test_symlink_refused(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "target"
            p.write_bytes(b"not the candidate")
            link = Path(d) / observer.BUNDLE
            link.symlink_to(p)
            with self.assertRaises(OSError):
                observer.verify_release(link)

    def test_wrong_lock_scope(self):
        p = observer.release_pin()
        import json
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "distribution").mkdir()
            p["production_activation_authorized"] = True
            (root / "distribution/v221-artifact-lock.json").write_text(json.dumps({
                "activation_authorized": False, "assets": [], "tep_observer": p}))
            with patch.object(observer, "ROOT", root):
                with self.assertRaisesRegex(ValueError, "release lock mismatch"):
                    observer.release_pin()

    @unittest.skipUnless(os.environ.get("HB_TEP_OBSERVER_BUNDLE"), "real published bundle not supplied")
    def test_published_bundle_bytes_and_stage(self):
        path = Path(os.environ["HB_TEP_OBSERVER_BUNDLE"])
        self.assertIn("src/hashburst_tep/mainnet_observer.py", observer.verify_release(path))
        with tempfile.TemporaryDirectory() as d:
            tamper = Path(d) / "tampered.tar.gz"
            tamper.write_bytes(path.read_bytes() + b"X")
            with self.assertRaises(ValueError):
                observer.verify_release(tamper)
            dest = Path(d) / "stage"
            observer.stage_release(path, dest)
            actual = {p.relative_to(dest).as_posix(): p.read_bytes() for p in
                      dest.rglob("*.py")}
            expected = {k: v for k, v in observer.verify_release(path).items()
                        if k.startswith("src/hashburst_tep/") and k.endswith(".py")}
            self.assertEqual(actual, expected)
            self.assertFalse(dest.stat().st_mode & 0o222)
            self.assertEqual(observer.validate_staged(path, dest), observer.stage_receipt())
            cached = Path(d) / observer.BUNDLE
            cached.write_bytes(path.read_bytes())
            self.assertEqual(observer.ensure_cached(Path(d)), cached)
            changed = dest / "src/hashburst_tep/mainnet_observer.py"
            changed.chmod(0o644)
            changed.write_bytes(b"tamper")
            with self.assertRaises(ValueError):
                observer.validate_staged(path, dest)
            changed.write_bytes(expected["src/hashburst_tep/mainnet_observer.py"])
            changed.chmod(0o444)
            with self.assertRaisesRegex(ValueError, "stage already exists"):
                observer.stage_release(path, dest)
            with self.assertRaises(ValueError):
                observer.stage_release(tamper, Path(d) / "rejected")
            self.assertFalse((Path(d) / "rejected").exists())

if __name__ == "__main__":
    unittest.main()
