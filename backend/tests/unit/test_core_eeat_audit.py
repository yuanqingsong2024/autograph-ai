"""CORE-EEAT 发布审计服务与送审门禁单元测试。

覆盖（验收 B / C）：
- `core_eeat` 字段契约（独立字段、verdict/status/score_state、raw/final 缺省、
  否决项限定 CORE-EEAT-C01/R10/T04、fix_items 派生、版本与许可证锚定）
- `overall_passed` 判定表（BLOCK→false+GEO_CORE_EEAT_BLOCKED；FIX/UNDECIDED 不改；
  原四门失败即使 CORE-EEAT=SHIP 也不得放行）
- NOT_SCORED 自证（缺 vendor / scorer 非零退出 ⇒ 无任何分数键）
- `submit_for_review` 在 BLOCK 时以 GEO_CORE_EEAT_BLOCKED 否决
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from datetime import date
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from backend.models.db_models import Base
from backend.models.geo_trusted_models import GEOAssetVersion, GEOContentAsset
from backend.services.core_eeat_audit_service import (
    CoreEeaTAuditService,
    CoreEeaTRuntimeUnavailable,
    all_item_ids,
    apply_core_eeat_to_report,
    build_core_eeat,
    check_runtime,
    resolve_vendor_root,
    run_scorer,
    runtime_unavailable_core_eeat,
)
from backend.services.geo_asset_review_service import AssetReviewError, GEOAssetReviewService

REPO_ROOT = Path(__file__).resolve().parents[3]
VENDOR_ROOT = REPO_ROOT / "backend" / "vendor" / "aaron-marketing-skills-v20.2.0"
# 本文件统一的「证据冻结日期」显式入参：所有 audit() 调用必须显式传 observed_at=OBSERVED_AT，
# 使断言 core["observed_at"] == OBSERVED_AT 与入参自洽、与墙钟日期无关。
# 禁止「不传 observed_at（服务端缺省取 date.today()）+ 断言恒量」的组合 —— 跨日必红（BUG-CROSSDAY-01）。
OBSERVED_AT = "2026-11-12"


class _FakeDB:
    """persist() 只依赖 commit()，单元测试用假会话。"""

    def __init__(self) -> None:
        self.commits = 0

    def commit(self) -> None:
        self.commits += 1


class _FakeVersion:
    def __init__(
        self,
        *,
        title: str = "审计资产",
        version: int = 1,
        approval_status: str = "draft",
        content: str = "正文",
        quality_report: dict | None = None,
    ) -> None:
        self.title = title
        self.version = version
        self.approval_status = approval_status
        self.content = content
        self.quality_report = quality_report if quality_report is not None else {
            "schema_version": 1,
            "gates": {"fact_consistency": {"passed": True, "hits": []}},
            "overall_passed": True,
        }


def _make_items(fail_ids: tuple[str, ...] = (), unknown_ids: tuple[str, ...] = ()) -> list[dict]:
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


@pytest.fixture
def audit_service() -> CoreEeaTAuditService:
    return CoreEeaTAuditService(_FakeDB(), vendor_root=VENDOR_ROOT)


# ---------------------------------------------------------------------------
# 字段契约
# ---------------------------------------------------------------------------


def test_vendor_root_resolves_to_pinned_copy() -> None:
    """Given 主仓 backend/vendor，When 解析，Then 定位到钉死 v20.2.0 副本且 runtime 可用。"""
    assert resolve_vendor_root() == VENDOR_ROOT.resolve()
    assert check_runtime(VENDOR_ROOT) is None


def test_ship_field_contract(audit_service: CoreEeaTAuditService) -> None:
    """Given 80 项全 pass，When 审计，Then SHIP/SCORED 且字段齐备。"""
    core = audit_service.audit(
        _FakeVersion(),
        items=_make_items(),
        content_type="product-review",
        observed_at=OBSERVED_AT,
    )

    assert core["verdict"] == "SHIP"
    assert core["status"] == "DONE"
    assert core["score_state"] == "SCORED"
    assert core["raw_score"] == 100
    assert core["final_score"] == 100
    assert core["cap_applied"] is False
    assert core["veto_items_failed"] == []
    assert core["veto_count"] == 0
    assert core["fix_items"] == []
    assert core["coverage"] == 100
    assert core["score_confidence"] == "high"
    assert core["profile"] == "product-review"
    assert core["content_type"] == "product-review"
    assert core["market"] == "us"
    assert core["observed_at"] == OBSERVED_AT
    assert core["upstream_version"] == "20.2.0"
    assert core["license"] == "Apache-2.0"
    assert core["catalog_version"] == "20.2.0"
    assert core["schema_version"] == "3.0"
    assert isinstance(core["run"], dict) and len(core["run"]["items"]) == 80
    assert isinstance(core["scorer_output"], dict)


def test_fix_one_veto_caps_final_at_59(audit_service: CoreEeaTAuditService) -> None:
    """Given 仅 T04 一票否决，When 审计，Then FIX 且 final=min(raw,59)、带修复项。"""
    core = audit_service.audit(
        _FakeVersion(),
        items=_make_items(fail_ids=("T04",)),
        content_type="product-review",
        observed_at=OBSERVED_AT,
    )

    assert core["verdict"] == "FIX"
    assert core["status"] == "DONE_WITH_CONCERNS"
    assert core["score_state"] == "SCORED"
    assert core["cap_applied"] is True
    assert core["final_score"] == min(core["raw_score"], 59)
    assert core["final_score"] <= 59
    assert core["veto_items_failed"] == ["CORE-EEAT-T04"]
    fix_ids = {entry["id"] for entry in core["fix_items"]}
    assert "CORE-EEAT-T04" in fix_ids


def test_block_two_vetoes_has_no_final_score(audit_service: CoreEeaTAuditService) -> None:
    """Given C01+R10 两票否决，When 审计，Then BLOCK 且不出 final_score。"""
    core = audit_service.audit(
        _FakeVersion(),
        items=_make_items(fail_ids=("C01", "R10")),
        content_type="product-review",
        observed_at=OBSERVED_AT,
    )

    assert core["verdict"] == "BLOCK"
    assert core["status"] == "DONE"
    assert core["veto_items_failed"] == ["CORE-EEAT-C01", "CORE-EEAT-R10"]
    assert core["veto_count"] == 2
    assert "final_score" not in core


def test_undecided_missing_evidence_has_no_scores(audit_service: CoreEeaTAuditService) -> None:
    """Given 适用项缺证据，When 审计，Then NOT_SCORED/UNDECIDED 且无任何分数键。"""
    core = audit_service.audit(
        _FakeVersion(),
        items=_make_items(unknown_ids=("T04",)),
        content_type="product-review",
        observed_at=OBSERVED_AT,
    )

    assert core["score_state"] == "NOT_SCORED"
    assert core["verdict"] == "UNDECIDED"
    assert core["status"] == "NEEDS_INPUT"
    assert "raw_score" not in core
    assert "final_score" not in core
    assert core["gaps"]


def test_veto_ids_are_limited_to_catalog_whitelist() -> None:
    """Given scorer 输出白名单外的否决 ID，When 组装，Then 过滤且计数一致。"""
    run = {
        "framework": "CORE-EEAT",
        "profile": "product-review",
        "target": "t",
        "observed_at": OBSERVED_AT,
        "context": {"content_type": "product-review", "market": "us", "publication_state": "draft"},
        "items": [],
    }
    scorer_output = {
        "score_state": "SCORED",
        "verdict": "BLOCK",
        "status": "DONE",
        "veto_items_failed": ["C01", "X99"],
        "evidence_coverage": 100,
        "score_confidence": "high",
    }
    core = build_core_eeat(run, scorer_output)
    assert core["veto_items_failed"] == ["CORE-EEAT-C01"]
    assert core["veto_count"] == 1


# ---------------------------------------------------------------------------
# overall_passed 判定表
# ---------------------------------------------------------------------------


def test_block_sets_overall_passed_false_with_error_code() -> None:
    """Given BLOCK，When 并入报告，Then overall_passed=false + GEO_CORE_EEAT_BLOCKED。"""
    report = apply_core_eeat_to_report(
        {"overall_passed": True, "gates": {"geo_structure": {"passed": True, "hits": []}}},
        {"verdict": "BLOCK"},
    )
    assert report["overall_passed"] is False
    assert report["status"] == "quality_failed"
    assert report["error_code"] == "GEO_CORE_EEAT_BLOCKED"
    assert report["gates"]["geo_structure"]["passed"] is True  # 原四门不被改写


@pytest.mark.parametrize("verdict", ["SHIP", "FIX", "UNDECIDED"])
def test_non_block_verdicts_do_not_change_overall_passed(verdict: str) -> None:
    """Given SHIP/FIX/UNDECIDED，When 并入报告，Then overall_passed 维持四门结果。"""
    report = apply_core_eeat_to_report({"overall_passed": True, "gates": {}}, {"verdict": verdict})
    assert report["overall_passed"] is True
    assert "error_code" not in report


def test_core_eeat_does_not_overwrite_four_gates(audit_service: CoreEeaTAuditService) -> None:
    """Given 已有四门 gates，When 落库 core_eeat，Then gates 内容保持逐字不变。"""
    gates = {"fact_consistency": {"passed": True, "hits": []}}
    version = _FakeVersion(quality_report={"schema_version": 1, "gates": gates, "overall_passed": True})
    core = audit_service.audit(
        version, items=_make_items(), content_type="product-review", observed_at=OBSERVED_AT
    )
    report = audit_service.persist(version, core)

    assert report["gates"] == gates
    assert report["core_eeat"]["verdict"] == "SHIP"
    assert report["overall_passed"] is True


# ---------------------------------------------------------------------------
# NOT_SCORED 自证（禁止编造分数）
# ---------------------------------------------------------------------------


def test_missing_scorer_runtime_yields_not_scored_without_scores(tmp_path: Path) -> None:
    """Given vendor 缺文件，When 构造 runtime 不可用结果，Then 只有 NOT_SCORED 无分数。"""
    broken = tmp_path / "broken-vendor"
    (broken / "scripts").mkdir(parents=True)
    runtime_error = check_runtime(broken)
    assert runtime_error is not None

    core = runtime_unavailable_core_eeat(runtime_error)
    assert core["score_state"] == "NOT_SCORED"
    assert core["status"] == "BLOCKED"
    assert core["verdict"] == "UNDECIDED"
    assert "raw_score" not in core
    assert "final_score" not in core
    assert "runtime_error" in core


def test_broken_scorer_nonzero_exit_raises_runtime_unavailable(tmp_path: Path) -> None:
    """Given 文件齐全但 scorer 非零退出，When 调 scorer，Then 抛 runtime 不可用（无分数）。"""
    broken = tmp_path / "broken-vendor"
    (broken / "scripts").mkdir(parents=True)
    (broken / "references").mkdir(parents=True)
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
    assert check_runtime(broken) is None

    with pytest.raises(CoreEeaTRuntimeUnavailable):
        run_scorer(
            {
                "framework": "CORE-EEAT",
                "profile": "product-review",
                "target": "t",
                "observed_at": OBSERVED_AT,
                "context": {},
                "items": [],
            },
            broken,
        )


def test_invalid_items_fail_closed() -> None:
    """Given 非法 state 的观察，When 审计，Then scorer 报错 → runtime 不可用（不编造分数）。"""
    items = _make_items()
    items[0]["state"] = "bogus"
    service = CoreEeaTAuditService(_FakeDB(), vendor_root=VENDOR_ROOT)
    with pytest.raises(CoreEeaTRuntimeUnavailable):
        service.audit(
            _FakeVersion(), items=items, content_type="product-review", observed_at=OBSERVED_AT
        )


# ---------------------------------------------------------------------------
# 送审否决（真实 DB）
# ---------------------------------------------------------------------------


@pytest.fixture
def db() -> Iterator[Session]:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine)
    session = factory()
    yield session
    session.close()
    engine.dispose()


def _make_asset_version(db: Session, quality_report: dict) -> tuple[GEOContentAsset, GEOAssetVersion]:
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


def test_submit_review_rejected_when_core_eeat_block(db: Session) -> None:
    """Given core_eeat=BLOCK，When 送审，Then 以 GEO_CORE_EEAT_BLOCKED 否决。"""
    asset, version = _make_asset_version(
        db,
        {
            "overall_passed": False,
            "error_code": "GEO_CORE_EEAT_BLOCKED",
            "gates": {"fact_consistency": {"passed": True, "hits": []}},
            "core_eeat": {"verdict": "BLOCK", "veto_items_failed": ["CORE-EEAT-C01", "CORE-EEAT-R10"]},
        },
    )
    with pytest.raises(AssetReviewError) as exc:
        GEOAssetReviewService(db).submit_for_review(asset.id, version.id, 1)
    assert exc.value.error_code == "GEO_CORE_EEAT_BLOCKED"


def test_submit_review_allowed_when_core_eeat_fix(db: Session) -> None:
    """Given core_eeat=FIX 且原四门通过，When 送审，Then 放行（人审仍需）。"""
    asset, version = _make_asset_version(
        db,
        {
            "overall_passed": True,
            "gates": {"fact_consistency": {"passed": True, "hits": []}},
            "core_eeat": {"verdict": "FIX", "fix_items": [{"id": "CORE-EEAT-T04", "state": "fail", "reason": "x"}]},
        },
    )
    result = GEOAssetReviewService(db).submit_for_review(asset.id, version.id, 1)
    assert result.status == "pending_review"


def test_submit_review_allowed_when_core_eeat_undecided(db: Session) -> None:
    """Given core_eeat=UNDECIDED（不算失败），When 送审，Then 放行但不得当 SHIP。"""
    asset, version = _make_asset_version(
        db,
        {
            "overall_passed": True,
            "gates": {"fact_consistency": {"passed": True, "hits": []}},
            "core_eeat": {"verdict": "UNDECIDED", "score_state": "NOT_SCORED"},
        },
    )
    result = GEOAssetReviewService(db).submit_for_review(asset.id, version.id, 1)
    assert result.status == "pending_review"


def test_four_gate_failure_blocks_even_when_core_eeat_ship(db: Session) -> None:
    """Given 原四门失败且 CORE-EEAT=SHIP，When 送审，Then 仍拒绝（四门硬门禁优先）。"""
    asset, version = _make_asset_version(
        db,
        {
            "overall_passed": False,
            "error_code": "GEO_UNSUPPORTED_FACT",
            "gates": {"source_coverage": {"passed": False, "hits": []}},
            "core_eeat": {"verdict": "SHIP", "score_state": "SCORED"},
        },
    )
    with pytest.raises(AssetReviewError) as exc:
        GEOAssetReviewService(db).submit_for_review(asset.id, version.id, 1)
    assert exc.value.error_code == "GEO_UNSUPPORTED_FACT"