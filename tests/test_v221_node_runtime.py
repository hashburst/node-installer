import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from lib.v221_node_runtime import install_node

class NodeRuntimeTests(unittest.TestCase):
    def test_policy_and_install(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            source = root / "source"
            (source / "release").mkdir(parents=True)
            (source / "packaging").mkdir()
            (source / "packaging/install-v0.2.1.sh").write_text("#!/bin/sh\nexit 0\n")
            policy = dict(schema="hashburst-node-production-policy-v1", release="v0.2.1",
                          release_status="accepted", capability_validated=True,
                          production_apply_eligible=False, automatic_production_apply=False,
                          public_distribution_authorized=False)
            path = source / "release/production-policy-v0.2.1.json"
            path.write_text(json.dumps(policy))
            runtime, state = root / "runtime", root / "state"
            with patch("lib.v221_node_runtime.subprocess.run") as run:
                with self.assertRaises(ValueError):
                    install_node(source, runtime, state)
                run.assert_not_called()
                policy["public_distribution_authorized"] = True
                path.write_text(json.dumps(policy))
                with patch("lib.v221_node_runtime.os.geteuid", return_value=0):
                    with self.assertRaises(ValueError):
                        install_node(source, runtime, runtime / "state")
                    run.assert_not_called()
                    with self.assertRaises(RuntimeError):
                        install_node(source, runtime, state)
                    run.reset_mock()
                    alias = root / "alias"
                    alias.symlink_to(runtime)
                    with self.assertRaises(ValueError):
                        install_node(source, runtime, alias / "state")
                    run.assert_not_called()
                    release = runtime / "releases/v0.2.1"
                    release.mkdir(parents=True)
                    (runtime / "current").symlink_to(release)
                    self.assertEqual(install_node(source, runtime, state), runtime / "current")
                    run.assert_called_once()
                    self.assertEqual(run.call_args.kwargs["env"]["HB_NODE_STATE"], str(state))

    def test_signed_successor_contract_and_version_locked_runtime(self):
        import hashlib
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        from lib import v221_node_signature as signature
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); source=root/'source'; (source/'release').mkdir(parents=True); (source/'packaging').mkdir()
            version='v0.2.2'; key=Ed25519PrivateKey.generate(); pub=key.public_key()
            pin=hashlib.sha256(pub.public_bytes(serialization.Encoding.DER,serialization.PublicFormat.SubjectPublicKeyInfo)).hexdigest()
            (root/'hashburst-release-ed25519-public.pem').write_bytes(pub.public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo))
            assets={}
            for name in signature.required_assets(version):
                (root/name).write_text(name); assets[name]=hashlib.sha256(name.encode()).hexdigest()
            commit='a'*40
            payload=dict(schema='hashburst-node-v022-signed-release-v1',release=version,source_commit=commit,assets=assets,automatic_production_apply=False,public_distribution_authorized=True)
            path=root/'release-payload.json'; sig=root/'release-payload.sig'
            def write():
                raw=json.dumps(payload).encode(); path.write_bytes(raw); sig.write_bytes(key.sign(raw))
            write()
            with patch.object(signature,'PIN',pin):
                self.assertEqual(signature.verify(root,commit,version),payload)
                with self.assertRaises(ValueError): signature.verify(root,commit,'v0.2.1')
                with self.assertRaises(ValueError): signature.verify(root,'b'*40,version)
                payload['automatic_production_apply']=True; write()
                with self.assertRaises(ValueError): signature.verify(root,commit,version)
                payload['automatic_production_apply']=False; write(); (root/'manifest.json').write_text('tamper')
                with self.assertRaises(ValueError): signature.verify(root,commit,version)
            with self.assertRaises(ValueError): signature.locked_version(dict(asset='HashBurst-Node-v0.2.2.tar.gz', tag='v0.2.1'))
            policy=dict(schema='hashburst-node-production-policy-v1', release=version, release_status='accepted', capability_validated=True, public_distribution_authorized=True, production_apply_eligible=False, automatic_production_apply=False, predecessor='v0.2.1', r6h_decision='PROMOTE', publication_requires_verified_signature=True, distribution_scope='TECHNICAL_DISTRIBUTION_ONLY', stakeholder_operations_required_for_distribution=False)
            policy_path=source/'release'/f'production-policy-{version}.json'; policy_path.write_text(json.dumps(policy))
            (source/'packaging'/f'install-{version}.sh').write_text('#!/bin/sh\nexit 0\n')
            runtime=root/'runtime'; release=runtime/'releases'/version; release.mkdir(parents=True); (runtime/'current').symlink_to(release)
            with patch('lib.v221_node_runtime.os.geteuid',return_value=0), patch('lib.v221_node_runtime.subprocess.run') as run:
                self.assertEqual(install_node(source,runtime,root/'state',version),runtime/'current')
                self.assertTrue(str(run.call_args.args[0][1]).endswith('install-v0.2.2.sh'))
                policy['publication_requires_verified_signature']=False; policy_path.write_text(json.dumps(policy)); run.reset_mock()
                with self.assertRaises(ValueError): install_node(source,runtime,root/'state',version)
                run.assert_not_called()

    def test_generation_runtime_selection_and_failed_install(self):
        import importlib.machinery, importlib.util, shutil
        root=Path(__file__).resolve().parents[1]
        l=importlib.machinery.SourceFileLoader('bootstrap',str(root/'bin/hb-v221-bootstrap'))
        s=importlib.util.spec_from_loader(l.name,l); m=importlib.util.module_from_spec(s); l.exec_module(m)
        with tempfile.TemporaryDirectory() as d:
            workspace=Path(d)/'work'; cache=Path(d)/'cache'; cache.mkdir()
            entry=dict(repository='hashburst/node',tag='v0.2.2',asset='HashBurst-Node-v0.2.2.tar.gz',source_commit='a'*40,sha256='b'*64)
            def prepare(cmd, **kwargs):
                if 'hb-v221-prepare' in cmd[1]:
                    dest=Path(cmd[cmd.index('--target')+1]); dest.mkdir(); (dest/'node/HashBurst-Node-v0.2.2').mkdir(parents=True)
                    (dest/'PREPARED.json').write_text(json.dumps(dict(activation_authorized=False,assets=[entry])))
            def install(source,runtime,state,version):
                release=runtime/'releases'/version; release.mkdir(parents=True)
                (runtime/'current').symlink_to(release); return runtime/'current'
            with patch.object(m.os,'geteuid',return_value=1000):
                with self.assertRaises(PermissionError): m._require_root()
            with patch.object(m,'_require_root'), patch.object(m.subprocess,'run',side_effect=prepare), patch('lib.v221_node_runtime.install_node',side_effect=install):
                first=m.transaction(workspace,cache,install_node_runtime=True)
                generation=workspace/first['current']; receipt=json.loads((generation/'PREPARED.json').read_text())
                self.assertEqual(receipt['node_runtime']['release'],'v0.2.2'); self.assertFalse(receipt['node_runtime']['service_started'])
                marker=workspace/'node-state'/'persistent'; marker.write_bytes(b'preserve')
                with patch('lib.v221_node_runtime.install_node',side_effect=RuntimeError('test install failure')):
                    with self.assertRaises(RuntimeError): m.transaction(workspace,cache,install_node_runtime=True)
                self.assertEqual(json.loads((workspace/'selection.json').read_text()),first)
                self.assertEqual(marker.read_bytes(),b'preserve')
                self.assertEqual(list(workspace.glob('generation-*')),[generation])
                second=m.transaction(workspace,cache,install_node_runtime=True)
                state=workspace/'node-state/exploration/explore-fixture'; state.mkdir(parents=True); (state/'pre-state.json').write_text('{}')
                with self.assertRaises(ValueError): m.transaction(workspace,rollback=True)
                (state/'receipt.signed.json').write_text('{}')
                self.assertEqual(m.transaction(workspace,rollback=True)['current'],first['current'])
                self.assertEqual(marker.read_bytes(),b'preserve')
