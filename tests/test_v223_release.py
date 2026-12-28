"""Build and check an isolated candidate using synthetic keys and no services."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from lib import v223_release as release


class ProductiveTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name)
        self.a = self.directory/'a'
        self.b = self.directory/'b'
        for target in self.a,self.b:
            release._candidate(target,'a'*40,'b'*40,1700000000,
                               [('bin/demo','100755',b'demo')],
                               [('app/cache/unit','100644',b'unit')])

    def test_build_reproducibility_and_scope(self):
        release._compare(self.a,self.b,False)
        for name in ('manifest.json','provenance.json','release-payload.json','bootstrap-payload.json'):
            record = json.loads((self.a/name).read_bytes())
            self.assertEqual(record['distribution_scope'],'PRODUCTIVE')
            self.assertIs(record['production_activation_authorized'],False)
            self.assertIs(record['automatic_production_apply'],False)
        self.assertEqual(release.previous.SCOPE['distribution_scope'],'PRIVATE_NONPRODUCTIVE_HOST')

    def test_signatures_cannot_be_substituted(self):
        from cryptography.exceptions import InvalidSignature
        k = Ed25519PrivateKey.generate()
        (self.a/release.PUBLIC).write_bytes(k.public_key().public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))
        for payload,sig in release.SIGNATURES:
            (self.a/sig).write_bytes(k.sign((self.a/payload).read_bytes()))
        with self.assertRaisesRegex(ValueError,'untrusted'):
            release._compare(self.a,self.b,True)
        auth = release.previous.authority
        with patch.object(auth,'PIN',auth.fingerprint(k.public_key())):
            release._compare(self.a,self.b,True)
            (self.a/'bootstrap-payload.sig').write_bytes((self.a/'release-payload.sig').read_bytes())
            with self.assertRaises(InvalidSignature):
                release._compare(self.a,self.b,True)

    def test_missing_signature_and_old_relabel_rejected(self):
        with self.assertRaises(ValueError):
            release._compare(self.a,self.b,True)
        manifest = self.a/'manifest.json'
        manifest.write_bytes(manifest.read_bytes().replace(b'PRODUCTIVE',b'PRIVATE_NONPRODUCTIVE_HOST'))
        with self.assertRaisesRegex(ValueError,'rebuild mismatch'):
            release._compare(self.a,self.b,False)

    def test_unpinned_input_rejected(self):
        root=release.ROOT
        with self.assertRaisesRegex(ValueError,'wrong upstream'):
            release._components(self.a/'manifest.json',(root/release.LOCK).read_bytes())
        with self.assertRaisesRegex(ValueError,'lock mismatch'):
            release._components(self.a/'manifest.json',b'bad')


if __name__ == '__main__':
    unittest.main()
