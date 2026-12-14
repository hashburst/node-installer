"""Opt-in isolated real systemd service, no mining or network access."""
import os,sys,json,time,tempfile,subprocess,unittest,uuid
from pathlib import Path
from lib.config_transaction import ConfigTransaction
from lib.systemd_mining import MiningService

@unittest.skipUnless(os.environ.get("HB_NATIVE_SYSTEMD")=="1","explicit opt-in")
class NativeSystemd(unittest.TestCase):
    def test_real_rollback(self):
        self.assertEqual(os.geteuid(),0)
        with tempfile.TemporaryDirectory(prefix="hb-f04-") as d:
            root=Path(d); config=root/"config.json"; ack=root/"ack"
            old=b'{"pool":"old"}'; new=b'{"pool":"new"}'
            config.write_bytes(old);config.chmod(0o600)
            unit="hb-f04-test-"+uuid.uuid4().hex+".service"
            code="import pathlib,sys,time; p=pathlib.Path(sys.argv[1]); pathlib.Path(sys.argv[2]).write_bytes(p.read_bytes()); time.sleep(600)"
            def command(*args):
                return subprocess.run(args,check=True,timeout=90,capture_output=True)
            service=MiningService(unit)
            def observe(expected):
                for _ in range(100):
                    if ack.exists() and ack.read_bytes()==expected:
                        return service.verify()
                    time.sleep(.1)
                return False
            def restart():
                ack.unlink(missing_ok=True)
                service.restart()
            try:
                command("/usr/bin/systemd-run","--unit="+unit,"--property=PrivateNetwork=yes","--property=NoNewPrivileges=yes","--property=Type=exec","--property=StartLimitIntervalSec=0",sys.executable,"-c",code,str(config),str(ack))
                self.assertTrue(observe(old))
                tx=ConfigTransaction(root,config)
                def reject(path):
                    restart()
                    self.assertTrue(observe(new))
                    return False
                with self.assertRaises(RuntimeError):tx.apply(new,reject)
                restart()
                self.assertTrue(observe(old))
                self.assertEqual(config.read_bytes(),old)
                def interrupt(path):
                    restart()
                    self.assertTrue(observe(new))
                    raise KeyboardInterrupt
                with self.assertRaises(KeyboardInterrupt):tx.apply(new,interrupt)
                self.assertTrue(ConfigTransaction(root,config).recover())
                restart()
                self.assertTrue(observe(old))
                self.assertEqual(config.read_bytes(),old)
                def accept(path):
                    restart()
                    return observe(new)
                self.assertEqual(tx.apply(new,accept)["phase"],"committed")
                print("NATIVE_SYSTEMD_TRANSACTION_ROLLBACK=PASS")
            except BaseException:
                subprocess.run(["/usr/bin/systemctl","show",unit,"-p","Result","-p","ActiveState","-p","SubState"],timeout=15,check=False)
                raise
            finally:
                subprocess.run(["/usr/bin/systemctl","stop",unit],timeout=90,check=True)
