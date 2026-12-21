"""Private, read-only R3 authorization evidence verifier.

External account ownership is attested by independently pinned authorities,
not inferred from a registration credential or a successful runtime test.
This verifier never issues accounts/certificates, signs with wallet keys,
changes payouts, starts miners, or authorizes release/production apply.
"""
import contextlib
import hashlib
import hmac
import os
from pathlib import Path
import re
import secrets
import sqlite3
import subprocess
import sys
import tempfile
import time

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from eth_keys import keys
from eth_keys.constants import SECPK1_N

from lib import cryptomining_hm1 as bridge, v221_ai1_release as ai1, v221_tep_runtime as tep
from lib.foundation_enrollment import message
from lib.hm1_adapter import read_config

ROOT = Path(__file__).resolve().parents[1]
DOMAIN = "hashburst-r3-authorization-challenge-v1"
POOL_DOMAIN = "hashburst-r3-pool-ownership-v1"
TEP_STATUS_DOMAIN = "hashburst-r3-tep-enrollment-status-v1"
HBT_DOMAIN = "HASHBURST-R3-CUSTODY-v1:NO-TRANSFER:NO-MIGRATION-AUTHORIZATION"
TRANSPORT_DOMAIN = b"HB-R3-TEP-TRANSPORT-v1\x00"
TTL = 1800


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def fields(obj, names):
    require(isinstance(obj, dict) and set(obj) == set(names.split()), "unexpected evidence fields")


def hx(value, size):
    require(isinstance(value, str) and re.fullmatch(r"[0-9a-f]{%d}" % (2*size), value)
            and value != "0"*(2*size), "invalid hex evidence")
    return bytes.fromhex(value)


def private_json(path):
    return ai1.load_json(ai1.read_file(path, private=True))


def private_root(root):
    root = Path(root).absolute()
    require(root.resolve(strict=True) == root and root.is_dir()
            and root.stat().st_uid == os.geteuid() and not root.stat().st_mode & 0o077,
            "owner-only evidence directory required")
    return root


def signature(public, sig, payload):
    Ed25519PublicKey.from_public_bytes(hx(public, 32)).verify(hx(sig, 64), message(payload))


def reward_address(value):
    # No conversion of legacy 64-hex P-256 addresses into EVM/HBT addresses.
    require(isinstance(value, str) and re.fullmatch(r"0x[0-9a-fA-F]{40}", value)
            and value[2:] != "0"*40, "unsupported HBT reward address")
    return value.lower()


def existing_reward(path):
    raw = ai1.read_file(path, private=True, maximum=65536).decode()
    matches = [line.split("=", 1)[1] for line in raw.splitlines() if line.startswith("REWARD_ADDRESS=")]
    require(len(matches) == 1, "unique existing reward address required")
    return reward_address(matches[0])


