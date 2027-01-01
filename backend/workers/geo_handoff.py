"""One scheduler tick. No client messages, fee collection or automatic approvals."""
import json
import time

from backend.services.geo_insights import reconcile


if __name__ == "__main__":
    from backend.core.database import SessionLocal
    with SessionLocal() as db:
        print(json.dumps(reconcile(db, int(time.time()))))
