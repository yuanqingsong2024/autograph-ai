"""Read-only local readiness indicators. No job, customer, or model prompts in output."""
import json
import os
import shutil
import time
from pathlib import Path

import httpx

from backend.models.geo_trusted_models import GEOProductionPlan


def inspect(db, env, now):
    plans = db.query(GEOProductionPlan)
    free = shutil.disk_usage(Path.cwd()).free
    stats = dict(blocked=plans.filter_by(state="blocked").count(),
                 late=plans.filter_by(state="active").filter(GEOProductionPlan.due < now-600).count(),
                 disk_free_bytes=free, low_disk=free < int(env.get("GEO_MIN_DISK_BYTES", 2**30)),
                 ollama_unavailable=False)
    if env.get("GEO_GENERATION_MODE") == "ollama":
        try:
            port = int(env.get("GEO_OLLAMA_PORT", "11434"))
            with httpx.Client(trust_env=False, timeout=5) as client:
                response = client.get(f"http://127.0.0.1:{port}/api/ps")
                response.raise_for_status()
                models = response.json()["models"]
                stats.update(loaded_models=len(models), loaded_bytes=sum(m["size"] for m in models),
                             vram_bytes=sum(m["size_vram"] for m in models)
                             if all(isinstance(m.get("size_vram"),int) for m in models) else None)
        except (httpx.HTTPError, ValueError, KeyError, TypeError):
            stats["ollama_unavailable"] = True
    return stats


def unhealthy(stats):
    return any(stats[k] for k in ("blocked", "late", "low_disk", "ollama_unavailable"))


if __name__ == "__main__":
    from backend.core.database import SessionLocal
    with SessionLocal() as db:
        result = inspect(db, os.environ, int(time.time()))
        print(json.dumps(result))
        raise SystemExit(int(unhealthy(result)))
