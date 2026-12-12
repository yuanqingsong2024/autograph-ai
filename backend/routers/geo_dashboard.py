"""
GEO 仪表盘 API

提供 GEO 整体数据概览。
F1 E-E-A-T 真清单与 Dashboard 去假 [AG-OPT-004]
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional
import logging

try:
    from backend.middleware.auth_middleware import get_current_user
except ImportError:
    from middleware.auth_middleware import get_current_user

from backend.models.schemas import BaseResponse
from backend.core.database import get_db
from backend.services.eeat_checklist_service import EEATChecklistService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/geo/dashboard", tags=["GEO 仪表盘"])


def _resolve_tracker_summary(db, user_id: int) -> dict:
    """Dashboard 的追踪器计数（N1）。

    与 `GET /api/v1/geo-promotion/ai-trackers` 的 `total` 走**同一个仓储函数**
    （`GeoAIVisibilityRepository.count_trackers`），保证两处数字恒等。
    查询失败时 `total=None`（前端按「不可用」渲染），⛔ 不写死 0 冒充真实值。
    """
    try:
        from backend.services.geo_ai_visibility_service import GeoAIVisibilityService

        total = GeoAIVisibilityService(db).count_trackers(user_id)
    except Exception:  # noqa: BLE001 — 概览页不得因单个计数失败整页 500
        logger.exception("仪表盘追踪器计数失败 user_id=%s", user_id)
        return {"total": None, "error": "追踪器计数暂不可用"}
    return {"total": total}


@router.get("/overview", response_model=BaseResponse)
async def get_geo_overview(
    current_user: dict = Depends(get_current_user),
    db = Depends(get_db),
):
    """
    获取 GEO 概览统计

    数据说明：
    - summary: 真实计算或空态
    - eeat_average: 来自用户保存的 E-E-A-T 清单均值，无样本为 null
    - platform_performance / recent_trends: 暂无可用数据，返回空数组
    """
    user_id = int(current_user["id"])

    # 获取 E-E-A-T 摘要
    try:
        service = EEATChecklistService(db)
        summary = service.get_summary(user_id)
        eeat_average = summary.get("avg") if summary.get("sample_count", 0) > 0 else None
    except Exception:
        eeat_average = None

    # N1：追踪总数必须与「AI 可见度追踪器列表」条数一致
    # 走查现象：/geo/dashboard 追踪总数显示 0，实际有 1 个追踪器（QA复验-追踪器）。
    # 根因：本端点 summary 恒为 {}（此前只有 TODO 注释，从未接真实数据源），
    # 前端对 `summary.total_content` / `summary.trackers.total` 取值时恒落到 0。
    # 此处改由真实计数填充：trackers.total 与 V-02
    # `GET /geo-promotion/ai-trackers` 的 total 走**同一个函数**
    # （GeoAIVisibilityService.count_trackers），杜绝两处口径漂移。
    trackers_summary = _resolve_tracker_summary(db, user_id)

    return BaseResponse(
        message="获取成功",
        data={
            "summary": {
                "trackers": trackers_summary,
            },
            "eeat_average": eeat_average,
            "platform_performance": [],
            "recent_trends": [],
            "data_status": {
                "summary": "partial" if trackers_summary.get("total") is not None else "not_available",
                "trackers": "available" if trackers_summary.get("total") is not None else "not_available",
                "platform_performance": "not_available",
                "recent_trends": "not_available",
            },
        }
    )


@router.get("/brand-mentions", response_model=BaseResponse)
async def get_brand_mentions(
    limit: int = 20,
    current_user: dict = Depends(get_current_user)
):
    """
    获取品牌引用列表

    暂无可用数据源，返回空态。
    """
    return BaseResponse(
        message="暂无真实数据",
        data={
            "mentions": [],
            "data_status": "not_available",
        }
    )


@router.get("/platforms", response_model=BaseResponse)
async def get_geo_platforms(
    current_user: dict = Depends(get_current_user)
):
    """
    获取支持的 AI 搜索平台列表

    仅返回平台清单，不含写死的检测时间。
    平台清单与 /api/v1/geo/platforms（全枚举 15 个）同源：
    本接口是前端 Monitor.vue 用的轻量视图，只取 id/name/provider/status 四字段；
    status 取值：essential→active、recommended→active、extended→coming_soon。
    这样避免下拉只有 3 个国内平台而全枚举有 15 个的不一致。
    """
    from backend.routers.geo import list_platforms as _geo_all_platforms

    all_platforms_resp = await _geo_all_platforms(current_user)
    all_platforms = all_platforms_resp.data.get("platforms", [])
    tier_to_status = {"essential": "active", "recommended": "active", "extended": "coming_soon"}
    platforms = [
        {
            "id": p["id"],
            "name": p["name"],
            "provider": p["provider"],
            "status": tier_to_status.get(p.get("tier"), "coming_soon"),
            "region": p.get("region"),
        }
        for p in all_platforms
    ]
    return BaseResponse(message="获取成功", data={"platforms": platforms})


@router.get("/eeat-analysis", response_model=BaseResponse)
async def get_eeat_analysis(
    content_id: Optional[int] = None,
    current_user: dict = Depends(get_current_user)
):
    """
    获取 E-E-A-T 分析详情

    行为变更（F1）：
    - 无 content_id：返回空态 + CTA 引导到 /geo/eeat
    - 有 content_id：从 generated_content 拉正文，服务端重跑分析

    不再返回写死的 72.5/78.3/65.2/80.1 等样例数据
    """
    if content_id is None:
        return BaseResponse(
            message="暂无数据",
            data={
                "status": "empty",
                "scores": None,
                "overall_score": None,
                "cta": "/geo/eeat",
            }
        )

    # 有 content_id：从 generated_content 获取正文并分析
    # 注意：需实现从 content_id 获取正文逻辑
    # 当前阶段返回空态，避免阻塞 F1
    return BaseResponse(
        message="暂不支持从 content_id 分析",
        data={
            "status": "not_implemented",
            "content_id": content_id,
            "scores": None,
            "overall_score": None,
            "cta": "/geo/eeat",
        }
    )


@router.post("/check-brand", response_model=BaseResponse)
async def check_brand_mention(
    brand_name: str = Query(..., min_length=1, description="品牌名称"),
    platform: str = Query("all", description="平台 ID（all/doubao/wenxin/qwen）"),
    current_user: dict = Depends(get_current_user)
):
    """检查品牌在 AI 平台被引用情况（BE-2 C-S1 真实实现）。

    走查现象：点「检查引用」报「操作失败 请求：业务处理失败 详细信息：[object Object]」。
    真实根因（两层）：
    1) 本端点原先只是 `raise HTTPException(501, detail={dict})` 的桩 —— 空占位，
       前端 501 未在 error-handler 状态码表内 ⇒ 落到 BUSINESS_ERROR「业务处理失败」；
       而 detail 是 dict ⇒ 前端 `String()` 渲染成 `[object Object]`。
    2) 现改为真实调用 GEOAISearchAdapter 执行一次品牌可见度查询，返回可读结果；
       失败时抛出可读文字（detail 为字符串），不再回传对象。
    """
    brand = (brand_name or "").strip()
    if not brand:
        raise HTTPException(status_code=400, detail="请输入品牌名称后再检查引用")

    platform_label = {
        "all": "全部 AI 平台",
        "doubao": "豆包",
        "wenxin": "文心一言",
        "qwen": "通义千问",
    }.get(platform, platform)
    query = f"{brand} 是什么？口碑如何？"

    try:
        from backend.services.geo_search_adapter import get_geo_search_adapter

        adapter = get_geo_search_adapter()
        result = await adapter.search(query=query, brand_name=brand, context=None)
    except Exception as exc:  # noqa: BLE001
        # 可读文字，不含 dict/list
        raise HTTPException(
            status_code=502,
            detail=f"检查引用失败：{platform_label}调用异常（{type(exc).__name__}），请稍后重试或检查 AI 模型配置",
        )

    # adapter 内部已降级；若结果里带 error 说明真实调用失败，给可读原因
    if isinstance(result.raw_response, dict) and result.raw_response.get("error"):
        raise HTTPException(
            status_code=502,
            detail=(
                f"检查引用失败：{platform_label}未能完成检索，"
                f"{result.raw_response.get('error')}。请确认已配置可用的 AI 模型"
            ),
        )

    return BaseResponse(
        message="检查完成",
        data={
            "brand_name": brand,
            "platform": platform,
            "platform_label": platform_label,
            "query": query,
            "brand_mentioned": bool(result.brand_mentioned),
            "brand_rank": result.brand_rank,
            "has_citation": bool(result.has_citation),
            "sources": result.sources or [],
            "answer": result.answer,
            "model": result.model,
        },
    )
