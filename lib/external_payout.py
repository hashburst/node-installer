"""Read-only Bitcoin-family RPC reconciliation. No custody or transaction submission."""
import json,urllib.request,urllib.parse,base64,decimal,sqlite3
from hashlib import sha256

class BitcoinRPC:
    def __init__(self,url,user,password):
        p=urllib.parse.urlsplit(url)
        if p.scheme!="http" or p.hostname not in ("127.0.0.1","::1") or p.username or p.password or p.query or p.fragment:
            raise ValueError("local trusted full-node RPC required")
        self.url=url
        self.auth="Basic "+base64.b64encode((user+":"+password).encode()).decode()
    def __call__(self,method,*params):
        if method not in ("getblockhash","getrawtransaction","getblockheader"):
            raise ValueError("read-only RPC")
        req=urllib.request.Request(self.url,data=json.dumps(dict(jsonrpc="1.0",id="hb",method=method,params=params)).encode(),headers={"Authorization":self.auth,"Content-Type":"application/json"})
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self,*args,**kwargs): return None
        with urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect()).open(req,timeout=15) as response:
            raw=response.read(8388609)
        if len(raw)>8388608: raise ValueError("RPC response too large")
        result=json.loads(raw,parse_float=decimal.Decimal)
        if result.get("error") or result.get("id")!="hb": raise ValueError("RPC failure")
        return result["result"]

def reconcile(rpc,genesis,txid,index,script_hex,amount_atomic,min_confirmations):
    if type(index) is not int or index<0 or type(amount_atomic) is not int or amount_atomic<=0 or type(min_confirmations) is not int or min_confirmations<1:
        raise ValueError("invalid payout expectation")
    for value in (genesis,txid):
        if len(value)!=64 or len(bytes.fromhex(value))!=32: raise ValueError("invalid hash")
    if rpc("getblockhash",0)!=genesis: raise ValueError("network mismatch")
    tx=rpc("getrawtransaction",txid,True)
    if tx["txid"]!=txid: raise ValueError("transaction mismatch")
    outputs=[o for o in tx["vout"] if o["n"]==index]
    if len(outputs)!=1: raise ValueError("output missing or ambiguous")
    o=outputs[0]
    value=o["value"]
    if isinstance(value,float): raise ValueError("floating point amount")
    atomic=decimal.Decimal(value)*100000000
    if atomic!=amount_atomic or o["scriptPubKey"]["hex"]!=script_hex: raise ValueError("payout mismatch")
    block=tx.get("blockhash")
    if not block: return {"state":"pending"}
    header=rpc("getblockheader",block,True)
    if header["hash"]!=block or header["confirmations"]<1 or rpc("getblockhash",header["height"])!=block:
        return {"state":"reorg"}
    confirmations=min(header["confirmations"],tx.get("confirmations",0))
    return dict(state="confirmed" if confirmations>=min_confirmations else "pending",network=genesis,txid=txid,index=index,amount_atomic=amount_atomic,script_sha256=sha256(bytes.fromhex(script_hex)).hexdigest(),block=block,confirmations=confirmations)

class Journal:
    def __init__(self,path):
        self.db=sqlite3.connect(path)
        self.db.execute("CREATE TABLE IF NOT EXISTS observations (id INTEGER PRIMARY KEY, network TEXT, txid TEXT, output_index INTEGER, payload TEXT, UNIQUE(network,txid,output_index,payload))")
    def append(self,network,txid,index,result):
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO observations(network,txid,output_index,payload) VALUES(?,?,?,?)",(network,txid,index,json.dumps(result,sort_keys=True)))
    def close(self): self.db.close()
