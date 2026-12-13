"""Execute the actual compiled contract on an isolated EVM."""
import json, os, unittest
from pathlib import Path
from web3 import Web3, EthereumTesterProvider
from eth_tester.exceptions import TransactionFailed

class PayoutEVM(unittest.TestCase):
    def test_record_and_rejections(self):
        w=Web3(EthereumTesterProvider())
        a,b=w.eth.accounts[:2]
        p=Path(os.environ["PAYOUT_BUILD"])
        prefix="contracts_PayoutEvidence_sol_PayoutEvidence"
        factory=w.eth.contract(abi=json.loads((p/(prefix+".abi")).read_text()),bytecode=(p/(prefix+".bin")).read_text())
        receipt=w.eth.wait_for_transaction_receipt(factory.constructor(a).transact({"from":a}))
        self.assertEqual(receipt.status,1)
        c=w.eth.contract(address=receipt.contractAddress,abi=factory.abi)
        from lib.external_payout import reconcile
        from lib.payout_anchor import record_arguments
        from decimal import Decimal
        g,t,bh="11"*32,"22"*32,"33"*32
        def rpc(method,*params):
            if method=="getblockhash": return g if params[0]==0 else bh
            if method=="getblockheader": return dict(hash=bh,height=10,confirmations=6)
            return dict(txid=t,blockhash=bh,confirmations=6,vout=[dict(n=0,value=Decimal("0.00000123"),scriptPubKey={"hex":"51"})])
        observation=reconcile(rpc,g,t,0,"51",123,6)
        args=record_arguments(observation,"44"*32,"55"*32,6)
        network,tx,_,asset,recipient,_,proof=args
        with self.assertRaises(TransactionFailed):
            c.functions.record(*args).transact({"from":b})
        with self.assertRaises(TransactionFailed):
            c.functions.record(network,tx,0,asset,recipient,0,proof).transact({"from":a})
        receipt=w.eth.wait_for_transaction_receipt(c.functions.record(*args).transact({"from":a}))
        self.assertEqual(receipt.status,1)
        events=c.events.Recorded().process_receipt(receipt)
        self.assertEqual(len(events),1)
        event=events[0]["args"]
        self.assertEqual(event["amountAtomic"],123)
        expected=Web3.keccak(w.codec.encode(["bytes32","uint256","bytes32"],[recipient,123,proof]))
        self.assertEqual(c.functions.evidence(event["payoutId"]).call(),expected)
        with self.assertRaises(TransactionFailed):
            c.functions.record(*args).transact({"from":a})
        self.assertEqual(c.functions.evidence(event["payoutId"]).call(),expected)

if __name__=="__main__":
    unittest.main()
