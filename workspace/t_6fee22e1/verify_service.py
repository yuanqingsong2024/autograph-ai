"""CORE-EEAT 后端服务逻辑自检（临时验证脚本，不 commit）。

覆盖（验收 B/C/D）：
1. build_core_eeat 字段契约（raw/final 缺省、veto 全称限定、fix_items 派生、
   upstream_version/license/catalog_version/schema_version）
2. apply_core_eeat_to_report 判定表（BLOCK→false+GEO_CORE_EEAT_BLOCKED；
   FIX/UNDECIDED 不改 overall_passed）
3. scrubber 改坏路径自证：scorer 缺文件/输出非 JSON ⇒ 只有 NOT_SCORED 无分数
4. check_runtime 探测

用法：env -u PYTHONPATH -u VIRTUAL_ENV backend/venv/bin/python workspace/t_6fee22e1/verify_service.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from backend.services.core_eeat_audit_service import (  # noqa: E402
    CoreEeaTAuditService,
    CoreEeaTRuntimeUnavailable,
    all_item_ids,
    apply_core_eeat_to_report,
    build_core_eeat,
    check_runtime,
    resolve_vendor_root,
    runtime_unavailable_core_eeat,
    run_scorer,
)

VENDOR = REPO_ROOT / "backend" / "vendor" / "aaron-marketing-skills-v20.2.0"


class FakeDB:
    def __init__(self) -> None:
        self.committed = 0

    def commit(self) -> None:
        self.committed += 1


class FakeVersion:
    def __init__(self, *, title="审计资产", version=1, approval_status="draft",
                 content="正文", quality_report=None) -> None:
        self.title = title
        self.version = version
        self.approval_status = approval_status
        self.content = content
        self.quality_report = quality_report or {"overall_passed": True, "gates": {}}


def make_full_items() -> list[dict]:
    """80 项全 pass（与 verify_scorer 同构）。"""
    items = []
    for item_id in all_item_ids():
        items.append({
            "id": item_id, "state": "pass", "reason": "x",
            "evidence": {"type": "measured", "source": "s", "observed_at": "2026-11-12", "confidence": "high"},
        })
    return items


def make_partial_items(fail_ids=(), unknown_ids=()) -> list[dict]:
    items = []
    for item_id in all_item_ids():
        if item_id in unknown_ids:
            items.append({"id": item_id, "state": "unknown", "reason": "缺证据"})
            continue
        state = "fail" if item_id in fail_ids else "pass"
        items.append({
            "id": item_id, "state": state, "reason": "x",
            "evidence": {"type": "measured", "source": "s", "observed_at": "2026-11-12", "confidence": "high"},
        })
    return items


def main() -> None:
    root = resolve_vendor_root()
    assert root == VENDOR.resolve(), (root, VENDOR)
    assert check_runtime(root) is None, check_runtime(root)

    # ---- 1) SHIP 字段契约 ----
    service = CoreEeaTAuditService(FakeDB(), vendor_root=root)
    core = service.audit(FakeVersion(), items=make_full_items(), content_type="product-review")
    assert core["verdict"] == "SHIP" and core["score_state"] == "SCORED"
    assert core["raw_score"] == 100 and core["final_score"] == 100
    assert core["cap_applied"] is False
    assert core["veto_items_failed"] == [] and core["veto_count"] == 0
    assert core["coverage"] == 100
    assert core["upstream_version"] == "20.2.0"
    assert core["license"] == "Apache-2.0"
    assert core["catalog_version"] == "20.2.0"
    assert core["schema_version"] == "3.0"
    assert core["profile"] == "product-review"
    assert core["content_type"] == "product-review"
    assert "run" in core and "scorer_output" in core
    print("case1 SHIP 字段契约 OK")

    # ---- 2) 一票 FIX：final<=59、cap、fix_items 含否决项、raw/final 均在 ----
    core = service.audit(FakeVersion(), items=make_partial_items(fail_ids=["T04"]), content_type="product-review")
    assert core["verdict"] == "FIX" and core["score_state"] == "SCORED"
    assert core["cap_applied"] is True
    assert core["final_score"] == min(core["raw_score"], 59)
    assert core["veto_items_failed"] == ["CORE-EEAT-T04"], core
    assert core["veto_count"] == 1
    fix_ids = {f["id"] for f in core["fix_items"]}
    assert "CORE-EEAT-T04" in fix_ids and len(fix_ids) == 1
    print("case2 一票 FIX OK")

    # ---- 3) 二票 BLOCK：无 final、veto 全称限定、联动 overall_passed ----
    core = service.audit(FakeVersion(), items=make_partial_items(fail_ids=["C01", "R10"]), content_type="product-review")
    assert core["verdict"] == "BLOCK" and core["score_state"] == "SCORED"
    assert core["veto_items_failed"] == ["CORE-EEAT-C01", "CORE-EEAT-R10"], core
    assert "final_score" not in core
    report = apply_core_eeat_to_report({"overall_passed": True, "gates": {}}, core)
    assert report["overall_passed"] is False
    assert report["error_code"] == "GEO_CORE_EEAT_BLOCKED"
    assert report["core_eeat"]["verdict"] == "BLOCK"
    print("case3 二票 BLOCK + 联动 OK")

    # ---- 4) 缺证据 UNDECIDED：无分数、不改 overall_passed ----
    core = service.audit(FakeVersion(), items=make_partial_items(unknown_ids=["T04"]), content_type="product-review")
    assert core["score_state"] == "NOT_SCORED" and core["verdict"] == "UNDECIDED"
    assert "raw_score" not in core and "final_score" not in core
    report = apply_core_eeat_to_report({"overall_passed": True, "gates": {}}, core)
    assert report["overall_passed"] is True  # 不算失败
    assert "error_code" not in report  # 不改四门结果
    print("case4 UNDECIDED 不改 overall_passed OK")

    # ---- 5) FIX 不改 overall_passed（允许送审）----
    core = service.audit(FakeVersion(), items=make_partial_items(fail_ids=["T04"]), content_type="product-review")
    report = apply_core_eeat_to_report({"overall_passed": True, "gates": {}}, core)
    assert report["overall_passed"] is True
    assert "error_code" not in report
    print("case5 FIX 不改 overall_passed OK")

    # ---- 6) NOT_SCORED 自证：scorer 路径改坏 ⇒ 只有 NOT_SCORED 无任何分数 ----
    import tempfile
    broken_base = Path(tempfile.mkdtemp(prefix="core-eeat-broken-"))
    broken_root = broken_base / "broken-vendor"
    broken_root.mkdir(parents=True, exist_ok=True)
    (broken_root / "scripts").mkdir(exist_ok=True)
    (broken_root / "references").mkdir(exist_ok=True)
    # 伪造坏 scorer：缺失 rubric-score.py（check_runtime 探测失败）
    check = check_runtime(broken_root)
    assert check is not None
    core = runtime_unavailable_core_eeat(check)
    assert core["score_state"] == "NOT_SCORED"
    assert "raw_score" not in core and "final_score" not in core
    assert core["status"] == "BLOCKED" and core["verdict"] == "UNDECIDED"
    assert "runtime_error" in core
    # 非零退出坏 scorer（文件存在但不可执行内容）
    bad_script = broken_root / "scripts" / "rubric-score.py"
    bad_script.write_text("#!/usr/bin/env python3\nprint('not json')\nsys.exit(1)\n", encoding="utf-8")
    for missing in ("references/framework-catalog.json", "references/audit-run.schema.json",
                    "LICENSE", "seo-geo/tune/content-quality-auditor/SKILL.md"):
        (broken_root / missing).parent.mkdir(parents=True, exist_ok=True)
        (broken_root / missing).write_text("x", encoding="utf-8")
    (broken_root / "references" / "framework-catalog.json").write_text(
        json.dumps({"catalog_version": "20.2.0", "semantics": {}, "frameworks": {}}), encoding="utf-8")
    try:
        run_scorer({"framework": "CORE-EEAT", "profile": "product-review", "target": "x",
                    "observed_at": "2026-11-12", "context": {}, "items": []}, broken_root)
        raise AssertionError("坏 scorer 应抛 CoreEeaTRuntimeUnavailable")
    except CoreEeaTRuntimeUnavailable as exc:
        print("case6 NOT_SCORED 自证 OK（scorer 非零退出 → runtime 不可用）:", str(exc)[:60])

    print("\n=== 服务逻辑自检全部通过 ===")


if __name__ == "__main__":
    main()