"""BE-R2c 变异验证：把每个修复点改回缺陷形态，确认对应用例打红，再还原。

用法（在 backend 目录下）：
    PYTHONPATH=<worktree>/autograph-content-sdk \
      /Volumes/software/new-code/autograph.ai/backend/venv/bin/python \
      tests/unit/_be_r2c_mutation_check.py

每条变异独立执行：写入变异 → 跑目标用例 → 还原 → 再跑一次确认转绿。
退出码 0 表示所有变异都被用例抓到（且还原后转绿）。
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[2]
PY = sys.executable

# (名称, 相对 backend 的文件, 原文本, 变异文本, 目标用例, 说明)
MUTATIONS = [
    (
        "M1 等级不做文案映射",
        "services/geo_label_map.py",
        "    return CITABILITY_GRADE_LABELS.get(str(code), str(code))",
        "    return str(code)  # MUTANT",
        "tests/unit/test_be_r2c_citability_copy.py",
        "C-S7：接口直接透出 poor",
    ),
    (
        "M2 数据点建议回到固定话术",
        "../autograph-content-sdk/autograph_content_sdk/analyzers/geo_citability.py",
        "                description=f'{basis}；建议按每 500 字 5 个数据点的密度补充到 {target_points} 个，并标注来源',",
        "                description=f'当前每500词 {stats.stats_per_500_words:.1f} 个数据点，建议增加到 5 个，并标注来源',  # MUTANT",
        "tests/unit/test_be_r2c_citability_copy.py",
        "C-S7：每 500 词 0.0 个数据点",
    ),
    (
        "M3 建议 message 带回 [ARTICLE] 占位",
        "../autograph-content-sdk/autograph_content_sdk/analyzers/geo_analyzer.py",
        '                    "message": action,\n                    "action": action,\n                    "content_type": content_type,\n                    "impact": "针对内容类型的特定优化建议",',
        '                    "message": f"[{content_type.upper()}] {action}",  # MUTANT\n                    "action": action,\n                    "content_type": content_type,\n                    "impact": "针对内容类型的特定优化建议",',
        "tests/unit/test_be_r2c_geo_analysis.py",
        "C-G5：[ARTICLE] 占位符透传",
    ),
    (
        "M4 句长分子改回含标点字符数",
        "../autograph-content-sdk/autograph_content_sdk/analyzers/geo_analyzer.py",
        "        avg_sentence_len = word_count / sentences if sentences else 0.0",
        '        avg_sentence_len = metrics["char_count"] / sentences if sentences else 0.0  # MUTANT',
        "tests/unit/test_be_r2c_geo_analysis.py",
        "N16：81 字 3 句 → 30.7 而非 27",
    ),
    (
        "M5 恢复旧 E-E-A-T 实现（取前 2 条 + 标题只按维度拼）",
        "../autograph-content-sdk/autograph_content_sdk/processors/geo_optimizer.py",
        '''            seen_eeat: set[tuple[str, str]] = set()
            for s in eeat_suggestions:
                dim = str(s.get("dimension") or "综合")
                title = str(s.get("title") or "").strip()
                signature = (dim, title)
                if signature in seen_eeat:
                    continue
                seen_eeat.add(signature)''',
        '''            seen_eeat: set[tuple[str, str]] = set()  # MUTANT
            for s in eeat_suggestions[:2]:  # MUTANT
                dim = str(s.get("dimension") or "综合")
                title = f"E-E-A-T 优化：{dim}"  # MUTANT
                signature = (dim, title)  # MUTANT
                seen_eeat.add(signature)''',
        "tests/unit/test_be_r2c_geo_analysis.py",
        "C-G5：experience 建议重复两条",
    ),
    (
        "M6 质量分写回常量 85",
        "services/content_audit.py",
        "    final_score = max(0, min(100, sum(dimension_scores.values())))",
        "    final_score = 85  # MUTANT",
        "tests/unit/test_be_r2c_quality_score.py",
        "A-S5：恒定 85 占位分",
    ),
    (
        "M7 Claude 错标字节跳动",
        "routers/geo.py",
        '            "name": "海螺 AI",\n            "provider": "MiniMax",\n            "description": "MiniMax 海螺 AI，主打创意与长文生成",',
        '            "name": "Claude",  # MUTANT\n            "provider": "字节跳动",\n            "description": "字节 Claude AI，创意内容生成",',
        "tests/unit/test_be_r2c_platform_attribution.py",
        "N15：Claude 归字节跳动",
    ),
    (
        "M8 终态运行残留 pending 不归一化",
        "services/geo_ai_visibility_service.py",
        '        if status == "pending" and run_status in GeoAIVisibilityService._TERMINAL_RUN_STATUSES:\n            return "failed"',
        '        if False:  # MUTANT\n            return "failed"',
        "tests/unit/test_be_r2c_coverage.py",
        "N17：失败运行覆盖率四项全 0",
    ),
]


def run_tests(target: str) -> tuple[int, str]:
    proc = subprocess.run(
        [PY, "-m", "pytest", target, "-q"],
        cwd=BACKEND,
        capture_output=True,
        text=True,
    )
    tail = (proc.stdout or "").strip().splitlines()
    summary = tail[-1] if tail else "(no output)"
    return proc.returncode, summary


def main() -> int:
    failures: list[str] = []
    for name, rel, original, mutant, target, why in MUTATIONS:
        path = (BACKEND / rel).resolve()
        text = path.read_text(encoding="utf-8")
        if original not in text:
            failures.append(f"{name}: 原文未找到（变异无法注入）—— 请更新脚本")
            print(f"[SKIP-MISS] {name}: 原文未找到")
            continue

        path.write_text(text.replace(original, mutant, 1), encoding="utf-8")
        try:
            code, summary = run_tests(target)
        finally:
            path.write_text(text, encoding="utf-8")

        if code == 0:
            failures.append(f"{name}: 变异未被用例抓到（仍是绿的）")
            print(f"[NOT-CAUGHT] {name}（{why}）→ {summary}")
            continue
        print(f"[CAUGHT] {name}（{why}）→ {summary}")

        # 还原后必须转绿
        code2, summary2 = run_tests(target)
        if code2 != 0:
            failures.append(f"{name}: 还原后仍打红 → {summary2}")
            print(f"[BROKEN-AFTER-RESTORE] {name} → {summary2}")
        else:
            print(f"[RESTORED-GREEN] {name} → {summary2}")

    print("\n===== 结果 =====")
    if failures:
        for f in failures:
            print("FAIL:", f)
        return 1
    print(f"全部 {len(MUTATIONS)} 条变异均被用例抓到，且还原后转绿")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
