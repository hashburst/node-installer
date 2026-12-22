"""Materialize version-bound host service units from preserved Installer sources.

This operation stages files only. It never writes /etc/systemd, starts a daemon,
creates credentials or enables a miner. Existing HVM NIP2 service generation
remains the independent signed mainnet runtime path.
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat

from lib import v221_fullnode_composition as composition

ROOT = Path(__file__).resolve().parents[1]
PRESERVED = ("tep", "hbfiles", "aggregator", "replication")

def sha(data):
    return hashlib.sha256(data).hexdigest()

def copy_exact(source, target):
    source = Path(source)
    if source.is_symlink() or not source.is_file():
        raise ValueError("invalid preserved source: " + source.name)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(source.read_bytes())
    target.chmod(0o700 if source.stat().st_mode & stat.S_IXUSR else 0o600)

def copy_tree(source, target):
    source = Path(source)
    if not source.is_dir() or source.is_symlink():
        raise ValueError("preserved component missing")
    for p in sorted(source.rglob("*")):
        if p.is_symlink():
            raise ValueError("preserved component symlink rejected")
        relative = p.relative_to(source)
        if p.is_dir():
            (target/relative).mkdir(parents=True, exist_ok=True)
        elif p.is_file():
            copy_exact(p, target/relative)
        else:
            raise ValueError("preserved component special file rejected")

def template(name):
    source = ROOT/"systemd"/name
    if not source.is_file() or source.is_symlink():
        raise ValueError("unsigned service template rejected")
    return source.read_text()

def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError("service template contract changed: " + old)
    return text.replace(old, new)

def stage(generation):
    generation = Path(generation).absolute()
    if generation.is_symlink() or not generation.is_dir():
        raise ValueError("invalid generation")
    verified = composition.evaluate(generation)
    target = generation/"host-services"
    if target.exists() or target.is_symlink():
        raise ValueError("host services already staged")
    work = generation/"host-services.tmp"
    if work.exists() or work.is_symlink():
        raise ValueError("pending host service staging")
    work.mkdir(mode=0o700)
    try:
        compat = work/"compat"
        compat.mkdir()
        for root in PRESERVED:
            copy_tree(ROOT/root, compat/root)
        copy_exact(ROOT/"bin/hashburst-node", compat/"bin/hashburst-node")
        units = work/"units"
        units.mkdir()
        node = template("hashburst-node.service")
        node = replace_once(node, "ExecStart=/usr/local/bin/hashburst-node",
                            "ExecStart="+str(target/"compat/bin/hashburst-node"))
        tep = template("hashburst-tep.service")
        tep = replace_once(tep, "WorkingDirectory=/opt/hashburst-tep",
                           "WorkingDirectory="+str(target/"compat"))
        tep = replace_once(tep, "ExecStart=/usr/bin/python3 -m tep.hb_tep_runtime",
                           "ExecStart=/usr/bin/python3 -B -m tep.hb_tep_runtime")
        tep = tep.replace("Environment=PYTHONUNBUFFERED=1",
                          "Environment=PYTHONUNBUFFERED=1\nEnvironment=PYTHONPATH="+str(target/"compat"))
        files = template("hashburst-files.service")
        files = replace_once(files, "WorkingDirectory=/opt/hashburst-files",
                             "WorkingDirectory="+str(target/"compat/hbfiles"))
        files = replace_once(files, "ExecStart=/usr/bin/python3 /opt/hashburst-files/hb_files.py --port 8091",
                             "ExecStart=/usr/bin/python3 -B "+str(target/"compat/hbfiles/hb_files.py")+" --port 8091")
        files = replace_once(files, "Environment=PYTHONPATH=/opt/hashburst/replication",
                             "Environment=PYTHONPATH="+str(target/"compat/replication"))
        panel = template("hashburst-files-panel.service")
        panel = replace_once(panel, "WorkingDirectory=/opt/hashburst-files",
                             "WorkingDirectory="+str(target/"compat/hbfiles"))
        panel = replace_once(panel, "ExecStart=/usr/bin/python3 /opt/hashburst-files/hb_files_panel.py",
                             "ExecStart=/usr/bin/python3 -B "+str(target/"compat/hbfiles/hb_files_panel.py"))
        aggregator = (
            "[Unit]\nDescription=HashBurst signed Installer v2.2.1 aggregator probe\n"
            "After=network-online.target\n[Service]\nType=oneshot\n"
            "ExecStart=/usr/bin/python3 -B "+str(target/"compat/aggregator/hb_aggregator.py")+"\n"
            "EnvironmentFile=-/etc/hashburst/env\n"
            "NoNewPrivileges=true\nProtectSystem=strict\nProtectHome=true\n"
            "PrivateTmp=true\n"
        )
        contents = {
            "hashburst-node.service": node,
            "hashburst-tep.service": tep,
            "hashburst-files.service": files,
            "hashburst-files-panel.service": panel,
            "hashburst-aggregator.service": aggregator,
        }
        for name, data in contents.items():
            (units/name).write_text(data)
            (units/name).chmod(0o600)
        report = {
            "schema": "hashburst-v221-version-bound-services-v1",
            "signed_components": verified["software_component_count"],
            "roles": verified["software_roles"],
            "unit_sha256": {name: sha(data.encode()) for name, data in contents.items()},
            "host_services_started": False,
            "hvm_service": "REQUIRES_EXISTING_NIP2_SIGNED_HOST_CONFIG",
            "tep_transport_mode": "PRESERVED_COMPATIBILITY_DAEMON",
            "node_v022_mode": "ON_DEMAND_CONTROL_CLI",
            "hm1_production": "DISABLED_UNTIL_STAKEHOLDER_CONFIG",
            "ai1_production_apply": False,
            "webapp_mode": "STATIC_ASSET_VHOST_REQUIRED",
            "fullnode_operational_acceptance": "NOT_TESTED",
        }
        (work/"SERVICE-COMPOSITION.json").write_text(json.dumps(report, sort_keys=True, indent=2)+"\n")
        os.rename(work, target)
        return report
    except Exception:
        shutil.rmtree(work)
        raise

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--generation", required=True, type=Path)
    args = parser.parse_args()
    stage(args.generation)
    print("V221_VERSION_BOUND_SERVICE_UNITS_STAGED=PASS")
    print("V221_HOST_SERVICES_STARTED=NO")
