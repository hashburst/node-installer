import os,subprocess,tempfile,unittest
from pathlib import Path
from lib.hik_protocols import generate
from lib.ipfs_identity_adapter import personal_key

@unittest.skipUnless(os.environ.get("HB_KUBO"),"explicit Kubo binary required")
class NativeKubo(unittest.TestCase):
    def test_keys_and_content(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            env={**os.environ,"IPFS_PATH":str(root/"repo")}
            def ipfs(*args):
                return subprocess.check_output([os.environ["HB_KUBO"],*args],env=env,timeout=60)
            ipfs("init","--profile=server")
            data=generate()
            for role in ("ipfs","ipns"):
                key,peer=personal_key(data,role)
                p=root/(role+".key")
                p.write_bytes(key);p.chmod(0o600)
                name="hb-test-"+role
                ipfs("key","import","--format=libp2p-protobuf-cleartext",name,str(p))
                rows=[line.split() for line in ipfs("key","list","-l","--ipns-base=base58btc").decode().splitlines()]
                self.assertIn([peer,name],rows)
                p.unlink()
            content=root/"content"
            content.write_bytes(b"HashBurst isolated native acceptance")
            cid=ipfs("add","--offline","-Q",str(content)).decode().strip()
            self.assertEqual(ipfs("cat","--offline",cid),content.read_bytes())
            print("NATIVE_KUBO_KEYS_AND_CONTENT=PASS")
