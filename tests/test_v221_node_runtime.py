import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from lib.v221_node_runtime import install_node

class NodeRuntimeTests(unittest.TestCase):
    def test_policy_and_install(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            source = root / "source"
            (source / "release").mkdir(parents=True)
            (source / "packaging").mkdir()
            (source / "packaging/install-v0.2.1.sh").write_text("#!/bin/sh\nexit 0\n")
            policy = dict(schema="hashburst-node-production-policy-v1", release="v0.2.1",
                          release_status="accepted", capability_validated=True,
                          production_apply_eligible=False, automatic_production_apply=False,
                          public_distribution_authorized=False)
            path = source / "release/production-policy-v0.2.1.json"
            path.write_text(json.dumps(policy))
            runtime, state = root / "runtime", root / "state"
            with patch("lib.v221_node_runtime.subprocess.run") as run:
                with self.assertRaises(ValueError):
                    install_node(source, runtime, state)
                run.assert_not_called()
                policy["public_distribution_authorized"] = True
                path.write_text(json.dumps(policy))
                with patch("lib.v221_node_runtime.os.geteuid", return_value=0):
                    with self.assertRaises(ValueError):
                        install_node(source, runtime, runtime / "state")
                    run.assert_not_called()
                    with self.assertRaises(RuntimeError):
                        install_node(source, runtime, state)
                    run.reset_mock()
                    alias = root / "alias"
                    alias.symlink_to(runtime)
                    with self.assertRaises(ValueError):
                        install_node(source, runtime, alias / "state")
                    run.assert_not_called()
                    release = runtime / "releases/v0.2.1"
                    release.mkdir(parents=True)
                    (runtime / "current").symlink_to(release)
                    self.assertEqual(install_node(source, runtime, state), runtime / "current")
                    run.assert_called_once()
                    self.assertEqual(run.call_args.kwargs["env"]["HB_NODE_STATE"], str(state))
