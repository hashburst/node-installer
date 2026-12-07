import json, pathlib, unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
P=ROOT/"distribution"/"HASHBURST-ECOSYSTEM-RELEASE-INDEX.json"
class E8(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.d=json.loads(P.read_text())
  cls.c={x["name"]:x for x in cls.d["components"]}
 def test_schema(self): self.assertEqual(self.d["schema"],"hashburst-ecosystem-release-index-v1")
 def test_e6_e7(self): self.assertEqual(self.d["acceptance"],{"E6":"PASS","E7":"PASS"})
 def test_components(self):
  self.assertEqual(set(self.c),{"blockchain","tep","webapp-core","hvm-framework","node","node-installer"})
 def test_node_rc_boundary(self):
  n=self.c["node"]; self.assertEqual(n["classification"],"RC"); self.assertIs(n["prerelease"],True)
  for k in ("mainnet","production_apply","permanent_apply","stable"): self.assertIs(n["capabilities"][k],False)
 def test_policy(self):
  for k in ("node_rc_promoted","runtime_mutation","historical_unsigned_tags_resigned"):
   self.assertIs(self.d["policy"][k],False)
if __name__=="__main__": unittest.main()
