"""Distribution layout recognition, not installed-state authentication."""
from lib.legacy_adapter import FILES

VERSIONS = {
    "fbc": ("3.2.4",),
    "mcm": ("3.0.0","3.0.1","3.0.2","3.1.0","3.1.1","3.2.0","3.2.2","3.2.3","3.2.4","3.2.5"),
    "smcm": ("3.2.0","3.2.1","3.2.3","3.2.4"),
    "tow": ("3.0.0","3.0.1","3.0.2","3.1.0","3.1.1","3.2.0","3.2.2","3.2.3","3.2.4"),
    "freeInstall": ("2.0.0","2.0.1","2.0.2"),
}

def recognize(family, version, root, present):
    if version not in VERSIONS.get(family, ()):
        raise ValueError("unobserved distribution")
    expected_root = "hblite" if family == "freeInstall" else "hb"
    if root != expected_root:
        raise ValueError("unexpected distribution root")
    missing = {"RainbowMiner/Config"}
    if family == "freeInstall":
        missing.update(("RainbowMiner/setup.json","configs/common_data.json",
                        "configs/routines.json","configs/this_machine.json"))
    elif family == "mcm" and version == "3.2.5":
        missing.add("RainbowMiner/setup.json")
    observed = set(FILES) - set(present)
    return dict(schema="hashburst-legacy-distribution-v1",
                layout_matches=observed == missing,
                missing=sorted(observed), expected_missing=sorted(missing),
                provenance_verified=False, installed_state_verified=False,
                activation_authorized=False)
