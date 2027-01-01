"""One scheduled tick. Run after schema preflight; no publishing and no external calls."""
import json

from backend.services.geo_studio import tick


if __name__ == "__main__":
    from backend.core.database import SessionLocal
    with SessionLocal() as db:
        result = tick(db)
        print(json.dumps(result))
        raise SystemExit(1 if result["transient"] else 0)
