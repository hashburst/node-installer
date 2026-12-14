#!/usr/bin/env python3
import argparse,json,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from lib.orchestrator_checkpoint import run
p=argparse.ArgumentParser()
p.add_argument("--commit",required=True)
p.add_argument("--checkpoint",required=True)
a=p.parse_args()
print(json.dumps(run(root,a.checkpoint,a.commit)))
