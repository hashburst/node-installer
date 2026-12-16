"""Private, explicitly authorized CryptoMining -> official AI1 -> HM1 bridge.

The legacy download-list is discovery, not authority. A trusted operator/
registration issuer must sign the precise local worker, route and payout
binding. Its evidence assertions are not independent pool ownership proofs.
"""
import hashlib
import hmac
import re
import time

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from lib import v221_ai1_release as ai1
from lib.ai1_adapter import candidate
from lib.foundation_enrollment import message
from lib.hm1_adapter import config_routes, preflight, read_config
from lib.mining_provisioner import recover
from lib.mining_runtime import provision_hm1
from lib.v221_legacy_contract import parse_snapshot

DOMAIN = "hashburst-cryptomining-worker-binding-v1"
SEAL = "hashburst-ai1-local-execution-v1"
FIELDS = {"domain", "worker", "alias", "worker_digest", "license_type", "issued",
          "expires", "intent_public", "registration_commitment", "payout_commitment",
          "ai1_policy_sha256", "profiles"}
PROFILE_FIELDS = {"pool", "algorithm", "endpoint", "route_commitment",
                  "payout_commitment", "payout_evidence_sha256"}
POOLS = {"NiceHash", "ViaBTC", "Nanopool", "Zpool"}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def is_digest(value):
    return isinstance(value, str) and re.fullmatch(r"[a-f0-9]{64}", value) is not None and value != "0"*64


def commitment(key, domain, value):
    """Private, domain-separated commitment; raw API keys never enter receipts."""
    require(isinstance(key, bytes) and len(key) == 32, "private binding key required")
    return hmac.new(key, ai1.canonical({"domain": domain, "value": value}), hashlib.sha256).hexdigest()


def route_commitment(key, route):
    # Enable flags are the ONLY mutable pool fields in the recognized renderer.
    return commitment(key, "hm1-route-v1", {k: v for k, v in route.items() if k != "enabled"})


def selected_record(snapshot, registration_signature, registration_apikey):
    rows, _ = parse_snapshot(ai1.read_file(snapshot, private=True))
    require(isinstance(registration_signature, str) and bool(registration_signature)
            and isinstance(registration_apikey, str) and bool(registration_apikey),
            "explicit registration credentials required")
    def equal(left, right):
        return hmac.compare_digest(left.encode(), right.encode())
    by_signature = [r for r in rows if equal(r["signature"], registration_signature)]
    by_key = [r for r in rows if equal(r["apikey"], registration_apikey)]
    require(len(by_signature) == len(by_key) == 1 and by_signature[0] is by_key[0],
            "registration credentials missing, ambiguous or mismatched")
    row = by_key[0]
    require(bool(row["type"]) and bool(row["wallets"]), "registered license and wallet references required")
    return row


