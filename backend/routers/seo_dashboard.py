"""
SEO 仪表盘 API
提供 SEO 整体数据概览

无真实数据时返回空态（alerts=[] / competitors=0 / distribution=[]），
禁止返回「竞品A」等样例 JSON。

BE-R2b / B-S7：统计口径统一到「有 SEO 评分的内容条目」这一池子里，来源三处：
  1. generated_contents（内容库里的正文 + 该行的 seo_score）
  2. workspace_analysis_snapshots（analysis_type='seo'，即 /content-optimization/analyze
     写入的分析结果，分数取 payload.overall_score 或 payload.score）
  3. optimization_history（AI 优化结果，分数取 after_seo_score）
此前 overview / score-distribution 只读 1（且只把 2 当作 1 无分数时的兜底），
所以「跑完一次 SEO 分析（75 分）」在仪表盘上仍是「总内容数 0、平均评分 0.0、趋势空」。
"""
import hashlib
import json
import re
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.middleware.auth_middleware import get_current_user
from backend.models.schemas import BaseResponse
from backend.models.db_models import GeneratedContent, CompetitorProfile, OptimizationHistoryModel
from backend.core.database import get_db


router = APIRouter(prefix="/api/v1/seo/dashboard", tags=["SEO 仪表盘"])

SNAPSHOT_TABLE = "workspace_analysis_snapshots"

# 趋势窗口白名单（与前端 SeoTrendChart 的 period 联合类型保持一致）
TREND_WINDOWS = {"7d": 7, "30d": 30}


class SEOOverviewStats(BaseModel):
    """SEO 概览统计"""
    total_content: int = 0
    avg_seo_score: float = 0.0
    high_quality_count: int = 0  # 80分以上
    medium_quality_count: int = 0  # 60-80分
    low_quality_count: int = 0  # 60分以下
    improved_this_week: int = 0
    declined_this_week: int = 0


class SEOScoreTrend(BaseModel):
    """SEO 评分趋势"""
    date: str
    avg_score: float
    content_count: int


class TopKeyword(BaseModel):
    """热门关键词"""
    keyword: str
    count: int
    avg_score: float


class SEOAlert(BaseModel):
    """SEO 告警"""
    id: int
    type: str  # score_low, no_keywords, etc.
    severity: str  # high, medium, low
    message: str
    content_id: Optional[int] = None
    content_title: Optional[str] = None


class CompetitorOverview(BaseModel):
    """竞品概览"""
    total_competitors: int
    analyzed_this_week: int
    avg_domain_authority: float
    top_competitor: Optional[dict] = None


# =============================================================================
# 口径工具（B-S7）
# =============================================================================

def _content_seo_score(content) -> Optional[float]:
    """GeneratedContent 可能尚无 seo_score 列；安全读取。"""
    raw = getattr(content, "seo_score", None)
    if raw is None:
        return None
    try:
        return float(raw)
    except (TypeError, ValueError):
        return None


def _fingerprint(content: Optional[str]) -> str:
    """内容指纹：去掉所有空白 + 统一大小写后取 sha1。

    用于跨来源去重 —— 同一份正文被「生成」后再「分析」，在仪表盘上必须算 1 条，
    否则总内容数会被分析动作重复累加（虚高）。
    """
    normalized = re.sub(r"\s+", "", content or "").strip().lower()
    if not normalized:
        return ""
    return hashlib.sha1(normalized.encode("utf-8")).hexdigest()


