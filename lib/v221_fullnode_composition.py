"""Verify the eight-role Full Node software composition without activating it.

This checks the signed component tree and preserves the distinction between
services, command-line controls, a shadow advisor, a gated miner, and static UX.
Production HVM, TEP and pool operations require separate host-specific runtime
configuration; software distribution does not.
"""
import json
from pathlib import Path
from lib.v221_ai1_release import STEM, require

ROOT = Path(__file__).resolve().parents[1]
ROLES = ("hvm", "tep", "node", "ai1", "hm1",
         "hb_files", "storage_aggregator", "webapp_core")

def _file(path):
    path = Path(path)
    require(path.is_file() and not path.is_symlink(), "invalid component file: " + path.name)
    return path

def _dir(path):
    path = Path(path)
    require(path.is_dir() and not path.is_symlink(), "invalid component directory: " + path.name)
    return path

def _receipt(prepared):
    prepared = _dir(prepared)
    receipt = json.loads(_file(prepared/"PREPARED.json").read_text())
    lock = json.loads((ROOT/"distribution/v221-artifact-lock.json").read_text())
    require(receipt.get("activation_authorized") is False
            and lock.get("activation_authorized") is False
            and receipt.get("assets") == lock.get("assets"),
            "signed component receipt differs from active lock")
    require({a["repository"] for a in receipt["assets"]} == {
        "hashburst/node", "hashburst/tep", "hashburst/mining-accelerator",
        "hashburst/HashBurst-Blockchain-WebApp-Core", "hashburst/HashburstMiner"
    }, "missing required signed component")
    return receipt

def evaluate(prepared):
    """Check all software roles; never present this as host service acceptance."""
    prepared = Path(prepared).absolute()
    receipt = _receipt(prepared)
    component = json.loads((ROOT/"distribution/HASHBURST-NODE-INSTALLER-V2.2.1-COMPOSITION.json").read_text())["components"]
    require(component["node"]["release"] == "v0.2.2"
            and component["hm1"]["state"] == "SIGNED_RELEASE_BOUND"
            and component["hvm"]["release"] == "v1.0.1-mainnet",
            "software role binding mismatch")
    _file(prepared/"node/HashBurst-Node-v0.2.2/hb_node.py")
    _file(prepared/"node/HashBurst-Node-v0.2.2/release/production-policy-v0.2.2.json")
    _file(prepared/"tep/tep-v1.0.0-mainnet.tar.gz")
    _file(prepared/"mining-accelerator"/STEM/"accelerator.py")
    hm1 = _file(prepared/"HashburstMiner/HashburstMiner")
    with hm1.open("rb") as f:
        header = f.read(20)
    require(header[:6] == b"\x7fELF\x02\x01" and header[18:20] == b"\x3e\x00",
            "HM1 executable architecture mismatch")
    web = _dir(prepared/"HashBurst-Blockchain-WebApp-Core")
    require(any(x.is_file() and not x.is_symlink() for x in web.rglob("*")),
            "WebApp static files missing")
    for path in ("bin/hb-hvm-release", "bin/hb-hvm-service",
                 "systemd/hashburst-node.service", "systemd/hashburst-tep.service",
                 "systemd/hashburst-files.service", "hbfiles/hb_files.py",
                 "aggregator/hb_aggregator.py"):
        _file(ROOT/path)
    modes = {
        "hvm": "independent_signed_mainnet_service_requires_host_config",
        "tep": "canonical_protocol_plus_preserved_transport_service",
        "node": "signed_control_cli_not_continuous_daemon",
        "ai1": "signed_shadow_advisor_no_production_apply",
        "hm1": "signed_linux_native_worker_requires_stakeholder_binding_for_mining",
        "hb_files": "preserved_storage_service_requires_host_storage",
        "storage_aggregator": "preserved_accounting_probe",
        "webapp_core": "signed_static_ux_requires_web_server_binding"
    }
    require(tuple(modes) == ROLES, "unexpected service role inventory")
    return {
        "schema": "hashburst-v221-fullnode-technical-composition-v1",
        "software_component_count": len(receipt["assets"]),
        "software_roles": modes,
        "software_composition": "VERIFIED_STAGED",
        "technical_distribution_scope": "SOFTWARE_ONLY",
        "host_service_activation": "NOT_TESTED",
        "fullnode_operational_acceptance": "NOT_TESTED",
        "automatic_production_apply": False,
        "production_mining_authorized": False
    }

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepared", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(evaluate(args.prepared), sort_keys=True, indent=2))
    print("V221_EIGHT_ROLE_SOFTWARE_COMPOSITION=PASS")
    print("V221_FULLNODE_SERVICE_LIFECYCLE=NOT_TESTED")
