#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""BE-R1-6 · 变异鉴别力证据生成器。

对每个变异点：① 备份原文件 ② 注入变异 ③ 跑目标用例（必须 FAILED）
④ 还原 ⑤ 再跑（必须 PASSED）。任一环节不符合预期即记为 FAIL 并以非 0 退出。

输出逐条证据表，供报告直接引用。
"""
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[3]  # 仓库根（backend/tests/unit/x.py → ../../..）
PY = "/Volumes/software/new-code/autograph.ai/backend/venv/bin/python"

# (名称, 相对文件, 原串, 变异串, 目标用例)
MUTATIONS = [
    (
        "M1 运行终态丢掉 error_summary 写入",
        "backend/repositories/geo_sampling_repository.py",
        '        if error_summary is not None:\n            values["error_summary"] = error_summary\n',
        "",
        "backend/tests/unit/test_be_r1_sampling_executor.py::test_fail_run_persists_readable_reason",
    ),
    (
        "M2 worker 失败分支不传原因",
        "backend/workers/geo_sampling_worker.py",
        '        now=datetime.now(timezone.utc),\n        error_code=code,\n        error_summary=reason,\n    )',
        '        now=datetime.now(timezone.utc),\n    )',
        "backend/tests/unit/test_be_r1_sampling_executor.py::test_no_adapter_failure_has_reason",
    ),
    (
        "M3 幽灵回收不写原因",
        "backend/workers/sampling_queue_runner.py",
        '                "请确认采样 worker 是否在运行，然后重新发起运行"\n            )[:200]',
        '                ""\n            )[:200]',
        "backend/tests/unit/test_be_r1_tracker_run.py::test_stale_queued_run_is_terminalized_with_reason",
    ),
    (
        "M4 列表行不带 error_summary",
        "backend/services/geo_ai_visibility_service.py",
        '            "error_code": run.error_code,\n            "error_summary": run.error_summary,',
        '            "error_code": run.error_code,',
        "backend/tests/unit/test_be_r1_tracker_run.py::test_tracker_run_list_exposes_readable_failure_reason",
    ),
    (
        "M5 创建/取消响应不带原因",
        "backend/schemas/geo_trusted.py",
        "    error_code: Optional[str] = None\n    error_summary: Optional[str] = None",
        "    error_code: Optional[str] = None",
        "backend/tests/unit/test_be_r1_tracker_run.py::test_run_response_carries_failure_reason",
    ),
    (
        "M6 追踪器 _finish_run 不落原因",
        "backend/services/geo_ai_visibility_service.py",
        "            error_code=first_failure_code,\n            error_summary=first_failure_summary,",
        "            error_code=first_failure_code,",
        "backend/tests/unit/test_be_r1_ai_visibility_finish.py::test_process_run_propagates_failure_reason_to_run_row",
    ),
    (
        "M7 缺默认模型退回无指引文案",
        "backend/services/ai_model_manager.py",
        '                raise AIModelError(\n                    "尚未配置可用的 AI 模型：请到 设置 → AI 模型 添加供应商"\n                    "（填写 API Key）并至少添加一个模型后重试"\n                )',
        '                raise AIModelError("未配置任何AI模型")',
        "backend/tests/unit/test_be_r1_default_model_and_jina.py::test_get_adapter_without_any_model_raises_readable_guidance",
    ),
    (
        "M8 Jina 缺 key 仍发请求（去掉预检）",
        "backend/services/citation_tracker_service.py",
        "        if not self.jina_api_key:\n            raise JinaAuthError(",
        "        if False:\n            raise JinaAuthError(",
        "backend/tests/unit/test_be_r1_default_model_and_jina.py::test_jina_without_key_raises_configurable_readable_error",
    ),
    (
        "M9 Jina 401 退化成通用异常",
        "backend/services/citation_tracker_service.py",
        "                if response.status_code in (401, 403):",
        "                if False:",
        "backend/tests/unit/test_be_r1_default_model_and_jina.py::test_jina_401_raises_invalid_key_not_generic",
    ),
    (
        "M10 取键接线断开（核心根因 A）",
        "backend/routers/citation_tracker.py",
        "    return CitationTracker(jina_api_key=_jina_api_key())",
        "    return CitationTracker()",
        "backend/tests/unit/test_be_r1_wiring_and_queue_e2e.py::test_build_tracker_injects_settings_key",
    ),
    (
        "M11 关键词缺指标时补占位值",
        "backend/routers/seo_keywords.py",
        '        if volume is None or not competition or cpc is None:\n            continue',
        '        if volume is None or not competition or cpc is None:\n            volume = volume if volume is not None else 0\n            competition = competition or "low"\n            cpc = cpc if cpc is not None else 0.0',
        "backend/tests/unit/test_be_r1_keyword_discovery.py::test_rows_drop_keywords_with_incomplete_metrics_no_defaults",
    ),
    (
        "M12 关键词未配置时返回空壳而非可读错误",
        "backend/routers/seo_keywords.py",
        "    except KeywordMetricsNotConfiguredError as e:",
        "    except ZeroDivisionError as e:",
        "backend/tests/unit/test_be_r1_keyword_discovery.py::test_discover_without_metrics_source_returns_readable_error_not_shells",
    ),
    (
        "M13 检测失败不落追踪任务",
        "backend/routers/citation_tracker.py",
        "        if result.error_message:",
        "        if False:",
        "backend/tests/unit/test_be_r1_citation_persist.py::test_failure_writes_track_with_reason",
    ),
    (
        "M14 队列拾取不处理运行",
        "backend/workers/sampling_queue_runner.py",
        "    _process_run(db, service, run, worker_id)\n    return True",
        "    return True",
        "backend/tests/unit/test_be_r1_wiring_and_queue_e2e.py::test_queued_run_is_driven_to_terminal_by_queue_pickup",
    ),
    (
        "M15 配置就绪度空态不给 missing",
        "backend/routers/ai_models.py",
        '        ai_missing.append("未添加 AI 供应商（需填写 API Key）")',
        '        pass',
        "backend/tests/unit/test_be_r1_config_readiness.py::test_empty_state_reports_structured_missing",
    ),
    (
        "M16 禁用供应商被算成可用模型",
        "backend/routers/ai_models.py",
        '        .filter(AIProvider.is_enabled == True)  # noqa: E712\n        .scalar()\n        or 0\n    )\n    enabled_models = (',
        '        .scalar()\n        or 0\n    )\n    enabled_models = (',
        "backend/tests/unit/test_be_r1_config_readiness.py::test_disabled_provider_not_counted_as_ready",
    ),
    (
        "M17 未设默认也被判成就绪",
        "backend/routers/ai_models.py",
        "    has_default_model = bool(default_model_row or legacy_default or manager_default)",
        "    has_default_model = True",
        "backend/tests/unit/test_be_r1_config_readiness.py::test_models_without_default_is_not_ready",
    ),
    (
        "M18 Jina 空串 key 不归一（compose ${VAR:-} 注入空串 ⇒ 误判已配置）",
        "backend/routers/citation_tracker.py",
        "    key = str(raw).strip()\n    return key or None",
        "    return raw",
        "backend/tests/unit/test_be_r1_wiring_and_queue_e2e.py::test_jina_blank_key_is_normalized_to_unconfigured",
    ),
    (
        "M19 Jina 接线不传 key（根因 A 复现）",
        "backend/routers/citation_tracker.py",
        "    return CitationTracker(jina_api_key=_jina_api_key())",
        "    return CitationTracker()",
        "backend/tests/unit/test_be_r1_wiring_and_queue_e2e.py::test_jina_real_key_is_passed_through_stripped",
    ),
]


def run_test(target: str) -> tuple[bool, str]:
    proc = subprocess.run(
        [PY, "-m", "pytest", target, "-q", "--no-header", "-p", "no:cacheprovider"],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        env={"PATH": "/usr/bin:/bin:/usr/local/bin", "HOME": str(pathlib.Path.home())},
    )
    out = proc.stdout + proc.stderr
    m = re.search(r"(\d+) passed|(\d+) failed", out)
    passed = " passed" in out and " failed" not in out.split("\n")[-3]
    tail = [l for l in out.strip().split("\n") if l.strip()][-1] if out.strip() else ""
    return proc.returncode == 0, tail


def main() -> int:
    results = []
    ok_all = True
    for name, rel, old, new, target in MUTATIONS:
        path = ROOT / rel
        original = path.read_text(encoding="utf-8")
        if old not in original:
            results.append((name, "SETUP-FAIL", f"原串未命中：{old[:40]!r}"))
            ok_all = False
            continue
        try:
            path.write_text(original.replace(old, new, 1), encoding="utf-8")
            red_ok, red_tail = run_test(target)
            path.write_text(original, encoding="utf-8")
            green_ok, green_tail = run_test(target)
        finally:
            path.write_text(original, encoding="utf-8")
        verdict = "PASS" if (not red_ok and green_ok) else "FAIL"
        if verdict == "FAIL":
            ok_all = False
        results.append((name, verdict, f"变异后: {red_tail} | 还原后: {green_tail}"))

    print("\n| 变异点 | 结论 | 变异后 / 还原后 |")
    print("|---|---|---|")
    for name, verdict, detail in results:
        print(f"| {name} | {verdict} | {detail} |")
    print("\n" + json.dumps([{"name": n, "verdict": v} for n, v, _ in results], ensure_ascii=False))
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
