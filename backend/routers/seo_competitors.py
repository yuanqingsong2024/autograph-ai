"""竞品分析 API（用户范围内的持久化档案与实时分析）。"""
import json
from datetime import datetime
from typing import List, Optional
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.middleware.auth_middleware import get_current_user
from backend.models.schemas import BaseResponse
from backend.core.database import get_db
from backend.repositories.competitor_analysis_repository import CompetitorAnalysisRepository
from backend.services.competitor_analysis_service import CompetitorAnalysisService

router = APIRouter(prefix="/api/v1/seo/competitors", tags=["竞品分析"])


class Competitor(BaseModel):
    id: int
    name: str
    url: str
    favicon: Optional[str] = None
    domain_authority: float = 0
    page_authority: float = 0
    backlinks: int = 0
    referring_domains: int = 0
    added_at: str
    last_analyzed: Optional[str] = None
    status: str = "active"


class CompetitorMetrics(BaseModel):
    url: str
    title: str = ""
    meta_description: str = ""
    h1_tags: List[str] = []
    keywords: List[dict] = []
    word_count: int = 0
    image_count: int = 0
    image_alt_ratio: float = 0
    internal_links: int = 0
    external_links: int = 0
    readability_score: float = 0


class ComparisonResult(BaseModel):
    advantages: List[str]
    disadvantages: List[str]
    opportunities: List[str]
    recommendations: List[dict]


class CompetitorAnalysisRequest(BaseModel):
    url: str
    competitor_id: int


def _user_id(user: dict) -> int:
    value = user.get("id", user.get("user_id"))
    if value is None:
        raise HTTPException(status_code=401, detail="用户身份无效")
    return int(value)


def _url(domain: str) -> str:
    return domain if domain.startswith(("http://", "https://")) else f"https://{domain}"


def _present(record: dict) -> dict:
    # B-S4·N9：优先返回用户自定义名称；存量行（name 为空）回落显示域名。
    display_name = (record.get("name") or "").strip() or record["domain"]
    return {"id": record["id"], "name": display_name, "url": _url(record["domain"]),
            "favicon": None, "domain_authority": record.get("domain_authority", 0),
            "page_authority": 0, "backlinks": record.get("backlink_count", 0),
            "referring_domains": 0, "added_at": record.get("first_analyzed_at"),
            "last_analyzed": record.get("last_analyzed_at"), "status": "active"}


def _normalize_domain(url: str) -> str:
    """把用户输入归一为可比较的域名（大小写/协议/尾斜杠不敏感）。

    B-S4·N9：`https://Example.com/` 与 `example.com` 必须视为同一个竞品，
    否则「同 URL 已存在」的判定会被写法差异绕过，又变回静默新增。
    """
    raw = (url or "").strip()
    if not raw:
        return ""
    parsed = urlparse(raw if "://" in raw else f"https://{raw}")
    return (parsed.netloc or "").strip().lower()


@router.get("/list", response_model=BaseResponse)
async def list_competitors(search: Optional[str] = Query(None), limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0), current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    repo = CompetitorAnalysisRepository(db)
    records = repo.get_competitors(_user_id(current_user), search=search, limit=limit, offset=offset)
    # total 与列表同源（不受分页影响）——前端据它校验「刷新后总数一致」
    total = repo.count_competitors(_user_id(current_user), search=search)
    return BaseResponse(message="获取成功", data={"competitors": [_present(r) for r in records], "total": total})


