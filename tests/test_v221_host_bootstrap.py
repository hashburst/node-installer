"""Atomic host-unit transaction, negative tamper, failure and state continuity."""
import hashlib
import importlib.machinery
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
load=importlib.machinery.SourceFileLoader("v221_host_bootstrap",str(ROOT/"bin/hb-v221-bootstrap"))
spec=importlib.util.spec_from_loader(load.name,load)
bootstrap=importlib.util.module_from_spec(spec)
load.exec_module(bootstrap)

class HostBootstrap(unittest.TestCase):
    def test_signed_node_staging_validation_and_rollback(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            workspace=root/"work"
            cache=root/"cache";cache.mkdir()
            entry={"repository":"hashburst/node","tag":"v0.2.2",
                   "asset":"HashBurst-Node-v0.2.2.tar.gz",
                   "source_commit":"a"*40,"sha256":"b"*64}
            units=("hashburst-node.service","hashburst-tep.service",
                   "hashburst-files.service","hashburst-files-panel.service",
                   "hashburst-aggregator.service")
            def scripts(cmd,**kwargs):
                if "hb-v221-prepare" in cmd[1]:
                    target=Path(cmd[cmd.index("--target")+1])
                    target.mkdir()
                    (target/"PREPARED.json").write_text(json.dumps({
                        "activation_authorized":False,"assets":[entry]}))
            def install(generation,state):
                (state).mkdir(mode=0o700,parents=False,exist_ok=True)
                release=generation/"node-runtime/releases/v0.2.2"
                release.mkdir(parents=True)
                (generation/"node-runtime/current").symlink_to(release)
                receipt=json.loads((generation/"PREPARED.json").read_text())
                receipt["node_runtime"]={
                    "release":"v0.2.2","source_commit":entry["source_commit"],
                    "archive_sha256":entry["sha256"],
                    "relative_path":"node-runtime/current",
                    "cli_startup_verified":True,"service_started":False}
                (generation/"PREPARED.json").write_text(json.dumps(receipt))
            def stage(generation):
                dest=generation/"host-services/units"
                dest.mkdir(parents=True)
                result={}
                for name in units:
                    data=(name+"-unit").encode()
                    (dest/name).write_bytes(data)
                    result[name]=hashlib.sha256(data).hexdigest()
                return {"unit_sha256":result}
            with patch.object(bootstrap,"_require_root"), \
                 patch.object(bootstrap.subprocess,"run",side_effect=scripts), \
                 patch.object(bootstrap,"install_generation",side_effect=install), \
                 patch("lib.v221_host_units.stage",side_effect=stage):
                first=bootstrap.transaction(workspace,cache,stage_fullnode_units=True)
                current=workspace/first["current"]
                receipt=json.loads((current/"PREPARED.json").read_text())
                self.assertEqual(len(receipt["host_services"]["unit_sha256"]),5)
                marker=workspace/"node-state"/"continuity-marker"
                marker.write_text("persistent")
                altered=current/"host-services/units/hashburst-node.service"
                original=altered.read_bytes()
                altered.write_text("tampered")
                with self.assertRaisesRegex(ValueError,"tampered"):
                    bootstrap.transaction(workspace,rollback=True)
                self.assertEqual(json.loads((workspace/"selection.json").read_text()),first)
                altered.write_bytes(original)
                second=bootstrap.transaction(workspace,cache,stage_fullnode_units=True)
                self.assertEqual(second["previous"],first["current"])
                self.assertEqual(marker.read_text(),"persistent")
                bootstrap.transaction(workspace,rollback=True)
                self.assertEqual(marker.read_text(),"persistent")
                self.assertEqual(json.loads((workspace/"selection.json").read_text())["current"],first["current"])
                with patch("lib.v221_host_units.stage",side_effect=RuntimeError("test staging failure")):
                    before=json.loads((workspace/"selection.json").read_text())
                    with self.assertRaisesRegex(RuntimeError,"staging failure"):
                        bootstrap.transaction(workspace,cache,stage_fullnode_units=True)
                    self.assertEqual(json.loads((workspace/"selection.json").read_text()),before)
                    self.assertEqual(marker.read_text(),"persistent")
                self.assertEqual(len(list(workspace.glob("generation-*"))),2)
                with self.assertRaisesRegex(ValueError,"separate"):
                    bootstrap.transaction(workspace,rollback=True,stage_fullnode_units=True)

if __name__=="__main__":
    unittest.main()
