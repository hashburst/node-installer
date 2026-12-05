#!/usr/bin/env python3

from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
ENROLLER = ROOT / "bin" / "hb-hvm-enroll"


def make_config(root, network):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)

    if network == "mainnet":
        chain = "4735489"
        runtime = "11" * 32
    else:
        chain = "4735490"
        runtime = "22" * 32

    (root / f"{network}.conf").write_text(
        f"network={network}\n"
        f"chain_id={chain}\n"
        "release_tag=v1.0.1-mainnet\n"
        "source_commit="
        "95c1317d5095221b1f0609dac54484c129f513e3\n"
        f"runtime_sha256={runtime}\n"
        f"runtime=/tmp/{network}\n"
        f"data_dir=/tmp/data/{network}\n"
    )


def command(config, identity, network="mainnet",
            node="node-7", peer="peer-node-7",
            tep="ab" * 32):
    return [
        str(ENROLLER),
        "--network", network,
        "--config-root", str(config),
        "--identity-root", str(identity),
        "--node-id", node,
        "--peer-id", peer,
        "--tep-public-key", tep,
    ]


class EnrollmentContract(unittest.TestCase):

    def text(self):
        self.assertTrue(
            ENROLLER.is_file(),
            "NIP-5 HVM enrollment consumer is missing: bin/hb-hvm-enroll",
        )
        return ENROLLER.read_text()

    def test_enroller_exists(self):
        self.text()

    def test_explicit_network(self):
        s = self.text()
        self.assertIn("--network", s)
        self.assertIn("mainnet", s)
        self.assertIn("testnet", s)

    def test_requires_configuration(self):
        s = self.text()
        self.assertIn("--config-root", s)
        self.assertIn("chain_id", s)

    def test_persistent_identity_boundary(self):
        s = self.text()
        self.assertIn("--identity-root", s)
        self.assertIn("identity", s)

    def test_private_key_boundary(self):
        s = self.text()
        self.assertIn("private", s.lower())
        self.assertIn("public", s.lower())

    def test_anti_replay_state(self):
        self.assertIn("anti-replay", self.text())

    def test_enrollment_evidence(self):
        s = self.text()
        self.assertIn("enrollment", s)
        self.assertIn("evidence", s)

    def test_no_founder_or_validator_key_inputs(self):
        s = self.text()
        for forbidden in (
            "--founder-private-key",
            "--validator-private-key",
            "founder.key",
            "validator.key",
        ):
            self.assertNotIn(forbidden, s)

    def test_no_service_activation(self):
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

    def test_mainnet_enrollment_preparation(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            config = td / "config"
            identity = td / "identity"

            make_config(config, "mainnet")

            r = subprocess.run(
                command(config, identity),
                check=True,
                text=True,
                capture_output=True,
            )

            public = identity / "mainnet/identity/public.env"
            replay = identity / "mainnet/anti-replay/sequence"
            evidence = identity / "mainnet/evidence/enrollment.env"

            self.assertTrue(public.is_file())
            self.assertTrue(replay.is_file())
            self.assertTrue(evidence.is_file())
            self.assertEqual(replay.read_text(), "0\n")

            text = public.read_text()
            self.assertIn("chain_id=4735489", text)
            self.assertIn("node_id=node-7", text)
            self.assertIn("peer_id=peer-node-7", text)
            self.assertIn("tep_public_key=" + ("ab" * 32), text)

            self.assertIn(
                "ENROLLMENT_STATE=PREPARED",
                r.stdout,
            )

    def test_testnet_is_separate(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            config = td / "config"
            identity = td / "identity"

            make_config(config, "mainnet")
            make_config(config, "testnet")

            subprocess.run(
                command(config, identity, "mainnet"),
                check=True,
                capture_output=True,
            )

            subprocess.run(
                command(
                    config,
                    identity,
                    "testnet",
                    node="node-7-testnet",
                    peer="peer-node-7-testnet",
                    tep="cd" * 32,
                ),
                check=True,
                capture_output=True,
            )

            self.assertTrue(
                (identity / "mainnet/identity/public.env").is_file()
            )
            self.assertTrue(
                (identity / "testnet/identity/public.env").is_file()
            )

    def test_identity_is_idempotent(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            config = td / "config"
            identity = td / "identity"

            make_config(config, "mainnet")
            cmd = command(config, identity)

            subprocess.run(cmd, check=True, capture_output=True)

            before = (
                identity / "mainnet/identity/public.env"
            ).read_bytes()

            subprocess.run(cmd, check=True, capture_output=True)

            after = (
                identity / "mainnet/identity/public.env"
            ).read_bytes()

            self.assertEqual(before, after)

    def test_identity_replacement_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            config = td / "config"
            identity = td / "identity"

            make_config(config, "mainnet")

            subprocess.run(
                command(config, identity),
                check=True,
                capture_output=True,
            )

            r = subprocess.run(
                command(
                    config,
                    identity,
                    node="different-node",
                ),
                text=True,
                capture_output=True,
            )

            self.assertNotEqual(r.returncode, 0)
            self.assertIn(
                "refusing to replace existing stable node identity",
                r.stderr,
            )

    def test_invalid_tep_key_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            config = td / "config"
            identity = td / "identity"

            make_config(config, "mainnet")

            r = subprocess.run(
                command(config, identity, tep="abcd"),
                text=True,
                capture_output=True,
            )

            self.assertNotEqual(r.returncode, 0)

    def test_chain_mismatch_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            config = td / "config"
            identity = td / "identity"

            make_config(config, "mainnet")

            p = config / "mainnet.conf"
            p.write_text(
                p.read_text().replace(
                    "chain_id=4735489",
                    "chain_id=4735490",
                )
            )

            r = subprocess.run(
                command(config, identity),
                text=True,
                capture_output=True,
            )

            self.assertNotEqual(r.returncode, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
