"""Private synthetic operator proofs against actual official TEP release code.

No account, pool, wallet or mining ownership is claimed by this CI.
"""
import copy
import hashlib
import hmac
import importlib
import os
from pathlib import Path
import secrets
import sys
import subprocess
import tempfile
import time
import unittest

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from eth_keys import keys
from lib import v221_authorization_readiness as gate, v221_tep_runtime as tep
from lib.config_transaction import atomic
from lib.foundation_enrollment import message
from tests.test_foundation_hm1_adapter import fixture
from tests.test_r3_cryptomining_hm1 import Case

CACHE = os.environ.get("HB_R3_AUTH_RELEASE_CACHE")


def public(k):
    return k.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw).hex()


@unittest.skipUnless(CACHE, "real official artifact cache required")
class Authorization(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        config,_,_=fixture(65530,secrets.token_hex(24),algorithm="rx/0")
        self.case=Case(self.root,CACHE,config)
        self.now=int(time.time())
        self.pool_keys={p:Ed25519PrivateKey.generate() for p in ("NiceHash","ViaBTC")}
        self.controller=Ed25519PrivateKey.generate()
        self.signing=Ed25519PrivateKey.generate()
        self.transport=X25519PrivateKey.generate()
        self.wallet=keys.PrivateKey(secrets.token_bytes(32))
        self.address=self.wallet.public_key.to_address()
        self.env=self.root/"node.env"
        atomic(self.env,("REWARD_ADDRESS="+self.address+"\n").encode())
        # Construct disposable certificate using original verified TEP primitives.
        raw=tep.verify_release(CACHE)
        package=self.root/"hashburst_tep"
        package.mkdir()
        for name in ("__init__.py","identity.py","encoding.py","enrollment.py"):
            (package/name).write_bytes(raw["src/hashburst_tep/"+name])
        sys.path.insert(0,str(self.root))
        try:
            self.identity_mod=importlib.import_module("hashburst_tep.identity")
            self.enroll=importlib.import_module("hashburst_tep.enrollment")
            self.peer=self.identity_mod.PeerIdentity(bytes.fromhex(public(self.signing)),bytes.fromhex(public(self.transport)))
            self.network=secrets.token_bytes(32)
            self.cid=secrets.token_bytes(32)
            cert=self.enroll.EnrollmentCertificate(1,1,self.network,self.peer.identity_id(),
                    bytes.fromhex(public(self.signing)),"mining-worker",self.now-10,self.now+900,self.cid)
            cert=self.enroll.sign_certificate(cert,self.controller)
            self.certificate_id=cert.certificate_id().hex()
            self.cert={k:(v.hex() if isinstance(v,bytes) else v) for k,v in cert.__dict__.items()}
        finally:
            sys.path.remove(str(self.root))
            for n in tuple(sys.modules):
                if n=="hashburst_tep" or n.startswith("hashburst_tep."):
                    del sys.modules[n]
        self.trust=dict(binding_authority_public=public(self.case.issuer),
                          intent_public=public(self.case.signer),local_binding_key=self.case.key.hex(),
                          hm1_binary_sha256="b"*64,
                          pool_authorities={p:public(k) for p,k in self.pool_keys.items()},
                          tep_controller_public=public(self.controller),tep_controller_id=self.cid.hex(),
                          tep_network_id=self.network.hex(),tep_identity_id=self.peer.identity_id().hex(),
                          tep_ledger_address=self.peer.ledger_address(self.network).hex(),
                          tep_scope="mining-worker",reward_address=self.address)
        atomic(self.root/"snapshot.json",self.case.snapshot.read_bytes())
        atomic(self.root/"binding.json",message(dict(binding=self.case.binding,signature=self.case.binding_sig.hex())))
        atomic(self.root/"registration.json",message(dict(signature=self.case.reg_sig,apikey=self.case.reg_key,ai1_identity=self.case.identity)))
        atomic(self.root/"trust.json",message(self.trust))
        atomic(self.root/"tep.json",message(dict(signing_public=public(self.signing),
                    transport_public=public(self.transport),certificate=self.cert)))

    def issue(self):
        return gate.issue(self.root,self.env,now=self.now)

    def proofs(self,challenge):
        digest=gate.challenge_digest(challenge)
        shared=self.transport.exchange(X25519PublicKey.from_public_bytes(bytes.fromhex(challenge["transport_challenge_public"])))
        statement=dict(domain=gate.TEP_STATUS_DOMAIN,challenge_sha256=digest,certificate_id=self.certificate_id,
                       registered=True,revoked=False)
        return dict(pools={pid:self.pool_keys[p["pool"]].sign(message(gate.pool_statement(challenge,pid,p))).hex()
                           for pid,p in self.case.binding["profiles"].items()},
                    tep=dict(signing_signature=self.signing.sign(self.enroll.challenge_message(self.network,self.peer.identity_id(),bytes.fromhex(digest))).hex(),
                             transport_mac=hmac.new(shared,gate.TRANSPORT_DOMAIN+bytes.fromhex(digest),hashlib.sha256).hexdigest(),
                             controller_status_signature=self.controller.sign(message(statement)).hex()),
                    hbt_signature=self.wallet.sign_msg_hash(gate.hbt_digest(challenge)).to_bytes().hex())

    def verify(self,c,p,now=None):
        return gate.verify(self.root,self.env,CACHE,c,p,now=self.now if now is None else now)

    def test_complete_fixture_and_persistent_replay(self):
        before={p.name:p.read_bytes() for p in self.root.iterdir() if p.is_file()}
        c=self.issue()
        p=self.proofs(c)
        r=self.verify(c,p)
        self.assertTrue(r["tep_identity_certificate_and_key_possession_verified"])
        self.assertTrue(r["hbt_key_possession_verified"])
        self.assertTrue(r["pool_attestations_verified"])
        self.assertEqual(r["production_operation_decision"],"HOLD")
        self.assertEqual(r["technical_release_decision"],"NOT_EVALUATED")
        self.assertFalse(r["automatic_production_apply"])
        self.assertFalse(r["external_evidence_independently_retrieved"])
        self.assertFalse(r["production_mining_tested"])
        for n,b in before.items():
            self.assertEqual((self.root/n).read_bytes(),b,n)
        for private in (self.case.reg_key,self.case.reg_sig,self.address,self.case.binding["worker"]):
            self.assertNotIn(private.encode(),message(r))
        with self.assertRaisesRegex(ValueError,"consumed"):
            self.verify(c,p)
        print("R3_AUTHORIZATION_CONTRACT_FIXTURE=PASS")

    def test_cli_challenge_requests_and_redacted_verification(self):
        challenge=self.root/"challenge.json"
        requests=self.root/"requests.json"
        proofs=self.root/"proofs.json"
        command=[sys.executable,str(gate.ROOT/"bin/hb-v221-authorization-readiness"),"--root",str(self.root),"--node-env",str(self.env)]
        def run(*args,code=0):
            r=subprocess.run(command+list(map(str,args)),capture_output=True,timeout=30)
            self.assertEqual(r.returncode,code)
            for value in (self.case.reg_key,self.case.reg_sig,self.address):
                self.assertNotIn(value.encode(),r.stdout+r.stderr)
            return r
        run("issue","--out",challenge)
        c=gate.private_json(challenge)
        run("requests","--cache",CACHE,"--challenge",challenge,"--out",requests)
        req=gate.private_json(requests)
        self.assertEqual(req["hbt"]["sha256"],gate.hbt_digest(c).hex())
        self.assertEqual(req["tep"]["signing_message_hex"],self.enroll.challenge_message(self.network,self.peer.identity_id(),bytes.fromhex(gate.challenge_digest(c))).hex())
        self.assertEqual(req["tep"]["controller_statement"]["certificate_id"],self.certificate_id)
        atomic(proofs,message(self.proofs(c)))
        result=run("verify","--cache",CACHE,"--challenge",challenge,"--proofs",proofs)
        self.assertIn(b'"production_operation_decision":"HOLD"',result.stdout)
        self.assertIn(b'"technical_release_decision":"NOT_EVALUATED"',result.stdout)
        run("verify","--cache",CACHE,"--challenge",challenge,"--proofs",proofs,code=1)

    def test_partial_or_wrong_pool_signatures_refused_then_valid_retry(self):
        c=self.issue()
        p=self.proofs(c)
        bad=copy.deepcopy(p)
        key=next(iter(bad["pools"]))
        del bad["pools"][key]
        with self.assertRaises(ValueError): self.verify(c,bad)
        bad=copy.deepcopy(p)
        bad["pools"][key]=self.case.issuer.sign(message(gate.pool_statement(c,key,self.case.binding["profiles"][key]))).hex()
        with self.assertRaises(Exception): self.verify(c,bad)
        self.assertTrue(self.verify(c,p)["pool_attestations_verified"])

    def test_hbt_other_wallet_and_legacy_reward_refused(self):
        c=self.issue()
        p=self.proofs(c)
        p["hbt_signature"]=keys.PrivateKey(secrets.token_bytes(32)).sign_msg_hash(gate.hbt_digest(c)).to_bytes().hex()
        with self.assertRaisesRegex(ValueError,"HBT key possession mismatch"): self.verify(c,p)
        atomic(self.env,("REWARD_ADDRESS="+"a"*64+"\n").encode())
        with self.assertRaisesRegex(ValueError,"unsupported HBT"): self.issue()

    def test_tep_signing_transport_and_status_refused(self):
        c=self.issue()
        p=self.proofs(c)
        for name,invalid in (("signing_signature","a"*128),("transport_mac","a"*64),
                             ("controller_status_signature","a"*128)):
            bad=copy.deepcopy(p)
            bad["tep"][name]=invalid
            with self.subTest(name=name), self.assertRaises(Exception): self.verify(c,bad)
        statement=dict(domain=gate.TEP_STATUS_DOMAIN,challenge_sha256=gate.challenge_digest(c),
                       certificate_id=self.certificate_id,registered=True,revoked=True)
        bad=copy.deepcopy(p)
        bad["tep"]["controller_status_signature"]=self.controller.sign(message(statement)).hex()
        with self.assertRaises(Exception): self.verify(c,bad)
        self.assertTrue(self.verify(c,p)["tep_identity_certificate_and_key_possession_verified"])

    def test_wrong_tep_network_refused_even_with_complete_signatures(self):
        self.trust["tep_network_id"]=secrets.token_hex(32)
        atomic(self.root/"trust.json",message(self.trust))
        c=self.issue()
        with self.assertRaisesRegex(ValueError,"native TEP"):
            self.verify(c,self.proofs(c))

    def test_cross_challenge_expiry_and_config_mutation(self):
        c=self.issue()
        p=self.proofs(c)
        with self.assertRaisesRegex(ValueError,"expired"):
            self.verify(c,p,c["expires"])
        other=self.issue()
        with self.assertRaises(Exception):
            self.verify(other,p)
        config=copy.deepcopy(self.case.config)
        config["pools"][1]["pass"]="different"
        atomic(self.root/"hm1.json",message(config))
        with self.assertRaises(ValueError): self.verify(c,p)

    def test_authority_separation_and_missing_inputs(self):
        self.trust["pool_authorities"]["ViaBTC"]=self.trust["binding_authority_public"]
        atomic(self.root/"trust.json",message(self.trust))
        with self.assertRaisesRegex(ValueError,"authority key separation"): self.issue()
        (self.root/"trust.json").unlink()
        with self.assertRaises((ValueError,OSError)): self.issue()

    def test_bound_challenge_modification_and_unissued_nonce(self):
        c=self.issue()
        for k,v in (("nonce",secrets.token_hex(32)),("transport_challenge_public",secrets.token_hex(32))):
            bad=dict(c,**{k:v})
            with self.assertRaisesRegex(ValueError,"unknown or consumed"):
                self.verify(bad,self.proofs(bad))