def load_context(root, node_env, now):
    trust = private_json(root/"trust.json")
    fields(trust, "binding_authority_public intent_public local_binding_key hm1_binary_sha256 "
                  "pool_authorities tep_controller_public tep_controller_id tep_network_id "
                  "tep_identity_id tep_ledger_address tep_scope reward_address")
    for k in ("binding_authority_public", "intent_public", "local_binding_key", "hm1_binary_sha256",
              "tep_controller_public", "tep_controller_id", "tep_network_id", "tep_identity_id", "tep_ledger_address"):
        hx(trust[k], 32)
    require(trust["tep_scope"] in ("node", "mining-worker"), "unsupported TEP enrollment scope")
    pools = trust["pool_authorities"]
    require(isinstance(pools, dict), "pool authority pins required")
    binding_envelope = private_json(root/"binding.json")
    fields(binding_envelope, "binding signature")
    binding = binding_envelope["binding"]
    registration = private_json(root/"registration.json")
    fields(registration, "signature apikey ai1_identity")
    key = hx(trust["local_binding_key"], 32)
    config = read_config(root, root/"hm1.json")
    bridge.verify_binding(binding, hx(binding_envelope["signature"], 64),
                          hx(trust["binding_authority_public"], 32), key=key,
                          snapshot=root/"snapshot.json", registration_signature=registration["signature"],
                          registration_apikey=registration["apikey"], config=config, now=now)
    require(binding["intent_public"] == trust["intent_public"], "intent authority mismatch")
    require(isinstance(registration["ai1_identity"], list) and len(registration["ai1_identity"]) == 3
            and registration["ai1_identity"][1] == binding["alias"], "worker identity mismatch")
    require(set(pools) == {p["pool"] for p in binding["profiles"].values()}, "pool authority coverage incomplete")
    public_keys = [trust["binding_authority_public"], trust["intent_public"], trust["tep_controller_public"]]
    for v in pools.values():
        hx(v, 32)
        public_keys.append(v)
    require(len(set(public_keys)) == len(public_keys), "authority key separation required")
    identity = private_json(root/"tep.json")
    fields(identity, "signing_public transport_public certificate")
    hx(identity["signing_public"], 32)
    hx(identity["transport_public"], 32)
    require(identity["signing_public"] not in public_keys and identity["transport_public"] not in public_keys
            and identity["signing_public"] != identity["transport_public"], "TEP key separation required")
    addr = existing_reward(node_env)
    require(addr == reward_address(trust["reward_address"]), "existing reward wallet mismatch")
    candidate = ai1.load_json((ROOT/"distribution/v221-node-successor-candidate.json").read_bytes())
    require(candidate["signed"] is False and candidate["activation_authorized"] is False
            and candidate["automatic_production_apply"] is False, "unexpected successor policy")
    # Keep secrets, identifiers and wallet association out of logs/CI artifacts.
    context = {
        "trust_commitment": bridge.commitment(key, "r3-trust-v1", trust),
        "binding_sha256": ai1.sha(message(binding)),
        "configuration_commitment": bridge.commitment(key, "r3-config-v1", config),
        "registration_identity_commitment": bridge.commitment(key, "r3-registration-identity-v1", registration["ai1_identity"]),
        "tep_evidence_commitment": bridge.commitment(key, "r3-tep-v1", identity),
        "reward_address_commitment": bridge.commitment(key, "r3-reward-v1", addr),
        "artifact_lock_sha256": ai1.sha((ROOT/"distribution/v221-artifact-lock.json").read_bytes()),
        "candidate_sha": candidate["candidate_source_commit"],
    }
    return trust, binding, identity, addr, context


@contextlib.contextmanager
def journal(root):
    path = root/"authorization.sqlite"
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
        os.close(fd)
    except FileExistsError:
        pass
    ai1.check_private(path)
    for suffix in ("-journal", "-wal", "-shm"):
        extra = Path(str(path)+suffix)
        if extra.exists() or extra.is_symlink():
            ai1.check_private(extra)
    db = sqlite3.connect(path, timeout=10)
    try:
        db.execute("PRAGMA journal_mode=DELETE")
        db.execute("PRAGMA synchronous=FULL")
        db.execute("PRAGMA secure_delete=ON")
        db.execute("CREATE TABLE IF NOT EXISTS authorization (nonce TEXT PRIMARY KEY, payload BLOB NOT NULL, ephemeral BLOB, consumed INTEGER NOT NULL DEFAULT 0)")
        db.commit()
        yield db
    finally:
        db.close()


def issue(root, node_env, *, now=None):
    root = private_root(root)
    now = int(time.time()) if now is None else now
    _, binding, _, _, context = load_context(root, node_env, now)
    ephemeral = X25519PrivateKey.generate()
    from cryptography.hazmat.primitives.serialization import PrivateFormat, NoEncryption
    private = ephemeral.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())
    challenge = dict(domain=DOMAIN, nonce=secrets.token_hex(32), issued=now,
                     expires=min(now+TTL, binding["expires"]), context=context,
                     transport_challenge_public=ephemeral.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw).hex(),
                     activation_authorized=False, automatic_production_apply=False)
    with journal(root) as db, db:
        db.execute("INSERT INTO authorization(nonce,payload,ephemeral) VALUES(?,?,?)",
                   (challenge["nonce"], message(challenge), private))
    return challenge


def challenge_digest(challenge):
    return ai1.sha(message(challenge))


def pool_statement(challenge, profile_id, profile):
    return dict(domain=POOL_DOMAIN, challenge_sha256=challenge_digest(challenge),
                profile_id=profile_id, pool=profile["pool"],
                route_commitment=profile["route_commitment"], payout_commitment=profile["payout_commitment"],
                source_evidence_sha256=profile["payout_evidence_sha256"],
                account_control_verified=True, payout_destinations_verified=True, non_custodial=True,
                payout_change_authorized=False)


def hbt_digest(challenge):
    return hashlib.sha256(message({"domain": HBT_DOMAIN, "challenge_sha256": challenge_digest(challenge)})).digest()


