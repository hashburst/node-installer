import importlib.util
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from lib import v221_persistent_bootstrap as p

class FakeController(p.Controller):
    """Controller transaction fixture only; no systemd or real runtime marker."""
    def __init__(self):
        self.state={"phase":"STOPPED","current":None,"previous":None}
        self.calls=[]
        self.statusfile=pathlib.Path("/nonexistent")
    def record(self,phase,**kw):
        self.state.update(phase=phase,**kw)
    def start(self,generation,expected=None):
        self.calls.append(("start",generation))
        self.state["token"]="fixture"
        if generation=="failed": raise RuntimeError("fixture failure")
        if expected is not None and expected!="identity": raise ValueError("identity changed")
        return "identity"
    def stop(self,clean=True):
        self.calls.append(("stop",clean))

class Persistent(unittest.TestCase):
    def test_bootstrap_does_not_import_legacy_argon2_for_help(self):
        code = """
import runpy, sys
class BlockLegacy:
    def find_spec(self, name, *args):
        if name in ('lib.legacy_transaction', 'lib.hik', 'cryptography.hazmat.primitives.kdf.argon2'):
            raise ModuleNotFoundError(name)
sys.meta_path.insert(0, BlockLegacy())
sys.argv = [sys.argv[1]] + sys.argv[2:]
runpy.run_path(sys.argv[0], run_name='__main__')
"""
        for args in (['--help'], ['--persistent', '--help']):
            result=subprocess.run([sys.executable,'-B','-c',code,str(p.ROOT/'bin/hb-v221-bootstrap'),*args],capture_output=True,text=True,timeout=20)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertIn('usage:',result.stdout)

    def test_unit_is_explicit_private_and_not_enabled(self):
        unit=p.unit_text(pathlib.Path("/opt/hb-v221-persistent.ABCDEFGH"))
        for token in ("PrivateNetwork=yes","ProtectSystem=strict","NoNewPrivileges=yes",
                      "CapabilityBoundingSet=","User=65534","KillMode=mixed","Restart=no",
                      "ExecStart=/usr/bin/python3 -B -m lib.v221_persistent_runtime"):
            self.assertIn(token,unit)
        for token in ("[Install]","WantedBy=","/etc/hashburst/env","/var/log/hashburst","docker.sock"):
            self.assertNotIn(token,unit)
        with self.assertRaises(ValueError):
            p.unit_text(pathlib.Path("/opt/hb-v221-persistent.ABCDEFGH"),"/tmp/evil")
    def test_switch_stop_resume_rollback(self):
        c=FakeController()
        c.switch("one")
        self.assertEqual(c.state["current"],"one")
        c.halt()
        c.switch("one")
        c.switch("two")
        self.assertEqual(c.state["previous"],"one")
        with self.assertRaises(RuntimeError): c.switch("failed")
        self.assertEqual(c.state["phase"],"ROLLED_BACK")
        self.assertEqual(c.state["current"],"two")
        self.assertEqual(c.state["identity_digest"],"identity")
        self.assertEqual(c.calls[-3:],[("start","failed"),("stop",False),("start","two")])
    def test_interruption_refuses_new_writer(self):
        c=FakeController()
        for phase in ("STARTING","STOPPING","ROLLBACK_INTENT","HOLD_ROLLBACK_FAILED"):
            c.state["phase"]=phase
            with self.assertRaises(ValueError): c.switch("one")
        self.assertFalse(c.calls)
    def test_failed_rollback_is_hold(self):
        c=FakeController()
        c.switch("one")
        with patch.object(c,"start",side_effect=RuntimeError("both fail")):
            with self.assertRaises(RuntimeError): c.switch("failed")
        self.assertEqual(c.state["phase"],"HOLD_ROLLBACK_FAILED")
    def test_copy_refuses_symlink_and_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d); source=root/"source"; source.write_bytes(b"actual")
            with self.assertRaises(ValueError): p.copy_file(source,root/"bad","0"*64)
            link=root/"link"; link.symlink_to(source)
            with self.assertRaises(ValueError): p.copy_file(link,root/"bad")
            p.copy_file(source,root/"copy",p.sha(source))
            with self.assertRaises(ValueError): p.copy_file(source,root/"copy")
    def test_public_inventory_pins_runtime_not_selection(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d)
            (root/"app").mkdir(); (root/"opt").mkdir()
            item=root/"app/runtime"; item.write_bytes(b"signed")
            before=p.public_inventory(root)
            (root/"app/selection.json").write_text("one")
            self.assertEqual(p.public_inventory(root),before)
            item.write_bytes(b"tamper")
            self.assertNotEqual(p.public_inventory(root),before)
            (root/"app/escape").symlink_to(item)
            with self.assertRaises(ValueError): p.public_inventory(root)
    def test_workspace_boundary(self):
        for v in ("/tmp/hb-v221-persistent.ABCDEFGH","/opt/other","/opt/hb-v221-persistent.x",
                  "/opt/hb-v221-persistent.ABCDEFGH/nested"):
            with self.assertRaises(ValueError): p.private_root(pathlib.Path(v),False)

if __name__=="__main__":
    unittest.main()
