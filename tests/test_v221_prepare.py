import importlib.machinery,importlib.util,pathlib,tarfile,tempfile,io,unittest
R=pathlib.Path(__file__).resolve().parents[1]
l=importlib.machinery.SourceFileLoader('prepare',str(R/'bin/hb-v221-prepare')); s=importlib.util.spec_from_loader(l.name,l); m=importlib.util.module_from_spec(s); l.exec_module(m)
class Tests(unittest.TestCase):
    def test_members(self):
        for name,kind,ok in [('a/b',tarfile.REGTYPE,True),('../escape',tarfile.REGTYPE,False),('link',tarfile.SYMTYPE,False),('/absolute',tarfile.REGTYPE,False)]:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as d:
                p=pathlib.Path(d); a=p/'a.tar.gz'; dest=p/'out'; dest.mkdir()
                with tarfile.open(a,'w:gz') as t:
                    i=tarfile.TarInfo(name); i.type=kind
                    if kind==tarfile.REGTYPE: i.size=1; t.addfile(i,io.BytesIO(b'x'))
                    else: i.linkname='/etc/passwd'; t.addfile(i)
                if ok: m.unpack(a,dest); self.assertEqual((dest/name).read_bytes(),b'x')
                else:
                    with self.assertRaises(ValueError): m.unpack(a,dest)
    def test_safe_executable_modes(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d); a=p/'a.tar.gz'; dest=p/'out'; dest.mkdir()
            with tarfile.open(a,'w:gz') as t:
                for name,mode in [('run',0o4755),('config',0o666)]:
                    i=tarfile.TarInfo(name); i.mode=mode; i.size=1
                    t.addfile(i,io.BytesIO(b'x'))
            m.unpack(a,dest)
            self.assertEqual((dest/'run').stat().st_mode & 0o7777,0o700)
            self.assertEqual((dest/'config').stat().st_mode & 0o7777,0o600)
    def test_signed_binding_required(self):
        import json
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d)
            (root/'distribution').mkdir()
            lock={'activation_authorized':False,'assets':[{'repository':'hashburst/node','asset':'HashBurst-Node-v0.2.1.tar.gz','tag':'v0.2.1','sha256':'a'*64}]}
            path=root/'distribution/v221-artifact-lock.json'
            path.write_text(json.dumps(lock))
            with patch.object(m,'ROOT',root):
                with self.assertRaisesRegex(ValueError,'source commit not pinned'):
                    m.prepare(root,root/'target')
                lock['assets'][0]['source_commit']='b'*40
                path.write_text(json.dumps(lock))
                with patch('lib.v221_node_signature.verify',return_value={'assets':{'HashBurst-Node-v0.2.1.tar.gz':'c'*64}}) as verify:
                    with self.assertRaisesRegex(ValueError,'signed digest mismatch'):
                        m.prepare(root,root/'target')
                    verify.assert_called_once_with(root,'b'*40,'v0.2.1')
                self.assertFalse((root/'target').exists())
    def test_real_signature_and_tamper(self):
        import hashlib, json, sys
        from unittest.mock import patch
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        sys.path.insert(0,str(R))
        from lib import v221_node_signature as verifier
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d)
            (root/'distribution').mkdir()
            cache=root/'cache'; cache.mkdir()
            name='HashBurst-Node-v0.2.1.tar.gz'
            policy=dict(release='v0.2.1',release_status='accepted',capability_validated=True,public_distribution_authorized=True,production_apply_eligible=False,automatic_production_apply=False)
            raw=json.dumps(policy).encode()
            with tarfile.open(cache/name,'w:gz') as t:
                i=tarfile.TarInfo('HashBurst-Node-v0.2.1/release/production-policy-v0.2.1.json'); i.size=len(raw); t.addfile(i,io.BytesIO(raw))
            for n in ('manifest.json','sbom.cdx.json','provenance.json'):
                (cache/n).write_text('{}')
            assets={n:hashlib.sha256((cache/n).read_bytes()).hexdigest() for n in verifier.REQUIRED}
            commit='b'*40
            lock=dict(activation_authorized=False,assets=[dict(repository='hashburst/node',asset=name,tag='v0.2.1',sha256=assets[name],source_commit=commit)])
            (root/'distribution/v221-artifact-lock.json').write_text(json.dumps(lock))
            key=Ed25519PrivateKey.generate()
            pub=key.public_key()
            (cache/'hashburst-release-ed25519-public.pem').write_bytes(pub.public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo))
            pin=hashlib.sha256(pub.public_bytes(serialization.Encoding.DER,serialization.PublicFormat.SubjectPublicKeyInfo)).hexdigest()
            payload=json.dumps(dict(schema='hashburst-node-v021-signed-release-v1',release='v0.2.1',source_commit=commit,automatic_production_apply=False,public_distribution_authorized=True,assets=assets)).encode()
            (cache/'release-payload.json').write_bytes(payload)
            (cache/'release-payload.sig').write_bytes(key.sign(payload))
            with patch.object(m,'ROOT',root), patch.object(verifier,'PIN',pin):
                m.prepare(cache,root/'target')
                self.assertTrue((root/'target/PREPARED.json').is_file())
                from lib import v221_node_runtime
                def fail_after_prepare(source, runtime, state, version):
                    self.assertEqual(version,"v0.2.1")
                    self.assertTrue((root/'failed-install/PREPARED.json').is_file())
                    self.assertEqual(source,root/'failed-install/node/HashBurst-Node-v0.2.1')
                    self.assertTrue((source/'release/production-policy-v0.2.1.json').is_file())
                    raise RuntimeError('simulated runtime failure')
                with patch.object(v221_node_runtime,'install_node',side_effect=fail_after_prepare) as install:
                    with self.assertRaisesRegex(RuntimeError,'simulated runtime failure'):
                        m.prepare(cache,root/'failed-install',True)
                    install.assert_called_once()
                self.assertFalse(json.loads((root/'failed-install/PREPARED.json').read_text())['activation_authorized'])
                with patch.object(m.os,'rename',side_effect=OSError('publish failed')), patch.object(v221_node_runtime,'install_node') as install:
                    with self.assertRaisesRegex(OSError,'publish failed'):
                        m.prepare(cache,root/'failed-publish',True)
                    install.assert_not_called()
                self.assertFalse((root/'failed-publish').exists())
                (cache/'manifest.json').write_text('tampered')
                with self.assertRaises(ValueError):
                    m.prepare(cache,root/'rejected')
                self.assertFalse((root/'rejected').exists())
if __name__=='__main__': unittest.main()
