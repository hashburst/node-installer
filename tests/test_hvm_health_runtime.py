#!/usr/bin/env python3

from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
HEALTH = ROOT / "bin" / "hb-hvm-health"


class HealthRuntimeContract(unittest.TestCase):

    def text(self):
        self.assertTrue(
            HEALTH.is_file(),
            "NIP-7 HVM health verifier is missing: bin/hb-hvm-health",
        )
        return HEALTH.read_text()

    def test_health_verifier_exists(self):
        self.text()

    def test_explicit_network(self):
        s = self.text()
        self.assertIn("--network", s)
        self.assertIn("mainnet", s)
        self.assertIn("testnet", s)

    def test_requires_install_root(self):
        self.assertIn("--install-root", self.text())

    def test_requires_config_root(self):
        self.assertIn("--config-root", self.text())

    def test_requires_identity_root(self):
        self.assertIn("--identity-root", self.text())

    def test_requires_systemd_root(self):
        self.assertIn("--systemd-root", self.text())

    def test_supports_runtime_status_input(self):
        self.assertIn("--status-file", self.text())

    def test_checks_expected_chain_id(self):
        s = self.text()
        self.assertIn("4735489", s)
        self.assertIn("4735490", s)
        self.assertIn("chain_id", s)

    def test_checks_runtime_digest(self):
        s = self.text()
        self.assertIn("sha256sum", s)
        self.assertIn("runtime_sha256", s)

    def test_checks_service_binding(self):
        s = self.text()
        self.assertIn("ExecStart=", s)
        self.assertIn(".service", s)

    def test_checks_identity_binding(self):
        s = self.text()
        self.assertIn("identity", s.lower())
        self.assertIn("peer_id", s)
        self.assertIn("tep_public_key", s)

    def test_checks_runtime_liveness(self):
        self.assertIn("active", self.text().lower())

    def test_checks_peer_or_federation_state(self):
        self.assertIn("peer_count", self.text())

    def test_checks_chain_progress(self):
        self.assertIn("height", self.text().lower())

    def test_fail_closed_wrong_chain(self):
        s = self.text()
        self.assertIn("chain", s.lower())
        self.assertIn("mismatch", s.lower())

    def test_no_git_dependency(self):
        s = self.text()
        self.assertNotIn("git clone", s)
        self.assertNotIn("git checkout", s)

    def test_no_go_dependency(self):
        s = self.text()
        self.assertNotIn("go build", s)
        self.assertNotIn("go install", s)

    def test_no_service_mutation(self):
        s = self.text()
        for forbidden in (
            "systemctl start",
            "systemctl restart",
            "systemctl enable",
            "systemctl disable",
        ):
            self.assertNotIn(forbidden, s)

    def test_no_validator_or_founder_keys(self):
        s = self.text()
        for forbidden in (
            "--validator-private-key",
            "--founder-private-key",
            "validator.key",
            "founder.key",
        ):
            self.assertNotIn(forbidden, s)

    def fixture(self, root, network="mainnet"):
        root = Path(root)

        install = root / "install"
        config = root / "config"
        identity = root / "identity"
        systemd = root / "systemd"

        tag = "v1.0.1-mainnet"
        release = install / "releases" / tag
        release.mkdir(parents=True)

        runtime_name = (
            "hashburst-mainnet"
            if network == "mainnet"
            else "hashburst-testnet"
        )

        runtime = release / runtime_name
        runtime.write_text("#!/bin/sh\nexit 0\n")
        runtime.chmod(0o755)

        (install / "current").symlink_to(
            Path("releases") / tag
        )

        digest = subprocess.check_output(
            ["sha256sum", str(runtime)],
            text=True,
        ).split()[0]

        chain = "4735489" if network == "mainnet" else "4735490"

        config.mkdir()
        data = root / "data" / network
        data.mkdir(parents=True)

        config_file = config / f"{network}.conf"
        config_file.write_text(
            f"network={network}\n"
            f"chain_id={chain}\n"
            f"release_tag={tag}\n"
            "source_commit="
            "95c1317d5095221b1f0609dac54484c129f513e3\n"
            f"runtime={runtime}\n"
            f"runtime_sha256={digest}\n"
            f"data_dir={data}\n"
        )

        net = identity / network
        ident = net / "identity"
        replay = net / "anti-replay"
        evidence = net / "evidence"

        ident.mkdir(parents=True)
        replay.mkdir()
        evidence.mkdir()

        node_id = f"{network}-node"
        peer_id = f"{network}-peer"
        tep = "ab" * 32

        (ident / "public.env").write_text(
            f"network={network}\n"
            f"chain_id={chain}\n"
            f"node_id={node_id}\n"
            f"peer_id={peer_id}\n"
            f"tep_public_key={tep}\n"
            f"release_tag={tag}\n"
            "source_commit="
            "95c1317d5095221b1f0609dac54484c129f513e3\n"
            f"runtime_sha256={digest}\n"
        )

        (replay / "sequence").write_text("0\n")

        (evidence / "enrollment.env").write_text(
            "enrollment_state=prepared\n"
            f"network={network}\n"
            f"chain_id={chain}\n"
            "private_key_exported=no\n"
            "validator_enrollment=no\n"
            "control_plane_contacted=no\n"
        )

        (config / f"{network}.json").write_text(
            __import__("json").dumps({
                "schema": 1, "network": network,
                "protocol": {"chain_id": int(chain)},
            }, sort_keys=True) + "\n"
        )

        systemd.mkdir()

        unit_name = f"hashburst-hvm-{network}.service"
        unit = systemd / unit_name

        unit.write_text(
            "[Unit]\n"
            f"Description=HashBurst HVM {network} node\n"
            "After=network-online.target\n"
            "[Service]\n"
            f"ExecStart={runtime.resolve()} -config {config / (network + '.json')}\n"
            f"Environment=HASHBURST_CHAIN_ID={chain}\n"
            f"Environment=HASHBURST_IDENTITY="
            f"{ident / 'public.env'}\n"
        )

        status = root / f"{network}.status"

        status.write_text(
            "active=yes\n"
            f"chain_id={chain}\n"
            f"runtime_sha256={digest}\n"
            f"node_id={node_id}\n"
            f"peer_id={peer_id}\n"
            f"tep_public_key={tep}\n"
            "peer_count=4\n"
            "height=12345\n"
        )

        return install, config, identity, systemd, status

    def run_health(self, fixture, network="mainnet"):
        install, config, identity, systemd, status = fixture

        return subprocess.run(
            [
                str(HEALTH),
                "--network", network,
                "--install-root", str(install),
                "--config-root", str(config),
                "--identity-root", str(identity),
                "--systemd-root", str(systemd),
                "--status-file", str(status),
            ],
            text=True,
            capture_output=True,
        )

    def test_mainnet_healthy_accepts(self):
        with tempfile.TemporaryDirectory() as td:
            fixture = self.fixture(td)

            r = self.run_health(fixture)

            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn(
                "HEALTH_RUNTIME_ACCEPTANCE=PASS",
                r.stdout,
            )

    def test_testnet_healthy_accepts(self):
        with tempfile.TemporaryDirectory() as td:
            fixture = self.fixture(td, "testnet")

            r = self.run_health(fixture, "testnet")

            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn(
                "chain_id=4735490",
                r.stdout,
            )

    def test_inactive_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            fixture = self.fixture(td)

            status = fixture[4]
            status.write_text(
                status.read_text().replace(
                    "active=yes",
                    "active=no",
                )
            )

            r = self.run_health(fixture)

            self.assertNotEqual(r.returncode, 0)
            self.assertIn("runtime is not active", r.stderr)

    def test_wrong_chain_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            fixture = self.fixture(td)

            status = fixture[4]
            status.write_text(
                status.read_text().replace(
                    "chain_id=4735489",
                    "chain_id=4735490",
                )
            )

            r = self.run_health(fixture)

            self.assertNotEqual(r.returncode, 0)
            self.assertIn("runtime chain mismatch", r.stderr)

    def test_zero_peers_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            fixture = self.fixture(td)

            status = fixture[4]
            status.write_text(
                status.read_text().replace(
                    "peer_count=4",
                    "peer_count=0",
                )
            )

            r = self.run_health(fixture)

            self.assertNotEqual(r.returncode, 0)
            self.assertIn("runtime has no peers", r.stderr)

    def test_zero_height_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            fixture = self.fixture(td)

            status = fixture[4]
            status.write_text(
                status.read_text().replace(
                    "height=12345",
                    "height=0",
                )
            )

            r = self.run_health(fixture)

            self.assertNotEqual(r.returncode, 0)
            self.assertIn(
                "runtime chain has no progress",
                r.stderr,
            )

    def test_wrong_identity_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            fixture = self.fixture(td)

            status = fixture[4]
            status.write_text(
                status.read_text().replace(
                    "peer_id=mainnet-peer",
                    "peer_id=wrong-peer",
                )
            )

            r = self.run_health(fixture)

            self.assertNotEqual(r.returncode, 0)
            self.assertIn(
                "runtime peer identity mismatch",
                r.stderr,
            )

    def test_wrong_runtime_digest_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            fixture = self.fixture(td)

            status = fixture[4]
            text = status.read_text()

            lines = []
            for line in text.splitlines():
                if line.startswith("runtime_sha256="):
                    line = "runtime_sha256=" + ("00" * 32)
                lines.append(line)

            status.write_text("\n".join(lines) + "\n")

            r = self.run_health(fixture)

            self.assertNotEqual(r.returncode, 0)
            self.assertIn(
                "runtime status digest mismatch",
                r.stderr,
            )

    def test_refuses_unconfigured_or_retargeted_hvm_binary(self):
        with tempfile.TemporaryDirectory() as td:
            fixture = self.fixture(td)
            unit = fixture[3] / "hashburst-hvm-mainnet.service"
            unit.write_text(unit.read_text().replace(" -config ", " --other-config "))
            r=self.run_health(fixture)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("service ExecStart runtime mismatch", r.stderr)

    def test_refuses_wrong_mainnet_runtime_json_chain(self):
        with tempfile.TemporaryDirectory() as td:
            fixture=self.fixture(td)
            config=fixture[1] / "mainnet.json"
            config.write_text(config.read_text().replace("4735489", "4735490"))
            r=self.run_health(fixture)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("runtime configuration chain mismatch", r.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
