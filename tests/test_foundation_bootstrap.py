import importlib.machinery,importlib.util,json,pathlib,tempfile,unittest
from unittest.mock import patch
R=pathlib.Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader("bootstrap",str(R/"bin/hb-v221-bootstrap"))
spec=importlib.util.spec_from_loader(loader.name,loader)
m=importlib.util.module_from_spec(spec);loader.exec_module(m)
class BootstrapTest(unittest.TestCase):
    def test_selection_failure_and_rollback(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d)/"work"
            def run(cmd,check):
                if "--target" in cmd:
                    p=pathlib.Path(cmd[-1]);p.mkdir()
                    (p/"PREPARED.json").write_text(json.dumps({"activation_authorized":False}))
            with patch.object(m.subprocess,"run",side_effect=run):
                a=m.transaction(root,root/"cache")
                b=m.transaction(root,root/"cache")
            self.assertEqual(b["previous"],a["current"])
            with patch.object(m.subprocess,"run",side_effect=RuntimeError("failed")):
                with self.assertRaises(RuntimeError):m.transaction(root,root/"cache")
            self.assertEqual(json.loads((root/"selection.json").read_text()),b)
            self.assertEqual(m.transaction(root,rollback=True)["current"],a["current"])
