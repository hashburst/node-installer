import importlib.util,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from lib import hik_protocols
class WizardIntegration(unittest.TestCase):
    def test_encrypted_protocol_export(self):
        spec=importlib.util.spec_from_file_location("wizard","bin/hb-foundation-wizard.py")
        wizard=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(wizard)
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            terms=root/"terms.txt"
            terms.write_text("test terms only")
            output=root/"identity.hbks"
            args=["wizard","--output",str(output),"--terms",str(terms),"--database",str(root/"challenge.db")]
            with patch("sys.argv",args),patch("builtins.input",return_value="PREVIEW"),patch("getpass.getpass",return_value="test-password-only-123"):
                wizard.main()
            data=hik_protocols.unseal(json.loads(output.read_text()),"test-password-only-123")
            self.assertEqual(len(data["keys"]),6)
            self.assertEqual(output.stat().st_mode & 0o777,0o600)