def verify_binding(binding, signature, authority_public, *, key, snapshot,
                   registration_signature, registration_apikey, config, now=None):
    now = int(time.time()) if now is None else now
    require(isinstance(binding, dict) and set(binding) == FIELDS and binding["domain"] == DOMAIN,
            "unsupported worker binding")
    try:
        Ed25519PublicKey.from_public_bytes(authority_public).verify(signature, message(binding))
    except (InvalidSignature, ValueError, TypeError):
        raise ValueError("worker binding signature invalid") from None
    require(type(binding["issued"]) is int and type(binding["expires"]) is int
            and binding["issued"] <= now < binding["expires"] <= binding["issued"] + 86400,
            "worker binding expired or invalid")
    require(all(isinstance(binding[k], str) and re.fullmatch(r"[A-Za-z0-9._:-]{1,128}", binding[k])
                for k in ("worker", "alias")), "worker identifiers invalid")
    require(all(is_digest(binding[k]) for k in ("worker_digest", "intent_public",
                "registration_commitment", "payout_commitment", "ai1_policy_sha256")),
            "worker binding digest invalid")
    row = selected_record(snapshot, registration_signature, registration_apikey)
    require(binding["license_type"] in ("node", "hpc") and binding["license_type"] in row["type"],
            "worker license not authorized")
    require(hmac.compare_digest(binding["registration_commitment"], commitment(key, "registration-v1", row))
            and hmac.compare_digest(binding["payout_commitment"], commitment(key, "payout-v1", row["wallets"])),
            "registration or payout commitment mismatch")
    routes, active = config_routes(config)
    require(config["api"]["worker-id"] == binding["alias"], "HM1 worker alias mismatch")
    profiles = binding["profiles"]
    require(isinstance(profiles, dict) and 2 <= len(profiles) <= 64,
            "authorized profile mapping required")
    endpoints = set()
    for profile_id, profile in profiles.items():
        require(is_digest(profile_id) and isinstance(profile, dict) and set(profile) == PROFILE_FIELDS,
                "invalid authorized profile")
        endpoint = profile["endpoint"]
        require(isinstance(endpoint, str) and endpoint in routes and endpoint not in endpoints
                and profile["pool"] in POOLS and profile["algorithm"] == routes[endpoint]["algo"] == "rx/0",
                "unrecognized or ambiguous authorized route")
        endpoints.add(endpoint)
        route = routes[endpoint]
        require(route.get("rig-id") == binding["alias"]
                and route["user"] == routes[active]["user"]
                and registration_apikey not in (route["user"], route["pass"])
                and registration_signature not in (route["user"], route["pass"]),
                "worker, account or registration-secret separation mismatch")
        require(is_digest(profile["route_commitment"]) and hmac.compare_digest(
                    profile["route_commitment"], route_commitment(key, route))
                and profile["payout_commitment"] == binding["payout_commitment"]
                and is_digest(profile["payout_evidence_sha256"]),
                "authorized route or payout evidence mismatch")
    require(endpoints == set(routes), "unbound HM1 pool route")
    return active


def _policy(binding, seal):
    return {"worker": binding["worker"], "alias": binding["alias"],
            "worker_digest": binding["worker_digest"], "algorithms": ["rx/0"],
            "credential_ref": seal["mac"],
            "profiles": {k: {field: v[field] for field in ("pool", "algorithm", "endpoint")}
                         for k, v in binding["profiles"].items()}}


def _validate_report(binding, report, active, now):
    require(report.get("policy_sha256") == binding["ai1_policy_sha256"],
            "unapproved AI1 policy")
    advisory = candidate(report, worker_digest=binding["worker_digest"], now=now)
    require(advisory is not None, "official AI1 hold")
    row = next(r for r in report["decisions"] if r.get("worker") == binding["worker_digest"])
    profiles = binding["profiles"]
    current = profiles.get(row.get("current_profile"))
    target = profiles.get(advisory["profile"])
    require(current is not None and current["endpoint"] == active and target is not None
            and current["endpoint"] != target["endpoint"], "AI1 current or candidate route not authorized")
    models = row.get("model")
    require(isinstance(models, dict), "AI1 empirical profile evidence missing")
    for profile_id, profile in ((row["current_profile"], current), (advisory["profile"], target)):
        model = models.get(profile_id)
        require(isinstance(model, dict), "AI1 empirical profile missing")
        work = model.get("workload")
        require(isinstance(work, list) and len(work) == 1 and isinstance(work[0], dict)
                and work[0].get("pools") == [profile["pool"]]
                and work[0].get("algorithms") == ["RandomX"]
                and work[0].get("miner") == "HashburstMiner"
                and work[0].get("version") == "6.22.0"
                and ai1.sha(ai1.canonical(work)) == profile_id,
                "AI1 workload digest or native algorithm mapping mismatch")
        if profile_id == advisory["profile"]:
            require(work == row.get("workload"), "AI1 candidate workload mismatch")
    sampled = row.get("sampled")
    require(type(sampled) is int and report["created_at"] - (report["expires_at"] - report["created_at"])
            <= sampled <= report["created_at"] + 30, "AI1 observation not fresh")


