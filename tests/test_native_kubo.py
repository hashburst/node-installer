import os,subprocess,tempfile,unittest
from pathlib import Path
from lib.hik_protocols import generate
from lib.ipfs_identity_adapter import personal_key

def decode58(value):
    alphabet = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
    n = 0
    for char in value:
        n = n * 58 + alphabet.index(char)
    return b"\x00" * (len(value) - len(value.lstrip("1"))) + n.to_bytes((n.bit_length()+7)//8, "big")

def peer_multihash(value):
    if value.startswith("z"):
        raw = decode58(value[1:])
        if raw[:2] != b"\x01\x72":
            raise ValueError("unexpected CID version or codec")
        raw = raw[2:]
    else:
        raw = decode58(value)
    if len(raw) != 38 or raw[:6] != b"\x00\x24\x08\x01\x12\x20":
        raise ValueError("unexpected Ed25519 identity multihash")
    return raw

class PeerEncoding(unittest.TestCase):
    def test_reported_vector(self):
        peer = "12D3KooWPRz8UUSEtPyz1vbRuVfE2V5gyAhjw741t8mv7ZmwHDXV"
        cid = "z5AanNVJCxnUT1DMCuwwQgP1TWkwB7NPnotN5HH5bjQEiazMPLnfuj5"
        self.assertEqual(peer_multihash(peer), peer_multihash(cid))
        self.assertNotEqual(peer_multihash(peer), peer_multihash("z5AanNVJCxnRwyFZSshPT1Xqia3UmuXAj5Z2eMCaB8TyyVFtySvXMFn"))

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
                matches = [identifier for identifier, alias in rows if alias == name]
                self.assertEqual(len(matches), 1)
                self.assertEqual(peer_multihash(peer), peer_multihash(matches[0]))
                p.unlink()
            content=root/"content"
            content.write_bytes(b"HashBurst isolated native acceptance")
            cid=ipfs("add","--offline","-Q",str(content)).decode().strip()
            self.assertEqual(ipfs("cat","--offline",cid),content.read_bytes())
            print("NATIVE_KUBO_KEYS_AND_CONTENT=PASS")
