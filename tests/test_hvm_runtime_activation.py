import hashlib
import json
import pathlib
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
CONFIGURE = ROOT / "bin" / "hb-hvm-configure"
SERVICE = ROOT / "bin" / "hb-hvm-service"


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def run(*args):
    return subprocess.run(
        [str(x) for x in args],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


def write_release(root):
    install = root / "install"
    release = install / "releases" / "v1.0.1-mainnet"
    release.mkdir(parents=True)

    mainnet = b"mainnet-runtime"
    testnet = b"testnet-runtime"

    (release / "hashburst-mainnet").write_bytes(mainnet)
    (release / "hashburst-testnet").write_bytes(testnet)
    (release / "hvm-mainnet-evm-gateway").write_bytes(
        b"gateway-runtime"
    )

    (release / "hashburst-mainnet").chmod(0o755)
    (release / "hashburst-testnet").chmod(0o755)

    commit = "95c1317d5095221b1f0609dac54484c129f513e3"

    (release / "SOURCE_COMMIT").write_text(
        commit + chr(10)
    )

    seal_lines = [
        "TAG=v1.0.1-mainnet",
        "SOURCE_COMMIT=" + commit,
        "RUNTIME_SHA256=" + sha256(mainnet),
        "VERIFIED=yes",
    ]

    (release / "NIP2-VERIFIED").write_text(
        chr(10).join(seal_lines) + chr(10)
    )

    (install / "current").symlink_to(
        pathlib.Path("releases") / "v1.0.1-mainnet"
    )

    return install, release


def runtime_config(network="mainnet", chain_id=4735489):
    # This is deliberately a shape fixture, not production consensus data.
    return {
        "schema": 1,
        "network": network,
        "node_id": "fixture-node",
        "role": "validator",
        "data_dir": "/var/lib/hashburst-hvm-mainnet",
        "rpc_listen": "127.0.0.1:18019",
        "p2p_listen_ip": "192.0.2.10",
        "p2p_port": 31317,
        "peer_id": "fixture-peer-id",
        "p2p_key_file": "/etc/hashburst-hvm-mainnet/p2p.key",
        "validator_id": "fixture-validator",
        "consensus_key_file": "/etc/hashburst-hvm-mainnet/consensus.key",
        "genesis_hash": "00" * 32,
        "checkpoint_height": 1,
        "checkpoint_hash": "11" * 32,
        "bootnodes": [
            "/ip4/192.0.2.11/tcp/31317/p2p/fixture-peer"
        ],
        "protocol": {
            "chain_id": chain_id
        },
    }


class RuntimeActivationTests(unittest.TestCase):

    def configure(self, root, source=None, network="mainnet"):
        install, _ = write_release(root)
        config = root / "config"

        cmd = [
            CONFIGURE,
            "--install-root", install,
            "--config-root", config,
            "--network", network,
        ]

        if source is not None:
            cmd.extend(["--runtime-config-source", source])

        return run(*cmd), install, config

    def test_runtime_json_import_is_byte_identical(self):
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            src = root / "authorized.json"

            raw = (
                json.dumps(
                    runtime_config(),
                    indent=2,
                    sort_keys=True,
                )
                + "\n"
            ).encode()

            src.write_bytes(raw)

            r, _, config = self.configure(root, src)

            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(
                (config / "mainnet.json").read_bytes(),
                raw,
            )

            self.assertIn(
                "runtime_config=",
                r.stdout,
            )
            self.assertIn(
                f"runtime_config_sha256={sha256(raw)}",
                r.stdout,
            )

    def test_wrong_network_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            src = root / "authorized.json"

            src.write_text(
                json.dumps(
                    runtime_config(
                        network="testnet",
                        chain_id=4735490,
                    )
                )
            )

            r, _, config = self.configure(root, src, "mainnet")

            self.assertNotEqual(r.returncode, 0)
            self.assertFalse((config / "mainnet.json").exists())

    def test_wrong_chain_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            src = root / "authorized.json"

            src.write_text(
                json.dumps(
                    runtime_config(chain_id=4735490)
                )
            )

            r, _, config = self.configure(root, src)

            self.assertNotEqual(r.returncode, 0)
            self.assertFalse((config / "mainnet.json").exists())

    def test_unknown_top_level_field_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            src = root / "authorized.json"

            cfg = runtime_config()
            cfg["invented"] = True
            src.write_text(json.dumps(cfg))

            r, _, config = self.configure(root, src)

            self.assertNotEqual(r.returncode, 0)
            self.assertFalse((config / "mainnet.json").exists())

    def test_missing_top_level_field_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            src = root / "authorized.json"

            cfg = runtime_config()
            del cfg["checkpoint_hash"]
            src.write_text(json.dumps(cfg))

            r, _, config = self.configure(root, src)

            self.assertNotEqual(r.returncode, 0)
            self.assertFalse((config / "mainnet.json").exists())

    def test_metadata_only_run_removes_stale_runtime_json(self):
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            src = root / "authorized.json"
            src.write_text(json.dumps(runtime_config()))

            r, install, config = self.configure(root, src)
            self.assertEqual(r.returncode, 0, r.stderr)

            runtime_json = config / "mainnet.json"
            self.assertTrue(runtime_json.exists())

            r = run(
                CONFIGURE,
                "--install-root", install,
                "--config-root", config,
                "--network", "mainnet",
            )

            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertFalse(runtime_json.exists())

    def test_service_requires_runtime_json(self):
        text = SERVICE.read_text()

        self.assertIn(
            'RUNTIME_CONFIG="$CONFIG_ROOT/$NETWORK.json"',
            text,
        )
        self.assertIn(
            'runtime configuration missing:',
            text,
        )

    def test_execstart_binds_required_config_argument(self):
        text = SERVICE.read_text()

        self.assertIn(
            'ExecStart=${RUNTIME} -config ${RUNTIME_CONFIG}',
            text,
        )

        self.assertNotIn(
            '\nExecStart=${RUNTIME}\n',
            text,
        )

    def test_environment_distinguishes_runtime_and_installer_config(self):
        text = SERVICE.read_text()

        self.assertIn(
            'Environment=HASHBURST_CONFIG=${RUNTIME_CONFIG}',
            text,
        )
        self.assertIn(
            'Environment=HASHBURST_INSTALLER_CONFIG=${CONFIG}',
            text,
        )

    def test_service_does_not_activate_systemd(self):
        text = SERVICE.read_text()

        forbidden = (
            "systemctl start",
            "systemctl restart",
            "systemctl enable",
            "systemctl daemon-reload",
        )

        for token in forbidden:
            self.assertNotIn(token, text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
