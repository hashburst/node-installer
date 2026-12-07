import json
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
BINDING = ROOT / "distribution" / "HASHBURST-NODE-RC2-BINDING.json"
DOC = ROOT / "docs" / "distribution" / "HASHBURST-NODE-RC2-DISTRIBUTION-BINDING.md"

EXPECTED = {
    "release": "v0.1.0-rc2",
    "source_commit": "fb37415d8cbd25b419c4f150de6bb06080ab158e",
    "annotated_tag_object": "1c39a42be4aa678718666f8655b98dc95b79cf3b",
    "source_archive_sha256": "624c35b39e34b938e2cf66d0149788ca89cfeacaf0130020fd66816f155f4655",
}

class E3NodeRC2DistributionBinding(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(BINDING.read_text())
        cls.doc = DOC.read_text()

    def test_exact_identity(self):
        component = self.data["component"]
        self.assertEqual(component["repository"], "hashburst/node")
        for key, value in EXPECTED.items():
            self.assertEqual(component[key], value)
        self.assertEqual(component["channel"], "release-candidate")
        self.assertIs(component["tag_signed"], False)

    def test_fail_closed_capabilities(self):
        caps = self.data["capabilities"]
        for key in ("mainnet", "production_apply", "permanent_apply", "stable"):
            self.assertIn(key, caps)
            self.assertIs(caps[key], False)

    def test_no_implicit_promotion(self):
        policy = self.data["distribution_policy"]
        self.assertIs(policy["verified_rc_distribution"], True)
        self.assertIs(policy["installer_production_status_does_not_promote_component"], True)
        self.assertIs(policy["post_tag_commits_included"], False)
        self.assertIs(policy["runtime_activation_changed"], False)
        self.assertIs(policy["stable_promotion_authorized"], False)

    def test_final_ci_binding(self):
        ci = self.data["final_ci"]
        self.assertEqual(ci["rc2_conformance"], {"run_id": 40865474777, "conclusion": "success"})
        self.assertEqual(ci["rc2_development_tests"], {"run_id": 40865474765, "conclusion": "success"})

    def test_installer_release_is_not_redefined(self):
        installer = self.data["installer"]
        self.assertEqual(installer["release"], "v2.2.0")
        self.assertEqual(
            installer["release_commit"],
            "6a53ee0cfe6a5b24ed26312739bc936d6463b6b4",
        )

    def test_public_doc_states_safety_boundary(self):
        for marker in (
            "`mainnet=false`",
            "`production_apply=false`",
            "`permanent_apply=false`",
            "`stable=false`",
            "does **not** change the release channel or capabilities",
        ):
            self.assertIn(marker, self.doc)

if __name__ == "__main__":
    unittest.main()
