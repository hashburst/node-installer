"""Shadow recommendations are advisory, never authorization."""
import time

def candidate(report, *, worker_digest, now=None):
    now = int(time.time()) if now is None else now
    if report.get("schema") != "hashburst-accelerator-shadow-v1" or report.get("mode") != "shadow" or report.get("apply_supported") is not False:
        raise ValueError("unsupported AI1 report")
    created, expires = report["created_at"], report["expires_at"]
    if type(created) is not int or type(expires) is not int or not created <= now < expires:
        raise ValueError("expired AI1 report")
    rows = [r for r in report["decisions"] if r.get("worker") == worker_digest]
    if len(rows) != 1:
        raise ValueError("ambiguous worker")
    row = rows[0]
    if row.get("action") != "recommend_profile":
        return None
    return {"profile": row["candidate_profile"], "activation_authorized": False}