def verify_hbt(challenge, proof, address):
    raw = hx(proof, 65)
    # Native wallet format R||S||V; fail closed on noncanonical or unsupported recovery IDs.
    require(raw[-1] in (0, 1) and 0 < int.from_bytes(raw[32:64], "big") <= SECPK1_N//2,
            "unsupported HBT signature")
    recovered = keys.Signature(raw).recover_public_key_from_msg_hash(hbt_digest(challenge)).to_address()
    require(reward_address(recovered) == address, "HBT key possession mismatch")


# Execute only the canonical TEP modules from the digest/SBOM-verified release.
# Its certificate's node_id must be the canonical PeerIdentity ID for this scope.
TEP_VERIFY = r'''
import json, sys
sys.path.insert(0,sys.argv[1])
from hashburst_tep.identity import PeerIdentity
from hashburst_tep.enrollment import EnrollmentCertificate, verify_certificate, challenge_message
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
p=json.load(sys.stdin)
t,i=p["trust"],p["identity"]
b=bytes.fromhex
identity=PeerIdentity(b(i["signing_public"]),b(i["transport_public"]))
network=b(t["tep_network_id"])
if identity.identity_id().hex()!=t["tep_identity_id"] or identity.ledger_address(network).hex()!=t["tep_ledger_address"]:
    raise ValueError("TEP identity mismatch")
c=dict(i["certificate"])
if set(c)!={"version","serial","network_id","node_id","node_public_key","scope","not_before","not_after","controller_id","signature"}:
    raise ValueError("TEP certificate fields")
for n in ("network_id","node_id","node_public_key","controller_id","signature"): c[n]=b(c[n])
cert=EnrollmentCertificate(**c)
if cert.node_id!=identity.identity_id() or cert.node_public_key!=identity.signing_public_key or cert.controller_id!=b(t["tep_controller_id"]) or cert.scope!=t["tep_scope"]:
    raise ValueError("TEP enrollment binding mismatch")
controller=Ed25519PublicKey.from_public_bytes(b(t["tep_controller_public"]))
if not verify_certificate(cert,controller,p["now"],network):
    raise ValueError("TEP enrollment certificate invalid")
signed_message=challenge_message(network,cert.node_id,b(p["digest"]))
if p["signature"] is not None:
    Ed25519PublicKey.from_public_bytes(identity.signing_public_key).verify(b(p["signature"]),signed_message)
print(json.dumps({"certificate_id":cert.certificate_id().hex(),"signing_message_hex":signed_message.hex()}))
'''


def native_tep(cache, challenge, trust, identity, signing_signature, now):
    raw = tep.verify_release(cache)
    with tempfile.TemporaryDirectory(prefix="hb-r3-tep-verified-") as directory:
        package = Path(directory)/"hashburst_tep"
        package.mkdir(mode=0o700)
        for name in ("__init__.py", "encoding.py", "identity.py", "enrollment.py"):
            (package/name).write_bytes(raw["src/hashburst_tep/"+name])
        public_trust = {k:v for k,v in trust.items() if k.startswith("tep_")}
        result = subprocess.run([sys.executable,"-I","-B","-c",TEP_VERIFY,directory],
                                input=message(dict(trust=public_trust,identity=identity,
                                    now=now,signature=signing_signature,
                                    digest=challenge_digest(challenge))),
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=15)
        require(result.returncode == 0, "native TEP enrollment or challenge verification failed")
        result = ai1.load_json(result.stdout)
        hx(result["certificate_id"],32)
        return result


def controller_statement(challenge, certificate_id):
    return dict(domain=TEP_STATUS_DOMAIN, challenge_sha256=challenge_digest(challenge),
                certificate_id=certificate_id, registered=True, revoked=False)


def verify_tep(cache, challenge, trust, identity, proof, ephemeral, now):
    fields(proof, "signing_signature transport_mac controller_status_signature")
    hx(proof["signing_signature"],64)
    hx(proof["transport_mac"],32)
    result = native_tep(cache,challenge,trust,identity,proof["signing_signature"],now)
    # A controller must freshly attest the certificate is registered and not
    # revoked; certificate possession alone does not establish active status.
    statement = controller_statement(challenge,result["certificate_id"])
    signature(trust["tep_controller_public"], proof["controller_status_signature"], statement)
    shared = X25519PrivateKey.from_private_bytes(ephemeral).exchange(
        X25519PublicKey.from_public_bytes(hx(identity["transport_public"],32)))
    expected = hmac.new(shared, TRANSPORT_DOMAIN+bytes.fromhex(challenge_digest(challenge)), hashlib.sha256).hexdigest()
    require(hmac.compare_digest(expected, proof["transport_mac"]), "TEP transport key possession mismatch")


