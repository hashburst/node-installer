"""Official AI1 release contract with disposable, explicitly synthetic inputs."""
import copy
import importlib.util
import os
import secrets
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import closing
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from lib import cryptomining_hm1 as bridge, v221_ai1_release as ai1
from lib.config_transaction import atomic
from lib.foundation_enrollment import message
from lib.hm1_adapter import read_config
from tests.test_foundation_hm1_adapter import fixture

CACHE = os.environ.get("HB_AI1_RELEASE_CACHE")


def public(key):
    return key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)


class Case:
    def __init__(self, root, cache, config):
        self.root, self.cache, self.config = Path(root), Path(cache), config
        self.target = self.root / "hm1.json"
        atomic(self.target, message(config))
        self.now = int(time.time())
        self.key = secrets.token_bytes(32)
        self.issuer, self.signer = Ed25519PrivateKey.generate(), Ed25519PrivateKey.generate()
        self.reg_sig, self.reg_key = "isolated-registration-signature", secrets.token_hex(32)
        self.identity = ["isolated-account", config["api"]["worker-id"], "isolated-host"]
        self.row = dict(signature=self.reg_sig, apikey=self.reg_key, type=["node"],
                        wallets={"XMR": "isolated-wallet-reference", "BTC": "isolated-payout-reference"})
        self.snapshot = self.root/"legacy.json"
        atomic(self.snapshot, message([self.row]))

        files = ai1.verify_release(cache)
        source = self.root/"official-fixture-builder.py"
        atomic(source, files["accelerator.py"])
        spec = importlib.util.spec_from_file_location("official_ai1_fixture", source)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.ai1_policy = ai1.load_json(files["policy.example.json"])
        self.ai1_policy["electricity_fiat_kwh"] = 0.2
        self.market = dict(schema="hashburst-market-observation-v1", observed_at=self.now,
                           expires_at=self.now+900, fiat_currency="EUR", btc_fiat=70050,
                           sources=[dict(provider=name, btc_fiat=price, observed_at=self.now,
                                         response_sha256=digit*64)
                                    for name,price,digit in (("coingecko",70000,"a"),("coinbase",70100,"b"))],
                           cross_check=dict(sources_usable=2, max_deviation_ratio=0.001, accepted=True),
                           production_apply=False)
        self.history = self.root/"history.sqlite"
        old_umask = os.umask(0o077)
        try:
            with closing(module.database(self.history)) as db:
                salt = db.execute("SELECT salt FROM local_identity WHERE id=1").fetchone()[0]
                profiles = {}
                # Both workloads have sufficient comparable measured-history
                # fixture rows. The most recent current profile earns less.
                for route_index, pool, profit, offset in ((1,"ViaBTC",0.0005,800),
                                                          (0,"NiceHash",0.0001,380)):
                    for i in range(6):
                        t = self.now-offset+i*60
                        worker = dict(user=self.identity[0], worker=self.identity[1],
                                      machinename=self.identity[2], cpu="isolated-cpu",
                                      lastseen=t, online=True,status="Running",powerdraw=100,
                                      data=[dict(Name="HashburstMiner",Version="6.22.0",
                                                 Algorithm=["RandomX"],Pool=[pool],
                                                 Devices=[dict(Id=0,Name="CPU",Temp=50)],
                                                 **{"BTC/day":profit},Benchmarking=False,
                                                 Donator=False,Accepted=[1],Rejected=[0],Stale=[0])])
                        module.collect(db,[worker],{"generated_at":t,"pools":[]},t,900)
                        normalized = module.normalize(worker,salt,t,900)
                    route = config["pools"][route_index]
                    profiles[normalized["profile"]] = dict(pool=pool, algorithm="rx/0", endpoint=route["url"],
                        route_commitment=bridge.route_commitment(self.key,route),
                        payout_commitment=bridge.commitment(self.key,"payout-v1",self.row["wallets"]),
                        payout_evidence_sha256=("a" if route_index else "b")*64)
                self.worker_digest = normalized["worker"]
        finally:
            os.umask(old_umask)
        self.binding = dict(domain=bridge.DOMAIN, worker="isolated-worker-id",
                            alias=self.identity[1], worker_digest=self.worker_digest,
                            license_type="node", issued=self.now-1,expires=self.now+1200,
                            intent_public=public(self.signer).hex(),
                            registration_commitment=bridge.commitment(self.key,"registration-v1",self.row),
                            payout_commitment=bridge.commitment(self.key,"payout-v1",self.row["wallets"]),
                            ai1_policy_sha256=ai1.sha(ai1.canonical(self.ai1_policy)),profiles=profiles)
        self.binding_sig = self.issuer.sign(message(self.binding))

    def shared(self):
        return dict(key=self.key, snapshot=self.snapshot, registration_signature=self.reg_sig,
                    registration_apikey=self.reg_key)

    def plan(self, **overrides):
        args = dict(cache=self.cache,history=self.history,identity=self.identity,
                    ai1_policy=self.ai1_policy,market=self.market,**self.shared())
        args.update(overrides)
        return bridge.prepare(self.root,self.target,self.binding,self.binding_sig,
                              public(self.issuer),**args)

    def intent(self, plan, seq=1):
        intent = dict(domain="hashburst-mining-config-v1", sequence=seq,
                      expires=min(self.now+300,plan["expires_at_max"]), **plan["intent_fields"])
        return intent,self.signer.sign(message(intent))

    def apply(self, plan, runtime, *, intent=None, signature=None, **overrides):
        if intent is None:
            intent,signature = self.intent(plan)
        args = dict(seal=plan["seal"],intent=intent,intent_signature=signature,
                    trusted_intent_public=public(self.signer),runtime=runtime,**self.shared())
        args.update(overrides)
        return bridge.apply(self.root,self.target,self.binding,self.binding_sig,public(self.issuer),**args)