@router.post("/add", response_model=BaseResponse)
async def add_competitor(name: str, url: str, overwrite: bool = Query(False), current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    """添加竞品。

    B-S4·N9 契约（走查：同 URL 静默合并并丢弃自定义名称，却仍弹「竞品已添加」）：
    - 新建成功 → 201，message「竞品添加成功」，data.created=True
    - 同 URL 已存在且未指定 overwrite → **409 + error_code=COMPETITOR_ALREADY_EXISTS**，
      data 回带既有行（id/name/url），前端据此弹「已存在」并提供覆盖/取消；**不写库**
    - overwrite=true → 200，message「竞品已更新」，data.updated=True，名称为新值
    """
    domain = _normalize_domain(url)
    if not domain:
        raise HTTPException(status_code=422, detail="无效 URL")
    if not (name or "").strip():
        raise HTTPException(status_code=422, detail="竞品名称不能为空")

    outcome = CompetitorAnalysisRepository(db).upsert_competitor(
        _user_id(current_user), domain, name=name, overwrite=overwrite
    )

    payload = {
        "id": outcome.competitor_id,
        "name": outcome.name,
        "url": _url(domain),
        "domain": domain,
        "created": outcome.created,
        "updated": outcome.updated,
    }

    if outcome.existed and not overwrite:
        # B-S4·N9：走查「同 URL 静默合并进原行 + 丢弃自定义名称 + 仍弹竞品已添加」。
        # 这里返回可区分的 409（不是 200 假成功），并回带既有行，前端据此弹
        # 「已存在」并提供覆盖/取消。⚠️ 不写库：本次请求没有发生任何写入。
        return JSONResponse(
            status_code=409,
            content={
                "success": False,
                "status": "error",
                "error_code": "COMPETITOR_ALREADY_EXISTS",
                "message": (
                    f"竞品「{domain}」已存在于您的竞品列表（当前名称：{outcome.name}）。"
                    "如需覆盖名称请确认覆盖，或取消本次添加。"
                ),
                "data": payload,
                "timestamp": datetime.now().isoformat(),
            },
        )

    if outcome.created:
        return JSONResponse(
            status_code=201,
            content={
                "success": True,
                "status": "success",
                "message": "竞品添加成功",
                "data": {**payload, "status": "pending"},
                "timestamp": datetime.now().isoformat(),
            },
        )
    # 覆盖成功：200 显式返回（与 201 / 409 同一响应形态，前端无需按类型分支）
    return JSONResponse(
        status_code=200,
        content={
            "success": True,
            "status": "success",
            "message": "竞品已更新",
            "data": {**payload, "status": "active"},
            "timestamp": datetime.now().isoformat(),
        },
    )


@router.delete("/{competitor_id}", response_model=BaseResponse)
async def delete_competitor(competitor_id: int, current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    if not CompetitorAnalysisRepository(db).delete_competitor(competitor_id, _user_id(current_user)):
        raise HTTPException(status_code=404, detail="竞品不存在")
    return BaseResponse(message="竞品删除成功")


@router.post("/{competitor_id}/analyze", response_model=BaseResponse)
async def analyze_competitor(competitor_id: int, current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    repo = CompetitorAnalysisRepository(db)
    records = repo.get_competitors(_user_id(current_user), limit=1000)
    record = next((r for r in records if r["id"] == competitor_id), None)
    if not record:
        raise HTTPException(status_code=404, detail="竞品不存在")
    result = await CompetitorAnalysisService().compare_sites(_url(record["domain"]), [])
    return BaseResponse(message="分析任务已创建", data={"competitor_id": competitor_id, "status": "analyzing", "estimated_time": "30秒", "analysis": result})


@router.get("/{competitor_id}/metrics", response_model=BaseResponse)
async def get_competitor_metrics(competitor_id: int, url: Optional[str] = None, current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    records = CompetitorAnalysisRepository(db).get_competitors(_user_id(current_user), limit=1000)
    record = next((r for r in records if r["id"] == competitor_id), None)
    if not record:
        raise HTTPException(status_code=404, detail="竞品不存在")
    target = url or _url(record["domain"])
    metrics = await CompetitorAnalysisService()._analyze_single_site(target)
    return BaseResponse(message="获取成功", data={"competitor_id": competitor_id, "url": target, "metrics": metrics})


@router.post("/compare", response_model=BaseResponse)
async def compare_with_competitor(request: CompetitorAnalysisRequest, current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    records = CompetitorAnalysisRepository(db).get_competitors(_user_id(current_user), limit=1000)
    if not any(r["id"] == request.competitor_id for r in records):
        raise HTTPException(status_code=404, detail="竞品不存在")
    result = await CompetitorAnalysisService().compare_sites(request.url, [_url(next(r for r in records if r["id"] == request.competitor_id)["domain"])])
    return BaseResponse(message="对比分析完成", data={"competitor": {"id": request.competitor_id, "url": request.url}, "comparison": result})


@router.get("/discover", response_model=BaseResponse)
async def discover_competitors(domain: str, limit: int = Query(10, ge=1, le=50), current_user: dict = Depends(get_current_user)):
    result = await CompetitorAnalysisService().discover_competitors(_url(domain), [], max_competitors=limit)
    return BaseResponse(message="竞品发现完成", data={"discovered": result.get("competitors", [])})
