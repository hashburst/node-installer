import json
import unittest
from lib import v225_release as release, v225_runtime as runtime, v225_activation as activation


class WebComposition(unittest.TestCase):
    def test_signed_inputs(self):
        raw = (release.ROOT / runtime.LOCK).read_bytes()
        doc = runtime.policy(raw)
        web = doc['personal_webapp']
        self.assertEqual(web['merged_as'], '4dd72578b03cd68c8d21ebeaa5d9072a2bccedd4')
        self.assertEqual(web['merged_as'], release.SCOPE['web3_commit'])
        self.assertEqual(web['mining_settings'], 'LOCAL_ENCRYPTED_DRAFT')
        self.assertFalse(web['payout_changes'] or web['credential_activation'] or release.SCOPE['mining_autostart'])
        self.assertEqual(len(web['files']), 3)
        with self.assertRaises(ValueError):
            runtime.policy(raw + b' ')

    def test_preserve_other_components(self):
        def other(name):
            doc = json.loads((release.ROOT / 'distribution' / name).read_bytes())
            del doc['personal_webapp'], doc['schema']
            doc['components'] = {k:v for k,v in doc['components'].items() if not k.startswith(runtime.PERSONAL)}
            return doc
        self.assertEqual(other('v223-runtime-lock.json'), other('v225-runtime-lock.json'))
        self.assertEqual(release.sha((release.ROOT / release.TEP_LOCK).read_bytes()), release.TEP_SHA)
        self.assertIs(activation.release, release)
        self.assertIs(activation.runtime, runtime)
