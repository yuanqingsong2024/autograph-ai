import os, sys, json
sys.path.insert(0, '/Volumes/software/new-code/autograph-pricing')
sys.path.insert(0, '/Volumes/software/new-code/autograph-pricing/backend')
os.environ['SQLITE_DATABASE_FILE'] = '/tmp/probe_plan.db'
from fastapi.testclient import TestClient
from backend.services.resource_quota import (
    PlanLimitExceededError, PlanFrozenError, PlanNoOrgError, PlanIdentityMissingError,
)
import backend.main as m

client = TestClient(m.app, raise_server_exceptions=False)

cases = [
    ("PlanLimitExceededError", PlanLimitExceededError, dict(quota_type="website", limit=1, current=1, plan="pro", plan_id="pro")),
    ("PlanFrozenError", PlanFrozenError, dict(quota_type="website", limit=1, current=1, plan="pro", plan_id="pro")),
    ("PlanNoOrgError", PlanNoOrgError, dict(quota_type="website")),
    ("PlanIdentityMissingError", PlanIdentityMissingError, dict()),
]
out = {}
for name, cls, kw in cases:
    exc = cls(**kw)
    @m.app.get(f"/__probe_{name}")
    def _p(e=exc):
        raise e
    r = client.get(f"/__probe_{name}")
    try:
        body = r.json()
    except Exception:
        body = {}
    d = body.get("data") or {}
    out[name] = {
        "status": r.status_code,
        "error_code": body.get("error_code"),
        "data.plan": repr(d.get("plan")),
        "data.plan_id": repr(d.get("plan_id")),
        "data.keys": sorted(d.keys()) if d else None,
        "top.keys": sorted(body.keys()),
        "details.plan": repr((body.get("details") or {}).get("plan")),
        "exc.details.plan": repr((getattr(exc, "details", {}) or {}).get("plan")),
    }
    print(f"{name}: {json.dumps(out[name], ensure_ascii=False)}")

with open('/tmp/probe_plan_out.json','w') as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
print("SAVED")
