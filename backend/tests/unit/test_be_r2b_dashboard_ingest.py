"""BE-R2b / B-S7：SEO 仪表盘统计与趋势必须反映分析/优化结果。

走查现象（2026-12-09 / 复验 2026-12-10）：
    跑完一次 SEO 分析（综合 75 分）后，仪表盘仍是「总内容数 0、平均评分 0.0」，趋势空态。

根因：`/seo/dashboard/overview` 与 `/score-distribution` 只读 `generated_contents`
（且把 `optimization_history` 仅当「内容表无分数」时的兜底），而
`/content-optimization/analyze` 写入的是 `workspace_analysis_snapshots`
（analysis_type='seo'）⇒ 分析结果压根不进统计。

本用例覆盖的口径（写进 `seo_dashboard` 模块 docstring 的那一套）：
    - 来源三处：内容库 / SEO 分析快照 / AI 优化历史
    - 按正文指纹去重（同一份正文「先生成再分析」只算 1 条）
    - 无评分的条目计入总内容数，但不参与平均分与趋势（不把未分析当成 0 分）
"""
import json
from datetime import date, datetime, timedelta

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from backend.models.db_models import (
    GeneratedContent,
    OptimizationHistoryModel,
    CompetitorProfile,
)
from backend.routers import seo_dashboard

USER_ID = 34

_SNAPSHOT_DDL = """
CREATE TABLE workspace_analysis_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    analysis_type VARCHAR(20) NOT NULL,
    payload TEXT NOT NULL,
    source_content TEXT,
    created_at DATETIME
)
"""


@pytest.fixture
def db():
    engine = create_engine("sqlite://")
    GeneratedContent.__table__.create(engine)
    OptimizationHistoryModel.__table__.create(engine)
    CompetitorProfile.__table__.create(engine)
    with engine.begin() as conn:
        conn.execute(text(_SNAPSHOT_DDL))
    session = sessionmaker(bind=engine)()
    yield session
    session.close()


def _add_snapshot(db, payload: dict, source_content: str, created_at: datetime = None,
                  analysis_type: str = "seo", user_id: int = USER_ID) -> None:
    db.execute(
        text(
            "INSERT INTO workspace_analysis_snapshots "
            "(user_id, analysis_type, payload, source_content, created_at) "
            "VALUES (:uid, :atype, :payload, :src, :ts)"
        ),
        {
            "uid": user_id,
            "atype": analysis_type,
            "payload": json.dumps(payload, ensure_ascii=False),
            "src": source_content,
            "ts": created_at or datetime.now(),
        },
    )
    db.commit()


def _add_content(db, content: str, seo_score=None, created_at: datetime = None,
                 keywords: str = None) -> GeneratedContent:
    row = GeneratedContent(
        user_id=USER_ID,
        title="t",
        content=content,
        seo_score=seo_score,
        keywords=keywords,
        created_at=created_at or datetime.now(),
        updated_at=created_at or datetime.now(),
    )
    db.add(row)
    db.commit()
    return row


def _add_history(db, original: str, after_score: int, content_id=None,
                 created_at: datetime = None) -> OptimizationHistoryModel:
    row = OptimizationHistoryModel(
        user_id=USER_ID,
        content_id=content_id,
        original_content=original,
        optimized_content=original + "（优化后）",
        optimization_type="comprehensive",
        after_seo_score=after_score,
        created_at=created_at or datetime.now(),
    )
    db.add(row)
    db.commit()
    return row


async def _overview(db, period: str = "7d") -> dict:
    response = await seo_dashboard.get_seo_overview(
        period=period, current_user={"id": USER_ID}, db=db
    )
    return response.data


# =============================================================================
# B-S7 主场景：只跑了一次 SEO 分析（75 分），仪表盘必须立刻有数
# =============================================================================

@pytest.mark.asyncio
async def test_analysis_result_enters_overview_and_trend(db):
    """分析快照（75 分）必须进总内容数 / 平均评分 / 趋势（不得靠前端临时算）。"""
    _add_snapshot(db, {"overall_score": 75, "keywords": ["seo优化"]}, "一段被分析的中文正文")

    data = await _overview(db)

    assert data["overview"]["total_content"] == 1
    assert data["overview"]["avg_seo_score"] == 75.0
    assert data["overview"]["medium_quality_count"] == 1
    assert data["sources"]["analysis"] == 1

    trend = data["trend"]
    assert len(trend) == 1
    assert trend[0]["date"] == date.today().isoformat()
    assert trend[0]["avg_score"] == 75.0
    assert trend[0]["content_count"] == 1

    # 热门关键词也来自同一份分析结果（B-G2「随 B-S7」）
    assert data["top_keywords"][0]["keyword"] == "seo优化"


