"""Conservative HM1 integration; advisory data never authorizes activation."""
import copy
import hashlib
import http.client
import json
import re
import time
from pathlib import Path

from lib.ai1_adapter import candidate
from lib.config_transaction import ConfigTransaction
from lib.foundation_enrollment import message

HM1_SHA = "7a2f0b30b80aa301b2e40d214e11fc90926d57be"


def _require(condition, reason):
    if not condition:
        raise ValueError(reason)


def _endpoint(value):
    # HM1's native summary reports host:port, without credentials or scheme.
    # Reject aliases/schemes/IPv6 until their native normalization is supported.
    _require(isinstance(value, str) and len(value) <= 253 and
             re.fullmatch(r"[a-z0-9][a-z0-9.-]*:[1-9][0-9]{0,4}", value)
             and int(value.rsplit(":", 1)[1]) <= 65535, "unsupported HM1 endpoint")
    return value


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        _require(key not in result, "duplicate HM1 configuration field")
        result[key] = value
    return result


def read_config(root, target):
    tx = ConfigTransaction(root, target)
    try:
        config = json.loads(tx.read(tx.target), object_pairs_hook=_unique_pairs,
                            parse_constant=lambda _: _require(False, "invalid JSON constant"))
    except (UnicodeError, json.JSONDecodeError):
        raise ValueError("invalid HM1 JSON") from None
    return config


def config_routes(config):
    _require(isinstance(config, dict), "HM1 configuration must be an object")
    _require(config.get("watch") is True and config.get("autosave") is False,
             "HM1 file watch required; autosave must be disabled")
    _require(all(type(config.get(k)) is int and config[k] == 0
                 for k in ("donate-level", "donate-over-proxy")), "HM1 donation must be zero")
    api, http = config.get("api"), config.get("http")
    _require(isinstance(api, dict) and isinstance(api.get("worker-id"), str)
             and bool(api["worker-id"]), "explicit HM1 worker alias required")
    _require(isinstance(http, dict) and http.get("enabled") is True
             and http.get("restricted") is True and http.get("host") == "127.0.0.1"
             and type(http.get("port")) is int and 0 < http["port"] <= 65535,
             "restricted loopback HM1 API required")
    token = http.get("access-token")
    _require(isinstance(token, str) and 24 <= len(token) <= 256
             and re.fullmatch(r"[!-~]+", token), "explicit HM1 bearer token required")
    pools = config.get("pools")
    _require(isinstance(pools, list) and bool(pools), "preconfigured HM1 pools required")
    routes, active = {}, []
    for entry in pools:
        _require(isinstance(entry, dict) and type(entry.get("enabled")) is bool,
                 "explicit HM1 pool enable flags required")
        endpoint = _endpoint(entry.get("url"))
        _require(endpoint not in routes, "ambiguous HM1 endpoint")
        _require(isinstance(entry.get("algo"), str) and bool(entry["algo"])
                 and isinstance(entry.get("user"), str) and bool(entry["user"])
                 and isinstance(entry.get("pass"), str), "explicit HM1 pool configuration required")
        routes[endpoint] = entry
        if entry["enabled"]:
            active.append(endpoint)
    _require(len(active) == 1, "exactly one enabled HM1 pool required")
    return routes, active[0]


def preflight(config, *, policy, report, now=None):
    routes, active = config_routes(config)
    _require(config["api"]["worker-id"] == policy["alias"], "HM1 worker alias mismatch")
    _require(all(isinstance(policy.get(k), str) and policy[k]
                 for k in ("worker", "alias", "worker_digest", "credential_ref")),
             "missing local HM1 worker policy")
    advisory = candidate(report, worker_digest=policy["worker_digest"], now=now)
    _require(advisory is not None, "AI1 hold")
    profile = policy["profiles"].get(advisory["profile"])
    _require(isinstance(profile, dict) and set(profile) == {"pool", "algorithm", "endpoint"},
             "unknown HM1 profile")
    endpoint = _endpoint(profile["endpoint"])
    _require(endpoint in routes and routes[endpoint]["algo"] == profile["algorithm"]
             and profile["algorithm"] in policy["algorithms"], "HM1 route not locally provisioned")
    _require(endpoint != active, "HM1 no-op route change")
    # Do not silently select a different local account/wallet or pool-side
    # worker identifier. Cross-account payout equivalence requires a separate
    # authorized provisioning proof, not an AI1 recommendation.
    _require(all(routes[endpoint].get(k) == routes[active].get(k)
                 for k in ("user", "rig-id")), "HM1 payout or worker identity differs")
    # Bind the complete pre-change config and the exact advisory/profile to the
    # signed credential reference; never emit the config or its secrets.
    binding = hashlib.sha256(message({
        "domain": "hashburst-hm1-advisory-v1", "worker": policy["worker"],
        "alias": policy["alias"], "credential": policy["credential_ref"],
        "configuration_sha256": hashlib.sha256(message(config)).hexdigest(),
        "profile": profile, "report": report})).hexdigest()
    return dict(worker=policy["worker"], alias=policy["alias"], **profile,
                credential_ref=binding, activation_authorized=False)


def render_config(old, signed, plan):
    routes, active = config_routes(old)
    _require(all(signed.get(k) == plan[k] for k in
                 ("worker", "pool", "algorithm", "credential_ref")), "signed HM1 binding mismatch")
    endpoint = plan["endpoint"]
    _require(endpoint in routes and endpoint != active
             and routes[endpoint]["algo"] == plan["algorithm"], "HM1 target route mismatch")
    result = copy.deepcopy(old)
    for entry in result["pools"]:
        entry["enabled"] = entry["url"] == endpoint
    # Apart from the two enable flags no configuration value is synthesized.
    config_routes(result)
    return result