class ConfigFixtureRuntime:
    """Transaction fixture only, NOT real native acceptance."""
    def __init__(self, fail=None):
        self.fail = fail
        self.acknowledged = []

    def bind(self):
        pass

    def acknowledge(self, root, target):
        from lib.hm1_adapter import config_routes
        _, active = config_routes(read_config(root,target))
        self.acknowledged.append(active)
        if active == self.fail:
            raise RuntimeError("fixture acknowledgement refused")

    def sample(self, config):
        from lib.hm1_adapter import config_routes
        routes, active = config_routes(config)
        return dict(endpoint=active,algorithm=routes[active]["algo"],
                    healthy=active != self.fail,sampled=int(time.time()))


@unittest.skipUnless(CACHE, "official AI1 release cache required; no substitute fixture archive")
class R3(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        config,_,_ = fixture(65530,secrets.token_hex(24),algorithm="rx/0")
        self.case = Case(Path(self.temp.name),CACHE,config)

    def test_exact_release_and_signed_transaction(self):
        c = self.case
        before = read_config(c.root,c.target)
        plan = c.plan()
        self.assertFalse(plan["activation_authorized"])
        self.assertEqual(plan["intent_fields"]["pool"],"ViaBTC")
        self.assertEqual(plan["seal"]["payload"]["report"]["mode"],"shadow")
        runtime = ConfigFixtureRuntime()
        result = c.apply(plan,runtime)
        self.assertEqual(result["phase"],"committed")
        expected = copy.deepcopy(before)
        expected["pools"][0]["enabled"] = False
        expected["pools"][1]["enabled"] = True
        self.assertEqual(read_config(c.root,c.target),expected)
        record = (c.root/".hb-intents/pending.json").read_bytes()
        for value in (c.reg_key,c.reg_sig,c.row["wallets"]["XMR"],before["pools"][0]["pass"]):
            self.assertNotIn(value.encode(),record)
        with self.assertRaises((ValueError,RuntimeError)):
            c.apply(plan,runtime)

    def test_rollback_and_recovery(self):
        c = self.case
        before = c.target.read_bytes()
        plan = c.plan()
        runtime = ConfigFixtureRuntime(fail=c.config["pools"][1]["url"])
        intent,sig = c.intent(plan)
        with self.assertRaisesRegex(RuntimeError,"fixture acknowledgement refused"):
            c.apply(plan,runtime,intent=intent,signature=sig)
        self.assertEqual(c.target.read_bytes(),before)
        self.assertEqual(runtime.acknowledged[-1],c.config["pools"][0]["url"])
        with self.assertRaises(ValueError):
            c.apply(plan,runtime,intent=intent,signature=sig)

    def test_registration_duplicates_and_mismatch(self):
        c = self.case
        with self.assertRaises(ValueError):
            c.plan(registration_apikey="wrong")
        duplicate = dict(c.row,apikey="other")
        atomic(c.snapshot,message([c.row,duplicate]))
        with self.assertRaisesRegex(ValueError,"ambiguous"):
            c.plan()

    def test_payout_and_route_tamper(self):
        c = self.case
        atomic(c.snapshot,message([dict(c.row,wallets={"XMR":"different"})]))
        with self.assertRaisesRegex(ValueError,"commitment"):
            c.plan()
        atomic(c.snapshot,message([c.row]))
        config = copy.deepcopy(c.config)
        config["pools"][1]["pass"] = "different"
        atomic(c.target,message(config))
        with self.assertRaisesRegex(ValueError,"route or payout"):
            c.plan()

    def test_wrong_binding_signature_or_worker_identity(self):
        c = self.case
        c.binding_sig = c.signer.sign(message(c.binding))
        with self.assertRaisesRegex(ValueError,"signature"):
            c.plan()
        c.binding_sig = c.issuer.sign(message(c.binding))
        with self.assertRaisesRegex(ValueError,"history identity"):
            c.plan(identity=["other-account",c.identity[1],c.identity[2]])

    def test_changed_advisory_and_intent_expiry_refused(self):
        c = self.case
        plan = c.plan()
        tampered = copy.deepcopy(plan)
        tampered["seal"]["payload"]["report"]["decisions"][0]["reason"] = "changed"
        with self.assertRaisesRegex(ValueError,"seal"):
            c.apply(tampered,ConfigFixtureRuntime())
        intent,sig = c.intent(plan)
        intent["expires"] = c.binding["expires"]+1
        with self.assertRaisesRegex(ValueError,"exceeds"):
            c.apply(plan,ConfigFixtureRuntime(),intent=intent,signature=c.signer.sign(message(intent)))
        with self.assertRaises(Exception):
            c.apply(plan,ConfigFixtureRuntime(),intent=c.intent(plan)[0],signature=b"x"*64)

    def test_hold_and_unapproved_policy(self):
        c = self.case
        p = dict(c.ai1_policy,electricity_fiat_kwh=None)
        with self.assertRaisesRegex(ValueError,"unapproved"):
            c.plan(ai1_policy=p)
        c.binding["ai1_policy_sha256"] = ai1.sha(ai1.canonical(p))
        c.binding_sig = c.issuer.sign(message(c.binding))
        with self.assertRaisesRegex(ValueError,"hold"):
            c.plan(ai1_policy=p)

    def test_operator_cli_private_plan_and_permissions(self):
        c = self.case
        files = {
            "trust.json": dict(binding_authority_public=public(c.issuer).hex(),
                               intent_public=public(c.signer).hex(),
                               local_binding_key=c.key.hex(),hm1_binary_sha256="b"*64),
            "registration.json": dict(signature=c.reg_sig,apikey=c.reg_key,ai1_identity=c.identity),
            "binding.json": dict(binding=c.binding,signature=c.binding_sig.hex()),
            "policy.json": c.ai1_policy, "market.json": c.market,
        }
        for name,value in files.items():
            atomic(c.root/name,message(value))
        output = c.root/"plan.json"
        cli = Path(__file__).resolve().parents[1]/"bin/hb-cryptomining-hm1"
        command = [sys.executable,str(cli),"--root",str(c.root),"--config",str(c.target),
                   "--trust",str(c.root/"trust.json"),"--registration",str(c.root/"registration.json"),
                   "--snapshot",str(c.snapshot),"--binding",str(c.root/"binding.json"),"plan",
                   "--cache",str(c.cache),"--history",str(c.history),"--policy",str(c.root/"policy.json"),
                   "--market",str(c.root/"market.json"),"--out",str(output)]
        result = subprocess.run(command,capture_output=True,check=True)
        self.assertIn(b"activation_authorized=false",result.stdout)
        self.assertNotIn(c.reg_key.encode(),result.stdout+result.stderr+output.read_bytes())
        self.assertFalse(output.stat().st_mode & 0o077)
        self.assertFalse(ai1.load_json(output.read_bytes())["activation_authorized"])
        before = output.read_bytes()
        result = subprocess.run(command,capture_output=True)
        self.assertNotEqual(result.returncode,0)
        self.assertEqual(output.read_bytes(),before)
        (c.root/"registration.json").chmod(0o644)
        result = subprocess.run(command[:-1]+[str(c.root/"must-not-exist")],capture_output=True)
        self.assertNotEqual(result.returncode,0)
        self.assertFalse((c.root/"must-not-exist").exists())

    def test_artifact_tamper(self):
        c = self.case
        cache = c.root/"wrong-cache"; cache.mkdir()
        asset,_ = ai1.pins()
        (cache/asset["asset"]).write_bytes((c.cache/asset["asset"]).read_bytes()+b"x")
        (cache/ai1.MANIFEST).write_bytes((c.cache/ai1.MANIFEST).read_bytes())
        with self.assertRaisesRegex(ValueError,"digest mismatch"):
            c.plan(cache=cache)


if __name__ == "__main__":
    unittest.main()
