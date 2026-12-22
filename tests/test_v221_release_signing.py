import io
import json
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from lib import v221_release_signing as signer
from lib import v221_technical_release as technical

def unsigned_fixture(root,commit):
    blob=technical.canonical(technical.declaration())
    with tarfile.open(root/signer.ASSETS[0],"w:gz") as t:
        m=tarfile.TarInfo("HashBurst-Node-Installer-v2.2.1/"+technical.RECORD)
        m.size=len(blob); t.addfile(m,io.BytesIO(blob))
    digest=signer.sha((root/signer.ASSETS[0]).read_bytes())
    rd=signer.sha(blob)
    manifest={"schema":"hashburst-installer-v221-release-manifest-v1","version":"v2.2.1",
              "source_commit":commit,"source_tree":"b"*40,"archive":signer.ASSETS[0],
              "archive_sha256":digest,"automatic_production_apply":False,
              **technical.manifest_fields(True),"technical_acceptance_record_sha256":rd,
              "files":{technical.RECORD:{"sha256":rd,"mode":"100644"}}}
    provenance={"schema":"hashburst-installer-v221-release-provenance-v1","source_commit":commit,
                "source_tree":"b"*40,"archive_sha256":digest,"technical_acceptance_record_sha256":rd}
    (root/"manifest.json").write_text(json.dumps(manifest))
    (root/"provenance.json").write_text(json.dumps(provenance))
    (root/"sbom.spdx.json").write_text("{}")
    refresh(root)
    return manifest

def refresh(root):
    (root/"SHA256SUMS").write_text("".join(
        signer.sha((root/name).read_bytes())+"  "+name+"\n" for name in sorted(signer.ASSETS[:-1])))

class Signature(unittest.TestCase):
    def test_sign_verify_and_fail_closed(self):
        with tempfile.TemporaryDirectory() as d:
            parent=Path(d); root=parent/"release"; root.mkdir()
            commit="a"*40; manifest=unsigned_fixture(root,commit)
            private=parent/"signing.pem"; key=Ed25519PrivateKey.generate()
            pin=signer.fingerprint(key.public_key())
            private.write_bytes(key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
            private.chmod(0o600)
            receipt=parent/"private.json"
            kwargs=dict(pin=pin,host_inputs=(Path("fixture"),)*4,receipt_path=receipt)
            with self.assertRaisesRegex(ValueError,"private host evidence"):
                signer.sign(root,private,commit,pin=pin)
            for field,value in (("private_persistent_host_lifecycle","NOT_TESTED"),("fullnode_host_lifecycle_acceptance","PASS"),
                                ("production_activation_authorized",True),("technical_distribution_gate",1)):
                (root/"manifest.json").write_text(json.dumps(dict(manifest,**{field:value}))); refresh(root)
                with self.assertRaisesRegex(ValueError,"technical distribution scope"): signer.sign(root,private,commit,**kwargs)
            (root/"manifest.json").write_text(json.dumps(manifest)); refresh(root)
            with patch.object(technical,"host_proof",return_value={"portable_archive_sha256":"a"*64}) as proof:
                signer.sign(root,private,commit,**kwargs)
                proof.assert_called_once()
            result=signer.verify(root,commit,pin=pin)
            self.assertEqual(result["fullnode_host_lifecycle_acceptance"],"HOLD")
            self.assertFalse(result["service_activation_authorized"])
            self.assertEqual(receipt.stat().st_mode & 0o777,0o600)
            with self.assertRaisesRegex(ValueError,"overwrite"): signer.sign(root,private,commit,**kwargs)
            with self.assertRaisesRegex(ValueError,"untrusted Installer"): signer.verify(root,commit)
            (root/"manifest.json").write_bytes(b"tamper")
            with self.assertRaises(Exception): signer.verify(root,commit,pin=pin)
            self.assertTrue(private.exists())

if __name__=="__main__": unittest.main()
