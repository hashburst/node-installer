"""Read-only validation of actual candidate bytes and negative boundaries."""
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from lib.v221_release_readiness import verify, CANDIDATE
CANDIDATE_DIR=os.environ.get("HB_R4_NODE_CANDIDATE_DIR")

@unittest.skipUnless(CANDIDATE_DIR,"exact Node candidate build required")
class Candidate(unittest.TestCase):
    def test_exact_unsigned_candidate(self):
        value=verify(CANDIDATE_DIR)
        self.assertTrue(value["candidate_bytes_verified"])
        self.assertEqual(value["release_decision"],"HOLD")
        self.assertEqual(value["technical_release_scope"],"TECHNICAL_DISTRIBUTION_ONLY")
        self.assertIs(value["stakeholder_proofs_required_for_distribution"],False)
        self.assertEqual(value["production_operation_decision"],"NOT_EVALUATED")
        self.assertFalse(value["signed"])
        self.assertFalse(value["installer_binding_changed"])

    def test_tampering_and_unexpected_signature_refused(self):
        for name in (CANDIDATE,"manifest.json","provenance.json","sbom.cdx.json","SHA256SUMS","release-payload.sig"):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as d:
                target=Path(d)/"candidate"
                shutil.copytree(CANDIDATE_DIR,target)
                with (target/name).open("ab") as stream: stream.write(b"tamper")
                with self.assertRaises(ValueError): verify(target)
