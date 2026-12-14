import unittest,tempfile
from decimal import Decimal
from lib.external_payout import reconcile,Journal

class PayoutTest(unittest.TestCase):
    def test_confirmations_and_reorg(self):
        g,t,b="11"*32,"22"*32,"33"*32
        state={"confirmations":5,"canonical":b}
        def rpc(method,*args):
            if method=="getblockhash": return g if args[0]==0 else state["canonical"]
            if method=="getrawtransaction": return dict(txid=t,blockhash=b,confirmations=state["confirmations"],vout=[dict(n=0,value=Decimal("0.00000001"),scriptPubKey={"hex":"51"})])
            return dict(hash=b,height=10,confirmations=state["confirmations"])
        def check(amount=1): return reconcile(rpc,g,t,0,"51",amount,6)
        self.assertEqual(check()["state"],"pending")
        state["confirmations"]=6
        result=check()
        self.assertEqual(result["state"],"confirmed")
        with self.assertRaises(ValueError): check(2)
        with tempfile.TemporaryDirectory() as d:
            j=Journal(d+"/db")
            j.append(g,t,0,result)
            j.append(g,t,0,result)
            state["canonical"]="44"*32
            reorg=check()
            self.assertEqual(reorg["state"],"reorg")
            j.append(g,t,0,reorg)
            self.assertEqual(j.db.execute("SELECT count(*) FROM observations").fetchone()[0],2)
            j.close()
