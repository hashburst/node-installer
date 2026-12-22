import copy
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from lib import v221_technical_release as t
from lib.v221_r4_final_evidence import REQUIRED

def lines(markers): return ''.join(k+'='+v+'\n' for k,v in markers.items()).encode()

class Contract(unittest.TestCase):
    def test_retained_scope_and_negative_markers(self):
        stage=lines(t.STAGE); acceptance=lines(t.PERSISTENT)
        controller=dict(schema="hb-v221-persistent-controller-v1",source_commit=t.BASE,
                        source_origin="RETAINED_ACCEPTANCE",phase="REMOVED",current="two",failure="WEBAPP_BIND_CONFLICT",
                        candidate=None,automatic_production_apply=False,token="fixture",identity_digest="a"*64)
        status=dict(phase="STOPPED",generation="two",token="fixture",identity_digest="a"*64,
                    active_roles=0,standby_roles=["hm1","ai1"],automatic_production_apply=False)
        isolated=dict(schema="hashburst-v221-isolated-host-evidence-v1",tested_commit="7151485510e06492767171b893e4440b17e20184",
                      tested_tree="ad8d9c4c3c26c9b8ed0257becba00f105c75756d",isolated_host_lifecycle="PASS",
                      scope="ISOLATED_NINE_ROLE_HOST",automatic_production_apply=False,release_authorized=False,markers=REQUIRED)
        args=[stage,acceptance,controller,status,isolated]
        t.verify_retained_records(*args)
        for i,val in [(0,b""),(1,acceptance+b"V221_TEP_LIVE_FEDERATION=PASS\n"),
                      (2,dict(controller,phase="ACTIVE")),(3,dict(status,identity_digest="b"*64)),
                      (4,dict(isolated,release_authorized=True))]:
            bad=copy.deepcopy(args); bad[i]=val
            with self.assertRaises(ValueError): t.verify_retained_records(*bad)
        self.assertEqual(t.declaration()["fullnode_host_lifecycle_acceptance"],"HOLD")
        self.assertFalse(t.declaration()["production_activation_authorized"])

    def test_runtime_changes_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            def git(*args): return subprocess.check_output(["git","-C",tmp,*args],text=True).strip()
            git("init","-q"); git("config","user.name","fixture"); git("config","user.email","fixture@example.invalid")
            (root/"runtime").write_text("original")
            git("add","."); git("commit","-qm","accepted")
            with patch.object(t,"BASE",git("rev-parse","HEAD")),patch.object(t,"TREE",git("rev-parse","HEAD^{tree}")):
                record=root/t.RECORD; record.parent.mkdir(); record.write_bytes(t.canonical(t.declaration()))
                git("add","."); git("commit","-qm","release overlay")
                self.assertTrue(t.verify_source(root,git("rev-parse","HEAD"),t.declaration()))
                with self.assertRaises(ValueError): t.verify_source(root,git("rev-parse","HEAD"),dict(t.declaration(),tep_live_federation="PASS"))
                (root/"runtime").write_text("changed")
                git("add","."); git("commit","-qm","runtime modification")
                with self.assertRaisesRegex(ValueError,"runtime changed"): t.verify_source(root,git("rev-parse","HEAD"),t.declaration())

if __name__=="__main__": unittest.main()
