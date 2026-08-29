"""竞品分析 API（用户范围内的持久化档案与实时分析）。"""
from datetime import datetime
from typing import List, Optional
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, HTTPException, Query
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
    return {"id": record["id"], "name": record["domain"], "url": _url(record["domain"]),
            "favicon": None, "domain_authority": record.get("domain_authority", 0),
            "page_authority": 0, "backlinks": record.get("backlink_count", 0),
            "referring_domains": 0, "added_at": record.get("first_analyzed_at"),
            "last_analyzed": record.get("last_analyzed_at"), "status": "active"}


@router.get("/list", response_model=BaseResponse)
async def list_competitors(search: Optional[str] = Query(None), limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0), current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    records = CompetitorAnalysisRepository(db).get_competitors(_user_id(current_user), search=search, limit=limit, offset=offset)
    return BaseResponse(message="获取成功", data={"competitors": [_present(r) for r in records]})


@router.post("/add", response_model=BaseResponse)
async def add_competitor(name: str, url: str, current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    domain = urlparse(url).netloc or urlparse(f"https://{url}").netloc
    if not domain:
        raise HTTPException(status_code=422, detail="无效 URL")
    repo = CompetitorAnalysisRepository(db)
    cid = repo.save_competitor(_user_id(current_user), domain)
    return BaseResponse(message="竞品添加成功", data={"id": cid, "name": name, "url": url, "added_at": datetime.now().isoformat(), "status": "pending"})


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
