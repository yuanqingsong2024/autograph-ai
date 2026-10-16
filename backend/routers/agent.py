"""
Agent 智能助手 API 路由

提供 Agent 会话和消息接口。
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
import logging
import time

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/agent", tags=["Agent 智能助手"])


# =============================================================================
# 依赖项
# =============================================================================

try:
    from backend.middleware.auth_middleware import get_current_user
except ImportError:
    from middleware.auth_middleware import get_current_user

try:
    from backend.middleware.quota_middleware import require_quota, QuotaInfo
    from backend.services.quota_engine import QuotaFeature
except ImportError:
    QuotaFeature = None
    QuotaInfo = None

    async def require_quota(feature):
        async def inner():
            return QuotaInfo(remaining=999, limit=999, reset_at="2099-12-31")
        return Depends(inner)


# =============================================================================
# 请求/响应模型
# =============================================================================

class CreateSessionRequest(BaseModel):
    """创建会话请求"""
    title: str = Field("新会话", description="会话标题")
    route_context: Optional[Dict[str, Any]] = Field(None, description="路由上下文")


class SessionResponse(BaseModel):
    """会话响应"""
    id: str
    user_id: int
    organization_id: Optional[int] = None
    title: str
    scope: str
    status: str
    route_context: Dict[str, Any] = {}
    message_count: int
    last_message_at: Optional[str] = None
    created_at: str
    updated_at: str


class SendMessageRequest(BaseModel):
    """发送消息请求"""
    content: str = Field(..., description="用户消息", min_length=1, max_length=2000)
    route_path: Optional[str] = Field(None, description="当前路由路径")
    route_name: Optional[str] = Field(None, description="当前路由名称")
    route_query: Optional[Dict[str, str]] = Field(None, description="当前路由查询参数")
    property_url: Optional[str] = Field(None, description="GSC 属性 URL")
    timezone: str = Field("Asia/Shanghai", description="用户时区")
    client_message_id: Optional[str] = Field(None, description="客户端消息 ID（幂等用）")


class MessageResponse(BaseModel):
    """消息响应"""
    id: str
    session_id: str
    user_id: int
    role: str
    content: str
    message_type: str
    intent: Optional[str] = None
    model: Optional[str] = None
    provider: Optional[str] = None
    tool_calls: List[Dict[str, Any]] = []
    attachments: List[Dict[str, Any]] = []
    suggestions: List[Dict[str, Any]] = []
    citations: List[Dict[str, Any]] = []
    prompt_tokens: Optional[int] = None
    completion_tokens: Optional[int] = None
    status: str
    error_code: Optional[str] = None
    created_at: str


class AgentMessageResponse(BaseModel):
    """Agent 消息响应"""
    success: bool
    data: Optional[Dict[str, Any]] = None
    error_code: Optional[str] = None
    error_message: Optional[str] = None


class CapabilityItem(BaseModel):
    """能力项"""
    id: str
    name: str
    description: str
    icon: str


class CapabilitiesResponse(BaseModel):
    """能力响应"""
    capabilities: List[CapabilityItem]
    tools: List[Dict[str, Any]]
    message: str


# =============================================================================
# API 端点
# =============================================================================

# AgentResponse.error_code -> HTTP 状态码（未列出的按 503 处理）
_AGENT_ERROR_STATUS = {
    "AGENT_INPUT_TOO_SHORT": 422,
    "AGENT_INPUT_TOO_LONG": 422,
    "AGENT_SESSION_NOT_FOUND": 404,
    "AGENT_UNAVAILABLE": 503,
}

@router.post("/sessions", response_model=Dict[str, Any])
async def create_session(
    request: CreateSessionRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    创建 Agent 会话

    创建一个新的 Agent 智能助手会话。
    """
    try:
        from backend.services.agent import SessionService

        session_service = SessionService()
        session = await session_service.create_session(
            user_id=current_user["id"],
            organization_id=current_user.get("organization_id"),
            title=request.title,
            route_context=request.route_context
        )

        return {
            "success": True,
            "data": session.to_dict()
        }

    except Exception as e:
        logger.error(f"创建会话失败: {e}")
        raise HTTPException(status_code=503, detail={
            "error_code": "AGENT_SESSION_CREATE_FAILED",
            "message": str(e)
        })


@router.get("/sessions", response_model=Dict[str, Any])
async def list_sessions(
    status: str = Query("active", description="会话状态过滤"),
    limit: int = Query(20, ge=1, le=100, description="返回数量"),
    offset: int = Query(0, ge=0, description="偏移量"),
    current_user: dict = Depends(get_current_user)
):
    """
    获取当前用户的会话列表

    返回用户的所有 Agent 会话（按更新时间倒序）。
    """
    try:
        from backend.services.agent import SessionService

        session_service = SessionService()
        sessions = await session_service.list_sessions(
            user_id=current_user["id"],
            status=status,
            limit=limit,
            offset=offset
        )

        return {
            "success": True,
            "data": {
                "sessions": [s.to_dict() for s in sessions],
                "total": len(sessions),
                "limit": limit,
                "offset": offset
            }
        }

    except Exception as e:
        logger.error(f"获取会话列表失败: {e}")
        raise HTTPException(status_code=503, detail={
            "error_code": "AGENT_SESSION_LIST_FAILED",
            "message": str(e)
        })


