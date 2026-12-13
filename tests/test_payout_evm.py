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
        network,tx,asset,recipient,proof=[Web3.keccak(text=x) for x in ("network","tx","asset","recipient","proof")]
        args=(network,tx,0,asset,recipient,123,proof)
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
