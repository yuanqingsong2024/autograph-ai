"""Run only in a fresh local rehearsal cluster, never a configured application DB."""

import argparse
import json
import os
import secrets
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from backend.scripts.rehearse_geo_delivery import ROOT, postgres


def benchmark(env,seconds,workers,batches=20000):
    from sqlalchemy import create_engine, event
    from sqlalchemy.orm import Session

    from backend.models.geo_trusted_models import GEODraftBatch, GEOGenerationJob
    from backend.routers.geo_production import page
    from backend.tests.services.test_geo_workers import _generation_context

    engine = create_engine(env["DATABASE_URL"])
    if engine.url.host != "127.0.0.1" or engine.url.username != "rehearse":
        raise RuntimeError("仅允许临时演练库")
    with Session(engine) as db:
        if db.query(GEODraftBatch).count() or db.query(GEOGenerationJob).count():
            raise RuntimeError("非空演练库")
        ctx = _generation_context(db)
        user = ctx["user_id"]
        for start in range(1, batches+1, 500):
            db.execute(
                GEODraftBatch.__table__.insert(),
                [
                    {
                        "id": i,
                        "user_id": user,
                        "org_id": 1 if i % 2 else 2,
                        "campaign_id": ctx["campaign_id"],
                        "request_id": str(i),
                        "created": i,
                        "fingerprint": str(i),
                        "job_ids": [2 * i - 1, 2 * i],
                    }
                    for i in range(start, start + 500)
                ],
            )
            db.execute(
                GEOGenerationJob.__table__.insert(),
                [
                    {
                        "id": i,
                        "user_id": user,
                        "campaign_id": ctx["campaign_id"],
                        "knowledge_snapshot_id": ctx["snapshot_id"],
                        "question_set_id": ctx["question_set_id"],
                        "question_ids": [ctx["question_id"]],
                        "request_hash": str(i),
                        "generation_type": "article",
                        "status": "failed" if i % 2 else "queued",
                        "attempt_count": 1,
                    }
                    for i in range(2 * start - 1, 2 * start + 999)
                ],
            )
        db.commit()
        db.connection().exec_driver_sql("ANALYZE geo_draft_batches")
        db.connection().exec_driver_sql("ANALYZE geo_generation_jobs")
        db.commit()

    def sample(i):
        with Session(engine) as db:
            connection = db.connection()
            calls = []
            event.listen(
                connection, "before_cursor_execute", lambda *args: calls.append(1)
            )
            before = batches - (i * 193) % (batches - 1000)
            start = time.perf_counter()
            rows = page(db, user, 1, before)["items"]
            ms = (time.perf_counter() - start) * 1000
            if (
                len(calls) != 2
                or len(rows) != 20
                or not all(
                    r["id"] < before and r["id"] % 2 and r["failed"] == 1 for r in rows
                )
            ):
                raise AssertionError("查询次数或租户分页不符")
            return ms

    started=time.monotonic()
    timings=[]
    windows=[]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        while not timings or time.monotonic()-started < seconds:
            batch=sorted(pool.map(sample,range(len(timings),len(timings)+200)))
            windows.append(batch[189])
            timings.extend(batch)
            if engine.pool.checkedout():
                raise AssertionError("有连接未归还")
    timings.sort()
    p95=timings[int(len(timings)*0.95)-1]
    engine.dispose()
    print(
        json.dumps(
            {
                "batches": batches,
                "jobs": batches * 2,
                "requests": len(timings),
                "seconds":round(time.monotonic()-started,2),
                "max_window_p95_ms":round(max(windows),2),
                "connections_out":0,
                "concurrency": workers,
                "sql_per_page": 2,
                "p50_ms": round(timings[len(timings)//2-1], 2),
                "p95_ms": round(p95, 2),
                "max_ms": round(max(timings), 2),
            }
        )
    )
    if max(windows) > 200:
        raise RuntimeError("P95 超过本机 200ms 验收线")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds",type=int,default=0)
    parser.add_argument("--workers",type=int,default=4)
    parser.add_argument("--batches", type=int, choices=(20000,50000,100000), default=20000)
    args=parser.parse_args()
    if not 1<=args.workers<=32 or not 0<=args.seconds<=14400:
        parser.error("并发为 1–32，时长为 0–14400 秒")
    env = {
        k: os.environ[k]
        for k in ("PATH", "TMPDIR", "LANG", "PYTHONPATH")
        if k in os.environ
    }
    env["PYTHON_DOTENV_DISABLED"] = "1"
    env["JWT_SECRET_KEY"] = secrets.token_hex(32)
    with (
        tempfile.TemporaryDirectory(dir="/tmp") as tmp,
        postgres(Path(tmp), env),
        patch.dict(os.environ, env, clear=True),
    ):
        subprocess.run(
            [
                sys.executable,
                "-m",
                "alembic",
                "-c",
                ROOT / "backend/alembic.ini",
                "upgrade",
                "head",
            ],
            check=True,
        )
        benchmark(env,args.seconds,args.workers,args.batches)


if __name__ == "__main__":
    main()
