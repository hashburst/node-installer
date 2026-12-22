"""v2.2.1 HVM signed-release and canonical mainnet systemd binding verifier.

Read-only: does not start, enroll, provision, or modify any HVM service.
HVM NIP2 v2.2.0 tools are preserved unchanged.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

TAG="v1.0.1-mainnet"
SOURCE="95c1317d5095221b1f0609dac54484c129f513e3"
RUNTIME_SHA="180c95e92d150cec96e08fc03a938e3c3bd6f903a7e08666df1ffcc6c3a6f296"
KEY_PEM_SHA="d5fdc006c8c5e44e89b308e0393cf8bc8da768d9ee236c2996acb989636e957e"
KEY_DER_SHA="6ab39d078a95644e8efc569c307a9c373723b871c771d9381440c79aa6b7e10d"
CHAIN_ID=4735489

class BindingHold(ValueError):
    pass

def require(cond, msg):
    if not cond:
        raise BindingHold(msg)

def digest(b):
    return hashlib.sha256(b).hexdigest()

def verified_release(path):
    """Independently verify official Ed25519 signature and *all* listed assets."""
    p=Path(path).resolve(strict=True)
    require(p.is_dir() and not p.is_symlink() and p.name==TAG,"wrong HVM release path")
    anchor=p/"release-ed25519.pub.pem"
    require(anchor.is_file() and not anchor.is_symlink(),"HVM key missing")
    pem=anchor.read_bytes()
    require(digest(pem)==KEY_PEM_SHA,"HVM signer PEM mismatched")
    key=serialization.load_pem_public_key(pem)
    require(isinstance(key,Ed25519PublicKey),"HVM signer key type mismatch")
    der=key.public_bytes(serialization.Encoding.DER,serialization.PublicFormat.SubjectPublicKeyInfo)
    require(digest(der)==KEY_DER_SHA,"HVM signing identity mismatch")
    sums=(p/"SHA256SUMS").read_bytes()
    signature=(p/"SHA256SUMS.sig").read_bytes()
    key.verify(signature,sums)
    names=set()
    for line in sums.decode("ascii").splitlines():
        m=re.fullmatch(r"([a-f0-9]{64})  ([A-Za-z0-9._/-]+)",line)
        require(m is not None,"HVM SHA256SUMS format invalid")
        expected,name=m.groups()
        require(name not in names and not name.startswith("/") and ".." not in name.split("/"),
                "HVM digest inventory path invalid")
        names.add(name)
        file=p/name
        require(file.is_file() and not file.is_symlink() and file.resolve().is_relative_to(p),
                "HVM digest inventory file absent")
        require(digest(file.read_bytes())==expected,"HVM asset digest mismatch: "+name)
    mandatory={"hashburst-mainnet","SOURCE_COMMIT","MANIFEST.json","PROVENANCE.json","SBOM.cdx.json"}
    require(mandatory.issubset(names),"HVM signed inventory incomplete")
    require((p/"SOURCE_COMMIT").read_text().strip()==SOURCE,"HVM signed source mismatch")
    require(digest((p/"hashburst-mainnet").read_bytes())==RUNTIME_SHA,
            "HVM canonical mainnet runtime digest mismatch")
    seal=(p/"NIP2-VERIFIED").read_text()
    for line in (f"TAG={TAG}",f"SOURCE_COMMIT={SOURCE}",f"RUNTIME_SHA256={RUNTIME_SHA}",
                 f"SIGNING_KEY_FILE_SHA256={KEY_PEM_SHA}","VERIFIED=yes"):
        require(line in seal.splitlines(),"HVM NIP2 seal binding missing")
    return {"hvm_software_signing":"PASS", "release":TAG,"runtime_sha256":RUNTIME_SHA,
            "service_started":False,"fullnode_host_lifecycle":"NOT_TESTED"}

def verify_unit_text(unit, runtime, config_path, cfg):
    """Exact unit/Go -config contract; do not treat a unit as a running daemon."""
    runtime=Path(runtime)
    config_path=Path(config_path)
    require(runtime.is_absolute() and config_path.is_absolute(),
            "HVM unit requires absolute runtime and config")
    lines=unit.splitlines()
    starts=[line for line in lines if line.startswith("ExecStart=")]
    require(starts==[f"ExecStart={runtime} -config {config_path}"],
            "HVM unit is not bound to canonical -config runtime")
    require(f"Environment=HASHBURST_CHAIN_ID={CHAIN_ID}" in lines
            and f"Environment=HASHBURST_CONFIG={config_path}" in lines,
            "HVM unit environment network/config mismatch")
    require("NoNewPrivileges=true" in lines and "ProtectSystem=strict" in lines,
            "HVM unit security settings absent")
    require(isinstance(cfg,dict) and cfg.get("schema")==1
            and cfg.get("network")=="mainnet"
            and cfg.get("rpc_listen")=="127.0.0.1:18019"
            and type(cfg.get("p2p_port")) is int and cfg["p2p_port"]==31317,
            "HVM canonical mainnet listeners/schema missing")
    protocol=cfg.get("protocol")
    require(isinstance(protocol,dict)
            and type(protocol.get("chain_id")) is int and protocol["chain_id"]==CHAIN_ID,
            "HVM canonical mainnet chain mismatch")
    require(cfg.get("role") in ("observer","validator")
            and type(cfg.get("checkpoint_height")) is int
            and cfg["checkpoint_height"]>=1,
            "HVM approved non-genesis checkpoint required")
    require(isinstance(cfg.get("node_id"),str) and cfg["node_id"],
            "HVM mainnet node identity absent")
    return {"hvm_canonical_mainnet_unit":"PASS","hvm_service_started":False,
            "hvm_start_stop_rollback":"NOT_TESTED"}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verified-release",type=Path,required=True)
    args=parser.parse_args()
    print(json.dumps(verified_release(args.verified_release),sort_keys=True))
    print("V221_HVM_OFFICIAL_SIGNED_PACKAGE=PASS")
    print("V221_HVM_MAINNET_HOST_LIFECYCLE=NOT_TESTED")
    print("PRODUCTION_ACTIVATION=NO")

if __name__=="__main__":
    main()
