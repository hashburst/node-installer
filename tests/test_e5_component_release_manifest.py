import json
import pathlib
import unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "distribution" / "HASHBURST-COMPONENT-RELEASE-MANIFEST.json"
EXPECTED = {
 "blockchain":("v1.0.1-mainnet","95c1317d5095221b1f0609dac54484c129f513e3","RELEASED"),
 "tep":("v1.0.0-mainnet","e9b47d28114d2c4dc7d622c1b9f2efbbd8fbbb52","RELEASED"),
 "webapp-core":("v2.0.0","e3998718adcb936d1c76d2e030d977fbcd3ab36b","RELEASED"),
 "hvm-framework":("v2.0.0","be367beba45b14c8eae6da0dd1f5d0d0e5fa569b","RELEASED"),
 "node":("v0.1.0-rc2","fb37415d8cbd25b419c4f150de6bb06080ab158e","RC"),
}
class E5Manifest(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.data=json.loads(MANIFEST.read_text())
  cls.by_name={c["name"]:c for c in cls.data["components"]}
 def test_schema_owner(self):
  self.assertEqual(self.data["schema"],"hashburst-component-release-manifest-v1")
  self.assertEqual(self.data["manifest_owner"]["release"],"v2.2.0")
  self.assertEqual(self.data["manifest_owner"]["release_commit"],"6a53ee0cfe6a5b24ed26312739bc936d6463b6b4")
 def test_exact_components(self): self.assertEqual(set(self.by_name),set(EXPECTED))
 def test_release_sha_classification(self):
  for n,e in EXPECTED.items():
   c=self.by_name[n]; self.assertEqual((c["release"],c["source_commit"],c["classification"]),e)
 def test_node_fail_closed(self):
  n=self.by_name["node"]; self.assertEqual(n["channel"],"release-candidate")
  self.assertEqual(n["annotated_tag_object"],"1c39a42be4aa678718666f8655b98dc95b79cf3b")
  for k in ("mainnet","production_apply","permanent_apply","stable"): self.assertIs(n["capabilities"][k],False)
 def test_hvm_boundary(self):
  h=self.by_name["hvm-framework"]
  self.assertEqual(h["annotated_tag_object"],"f724e0b4a8d0fd169f3c700916a6398658bf4546")
  self.assertIs(h["tag_signed"],False)
  self.assertEqual(h["source_archive_sha256"],"15c02349cc127beb45ab9f56d63d8cf8f83b46b7e0ced3005d10a85bbb5ad1b0")
  self.assertEqual(h["frontend_subcomponent_version"],"0.1.0")
 def test_non_mutating_policy(self):
  p=self.data["policy"]; self.assertIs(p["manifest_is_release_binding_only"],True)
  for k in ("installer_runtime_changed","component_versions_rewritten","node_rc_promoted","node_mainnet_enabled","node_production_apply_enabled"): self.assertIs(p[k],False)
if __name__=="__main__": unittest.main()
