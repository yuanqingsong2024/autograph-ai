"""
内容优化 API 路由
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import List, Optional
import logging

logger = logging.getLogger(__name__)

from backend.middleware.auth_middleware import get_current_user, require_admin
from backend.core.database_config import db_manager
from backend.core.exceptions import AppException
from backend.models.schemas import BaseResponse
from backend.services.content_optimizer import get_content_optimizer
from backend.services.seo_quota import get_quota_manager
from backend.services.usage_tracker import get_usage_tracker

router = APIRouter(prefix="/api/v1/content-optimization", tags=["content-optimization"])


# Pydantic 模型
class AnalyzeContentRequest(BaseModel):
    content: str
    title: Optional[str] = ""
    keywords: Optional[List[str]] = None


class OptimizeContentRequest(BaseModel):
    content: str
    optimization_type: str = "comprehensive"  # seo, readability, comprehensive


@router.post("/analyze", response_model=BaseResponse)
async def analyze_content(
    request: AnalyzeContentRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    分析内容质量

    - **content**: 内容文本
    - **title**: 标题（可选）
    - **keywords**: 关键词列表（可选）
    """
    try:
        optimizer = get_content_optimizer()

        result = await optimizer.analyze_content(
            content=request.content,
            title=request.title or "",
            keywords=request.keywords or []
        )

        # 持久化分析快照，供工作台导入面板复用
        snapshot_id = None
        try:
            from backend.routers.workspace_import import save_analysis_snapshot
            snapshot_payload = dict(result)
            snapshot_payload["keywords"] = request.keywords or []
            snapshot_payload["title"] = request.title
            snapshot_id = save_analysis_snapshot(
                current_user["id"], "seo", snapshot_payload,
                source_content=request.content
            )
        except Exception as persist_err:
            logger.warning(f"SEO 分析快照持久化失败（不影响分析返回）: {persist_err}")

        return BaseResponse(
            message="内容分析成功" if snapshot_id else "分析完成，但未能保存至看板",
            data={**result, "snapshot_id": snapshot_id or None},
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"分析失败: {str(e)}")


