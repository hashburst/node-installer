#!/usr/bin/env python3

import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]

JSON_PATH = ROOT / "distribution" / "HASHBURST-FINAL-ECOSYSTEM-ACCEPTANCE.json"
DOC_PATH = ROOT / "docs" / "distribution" / "HASHBURST-FINAL-ECOSYSTEM-ACCEPTANCE.md"

EXPECTED_RUNTIME = (
    "180c95e92d150cec96e08fc03a938e3c3bd6f903a7e08666df1ffcc6c3a6f296"
)
EXPECTED_SOURCE = "95c1317d5095221b1f0609dac54484c129f513e3"
EXPECTED_E5 = "c4bc344b99a694d3ee88eb21a4f5670fd91c48af"
EXPECTED_E8 = "b6d1b4f001bb00d925a343044f8f988d01bf5aeb"
EXPECTED_CHAIN_DEC = 4735489
EXPECTED_CHAIN_HEX = "0x484201"
EXPECTED_CLIENT = "HashBurst/HVM-Network/EVM-Cancun"

ALLOWED_FILES = {
    "distribution/HASHBURST-FINAL-ECOSYSTEM-ACCEPTANCE.json",
    "docs/distribution/HASHBURST-FINAL-ECOSYSTEM-ACCEPTANCE.md",
    "tests/test_f5_final_ecosystem_acceptance.py",
}


def fail(message: str) -> None:
    print(f"F5_VALIDATOR_FAIL={message}")
    sys.exit(1)


def require(condition: bool, message: str) -> None:
    if not condition:
        fail(message)


require(JSON_PATH.is_file(), "JSON_MISSING")
require(DOC_PATH.is_file(), "DOC_MISSING")

data = json.loads(JSON_PATH.read_text(encoding="utf-8"))
doc = DOC_PATH.read_text(encoding="utf-8")

require(
    data.get("schema") == "hashburst-final-ecosystem-acceptance-v1",
    "SCHEMA",
)
require(data.get("phase") == "F5", "PHASE")
require(data.get("acceptance_status") == "CLOSED_ACCEPTED", "STATUS")

phase_e = data["phase_e"]
require(phase_e["status"] == "CLOSED", "PHASE_E_STATUS")
require(
    phase_e["e5_component_release_manifest_commit"] == EXPECTED_E5,
    "E5_SHA",
)
require(
    phase_e["e8_ecosystem_release_index_commit"] == EXPECTED_E8,
    "E8_SHA",
)

require(data["f1"]["status"] == "PASS", "F1")
require(data["f1"]["classification"] == "CLOSED", "F1_CLASS")

f2 = data["f2"]
require(f2["status"] == "PASS", "F2")
require(f2["classification"] == "CLOSED_ACCEPTED", "F2_CLASS")
require(f2["federation_hosts_expected"] == 4, "F2_EXPECTED")
require(f2["federation_hosts_accepted"] == 4, "F2_ACCEPTED")

for key in (
    "runtime_identity_4of4",
    "service_active_enabled_4of4",
    "local_api_topology_4of4",
    "p2p_listener_4of4",
    "private_key_boundary_4of4",
    "federation_runtime_4of4",
):
    require(f2[key] is True, f"F2_{key}")

for key in (
    "service_mutation",
    "config_mutation",
    "deployment_executed",
    "private_key_access",
):
    require(f2[key] is False, f"F2_BOUNDARY_{key}")

hvm = data["hvm"]
require(hvm["release"] == "v1.0.1-mainnet", "HVM_RELEASE")
require(hvm["source_commit"] == EXPECTED_SOURCE, "HVM_SOURCE")
require(hvm["runtime_sha256"] == EXPECTED_RUNTIME, "HVM_RUNTIME")
require(hvm["chain_id_decimal"] == EXPECTED_CHAIN_DEC, "CHAIN_DEC")
require(hvm["chain_id_hex"] == EXPECTED_CHAIN_HEX, "CHAIN_HEX")
require(hvm["client_identity"] == EXPECTED_CLIENT, "CLIENT")

f3 = data["f3"]
require(f3["status"] == "PASS", "F3")
require(f3["classification"] == "CLOSED_ACCEPTED", "F3_CLASS")

for key in (
    "public_https_reachability",
    "chain_id_acceptance",
    "client_identity_acceptance",
    "public_chain_liveness",
    "public_block_read",
    "public_rpc_repeatability",
):
    require(f3[key] is True, f"F3_{key}")

f4 = data["f4"]
require(f4["status"] == "PASS", "F4")
require(f4["classification"] == "CLOSED_CLASSIFIED", "F4_CLASS")

components = f4["components"]

node = components["hashburst_node_v0.1.0-rc2"]
require(node["classification"] == "KEEP_RC", "NODE_CLASS")
require(node["stable"] is False, "NODE_STABLE")
require(node["mainnet"] is False, "NODE_MAINNET")
require(node["production_apply"] is False, "NODE_PRODUCTION")
require(node["permanent_apply"] is False, "NODE_PERMANENT")
require(node["promotion_executed"] is False, "NODE_PROMOTION")

