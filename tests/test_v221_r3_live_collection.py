import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from lib import v221_r3_live_collection as collection, v221_ai1_release as ai1
from lib.cryptomining_hm1 import selected_record, commitment


class SourceCollection(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.reg = dict(signature="fixture-registration", apikey="fixture-credential", ai1_identity=[])
        self.rows = [dict(user_id=1, signature=self.reg["signature"],
                          apikey=self.reg["apikey"], hpc=1, node=1)]
        self.wallets = {"XMR": "fixture-payout", "BTC": "fixture-address"}
        self.write("registration.json", self.reg)
        self.capture()

    def write(self, name, data):
        path = self.root / name
        path.write_bytes(ai1.canonical(data))
        path.chmod(0o600)
        return path.read_bytes()

    def capture(self, **overrides):
        rows = self.write("r3-source-rows.json", self.rows)
        wallets = self.write("r3-source-wallet-references.json", self.wallets)
        receipt = dict(schema="hashburst-r3-source-capture-v1", source_kind="verified_backup",
                       capture_id="fixture", consistent_capture=True, wallet_references_reviewed=True,
                       rows_sha256=ai1.sha(rows), wallet_sha256=ai1.sha(wallets))
        receipt.update(overrides)
        self.write("r3-source-receipt.json", receipt)

    def test_existing_consumer_compatibility_and_no_overwrite(self):
        result = collection.prepare(self.root)
        path = self.root / "snapshot.json"
        raw = path.read_bytes()
        record = selected_record(path, self.reg["signature"], self.reg["apikey"])
        self.assertEqual(record["type"], ["hpc", "node"])
        self.assertEqual(record["wallets"], self.wallets)
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(result["production_operation_decision"], "HOLD")
        self.assertEqual(result["technical_release_decision"], "NOT_EVALUATED")
        self.assertFalse(result["source_attestation_verified"])
        self.assertFalse(result["production_account_ownership_verified"])
        with self.assertRaises(FileExistsError):
            collection.prepare(self.root)
        self.assertEqual(path.read_bytes(), raw)

    def rejected(self):
        with self.assertRaises((ValueError, OSError)):
            collection.prepare(self.root)
        self.assertFalse((self.root / "snapshot.json").exists())

    def test_independent_credentials_must_match(self):
        for key in ("signature", "apikey"):
            original = self.rows[0][key]
            self.rows[0][key] = "other"
            self.capture()
            self.rejected()
            self.rows[0][key] = original

    def test_duplicate_source_accounts_and_empty_capture(self):
        self.rows.append(dict(self.rows[0], user_id=2))
        self.capture()
        self.rejected()
        self.rows = []
        self.capture()
        self.rejected()

    def test_unlicensed_and_wrong_license_types(self):
        self.rows[0].update(hpc=0, node=0)
        self.capture()
        self.rejected()
        self.rows[0]["hpc"] = True
        self.capture()
        self.rejected()

    def test_unknown_wallet_shapes_and_empty_wallets(self):
        for value in ({}, {"private_key": "do-not-export"}, {"BTC": {"address": "x"}},
                      {"BTC": "a" * 64}, {"BTC": "two words"}):
            self.wallets = value
            self.capture()
            self.rejected()

    def test_wallet_array_order_multiplicity_and_type_preserved(self):
        self.wallets = {"XMR": ["fixture-second", "fixture-first", "fixture-second"],
                        "BTC": ["fixture-btc"], "LTC": "fixture-single"}
        self.capture()
        result = collection.prepare(self.root)
        record = selected_record(self.root / "snapshot.json", self.reg["signature"], self.reg["apikey"])
        self.assertEqual(record["wallets"], self.wallets)
        self.assertEqual(record["wallets"]["XMR"], self.wallets["XMR"])
        self.assertEqual(record["wallets"]["BTC"], ["fixture-btc"])
        self.assertFalse(result["production_account_ownership_verified"])
        self.assertEqual(result["production_operation_decision"], "HOLD")
        self.assertEqual(result["technical_release_decision"], "NOT_EVALUATED")
        key = b"fixture-binding-key".ljust(32, b"-")
        original = commitment(key, "payout-v1", record["wallets"])
        for changed in (
            dict(self.wallets, XMR=["fixture-first", "fixture-second", "fixture-second"]),
            dict(self.wallets, XMR=["fixture-second", "fixture-first"]),
            dict(self.wallets, BTC="fixture-btc"),
        ):
            self.assertNotEqual(original, commitment(key, "payout-v1", changed))

    def test_wallet_array_refuses_empty_nested_nonstrings_and_secret_like_values(self):
        for value in ([], [""], [1], [True], [None], [["fixture-address"]],
                      [{"address": "fixture-address"}], ["a"*64],
                      ["K" + "a"*51], ["xprv-fixture"], ["two words"],
                      ["fixture-address"] * (collection.MAX_REFERENCES_PER_COIN + 1)):
            self.wallets = {"BTC": value}
            self.capture()
            self.rejected()

    def test_shared_api_key_across_distinct_registrations_stays_hold(self):
        self.wallets = {"XMR": ["fixture-wallet"]}
        self.rows.append(dict(self.rows[0], user_id=2, signature="different-registration"))
        self.capture()
        self.rejected()

    def test_array_receipt_commits_to_exact_order(self):
        self.wallets = {"XMR": ["first-fixture", "second-fixture"]}
        self.capture()
        self.write("r3-source-wallet-references.json", {"XMR": ["second-fixture", "first-fixture"]})
        self.rejected()

    def test_receipt_must_match_and_capture_be_reviewed(self):
        for override in (dict(rows_sha256="0"*64), dict(wallet_sha256="0"*64),
                         dict(source_kind="fixture"), dict(consistent_capture=False),
                         dict(wallet_references_reviewed=False)):
            self.capture(**override)
            self.rejected()

    def test_permissions_symlink_and_duplicate_json_fields(self):
        path = self.root / "r3-source-rows.json"
        path.chmod(0o644)
        self.rejected()
        path.chmod(0o600)
        path.unlink()
        path.symlink_to(self.root / "registration.json")
        self.rejected()
        path.unlink()
        self.capture()
        path.write_bytes(b'[{"signature":"x","signature":"y"}]')
        self.capture(rows_sha256=ai1.sha(b'[{"signature":"x","signature":"y"}]'))
        path.write_bytes(b'[{"signature":"x","signature":"y"}]')
        self.rejected()

    def test_cli_redacts_success_and_failure(self):
        cmd = [sys.executable, str(ai1.ROOT / "bin/hb-v221-r3-live-collect"),
               "--root", str(self.root)]
        for expected in (0, 1):
            proc = subprocess.run(cmd, capture_output=True, check=False)
            self.assertEqual(proc.returncode, expected)
            for value in [self.reg["signature"], self.reg["apikey"], *self.wallets.values()]:
                self.assertNotIn(value.encode(), proc.stdout + proc.stderr)
            if expected == 0:
                self.assertEqual(json.loads(proc.stdout)["production_operation_decision"], "HOLD")
