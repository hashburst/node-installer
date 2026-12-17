"""Negative readiness/namespace boundaries; not real runtime acceptance."""
import subprocess
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from tests.v221_r4_runtime_coexistence import expect_line, integrated, peer_and_browser


class Boundaries(unittest.TestCase):
    def test_namespace_refusal_before_any_install(self):
        with patch("lib.v221_node_acceptance.socket.if_nameindex", return_value=[(1, "lo"), (2, "eth0")]), \
             patch("lib.v221_node_acceptance.os.geteuid", return_value=0), \
             self.assertRaisesRegex(ValueError, "loopback"):
            integrated("/missing-cache", "/missing-source", "/missing-binary", "runner")

    def test_unprivileged_namespace_refusal_before_browser_import(self):
        with patch("lib.v221_tep_runtime.socket.if_nameindex", return_value=[(1, "lo")]), \
             patch("lib.v221_tep_runtime.os.geteuid", return_value=0), \
             self.assertRaisesRegex(ValueError, "unprivileged"):
            peer_and_browser(Path("/missing-cache"))

    def test_exact_handshake_rejects_wrong_or_missing_marker(self):
        for message, expected in (("READY", True), ("READY_NOT_AUTHORIZED", False), ("", False)):
            with self.subTest(message=message):
                with subprocess.Popen([sys.executable, "-c", "print("+repr(message)+")"],
                                      stdout=subprocess.PIPE, text=True) as child:
                    if expected:
                        expect_line(child, "READY", 5)
                    else:
                        with self.assertRaisesRegex(ValueError, "handshake"):
                            expect_line(child, "READY", 5)