@pytest.mark.asyncio
async def test_score_distribution_uses_same_pool(db):
    """评分分布与分析结果同源：75 分必须落在 70-79 档，不再是空态。"""
    _add_snapshot(db, {"overall_score": 75}, "正文A")

    response = await seo_dashboard.get_score_distribution(
        current_user={"id": USER_ID}, db=db
    )
    distribution = {row["range"]: row["count"] for row in response.data["distribution"]}

    assert distribution["70-79"] == 1
    assert sum(distribution.values()) == 1


# =============================================================================
# 口径：去重 / 无分数条目 / 多来源
# =============================================================================

@pytest.mark.asyncio
async def test_generated_then_analyzed_is_one_item(db):
    """同一份正文「先生成、后分析」必须算 1 条，不能因为分析动作翻倍。"""
    text_ = "同一份正文内容"
    _add_content(db, text_, seo_score=None)
    _add_snapshot(db, {"overall_score": 75}, text_)

    data = await _overview(db)

    assert data["overview"]["total_content"] == 1, data["sources"]
    assert data["overview"]["avg_seo_score"] == 75.0


@pytest.mark.asyncio
async def test_content_without_score_counts_but_does_not_drag_average(db):
    """未分析的内容计入总内容数，但不把平均分拉成 0（未分析 ≠ 0 分）。"""
    _add_content(db, "尚未分析的正文", seo_score=None)
    _add_snapshot(db, {"overall_score": 80}, "另一份已分析正文")

    data = await _overview(db)

    assert data["overview"]["total_content"] == 2
    assert data["overview"]["avg_seo_score"] == 80.0
    assert data["overview"]["high_quality_count"] == 1


@pytest.mark.asyncio
async def test_optimization_history_enters_overview(db):
    """AI 优化结果（after_seo_score）也要进仪表盘统计与趋势。"""
    _add_history(db, "优化前的正文", after_score=62)

    data = await _overview(db)

    assert data["overview"]["total_content"] == 1
    assert data["overview"]["avg_seo_score"] == 62.0
    assert data["trend"][0]["avg_score"] == 62.0
    assert data["sources"]["optimization"] == 1


@pytest.mark.asyncio
async def test_history_linked_to_content_is_not_double_counted(db):
    """优化历史挂在已存在的内容上时，不得重复计入总内容数。"""
    row = _add_content(db, "被优化的正文", seo_score=40)
    _add_history(db, "被优化的正文", after_score=88, content_id=row.id)

    data = await _overview(db)

    assert data["overview"]["total_content"] == 1
    assert data["overview"]["avg_seo_score"] == 40.0


@pytest.mark.asyncio
async def test_other_user_and_geo_snapshots_are_ignored(db):
    """只统计本人 + analysis_type='seo'，不得把别人的数据或 GEO 分析混进来。"""
    _add_snapshot(db, {"overall_score": 75}, "我的正文")
    _add_snapshot(db, {"overall_score": 99}, "别人的正文", user_id=USER_ID + 1)
    _add_snapshot(db, {"score": 10}, "GEO 正文", analysis_type="geo")

    data = await _overview(db)

    assert data["overview"]["total_content"] == 1
    assert data["overview"]["avg_seo_score"] == 75.0


# =============================================================================
# 趋势窗口
# =============================================================================

@pytest.mark.asyncio
async def test_trend_window_7d_vs_30d(db):
    """趋势按窗口过滤：10 天前的记录不进 7d，进 30d。"""
    _add_snapshot(db, {"overall_score": 50}, "十天前的正文",
                  created_at=datetime.now() - timedelta(days=10))
    _add_snapshot(db, {"overall_score": 90}, "今天的正文")

    data_7d = await _overview(db, period="7d")
    data_30d = await _overview(db, period="30d")

    assert [p["avg_score"] for p in data_7d["trend"]] == [90.0]
    assert len(data_30d["trend"]) == 2
    # 总内容数不受趋势窗口影响（窗口只裁剪趋势）
    assert data_7d["overview"]["total_content"] == 2
    assert data_30d["overview"]["total_content"] == 2


@pytest.mark.asyncio
async def test_empty_user_returns_zero_state(db):
    """无数据时返回零值与空趋势（保持既有空态契约）。"""
    data = await _overview(db)

    assert data["overview"]["total_content"] == 0
    assert data["overview"]["avg_seo_score"] == 0.0
    assert data["trend"] == []
    assert data["top_keywords"] == []
