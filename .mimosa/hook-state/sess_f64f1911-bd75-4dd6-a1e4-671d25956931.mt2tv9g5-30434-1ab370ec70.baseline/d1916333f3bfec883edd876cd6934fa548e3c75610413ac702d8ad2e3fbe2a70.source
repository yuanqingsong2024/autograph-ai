"""可信 GEO 四类质量门测试。"""

from datetime import datetime, timezone

import pytest

from backend.models.geo_trusted_models import GEOKnowledgeSnapshot
from backend.services.geo_quality_gate_service import GEOQualityGateService


@pytest.fixture
def snapshot() -> GEOKnowledgeSnapshot:
    """创建带事实来源和禁用表述的快照对象。"""
    return GEOKnowledgeSnapshot(
        id=1,
        user_id=7,
        campaign_id=9,
        knowledge_base_id=3,
        snapshot_hash="snapshot-hash",
        member_count=2,
        member_manifest={
            "schema_version": 1,
            "members": [
                {
                    "revision_id": 101,
                    "entry_id": 201,
                    "revision_no": 1,
                    "content": "示例品牌提供咨询服务。",
                    "content_hash": "fact-hash",
                    "entry_type": "service",
                    "source_ids": [301],
                },
                {
                    "revision_id": 102,
                    "entry_id": 202,
                    "revision_no": 1,
                    "content": "绝对第一的品牌。",
                    "content_hash": "prohibited-hash",
                    "entry_type": "prohibited_claim",
                    "source_ids": [302],
                },
            ],
        },
        created_by=7,
    )


def test_unsupported_fact_returns_geo_error(snapshot: GEOKnowledgeSnapshot) -> None:
    """Given 外部事实没有快照来源，When 执行门禁，Then 返回 GEO_UNSUPPORTED_FACT。"""
    service = GEOQualityGateService()
    report = service.evaluate(
        snapshot,
        {
            "title": "示例品牌服务介绍",
            "content": "示例品牌提供咨询服务。另有未经证实的外部事实。",
            "structured_fields": {
                "entities": ["示例品牌"],
                "facts": [
                    {
                        "paragraph": 2,
                        "text": "未经证实的外部事实",
                        "external": True,
                        "revision_id": None,
                        "source_ids": [],
                    },
                ],
            },
        },
        "article",
        checked_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
    )

    assert report["overall_passed"] is False
    assert report["error_code"] == "GEO_UNSUPPORTED_FACT"
    assert report["status"] == "quality_failed"
    assert report["gates"]["source_coverage"]["passed"] is False
    assert report["gates"]["source_coverage"]["hits"][0]["paragraph"] == 2


def test_prohibited_claim_blocks_review(snapshot: GEOKnowledgeSnapshot) -> None:
    """Given 内容命中禁用表述，When 执行门禁，Then 质量报告禁止进入审核。"""
    service = GEOQualityGateService()
    report = service.evaluate(
        snapshot,
        {
            "title": "示例品牌服务介绍",
            "content": "示例品牌是绝对第一的品牌。",
            "structured_fields": {"entities": ["示例品牌"]},
        },
        "article",
        checked_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
    )

    assert report["overall_passed"] is False
    assert report["gates"]["prohibited_claim"]["passed"] is False
    assert report["error_code"] == "GEO_QUALITY_GATE_FAILED"


@pytest.mark.parametrize("generation_type", ["article", "faq", "product_comparison", "video_script"])
def test_all_four_gates_pass_for_good_content(
    snapshot: GEOKnowledgeSnapshot,
    generation_type: str,
) -> None:
    """Given 四种合法结构化内容，When 执行门禁，Then 四门全部通过。"""
    structured_fields = {
        "entities": ["示例品牌"],
        "facts": [{"paragraph": 1, "text": "示例品牌提供咨询服务。", "revision_id": 101, "source_ids": [301]}],
        "faq": [{"question": "提供什么服务？", "answer": "提供咨询服务。"}],
        "comparison_dimensions": ["服务范围", "交付方式"],
        "storyboard": [{"scene": 1, "visual": "品牌办公室", "voiceover": "提供咨询服务。"}],
        "script": "示例品牌提供咨询服务。",
        "material_suggestions": ["品牌标识素材"],
    }
    report = GEOQualityGateService().evaluate(
        snapshot,
        {"title": "示例品牌服务介绍", "content": "示例品牌提供咨询服务。", "structured_fields": structured_fields},
        generation_type,
        checked_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
    )

    assert report["overall_passed"] is True
    assert all(gate["passed"] for gate in report["gates"].values())


def test_quality_report_is_deterministic(snapshot: GEOKnowledgeSnapshot) -> None:
    """Given 相同输入和检测时间，When 重复执行，Then 报告完全一致。"""
    service = GEOQualityGateService()
    content = {
        "title": "示例品牌服务介绍",
        "content": "示例品牌提供咨询服务。",
        "structured_fields": {
            "entities": ["示例品牌"],
            "facts": [{"paragraph": 1, "text": "示例品牌提供咨询服务。", "revision_id": 101, "source_ids": [301]}],
        },
    }
    checked_at = datetime(2026, 1, 1, tzinfo=timezone.utc)

    first = service.evaluate(snapshot, content, "article", checked_at=checked_at)
    second = service.evaluate(snapshot, content, "article", checked_at=checked_at)

    assert first == second
