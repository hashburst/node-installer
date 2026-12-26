"""One-off v2.2.2 field-maintenance source preservation regression.

This test never promotes the 2.2.1 technical host evidence or its signature.
"""
import subprocess
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
BASE="5498d8a027cc3f9c451f1d3adcca84582ae32458"
ALLOWED={
    ".github/workflows/v222-field-lifecycle.yml",
    ".github/workflows/v221-technical-distribution-gate.yml",
    ".github/workflows/v221-r4-preservation.yml",
    ".github/workflows/v221-reproducible-build.yml",
    "README-STABLE.md",
    "docs/foundation/R4-PERSISTENT-PORTABLE-BOOTSTRAP.md",
    "hbfiles/hb_capacity.py", "hbfiles/hb_files.py", "install.sh",
    "lib/v221_mainnet_observer_lifecycle.py", "lib/v221_persistent_bootstrap.py",
    "lib/v221_persistent_runtime.py", "lib/v221_portable_bootstrap.py",
    "tests/test_v222_field_lifecycle.py", "tests/test_v222_source_scope.py",
}

def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args], timeout=30)

class FieldScope(unittest.TestCase):
    def test_exact_published_ancestor_and_limited_changed_paths(self):
        ancestry=subprocess.run(["git","-C",str(ROOT),"merge-base","--is-ancestor",BASE,"HEAD"],timeout=30)
        self.assertEqual(ancestry.returncode,0)
        changed=set(filter(None,git("diff","--name-only","--no-renames",BASE,"HEAD").decode().splitlines()))
        self.assertTrue({"hbfiles/hb_capacity.py","hbfiles/hb_files.py","lib/v221_persistent_bootstrap.py"} <= changed)
        self.assertFalse(changed - ALLOWED, f"unreviewed changes: {sorted(changed-ALLOWED)}")
        original=git("show",BASE+":install.sh")
        current=git("show","HEAD:install.sh")
        divider=b'VERSION="2.1.6"'
        self.assertIn(divider,original)
        self.assertEqual(current.split(divider,1)[1],original.split(divider,1)[1])
        for path in ("distribution/v221-artifact-lock.json", "lib/v221_release_signing.py",
                     "lib/v221_release_builder.py", "lib/v221_node_signature.py"):
            self.assertEqual(git("rev-parse",BASE+":"+path),git("rev-parse","HEAD:"+path),path)

    def test_runtime_is_not_v221_technical_release_overlay(self):
        from lib import v221_technical_release as technical
        self.assertFalse(technical.RECORD in ALLOWED)
        self.assertTrue((ROOT/technical.RECORD).is_file())
        with self.assertRaisesRegex(ValueError,"runtime changed"):
            technical.verify_source(ROOT,git("rev-parse","HEAD").decode().strip(),technical.declaration())

if __name__=="__main__": unittest.main()
