"""Synthetic loopback-only diagnostic, not a production throughput estimate."""
import asyncio
import json
import os
import time

import httpx

from backend.scripts.compare_geo_models import CASES, run


async def main():
    port = int(os.environ.get("GEO_OLLAMA_PORT", 11434))
    async with httpx.AsyncClient(trust_env=False, timeout=10) as client:
        for case in CASES:
            row = await run("geo-qwen:14b", *case, "article", guided=True)
            print(json.dumps(row, ensure_ascii=False), flush=True)
        for model in ("geo-qwen:7b", "geo-qwen:14b"):
            for n in (1, 2):
                start = time.monotonic()
                rows = await asyncio.gather(*(run(model, *case, "article") for case in CASES[:n]))
                elapsed = time.monotonic() - start
                resp = await client.get(f"http://127.0.0.1:{port}/api/ps")
                resp.raise_for_status()
                loaded = next((m for m in resp.json()["models"] if m["name"] == model), {})
                print(json.dumps(dict(model=model, concurrency=n, seconds=round(elapsed, 2),
                                      latency_ms=[r["ms"] for r in rows], passed=sum(r["passed"] for r in rows),
                                      loaded_bytes=loaded.get("size"), vram_bytes=loaded.get("size_vram"))), flush=True)


if __name__ == "__main__":
    asyncio.run(main())
