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
            (package/release.ASSETS[0]).write_bytes(b'fixture installer')
            digest=release.sha(b'fixture installer')
            manifest={'schema':'hashburst-installer-v221-release-manifest-v1','version':'v2.2.1','source_commit':commit,'source_tree':'b'*40,'archive':release.ASSETS[0],'archive_sha256':digest,'fullnode_host_lifecycle_acceptance':'PASS','technical_distribution_gate':True,'automatic_production_apply':False}
            provenance={'schema':'hashburst-installer-v221-release-provenance-v1','source_commit':commit,'source_tree':'b'*40,'archive_sha256':digest}
            (package/'manifest.json').write_text(json.dumps(manifest)); (package/'provenance.json').write_text(json.dumps(provenance)); (package/'sbom.spdx.json').write_bytes(b'{}')
            (package/'SHA256SUMS').write_text(''.join(release.sha((package/n).read_bytes())+'  '+n+'\n' for n in sorted(release.ASSETS[:-1])))
            self.archive(public/p.ARCHIVE,[('app/public',b'input')])
            with patch.object(p,'allowed',return_value={'app/public'}),patch.object(p,'public_pins'):
                with self.assertRaises((ValueError,FileNotFoundError)): p.sign(public,package,commit,keyfile,pin=pin)
                release.sign(package,keyfile,commit,pin=pin)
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
