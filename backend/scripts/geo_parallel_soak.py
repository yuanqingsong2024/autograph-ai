"""Run six strict synthetic tasks or the full two-round matrix in three local slots."""

import argparse
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import ExitStack

from backend.scripts.geo_industry_soak import (
    ALL_SAMPLES,
    SAMPLES,
    TRIALS,
    capacity,
    run,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--expanded",
        action="store_true",
        help="原六行业及租赁、档案两个通用深度场景，独立种子两轮",
    )
    parser.add_argument(
        "--twelve", action="store_true", help="十二行业严格双稿，独立种子三轮"
    )
    args = parser.parse_args()
    compare = args.expanded or args.twelve or os.getenv("GEO_COMPARE_TRIAL") == "1"
    os.environ.update(GEO_GENERATION_MODE="ollama", GEO_LOCAL_STYLE="auto")
    with ExitStack() as stack:
        if not all(stack.enter_context(capacity()) for _ in range(3)):
            raise RuntimeError("演练需要三个空闲本机槽位")
        begin = time.monotonic()
        failed = False
        paired = 0
        with ThreadPoolExecutor(max_workers=3) as pool:
            indices = (
                [*range(6), *range(len(SAMPLES), len(TRIALS))]
                if args.expanded
                else list(range(6))
            )
            if args.twelve:
                indices = [*range(6), *range(len(SAMPLES), len(ALL_SAMPLES))]
            rounds = 3 if args.twelve else 2 if args.expanded else 1
            for trial in range(1, rounds + 1):
                jobs = [
                    pool.submit(run, i, 2000, strict=True, compare=compare, trial=trial)
                    for i in indices
                ]
                for job in as_completed(jobs):
                    row = job.result()
                    row["elapsed"] = round(time.monotonic() - begin, 2)
                    print(json.dumps(row, ensure_ascii=False), flush=True)
                    failed |= not row["passed"]
                    paired += int(row["passed"] and len(row.get("candidates", [])) == 2)
        if args.expanded or args.twelve:
            failed |= 10 * paired < 9 * (rounds * len(indices))
        return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
