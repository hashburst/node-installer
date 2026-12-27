"""Ephemeral signatures and refusal cases. No production key, service or network."""
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from lib import v222_release as r, v222_signer as signer


class Release(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.key = Ed25519PrivateKey.generate()
        self.commit = "d"*40
        self.d = self.root/"release"
        self.upstream = self.root/"inputs.tgz"
        r.pack(self.upstream, [("app/public", "100644", b"component")])
        self.rows = [("install.sh", "100755", b"sample"), ("lib/a.py", "100644", b"pass")]
        for mock in (patch.object(r.authority, "PIN", r.authority.fingerprint(self.key.public_key())),
                     patch.object(r, "source", return_value=self.rows),
                     patch.object(r, "git", side_effect=lambda *a: b"0"*40 if a[1] == "rev-parse" else b"1000000"),
                     patch.object(r, "INPUT_SHA", r.inputs.sha(self.upstream)),
                     patch.object(r.inputs, "allowed", return_value={"app/public"}),
                     patch.object(r.inputs, "public_pins")):
            mock.start()
            self.addCleanup(mock.stop)
        self.m = r.build(self.root, self.commit, self.upstream, self.d)

    def signed(self):
        signer.add_signatures(self.d, self.commit, self.key)

    def test_rebuild_and_private_scope(self):
        other = self.root/"other"
        r.build(self.root, self.commit, self.upstream, other)
        signer.match_ci(self.d, other)
        self.assertEqual(len(list(other.iterdir())), 6)
        self.assertNotIn("private_persistent_host_lifecycle", self.m)
        with self.assertRaises((OSError, ValueError)):
            r.verify(self.d, self.commit)
        self.signed()
        self.assertEqual(set(r.SIGNED), {p.name for p in self.d.iterdir()})
        verified = r.verify(self.d, self.commit)
        self.assertIs(verified["production_activation_authorized"], False)
        self.assertIs(verified["automatic_production_apply"], False)
        self.assertEqual(verified["tep_live_federation"], "NOT_TESTED")
        self.assertEqual(verified["hvm_connected_mainnet"], "NOT_TESTED")
        self.assertEqual(verified["fullnode_host_lifecycle_acceptance"], "HOLD")
        self.assertEqual(verified["public_files"], {"app/public": r.sha(b"component")})
        with self.assertRaises(ValueError):
            signer.match_ci(self.d, other)
        with self.assertRaises(FileExistsError):
            self.signed()

    def test_extract_and_exact_tree(self):
        self.signed()
        source = self.root/"installer"
        r.extract_installer(self.d, self.commit, source)
        r.verify_source_tree(self.d, self.commit, source)
        r.extract(self.d, self.d, self.commit, self.root/"public")
        self.assertEqual((self.root/"public/app/public").read_bytes(), b"component")
        (source/"extra.py").write_bytes(b"unexpected")
        with self.assertRaises(ValueError):
            r.verify_source_tree(self.d, self.commit, source)
        (source/"extra.py").unlink()
        (source/"install.sh").chmod(0o644)
        with self.assertRaises(ValueError):
            r.verify_source_tree(self.d, self.commit, source)

    def test_reject_replay_and_substitution(self):
        with self.assertRaises(ValueError):
            signer.add_signatures(self.d, self.commit, Ed25519PrivateKey.generate())
        self.signed()
        with self.assertRaises(ValueError):
            r.verify(self.d, "1"*40)
        for name in r.SIGNED:
            with self.subTest(name=name):
                path = self.d/name
                old = path.read_bytes()
                path.write_bytes(bytes([old[0] ^ 1]) + old[1:])
                with self.assertRaises((ValueError, InvalidSignature)):
                    r.verify(self.d, self.commit)
                path.write_bytes(old)
        release = self.d/r.authority.PAYLOAD
        wrong = json.loads(release.read_bytes())
        wrong["automatic_production_apply"] = True
        release.write_bytes(r.canonical(wrong))
        (self.d/r.authority.SIG).write_bytes(self.key.sign(release.read_bytes()))
        with self.assertRaises(ValueError):
            r.verify(self.d, self.commit)

    def test_extra_public_input_and_archive_escape(self):
        bad = self.root/"bad.tgz"
        r.pack(bad, [("app/public", "100644", b"component"), ("app/other", "100644", b"x")])
        with self.assertRaisesRegex(ValueError, "component source"):
            r.portable(bad, self.root/"new")
        with patch.object(r, "INPUT_SHA", r.inputs.sha(bad)), self.assertRaises(ValueError):
            r.portable(bad, self.root/"new")
        for name in ("../escape", "/absolute", "a//b", "a/../b", ".", "a\\b"):
            with self.assertRaises(ValueError):
                r.member_path(name)
        for rows in (self.rows[:1], self.rows*2, self.rows + [("../evil", "100644", b"danger")]):
            bad.unlink()
            r.pack(bad, rows, r.NAME + "/")
            with self.assertRaises(ValueError):
                r.unpack(bad, self.m)

    def test_signing_requires_new_host_run(self):
        def log(fields):
            return "".join(f"{k}={v}\n" for k, v in fields.items()).encode()
        receipt = {"schema": "hashburst-v221-isolated-host-evidence-v1",
                   "tested_commit": signer.isolated.ACCEPTED, "tested_tree": "ad8d9c4c3c26c9b8ed0257becba00f105c75756d",
                   "markers": signer.isolated.REQUIRED, "scope": "ISOLATED_NINE_ROLE_HOST",
                   "isolated_host_lifecycle": "PASS", "release_authorized": False, "automatic_production_apply": False}
        logs = dict(isolated=r.canonical(receipt), stage=log(signer.history.STAGE), acceptance=log(signer.history.PERSISTENT))
        stage = {"phase": "STAGED", "source_commit": self.commit}
        common = dict(token="a"*32, identity_digest="b"*64, automatic_production_apply=False)
        state = dict(schema="hb-v221-persistent-controller-v1", source_commit=self.commit, phase="REMOVED",
                     current="two", source_origin="RETAINED_ACCEPTANCE", failure="WEBAPP_BIND_CONFLICT",
                     candidate=None, **common)
        status = dict(schema="hb-v221-persistent-runtime-v1", phase="STOPPED", generation="two",
                      standby_roles=["hm1", "ai1"], active_roles=0, **common)
        signer.check_records(self.commit, logs, state, status, stage)
        for obj, change in ((state, dict(source_commit=r.BASE)), (state, dict(phase="ACTIVE")),
                            (stage, dict(phase="HOLD_STAGE_FAILED")), (status, dict(token="c"*32)),
                            (status, dict(automatic_production_apply=True)), (logs, dict(stage=b"")),
                            (logs, dict(acceptance=logs["acceptance"] + b"PRODUCTION_ACTIVATION=YES\n"))):
            with patch.dict(obj, change), self.assertRaises(ValueError):
                signer.check_records(self.commit, logs, state, status, stage)


@unittest.skipUnless(os.environ.get("HB_V222_REAL_INPUT"), "CI public artifact required")
class RealArtifact(unittest.TestCase):
    def test_ci_full_candidate_offline_verification(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).resolve()
            package = root/"test-only"
            shutil.copytree(os.environ["HB_V222_REAL_INPUT"], package)
            commit = r.git(r.ROOT, "rev-parse", "HEAD").decode().strip()
            key = Ed25519PrivateKey.generate()
            with patch.object(r.authority, "PIN", r.authority.fingerprint(key.public_key())):
                signer.add_signatures(package, commit, key)
                r.extract_installer(package, commit, root/"source")
                r.verify_source_tree(package, commit, root/"source")
                r.extract(package, package, commit, root/"inputs")
            with self.assertRaises(ValueError):
                r.verify(package, commit)


if __name__ == "__main__":
    unittest.main()
