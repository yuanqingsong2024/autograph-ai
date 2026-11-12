"""CORE-EEAT 变异鉴别力实证运行器（QA 独立）。

对 /Volumes/software/new-code/autograph-core-eeat-mut（develop d2b49d3d detached worktree）
逐个施加 6 个变异，每个变异：
  1) 读原件 → 写入变异 → 断言变异后内容 != 原件（mutation landed）
  2) 跑对应判据（探针或 pytest 用例）
  3) 预期由绿变红（探针对应项 FAIL / pytest 用例失败）
  4) 恢复原件并断言恢复 == 原件
全部完成后打印汇总表。任何变异未落地或未判红都会如实记录（不许伪造通过）。
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

MUT_ROOT = Path("/Volumes/software/new-code/autograph-core-eeat-mut")
PY = "/Volumes/software/new-code/autograph.ai/backend/venv/bin/python"
PROBE = "/Volumes/software/new-code/autograph.ai/workspace/t_deb3b0ac/probe_core_eeat_acceptance.py"

ENV = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "VIRTUAL_ENV")}

REVIEW_SVC = MUT_ROOT / "backend" / "services" / "geo_asset_review_service.py"
AUDIT_SVC = MUT_ROOT / "backend" / "services" / "core_eeat_audit_service.py"
ROUTER = MUT_ROOT / "backend" / "routers" / "geo_promotion_business.py"
SCORER = MUT_ROOT / "backend" / "vendor" / "aaron-marketing-skills-v20.2.0" / "scripts" / "rubric-score.py"

RUN_PROBE = [PY, PROBE, str(MUT_ROOT)]
RUN_REFUND_TEST = [
    PY, "-m", "pytest",
    "backend/tests/api/test_core_eeat_audit_routes.py::test_audit_scorer_failure_refunds_quota",
    "-q",
]

MUTATIONS = [
    {
        "id": "M1",
        "criterion": "core_eeat.verdict=BLOCK 不再否决送审",
        "file": REVIEW_SVC,
        "old": '        core = report.get("core_eeat") or {}\n'
               '        if core.get("verdict") == "BLOCK":\n',
        "new": '        core = report.get("core_eeat") or {}\n'
               '        if core.get("verdict") == "BLOCK" and False:  # MUTATION: 停用 BLOCK 否决\n',
        "cmd": RUN_PROBE,
        "expect_probe_red": ["C1"],
    },
    {
        "id": "M2",
        "criterion": "一票否决封顶 59 被移除",
        "file": SCORER,
        "old": '            "final_overall_score": min(raw, semantics["veto_ceiling"]),\n',
        "new": '            "final_overall_score": raw,  # MUTATION: 移除一票封顶\n',
        "cmd": RUN_PROBE,
        "expect_probe_red": ["C2"],
    },
    {
        "id": "M3",
        "criterion": "UNDECIDED 被当作 SHIP（伪造/兜底分数）",
        "file": AUDIT_SVC,
        "old": '    if "raw_overall_score" in scorer_output:\n',
        "new": '    core.setdefault("raw_score", 100)  # MUTATION: 兜底伪造分数\n'
               '    core.setdefault("final_score", 100)  # MUTATION: 兜底伪造分数\n'
               '    if "raw_overall_score" in scorer_output:\n',
        "cmd": RUN_PROBE,
        "expect_probe_red": ["C3"],
    },
    {
        "id": "M4",
        "criterion": "原四门失败仍放行（CORE-EEAT=SHIP 覆盖四门）",
        "file": REVIEW_SVC,
        "old": '        if report.get("overall_passed") is not True:\n',
        "new": '        if report.get("overall_passed") is not True and core.get("verdict") != "SHIP":  # MUTATION: SHIP 覆盖四门\n',
        "cmd": RUN_PROBE,
        "expect_probe_red": ["C4"],
    },
    {
        "id": "M5",
        "criterion": "无 scorer 时伪造/兜底出分数",
        "file": AUDIT_SVC,
        "old": '    if completed.returncode != 0:\n'
               '        stderr = (completed.stderr or "").strip()[:300]\n'
               '        raise CoreEeaTRuntimeUnavailable(\n'
               '            f"scorer 非零退出（exit={completed.returncode}）: {stderr}"\n'
               '        )\n',
        "new": '    if completed.returncode != 0:  # MUTATION: 失败时伪造分数\n'
               '        return {\n'
               '            "score_state": "SCORED",\n'
               '            "verdict": "SHIP",\n'
               '            "status": "DONE",\n'
               '            "raw_overall_score": 90,\n'
               '            "final_overall_score": 90,\n'
               '            "evidence_coverage": 100,\n'
               '            "score_confidence": "high",\n'
               '        }\n',
        "cmd": RUN_PROBE,
        "expect_probe_red": ["C5"],
    },
    {
        "id": "M6",
        "criterion": "失败路径不退配额",
        "file": ROUTER,
        "old": '        # 观察层/scorer 执行失败 = 未成功提供服务 → 退配额 + NOT_SCORED（绝不编造分数）\n'
               '        await quota.refund()\n',
        "new": '        # 观察层/scorer 执行失败 = 未成功提供服务 → 退配额 + NOT_SCORED（绝不编造分数）\n'
               '        pass  # MUTATION: 移除退配额\n',
        "cmd": RUN_REFUND_TEST,
        "expect_test_fail": True,
    },
]


def main() -> int:
    summary = []
    for mut in MUTATIONS:
        path: Path = mut["file"]
        original = path.read_text(encoding="utf-8")
        if mut["old"] not in original:
            print(f"[{mut['id']}] 锚点未命中，无法施加变异 —— 记录 mutation landed: False")
            summary.append((mut["id"], mut["criterion"], False, "锚点未命中", "N/A", []))
            continue
        mutated = original.replace(mut["old"], mut["new"], 1)
        path.write_text(mutated, encoding="utf-8")

        # 1) 变异必须真的落地
        landed = path.read_text(encoding="utf-8") != original
        rel = path.relative_to(MUT_ROOT)
        print(f"\n===== {mut['id']}: {mut['criterion']} =====")
        print(f"mutation landed: {landed}  (file={rel})")
        diff = subprocess.run(
            ["diff", "-u", "-", str(path)], input=original, text=True, capture_output=True
        )
        diff_text = diff.stdout.strip().splitlines()
        print("\n".join(diff_text[:12]))

        proc = subprocess.run(mut["cmd"], cwd=str(MUT_ROOT), env=ENV, text=True,
                              capture_output=True, timeout=300)
        output = (proc.stdout or "") + (proc.stderr or "")
        tail = output.strip().splitlines()[-12:]
        print("--- 判据输出（尾部） ---")
        print("\n".join(tail))

        red, verdict = [], "未判红"
        if "expect_probe_red" in mut:
            for crit in mut["expect_probe_red"]:
                line = next((l for l in output.splitlines() if l.startswith(f"[{crit}]")), "")
                if "FAIL" in line:
                    red.append(crit)
            verdict = "RED（判据生效）" if red else "GREEN（判据失效！）"
        else:
            verdict = "RED（用例失败=判据生效）" if proc.returncode != 0 else "GREEN（用例仍过=判据失效！）"
            red = ["refund_test"] if proc.returncode != 0 else []

        # 4) 恢复原件
        path.write_text(original, encoding="utf-8")
        restored = path.read_text(encoding="utf-8") == original
        print(f"restore: {restored}")
        summary.append((mut["id"], mut["criterion"], landed, verdict, str(proc.returncode), red))

    print("\n\n================= 变异鉴别力汇总 =================")
    print(f"{'ID':<4} {'mutation landed':<16} {'判据判定':<22} 判据")
    for mid, crit, landed, verdict, rc, red in summary:
        print(f"{mid:<4} {str(landed):<16} {verdict:<22} {crit}  red={red}")
    ok = all(landed and "RED" in verdict for _m, _c, landed, verdict, _rc, _r in summary)
    print(f"\n总体: {'PASS（6 个变异全部落地且全部判红）' if ok else 'FAIL（存在未落地或未判红）'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())