def _as_datetime(value: Any) -> Optional[datetime]:
    """把 SQLite 原文字符串 / datetime / date 统一成 datetime。"""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    if isinstance(value, date):
        return datetime(value.year, value.month, value.day)
    if isinstance(value, str):
        raw = value.strip().replace("T", " ")
        for fmt in ("%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
            try:
                return datetime.strptime(raw[:26] if fmt.endswith("%f") else raw[:19], fmt)
            except ValueError:
                continue
        try:
            return datetime.fromisoformat(value)
        except ValueError:
            return None
    return None


def _parse_keywords(raw: Any) -> List[str]:
    """解析关键词字段（JSON 数组 / 逗号分隔 / 已解析列表）。"""
    if not raw:
        return []
    if isinstance(raw, (list, tuple, set)):
        return [str(k).strip() for k in raw if str(k).strip()]
    if isinstance(raw, str):
        text_ = raw.strip()
        if text_.startswith("["):
            try:
                loaded = json.loads(text_)
                if isinstance(loaded, list):
                    return [str(k).strip() for k in loaded if str(k).strip()]
            except (ValueError, TypeError):
                pass
        return [k.strip() for k in re.split(r"[,，;；]", text_) if k.strip()]
    return []


def _merge_item(
    items: Dict[str, dict],
    key: str,
    score: Optional[float],
    created_at: Optional[datetime],
    keywords: Optional[List[str]],
    source: str,
) -> None:
    """按指纹归并条目：同正文只算 1 条，分数取第一个非空值。"""
    existing = items.get(key)
    if existing is None:
        items[key] = {
            "fingerprint": key,
            "score": score,
            "created_at": created_at,
            "keywords": list(keywords or []),
            "source": source,
        }
        return
    if existing["score"] is None and score is not None:
        existing["score"] = score
    if existing["created_at"] is None and created_at is not None:
        existing["created_at"] = created_at
    for keyword in keywords or []:
        if keyword and keyword not in existing["keywords"]:
            existing["keywords"].append(keyword)


def _load_seo_snapshots(db: Session, user_id: int) -> List[dict]:
    """读取该用户的 SEO 分析快照（表由 alembic 创建，测试库同链）。"""
    try:
        rows = db.execute(
            text(
                f"SELECT id, payload, source_content, created_at FROM {SNAPSHOT_TABLE} "
                "WHERE user_id = :user_id AND analysis_type = 'seo'"
            ),
            {"user_id": user_id},
        ).fetchall()
    except Exception:
        # 表缺失（极早期库）时按无数据处理，不影响其余来源
        return []

    snapshots: List[dict] = []
    for row in rows:
        mapping = row._mapping if hasattr(row, "_mapping") else None
        get = (lambda k: mapping[k]) if mapping is not None else (lambda k: getattr(row, k, None))
        raw_payload = get("payload")
        try:
            payload = json.loads(raw_payload) if isinstance(raw_payload, str) else (raw_payload or {})
        except (ValueError, TypeError):
            payload = {}
        score = payload.get("overall_score")
        if score is None:
            score = payload.get("score")
        snapshots.append(
            {
                "id": get("id"),
                "score": score,
                "source_content": get("source_content"),
                "created_at": _as_datetime(get("created_at")),
                "keywords": _parse_keywords(payload.get("keywords")),
            }
        )
    return snapshots


def _collect_scored_items(db: Session, user_id: int) -> Dict[str, dict]:
    """收集该用户所有「内容条目」（跨三处来源，按正文指纹去重）。

    返回 fingerprint -> {score, created_at, keywords, source}。
    score 可能为 None（内容存在但尚无 SEO 评分）——这类条目计入总内容数，
    但不参与平均分/分档/趋势，避免把「未分析」当成 0 分拉低平均分。
    """
    items: Dict[str, dict] = {}

    # 1) 内容库
    contents = db.query(GeneratedContent).filter(GeneratedContent.user_id == user_id).all()
    content_ids = set()
    for content in contents:
        content_ids.add(content.id)
        key = _fingerprint(content.content) or f"content:{content.id}"
        _merge_item(
            items,
            key,
            _content_seo_score(content),
            _as_datetime(getattr(content, "created_at", None)),
            _parse_keywords(getattr(content, "keywords", None)),
            "content",
        )

    # 2) SEO 分析快照
    for snapshot in _load_seo_snapshots(db, user_id):
        score = snapshot["score"]
        try:
            score = float(score) if score is not None else None
        except (TypeError, ValueError):
            score = None
        key = _fingerprint(snapshot["source_content"]) or f"snapshot:{snapshot['id']}"
        _merge_item(
            items, key, score, snapshot["created_at"], snapshot["keywords"], "analysis"
        )

    # 3) AI 优化历史（content_id 已归属内容库时不重复计入）
    histories = (
        db.query(OptimizationHistoryModel)
        .filter(OptimizationHistoryModel.user_id == user_id)
        .all()
    )
    for history in histories:
        if history.content_id is not None and history.content_id in content_ids:
            continue
        score = history.after_seo_score
        try:
            score = float(score) if score is not None else None
        except (TypeError, ValueError):
            score = None
        key = _fingerprint(history.original_content) or f"history:{history.id}"
        _merge_item(
            items,
            key,
            score,
            _as_datetime(getattr(history, "created_at", None)),
            [],
            "optimization",
        )

    return items


def _build_trend(items: Dict[str, dict], period: str) -> List[dict]:
    """按天聚合「有评分条目」的平均分与条数（只返回有数据的天）。"""
    days = TREND_WINDOWS.get(period, TREND_WINDOWS["7d"])
    today = date.today()
    start = today - timedelta(days=days - 1)

    buckets: Dict[date, List[float]] = {}
    for item in items.values():
        score = item["score"]
        moment = item["created_at"]
        if score is None or moment is None:
            continue
        day = moment.date() if isinstance(moment, datetime) else moment
        if not isinstance(day, date) or day < start or day > today:
            continue
        buckets.setdefault(day, []).append(float(score))

    return [
        {
            "date": day.isoformat(),
            "avg_score": round(sum(scores) / len(scores), 1),
            "content_count": len(scores),
        }
        for day, scores in sorted(buckets.items())
    ]


def _build_top_keywords(items: Dict[str, dict], limit: int = 10) -> List[dict]:
    """按出现次数聚合关键词（附该关键词覆盖条目的平均分）。"""
    agg: Dict[str, dict] = {}
    for item in items.values():
        for keyword in item["keywords"]:
            key = str(keyword).strip()
            if not key:
                continue
            entry = agg.setdefault(key, {"count": 0, "scores": []})
            entry["count"] += 1
            if item["score"] is not None:
                entry["scores"].append(float(item["score"]))

    rows = [
        {
            "keyword": key,
            "count": value["count"],
            "avg_score": round(sum(value["scores"]) / len(value["scores"]), 1)
            if value["scores"]
            else 0.0,
        }
        for key, value in agg.items()
    ]
    rows.sort(key=lambda row: (-row["count"], row["keyword"]))
    return rows[:limit]


def _split_scores(items: Dict[str, dict]) -> List[float]:
    return [float(i["score"]) for i in items.values() if i["score"] is not None]


# =============================================================================
# 端点
# =============================================================================

@router.get("/overview", response_model=BaseResponse)
async def get_seo_overview(
    period: str = Query(
        default="7d",
        pattern="^(7d|30d)$",
        description="趋势窗口：7d / 30d（与前端 SeoTrendChart 的 period 一致）",
    ),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    获取 SEO 概览统计

    返回整体 SEO 状况的关键指标 + 评分趋势 + 热门关键词。
    数据来自内容库 / SEO 分析快照 / AI 优化历史三处（见模块 docstring）。
    """
    user_id = current_user.get("id")
    items = _collect_scored_items(db, user_id)
    scores = _split_scores(items)

    high = sum(s >= 80 for s in scores)
    medium = sum(60 <= s < 80 for s in scores)
    low = sum(s < 60 for s in scores)

    overview = SEOOverviewStats(
        total_content=len(items),
        avg_seo_score=round(sum(scores) / len(scores), 1) if scores else 0.0,
        high_quality_count=high,
        medium_quality_count=medium,
        low_quality_count=low,
    )

    # 来源拆解：让「总内容数」可核对（走查要求不得靠前端临时算）
    source_counts: Dict[str, int] = {"content": 0, "analysis": 0, "optimization": 0}
    for item in items.values():
        source_counts[item["source"]] = source_counts.get(item["source"], 0) + 1

    return BaseResponse(
        message="获取成功",
        data={
            "overview": overview.model_dump(),
            "trend": _build_trend(items, period),
            "top_keywords": _build_top_keywords(items),
            "sources": source_counts,
            "period": period,
        },
    )


@router.get("/alerts", response_model=BaseResponse)
async def get_seo_alerts(
    limit: int = 10,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    获取 SEO 告警列表

    基于用户真实内容/优化历史生成；无数据时返回空列表。
    """
    user_id = current_user.get("id")
    alerts: List[dict] = []
    alert_id = 1

    contents = (
        db.query(GeneratedContent)
        .filter(GeneratedContent.user_id == user_id)
        .order_by(GeneratedContent.updated_at.desc())
        .limit(200)
        .all()
    )
    low_score_items = []
    for c in contents:
        score = _content_seo_score(c)
        if score is not None and score < 60:
            low_score_items.append(c)

    for c in low_score_items[: max(0, limit)]:
        alerts.append(
            {
                "id": alert_id,
                "type": "score_low",
                "severity": "high",
                "message": f"文章《{c.title or '未命名'}》SEO评分低于60分",
                "content_id": c.id,
                "content_title": c.title,
            }
        )
        alert_id += 1

    # 优化历史中 after < 60 且尚无内容告警时补充
    if len(alerts) < limit:
        hist_rows = (
            db.query(OptimizationHistoryModel)
            .filter(
                OptimizationHistoryModel.user_id == user_id,
                OptimizationHistoryModel.after_seo_score < 60,
            )
            .order_by(OptimizationHistoryModel.created_at.desc())
            .limit(limit - len(alerts))
            .all()
        )
        for h in hist_rows:
            alerts.append(
                {
                    "id": alert_id,
                    "type": "score_low",
                    "severity": "medium",
                    "message": f"近期优化结果 SEO 评分仍低于60分（内容ID={h.content_id or 'N/A'}）",
                    "content_id": h.content_id,
                    "content_title": None,
                }
            )
            alert_id += 1

    return BaseResponse(
        message="获取成功",
        data={"alerts": alerts[:limit]},
    )


@router.get("/competitor-overview", response_model=BaseResponse)
async def get_competitor_overview(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    获取竞品分析概览（来自 competitor_profiles；空库返回零值与 null）
    """
    user_id = current_user.get("id")
    competitors = (
        db.query(CompetitorProfile)
        .filter(CompetitorProfile.user_id == user_id)
        .all()
    )
    week_ago = datetime.utcnow() - timedelta(days=7)
    analyzed_this_week = sum(
        1
        for c in competitors
        if c.last_analyzed_at and c.last_analyzed_at >= week_ago
    )
    authorities = [float(c.domain_authority or 0) for c in competitors]
    avg_da = round(sum(authorities) / len(authorities), 1) if authorities else 0.0

    top_competitor = None
    if competitors:
        top = max(competitors, key=lambda c: float(c.domain_authority or 0))
        top_competitor = {
            "name": top.domain,
            "url": f"https://{top.domain}" if top.domain and "://" not in top.domain else top.domain,
            "domain_authority": float(top.domain_authority or 0),
            "backlinks": int(top.backlink_count or 0),
        }

    return BaseResponse(
        message="获取成功",
        data={
            "total_competitors": len(competitors),
            "analyzed_this_week": analyzed_this_week,
            "avg_domain_authority": avg_da,
            "top_competitor": top_competitor,
        },
    )


@router.get("/score-distribution", response_model=BaseResponse)
async def get_score_distribution(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    获取 SEO 评分分布；无评分数据时 distribution=[]。

    BE-R2b / B-S7（B-G2 随此）：与 overview 同源（内容库 + 分析快照 + 优化历史），
    此前只读内容库 ⇒ 分析出 75 分后「评分分布」仍是空态。
    """
    user_id = current_user.get("id")
    ranges = [
        ("90-100", 90, 100.01),
        ("80-89", 80, 90),
        ("70-79", 70, 80),
        ("60-69", 60, 70),
        ("50-59", 50, 60),
        ("0-49", 0, 50),
    ]

    scores = _split_scores(_collect_scored_items(db, user_id))

    if not scores:
        return BaseResponse(message="获取成功", data={"distribution": []})

    total = len(scores)
    distribution = []
    for label, lo, hi in ranges:
        count = sum(1 for s in scores if lo <= s < hi)
        distribution.append(
            {
                "range": label,
                "count": count,
                "percentage": round(count * 100.0 / total, 1) if total else 0.0,
            }
        )

    return BaseResponse(message="获取成功", data={"distribution": distribution})
