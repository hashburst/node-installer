#!/usr/bin/env python3
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
CONSUMER = ROOT / "bin" / "hb-hvm-release"

TAG = "v1.0.1-mainnet"
SOURCE = "95c1317d5095221b1f0609dac54484c129f513e3"
TARBALL = "hashburst-v1.0.1-mainnet-linux-amd64.tar.gz"
TARBALL_SHA = "a967cdce557db557d97ad4be74e92d7d577fa4e03aaa2ea2249528dd2dde8214"
RUNTIME_SHA = "180c95e92d150cec96e08fc03a938e3c3bd6f903a7e08666df1ffcc6c3a6f296"
TRUST_SHA = "6ab39d078a95644e8efc569c307a9c373723b871c771d9381440c79aa6b7e10d"
PEM_FILE_SHA = "d5fdc006c8c5e44e89b308e0393cf8bc8da768d9ee236c2996acb989636e957e"


class ProductionReleaseConsumerContract(unittest.TestCase):

    def text(self):
        self.assertTrue(
            CONSUMER.is_file(),
            "NIP-2 production HVM release consumer is missing: bin/hb-hvm-release",
        )
        return CONSUMER.read_text()

    def test_consumer_exists(self):
        self.text()

    def test_release_is_pinned(self):
        s = self.text()
        for value in (
            TAG, SOURCE, TARBALL, TARBALL_SHA,
            RUNTIME_SHA, TRUST_SHA, PEM_FILE_SHA
        ):
            self.assertIn(value, s)

    def test_signed_metadata_contract(self):
        s = self.text()
        for value in (
            "SHA256SUMS",
            "SHA256SUMS.sig",
            "release-ed25519.pub.pem",
            "SOURCE_COMMIT",
            "MANIFEST.json",
            "PROVENANCE.json",
            "SBOM.cdx.json",
        ):
            self.assertIn(value, s)

    def test_crypto_verification_contract(self):
        s = self.text()
        self.assertIn("sha256sum", s)
        self.assertIn("openssl", s)
        self.assertIn("pkeyutl", s)

    def test_stage_only_contract(self):
        s = self.text()
        self.assertIn("--stage-dir", s)

        for forbidden in (
            "systemctl restart",
            "systemctl start",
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


if __name__ == "__main__":
    unittest.main(verbosity=2)
