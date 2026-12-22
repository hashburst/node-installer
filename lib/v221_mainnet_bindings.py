"""Read-only pinned HVM/TEP mainnet interface checks; NOT host acceptance."""
import argparse
import http.client
import json
from pathlib import Path
import re

HVM_SOURCE = "95c1317d5095221b1f0609dac54484c129f513e3"
TEP_SOURCE = "e9b47d28114d2c4dc7d622c1b9f2efbbd8fbbb52"
CHAIN_ID = 4735489

class MainnetHold(ValueError):
    pass

def require(condition, reason):
    if not condition:
        raise MainnetHold(reason)

def check_sources(hvm, tep):
    hvm, tep = Path(hvm), Path(tep)
    main = (hvm/"hvm-network/cmd/hashburst-mainnet/main.go").read_text()
    runner = (hvm/"hvm-network/internal/testnet/run.go").read_text()
    config = (hvm/"hvm-network/internal/testnet/config.go").read_text()
    require('flag.String("config"' in main and 'testnet.PrepareRuntime(c)' in main,
            "HVM mainnet executable changed")
    for item in ('mux.HandleFunc("/health"', '"network": c.Network',
                 '"chain_id": c.Protocol.ChainID', '"config_digest": c.Pin()',
                 '"peer_count": peers', '"finalized_height": finalized'):
        require(item in runner, "HVM application health interface changed: "+item)
    for item in ('c.Protocol.ChainID != 4735489',
                 'c.RPCListen != "127.0.0.1:18019"', 'c.P2PPort != 31317',
                 '/var/lib/hashburst-hvm-mainnet-ingress',
                 '/etc/hashburst-hvm-mainnet-ingress/'):
        require(item in config, "HVM mainnet config changed: "+item)
    genesis = (tep/"src/hashburst_tep/network_genesis.py").read_text()
    require('class ProductionGenesis:' in genesis
            and 'class PersistentGenesisRegistry:' in genesis,
            "TEP production genesis contract changed")
    compat = (tep/"docs/protocol/TEP-TRANSPORT-v2.2-COMPAT.md").read_text()
    require("tep.hb_tep_runtime_v220" in compat, "TEP legacy boundary changed")
    require((tep/"tools/testnet_peer_v040.py").is_file(), "TEP testnet peer missing")
    require(not (tep/"deploy/systemd/hashburst-tep-mainnet.service").exists(),
            "new TEP host service requires a new signed acceptance")
    return {"schema": "hb-v221-mainnet-source-interfaces-v1",
            "hvm_source": HVM_SOURCE, "hvm_source_interface": "PASS",
            "hvm_mainnet_host_lifecycle": "NOT_TESTED",
            "tep_source": TEP_SOURCE, "tep_protocol_source": "PASS",
            "tep_mainnet_host_entrypoint": None, "tep_mainnet_host_lifecycle": "HOLD",
            "fullnode_host_lifecycle": "HOLD",
            "technical_distribution_authorized": False,
            "automatic_production_apply": False}

def hvm_health(health):
    require(isinstance(health, dict), "HVM health must be JSON object")
    require(health.get("ok") is True and health.get("network") == "mainnet"
            and type(health.get("chain_id")) is int and health["chain_id"] == CHAIN_ID,
            "HVM network or chain mismatch")
    for name in ("node_id", "peer_id"):
        require(isinstance(health.get(name), str) and health[name],
                "HVM identity missing: "+name)
    require(health.get("role") in ("observer", "validator"), "HVM role invalid")
    require(isinstance(health.get("config_digest"), str)
            and re.fullmatch(r"[a-f0-9]{64}",health["config_digest"]),
            "HVM config pin missing")
    for field in ("height", "finalized_height", "peer_count"):
        require(type(health.get(field)) is int, "HVM metric invalid: "+field)
    require(health["height"] >= 1
            and 0 <= health["finalized_height"] <= health["height"],
            "HVM has no valid finalized state")
    require(health["peer_count"] > 0 and health.get("p2p_enabled") is True
            and health.get("reactor_status_fresh") is True, "HVM runtime unhealthy")
    return {"application_health":"PASS", "signed_package":"NOT_VERIFIED",
            "start_stop_rollback":"NOT_TESTED"}

def probe_hvm():
    c=http.client.HTTPConnection("127.0.0.1",18019,timeout=3)
    try:
        c.request("GET","/health")
        response=c.getresponse()
        require(response.status == 200,"HVM HTTP health status mismatch")
        b=response.read(65537)
        require(len(b) <= 65536,"HVM HTTP health size boundary")
        return hvm_health(json.loads(b))
    finally:
        c.close()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--hvm-source",type=Path,required=True)
    p.add_argument("--tep-source",type=Path,required=True)
    p.add_argument("--probe-hvm-loopback",action="store_true")
    args=p.parse_args()
    report=check_sources(args.hvm_source,args.tep_source)
    if args.probe_hvm_loopback:
        try:
            report["hvm_application_probe"]=probe_hvm()
        except (OSError,ValueError,TimeoutError) as e:
            report["hvm_application_probe"]={"status":"HOLD","error":type(e).__name__}
    print(json.dumps(report,sort_keys=True))
    print("V221_HVM_MAINNET_SOURCE_INTERFACE=PASS")
    print("V221_TEP_MAINNET_PROTOCOL_SOURCE=PASS")
    print("V221_TEP_MAINNET_HOST_RUNTIME=HOLD")
    print("V221_FULLNODE_MAINNET_HOST_LIFECYCLE=HOLD")
    print("PRODUCTION_ACTIVATION=NO")

if __name__=="__main__":
    main()
