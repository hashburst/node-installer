"""Separate signed private-host software distribution from connected mainnet activation.

The immutable runtime baseline passed real private-host acceptance. Only an exact
release/evidence overlay may reuse that acceptance. The signer revalidates the
retained private host evidence; CI validates the contract, never a live host.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess

BASE = "450311bdf9ec153687a9bc62a984110728dde7ba"
TREE = "b40fa4a01e2d3f7b6e4b2df0814f1da21adc0767"
RECORD = "distribution/V221-FULLNODE-TECHNICAL-ACCEPTANCE.json"
SCOPE = "PRIVATE_NONPRODUCTIVE_HOST"
OVERLAY = frozenset({RECORD, "lib/v221_technical_release.py", "lib/v221_release_builder.py",
    "lib/v221_release_signing.py", "lib/v221_portable_bootstrap.py",
    "tests/test_v221_technical_release.py", "tests/test_v221_release_builder.py",
    "tests/test_v221_release_signing.py", "tests/test_v221_portable_bootstrap.py",
    ".github/workflows/v221-technical-distribution-gate.yml", ".github/workflows/v221-reproducible-build.yml",
    ".github/workflows/v221-release-signing-contract.yml", ".github/workflows/v221-persistent-bootstrap.yml",
    "docs/foundation/R5-TECHNICAL-DISTRIBUTION-AND-LIVE-ACTIVATION.md"})
STAGE = {"V221_PERSISTENT_HOST_DEPENDENCIES":"PASS", "V221_PERSISTENT_GENERATIONS_STAGED":"PASS"}
PERSISTENT = {
    "V221_PERSISTENT_PRIVATE_SYSTEMD_START_STOP_RESTART":"PASS",
    "V221_PERSISTENT_GENERATION_ROLLBACK":"PASS", "V221_PERSISTENT_IDENTITY_CONTINUITY":"PASS",
    "V221_PREEXISTING_HASHBURST_SYSTEMD_CONTINUITY":"PASS", "V221_PERSISTENT_ACTIVE_ROLES":"7",
    "V221_HM1_AI1_PRODUCTION":"NOT_AUTHORIZED", "V221_HVM_CONNECTED_MAINNET":"NOT_TESTED",
    "V221_TEP_LIVE_FEDERATION":"NOT_TESTED", "V221_FULLNODE_HOST_LIFECYCLE_ACCEPTANCE":"HOLD",
    "PRODUCTION_ACTIVATION":"NO", "V221_PERSISTENT_OPERATION":"PASS"}

def require(ok, message):
    if not ok: raise ValueError(message)

def sha(data): return hashlib.sha256(data).hexdigest()

def canonical(obj): return (json.dumps(obj,sort_keys=True,separators=(",",":"))+"\n").encode()

def declaration():
    return {"schema":"hashburst-v221-technical-distribution-acceptance-v2", "accepted_runtime_commit":BASE,
            "accepted_runtime_tree":TREE, "scope":SCOPE, "isolated_nine_role_lifecycle":"PASS",
            "private_persistent_host_lifecycle":"PASS", "persistent_active_roles":7,
            "hm1_ai1_production":"NOT_AUTHORIZED", "hvm_connected_mainnet":"NOT_TESTED",
            "tep_live_federation":"NOT_TESTED", "fullnode_host_lifecycle_acceptance":"HOLD",
            "automatic_production_apply":False, "production_activation_authorized":False,
            "host_evidence_revalidation_required_at_signer":True}

def git(root,*args): return subprocess.check_output(["git","-C",str(root),*args],timeout=45).strip()

def verify_source(root,commit,record):
    require(record==declaration(),"technical scope declaration mismatch")
    require(re.fullmatch(r"[a-f0-9]{40}",commit) is not None,"exact source commit required")
    require(git(root,"rev-parse","HEAD").decode()==commit and not git(root,"status","--porcelain","--untracked-files=no"),"source checkout mismatch")
    require(git(root,"rev-parse",BASE+"^{tree}").decode()==TREE,"accepted runtime tree mismatch")
    require(subprocess.run(["git","-C",str(root),"merge-base","--is-ancestor",BASE,commit],timeout=45).returncode==0,"accepted runtime is not an ancestor")
    # --no-renames is important: both paths of a rename must be admitted.
    raw=git(root,"diff","--no-renames","--name-only","-z",BASE,commit)
    changed=set(x.decode() for x in raw.split(b"\0") if x)
    require(RECORD in changed and changed<=OVERLAY,"runtime changed after accepted host baseline")
    return True

def manifest_fields(accepted):
    return {"technical_distribution_gate":bool(accepted),
            "private_persistent_host_lifecycle":"PASS" if accepted else "NOT_TESTED",
            "fullnode_host_lifecycle_acceptance":"HOLD" if accepted else "NOT_TESTED",
            "hvm_connected_mainnet":"NOT_TESTED", "tep_live_federation":"NOT_TESTED",
            "distribution_scope":SCOPE if accepted else "UNACCEPTED_CANDIDATE",
            "accepted_runtime_commit":BASE if accepted else None,
            "accepted_runtime_tree":TREE if accepted else None,
            "production_activation_authorized":False}

def private_read(path,limit=4*1024*1024,owner=None):
    path=Path(path)
    require(path.is_absolute() and path.resolve(strict=True)==path,"unsafe private evidence path")
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as f:
        s=os.fstat(f.fileno())
        require(stat.S_ISREG(s.st_mode) and s.st_uid==(os.geteuid() if owner is None else owner) and not s.st_mode & 0o077 and s.st_size<=limit,"private evidence ownership/mode/size")
        data=f.read(limit+1)
    require(len(data)<=limit,"private evidence size exceeded")
    return data

def markers(data,expected):
    found={}
    for line in data.decode().splitlines():
        m=re.fullmatch(r"([A-Z0-9_]+)=([A-Z0-9_]+)",line)
        if m and m[1] in expected: found.setdefault(m[1],set()).add(m[2])
    require(all(found.get(k)=={v} for k,v in expected.items()),"retained host markers missing or conflicting")


def verify_retained_records(stage,acceptance,controller,status,isolated):
    markers(stage,STAGE); markers(acceptance,PERSISTENT)
    require(isolated.get("schema")=="hashburst-v221-isolated-host-evidence-v1" and
            isolated.get("tested_commit")=="7151485510e06492767171b893e4440b17e20184" and
            isolated.get("tested_tree")=="ad8d9c4c3c26c9b8ed0257becba00f105c75756d" and
            isolated.get("isolated_host_lifecycle")=="PASS" and isolated.get("scope")=="ISOLATED_NINE_ROLE_HOST" and
            isolated.get("automatic_production_apply") is False and isolated.get("release_authorized") is False,
            "prior isolated host receipt mismatch")
    from lib.v221_r4_final_evidence import REQUIRED
    require(isolated.get("markers")==REQUIRED,"prior isolated receipt marker mismatch")
    require(controller.get("schema")=="hb-v221-persistent-controller-v1" and controller.get("source_commit")==BASE and
            controller.get("source_origin")=="RETAINED_ACCEPTANCE" and controller.get("phase")=="REMOVED" and
            controller.get("current")=="two" and controller.get("failure")=="WEBAPP_BIND_CONFLICT" and
            controller.get("candidate") is None and controller.get("automatic_production_apply") is False,
            "persistent rollback/stop journal not accepted")
    require(status.get("phase")=="STOPPED" and status.get("generation")=="two" and
            status.get("token")==controller.get("token") and status.get("identity_digest")==controller.get("identity_digest") and
            re.fullmatch(r"[a-f0-9]{64}",controller.get("identity_digest", "")) is not None and
            status.get("active_roles")==0 and status.get("standby_roles")==["hm1","ai1"] and
            status.get("automatic_production_apply") is False,"persistent final runtime status mismatch")


def host_proof(host_source, workspace, isolated_evidence, portable):
    """Revalidate existing files on the signer; no restart, no private bytes exported."""
    from lib import v221_persistent_bootstrap as p
    from lib import v221_portable_bootstrap as bundle
    require(os.geteuid()==0,"root signer required for retained evidence")
    source=Path(host_source); workspace=p.private_root(Path(workspace)); portable=Path(portable)
    require(source.resolve()==source and source.parent==Path("/root") and re.fullmatch(r"HB-R4-PERSISTENT\.[A-Za-z0-9]+",source.name),"dedicated retained source required")
    require(git(source,"rev-parse","HEAD").decode()==BASE and git(source,"rev-parse","HEAD^{tree}").decode()==TREE and
            not git(source,"status","--porcelain","--untracked-files=no"),"retained source SHA/tree mismatch")
    stage=private_read(source/"stage.log"); acceptance=private_read(source/"acceptance.log")
    c_raw=private_read(workspace/"controller.json"); s_raw=private_read(workspace/"root/work/persistent-status.json",owner=65534)
    i_raw=private_read(Path(isolated_evidence)); controller=json.loads(c_raw); status=json.loads(s_raw)
    verify_retained_records(stage,acceptance,controller,status,json.loads(i_raw.splitlines()[0]))
    require(p.sha(workspace/"unit.service")==controller.get("unit_sha256") and
            p.public_inventory(workspace/"root")==controller.get("public_inventory"),"retained staged inventory changed")
    unit=Path("/etc/systemd/system")/p.unit_name(workspace)
    require(not unit.exists() and not unit.is_symlink(),"acceptance unit still installed")
    require(portable.resolve()==portable and portable==source/"public-bootstrap","unsigned portable candidate not bound to retained source")
    archive=portable/bundle.ARCHIVE
    files=bundle.inventory(archive); bundle.public_pins(files)
    # The portable export uses app/one in the original isolated host; the
    # persistent controller stores that same executable under its generation.
    for name,digest in files.items():
        local="app/one/hashburst-mainnet" if name=="app/one/hashburst-mainnet" else name
        require(bundle.sha(workspace/"root"/local)==digest,"portable candidate differs from accepted staged inputs")
    return {"schema":"hashburst-v221-private-technical-host-proof-v1", "accepted_runtime_commit":BASE,
            "scope":SCOPE, "portable_archive_sha256":bundle.sha(archive),
            "private_evidence_sha256":{"stage":sha(stage),"acceptance":sha(acceptance),"controller":sha(c_raw),"status":sha(s_raw),"isolated":sha(i_raw)},
            "production_activation_authorized":False}


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root",type=Path,default=Path(__file__).resolve().parents[1]); ap.add_argument("--commit",required=True)
    ap.add_argument("--host-source",type=Path); ap.add_argument("--host-workspace",type=Path)
    ap.add_argument("--isolated-evidence",type=Path); ap.add_argument("--portable-directory",type=Path)
    a=ap.parse_args(); verify_source(a.root,a.commit,json.loads((a.root/RECORD).read_text()))
    print("V221_TECHNICAL_DISTRIBUTION_SOURCE_SCOPE=PASS")
    inputs=(a.host_source,a.host_workspace,a.isolated_evidence,a.portable_directory)
    if any(inputs):
        require(all(inputs),"all retained host inputs required")
        host_proof(*inputs); print("V221_TECHNICAL_HOST_EVIDENCE=PASS")
    else: print("V221_TECHNICAL_HOST_EVIDENCE=NOT_TESTED_IN_CI")
    print("V221_FULLNODE_HOST_LIFECYCLE_ACCEPTANCE=HOLD")
    print("PRODUCTION_ACTIVATION=NO")

if __name__=="__main__": main()
