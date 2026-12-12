"""BE-R2b / B-S4·N9：同 URL 竞品添加必须「明确已存在 + 支持覆盖/取消 + 自定义名称不丢」。

走查现象（2026-12-09）：
    填「名称 + https://example.com」点添加只弹「竞品已添加」，刷新后列表仍只有原
    example.com 一行、总数仍 1 —— 同 URL 的添加**静默合并进原行**并丢弃自定义名称。

根因：`competitor_profiles` 表没有 name 列，仓库层 `save_competitor` 只按
(user_id, domain) 静默 upsert，路由恒返回「竞品添加成功」。

修复后的契约（本文件即验收）：
    - 不存在 ⇒ 201 + message「竞品添加成功」，data.created=True
    - 已存在且未指定 overwrite ⇒ 409 + error_code=COMPETITOR_ALREADY_EXISTS，
      data 回带既有行；**不写库**（名称/总数都不变）
    - 已存在且 overwrite=true ⇒ 200 + message「竞品已更新」，名称变为新值
    - 名称归一：`https://Example.com/` 与 `example.com` 视为同一竞品
"""
import json
from urllib.parse import urlparse

import pytest
from fastapi.responses import JSONResponse
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.models.db_models import CompetitorProfile
from backend.repositories.competitor_analysis_repository import CompetitorAnalysisRepository
from backend.routers import seo_competitors

USER_ID = 34


@pytest.fixture
def db():
    engine = create_engine("sqlite://")
    CompetitorProfile.__table__.create(engine)
    session = sessionmaker(bind=engine)()
    yield session
    session.close()


async def _add(db, name: str, url: str, overwrite: bool = False):
    return await seo_competitors.add_competitor(
        name=name,
        url=url,
        overwrite=overwrite,
        current_user={"id": USER_ID},
        db=db,
    )


def _body(response) -> dict:
    """统一取响应体（201/200 走 BaseResponse，409 走 JSONResponse）。"""
    if isinstance(response, JSONResponse):
        return json.loads(response.body.decode("utf-8"))
    return json.loads(response.model_dump_json())


def _rows(db):
    return db.query(CompetitorProfile).filter(CompetitorProfile.user_id == USER_ID).all()


# =============================================================================
# B-S4 主场景：同 URL 第二次添加必须「明确已存在」，不得假成功
# =============================================================================

@pytest.mark.asyncio
async def test_new_competitor_returns_201_with_custom_name(db):
    """首次添加：201 新建，自定义名称落库（不再被丢弃）。"""
    response = await _add(db, "我的竞品A", "https://example.com")

    assert response.status_code == 201
    body = _body(response)
    assert body["message"] == "竞品添加成功"
    assert body["data"]["created"] is True
    assert body["data"]["updated"] is False

    rows = _rows(db)
    assert len(rows) == 1
    assert rows[0].name == "我的竞品A"


@pytest.mark.asyncio
async def test_same_url_returns_409_and_does_not_write(db):
    """同 URL 再添加：409「已存在」，且**不写库**（名称与总数都不变）。"""
    await _add(db, "我的竞品A", "https://example.com")

    response = await _add(db, "想改成的名字B", "https://example.com")

    assert response.status_code == 409
    body = _body(response)
    assert body["error_code"] == "COMPETITOR_ALREADY_EXISTS"
    assert "已存在" in body["message"]
    # 回带既有行，供前端弹「覆盖 / 取消」
    assert body["data"]["name"] == "我的竞品A"
    assert body["data"]["created"] is False

    rows = _rows(db)
    assert len(rows) == 1, "409 路径不得新增行"
    assert rows[0].name == "我的竞品A", "409 路径不得静默覆盖名称"


@pytest.mark.asyncio
async def test_overwrite_updates_name(db):
    """overwrite=true ⇒ 200「竞品已更新」，名称变为新值，仍是一行。"""
    await _add(db, "我的竞品A", "https://example.com")

    response = await _add(db, "覆盖后的名字B", "https://example.com", overwrite=True)

    assert response.status_code == 200
    body = _body(response)
    assert body["message"] == "竞品已更新"
    assert body["data"]["updated"] is True
    assert body["data"]["created"] is False

    rows = _rows(db)
    assert len(rows) == 1
    assert rows[0].name == "覆盖后的名字B"


