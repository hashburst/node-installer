#!/usr/bin/env python3
"""Loopback HTTP service. TLS, rate limits and access policy belong to ingress."""
import argparse,json,os,sys
from pathlib import Path
from http.server import HTTPServer,BaseHTTPRequestHandler
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from cryptography.hazmat.primitives.serialization import load_pem_private_key
from lib.foundation_authority import Authority
from lib.foundation_remote import dispatch

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--config",type=Path,required=True)
    p.add_argument("--port",type=int,default=8765)
    a=p.parse_args()
    os.umask(0o077)
    config=json.loads(a.config.read_text())
    key=Path(config["issuer_key"])
    db=Path(config["database"])
    if key.stat().st_mode & 0o077 or db.parent.stat().st_mode & 0o077:
        raise ValueError("private issuer storage required")
    authority=Authority(db,load_pem_private_key(key.read_bytes(),password=None),bytes.fromhex(config["issuer_public"]),config["approved_terms"])
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            self.connection.settimeout(10)
            try:
                n=int(self.headers["Content-Length"])
                if not 0<n<=65536:
                    raise ValueError("request size")
                result=dispatch(authority,self.path,json.loads(self.rfile.read(n)))
                body=json.dumps(result).encode()
                status=200
            except Exception:
                body=b'{"error":"request rejected"}'
                status=400
            self.send_response(status)
            self.send_header("Content-Type","application/json")
            self.send_header("Content-Length",str(len(body)))
            self.end_headers()
            self.wfile.write(body)
    try:
        HTTPServer(("127.0.0.1",a.port),Handler).serve_forever()
    finally:
        authority.close()
if __name__=="__main__":
    main()
