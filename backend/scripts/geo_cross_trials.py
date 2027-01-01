"""Two counterbalanced rounds. Emit one JSON line per completed synthetic article."""

import argparse
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import ExitStack

from backend.scripts.geo_industry_soak import capacity, run

MODELS = ("geo-qwen:7b", "geo-qwen:14b")
LENGTHS = (2000, 3500, 5000)


def groups():
    for r in range(2):
        for model in MODELS if r == 0 else MODELS[::-1]:
            yield r + 1, model, [(i, LENGTHS[(i + r) % 3]) for i in range(6)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", choices=(1, 2), type=int, default=1)
    args = parser.parse_args()
    saved = {
        k: os.getenv(k)
        for k in ("GEO_GENERATION_MODE", "GEO_LOCAL_STYLE", "GEO_DEEP_MODEL")
    }
    failed = False
    with ExitStack() as stack:
        if not all(stack.enter_context(capacity()) for _ in range(args.workers)):
            parser.error("可用本机槽位不足")
        started = time.monotonic()
        try:
            os.environ.update(GEO_GENERATION_MODE="ollama", GEO_LOCAL_STYLE="auto")
            with ThreadPoolExecutor(max_workers=args.workers) as pool:
                for rnd, model, cases in groups():
                    os.environ["GEO_DEEP_MODEL"] = model
                    jobs = [pool.submit(run, i, n, strict=True) for i, n in cases]
                    for future in as_completed(jobs):
                        row = future.result()
                        row.update(
                            round=rnd, elapsed=round(time.monotonic() - started, 2)
                        )
                        print(json.dumps(row, ensure_ascii=False), flush=True)
                        failed |= not row["passed"] or row["model"] != model
        finally:
            for key, value in saved.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
