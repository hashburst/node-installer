"""Install the official Node package into an isolated runtime namespace."""
import json
import os
from pathlib import Path
import subprocess

def install_node(source, runtime, state):
    source, runtime, state = map(Path, (source, runtime, state))
    policy = json.loads((source / "release/production-policy-v0.2.1.json").read_text())
    required = {"schema": "hashburst-node-production-policy-v1", "release": "v0.2.1",
                "release_status": "accepted", "capability_validated": True,
                "production_apply_eligible": False, "automatic_production_apply": False,
                "public_distribution_authorized": True}
    for key, value in required.items():
        if type(policy.get(key)) is not type(value) or policy[key] != value:
            raise ValueError("Node policy rejected: " + key)
    if os.geteuid() != 0:
        raise PermissionError("root required")
    if not runtime.is_absolute() or not state.is_absolute():
        raise ValueError("absolute paths required")
    runtime, state = runtime.resolve(), state.resolve()
    if runtime == state or runtime in state.parents or state in runtime.parents:
        raise ValueError("runtime and persistent state must be separate absolute paths")
    installer = source / "packaging/install-v0.2.1.sh"
    if not installer.is_file() or installer.is_symlink():
        raise ValueError("official installer missing")
    subprocess.run(["/bin/sh", str(installer.resolve()), str(runtime)], cwd=source,
                   env={"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "HB_NODE_STATE": str(state)}, check=True)
    current = runtime / "current"
    release = runtime / "releases/v0.2.1"
    if not current.is_symlink() or not release.is_dir() or release.is_symlink() or current.resolve(strict=True) != release.resolve(strict=True):
        raise RuntimeError("Node runtime binding failed")
    return runtime / "current"