def _sealed(binding, report, key):
    asset, component = ai1.pins()
    payload = {"domain": SEAL, "binding_sha256": ai1.sha(message(binding)),
               "archive_sha256": asset["sha256"], "manifest_sha256": component["manifest_sha256"],
               "source_commit": component["source_commit"], "report": report}
    return {"payload": payload, "mac": commitment(key, SEAL, payload)}


def verify_seal(binding, seal, key):
    require(isinstance(seal, dict) and set(seal) == {"payload", "mac"} and is_digest(seal["mac"]),
            "invalid AI1 execution seal")
    payload = seal["payload"]
    require(isinstance(payload, dict) and isinstance(payload.get("report"), dict),
            "invalid AI1 execution payload")
    expected = _sealed(binding, payload["report"], key)
    require(payload == expected["payload"] and hmac.compare_digest(seal["mac"], expected["mac"]),
            "AI1 execution seal or release mismatch")
    return payload["report"]


def _verified_config(root, target, binding, signature, authority_public, inputs):
    config = read_config(root, target)
    active = verify_binding(binding, signature, authority_public, config=config, **inputs)
    return config, active


def prepare(root, target, binding, signature, authority_public, *, key, snapshot,
            registration_signature, registration_apikey, cache, history,
            identity, ai1_policy, market):
    """Execute the actual release and prepare a private, non-authorizing plan.

    The caller must ask the approved intent signer to sign the resulting
    credential_ref, worker, algorithm, pool, sequence and expiry separately.
    """
    inputs = dict(key=key, snapshot=snapshot, registration_signature=registration_signature,
                  registration_apikey=registration_apikey)
    config, active = _verified_config(root, target, binding, signature, authority_public, inputs)
    require(isinstance(identity, (list, tuple)) and len(identity) == 3
            and identity[1] == binding["alias"], "AI1 worker alias not bound")
    require(ai1.sha(ai1.canonical(ai1_policy)) == binding["ai1_policy_sha256"], "unapproved AI1 policy")
    worker, report = ai1.recommend(cache, history, ai1_policy, market, identity)
    require(worker == binding["worker_digest"], "AI1 history identity mismatch")
    require(int(time.time()) < binding["expires"], "worker binding expired")
    _validate_report(binding, report, active, int(time.time()))
    seal = _sealed(binding, report, key)
    plan = preflight(config, policy=_policy(binding, seal), report=report)
    return {"seal": seal, "intent_fields": {k: plan[k] for k in
            ("worker", "pool", "algorithm", "credential_ref")},
            "expires_at_max": min(binding["expires"], report["expires_at"]),
            "activation_authorized": False}


def apply(root, target, binding, binding_signature, authority_public, *, key, snapshot,
          registration_signature, registration_apikey, seal, intent, intent_signature,
          trusted_intent_public, runtime):
    """Apply only a fresh signed intent over a verified official shadow advisory."""
    # Recovery obligation precedes all currently supplied authorization inputs.
    runtime.bind()
    if recover(root, target, lambda: runtime.acknowledge(root, target)):
        raise RuntimeError("interrupted HM1 configuration reconciled; fresh authorization required")
    inputs = dict(key=key, snapshot=snapshot, registration_signature=registration_signature,
                  registration_apikey=registration_apikey)
    config, active = _verified_config(root, target, binding, binding_signature, authority_public, inputs)
    require(isinstance(trusted_intent_public, bytes) and trusted_intent_public.hex() == binding["intent_public"],
            "worker intent issuer mismatch")
    report = verify_seal(binding, seal, key)
    _validate_report(binding, report, active, int(time.time()))
    require(type(intent.get("expires")) is int and intent["expires"] <= min(binding["expires"], report["expires_at"]),
            "intent exceeds worker or advisory authorization")
    policy = _policy(binding, seal)
    plan = preflight(config, policy=policy, report=report)
    require(all(plan[k] == intent.get(k) for k in ("worker", "pool", "algorithm", "credential_ref")),
            "HM1 signed plan mismatch")
    return provision_hm1(root, target, intent, intent_signature, trusted_intent_public,
                         policy=policy, report=report, runtime=runtime)