def _nonnegative(value):
    return type(value) is int and value >= 0


def collect(config):
    routes, active = config_routes(config)
    api = config["http"]
    client = http.client.HTTPConnection("127.0.0.1", api["port"], timeout=2)
    try:
        client.request("GET", "/2/summary",
                       headers={"Authorization": "Bearer " + api["access-token"]})
        response = client.getresponse()
        _require(response.status == 200, "HM1 authenticated summary unavailable")
        body = response.read(1048577)
        _require(len(body) <= 1048576, "HM1 summary too large")
        summary = json.loads(body, object_pairs_hook=_unique_pairs)
    except (OSError, http.client.HTTPException, UnicodeError, json.JSONDecodeError):
        raise ValueError("HM1 native summary unavailable") from None
    finally:
        client.close()
    _require(isinstance(summary, dict) and summary.get("worker_id") == config["api"]["worker-id"]
             and type(summary.get("donate_level")) is int and summary["donate_level"] == 0
             and _nonnegative(summary.get("uptime")), "HM1 identity or donation mismatch")
    remote, results = summary.get("connection"), summary.get("results")
    _require(isinstance(remote, dict) and isinstance(results, dict)
             and _nonnegative(results.get("shares_good"))
             and _nonnegative(results.get("shares_total"))
             and results["shares_total"] >= results["shares_good"], "invalid HM1 native counters")
    checks = {
        "endpoint": remote.get("pool") == active,
        "algorithm": remote.get("algo") == routes[active]["algo"],
        "connection_uptime": _nonnegative(remote.get("uptime_ms")) and remote["uptime_ms"] > 0,
        "job_difficulty": _nonnegative(remote.get("diff")) and remote["diff"] > 0,
    }
    healthy = all(checks.values())
    return {"quality": "native-api", "alias": summary["worker_id"], "endpoint": active,
            "algorithm": routes[active]["algo"], "healthy": healthy,
            "health_checks": checks,
            "uptime": summary["uptime"], "accepted": results["shares_good"],
            "rejected": results["shares_total"] - results["shares_good"],
            "sampled": int(time.time()), "activation_authorized": False}


def linux_process_identity(pid, binary, target):
    """Trusted local Linux PID binding; no process is started or restarted."""
    proc = Path("/proc") / str(pid)
    expected_binary, expected_target = Path(binary).resolve(strict=True), Path(target).resolve(strict=True)
    try:
        _require(type(pid) is int and pid > 1 and (proc / "exe").resolve(strict=True) == expected_binary,
                 "HM1 process executable mismatch")
        args = (proc / "cmdline").read_bytes().split(b"\0")
        _require(args[1:] == [b"-c", str(expected_target).encode(), b""],
                 "HM1 process configuration mismatch")
        fields = (proc / "stat").read_text().rsplit(")", 1)[1].split()
        _require(fields[0] not in ("Z", "X"), "HM1 process not running")
        return pid, int(fields[19])
    except (OSError, IndexError, UnicodeError):
        raise ValueError("HM1 process identity unavailable") from None


class NativeRuntime:
    """Observe HM1's file watcher; acknowledgement never restarts the miner.

    The caller provides a trusted PID/start identity reader (Linux helper above).
    """
    def __init__(self, process_identity, *, timeout=20):
        _require(1 < timeout <= 120, "invalid HM1 acknowledgement timeout")
        self.process_identity = process_identity
        self.timeout = timeout
        self.identity = None
        self.uptime = None

    def bind(self):
        identity = self.process_identity()
        _require(isinstance(identity, tuple) and len(identity) == 2
                 and type(identity[0]) is int and identity[0] > 1
                 and identity[1] is not None, "invalid HM1 process identity")
        self.identity, self.uptime = identity, None

    def _same_process(self):
        if self.identity is None or self.process_identity() != self.identity:
            raise RuntimeError("HM1 process changed")

    def sample(self, config):
        self._same_process()
        result = collect(config)
        self._same_process()
        if self.uptime is not None and result["uptime"] < self.uptime:
            raise RuntimeError("HM1 uptime regressed")
        self.uptime = result["uptime"]
        return result

    def acknowledge(self, root, target):
        # Wait across HM1's 500ms watcher debounce. Require a second healthy
        # sample for the same configuration, including on restored file bytes.
        config = read_config(root, target)
        deadline = time.monotonic() + self.timeout
        stable_since = None
        last_reason = "no native observation"
        while time.monotonic() < deadline:
            self._same_process()
            try:
                observation = self.sample(config)
            except ValueError as exc:
                observation = None
                # Keep only known static categories in diagnostics.
                known = {"HM1 authenticated summary unavailable", "HM1 summary too large",
                         "HM1 native summary unavailable", "HM1 identity or donation mismatch",
                         "invalid HM1 native counters", "duplicate HM1 configuration field"}
                last_reason = str(exc) if str(exc) in known else "native observation rejected"
            if observation and observation["healthy"]:
                if stable_since is None:
                    stable_since = time.monotonic()
                elif time.monotonic() - stable_since >= 0.75:
                    if read_config(root, target) != config:
                        raise RuntimeError("HM1 configuration changed during acknowledgement")
                    return observation
            else:
                stable_since = None
                if observation:
                    last_reason = ",".join(key for key, passed in observation["health_checks"].items() if not passed)
            time.sleep(0.25)
        raise RuntimeError("HM1 native route acknowledgement timed out: " + last_reason)
