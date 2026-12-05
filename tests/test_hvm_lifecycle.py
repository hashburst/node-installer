#!/usr/bin/env python3

from pathlib import Path
import hashlib
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
LIFECYCLE = ROOT / "bin" / "hb-hvm-lifecycle"


class LifecycleContract(unittest.TestCase):

    def text(self):
        self.assertTrue(
            LIFECYCLE.is_file(),
            "NIP-8 lifecycle manager is missing: bin/hb-hvm-lifecycle",
        )
        return LIFECYCLE.read_text()

    def test_lifecycle_manager_exists(self):
        self.text()

    def test_requires_install_root(self):
        self.assertIn("--install-root", self.text())

    def test_requires_target_release(self):
        self.assertIn("--target-release", self.text())

    def test_supports_upgrade(self):
        self.assertIn("upgrade", self.text().lower())

    def test_supports_rollback(self):
        self.assertIn("rollback", self.text().lower())

    def test_has_current_pointer(self):
        self.assertIn("current", self.text())

    def test_has_last_known_good_state(self):
        s = self.text().lower().replace("_", "-")
        self.assertIn("last-known-good", s)

    def test_requires_verified_release(self):
        self.assertIn("NIP2-VERIFIED", self.text())

    def test_atomic_pointer_transition(self):
        s = self.text()
        self.assertIn("ln", s)
        self.assertIn("mv", s)

    def test_rejects_missing_target(self):
        s = self.text().lower()
        self.assertIn("target", s)
        self.assertIn("missing", s)

    def test_rejects_unverified_target(self):
        s = self.text().lower()
        self.assertIn("unverified", s)
        self.assertIn("rejected", s)

    def test_preserves_identity(self):
        s = self.text().lower()
        self.assertIn("identity", s)
        self.assertIn("preserv", s)

    def test_preserves_anti_replay(self):
        s = self.text().lower()
        self.assertIn("anti-replay", s)
        self.assertIn("preserv", s)

    def test_no_git_dependency(self):
        s = self.text()
        self.assertNotIn("git clone", s)
        self.assertNotIn("git checkout", s)

    def test_no_go_dependency(self):
        s = self.text()
        self.assertNotIn("go build", s)
        self.assertNotIn("go install", s)

    def test_no_founder_or_validator_keys(self):
        s = self.text()
        for forbidden in (
            "--founder-private-key",
            "--validator-private-key",
            "founder.key",
            "validator.key",
        ):
            self.assertNotIn(forbidden, s)

    def test_no_blockchain_mutation(self):
        s = self.text().lower()
        for forbidden in (
            "funding-plan",
            "validator enrollment",
            "submit transaction",
        ):
            self.assertNotIn(forbidden, s)

    def test_no_implicit_service_restart(self):
        s = self.text()
        for forbidden in (
            "systemctl restart",
            "systemctl start",
            "systemctl stop",
        ):
            self.assertNotIn(forbidden, s)


