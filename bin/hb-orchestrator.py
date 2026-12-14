#!/usr/bin/env python3
"""Read-only local planner v0.2.0-preview; no production actions."""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from lib.legacy_adapter import discover,plan

def main():
    p=argparse.ArgumentParser()
    p.add_argument("command",choices=["discover","plan"])
    p.add_argument("--mode",choices=["clean-install","legacy-upgrade","federation","rotation"],default="legacy-upgrade")
    a=p.parse_args()
    matrix=json.loads((ROOT/"docs/foundation/legacy-full-node-matrix.json").read_text())
    result=discover() if a.command=="discover" else plan(matrix,a.mode,{})
    print(json.dumps(result,indent=2))
if __name__=="__main__":
    main()
