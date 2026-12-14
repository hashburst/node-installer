"""Explicit signed provisioning; local policy and observer must be trusted."""
import hashlib
from lib.foundation_enrollment import message
from lib.ai1_adapter import candidate
from lib.rainbowminer_adapter import render_setup
from lib.mining_provisioner import apply, recover

def provision(root, target, intent, signature, trusted_public, *, policy, report, service, observe, now=None):
    def restart():
        if service.restart() is not True:
            raise RuntimeError("service restart not verified")
    if recover(root,target,restart):
        raise RuntimeError("interrupted configuration reconciled; fresh authorization required")
    # The signed credential reference commits to the local credential identifier,
    # worker mapping and exact advisory report, without exposing credentials.
    recommendation = candidate(report, worker_digest=policy["worker_digest"], now=now)
    if recommendation is None:
        raise ValueError("AI1 hold")
    profile = policy["profiles"].get(recommendation["profile"])
    if profile != {"pool": intent["pool"], "algorithm": intent["algorithm"]}:
        raise ValueError("recommendation does not match signed intent")
    binding = hashlib.sha256(message({"worker":policy["worker"], "alias":policy["alias"],
        "credential":policy["credential_ref"], "report":report})).hexdigest()
    if intent["credential_ref"] != binding:
        raise ValueError("signed advisory binding mismatch")
    service.verify()
    def render(old, signed):
        return render_setup(old, signed, worker_alias=policy["alias"],
                            credential_ref=binding, algorithms=policy["algorithms"])
    return apply(root,target,intent,signature,trusted_public,policy["worker"],
                 render,restart,observe,now)