@router.get("/sessions/{session_id}", response_model=Dict[str, Any])
async def get_session(
    session_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    获取会话详情

    获取指定会话的详细信息。
    """
    try:
        from backend.services.agent import SessionService

        session_service = SessionService()
        session = await session_service.get_session(
            session_id=session_id,
            user_id=current_user["id"]
        )

        if not session:
            raise HTTPException(status_code=404, detail={
                "error_code": "AGENT_SESSION_NOT_FOUND",
                "message": "会话不存在或不属于当前用户"
            })

        return {
            "success": True,
            "data": session.to_dict()
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取会话详情失败: {e}")
        raise HTTPException(status_code=503, detail={
            "error_code": "AGENT_SESSION_GET_FAILED",
            "message": str(e)
        })


@router.get("/sessions/{session_id}/messages", response_model=Dict[str, Any])
async def list_messages(
    session_id: str,
    limit: int = Query(50, ge=1, le=100, description="返回数量"),
    offset: int = Query(0, ge=0, description="偏移量"),
    current_user: dict = Depends(get_current_user)
):
    """
    获取会话消息列表

    按时间顺序返回会话中的所有消息。
    """
    try:
        from backend.services.agent import SessionService

        session_service = SessionService()

        # 校验会话归属
        session = await session_service.get_session(session_id, current_user["id"])
        if not session:
            raise HTTPException(status_code=404, detail={
                "error_code": "AGENT_SESSION_NOT_FOUND",
                "message": "会话不存在或不属于当前用户"
            })

        messages = await session_service.list_messages(
            session_id=session_id,
            user_id=current_user["id"],
            limit=limit,
            offset=offset
        )

        return {
            "success": True,
            "data": {
                "messages": [m.to_dict() for m in messages],
                "total": len(messages),
                "limit": limit,
                "offset": offset
            }
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取消息列表失败: {e}")
        raise HTTPException(status_code=503, detail={
            "error_code": "AGENT_MESSAGE_LIST_FAILED",
            "message": str(e)
        })


@router.post("/sessions/{session_id}/messages", response_model=Dict[str, Any])
async def send_message(
    session_id: str,
    request: SendMessageRequest,
    current_user: dict = Depends(get_current_user),
    quota: QuotaInfo = Depends(require_quota(QuotaFeature.AGENT_CHAT if QuotaFeature else "agent_chat"))
):
    """
    发送消息并获取 Agent 回复

    处理用户消息，执行意图路由和工具调用，返回 Agent 回复。
    """
    try:
        from backend.services.agent import AgentRuntime, AgentRequest

        runtime = AgentRuntime()

        agent_request = AgentRequest(
            user_id=current_user["id"],
            organization_id=current_user.get("organization_id"),
            session_id=session_id,
            content=request.content,
            route_path=request.route_path,
            route_name=request.route_name,
            route_query=request.route_query,
            property_url=request.property_url,
            timezone=request.timezone,
            client_message_id=request.client_message_id
        )

        response = await runtime.run(agent_request)

        if not response.success:
            # QA-1016 BUG-002: 失败不能再以 HTTP 200 返回
            raise HTTPException(
                status_code=_AGENT_ERROR_STATUS.get(response.error_code, 503),
                detail={
                    "error_code": response.error_code or "AGENT_UNAVAILABLE",
                    "message": response.error_message,
                },
            )

        return {
            "success": True,
            "data": {
                "sessionId": response.session_id,
                "userMessage": response.user_message,
                "assistantMessage": response.assistant_message,
                "route": response.route,
                "quota": {
                    "feature": QuotaFeature.AGENT_CHAT if QuotaFeature else "agent_chat",
                    "mode": quota.mode,
                    "consumed": quota.consumed,
                }
            }
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"发送消息失败: {e}")
        raise HTTPException(status_code=503, detail={
            "error_code": "AGENT_UNAVAILABLE",
            "message": str(e)
        })


@router.get("/capabilities", response_model=Dict[str, Any])
async def get_capabilities(
    current_user: dict = Depends(get_current_user)
):
    """
    获取 Agent 能力列表

    返回 Agent 支持的功能和工具列表。
    """
    try:
        from backend.services.agent import get_tool_registry

        registry = get_tool_registry()
        tools = registry.get_tools_for_llm()

        # 能力定义
        capabilities = [
            {"id": "product.navigate", "name": "产品导航", "description": "快速打开产品的各个功能页面", "icon": "compass"},
            {"id": "seo.query", "name": "SEO 数据查询", "description": "查询 Google Search Console 数据，了解网站流量和排名", "icon": "chart-line"},
            {"id": "seo.quick_win", "name": "Quick-Win 优化建议", "description": "获取快速优化的机会建议", "icon": "lightning"},
            {"id": "geo.audit", "name": "GEO 审核报告", "description": "查看品牌在 AI 搜索中的表现评分", "icon": "badge-check"},
            {"id": "content.create_preview", "name": "内容创作预览", "description": "AI 生成内容草稿预览（不保存）", "icon": "file-text"},
        ]

        return {
            "success": True,
            "data": {
                "capabilities": capabilities,
                "tools": tools,
                "message": f"我可以帮助您完成 {len(capabilities)} 种任务，包括导航、SEO/GEO 数据查询、内容创作等。"
            }
        }

    except Exception as e:
        logger.error(f"获取能力列表失败: {e}")
        raise HTTPException(status_code=503, detail={
            "error_code": "AGENT_CAPABILITIES_FAILED",
            "message": str(e)
        })


@router.delete("/sessions/{session_id}", response_model=Dict[str, Any])
async def delete_session(
    session_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    删除会话（软删除）

    将会话标记为已删除，不会物理删除数据。
    """
    try:
        from backend.services.agent import SessionService

        session_service = SessionService()
        success = await session_service.delete_session(
            session_id=session_id,
            user_id=current_user["id"]
        )

        if not success:
            raise HTTPException(status_code=404, detail={
                "error_code": "AGENT_SESSION_NOT_FOUND",
                "message": "会话不存在或不属于当前用户"
            })

        return {
            "success": True,
            "data": {"deleted": True}
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除会话失败: {e}")
        raise HTTPException(status_code=503, detail={
            "error_code": "AGENT_SESSION_DELETE_FAILED",
            "message": str(e)
        })


# =============================================================================
# P1: 二次确认 API
# =============================================================================

class ConfirmationRequest(BaseModel):
    """确认请求"""
    confirmation_id: str = Field(..., description="确认 token ID")
    action: str = Field(..., description="动作: confirm | cancel")
    idempotency_key: Optional[str] = Field(None, description="幂等键（用于 confirm）")
    tool_input: Optional[Dict[str, Any]] = Field(None, description="工具输入（confirm 时必填，必须与原 input 一致）")


@router.post("/sessions/{session_id}/confirmations", response_model=Dict[str, Any])
async def handle_confirmation(
    session_id: str,
    request: ConfirmationRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    提交二次确认

    - action=confirm: 原子检查并标记 used，执行工具，记录审计
    - action=cancel: 标记 cancelled，无任何副作用
    """
    try:
        from backend.services.agent.confirmation_service import get_confirmation_service
        from backend.services.agent.tool_registry import get_tool_registry
        from backend.services.agent.idempotency import get_idempotency_cache

        confirmation_service = get_confirmation_service()

        if request.action == "cancel":
            result = confirmation_service.cancel(
                confirmation_id=request.confirmation_id,
                user_id=current_user["id"],
            )
            if not result["ok"]:
                raise HTTPException(status_code=409, detail={
                    "error_code": result["error_code"],
                    "message": result["message"]
                })
            return {
                "success": True,
                "data": {"cancelled": True, "confirmation_id": request.confirmation_id}
            }

        if request.action == "confirm":
            if not request.tool_input:
                raise HTTPException(status_code=400, detail={
                    "error_code": "MISSING_TOOL_INPUT",
                    "message": "confirm 操作必须提供 tool_input"
                })

            # 先获取 confirmation 信息（用于幂等校验）
            confirmation_info = confirmation_service.get_confirmation(
                confirmation_id=request.confirmation_id,
                user_id=current_user["id"],
            )
            if not confirmation_info:
                raise HTTPException(status_code=404, detail={
                    "error_code": "AGENT_CONFIRMATION_NOT_FOUND",
                    "message": "确认项不存在或不属于当前用户"
                })

            # 幂等键检查（必须匹配 confirmation_id / user_id / tool_id 才能复用）
            if request.idempotency_key:
                cache = get_idempotency_cache()
                hash_value = cache.hash_key(
                    current_user["id"],
                    confirmation_info.tool_id,
                    request.idempotency_key,
                )
                cached = cache.get(
                    hash_value,
                    user_id=current_user["id"],
                    tool_id=confirmation_info.tool_id,
                    confirmation_id=request.confirmation_id,
                )
                if cached:
                    return {
                        "success": True,
                        "data": {
                            "idempotent_replay": True,
                            "result": cached["result"]
                        }
                    }

            # 原子确认（传递 idempotency_key 触发跨键校验）
            confirm_result = confirmation_service.confirm_and_execute(
                confirmation_id=request.confirmation_id,
                user_id=current_user["id"],
                tool_input=request.tool_input,
                idempotency_key=request.idempotency_key,
            )
            if not confirm_result["ok"]:
                raise HTTPException(status_code=409, detail={
                    "error_code": confirm_result["error_code"],
                    "message": confirm_result["message"]
                })

            # 执行工具
            confirmation = confirm_result["confirmation"]
            tool_id = confirmation["tool_id"]
            tool_input = confirmation["tool_input"]

            registry = get_tool_registry()
            tool_spec = registry.get_tool(tool_id)
            handler = registry.get_handler(tool_id)

            if not tool_spec or not handler:
                raise HTTPException(status_code=500, detail={
                    "error_code": "TOOL_NOT_FOUND",
                    "message": f"工具 {tool_id} 未注册"
                })

            from backend.services.agent.tool_registry import AgentToolContext
            context = AgentToolContext(
                user_id=current_user["id"],
                organization_id=current_user.get("organization_id"),
                session_id=session_id,
                request_id=request.confirmation_id,
                confirmed=True,
            )

            # 执行
            start = time.time()
            tool_result = await handler(tool_spec, context, tool_input)
            latency_ms = int((time.time() - start) * 1000)

            # 记录执行结果（架构 4.5：成功→used，失败→failed）
            result_ref = None
            result_message_id = None
            error_code = None
            error_message = None
            result_summary = None

            if tool_result.success and tool_result.data:
                result_ref = str(
                    tool_result.data.get("draft_id")
                    or tool_result.data.get("track_id")
                    or tool_result.data.get("brand_id")
                    or ""
                )
                result_summary = (
                    f"工具 {tool_id} 成功："
                    f"draft_id={result_ref}, "
                    f"message_id={result_message_id}"
                )

            if not tool_result.success:
                error_code = tool_result.error_code or "AGENT_ACTION_FAILED"
                error_message = tool_result.error

            # 状态机推进
            if tool_result.success:
                confirmation_service.mark_used(
                    confirmation_id=request.confirmation_id,
                    user_id=current_user["id"],
                    result_ref=result_ref,
                    result_message_id=result_message_id,
                )
            else:
                confirmation_service.mark_failed(
                    confirmation_id=request.confirmation_id,
                    user_id=current_user["id"],
                    error_code=error_code,
                )

            # 审计
            confirmation_service.record_audit(
                confirmation_id=request.confirmation_id,
                user_id=current_user["id"],
                action="success" if tool_result.success else "fail",
                success=tool_result.success,
                result_ref=result_ref,
                error_code=error_code,
                latency_ms=latency_ms,
                result_summary=result_summary,
            )

            # 幂等缓存（记录 user_id / tool_id / confirmation_id 用于跨键校验）
            if request.idempotency_key:
                cache = get_idempotency_cache()
                hash_value = cache.hash_key(
                    current_user["id"],
                    tool_id,
                    request.idempotency_key,
                )
                cache.set(
                    hash_value,
                    result={
                        "success": tool_result.success,
                        "data": tool_result.data,
                        "error": tool_result.error,
                    },
                    status="success" if tool_result.success else "failed",
                    user_id=current_user["id"],
                    tool_id=tool_id,
                    confirmation_id=request.confirmation_id,
                )

            return {
                "success": True,
                "data": {
                    "confirmation_id": request.confirmation_id,
                    "tool_id": tool_id,
                    "execution": {
                        "success": tool_result.success,
                        "data": tool_result.data,
                        "error": tool_result.error,
                        "error_code": tool_result.error_code,
                        "latency_ms": latency_ms,
                    }
                }
            }

        raise HTTPException(status_code=400, detail={
            "error_code": "INVALID_ACTION",
            "message": f"未知动作: {request.action}"
        })

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"处理确认请求失败: {e}")
        raise HTTPException(status_code=503, detail={
            "error_code": "AGENT_CONFIRMATION_ERROR",
            "message": str(e)
        })


@router.get("/sessions/{session_id}/confirmations/pending", response_model=Dict[str, Any])
async def list_pending_confirmations(
    session_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    拉取会话未决确认项

    前端用于状态恢复。
    """
    try:
        from backend.services.agent.confirmation_service import get_confirmation_service

        service = get_confirmation_service()
        pending = service.list_pending(
            user_id=current_user["id"],
            session_id=session_id,
        )

        return {
            "success": True,
            "data": {
                "pending_confirmations": [c.to_dict() for c in pending],
                "count": len(pending),
            }
        }

    except Exception as e:
        logger.error(f"获取未决确认项失败: {e}")
        raise HTTPException(status_code=503, detail={
            "error_code": "AGENT_PENDING_LIST_FAILED",
            "message": str(e)
        })
