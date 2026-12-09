"""
GEO 仪表盘 API

提供 GEO 整体数据概览。
F1 E-E-A-T 真清单与 Dashboard 去假 [AG-OPT-004]
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional

try:
    from backend.middleware.auth_middleware import get_current_user
except ImportError:
    from middleware.auth_middleware import get_current_user

from backend.models.schemas import BaseResponse
from backend.core.database import get_db
from backend.services.eeat_checklist_service import EEATChecklistService

router = APIRouter(prefix="/api/v1/geo/dashboard", tags=["GEO 仪表盘"])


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

    # 获取真实内容统计
    # 注意：此处可扩展接入 GeneratedContent 等真实数据源
    # 当前返回空态，避免假数据

    return BaseResponse(
        message="获取成功",
        data={
            "summary": {
                # TODO(F1): 接入真实数据源后替换
                # total_content: 当前用户 generated_content count
                # avg_geo_score: 真实评分均值
                # brand_mentions_this_week: 品牌提及数
                # ai_citations: AI 引用数
            },
            "eeat_average": eeat_average,
            "platform_performance": [],
            "recent_trends": [],
            "data_status": {
                "summary": "not_available",  # 暂无真实数据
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

    仅返回平台清单，不含写死的检测时间
    """
    return BaseResponse(
        message="获取成功",
        data={
            "platforms": [
                {
                    "id": "doubao",
                    "name": "豆包",
                    "provider": "字节跳动",
                    "status": "active",
                },
                {
                    "id": "wenxinyiyan",
                    "name": "文心一言",
                    "provider": "百度",
                    "status": "active",
                },
                {
                    "id": "tongyi",
                    "name": "通义千问",
                    "provider": "阿里云",
                    "status": "active",
                },
                {
                    "id": "kimi",
                    "name": "Kimi",
                    "provider": "月之暗面",
                    "status": "coming_soon",
                },
            ]
        }
    )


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
    platform: str = Query(..., description="平台 ID（all/doubao/wenxin/qwen）"),
    current_user: dict = Depends(get_current_user)
):
    """
    检查品牌在 AI 平台被引用情况

    该功能暂不可用（501）。detail 携带可读 reason 与建议替代路径，
    供前端 toast 直接渲染（避免 [object Object]）。
    """
    raise HTTPException(
        status_code=501,
        detail={
            "success": False,
            "error_code": "FEATURE_NOT_AVAILABLE",
            "message": "「AI 平台引用检测」正在开发中，暂不可用。",
            "reason": "品牌提及检测功能正在开发中，尚未上线",
            "suggestion": (
                "请改用「引用检查」页面 (/geo/citation-tracker)："
                "选择品牌内容 → 选择 AI 平台 → 开始检测。"
                "若需快速验证品牌可见度，可在 /geo/ai-visibility 新建追踪器。"
            ),
            "alternative_route": "/geo/citation-tracker",
        }
    )
