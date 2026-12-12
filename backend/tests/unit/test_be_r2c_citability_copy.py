"""BE-R2c · C-S7 / C-M2 可引用性评分文案映射（接口响应不得出现 poor / Citability Score）。

走查残留（C-S7 / C-M2）：
  - 等级仍显示机器码 `poor`；
  - 副标题仍为英文 `Citability Score`。

验收（本文件对应）：
  - 等级与指标名走**文案映射**为中文，⛔ 页面与接口响应都不得出现
    `poor` / `Citability Score`。

鉴别力（变异 → 打红 → 还原 → 转绿）：
  把 `geo_score.citability_grade_label` 换回 `lambda c: c`（即不映射），
  `test_analyze_text_response_has_no_machine_code` 立刻打红；
  还原后转绿。
"""

from __future__ import annotations

import asyncio

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.middleware.auth_middleware import get_current_user
from backend.models.db_models import GeoCitabilityRun
from backend.routers import geo_score
from backend.services.geo_label_map import (
    CITABILITY_GRADE_LABELS,
    citability_grade_label,
    citability_score_meta,
)

USER = {"id": 4242, "role": "user", "username": "be_r2c_citability"}

#: 接口响应中禁止出现的英文残留
FORBIDDEN_IN_RESPONSE = ("poor", "fair", "excellent", "Citability Score")


class _FakeSuggestion:
    def __init__(self) -> None:
        self.category = "statistics"
        self.priority = "medium"
        self.impact = 5
        self.title = "增加统计数据和来源"
        self.description = "当前正文 81 字，实测 0 个数据点；建议按每 500 字 5 个数据点的密度补充到 1 个"
        self.example = None


class _FakeResult:
    """模拟 GEOCitabilityScorer.score 的返回（grade 用机器码，模拟真实评分器）。"""

    def __init__(self, grade: str = "poor") -> None:
        self.url = ""
        self.score = 32
        self.grade = grade
        self.breakdown = {
            "answerBlock": {"score": 0},
            "selfContainment": {"score": 25},
            "structure": {"score": 5},
            "statistics": {"score": 0, "totalWords": 81, "statsFound": 0},
            "authority": {"score": 2},
        }
        self.suggestions = [_FakeSuggestion()]
        self.quotable_sentences: list[str] = []
        self.analyzed_at = "2026-12-12T15:20:00"
        self.word_count = 81


class _FakeScorer:
    def __init__(self, grade: str = "poor") -> None:
        self._grade = grade

    def score(self, content=None, url=None, **kw):
        return _FakeResult(self._grade)


@pytest.fixture()
def client(monkeypatch):
    """构造只挂 geo_score 路由的测试客户端（内存库 + 固定用户）。"""
    engine = create_engine("sqlite://")
    GeoCitabilityRun.__table__.create(engine)
    session = sessionmaker(bind=engine)()
    monkeypatch.setattr(geo_score, "GEOCitabilityScorer", _FakeScorer)

    app = FastAPI()
    app.include_router(geo_score.router)
    app.dependency_overrides[get_current_user] = lambda: USER
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c
    session.close()
    engine.dispose()


# =============================================================================
# ① 映射表本身
# =============================================================================


def test_grade_label_maps_all_machine_codes():
    """四个机器码都有中文文案，且文案里不含英文机器码。"""
    assert set(CITABILITY_GRADE_LABELS) == {"excellent", "good", "fair", "poor"}
    for code, label in CITABILITY_GRADE_LABELS.items():
        assert label and code not in label
    assert citability_grade_label("poor") == "较差"
    assert citability_grade_label(None) is None
    # 未知码不臆造文案，回落为原值（避免静默丢失信息）
    assert citability_grade_label("weird") == "weird"


def test_score_meta_has_chinese_label_and_scope_note():
    """口径元数据：中文指标名 + 中文等级 + 两套分数的换算说明。"""
    meta = citability_score_meta("poor")
    assert meta["score_label"] == "可引用性评分"
    assert meta["grade_label"] == "较差"
    assert meta["grade_range"] == "50 分以下"
    assert meta["cross_score_note"], "两套分数必须给出口径说明（C-G5）"
    # 「Citability Score」不得出现在指标名里
    assert "Citability Score" not in meta["score_label"]


# =============================================================================
# ② 真实端点响应
# =============================================================================


def test_analyze_text_response_has_no_machine_code(client):
    """正文分析响应：grade 为中文，整个响应体不含机器码与英文副标题。"""
    resp = client.post("/api/v1/geo-score/analyze/text", json={"content": "这是一段测试正文。"})
    assert resp.status_code == 200, resp.text
    data = resp.json()["data"]

    assert data["grade"] == "较差"
    assert data["grade_label"] == "较差"
    assert data["score_label"] == "可引用性评分"

    body = str(resp.json())
    for token in FORBIDDEN_IN_RESPONSE:
        assert token not in body, f"接口响应出现英文残留: {token}"


def test_analyze_text_data_point_suggestion_uses_actual_word_count():
    """C-S7：数据点建议按**实际字数**给出，不再是「每 500 词 0.0 个数据点」。

    用**真实评分器**（不注入假数据）：正文 81 字、0 个数据点，
    断言建议文案里出现实际字数（由 `count_words_cn` 独立算出）与可执行目标数。
    """
    from autograph_content_sdk.analyzers.chinese_text_stats import count_words_cn
    from autograph_content_sdk.analyzers.geo_citability import GEOCitabilityScorer

    content = "搜索引擎优化是提升网站在搜索结果中排名的关键手段。"
    expected_words = count_words_cn(content)["total_words"]
    assert expected_words > 0

    result = GEOCitabilityScorer().score(content=content)
    stats = result.breakdown["statistics"]
    assert stats["totalWords"] == expected_words
    assert stats["statsFound"] == 0

    descriptions = [s.description for s in result.suggestions if s.category == "statistics"]
    assert descriptions, "统计维度必须给出建议"
    text = descriptions[0]

    # 反例：旧的固定话术
    assert "每500词" not in text
    assert "0.0 个数据点" not in text
    # 正例：实际字数 + 实测数据点数 + 可执行目标
    assert f"{expected_words} 字" in text
    assert "实测 0 个数据点" in text
    assert "补充到" in text


# =============================================================================
# ③ 历史 / 批量出口（同样不得透出机器码）
# =============================================================================


def test_history_localizes_grade_but_keeps_db_value():
    """历史列表响应是中文等级；库里仍存机器码（迁移/对比不受影响）。"""
    from backend.services.citability_history_service import CitabilityHistoryService

    engine = create_engine("sqlite://")
    GeoCitabilityRun.__table__.create(engine)
    db = sessionmaker(bind=engine)()
    try:
        svc = CitabilityHistoryService(db, USER["id"])
        svc.record_run(
            input_type="text", url=None, label="BE-R2c-历史", score=32, grade="poor",
            breakdown={"answerBlock": {"score": 0}}, suggestions=[{"title": "t"}],
            word_count=81, content="这是一段测试正文。",
        )

        # 库内真值仍是机器码
        stored = db.query(GeoCitabilityRun).one()
        assert stored.grade == "poor"

        data = asyncio.run(
            geo_score.list_history(
                content_hash=None, url=None, label=None, limit=20,
                current_user={"id": USER["id"]}, db=db,
            )
        )["data"]
        assert data["items"][0]["grade"] == "较差"
        assert "poor" not in str(data)
    finally:
        db.close()
        engine.dispose()