def requests(root,node_env,cache,challenge,*,now=None):
    """Prepare exact per-role messages; never sign or disclose raw credentials."""
    root=private_root(root)
    now=int(time.time()) if now is None else now
    fields(challenge, "domain nonce issued expires context transport_challenge_public activation_authorized automatic_production_apply")
    hx(challenge["nonce"],32)
    with journal(root) as db:
        row=db.execute("SELECT payload,consumed FROM authorization WHERE nonce=?",(challenge["nonce"],)).fetchone()
        require(row== (message(challenge),0) and challenge["issued"]<=now<challenge["expires"],
                "unknown, expired or consumed authorization challenge")
    trust,binding,identity,address,context=load_context(root,node_env,now)
    require(context==challenge["context"],"authorization context changed")
    result=native_tep(cache,challenge,trust,identity,None,now)
    return {"schema":"hashburst-r3-private-signing-requests-v1",
            "pools":{pid:pool_statement(challenge,pid,profile) for pid,profile in binding["profiles"].items()},
            "tep":{"signing_message_hex":result["signing_message_hex"],
                   "controller_statement":controller_statement(challenge,result["certificate_id"]),
                   "transport_challenge_public":challenge["transport_challenge_public"],
                   "transport_mac_message_hex":(TRANSPORT_DOMAIN+bytes.fromhex(challenge_digest(challenge))).hex()},
            "hbt":{"expected_address":address,"sha256":hbt_digest(challenge).hex(),
                   "message": {"domain":HBT_DOMAIN,"challenge_sha256":challenge_digest(challenge)}},
            "activation_authorized":False}


def verify(root, node_env, cache, challenge, proofs, *, now=None):
    root = private_root(root)
    clock_is_live = now is None
    now = int(time.time()) if clock_is_live else now
    fields(challenge, "domain nonce issued expires context transport_challenge_public activation_authorized automatic_production_apply")
    hx(challenge["nonce"],32)
    require(challenge["domain"] == DOMAIN and challenge["activation_authorized"] is False
            and challenge["automatic_production_apply"] is False
            and type(challenge["issued"]) is int and type(challenge["expires"]) is int
            and challenge["issued"] <= now < challenge["expires"] <= challenge["issued"]+TTL,
            "expired or invalid authorization challenge")
    fields(proofs, "pools tep hbt_signature")
    trust,binding,identity,address,context = load_context(root,node_env,now)
    require(challenge["context"] == context and challenge["expires"] <= binding["expires"],
            "authorization context changed")
    with journal(root) as db:
        with db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT payload,ephemeral,consumed FROM authorization WHERE nonce=?",
                             (challenge["nonce"],)).fetchone()
            require(row is not None and row[0] == message(challenge) and row[2] == 0
                    and isinstance(row[1], bytes) and len(row[1]) == 32, "unknown or consumed authorization challenge")
            pool_proofs = proofs["pools"]
            require(isinstance(pool_proofs,dict) and set(pool_proofs) == set(binding["profiles"]),
                    "each configured profile requires independent pool evidence")
            for pid,profile in binding["profiles"].items():
                signature(trust["pool_authorities"][profile["pool"]], pool_proofs[pid],
                          pool_statement(challenge,pid,profile))
            verify_tep(cache,challenge,trust,identity,proofs["tep"],row[1],now)
            verify_hbt(challenge,proofs["hbt_signature"],address)
            final_now = int(time.time()) if clock_is_live else now
            require(final_now < challenge["expires"] and load_context(root,node_env,final_now)[-1] == context,
                    "authorization expired or inputs changed during verification")
            # Consume only after all checks; no raw identifiers/proofs in receipt.
            require(db.execute("UPDATE authorization SET consumed=1,ephemeral=NULL WHERE nonce=? AND consumed=0",
                               (challenge["nonce"],)).rowcount == 1, "authorization replay")
    return {"schema":"hashburst-r3-private-authorization-result-v1",
            "worker_binding_signature_verified":True, "pool_attestations_verified":True,
            "tep_identity_certificate_and_key_possession_verified":True, "hbt_key_possession_verified":True,
            "scope":"under_independently_configured_local_trust",
            "external_evidence_independently_retrieved":False, "production_mining_tested":False,
            "production_operation_decision":"HOLD", "technical_release_decision":"NOT_EVALUATED",
            "activation_authorized":False, "automatic_production_apply":False}