class LifecycleBehavior(unittest.TestCase):

    def fixture(self):
        td = tempfile.TemporaryDirectory()
        root = Path(td.name)

        install = root / "install"
        releases = install / "releases"
        identity = root / "identity"

        releases.mkdir(parents=True)

        release_a = releases / "v1.0.1-mainnet"
        release_b = releases / "v1.0.2-mainnet"

        release_a.mkdir()
        release_b.mkdir()

        for release, content in (
            (release_a, "release-a\n"),
            (release_b, "release-b\n"),
        ):
            (release / "NIP2-VERIFIED").write_text("verified=yes\n")
            runtime = release / "hashburst-mainnet"
            runtime.write_text(content)
            runtime.chmod(0o755)

        (install / "current").symlink_to(
            Path("releases") / "v1.0.1-mainnet"
        )

        for network in ("mainnet", "testnet"):
            ident = identity / network / "identity"
            replay = identity / network / "anti-replay"

            ident.mkdir(parents=True)
            replay.mkdir(parents=True)

            (ident / "public.env").write_text(
                f"network={network}\n"
                f"node_id={network}-node\n"
                f"peer_id={network}-peer\n"
            )

            (replay / "sequence").write_text("17\n")

        return td, install, identity

    def digest_tree(self, root):
        result = {}

        for path in sorted(Path(root).rglob("*")):
            if path.is_file():
                result[str(path.relative_to(root))] = (
                    hashlib.sha256(path.read_bytes()).hexdigest()
                )

        return result

    def run_lifecycle(
        self,
        action,
        install,
        identity,
        target=None,
    ):
        cmd = [
            str(LIFECYCLE),
            action,
            "--install-root", str(install),
            "--identity-root", str(identity),
        ]

        if target is not None:
            cmd += ["--target-release", target]

        return subprocess.run(
            cmd,
            text=True,
            capture_output=True,
        )

    def test_upgrade_sets_current_and_lkg(self):
        td, install, identity = self.fixture()

        try:
            r = self.run_lifecycle(
                "upgrade",
                install,
                identity,
                "v1.0.2-mainnet",
            )

            self.assertEqual(r.returncode, 0, r.stderr)

            self.assertEqual(
                (install / "current").resolve().name,
                "v1.0.2-mainnet",
            )

            self.assertEqual(
                (install / "last-known-good").resolve().name,
                "v1.0.1-mainnet",
            )

            self.assertIn("LIFECYCLE_TRANSITION=PASS", r.stdout)
        finally:
            td.cleanup()

    def test_rollback_restores_previous_release(self):
        td, install, identity = self.fixture()

        try:
            up = self.run_lifecycle(
                "upgrade",
                install,
                identity,
                "v1.0.2-mainnet",
            )
            self.assertEqual(up.returncode, 0, up.stderr)

            rb = self.run_lifecycle(
                "rollback",
                install,
                identity,
            )
            self.assertEqual(rb.returncode, 0, rb.stderr)

            self.assertEqual(
                (install / "current").resolve().name,
                "v1.0.1-mainnet",
            )

            self.assertEqual(
                (install / "last-known-good").resolve().name,
                "v1.0.2-mainnet",
            )
        finally:
            td.cleanup()

    def test_identity_and_anti_replay_byte_identical(self):
        td, install, identity = self.fixture()

        try:
            before = self.digest_tree(identity)

            up = self.run_lifecycle(
                "upgrade",
                install,
                identity,
                "v1.0.2-mainnet",
            )
            self.assertEqual(up.returncode, 0, up.stderr)

            after_upgrade = self.digest_tree(identity)
            self.assertEqual(before, after_upgrade)

            rb = self.run_lifecycle(
                "rollback",
                install,
                identity,
            )
            self.assertEqual(rb.returncode, 0, rb.stderr)

            after_rollback = self.digest_tree(identity)
            self.assertEqual(before, after_rollback)
        finally:
            td.cleanup()

    def test_missing_target_rejected_without_pointer_change(self):
        td, install, identity = self.fixture()

        try:
            before = (install / "current").resolve()

            r = self.run_lifecycle(
                "upgrade",
                install,
                identity,
                "v9.9.9-mainnet",
            )

            self.assertNotEqual(r.returncode, 0)
            self.assertEqual(
                before,
                (install / "current").resolve(),
            )
            self.assertFalse(
                (install / "last-known-good").exists()
            )
        finally:
            td.cleanup()

    def test_unverified_target_rejected_without_pointer_change(self):
        td, install, identity = self.fixture()

        try:
            target = install / "releases" / "v1.0.2-mainnet"
            (target / "NIP2-VERIFIED").unlink()

            before = (install / "current").resolve()

            r = self.run_lifecycle(
                "upgrade",
                install,
                identity,
                "v1.0.2-mainnet",
            )

            self.assertNotEqual(r.returncode, 0)
            self.assertIn(
                "unverified target release rejected",
                r.stderr,
            )
            self.assertEqual(
                before,
                (install / "current").resolve(),
            )
            self.assertFalse(
                (install / "last-known-good").exists()
            )
        finally:
            td.cleanup()

    def test_explicit_rollback_target(self):
        td, install, identity = self.fixture()

        try:
            up = self.run_lifecycle(
                "upgrade",
                install,
                identity,
                "v1.0.2-mainnet",
            )
            self.assertEqual(up.returncode, 0, up.stderr)

            rb = self.run_lifecycle(
                "rollback",
                install,
                identity,
                "v1.0.1-mainnet",
            )

            self.assertEqual(rb.returncode, 0, rb.stderr)
            self.assertEqual(
                (install / "current").resolve().name,
                "v1.0.1-mainnet",
            )
        finally:
            td.cleanup()


if __name__ == "__main__":
    unittest.main(verbosity=2)