@pytest.mark.asyncio
async def test_url_variants_are_same_competitor(db):
    """大小写/协议/尾斜杠差异必须视为同一竞品，否则又变回静默新增。"""
    await _add(db, "我的竞品A", "https://Example.com/")

    response = await _add(db, "别名", "example.com")

    assert response.status_code == 409
    assert len(_rows(db)) == 1


@pytest.mark.asyncio
async def test_overwrite_does_not_touch_last_analyzed_at(db):
    """覆盖名称不得刷新「最后分析时间」—— 分析时间只能由分析流程写入。"""
    from datetime import datetime

    repo = CompetitorAnalysisRepository(db)
    first = repo.upsert_competitor(USER_ID, "example.com", name="原名")
    row = db.query(CompetitorProfile).filter(CompetitorProfile.id == first.competitor_id).one()
    marker = datetime(2020, 1, 1, 8, 0, 0)
    row.last_analyzed_at = marker
    db.commit()

    repo.upsert_competitor(USER_ID, "example.com", name="新名", overwrite=True)

    db.expire_all()
    row = db.query(CompetitorProfile).filter(CompetitorProfile.id == first.competitor_id).one()
    assert row.name == "新名"
    assert row.last_analyzed_at == marker


# =============================================================================
# B-S4 持久化：刷新列表后新增行存在、总数一致、覆盖后名称为新值
# =============================================================================

@pytest.mark.asyncio
async def test_list_reflects_new_row_and_total(db):
    """新建后刷新列表：新增行存在，total 与列表条数一致。"""
    await _add(db, "竞品A", "https://a.example")
    await _add(db, "竞品B", "https://b.example")

    listing = await seo_competitors.list_competitors(
        search=None, limit=50, offset=0, current_user={"id": USER_ID}, db=db
    )

    assert listing.data["total"] == 2
    assert len(listing.data["competitors"]) == 2
    names = {row["name"] for row in listing.data["competitors"]}
    assert names == {"竞品A", "竞品B"}


@pytest.mark.asyncio
async def test_list_shows_overwritten_name_and_total_unchanged(db):
    """覆盖后刷新：名称是新值，总数仍为 1。"""
    await _add(db, "原名", "https://example.com")
    await _add(db, "新名", "https://example.com", overwrite=True)

    listing = await seo_competitors.list_competitors(
        search=None, limit=50, offset=0, current_user={"id": USER_ID}, db=db
    )

    assert listing.data["total"] == 1
    assert listing.data["competitors"][0]["name"] == "新名"
    assert listing.data["competitors"][0]["url"] == "https://example.com"


@pytest.mark.asyncio
async def test_legacy_row_without_name_falls_back_to_domain(db):
    """存量行（迁移前 name 为 NULL）回落显示域名，不破坏旧数据。"""
    db.add(CompetitorProfile(user_id=USER_ID, domain="legacy.example"))
    db.commit()

    listing = await seo_competitors.list_competitors(
        search=None, limit=50, offset=0, current_user={"id": USER_ID}, db=db
    )

    assert listing.data["competitors"][0]["name"] == "legacy.example"


@pytest.mark.asyncio
async def test_empty_name_is_rejected(db):
    """空名称 422，不得写入无名字的竞品行。"""
    with pytest.raises(seo_competitors.HTTPException) as exc:
        await _add(db, "   ", "https://example.com")

    assert exc.value.status_code == 422
    assert _rows(db) == []


@pytest.mark.asyncio
async def test_invalid_url_is_rejected(db):
    """无法解析出域名的输入 422（不得把空域名写库）。"""
    with pytest.raises(seo_competitors.HTTPException) as exc:
        await _add(db, "名字", "   ")

    assert exc.value.status_code == 422
    assert _rows(db) == []


def test_normalize_domain_handles_variants():
    """域名归一：协议 / 大小写 / 尾斜杠 / 裸域名 一律可比。"""
    assert seo_competitors._normalize_domain("https://Example.com/") == "example.com"
    assert seo_competitors._normalize_domain("http://example.com/a/b?c=1") == "example.com"
    assert seo_competitors._normalize_domain("example.com") == "example.com"
    assert seo_competitors._normalize_domain("   ") == ""
