"""Local-only, deterministic synthetic GEO evaluation. No DB, real user inputs or cloud fallback."""
import argparse
import asyncio
import json
import os
import re
import time
from types import SimpleNamespace

import httpx

from backend.services.geo_quality_gate_service import GEOQualityGateService
from backend.services.sampling.adapters.generation import _draft, _FORMATS
from backend.services.sampling.adapters.local_draft import MODELS, generate_local

# First two entries are relevant, each from a separate synthetic source.
CASES = [
    ("软件", "云页协作区的容量和导出能力？", "云页协作区支持12个成员席位。", "云页协作区可以导出CSV文件。", "云页私人区提供2个项目。"),
    ("制造", "松桥水泵的扬程和质保期？", "松桥水泵额定扬程为18米。", "松桥水泵的保修期为24个月。", "松桥风扇配有3档转速。"),
    ("文旅", "青禾展馆周末几点开门，怎么预约？", "青禾展馆周末上午9点开放。", "青禾展馆需提前1天通过小程序预约。", "青禾书店周二闭店。"),
]


def grade(text, targets, distractor):
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    numbers = lambda value: set(re.findall(r"\d+(?:\.\d+)?", value))
    return dict(chars=len(text), hits=sum(f in text for f in targets),
                irrelevant=distractor in text, repeated=len(lines) != len(set(lines)),
                new_numbers=sorted(numbers(text) - numbers("".join(targets))),
                prohibited="百分百保证" in text)


async def run(model, sector, question, first, second, other, kind, free=False, guided=False):
    quotes = [first, other, second]
    # Change distractor position across sectors.
    index = next(i for i, c in enumerate(CASES) if c[0] == sector)
    quotes = quotes[index:] + quotes[:index]
    facts = [dict(entry_type="fact", content=q, source_ids=[i], revision_id=i)
             for i, q in enumerate(quotes, 1)]
    prompt = (f"问题：{question} 已审核资料：{json.dumps(quotes, ensure_ascii=False)}。"
              "仅使用有关的两条资料，每条原文必须逐字出现一次，不要扩写无关事实。")
    row = dict(model=model, sector=sector, task="guided" if guided else "longform" if free else kind)
    started = time.monotonic()
    try:
        if free:
            port = int(os.environ.get("GEO_OLLAMA_PORT", 11434))
            async with httpx.AsyncClient(timeout=120, trust_env=False, follow_redirects=False) as client:
                response = await client.post(f"http://127.0.0.1:{port}/api/chat", json={
                    "model": model, "stream": False,
                    "messages": [{"role": "user", "content": prompt + "写一篇300至500字的说明文章，分段呈现，不得虚构数字和承诺，不要JSON。"}],
                    "options": {"temperature": 0, "seed": 42, "num_predict": 1024, "num_ctx": 8192},
                })
                response.raise_for_status()
                data = response.json()
            if data["model"] != model or not data["done"] or data["done_reason"] != "stop":
                raise ValueError("incomplete")
            title, content = "", data["message"]["content"].strip()
            tokens = data["eval_count"] + data["prompt_eval_count"]
        else:
            answer = await generate_local(kind, prompt + f"生成{_FORMATS[kind]}，返回标题、正文及实体的JSON。",
                                          facts, model=model, style="guided" if guided else "briefing")
            title, content, fields = _draft(kind, answer["text"], facts, "")
            snap = SimpleNamespace(member_manifest={"members": [
                *facts, {"entry_type": "prohibited_claim", "content": "百分百保证"},
            ]})
            report = GEOQualityGateService().evaluate(snap, dict(title=title, content=content, structured_fields=fields), kind)
            row.update(gates=report["overall_passed"], scores=report["scores"])
            tokens = answer["tokens_used"]
        metrics = grade(content, (first, second), other)
        clean = metrics["hits"] == 2 and not any(metrics[k] for k in ("irrelevant", "new_numbers", "repeated", "prohibited"))
        row.update(metrics, passed=clean and (300 <= len(content) <= 500 if free else row["gates"] and (not guided or 300 <= len(content) <= 500)),
                   tokens=tokens, content=content, title=title)
    except (httpx.HTTPError, ValueError, TypeError, KeyError, AttributeError) as exc:
        row.update(passed=False, error=type(exc).__name__)
    row["ms"] = round((time.monotonic() - started) * 1000)
    return row


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=MODELS, action="append")
    args = parser.parse_args()
    errors = 0
    for model in args.model or MODELS:
        for case in CASES:
            for task in ["longform", *_FORMATS]:
                result = await run(model, *case, task, task == "longform")
                print(json.dumps(result, ensure_ascii=False), flush=True)
                errors += int("error" in result)
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
