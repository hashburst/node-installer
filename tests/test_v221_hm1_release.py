import hashlib, io, json, tarfile, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from lib import v221_hm1_release as hm1


class HM1ReleaseTests(unittest.TestCase):
    def test_signed_binding_architecture_and_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            fields=dict(source_commit='a'*40,workflow_sha='b'*40,workflow_run=1,
                        platform='linux-x86_64',production_activation_authorized=False)
            entry=dict(repository='hashburst/HashburstMiner',tag='test',asset=hm1.ARCHIVE,
                       state='signed_release_published',ci_zip_sha256='c'*64,**fields)
            files={'HashburstMiner':b'\x7fELF\x02\x01'+b'\x00'*12+b'\x3e\x00','LICENSE':b'fixture'}
            manifest=dict(schema='hashburst-hm1-linux-distribution-v1',build_baseline='ubuntu-22.04',
                          files={n:hm1.digest(v) for n,v in files.items()},**fields)
            files['manifest.json']=json.dumps(manifest).encode()
            with tarfile.open(root/hm1.ARCHIVE,'w:gz') as tar:
                for name,data in files.items():
                    info=tarfile.TarInfo(name); info.size=len(data); info.mode=0o755 if name=='HashburstMiner' else 0o644
                    tar.addfile(info,io.BytesIO(data))
            (root/'native-dependencies.txt').write_text('fixture')
            (root/'SHA256SUMS').write_text('fixture')
            entry['sha256']=hm1.digest((root/hm1.ARCHIVE).read_bytes())
            payload=dict(schema='hashburst-hm1-signed-distribution-v1',tag=entry['tag'],
                         ci_zip_sha256=entry['ci_zip_sha256'],assets={n:hm1.digest((root/n).read_bytes()) for n in hm1.ASSETS},**fields)
            raw=json.dumps(payload).encode()
            key=Ed25519PrivateKey.generate()
            pub=key.public_key()
            pin=hashlib.sha256(pub.public_bytes(serialization.Encoding.DER,serialization.PublicFormat.SubjectPublicKeyInfo)).hexdigest()
            (root/'hm1-release-payload.json').write_bytes(raw)
            (root/'hm1-release-payload.sig').write_bytes(key.sign(raw))
            (root/'hm1-release-ed25519-public.pem').write_bytes(pub.public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo))
            with patch.object(hm1,'PIN',pin):
                self.assertEqual(hm1.verify(root,entry),payload)
                with self.assertRaises(ValueError): hm1.verify(root,dict(entry,state='ci_verified_unsigned_candidate'))
                with self.assertRaises(ValueError): hm1.verify(root,dict(entry,source_commit='d'*40))
                (root/'native-dependencies.txt').write_text('changed')
                with self.assertRaises(ValueError): hm1.verify(root,entry)

if __name__=='__main__': unittest.main()