require(
    components["mining_accelerator_ai1"]["classification"]
    == "SEPARATE_RELEASE_TRACK",
    "AI1_CLASS",
)
require(
    components["mining_accelerator_ai1"]["promotion_executed"] is False,
    "AI1_PROMOTION",
)

require(
    components["hb_files_private_ipfs"]["classification"]
    == "INTEGRATED_CAPABILITY",
    "HBFILES_CLASS",
)
require(
    components["hb_files_private_ipfs"]["autonomous_e8_release"] is False,
    "HBFILES_RELEASE",
)

require(
    components["replication"]["classification"]
    == "INTEGRATED_CAPABILITY_FAIL_CLOSED",
    "REPLICATION_CLASS",
)
require(
    components["replication"]["automatic_global_enablement"] is False,
    "REPLICATION_ENABLEMENT",
)

boundaries = data["boundaries"]

for key in (
    "retroactive_f1_f3_blocker",
    "runtime_mutation",
    "federation_mutation",
    "webapp_mutation",
    "phase_c_mutation",
    "release_promotion",
    "private_key_access",
    "historical_unsigned_tags_resigned",
):
    require(boundaries[key] is False, f"BOUNDARY_{key}")

security = data["security_follow_up"]
require(
    security["historical_test_token_reference_detected"] is True,
    "SECURITY_REFERENCE",
)
require(
    security["secret_value_reproduced_in_this_record"] is False,
    "SECRET_REPRODUCTION",
)
require(
    security["final_acceptance_blocker"] is False,
    "SECURITY_BLOCKER",
)

final = data["final_acceptance"]
require(final["ecosystem_release_binding"] == "PASS", "FINAL_RELEASE")
require(final["production_federation"] == "PASS", "FINAL_FEDERATION")
require(final["public_ecosystem_surface"] == "PASS", "FINAL_PUBLIC")
require(
    final["residual_component_classification"] == "PASS",
    "FINAL_RESIDUAL",
)
require(final["status"] == "CLOSED_ACCEPTED", "FINAL_STATUS")

# Documentation must contain the authoritative immutable identifiers.
for marker in (
    EXPECTED_RUNTIME,
    EXPECTED_SOURCE,
    EXPECTED_E5,
    EXPECTED_E8,
    str(EXPECTED_CHAIN_DEC),
    EXPECTED_CHAIN_HEX,
    EXPECTED_CLIENT,
    "KEEP_RC",
    "SEPARATE_RELEASE_TRACK",
    "INTEGRATED_CAPABILITY",
    "INTEGRATED_CAPABILITY_FAIL_CLOSED",
    "CLOSED_ACCEPTED",
):
    require(marker in doc, f"DOC_MARKER_{marker}")

# Fail if the F5 record appears to contain common credential assignments.
combined = JSON_PATH.read_text(encoding="utf-8") + "\n" + doc

credential_patterns = (
    r"(?i)\b(api[_ -]?token|access[_ -]?token|password|passwd|private[_ -]?key)"
    r"\s*[:=]\s*[\"']?[A-Za-z0-9+/=_-]{16,}",
)

for pattern in credential_patterns:
    require(
        re.search(pattern, combined) is None,
        "POTENTIAL_SECRET_IN_F5_RECORD",
    )

# Diff scope guard: only the three F5 files may differ from the base.
base = data["base_main_commit"]

proc = subprocess.run(
    ["git", "-C", str(ROOT), "diff", "--name-only", base, "--"],
    check=True,
    text=True,
    stdout=subprocess.PIPE,
)

changed = {line.strip() for line in proc.stdout.splitlines() if line.strip()}

# Untracked files do not appear in git diff until staged, so add them.
proc = subprocess.run(
    [
        "git",
        "-C",
        str(ROOT),
        "ls-files",
        "--others",
        "--exclude-standard",
    ],
    check=True,
    text=True,
    stdout=subprocess.PIPE,
)

changed.update(
    line.strip()
    for line in proc.stdout.splitlines()
    if line.strip()
)

require(changed == ALLOWED_FILES, f"DIFF_SCOPE_{sorted(changed)}")

print("F5_SCHEMA_VALIDATION=PASS")
print("F5_PHASE_E_BINDING=PASS")
print("F5_F1_BINDING=PASS")
print("F5_F2_FEDERATION_BINDING=PASS")
print("F5_HVM_RUNTIME_BINDING=PASS")
print("F5_F3_PUBLIC_BINDING=PASS")
print("F5_F4_CLASSIFICATION_BINDING=PASS")
print("F5_NODE_RC_NON_PROMOTION=PASS")
print("F5_BOUNDARY_VALIDATION=PASS")
print("F5_SECRET_REPRODUCTION_GUARD=PASS")
print("F5_DIFF_SCOPE_GUARD=PASS")
print("F5_FINAL_ECOSYSTEM_ACCEPTANCE_VALIDATOR=PASS")
