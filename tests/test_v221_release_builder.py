import hashlib
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from lib.v221_release_builder import build, ARCHIVE

class Builder(unittest.TestCase):
    def test_exact_byte_reproducibility_and_refusals(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "repo"
            root.mkdir()
            def git(*args):
                return subprocess.check_output(["git", "-C", str(root), *args]).decode().strip()
            git("init", "-q")
            git("config", "user.name", "CI fixture")
            git("config", "user.email", "ci@example.invalid")
            f = root / "distribution/HASHBURST-NODE-INSTALLER-V2.2.1-COMPOSITION.json"
            f.parent.mkdir()
            f.write_text(json.dumps({"policy": {
                "automatic_production_apply": False,
                "new_full_node_architecture": False,
                "preserve_hvm": True,
                "preserve_hb_files": True,
            }}))
            (root / "executable").write_text("#!/bin/sh\nexit 0\n")
            (root / "executable").chmod(0o755)
            git("add", ".")
            git("commit", "-qm", "test fixture")
            commit = git("rev-parse", "HEAD")
            a, b = Path(d) / "out-a", Path(d) / "out-b"
            build(root, a, commit)
            build(root, b, commit)
            self.assertEqual(sorted(p.name for p in a.iterdir()), sorted(p.name for p in b.iterdir()))
            for path in a.iterdir():
                self.assertEqual(path.read_bytes(), (b/path.name).read_bytes())
            manifest = json.loads((a/"manifest.json").read_text())
            self.assertEqual(hashlib.sha256((a/ARCHIVE).read_bytes()).hexdigest(),
                             manifest["archive_sha256"])
            self.assertEqual(manifest["files"]["executable"]["mode"], "100755")
            self.assertFalse(manifest["technical_distribution_gate"])
            with self.assertRaisesRegex(ValueError, "preexist"):
                build(root, a, commit)
            with self.assertRaisesRegex(ValueError, "source HEAD mismatch"):
                build(root, Path(d)/"wrong", "a"*40)
            (root/"executable").write_text("mutated")
            with self.assertRaisesRegex(ValueError, "dirty"):
                build(root, Path(d)/"dirty", commit)

    def test_symlink_refused(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)/"repo"
            root.mkdir()
            def git(*args):
                return subprocess.check_output(["git", "-C", str(root), *args]).decode().strip()
            git("init", "-q"); git("config", "user.name", "CI fixture")
            git("config", "user.email", "ci@example.invalid")
            p = root/"distribution/HASHBURST-NODE-INSTALLER-V2.2.1-COMPOSITION.json"
            p.parent.mkdir(); p.write_text("{}")
            (root/"unsafe").symlink_to("/etc/passwd")
            git("add", "."); git("commit", "-qm", "fixture")
            with self.assertRaisesRegex(ValueError, "unsupported Git tree entry"):
                build(root, Path(d)/"out", git("rev-parse","HEAD"))

if __name__ == "__main__":
    unittest.main()
