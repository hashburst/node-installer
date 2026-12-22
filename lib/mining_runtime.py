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


def provision_hm1(root, target, intent, signature, trusted_public, *, policy, report,
                  runtime, now=None):
    """Explicit native HM1 route update; no automatic AI1 apply or restart."""
    import time
    from lib.hm1_adapter import preflight, read_config, render_config

    runtime.bind()

    def reload():
        # HM1 notices ConfigTransaction's atomic write. The same callback
        # verifies actual runtime state for apply, rollback and crash recovery.
        runtime.acknowledge(root, target)

    if recover(root, target, reload):
        raise RuntimeError("interrupted HM1 configuration reconciled; fresh authorization required")

    plan = None

    def render(old, signed):
        nonlocal plan
        # Called under the existing provisioning lock, after signed intent
        # verification and durable sequence consumption.
        if old != read_config(root, target):
            raise ValueError("HM1 configuration changed")
        plan = preflight(old, policy=policy, report=report, now=now)
        new = render_config(old, signed, plan)
        runtime.acknowledge(root, target)  # healthy rollback baseline
        return new

    def observe():
        config = read_config(root, target)
        advisory = candidate(report, worker_digest=policy["worker_digest"])
        result = runtime.sample(config)
        return dict(worker=policy["worker"], pool=plan["pool"], algorithm=result["algorithm"],
                    healthy=advisory is not None and result["healthy"] and result["endpoint"] == plan["endpoint"]
                    and int(time.time()) < intent["expires"], sampled=result["sampled"])

    return apply(root, target, intent, signature, trusted_public, policy["worker"],
                 render, reload, observe, now)
