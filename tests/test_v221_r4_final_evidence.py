import json
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch
from lib import v221_r4_final_evidence as e

class RetainedEvidence(unittest.TestCase):
    def log(self):
        return ("\n".join(k+"="+v for k,v in e.REQUIRED.items())+"\n").encode()

    def journal(self):
        return dict(schema="hb-v221-isolated-lifecycle-v1", state="STOPPED",
                    current=None, candidate=None, events=e.expected_events(),
                    automatic_production_apply=False)

    def test_exact_markers(self):
        self.assertEqual(e.markers(self.log()),e.REQUIRED)
        self.assertEqual(e.markers(self.log()+b"V221_TEP_OBSERVER_OFFICIAL_RELEASE_BYTES=PASS\n"),e.REQUIRED)

    def test_missing_and_conflicting_markers(self):
        raw = self.log()
        for key in ("V221_PREEXISTING_HASHBURST_SYSTEMD_CONTINUITY", "V221_FULLNODE_ISOLATED_HOST_START_STOP_ROLLBACK"):
            with self.assertRaises(ValueError):
                e.markers(raw.replace((key+"=PASS\n").encode(),b""))
        for line in (b"PRODUCTION_ACTIVATION=YES\n", b"V221_TEP_LIVE_FEDERATION=PASS\n",
                     b"V221_FULLNODE_HOST_LIFECYCLE_ACCEPTANCE=PASS\n"):
            with self.assertRaises(ValueError):
                e.markers(raw+line)

    def test_exact_nine_role_rollback_journal(self):
        e.verify_journal(json.dumps(self.journal()).encode())

    def test_reject_incomplete_stop_or_recovery(self):
        for op in ("omit", "state", "role", "policy"):
            j = self.journal()
            if op == "omit": j["events"].pop()
            if op == "state": j["state"]="ACTIVE"
            if op == "role": j["events"][0][1]="simulated-hvm"
            if op == "policy": j["automatic_production_apply"]=True
            with self.assertRaises(ValueError):
                e.verify_journal(json.dumps(j).encode())

    def test_scoped_receipt_and_tampered_snapshot(self):
        with TemporaryDirectory() as d:
            base=Path(d)
            source,work=base/"source",base/"work"
            source.mkdir(); work.mkdir()
            (work/"before").write_bytes(b"fixture snapshot")
            (work/"after").write_bytes(b"fixture snapshot")
            journal=work/"root/work/fullnode/journal/lifecycle.json"
            journal.parent.mkdir(parents=True)
            journal.write_text(json.dumps(self.journal()))
            tep=work/"tep-v1.0.1-mainnet-observer-bundle.tar.gz"
            tep.write_bytes(b"fixture tep")
            for g in ("one","two","failed"):
                hvm=work/"root/app"/g/"hashburst-mainnet"
                hvm.parent.mkdir(parents=True)
                hvm.write_bytes(b"fixture hvm")
            log=base/"joint.log"
            log.write_bytes(self.log()+("R4_MAINNET_PRIVATE_WORKDIR_RETAINED="+str(work.resolve())+"\n").encode())
            with patch.object(e,"check_source",return_value="a"*40), \
                 patch.object(e,"TEP_DIGEST",e.digest(tep.read_bytes())), \
                 patch.object(e,"HVM_DIGEST",e.digest(hvm.read_bytes())):
                r=e.reconcile(source,work,log)
                self.assertEqual(r["isolated_host_lifecycle"],"PASS")
                self.assertEqual(r["fullnode_host_lifecycle_acceptance"],"HOLD")
                self.assertIs(r["release_authorized"],False)
                self.assertNotIn(str(base),json.dumps(r))
                (work/"after").write_bytes(b"tamper")
                with self.assertRaisesRegex(ValueError,"snapshot"):
                    e.reconcile(source,work,log)
                (work/"after").write_bytes(b"fixture snapshot")
                hvm.write_bytes(b"tamper")
                with self.assertRaisesRegex(ValueError,"generation"):
                    e.reconcile(source,work,log)

if __name__=="__main__":
    unittest.main()
