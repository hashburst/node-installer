import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from lib import v221_release_signing as signer

class Signature(unittest.TestCase):
    def test_sign_verify_and_fail_closed(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            commit = "a"*40
            archive = root/signer.ASSETS[0]
            archive.write_bytes(b"fixture official archive")
            manifest = {
                "schema": "hashburst-installer-v221-release-manifest-v1",
                "version": "v2.2.1", "source_commit": commit,
                "source_tree": "b"*40, "archive": signer.ASSETS[0],
                "archive_sha256": signer.sha(archive.read_bytes()),
                "automatic_production_apply": False,
                "fullnode_host_lifecycle_acceptance": "PASS",
                "technical_distribution_gate": True
            }
            provenance = {
                "schema": "hashburst-installer-v221-release-provenance-v1",
                "source_commit": commit, "source_tree": "b"*40,
                "archive_sha256": manifest["archive_sha256"]
            }
            (root/"manifest.json").write_text(json.dumps(manifest))
            (root/"provenance.json").write_text(json.dumps(provenance))
            (root/"sbom.spdx.json").write_text("{}")
            (root/"SHA256SUMS").write_text("".join(
                signer.sha((root/name).read_bytes())+"  "+name+"\n"
                for name in sorted(signer.ASSETS[:-1])))
            key = Ed25519PrivateKey.generate()
            pin = signer.fingerprint(key.public_key())
            private = root/"signing.pem"
            private.write_bytes(key.private_bytes(
                serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                serialization.NoEncryption()))
            private.chmod(0o600)
            original = manifest.copy()
            manifest["fullnode_host_lifecycle_acceptance"] = "NOT_TESTED"
            (root/"manifest.json").write_text(json.dumps(manifest))
            with self.assertRaisesRegex(ValueError, "lifecycle acceptance"):
                signer.sign(root, private, commit, pin=pin)
            manifest = original
            (root/"manifest.json").write_text(json.dumps(manifest))
            (root/"SHA256SUMS").write_text("".join(
                signer.sha((root/name).read_bytes())+"  "+name+"\n"
                for name in sorted(signer.ASSETS[:-1])))
            signer.sign(root, private, commit, pin=pin)
            self.assertEqual(signer.verify(root, commit, pin=pin)["release"], "v2.2.1")
            with self.assertRaisesRegex(ValueError, "overwrite"):
                signer.sign(root, private, commit, pin=pin)
            with self.assertRaisesRegex(ValueError, "untrusted Installer"):
                signer.verify(root, commit)
            (root/"manifest.json").write_bytes(b"tamper")
            with self.assertRaises(Exception):
                signer.verify(root, commit, pin=pin)
            self.assertTrue(private.exists())

if __name__ == "__main__":
    unittest.main()
