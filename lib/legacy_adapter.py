"""Read-only migration discovery; never executes legacy code."""
import pathlib

ROOTS = ("/usr/local/bin/hb", "/usr/local/bin/hashburst")
FILES = ("configs/this_machine.json", "configs/common_data.json",
         "configs/load_balancer.json", "configs/routines.json",
         "RainbowMiner/setup.json", "RainbowMiner/Config")
FAMILIES = ("fbc","mcm","mcmsummus","smcm","tow","tow2","freeInstall")

def discover(base="/"):
    base = pathlib.Path(base)
    found = []
    for name in ROOTS:
        root = base / name.lstrip("/")
        if root.exists() or root.is_symlink():
            found.append({"root": name, "symlink": root.is_symlink(),
                          "present": [f for f in FILES if (root/f).exists()]})
    return {"roots": found, "inventory_complete": False,
            "activation_authorized": False}

def plan(matrix, mode, evidence):
    if matrix.get("schema") != "hashburst-legacy-migration-matrix-v1":
        raise ValueError("unsupported matrix")
    route = next((r for r in matrix["routes"] if r["mode"] == mode), None)
    if route is None:
        raise ValueError("unknown mode")
    missing = [k for k in route["requires"] if evidence.get(k) is not True]
    return {"mode": mode, "decision": "HOLD" if missing else "PLAN_READY",
            "missing": missing, "activation_authorized": False,
            "note": "Caller assertions are planning inputs, not verified evidence."}
