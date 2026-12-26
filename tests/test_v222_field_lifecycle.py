"""Field regression: real HB Files/aggregator processes; no host/mainnet claims."""
import contextlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from lib import v221_mainnet_observer_lifecycle as obs
from lib import v221_persistent_bootstrap as controller
from lib import v221_persistent_runtime as runtime

ROOT=Path(__file__).resolve().parents[1]

class FieldLifecycle(unittest.TestCase):
    def test_real_private_files_and_aggregator_without_zfs_or_ipfs(self):
        with tempfile.TemporaryDirectory() as name:
            d=Path(name)
            (d/"registry.json").write_text("[]")
            # A host may have ZFS installed but inaccessible. The private
            # explicit disk profile must not call it at all.
            zfs=d/"zfs"
            zfs.write_text("#!/bin/sh\ntouch '"+str(d/"zfs-called")+"'\nsleep 30\n")
            zfs.chmod(0o755)
            fp,ap=runtime.freeport(),runtime.freeport()
            self.assertNotEqual(fp,ap)
            env=dict(os.environ,PATH=str(d)+":"+os.environ["PATH"],PYTHONPATH=str(ROOT/"hbfiles"),
                     HB_FILES_STORAGE=str(d/"data"),HB_FILES_META=str(d/"meta"),
                     STORAGE_DIR=str(d/"data"),HB_FILES_LOG=str(d/"hb-files.log"),
                     HB_LIST_JSON_PATH=str(d/"registry.json"),HB_FILES_GRANTS=str(d/"grants.json"),
                     HB_STORAGE_BACKEND="disk",HB_CAPACITY_LIMIT_GB="1",HB_STORAGE_ROLE="secondary",
                     HB_ZFS_DATASET="hb-private-nonexistent",NODE_ID="private-storage",
                     HB_ADMIN_SECRET="local-test-"+os.urandom(16).hex(),
                     HB_FILES_BIND="127.0.0.1",HB_REPL_HOOK_ENABLED="0",
                     HB_IPFS_PRIVATE_API="http://127.0.0.1:1",HB_LIFECYCLE_SANDBOX="1",
                     HB_FILES_DEPENDENCY_MODE="isolated",TEP_PUBKEY="",EXTERNAL_IP="127.0.0.1")
            launch=("import os; from pathlib import Path; import hb_files; "
                    "hb_files.LOG_FILE=Path(os.environ['HB_FILES_LOG']); "
                    "hb_files.hb_capacity.GRANTS_FILE=Path(os.environ['HB_FILES_GRANTS']); hb_files.main()")
            nodes=d/"nodes.json"
            nodes.write_text(json.dumps({"nodes":[{"name":"private-storage","url":f"http://127.0.0.1:{fp}",
                                                   "role":"secondary","capacity_class":"committable"}]}))
            # Real process and HTTP responses, using only private local data.
            with patch.object(obs,"WORK",d):
                start=time.monotonic()
                with contextlib.ExitStack() as stack:
                    f=stack.enter_context(obs.process([sys.executable,"-B","-c",launch,"--port",str(fp)],d/"files.log",env=env))
                    obs.wait_health(lambda:runtime.files_health(fp),f,timeout=12,label="HB_FILES_FIELD")
                    self.assertLess(time.monotonic()-start,12)
                    h=json.loads(runtime.http(fp,"/health"))
                    self.assertFalse(h["ipfs_private"])
                    self.assertEqual(h["tep_pubkey"],"")
                    self.assertFalse((d/"zfs-called").exists())
                    # Actual unauthorized HTTP response, not merely listener existence.
                    self.assertEqual(json.loads(runtime.http(fp,"/api/files",401))["error"],"Unauthorized")
                    # Closed peer must not take down server.
                    with socket.create_connection(("127.0.0.1",fp)) as s:
                        s.sendall(b"GET /health HTTP/1.0\r\n\r\n")
                        s.shutdown(socket.SHUT_RDWR)
                    self.assertTrue(runtime.files_health(fp))
                    ae=dict(env,HB_STORAGE_NODES=str(nodes),HB_AGGREGATOR_PORT=str(ap),HB_AGGREGATOR_TIMEOUT="10")
                    a=stack.enter_context(obs.process([sys.executable,"-B",str(ROOT/"aggregator/hb_aggregator_server.py")],d/"agg.log",env=ae))
                    def check_agg():
                        r=json.loads(runtime.http(ap,"/api/network/storage",timeout=15))
                        return r["accounting_status"]=="primary-unavailable" and r["network"]["storage_nodes_online"]==1
                    obs.wait_health(check_agg,a,timeout=15,label="AGGREGATOR_FIELD")
                    # Negative quota: not ready just because process and HTTP are alive.
                    with patch.object(runtime,"http",wraps=runtime.http) as wrapped:
                        def wrong(port,path,code=200,timeout=10):
                            raw=wrapped._mock_wraps(port,path,code,timeout)
                            if path=="/api/public/storage-summary":
                                data=json.loads(raw); data["capacity_total_gb"]=2
                                return json.dumps(data).encode()
                            return raw
                        wrapped.side_effect=wrong
                        with self.assertRaises((ValueError,RuntimeError)):
                            runtime.files_health(fp)
                self.assertIsNotNone(f.returncode)
                self.assertIsNotNone(a.returncode)
                self.assertFalse(obs.live_group_members(f.pid))
                self.assertFalse(obs.live_group_members(a.pid))
                self.assertTrue(obs.no_listener(fp))
                self.assertTrue(obs.no_listener(ap))

    def test_disk_backend_skips_zfs_and_zfs_backend_preserves_probe(self):
        sys.path.insert(0,str(ROOT/"hbfiles"))
        try:
            import hb_capacity
            with patch.dict(os.environ,{"HB_STORAGE_BACKEND":"disk","HB_CAPACITY_LIMIT_GB":"1"}), \
                 patch.object(hb_capacity,"_zfs_get",side_effect=AssertionError("unexpected ZFS")), \
                 patch.object(hb_capacity.CapacityAccountant,"_disk_used",return_value=0):
                self.assertEqual(hb_capacity.CapacityAccountant(None).physical()["physical_total_gb"],1)
            with patch.dict(os.environ,{"HB_STORAGE_BACKEND":"zfs"}), \
                 patch.object(hb_capacity,"_zfs_get",side_effect=[2*hb_capacity.GB,0,hb_capacity.GB]) as z:
                self.assertEqual(hb_capacity.CapacityAccountant(None).physical()["physical_total_gb"],2)
                self.assertEqual(z.call_count,3)
        finally:
            sys.path.pop(0)

    def test_process_cleanup_preserves_primary_error(self):
        with tempfile.TemporaryDirectory() as d, patch.object(obs,"WORK",Path(d)):
            terminate=obs.terminate_group
            def cleanup(proc,flag):
                terminate(proc,flag)
                raise RuntimeError("cleanup failure")
            with patch.object(obs,"terminate_group",side_effect=cleanup) as cleanup_call:
                with self.assertRaisesRegex(RuntimeError,"application failure"):
                    with obs.process([sys.executable,"-c","import time; time.sleep(60)"],Path(d)/"process.log") as child:
                        raise RuntimeError("application failure")
                cleanup_call.assert_called_once()
            self.assertIsNotNone(child.returncode)

    def test_failed_stage_retained_no_unit(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d); root=base/"hb-v221-persistent.testcase"
            with patch.object(controller,"private_root",return_value=root), \
                 patch.object(controller,"verify_native_hwloc"), \
                 patch.object(controller,"_stage_jail",side_effect=RuntimeError("test stage failure")):
                with self.assertRaisesRegex(RuntimeError,"test stage failure"):
                    controller.stage_jail(root,base,"a"*40)
            self.assertEqual(controller.load(root/"stage-transaction.json")["phase"],"HOLD_STAGE_FAILED")
            self.assertFalse((root/"unit.service").exists())

    def test_hwloc_failure_is_specific(self):
        with patch.object(controller.subprocess,"run",return_value=subprocess.CompletedProcess([],1)):
            with self.assertRaisesRegex(ValueError,"libhwloc15"):
                controller.verify_native_hwloc()

    def test_recovery_requires_binding_and_quiescence(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d); (base/"root/app").mkdir(parents=True); (base/"root/opt").mkdir()
            (base/"root/app/selection.json").write_text(json.dumps({"generation":"one","token":"test"}))
            c=controller.Controller.__new__(controller.Controller)
            c.root=base; c.state={"phase":"HOLD_START_FAILED","current":None,"previous":None,
                                 "candidate":"one","token":"test","failure":"HB_FILES_HEALTH",
                                 "public_inventory":controller.public_inventory(base/"root")}
            c.journal=base/"controller.json"
            with patch.object(c,"installed"),patch.object(c,"check_inactive_cgroup",side_effect=ValueError("cgroup live")):
                with self.assertRaisesRegex(ValueError,"cgroup live"): c.recover()
                self.assertEqual(c.state["phase"],"HOLD_START_FAILED")
            with patch.object(c,"installed"),patch.object(c,"check_inactive_cgroup"):
                c.recover()
                self.assertEqual(c.state["phase"],"STOPPED")
                self.assertEqual(c.state["recovery_history"][0]["failure"],"HB_FILES_HEALTH")
                self.assertIsNone(c.state["current"])
                with self.assertRaises(ValueError): c.recover()

if __name__=="__main__":
    unittest.main()
