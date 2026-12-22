"""Verify the exact rebuilt unsigned Node candidate; no policy or binding writes."""
import argparse
from pathlib import Path
from lib import v221_ai1_release as ai1

ROOT=Path(__file__).resolve().parents[1]
CANDIDATE="HashBurst-Node-v0.2.2-candidate.tar.gz"
NAMES={CANDIDATE,"manifest.json","provenance.json","sbom.cdx.json"}

def verify(directory):
    directory=Path(directory)
    pending=ai1.load_json((ROOT/"distribution/v221-node-successor-candidate.json").read_bytes())
    lock=ai1.load_json((ROOT/"distribution/v221-artifact-lock.json").read_bytes())
    active=[a for a in lock["assets"] if a["repository"]=="hashburst/node"]
    ai1.require(len(active)==1 and active[0]["tag"]==pending["candidate_release"]=="v0.2.2"
                and active[0]["sha256"]=="1d2a382b8ddaedd18cdd0455dfc10e8ce2fa22ded7aead3a364431e41306c836"
                and active[0]["source_commit"]=="2a92da168bd64a274aa5fe0bdd34c351d441c424"
                and lock["activation_authorized"] is False
                and active[0]["state"]=="signed_release_published"\n                and pending["binding_state"]=="HOLD_UNSIGNED_CANDIDATE"
                and pending["signed"] is pending["activation_authorized"] is pending["automatic_production_apply"] is False
                and pending["release_readiness"]["decision"]=="HOLD"
                and pending["release_readiness"]["scope"]=="TECHNICAL_DISTRIBUTION_ONLY"
                and pending["release_readiness"]["requires_stakeholder_proofs_or_foundation_terms"] is False
                and pending["production_operation_readiness"]["required_for_technical_distribution"] is False
                and pending["production_operation_readiness"]["activation_authorized"] is False
                and pending["candidate_runtime_evidence"]["NODE_V022_CANDIDATE_RELEASE_SIGNATURE"]=="NOT_AUTHORIZED_NOT_TESTED",
                "candidate or active binding policy mismatch")
    pins=pending["candidate_package_sha256"]
    ai1.require(set(pins)==NAMES and directory.is_dir() and not directory.is_symlink()
                and {p.name for p in directory.iterdir()}==NAMES|{"SHA256SUMS"},
                "unexpected unsigned candidate inventory")
    contents={name:ai1.read_file(directory/name) for name in NAMES}
    ai1.require(all(ai1.sha(raw)==pins[name] for name,raw in contents.items()),"candidate byte digest mismatch")
    sums="".join(pins[n]+"  "+n+"\n" for n in sorted(NAMES)).encode()
    ai1.require(ai1.read_file(directory/"SHA256SUMS")==sums,"candidate checksum inventory mismatch")
    manifest=ai1.load_json(contents["manifest.json"])
    provenance=ai1.load_json(contents["provenance.json"])
    ai1.require(manifest=={"schema":"hashburst-node-candidate-manifest-v1","release":"v0.2.2",
        "source_commit":pending["candidate_source_commit"],"artifact":CANDIDATE,"sha256":pins[CANDIDATE],
        "size":len(contents[CANDIDATE]),"signed":False,"public_distribution_authorized":False,
        "automatic_production_apply":False}, "candidate manifest mismatch")
    ai1.require(provenance=={"schema":"hashburst-node-candidate-provenance-v1",
        "source_repository":"https://github.com/hashburst/node","source_commit":pending["candidate_source_commit"],
        "source_tree":pending["candidate_source_tree"],"builder":"tools/build_v022_candidate.py",
        "artifact_sha256":pins[CANDIDATE],"sbom_sha256":pins["sbom.cdx.json"],"signed":False},
        "candidate provenance mismatch")
    return {"candidate_bytes_verified":True,"release_decision":"HOLD",
            "technical_release_scope":"TECHNICAL_DISTRIBUTION_ONLY",
            "stakeholder_proofs_required_for_distribution":False,
            "production_operation_decision":"NOT_EVALUATED",
            "signed":False,"automatic_production_apply":False,"installer_binding_changed":True}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--candidate",required=True,type=Path)
    a=p.parse_args()
    verify(a.candidate)
    print("R4_NODE_V022_REPRODUCIBLE_UNSIGNED_CANDIDATE_BYTES=PASS")
    print("R4_NODE_V022_RELEASE_READINESS=HOLD")
