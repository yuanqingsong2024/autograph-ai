"""
SEO AI 聊天 API 路由

提供对话式 SEO 数据分析接口。
"""
import logging

from fastapi import APIRouter, Depends, Query, Body, HTTPException
from pydantic import BaseModel, Field

try:
    from backend.middleware.auth_middleware import get_current_user
    from backend.core.database import get_db
except ImportError:
    from middleware.auth_middleware import get_current_user
    from core.database import get_db

try:
    from backend.services.seo_chatbot import SEOChatbot, message_to_dict
except ImportError:
    from backend.services.seo_chatbot import SEOChatbot, message_to_dict

logger = logging.getLogger(__name__)

# F6: 配额闸
from backend.middleware.quota_middleware import require_quota, QuotaInfo
from backend.services.quota_engine import QuotaFeature

router = APIRouter(prefix="/api/v1/chat", tags=["SEO 聊天"])


# =============================================================================
# 请求/响应模型
# =============================================================================

class ChatRequest(BaseModel):
    """聊天请求"""
    message: str = Field(..., description="用户消息")
    property_url: str = Field("", description="GSC 属性 URL（可选）")
    conversation_id: str = Field("", description="会话 ID（可选，用于多轮上下文）")


class ChatResponse(BaseModel):
    """聊天响应"""
    id: str
    role: str
    content: str
    attachments: list = []
    created_at: str


# =============================================================================
# API 端点
# =============================================================================

@router.post("/message", response_model=dict)
async def send_message(
    request: ChatRequest,
    current_user: dict = Depends(get_current_user),
    db=Depends(get_db),
    # F6: 配额闸
    quota: QuotaInfo = Depends(require_quota(QuotaFeature.GEO_CHAT)),
):
    """
    发送消息并获取 AI 回复（C-S2 修复：消息先落库再发送）

    关键行为：
    - 用户消息**先落库**（发之前），保证发送失败也不丢已发消息；
    - 发送失败时**保留**用户消息，并返回可读的失败原因（不是 dict/[object Object]）；
    - 成功时落 AI 回复，前端刷新后消息仍可读回。
    """
    from backend.services.geo_chat_persistence import (
        persist_assistant_reply,
        persist_user_failure,
        persist_user_message,
    )

    user_id = int(current_user.get("id") or 0)
    chatbot = SEOChatbot()
    conversation_id = request.conversation_id or ""

    # ① 消息落库后再发（发之前持久化用户消息，杜绝丢消息）
    session, user_msg = persist_user_message(
        db,
        user_id=user_id,
        message=request.message,
        conversation_id=conversation_id,
    )

    # ② 生成回复；失败走保留分支，不清库、不丢用户消息
    try:
        response = chatbot.chat(
            message=request.message,
            property_url=request.property_url or "",
        )
    except Exception as e:
        logger.warning("GEO 对话发送失败（已保留用户消息）: %s", e, exc_info=True)
        failed = persist_user_failure(
            db,
            session=session,
            user_msg=user_msg,
            error_message=str(e) or "服务暂不可用",
            error_code="CHAT_SEND_FAILED",
        )
        return {
            "success": False,
            "error": "发送失败：服务暂不可用，已保留你的消息",
            "data": failed,
            "conversation_id": session.id,
        }

    # ③ 成功：落 AI 回复（chatbot.chat 返回 ChatMessage dataclass，用属性访问）
    data = persist_assistant_reply(
        db,
        session=session,
        user_msg=user_msg,
        reply_content=response.content,
        reply_attachments=response.attachments,
        reply_id=response.id,
    )
    data["conversation_id"] = session.id
    return {
        "success": True,
        "data": data,
    }


@router.post("/batch", response_model=dict)
async def batch_chat(
    messages: list[ChatRequest] = Body(..., description="批量消息"),
    current_user: dict = Depends(get_current_user)
):
    """
    批量发送消息

    返回多个回复。
    """
    try:
        chatbot = SEOChatbot()
        responses = []

        for msg in messages:
            response = chatbot.chat(
                message=msg.message,
                property_url=msg.property_url
            )
            responses.append(message_to_dict(response))

        return {
            "success": True,
            "data": {
                "messages": responses,
                "count": len(responses)
            }
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


@router.get("/examples", response_model=dict)
async def get_example_questions(current_user: dict = Depends(get_current_user)):
    """
    获取示例问题

    返回可用的示例问题，帮助用户了解机器人能力。
    """
    examples = {
        "data_query": [
            "本周点击量是多少？",
            "上月展示量相比本月有什么变化？",
            "哪些关键词带来了最多流量？",
        ],
        "trend_analysis": [
            "为什么本周流量下降了？",
            "最近一个月的流量趋势如何？",
            "和上周相比表现如何？",
        ],
        "optimization": [
            "有什么优化建议？",
            "哪些关键词有机会快速提升排名？",
            "如何提升某个关键词的排名？",
        ],
        "reporting": [
            "生成本周报告",
            "生成上月的 SEO 总结",
            "本周表现如何？",
        ]
    }

    return {
        "success": True,
        "data": examples
    }


@router.get("/capabilities", response_model=dict)
async def get_capabilities(current_user: dict = Depends(get_current_user)):
    """
    获取机器人能力

    返回支持的查询类型和功能。
    """
    capabilities = {
        "data_query": {
            "name": "数据查询",
            "description": "查询流量、点击、展示量等数据",
            "examples": [
                "本周流量是多少？",
                "CTR 是多少？",
            ]
        },
        "trend_analysis": {
            "name": "趋势分析",
            "description": "分析流量变化和原因",
            "examples": [
                "为什么流量下降了？",
                "分析本周趋势",
            ]
        },
        "optimization": {
            "name": "优化建议",
            "description": "识别 Quick-Win 机会和优化方向",
            "examples": [
                "有什么优化建议？",
                "哪些关键词有机会？",
            ]
        },
        "reporting": {
            "name": "报告生成",
            "description": "生成周报、月报等",
            "examples": [
                "生成本周报告",
                "生成上月总结",
            ]
        }
    }

    return {
        "success": True,
        "data": capabilities
    }
