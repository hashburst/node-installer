#!/usr/bin/env python3

from pathlib import Path
import hashlib
import os
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
INSTALLER = ROOT / "bin" / "hb-hvm-install"

TAG = "v1.0.1-mainnet"

REQUIRED = (
    "hashburst-mainnet",
    "hashburst-testnet",
    "hvm-mainnet-evm-gateway",
    "SHA256SUMS",
    "SHA256SUMS.sig",
    "release-ed25519.pub.pem",
    "SOURCE_COMMIT",
    "MANIFEST.json",
    "PROVENANCE.json",
    "SBOM.cdx.json",
)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def make_stage(parent, tag, source, runtime):
    stage = Path(parent) / ("stage-" + tag)
    stage.mkdir()

    runtime_bytes = runtime.encode()
    runtime_sha = sha256(runtime_bytes)

    (stage / "hashburst-mainnet").write_bytes(runtime_bytes)
    (stage / "hashburst-testnet").write_text("testnet-" + tag)
    (stage / "hvm-mainnet-evm-gateway").write_text("gateway-" + tag)
    (stage / "SOURCE_COMMIT").write_text(source + "\n")

    for name in (
        "SHA256SUMS",
        "SHA256SUMS.sig",
        "release-ed25519.pub.pem",
        "MANIFEST.json",
        "PROVENANCE.json",
        "SBOM.cdx.json",
    ):
        (stage / name).write_text(name + "-" + tag)

    (stage / "NIP2-VERIFIED").write_text(
        f"TAG={tag}\n"
        f"SOURCE_COMMIT={source}\n"
        f"RUNTIME_SHA256={runtime_sha}\n"
        "VERIFIED=yes\n"
    )

    return stage


class AtomicInstallContract(unittest.TestCase):

    def text(self):
        self.assertTrue(
            INSTALLER.is_file(),
            "NIP-3 atomic HVM installer is missing: bin/hb-hvm-install",
        )
        return INSTALLER.read_text()

    def test_installer_exists(self):
        self.text()

    def test_requires_verified_stage(self):
        s = self.text()
        self.assertIn("NIP2-VERIFIED", s)
        self.assertIn("VERIFIED=yes", s)
        self.assertIn("--verified-stage", s)

    def test_versioned_release_store(self):
        s = self.text()
        self.assertIn("--install-root", s)
        self.assertIn("releases", s)

        # The installer must be release-generic. The version is taken from
        # the authenticated NIP2-VERIFIED seal, not hardcoded to v1.0.1.
        self.assertIn('TAG="$(', s)
        self.assertIn('$1=="TAG"', s)
        self.assertIn('TARGET="$RELEASES/$TAG"', s)

    def test_atomic_current_pointer(self):
        s = self.text()
        self.assertIn("current", s)
        self.assertIn("ln", s)
        self.assertIn("mv", s)

    def test_last_known_good_preserved(self):
        s = self.text()
        self.assertIn("last-known-good", s)

    def test_no_service_side_effects(self):
        s = self.text()

        for forbidden in (
            "systemctl start",
            "systemctl restart",
            "systemctl enable",
        ):
            self.assertNotIn(forbidden, s)

    def test_no_git_or_go_dependency(self):
        s = self.text()

        for forbidden in (
            "git clone",
            "git checkout",
            "go build",
            "go install",
        ):
            self.assertNotIn(forbidden, s)

    def test_first_install_and_upgrade_preserve_lkg(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            root = td / "install"

            first = make_stage(
                td,
                "v1.0.0-mainnet",
                "a" * 40,
                "runtime-v100",
            )

            subprocess.run(
                [
                    str(INSTALLER),
                    "--verified-stage", str(first),
                    "--install-root", str(root),
                ],
                check=True,
                text=True,
                capture_output=True,
            )

            self.assertEqual(
                os.readlink(root / "current"),
                "releases/v1.0.0-mainnet",
            )

            self.assertFalse((root / "last-known-good").exists())

            old_runtime = (
                root /
                "releases/v1.0.0-mainnet/hashburst-mainnet"
            ).read_bytes()

            second = make_stage(
                td,
                "v1.0.1-mainnet",
                "b" * 40,
                "runtime-v101",
            )

            subprocess.run(
                [
                    str(INSTALLER),
                    "--verified-stage", str(second),
                    "--install-root", str(root),
                ],
                check=True,
                text=True,
                capture_output=True,
            )

            self.assertEqual(
                os.readlink(root / "current"),
                "releases/v1.0.1-mainnet",
            )

            self.assertEqual(
                os.readlink(root / "last-known-good"),
                "releases/v1.0.0-mainnet",
            )

            self.assertEqual(
                (
                    root /
                    "releases/v1.0.0-mainnet/hashburst-mainnet"
                ).read_bytes(),
                old_runtime,
            )

    def test_unverified_stage_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            stage = make_stage(
                td,
                "v1.0.1-mainnet",
                "c" * 40,
                "runtime",
            )

            (stage / "NIP2-VERIFIED").write_text(
                "TAG=v1.0.1-mainnet\n"
                "SOURCE_COMMIT=" + ("c" * 40) + "\n"
                "RUNTIME_SHA256=" +
                sha256(b"runtime") + "\n"
                "VERIFIED=no\n"
            )

            result = subprocess.run(
                [
                    str(INSTALLER),
                    "--verified-stage", str(stage),
                    "--install-root", str(td / "install"),
                ],
                text=True,
                capture_output=True,
            )

            self.assertNotEqual(result.returncode, 0)
            self.assertFalse((td / "install/current").exists())

    def test_existing_release_is_immutable(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            root = td / "install"

            stage = make_stage(
                td,
                "v1.0.1-mainnet",
                "d" * 40,
                "runtime",
            )

            subprocess.run(
                [
                    str(INSTALLER),
                    "--verified-stage", str(stage),
                    "--install-root", str(root),
                ],
                check=True,
                capture_output=True,
                text=True,
            )

            original = (
                root /
                "releases/v1.0.1-mainnet/hashburst-mainnet"
            ).read_bytes()

            result = subprocess.run(
                [
                    str(INSTALLER),
                    "--verified-stage", str(stage),
                    "--install-root", str(root),
                ],
                capture_output=True,
                text=True,
            )

            self.assertNotEqual(result.returncode, 0)

            self.assertEqual(
                (
                    root /
                    "releases/v1.0.1-mainnet/hashburst-mainnet"
                ).read_bytes(),
                original,
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
