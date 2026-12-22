import tempfile
import unittest
from pathlib import Path

from lib.v221_hwloc_sidecar import NativeDependencyHold, parse_metadata, verify_tree


class HwlocSidecarTests(unittest.TestCase):
    def test_selects_exact_apt_metadata_version(self):
        digest = "a" * 64
        sample = ("Package: libhwloc15\nVersion: 1.0\nSHA256: " + "b" * 64 +
                  "\n\nPackage: libhwloc15\nVersion: 2.0\nSHA256: " + digest + "\n")
        self.assertEqual(parse_metadata(sample, "2.0"), digest)
        with self.assertRaises(NativeDependencyHold):
            parse_metadata(sample, "3.0")

    def test_rejects_escaping_library_symlink(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            lib = root / "usr/lib/x86_64-linux-gnu"
            lib.mkdir(parents=True)
            (lib / "libhwloc.so.15").symlink_to("/etc/passwd")
            with self.assertRaises(NativeDependencyHold):
                verify_tree(root)


if __name__ == "__main__":
    unittest.main()
