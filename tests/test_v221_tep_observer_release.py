import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from lib import v221_tep_observer_release as observer

class ObserverCandidateTests(unittest.TestCase):
    def test_candidate_pin_not_release(self):
        pin = observer.candidate_pin()
        self.assertEqual(pin["state"], "ci_candidate_not_admitted_as_release")
        self.assertFalse(pin["production_activation_authorized"])

    def test_wrong_bytes(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / observer.BUNDLE
            p.write_bytes(b"not the candidate")
            with self.assertRaisesRegex(ValueError, "digest mismatch"):
                observer.verify_candidate(p)

    def test_symlink_refused(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "target"
            p.write_bytes(b"not the candidate")
            link = Path(d) / observer.BUNDLE
            link.symlink_to(p)
            with self.assertRaises(OSError):
                observer.verify_candidate(link)

    def test_wrong_lock_scope(self):
        p = observer.candidate_pin()
        import json
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "distribution").mkdir()
            p["production_activation_authorized"] = True
            (root / "distribution/v221-artifact-lock.json").write_text(json.dumps({
                "activation_authorized": False, "assets": [], "tep_observer_candidate": p}))
            with patch.object(observer, "ROOT", root):
                with self.assertRaisesRegex(ValueError, "candidate lock mismatch"):
                    observer.candidate_pin()

    @unittest.skipUnless(os.environ.get("HB_TEP_MERGED_OBSERVER_BUNDLE"), "real CI bundle not supplied")
    def test_merged_ci_bundle(self):
        path = Path(os.environ["HB_TEP_MERGED_OBSERVER_BUNDLE"])
        self.assertIn("src/hashburst_tep/mainnet_observer.py", observer.verify_candidate(path))
        with tempfile.TemporaryDirectory() as d:
            tamper = Path(d) / observer.BUNDLE
            tamper.write_bytes(path.read_bytes() + b"X")
            with self.assertRaisesRegex(ValueError, "digest mismatch"):
                observer.verify_candidate(tamper)

if __name__ == "__main__":
    unittest.main()
