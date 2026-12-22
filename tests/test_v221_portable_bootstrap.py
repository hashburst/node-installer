import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from lib import v221_portable_bootstrap as p

class Portable(unittest.TestCase):
    def archive(self, target, entries):
        with tarfile.open(target,'w:gz') as t:
            for name,data in entries:
                m=tarfile.TarInfo(name)
                if data is None: m.type=tarfile.SYMTYPE; m.linkname='/etc/shadow'; t.addfile(m)
                else: m.size=len(data); t.addfile(m,io.BytesIO(data))
    def test_public_allowlist_and_no_private_state(self):
        with tempfile.TemporaryDirectory() as d:
            r=Path(d); a=r/'test.gz'
            self.archive(a,[('app/public',b'public')])
            self.assertEqual(p.inventory(a,expected={'app/public'}),{'app/public':p.release.sha(b'public')})
            for entries in ([('app/public',None)], [('app/public',b'a'),('work/key',b'b')],
                            [('app/public',b'a'),('app/public',b'b')], [('../app/public',b'a')], []):
                self.archive(a,entries)
                with self.assertRaises(ValueError): p.inventory(a,expected={'app/public'})
    def test_signed_binding_fixture_and_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); package=root/'installer'; package.mkdir(); public=root/'public'; public.mkdir()
            commit='a'*40; release=p.release; key=Ed25519PrivateKey.generate(); pin=release.fingerprint(key.public_key())
            keyfile=root/'fixture.pem'; keyfile.write_bytes(key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption())); keyfile.chmod(0o600)
            from tests.test_v221_release_signing import unsigned_fixture
            digest=unsigned_fixture(package,commit)["archive_sha256"]
            self.archive(public/p.ARCHIVE,[('app/public',b'input')])
            with patch.object(p,'allowed',return_value={'app/public'}),patch.object(p,'public_pins'):
                with self.assertRaises((ValueError,FileNotFoundError)): p.sign(public,package,commit,keyfile,pin=pin)
                with patch.object(release.technical,"host_proof",return_value={"portable_archive_sha256":p.sha(public/p.ARCHIVE)}):
                    release.sign(package,keyfile,commit,pin=pin,host_inputs=(root,)*4,receipt_path=root/"private.json")
                p.sign(public,package,commit,keyfile,pin=pin)
                result=p.verify(public,package,commit,pin=pin)
                self.assertEqual(result['installer_archive_sha256'],digest)
                self.assertFalse(result['automatic_production_apply'])
                self.archive(public/p.ARCHIVE,[('app/public',b'tamper')])
                with self.assertRaises(ValueError): p.verify(public,package,commit,pin=pin)
    def test_current_public_allowlist(self):
        expected=p.allowed()
        self.assertIn('app/cache/'+p.BUNDLE,expected)
        self.assertIn('app/one/hashburst-mainnet',expected)
        self.assertTrue(all(n.startswith(('app/','var/lib/hashburst-hvm-mainnet-ingress/')) for n in expected))

if __name__=='__main__': unittest.main()
