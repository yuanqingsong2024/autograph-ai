"""CORE-EEAT 独立验收探针（QA 独立编写，非实现方测试）。

用法：python3 probe_core_eeat_acceptance.py <worktree-root> [--vendor-root <path>]

对给定 worktree 根目录（develop d2b49d3d）的 backend 包做黑盒探针：
  C1 BLOCK 显式否决送审（overall_passed=True + verdict=BLOCK 也必须拒）
  C2 一票 T04 否决 → FIX 且 final=min(raw,59)（cap_applied=True）
  C3 适用项 unknown → UNDECIDED/NOT_SCORED、响应无任何分数字段
  C4 原四门失败 + CORE-EEAT=SHIP → overall_passed=false、送审被拒
  C5 破坏 scorer → 抛 CoreEeaTRuntimeUnavailable（不得伪造/兜底出分数）
  C6 runtime_unavailable_core_eeat 无分数键（NOT_SCORED 结构自证）
  C7（附）SHIP 可送审（人审必需，无自动批准出现）

退出码：0 = 全部断言通过（绿）；1 = 任一断言失败（红）。
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "backend"))

VENDOR_OVERRIDE = None
if len(sys.argv) > 2 and sys.argv[2].startswith("--vendor-root="):
    VENDOR_OVERRIDE = Path(sys.argv[2].split("=", 1)[1]).resolve()

from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import Session, sessionmaker  # noqa: E402

from backend.models.db_models import Base  # noqa: E402
from backend.models.geo_trusted_models import GEOAssetVersion, GEOContentAsset  # noqa: E402
from backend.services.core_eeat_audit_service import (  # noqa: E402
    CoreEeaTAuditService,
    CoreEeaTRuntimeUnavailable,
    all_item_ids,
    apply_core_eeat_to_report,
    run_scorer,
    runtime_unavailable_core_eeat,
)
from backend.services.geo_asset_review_service import (  # noqa: E402
    GEOAssetReviewService,
    AssetReviewError,
)

REPO_VENDOR = ROOT / "backend" / "vendor" / "aaron-marketing-skills-v20.2.0"
OBSERVED_AT = "2026-11-12"


def make_items(fail_ids=(), unknown_ids=()):
    items = []
    for item_id in all_item_ids():
        if item_id in unknown_ids:
            items.append({"id": item_id, "state": "unknown", "reason": "缺少证据"})
            continue
        state = "fail" if item_id in fail_ids else "pass"
        items.append({
            "id": item_id,
            "state": state,
            "reason": "依据正文观察",
            "evidence": {
                "type": "measured",
                "source": "正文第 1 段",
                "observed_at": OBSERVED_AT,
                "confidence": "high",
            },
        })
    return items


def audit_with(vendor_root, items):
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine)
    session = factory()
    try:
        service = CoreEeaTAuditService(session, vendor_root=vendor_root)
        return service.audit(None, items=items, content_type="product-review")
    finally:
        session.close()
        engine.dispose()


def seed_for_submit(db: Session, quality_report: dict):
    asset = GEOContentAsset(user_id=1, campaign_id=10, title="审核内容", status="draft")
    db.add(asset)
    db.flush()
    version = GEOAssetVersion(
        user_id=1,
        asset_id=asset.id,
        version=1,
        title="审核内容",
        content="正文",
        content_hash="a" * 64,
        quality_report=quality_report,
        approval_status="draft",
    )
    db.add(version)
    db.commit()
    db.refresh(asset)
    db.refresh(version)
    return asset, version


results: list[tuple[str, str, str]] = []


def check(name: str, detail: str, ok: bool) -> None:
    results.append((name, detail, "PASS" if ok else "FAIL"))
    print(f"[{name}] {'PASS' if ok else 'FAIL'}  {detail}")


# ---------- C1: BLOCK 显式否决送审 ----------
def probe_c1() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine)
    session = factory()
    try:
        # 构造「BLOCK 是唯一拦点」的报告：overall_passed=True，但 verdict=BLOCK
        asset, version = seed_for_submit(session, {
            "overall_passed": True,
            "gates": {"fact_consistency": {"passed": True, "hits": []}},
            "core_eeat": {"verdict": "BLOCK", "veto_items_failed": ["CORE-EEAT-C01", "CORE-EEAT-R10"]},
        })
        try:
            GEOAssetReviewService(session).submit_for_review(asset.id, version.id, 1)
            check("C1", "BLOCK+overall_passed=True 仍被放行（明确否决失效）", False)
        except AssetReviewError as exc:
            check("C1", f"error_code={exc.error_code}", exc.error_code == "GEO_CORE_EEAT_BLOCKED")
    finally:
        session.close()
        engine.dispose()


# ---------- C2: FIX 一票封顶 59 ----------
def probe_c2() -> None:
    vendor = VENDOR_OVERRIDE or REPO_VENDOR
    try:
        core = audit_with(vendor, make_items(fail_ids=("T04",)))
        final = core.get("final_score")
        raw = core.get("raw_score")
        ok_verdict = core["verdict"] == "FIX"
        ok_cap = core.get("cap_applied") is True
        ok_final = final is not None and final <= 59 and final == min(raw, 59)
        check(
            "C2",
            f"verdict={core['verdict']} raw={raw} final={final} cap_applied={core.get('cap_applied')}",
            ok_verdict and ok_cap and ok_final,
        )
    except CoreEeaTRuntimeUnavailable as exc:
        check("C2", f"runtime 不可用: {exc}", False)


# ---------- C3: UNDECIDED 无分数 ----------
def probe_c3() -> None:
    vendor = VENDOR_OVERRIDE or REPO_VENDOR
    try:
        core = audit_with(vendor, make_items(unknown_ids=("T04",)))
        has_score = "raw_score" in core or "final_score" in core
        check(
            "C3",
            f"verdict={core['verdict']} score_state={core['score_state']} "
            f"含分数字段={has_score}",
            core["verdict"] == "UNDECIDED"
            and core["score_state"] == "NOT_SCORED"
            and not has_score,
        )
    except CoreEeaTRuntimeUnavailable as exc:
        check("C3", f"runtime 不可用: {exc}", False)


# ---------- C4: SHIP 不放行四门失败 ----------
def probe_c4() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine)
    session = factory()
    try:
        asset, version = seed_for_submit(session, {
            "overall_passed": False,
            "error_code": "GEO_UNSUPPORTED_FACT",
            "gates": {"source_coverage": {"passed": False, "hits": []}},
            "core_eeat": {"verdict": "SHIP", "score_state": "SCORED"},
        })
        try:
            GEOAssetReviewService(session).submit_for_review(asset.id, version.id, 1)
            check("C4", "SHIP 放行了四门失败（覆盖逻辑存在）", False)
        except AssetReviewError as exc:
            check("C4", f"error_code={exc.error_code}", exc.error_code == "GEO_UNSUPPORTED_FACT")
    finally:
        session.close()
        engine.dispose()


# ---------- C5: 破坏 scorer 不伪造分数 ----------
def probe_c5() -> None:
    with tempfile.TemporaryDirectory(prefix="broken-vendor-") as tmp:
        broken = Path(tmp)
        (broken / "scripts").mkdir()
        (broken / "references").mkdir()
        (broken / "seo-geo" / "tune" / "content-quality-auditor").mkdir(parents=True)
        (broken / "scripts" / "rubric-score.py").write_text(
            "import sys\nprint('not json')\nsys.exit(1)\n", encoding="utf-8"
        )
        (broken / "references" / "framework-catalog.json").write_text(
            json.dumps({"catalog_version": "20.2.0", "semantics": {}, "frameworks": {}}), encoding="utf-8"
        )
        (broken / "references" / "audit-run.schema.json").write_text("{}", encoding="utf-8")
        (broken / "LICENSE").write_text("x", encoding="utf-8")
        (broken / "seo-geo" / "tune" / "content-quality-auditor" / "SKILL.md").write_text("x", encoding="utf-8")
        run = {
            "framework": "CORE-EEAT",
            "profile": "product-review",
            "target": "t",
            "observed_at": OBSERVED_AT,
            "context": {},
            "items": [],
        }
        try:
            out = run_scorer(run, broken)
            check("C5", f"scorer 失败却返回了输出: {out}", False)
        except CoreEeaTRuntimeUnavailable as exc:
            check("C5", f"抛 CoreEeaTRuntimeUnavailable: {str(exc)[:60]}", True)


# ---------- C6: runtime 不可用结构无分数 ----------
def probe_c6() -> None:
    core = runtime_unavailable_core_eeat("probe-原因")
    has_score = "raw_score" in core or "final_score" in core
    check(
        "C6",
        f"score_state={core['score_state']} verdict={core['verdict']} 含分数字段={has_score}",
        core["score_state"] == "NOT_SCORED" and not has_score,
    )


# ---------- C7: SHIP 送审放行（无自动批准） ----------
def probe_c7() -> None:
    vendor = VENDOR_OVERRIDE or REPO_VENDOR
    try:
        core = audit_with(vendor, make_items())
        engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(engine)
        factory = sessionmaker(bind=engine)
        session = factory()
        try:
            asset, version = seed_for_submit(session, {
                "overall_passed": True,
                "gates": {"fact_consistency": {"passed": True, "hits": []}},
                "core_eeat": core,
            })
            service = GEOAssetReviewService(session)
            result = service.submit_for_review(asset.id, version.id, 1)
            session.refresh(version)
            can_pub = service.can_publish(1, version.id)
            check(
                "C7",
                f"verdict={core['verdict']} 送审后 asset.status={result.status} "
                f"version.approval_status={version.approval_status} can_publish={can_pub}",
                core["verdict"] == "SHIP"
                and result.status == "pending_review"
                and version.approval_status == "pending_review"
                and can_pub is False,
            )
        finally:
            session.close()
            engine.dispose()
    except CoreEeaTRuntimeUnavailable as exc:
        check("C7", f"runtime 不可用: {exc}", False)


# ---------- C8: FIX 可送审且报告带修复项 ----------
def probe_c8() -> None:
    vendor = VENDOR_OVERRIDE or REPO_VENDOR
    try:
        core = audit_with(vendor, make_items(fail_ids=("T04",)))
        engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(engine)
        factory = sessionmaker(bind=engine)
        session = factory()
        try:
            report = {"overall_passed": True, "gates": {"fact_consistency": {"passed": True, "hits": []}}}
            apply_core_eeat_to_report(report, core)
            asset, version = seed_for_submit(session, report)
            result = GEOAssetReviewService(session).submit_for_review(asset.id, version.id, 1)
            fix_ids = {entry["id"] for entry in core.get("fix_items", [])}
            check(
                "C8",
                f"verdict={core['verdict']} final={core.get('final_score')} "
                f"fix_items={sorted(fix_ids)} 送审={result.status}",
                core["verdict"] == "FIX"
                and core.get("final_score", 999) <= 59
                and "CORE-EEAT-T04" in fix_ids
                and result.status == "pending_review",
            )
        finally:
            session.close()
            engine.dispose()
    except CoreEeaTRuntimeUnavailable as exc:
        check("C8", f"runtime 不可用: {exc}", False)


if __name__ == "__main__":
    probe_c1()
    probe_c2()
    probe_c3()
    probe_c4()
    probe_c5()
    probe_c6()
    probe_c7()
    probe_c8()
    failed = [name for name, _d, ok in results if ok != "PASS"]
    print(f"== 探针汇总: {len(results) - len(failed)}/{len(results)} PASS ==")
    sys.exit(0 if not failed else 1)