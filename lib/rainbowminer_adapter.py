"""Conservative legacy setup adapter; never regenerate Config or credentials."""
from copy import deepcopy

def render_setup(old, intent, *, worker_alias, credential_ref, algorithms):
    if not isinstance(old, dict) or old.get("WorkerName") != worker_alias:
        raise ValueError("legacy worker binding mismatch")
    if intent["credential_ref"] != credential_ref or intent["algorithm"] not in algorithms:
        raise ValueError("local provisioning policy mismatch")
    config = old.get("Config")
    if not isinstance(config, dict) or not isinstance(config.get("Pools"), list):
        raise ValueError("unsupported RainbowMiner setup schema")
    if intent["pool"] not in config["Pools"]:
        raise ValueError("pool not previously configured")
    new = deepcopy(old)
    new["Config"]["Pools"] = [intent["pool"]]
    return new
