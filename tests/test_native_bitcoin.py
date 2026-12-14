"""Opt-in real Bitcoin Core regtest reconciliation; never connects to mainnet."""
import os,subprocess,tempfile,time,socket,unittest,json,secrets
from pathlib import Path
from lib.external_payout import BitcoinRPC,reconcile

@unittest.skipUnless(os.environ.get("HB_BITCOIND") and os.environ.get("HB_BITCOIN_CLI"),"explicit native binaries required")
class NativeBitcoin(unittest.TestCase):
    def test_real_transaction(self):
        with tempfile.TemporaryDirectory() as d:
            with socket.socket() as s:
                s.bind(("127.0.0.1",0));port=s.getsockname()[1]
            password=secrets.token_hex(32)
            conf=Path(d)/"bitcoin.conf"
            conf.write_text("regtest=1\nserver=1\ntxindex=1\nrpcuser=hbtest\nrpcpassword="+password+"\n[regtest]\nlisten=0\nconnect=0\ndnsseed=0\ndiscover=0\nrpcport="+str(port)+"\nrpcbind=127.0.0.1\n")
            conf.chmod(0o600)
            args=["-datadir="+d,"-regtest","-conf="+str(conf)]
            proc=subprocess.Popen([os.environ["HB_BITCOIND"],*args,"-printtoconsole=0"],stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
            def cli(*a):
                result=subprocess.run([os.environ["HB_BITCOIN_CLI"],*args,*a],text=True,timeout=30,capture_output=True)
                if result.returncode:
                    raise subprocess.CalledProcessError(result.returncode, a[0], stderr=result.stderr.replace(password,"[redacted]")[-4000:])
                return result.stdout.strip()
            try:
                for _ in range(60):
                    if proc.poll() is not None:
                        output=proc.communicate(timeout=5)[0].decode("utf-8",errors="replace")
                        raise RuntimeError("regtest exited rc="+str(proc.returncode)+": "+output.replace(password,"[redacted]")[-4000:])
                    try:
                        info=json.loads(cli("getblockchaininfo"))
                        break
                    except subprocess.CalledProcessError:time.sleep(1)
                else:raise RuntimeError("regtest startup timeout")
                self.assertEqual(info["chain"],"regtest")
                cli("createwallet","acceptance")
                address=cli("getnewaddress")
                cli("generatetoaddress","101",address)
                recipient=cli("getnewaddress")
                self.assertGreaterEqual(float(cli("getbalance")),1)
                try:
                    txid=cli("-named","sendtoaddress","address="+recipient,"amount=0.001","fee_rate=2")
                except subprocess.CalledProcessError as exc:
                    raise RuntimeError("regtest sendtoaddress failed: "+exc.stderr) from None
                rpc=BitcoinRPC("http://127.0.0.1:"+str(port), "hbtest",password)
                genesis=rpc("getblockhash",0)
                tx=rpc("getrawtransaction",txid,True)
                output=next(o for o in tx["vout"] if o["scriptPubKey"].get("address")==recipient)
                params=(rpc,genesis,txid,output["n"],output["scriptPubKey"]["hex"],100000,2)
                self.assertEqual(reconcile(*params)["state"],"pending")
                cli("generatetoaddress","2",address)
                for _ in range(30):
                    try:
                        result=reconcile(*params)
                        if result["state"]=="confirmed":break
                    except ValueError:pass
                    time.sleep(1)
                else:self.fail("real transaction not confirmed")
                self.assertEqual(result["amount_atomic"],100000)
                print("NATIVE_BITCOIN_REGTEST_RECONCILIATION=PASS")
            finally:
                proc.terminate()
                try:proc.wait(timeout=30)
                except subprocess.TimeoutExpired:proc.kill();proc.wait()
                finally:proc.stdout.close()