@router.post("/optimize", response_model=BaseResponse)
async def optimize_content(
    request: OptimizeContentRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    优化内容

    - **content**: 原始内容
    - **optimization_type**: 优化类型（seo, readability, comprehensive）
    """
    try:
        quota_manager = get_quota_manager()
        allowed, quota_status = quota_manager.check_and_consume_optimize(current_user["id"])
        if not allowed:
            # P1b 需求文档 §6（AC-25）：配额不足 → 契约内 PlanLimitExceededError
            # （403 PLAN_LIMIT_EXCEEDED + data.{quota_type,limit,current,plan,plan_id,upgrade_url}，
            # 资源总量型模板：资源=SEO 优化次数）。保留 seo_quota 用户级计数（PM 选乙）。
            # data.plan 用用户级真实 plan（seo_quota 表），非硬编码。
            _status_plan = quota_status.get("plan") or "free"
            _daily = quota_status.get("daily") or {}
            _monthly = quota_status.get("monthly") or {}
            # 语义：同时受日窗与月窗限制；取「更接近上限」的窗口展示
            _used = max(_daily.get("used", 0), _monthly.get("used", 0))
            _limit = max(_daily.get("limit", 0), _monthly.get("limit", 0))
            from backend.services.resource_quota import PlanLimitExceededError
            raise PlanLimitExceededError(
                quota_type="content_optimize",
                limit=int(_limit),
                current=int(_used),
                # §24 订正版：details.plan = 机器码（free/pro/...）；中文名由
                # main.py handler 层 PLAN_NAMES_CN 转换（响应体 data.plan）。
                plan=_status_plan,
                plan_id=_status_plan,
            )

        optimizer = get_content_optimizer()
        try:
            result = await optimizer.optimize_content(
                content=request.content,
                optimization_type=request.optimization_type,
                user_id=current_user["id"],
                save_history=True
            )
        except Exception:
            # 执行链路异常：回滚已扣额度，保证「消费」与「产出」同源
            quota_manager.release_optimize(current_user["id"])
            raise

        if not result.get("success") or not result.get("history_id"):
            # B-S1：优化未成功 / 未落历史记录 ⇒ 不该扣额度，
            # 否则会出现「本月已用 1、历史 0 次」的三处矛盾。
            quota_status = quota_manager.release_optimize(current_user["id"])

        if result.get("success"):
            try:
                await get_usage_tracker().record_usage(
                    user_id=current_user["id"],
                    provider="seo_optimizer",
                    model=result.get("model_used", "unknown"),
                    request_type="seo_optimize",
                    prompt_tokens=result.get("tokens_used", 0) // 2,
                    completion_tokens=result.get("tokens_used", 0) // 2,
                    cost=result.get("cost", 0.0),
                )
            except Exception:
                # SEO 配额成功后，UsageTracker 统计失败不影响主流程
                pass

        return BaseResponse(
            message="内容优化成功" if result.get("success") else "内容优化失败",
            data={
                **result,
                "quota": quota_status,
            },
        )
    except HTTPException:
        raise
    except AppException:
        # 契约异常（403/429/401 等）不得被 except Exception 吞成 500 ——
        # P1a 教训：publishing.py 曾把 PlanLimitExceededError 转 500。
        # 让全局 AppException handler（main.py）统一处理。
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"优化失败: {str(e)}")


@router.get("/history", response_model=BaseResponse)
async def get_optimization_history(
    limit: int = 20,
    offset: int = 0,
    current_user: dict = Depends(get_current_user)
):
    """
    获取优化历史记录列表

    - **limit**: 返回数量限制
    - **offset**: 偏移量
    """
    try:
        optimizer = get_content_optimizer()

        histories = await optimizer.get_history(
            user_id=current_user["id"],
            limit=limit,
            offset=offset
        )

        return BaseResponse(
            message="获取优化历史成功",
            data={
                "histories": histories,
                # B-S1：真实总数（COUNT(*)），不再用受 limit 截断的 len(histories)
                "total": await optimizer.count_history(current_user["id"])
            },
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取历史失败: {str(e)}")


@router.get("/history/{history_id}", response_model=BaseResponse)
async def get_history_detail(
    history_id: int,
    current_user: dict = Depends(get_current_user)
):
    """
    获取优化历史详情

    - **history_id**: 历史记录ID
    """
    try:
        optimizer = get_content_optimizer()

        detail = await optimizer.get_history_detail(
            user_id=current_user["id"],
            history_id=history_id
        )

        if not detail:
            raise HTTPException(status_code=404, detail="历史记录不存在")

        return BaseResponse(
            message="获取优化历史详情成功",
            data=detail,
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取详情失败: {str(e)}")


@router.delete("/history/{history_id}", response_model=BaseResponse)
async def delete_history(
    history_id: int,
    current_user: dict = Depends(get_current_user)
):
    """删除当前用户自己的优化历史记录"""
    try:
        optimizer = get_content_optimizer()
        deleted = await optimizer.delete_history(
            user_id=current_user["id"],
            history_id=history_id,
        )

        if not deleted:
            raise HTTPException(status_code=404, detail="历史记录不存在")

        return BaseResponse(
            message="删除优化历史成功",
            data={"deleted": True, "history_id": history_id},
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除历史失败: {str(e)}")


@router.get("/quota", response_model=BaseResponse)
async def get_quota(
    current_user: dict = Depends(get_current_user)
):
    """获取当前用户 SEO 优化按次配额，以及 AI token/cost 配额快照"""
    try:
        quota_status = get_quota_manager().get_quota_status(current_user["id"])
        usage_quota = await get_usage_tracker().check_quota(current_user["id"])

        # B-S1 三处同源：今日 / 本月 / 历史 由配额服务**一次解析**给出
        # （唯一数据源 = optimization_history），此处不再二次推算，避免两套口径。

        return BaseResponse(
            message="获取 SEO 配额成功",
            data={
                "seo_quota": quota_status,
                "usage_quota": usage_quota,
            },
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取配额失败: {str(e)}")


@router.get("/health")
async def health_check(current_user: dict = Depends(get_current_user)):
    """健康检查"""
    return {
        "status": "healthy",
        "service": "content-optimization"
    }


# =============================================================================
# 管理员端点 — 仅 admin 角色可访问
# =============================================================================

#: 合法套餐（与 pricing.json 口径一致）
VALID_PLANS = ("free", "pro", "agency", "enterprise")


class AdminUpdatePlanRequest(BaseModel):
    plan: str
    is_active: bool = True


@router.get("/admin/users", response_model=BaseResponse)
async def admin_list_users(
    limit: int = 20,
    offset: int = 0,
    current_user: dict = Depends(require_admin),
):
    """管理员：列出所有用户及其 SEO 配额状态（分页）"""
    try:
        # 限制分页范围，避免一次性拉全表
        limit = max(1, min(int(limit), 100))
        offset = max(0, int(offset))

        users = db_manager.execute_query(
            "SELECT id, username, email, is_admin, is_active, created_at "
            "FROM users ORDER BY id LIMIT ? OFFSET ?",
            [limit, offset],
        )
        total_rows = db_manager.execute_query("SELECT COUNT(*) AS cnt FROM users", [])
        total = int(total_rows[0]["cnt"]) if total_rows else 0

        # 一次性取全部配额状态，按 user_id 建索引合并
        quota_list = get_quota_manager().list_all_quota_status()
        quota_by_user = {q["user_id"]: q for q in quota_list}

        users_data = []
        for u in users:
            uid = u["id"]
            users_data.append({
                "id": uid,
                "username": u["username"],
                "email": u["email"],
                "is_admin": u["is_admin"] == "true",
                "is_active": u.get("is_active") in (True, "true", 1, "1"),
                "created_at": u["created_at"].isoformat() if u.get("created_at") else None,
                "seo_quota": quota_by_user.get(uid),
            })

        return BaseResponse(
            message="获取用户配额列表成功",
            data={"users": users_data, "total": total, "limit": limit, "offset": offset},
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取用户配额列表失败: {str(e)}")


@router.put("/admin/users/{user_id}/plan", response_model=BaseResponse)
async def admin_set_user_plan(
    user_id: int,
    request: AdminUpdatePlanRequest,
    current_user: dict = Depends(require_admin),
):
    """管理员：设置指定用户的 SEO 套餐"""
    if request.plan not in VALID_PLANS:
        raise HTTPException(
            status_code=400,
            detail=f"非法套餐：{request.plan}，可选值：{', '.join(VALID_PLANS)}",
        )
    try:
        # 校验目标用户存在
        rows = db_manager.execute_query(
            "SELECT id FROM users WHERE id = ?", [int(user_id)]
        )
        if not rows:
            raise HTTPException(status_code=404, detail="目标用户不存在")

        new_status = get_quota_manager().set_plan(
            user_id=int(user_id),
            plan=request.plan,
            is_active=request.is_active,
        )
        return BaseResponse(
            message="套餐更新成功",
            data={"user_id": int(user_id), "seo_quota": new_status},
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"套餐更新失败: {str(e)}")
