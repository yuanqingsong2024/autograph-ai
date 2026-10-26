#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
生成定价口径一致性基线快照。

用法：
  cd <repo root> && python3 scripts/pricing_consistency_baseline.py

输出：
  - stdout: 人类可读的基线差异清单
  - workspace/pricing/baseline.json: 机器可读快照（供后续 diff 对比）

用途：
  记录 P0 改造前的基线差异，改造完成后应全绿。
  后续每次改动可重新生成快照，与基线 diff 判断"是否引入新的不一致"。
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, List

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

BASELINE_OUT = PROJECT_ROOT / "workspace" / "pricing" / "baseline.json"


def run_pytest_collect() -> Dict[str, Any]:
    """运行校验脚本，收集每个测试的状态与失败详情。

    用 --junit-xml 输出结构化结果（比解析终端文本可靠），
    同时保留终端输出用于展示失败详情。
    """
    xml_path = PROJECT_ROOT / "workspace" / "pricing" / ".pytest_results.xml"
    xml_path.parent.mkdir(parents=True, exist_ok=True)
    if xml_path.exists():
        xml_path.unlink()

    cmd = [
        sys.executable, "-m", "pytest",
        str(PROJECT_ROOT / "backend" / "tests" / "test_pricing_consistency.py"),
        "--no-header", "-p", "no:cacheprovider", "--tb=line", "-q", "-rA",
        f"--junit-xml={xml_path}",
    ]
    proc = subprocess.run(cmd, cwd=PROJECT_ROOT, capture_output=True, text=True)
    output = proc.stdout + proc.stderr

    results: Dict[str, str] = {}
    details: Dict[str, str] = {}
    summary: Dict[str, int] = {"failed": 0, "passed": 0, "skipped": 0}

    if xml_path.exists():
        try:
            tree = ET.parse(str(xml_path))
            root = tree.getroot()
            for case in root.iter("testcase"):
                name = (case.get("name") or "").split("[")[0]
                if not name:
                    continue
                status = "passed"
                detail = ""
                for child in case:
                    tag = child.tag
                    if tag == "failure":
                        status = "failed"
                        detail = (child.get("message") or "").strip()
                        detail = re.sub(r"^Failed:\s*", "", detail)
                        break
                    if tag == "error":
                        status = "failed"
                        detail = (child.get("message") or "").strip()
                        break
                    if tag == "skipped":
                        status = "skipped"
                        detail = (child.get("message") or "").strip()
                results[name] = status
                if detail:
                    details[name] = detail
                summary[status] = summary.get(status, 0) + 1
        except ET.ParseError:
            pass

    if not summary.get("passed") and not summary.get("failed"):
        # XML 不可用时回退到解析终端摘要行
        sm = re.search(r"(\d+) failed, ([\d.]+) passed, (\d+) skipped", output)
        if sm:
            summary = {
                "failed": int(sm.group(1)),
                "passed": int(float(sm.group(2))),
                "skipped": int(sm.group(3)),
            }

    return {
        "results": results,
        "details": details,
        "summary": summary,
        "exit_code": proc.returncode,
        "output": output,
    }


def main() -> int:
    print("=" * 70)
    print("定价口径一致性基线快照")
    print("=" * 70)
    print()

    run = run_pytest_collect()
    results = run["results"]

    failed = sorted(k for k, v in results.items() if v == "failed")
    passed = sorted(k for k, v in results.items() if v == "passed")
    skipped = sorted(k for k, v in results.items() if v == "skipped")

    print(f"汇总: {run['summary']}")
    print(f"退出码: {run['exit_code']} ({'存在不一致' if run['exit_code'] != 0 else '全部一致'})")
    print()

    print(f"--- 通过 ({len(passed)}) ---")
    for name in passed:
        print(f"  [PASS] {name}")
    print()

    print(f"--- 失败/待修复 ({len(failed)}) ---")
    for name in failed:
        print(f"  [FAIL] {name}")
        detail = run["details"].get(name)
        if detail:
            for line in detail.splitlines():
                print(f"         {line}")
    print()

    print(f"--- 跳过 ({len(skipped)}) ---")
    for name in skipped:
        print(f"  [SKIP] {name}")
        detail = run["details"].get(name)
        if detail:
            for line in detail.splitlines():
                print(f"         {line}")
    print()

    snapshot = {
        "summary": run["summary"],
        "exit_code": run["exit_code"],
        "failed": failed,
        "passed": passed,
        "skipped": skipped,
        "details": run["details"],
        "note": (
            "基线快照：P0 定价口径统一完成后应为全绿（failed=0）。"
            "每次改动后重新生成并 diff，若 failed 集合新增即为引入了新的口径不一致。"
        ),
    }
    BASELINE_OUT.parent.mkdir(parents=True, exist_ok=True)
    with BASELINE_OUT.open("w", encoding="utf-8") as f:
        json.dump(snapshot, f, ensure_ascii=False, indent=2)
    print(f"基线快照已写入: {BASELINE_OUT}")
    return run["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
