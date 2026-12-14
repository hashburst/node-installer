"""Local-only normalization of documented legacy JSON fields."""
import json

def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON field")
        result[key] = value
    return result

def object_at(files, path):
    if path not in files:
        return {}
    value = json.loads(files[path], object_pairs_hook=unique)
    if not isinstance(value, dict):
        raise ValueError("expected configuration object")
    return value

def normalize(files):
    common = object_at(files, "configs/common_data.json")
    setup = object_at(files, "RainbowMiner/setup.json")
    machine = object_at(files, "configs/this_machine.json")
    worker = setup.get("WorkerName")
    if worker is not None and (not isinstance(worker,str) or not worker.strip()):
        raise ValueError("invalid worker alias")
    # Never infer the historical registration API key from a pool API key.
    return dict(schema="hashburst-legacy-import-v1", worker_alias=worker,
                wallet_references={k:common[k] for k in
                    ("mining_wallet","payment_wallet","xmr_wallet") if k in common},
                pool_name=common.get("pool_name"),
                machine_configuration_present=bool(machine),
                registration_key_verified=False, rotation_required=True,
                activation_authorized=False)
