"""New end-to-end boundary: genuine AI1 artifact and native HM1, loopback only.

All registration, payout-evidence, market and history data and pool peers are
disposable fixtures. This is not a productive-mining or account-ownership test.
"""
import contextlib
import copy
import os
import secrets
import signal
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

from lib.hm1_adapter import NativeRuntime, linux_process_identity, read_config
from tests.hm1_real_runtime_acceptance import diagnostics, pool
from tests.test_foundation_hm1_adapter import fixture
from tests.test_r3_cryptomining_hm1 import Case


def exercise(binary, cache, *, acknowledge_candidate):
    with tempfile.TemporaryDirectory() as temp, contextlib.ExitStack() as stack:
        root = Path(temp)
        first = stack.enter_context(pool(respond=True))
        second = stack.enter_context(pool(respond=acknowledge_candidate))
        with socket.socket() as probe:
            probe.bind(("127.0.0.1",0))
            port = probe.getsockname()[1]
        config,_,_ = fixture(port,secrets.token_hex(24),urls=(first[0],second[0]),algorithm="rx/0")
        config["cpu"]["rx"] = [-1]
        config["randomx"]["mode"] = "light"
        config["colors"] = False
        config["log-file"] = str(root/"native-private.log")
        case = Case(root,cache,config)
        # Actual release CLI produced a fresh recommendation from the isolated
        # historical fixture. It was sealed; an independent intent is signed.
        plan = case.plan()
        assert plan["intent_fields"]["pool"] == "ViaBTC"
        assert plan["activation_authorized"] is False
        before = case.target.read_bytes()
        with (root/"miner.log").open("wb") as out:
            proc = subprocess.Popen([str(binary),"-c",str(case.target)],stdout=out,stderr=out,
                                    start_new_session=True)
            try:
                identity = lambda: linux_process_identity(proc.pid,binary,case.target)
                initial = identity()
                runtime = NativeRuntime(identity,timeout=20)
                runtime.bind()
                assert runtime.acknowledge(root,case.target)["healthy"] and first[1].is_set()
                if acknowledge_candidate:
                    result = case.apply(plan,runtime)
                    assert result["phase"] == "committed"
                    expected = copy.deepcopy(config)
                    expected["pools"][0]["enabled"] = False
                    expected["pools"][1]["enabled"] = True
                    assert read_config(root,case.target) == expected
                    expected_endpoint = second[0]
                else:
                    try:
                        case.apply(plan,runtime)
                    except RuntimeError as err:
                        assert "acknowledgement timed out" in str(err)
                    else:
                        raise AssertionError("unacknowledged official AI1 route committed")
                    assert case.target.read_bytes() == before
                    expected_endpoint = first[0]
                assert second[1].is_set() and not any(peer[2].is_set() for peer in (first,second))
                assert identity() == initial
                result = runtime.sample(read_config(root,case.target))
                assert result["healthy"] and result["endpoint"] == expected_endpoint and result["accepted"] == 0
                assert not (root/".hb-intents/runtime-pending").exists()
            except Exception:
                diagnostics(root,(first,second),proc)
                raise
            finally:
                if proc.poll() is None:
                    os.killpg(proc.pid,signal.SIGTERM)
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    os.killpg(proc.pid,signal.SIGKILL)
                    proc.wait()


def main(binary, cache):
    assert socket.if_nameindex() == [(1,"lo")], "loopback-only network namespace required"
    binary, cache = Path(binary).resolve(strict=True), Path(cache).resolve(strict=True)
    exercise(binary,cache,acknowledge_candidate=True)
    exercise(binary,cache,acknowledge_candidate=False)
    print("R3_ISOLATED_OFFICIAL_AI1_SIGNED_WORKER_HM1=PASS")
    print("R3_ISOLATED_OFFICIAL_AI1_TRANSACTION_ROLLBACK=PASS")
    print("R3_PRODUCTION_ACCOUNT_AND_PAYOUT_OWNERSHIP=NOT_TESTED")


if __name__ == "__main__":
    main(sys.argv[1],sys.argv[2])
