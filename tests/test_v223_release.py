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
            self.assertIs(record['productive'],True)
            self.assertIs(record['production_activation'],True)
            self.assertIs(record['production_activation_authorized'],True)
            self.assertEqual(record['activation_trigger'],'explicit_operator_command')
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

    def test_signed_host_stage_only_with_approved_payload(self):
        commit = "a"*40
        k = Ed25519PrivateKey.generate()
        (self.a/release.PUBLIC).write_bytes(k.public_key().public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))
        for payload,sig in release.SIGNATURES:
            (self.a/sig).write_bytes(k.sign((self.a/payload).read_bytes()))
        pin = release.sha((self.a/"release-payload.json").read_bytes())
        auth = release.previous.authority
        with patch.object(auth, "PIN", auth.fingerprint(k.public_key())):
            with self.assertRaisesRegex(ValueError, "unreviewed"):
                release.stage(self.a, commit, "0"*64, self.directory)
            with self.assertRaisesRegex(ValueError, "signature binding"):
                release.stage(self.a, "b"*40, pin, self.directory)
            with self.assertRaisesRegex(ValueError, "component lock"):
                release.stage(self.a, commit, pin, self.directory)
            # Even a trusted signing key must not substitute a different bundle.
            (self.a/"bootstrap-payload.sig").write_bytes((self.a/"release-payload.sig").read_bytes())
            from cryptography.exceptions import InvalidSignature
            with self.assertRaises(InvalidSignature):
                release.stage(self.a, commit, pin, self.directory)
        self.assertEqual(set(self.directory.iterdir()), {self.a, self.b})

    def test_staged_bytes_and_collision(self):
        import stat
        inv = json.loads((self.a/"manifest.json").read_bytes())["component_files"]
        data = (self.a/release.COMPONENTS).read_bytes()
        args = (data, inv, self.directory, "a"*40, "0"*64)
        dest = release._stage(*args)
        component = dest/"app/cache/unit"
        self.assertEqual(component.read_bytes(), b"unit")
        self.assertEqual(stat.S_IMODE(component.stat().st_mode), 0o400)
        self.assertIs(json.loads((dest/"staged.json").read_bytes())["activation_performed"], False)
        with self.assertRaises(FileExistsError):
            release._stage(*args)
        self.assertEqual(component.read_bytes(), b"unit")

    def test_cleanup_and_path_policy(self):
        data = (self.a/release.COMPONENTS).read_bytes()
        with self.assertRaises(ValueError):
            release._stage(data, {}, self.directory, "a"*40, "0"*64)
        self.assertEqual(set(self.directory.iterdir()), {self.a, self.b})
        self.directory.chmod(0o755)
        with self.assertRaisesRegex(ValueError, "private staging"):
            release._stage(data, {}, self.directory, "a"*40, "0"*64)

    def test_unpinned_input_rejected(self):
        root=release.ROOT
        with self.assertRaisesRegex(ValueError,'wrong upstream'):
            release._components(self.a/'manifest.json',(root/release.LOCK).read_bytes())
        with self.assertRaisesRegex(ValueError,'lock mismatch'):
            release._components(self.a/'manifest.json',b'bad')



class HostProbeTests(unittest.TestCase):
    def test_bad_image_cannot_start(self):
        from lib import v223_host_probe as probe
        with patch.object(probe, '_isolated') as launch:
            for name, error in (('tep','TEP_TEST_PIN'),('hm1','HM1_IMAGE'),('start','UNKNOWN_PROBE')):
                with self.assertRaisesRegex(ValueError, error):
                    probe.probe(name, b'changed')
            with patch.object(probe, 'HM1_SHA', probe.digest(b'test')):
                with self.assertRaisesRegex(ValueError, 'UNREVIEWED_HWLOC'):
                    probe.probe('hm1', b'test', b'other')
            launch.assert_not_called()

    def test_indirect_input_refused(self):
        from lib import v223_host_probe as probe
        with tempfile.TemporaryDirectory() as path:
            d = Path(path).resolve()
            (d/'regular').write_bytes(b'test')
            (d/'link').symlink_to(d/'regular')
            self.assertEqual(probe.read_regular(d/'regular', 4), b'test')
            with self.assertRaisesRegex(ValueError,'INDIRECT_INPUT'):
                probe.read_regular(d/'link', 4)
            with self.assertRaisesRegex(ValueError,'INPUT_SIZE'):
                probe.read_regular(d/'regular', 3)

    def test_ephemeral_service(self):
        from lib import v223_host_probe as probe
        with patch.object(probe.subprocess, 'run') as run:
            run.return_value.returncode = 0
            run.return_value.stdout = b'OK'
            self.assertEqual(probe._isolated(['/bin/true']), b'OK')
            args = run.call_args.args[0]
            for field in ('--collect','--wait','--property=PrivateNetwork=yes',
                          '--property=DynamicUser=yes','--property=RuntimeMaxSec=55s',
                          '--property=NoNewPrivileges=yes','--property=ProtectSystem=strict'):
                self.assertIn(field, args)
            self.assertEqual(args[-1], '/bin/true')
            run.return_value.returncode = 1
            run.return_value.stderr = b'sensitive detail'
            with self.assertRaisesRegex(ValueError, '^PRIVATE_UNIT_FAILED_1$'):
                probe._isolated(['/bin/false'])


if __name__ == '__main__':
    unittest.main()
