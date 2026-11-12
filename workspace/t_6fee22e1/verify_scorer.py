"""CORE-EEAT scorer 三类结果复现 + 服务核心逻辑自检（临时验证脚本，不 commit）。

根据方案 §3.3.1 / 验收 B：
1. 一票否决（T04 fail）⇒ FIX，cap_applied=true，final=min(raw,59)≤59
2. 二票否决（C01+R10 fail）⇒ BLOCK，不出 final_overall_score
3. 缺证据（80 项中 1 项 unknown）⇒ NOT_SCORED/UNDECIDED 或 NEEDS_INPUT，无分数
4. 80 项全 pass ⇒ SHIP raw=final=100（对照）

用法：env -u PYTHONPATH -u VIRTUAL_ENV backend/venv/bin/python workspace/t_6fee22e1/verify_scorer.py
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

VENDOR = Path(__file__).resolve().parents[2] / "backend" / "vendor" / "aaron-marketing-skills-v20.2.0"
SCORER = VENDOR / "scripts" / "rubric-score.py"

ITEM_IDS = []
for prefix, count in (("C", 10), ("O", 10), ("R", 10), ("E", 10),
                      ("Exp", 10), ("Ept", 10), ("A", 10), ("T", 10)):
    ITEM_IDS.extend(f"{prefix}{i:02d}" for i in range(1, count + 1))
assert len(ITEM_IDS) == 80


def make_item(item_id: str, state: str = "pass", reason: str = "x") -> dict:
    return {
        "id": item_id,
        "state": state,
        "reason": reason,
        "evidence": {
            "type": "measured",
            "source": "test-src",
            "observed_at": "2026-11-12",
            "confidence": "high",
        },
    }


def make_run(overrides: dict[str, str] | None = None, unknown: list[str] | None = None,
             na: list[str] | None = None) -> dict:
    overrides = overrides or {}
    unknown = unknown or []
    na = na or []
    items = []
    for item_id in ITEM_IDS:
        if item_id in unknown:
            items.append({"id": item_id, "state": "unknown", "reason": "缺少证据"})
        elif item_id in na:
            items.append({"id": item_id, "state": "na", "reason": "条件不满足"})
        else:
            items.append(make_item(item_id, overrides.get(item_id, "pass")))
    return {
        "framework": "CORE-EEAT",
        "profile": "product-review",
        "target": "verify-asset",
        "observed_at": "2026-11-12",
        "context": {"content_type": "product-review", "market": "us", "publication_state": "draft"},
        "items": items,
    }


def run_scorer(run: dict) -> dict:
    python = sys.executable
    with tempfile.NamedTemporaryFile("w", suffix=".json", encoding="utf-8", delete=False) as f:
        json.dump(run, f, ensure_ascii=False)
        path = f.name
    try:
        proc = subprocess.run(
            [python, str(SCORER), "score", path],
            cwd=str(VENDOR), capture_output=True, text=True, timeout=30,
        )
    finally:
        Path(path).unlink(missing_ok=True)
    if proc.returncode != 0:
        raise RuntimeError(f"scorer rc={proc.returncode}: {proc.stderr}")
    return json.loads(proc.stdout)


def main() -> None:
    results = {}
    # 1) 一票 T04 fail → FIX + cap + final<=59
    out = run_scorer(make_run({"T04": "fail"}))
    results["one_veto_T04"] = out
    assert out["score_state"] == "SCORED", out
    assert out["verdict"] == "FIX", out
    assert out["status"] == "DONE_WITH_CONCERNS", out
    assert out["cap_applied"] is True, out
    assert out["final_overall_score"] == min(out["raw_overall_score"], 59) <= 59, out
    assert out["veto_items_failed"] == ["T04"], out
    # 2) 二票 C01+R10 fail → BLOCK 且无 final
    out = run_scorer(make_run({"C01": "fail", "R10": "fail"}))
    results["two_veto_BLOCK"] = out
    assert out["verdict"] == "BLOCK", out
    assert out["score_state"] == "SCORED", out
    assert "final_overall_score" not in out, out
    assert out["veto_count"] == 2, out
    # 3) 1 项 unknown → NOT_SCORED 无分数
    out = run_scorer(make_run(unknown=["T04"]))
    results["unknown_UNDECIDED"] = out
    assert out["score_state"] == "NOT_SCORED", out
    assert out["verdict"] == "UNDECIDED", out
    assert "raw_overall_score" not in out and "final_overall_score" not in out, out
    # 4) 全 pass → SHIP 100
    out = run_scorer(make_run())
    results["all_pass_SHIP"] = out
    assert out["verdict"] == "SHIP" and out["raw_overall_score"] == 100, out

    # 5) 二票否决 + 其余 unknown → NOT_SCORED + BLOCK（runbook L112）
    out = run_scorer(make_run({"C01": "fail", "R10": "fail"}, unknown=["T04"]))
    results["two_veto_plus_unknown"] = out
    assert out["score_state"] == "NOT_SCORED", out
    assert out["verdict"] == "BLOCK", out
    assert out["status"] == "DONE", out
    assert "final_overall_score" not in out, out

    print("=== 三类结果复现全部通过 ===")
    for name, out in results.items():
        print(f"{name}: score_state={out['score_state']} verdict={out['verdict']} "
              f"status={out['status']} raw={out.get('raw_overall_score')} "
              f"final={out.get('final_overall_score')} cap={out.get('cap_applied')} "
              f"veto={out.get('veto_items_failed')}")


if __name__ == "__main__":
    main()