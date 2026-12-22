"""Staged, nonactivating service unit wiring and preservation tests."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from lib import v221_host_units as units
from lib import v221_fullnode_composition as composition
from tests.test_v221_fullnode_composition import Composition

class HostUnitTests(unittest.TestCase):
    def make_source(self, root):
        Composition()._fixture(root)
        for folder in units.PRESERVED:
            p = root/folder/"sample.py"
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("pass\n")
        for path in ("bin/hashburst-node","hbfiles/hb_files.py","hbfiles/hb_files_panel.py",
                     "aggregator/hb_aggregator.py","tep/hb_tep_runtime.py"):
            p = root/path
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("fixture\n")
        for name, value in {
            "hashburst-node.service": "ExecStart=/usr/local/bin/hashburst-node\n",
            "hashburst-tep.service": ("WorkingDirectory=/opt/hashburst-tep\n"
                "ExecStart=/usr/bin/python3 -m tep.hb_tep_runtime\nEnvironment=PYTHONUNBUFFERED=1\n"),
            "hashburst-files.service": ("WorkingDirectory=/opt/hashburst-files\n"
                "ExecStart=/usr/bin/python3 /opt/hashburst-files/hb_files.py --port 8091\n"
                "Environment=PYTHONPATH=/opt/hashburst/replication\n"),
            "hashburst-files-panel.service": ("WorkingDirectory=/opt/hashburst-files\n"
                "ExecStart=/usr/bin/python3 /opt/hashburst-files/hb_files_panel.py\n"),
        }.items():
            (root/"systemd"/name).write_text(value)

    def test_stage_and_refuse_existing(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self.make_source(root)
            with patch.object(units,"ROOT",root), patch.object(composition,"ROOT",root):
                result = units.stage(root/"prepared")
                self.assertEqual(len(result["unit_sha256"]), 5)
                self.assertFalse(result["host_services_started"])
                self.assertEqual(result["fullnode_operational_acceptance"],"NOT_TESTED")
                target = root/"prepared/host-services"
                self.assertIn(str(target), (target/"units/hashburst-node.service").read_text())
                self.assertTrue((target/"compat/bin/hashburst-node").is_file())
                with self.assertRaisesRegex(ValueError,"already staged"):
                    units.stage(root/"prepared")
                self.assertFalse((root/"prepared/host-services.tmp").exists())

    def test_symlink_refusal_without_published_state(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self.make_source(root)
            link = root/"aggregator/sample.py"
            link.unlink()
            link.symlink_to("/etc/passwd")
            with patch.object(units,"ROOT",root), patch.object(composition,"ROOT",root):
                with self.assertRaisesRegex(ValueError,"symlink rejected"):
                    units.stage(root/"prepared")
                self.assertFalse((root/"prepared/host-services").exists())

if __name__ == "__main__":
    unittest.main()
