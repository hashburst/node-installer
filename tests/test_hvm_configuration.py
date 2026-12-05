#!/usr/bin/env python3

from pathlib import Path
import hashlib
import os
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CONFIGURATOR = ROOT / "bin" / "hb-hvm-configure"

MAINNET_CHAIN_ID = "4735489"
TESTNET_CHAIN_ID = "4735490"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def make_install_root(base):
    base = Path(base)
    install = base / "install"
    release = install / "releases" / "v1.0.1-mainnet"

    release.mkdir(parents=True)

    mainnet = b"mainnet-runtime"
    testnet = b"testnet-runtime"

    (release / "hashburst-mainnet").write_bytes(mainnet)
    (release / "hashburst-testnet").write_bytes(testnet)
    (release / "hvm-mainnet-evm-gateway").write_bytes(
        b"gateway-runtime"
    )

    (release / "SOURCE_COMMIT").write_text(
        "95c1317d5095221b1f0609dac54484c129f513e3\n"
    )

    (release / "NIP2-VERIFIED").write_text(
        "TAG=v1.0.1-mainnet\n"
        "SOURCE_COMMIT="
        "95c1317d5095221b1f0609dac54484c129f513e3\n"
        f"RUNTIME_SHA256={digest(mainnet)}\n"
        "VERIFIED=yes\n"
    )

    os.symlink(
        "releases/v1.0.1-mainnet",
        install / "current",
    )

    return install


def parse_config(path):
    result = {}

    for line in Path(path).read_text().splitlines():
        key, value = line.split("=", 1)
        result[key] = value

    return result


class ConfigurationContract(unittest.TestCase):

    def text(self):
        self.assertTrue(
            CONFIGURATOR.is_file(),
            "NIP-4 HVM configurator is missing: bin/hb-hvm-configure",
        )
        return CONFIGURATOR.read_text()

    def test_configurator_exists(self):
        self.text()

    def test_explicit_network_selection(self):
        s = self.text()
        self.assertIn("--network", s)
        self.assertIn("mainnet", s)
        self.assertIn("testnet", s)

    def test_chain_ids_are_explicit(self):
        s = self.text()
        self.assertIn(MAINNET_CHAIN_ID, s)
        self.assertIn(TESTNET_CHAIN_ID, s)

    def test_requires_install_root(self):
        s = self.text()
        self.assertIn("--install-root", s)
        self.assertIn("current", s)

    def test_configuration_output_is_explicit(self):
        s = self.text()
        self.assertIn("--config-root", s)
        self.assertIn("chain_id", s)
        self.assertIn("network", s)

    def test_no_service_side_effects(self):
        s = self.text()

        for forbidden in (
            "systemctl start",
            "systemctl restart",
            "systemctl enable",
        ):
            self.assertNotIn(forbidden, s)

    def test_no_enrollment_or_key_generation(self):
        s = self.text()

        for forbidden in (
            "hb-tep-onboard",
            "ssh-keygen",
            "openssl genpkey",
            "openssl genrsa",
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

    def test_mainnet_configuration(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            install = make_install_root(td)
            config = td / "config"

            result = subprocess.run(
                [
                    str(CONFIGURATOR),
                    "--install-root", str(install),
                    "--config-root", str(config),
                    "--network", "mainnet",
                ],
                check=True,
                text=True,
                capture_output=True,
            )

            cfg = parse_config(config / "mainnet.conf")

            self.assertEqual(cfg["network"], "mainnet")
            self.assertEqual(
                cfg["chain_id"],
                MAINNET_CHAIN_ID,
            )
            self.assertEqual(
                cfg["release_tag"],
                "v1.0.1-mainnet",
            )
            self.assertTrue(
                cfg["runtime"].endswith(
                    "/hashburst-mainnet"
                )
            )
            self.assertIn(
                "CONFIGURATION=PASS",
                result.stdout,
            )

    def test_testnet_configuration(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            install = make_install_root(td)
            config = td / "config"

            subprocess.run(
                [
                    str(CONFIGURATOR),
                    "--install-root", str(install),
                    "--config-root", str(config),
                    "--network", "testnet",
                ],
                check=True,
                text=True,
                capture_output=True,
            )

            cfg = parse_config(config / "testnet.conf")

            self.assertEqual(cfg["network"], "testnet")
            self.assertEqual(
                cfg["chain_id"],
                TESTNET_CHAIN_ID,
            )
            self.assertTrue(
                cfg["runtime"].endswith(
                    "/hashburst-testnet"
                )
            )

    def test_unknown_network_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            install = make_install_root(td)
            config = td / "config"

            result = subprocess.run(
                [
                    str(CONFIGURATOR),
                    "--install-root", str(install),
                    "--config-root", str(config),
                    "--network", "unknown",
                ],
                text=True,
                capture_output=True,
            )

            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(
                (config / "unknown.conf").exists()
            )

    def test_missing_current_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            install = make_install_root(td)

            (install / "current").unlink()

            result = subprocess.run(
                [
                    str(CONFIGURATOR),
                    "--install-root", str(install),
                    "--config-root", str(td / "config"),
                    "--network", "mainnet",
                ],
                text=True,
                capture_output=True,
            )

            self.assertNotEqual(result.returncode, 0)

    def test_deterministic_reconfiguration(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            install = make_install_root(td)
            config = td / "config"

            command = [
                str(CONFIGURATOR),
                "--install-root", str(install),
                "--config-root", str(config),
                "--network", "mainnet",
            ]

            subprocess.run(
                command,
                check=True,
                capture_output=True,
            )

            first = (config / "mainnet.conf").read_bytes()

            subprocess.run(
                command,
                check=True,
                capture_output=True,
            )

            second = (config / "mainnet.conf").read_bytes()

            self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main(verbosity=2)
