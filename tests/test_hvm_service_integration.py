import json
#!/usr/bin/env python3

from pathlib import Path
import os
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SERVICE = ROOT / "bin" / "hb-hvm-service"


class ServiceIntegrationContract(unittest.TestCase):

    def text(self):
        self.assertTrue(
            SERVICE.is_file(),
            "NIP-6 HVM service integrator is missing: bin/hb-hvm-service",
        )
        return SERVICE.read_text()

    def test_service_integrator_exists(self):
        self.text()

    def test_explicit_network_selection(self):
        s = self.text()
        self.assertIn("--network", s)
        self.assertIn("mainnet", s)
        self.assertIn("testnet", s)

    def test_requires_install_root(self):
        self.assertIn("--install-root", self.text())

    def test_requires_configuration(self):
        self.assertIn("--config-root", self.text())

    def test_requires_identity_state(self):
        self.assertIn("--identity-root", self.text())

    def test_supports_systemd_root(self):
        self.assertIn("--systemd-root", self.text())

    def test_service_has_runtime_execstart(self):
        s = self.text()
        self.assertIn("ExecStart=", s)
        self.assertIn("runtime", s.lower())

    def test_service_has_dedicated_user_boundary(self):
        s = self.text()
        self.assertIn("User=", s)
        self.assertIn("Group=", s)

    def test_service_has_restart_policy(self):
        self.assertIn("Restart=", self.text())

    def test_service_has_network_dependency(self):
        self.assertIn("network-online.target", self.text())

    def test_service_has_no_git_dependency(self):
        s = self.text()
        self.assertNotIn("git clone", s)
        self.assertNotIn("git checkout", s)

    def test_service_has_no_go_dependency(self):
        s = self.text()
        self.assertNotIn("go build", s)
        self.assertNotIn("go install", s)

    def test_does_not_handle_validator_enrollment(self):
        s = self.text()
        for forbidden in (
            "--validator-private-key",
            "--founder-private-key",
            "hvm-mainnet-identity generate",
            "funding-plan",
        ):
            self.assertNotIn(forbidden, s)

    def test_no_health_gate_in_nip6(self):
        s = self.text()
        for forbidden in (
            "/api/health",
            "peer_count",
            "consensus_height",
        ):
            self.assertNotIn(forbidden, s)

    def fixture(self, root, network="mainnet"):
        root = Path(root)

        install_root = root / "install"
        config_root = root / "config"
        identity_root = root / "identity"
        systemd_root = root / "systemd"

        tag = "v1.0.1-mainnet"
        release = install_root / "releases" / tag
        release.mkdir(parents=True)

        runtime_name = (
            "hashburst-mainnet"
            if network == "mainnet"
            else "hashburst-testnet"
        )

        runtime = release / runtime_name
        runtime.write_text("#!/bin/sh\nexit 0\n")
        runtime.chmod(0o755)

        current = install_root / "current"
        current.symlink_to(Path("releases") / tag)

        digest = subprocess.check_output(
            ["sha256sum", str(runtime)],
            text=True,
        ).split()[0]

        chain = "4735489" if network == "mainnet" else "4735490"

        config_root.mkdir(parents=True)

        data = root / "data" / network
        data.mkdir(parents=True)

        config = config_root / f"{network}.conf"
        config.write_text(
            f"network={network}\n"
            f"chain_id={chain}\n"
            f"release_tag={tag}\n"
            "source_commit="
            "95c1317d5095221b1f0609dac54484c129f513e3\n"
            f"runtime={runtime}\n"
            f"runtime_sha256={digest}\n"
            f"data_dir={data}\n"
        )

        net_identity = identity_root / network
        identity = net_identity / "identity"
        replay = net_identity / "anti-replay"
        evidence = net_identity / "evidence"

        identity.mkdir(parents=True)
        replay.mkdir()
        evidence.mkdir()

        (identity / "public.env").write_text(
            f"network={network}\n"
            f"chain_id={chain}\n"
            "node_id=sandbox-node\n"
            "peer_id=sandbox-peer\n"
            f"tep_public_key={'ab' * 32}\n"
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


        runtime_json = {
            "schema": 1,
            "network": network,
            "node_id": "fixture-node",
            "role": "validator",
            "data_dir": str(config_root / "data" / network),
            "rpc_listen": (
                "127.0.0.1:18019"
                if network == "mainnet"
                else "127.0.0.1:18029"
            ),
            "p2p_listen_ip": "192.0.2.10",
            "p2p_port": (
                31317
                if network == "mainnet"
                else 31318
            ),
            "peer_id": "fixture-peer-id",
            "p2p_key_file": str(
                identity_root / network / "p2p.key"
            ),
            "validator_id": "fixture-validator",
            "consensus_key_file": str(
                identity_root / network / "consensus.key"
            ),
            "genesis_hash": "00" * 32,
            "checkpoint_height": 1,
            "checkpoint_hash": "11" * 32,
            "bootnodes": [
                "/ip4/192.0.2.11/tcp/31317/p2p/fixture-peer"
            ],
            "protocol": {
                "chain_id": int(chain),
            },
        }

        (config_root / f"{network}.json").write_text(
            json.dumps(
                runtime_json,
                sort_keys=True,
                indent=2,
            )
            + chr(10)
        )

        return (
            install_root,
            config_root,
            identity_root,
            systemd_root,
            runtime,
            data,
        )

    def run_service(self, fixture, network="mainnet"):
        install, config, identity, systemd, _, _ = fixture

        return subprocess.run(
            [
                str(SERVICE),
                "--network", network,
                "--install-root", str(install),
                "--config-root", str(config),
                "--identity-root", str(identity),
                "--systemd-root", str(systemd),
                "--service-user", "hvm-test",
                "--service-group", "hvm-test",
            ],
            text=True,
            capture_output=True,
        )

    def test_mainnet_unit_generation(self):
        with tempfile.TemporaryDirectory() as td:
            fixture = self.fixture(td, "mainnet")
            r = self.run_service(fixture)

            self.assertEqual(r.returncode, 0, r.stderr)

            unit = fixture[3] / "hashburst-hvm-mainnet.service"
            self.assertTrue(unit.is_file())

            s = unit.read_text()

            self.assertIn("User=hvm-test", s)
            self.assertIn("Group=hvm-test", s)
            self.assertIn(
                f"ExecStart={fixture[4].resolve()} -config "
                f"{(fixture[1] / 'mainnet.json').resolve()}",
                s,
            )
            self.assertIn(
                "Environment=HASHBURST_CHAIN_ID=4735489",
                s,
            )

            self.assertIn(
                f"Environment=HASHBURST_CONFIG="
                f"{(fixture[1] / 'mainnet.json').resolve()}",
                s,
            )
            self.assertIn(
                f"Environment=HASHBURST_INSTALLER_CONFIG="
                f"{(fixture[1] / 'mainnet.conf').resolve()}",
                s,
            )
            self.assertIn("Restart=on-failure", s)
            self.assertIn("NoNewPrivileges=true", s)
            self.assertIn("ProtectSystem=strict", s)

    def test_testnet_unit_generation(self):
        with tempfile.TemporaryDirectory() as td:
            fixture = self.fixture(td, "testnet")
            r = self.run_service(fixture, "testnet")

            self.assertEqual(r.returncode, 0, r.stderr)

            unit = fixture[3] / "hashburst-hvm-testnet.service"
            self.assertTrue(unit.is_file())

            s = unit.read_text()

            self.assertIn(
                "Environment=HASHBURST_CHAIN_ID=4735490",
                s,
            )
            self.assertIn("HASHBURST_NETWORK=testnet", s)

    def test_generation_is_deterministic(self):
        with tempfile.TemporaryDirectory() as td:
            fixture = self.fixture(td)

            r1 = self.run_service(fixture)
            self.assertEqual(r1.returncode, 0, r1.stderr)

            unit = fixture[3] / "hashburst-hvm-mainnet.service"
            before = unit.read_bytes()

            r2 = self.run_service(fixture)
            self.assertEqual(r2.returncode, 0, r2.stderr)

            self.assertEqual(before, unit.read_bytes())

    def test_runtime_digest_mismatch_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            fixture = self.fixture(td)

            fixture[4].write_text("#!/bin/sh\necho changed\n")
            fixture[4].chmod(0o755)

            r = self.run_service(fixture)

            self.assertNotEqual(r.returncode, 0)
            self.assertIn(
                "installed runtime digest mismatch",
                r.stderr,
            )

    def test_unprepared_identity_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            fixture = self.fixture(td)

            evidence = (
                fixture[2]
                / "mainnet"
                / "evidence"
                / "enrollment.env"
            )

            evidence.write_text(
                evidence.read_text().replace(
                    "enrollment_state=prepared",
                    "enrollment_state=invalid",
                )
            )

            r = self.run_service(fixture)

            self.assertNotEqual(r.returncode, 0)
            self.assertIn(
                "identity enrollment state is not prepared",
                r.stderr,
            )

    def test_unit_mode_0644(self):
        with tempfile.TemporaryDirectory() as td:
            fixture = self.fixture(td)

            r = self.run_service(fixture)
            self.assertEqual(r.returncode, 0, r.stderr)

            unit = fixture[3] / "hashburst-hvm-mainnet.service"

            self.assertEqual(
                oct(unit.stat().st_mode & 0o777),
                "0o644",
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
