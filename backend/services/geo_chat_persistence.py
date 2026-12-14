"""GEO 对话消息持久化（C-S2 后端侧）。

**根因背景**：`/api/v1/chat/message` 此前完全走内存（SEOChatbot.chat 返回内存对象），
从不写 `chat_messages` 表 ⇒ 前端刷新后消息全丢；且发送异常直接 503，
用户已输入的消息既不落库、错误详情是 dict（前端 `String(err)` ⇒ `[object Object]`）。

修复原则（卡体要求「消息落库后再发，发失败保留用户消息并给出可读失败原因」）：
1. **先落用户消息**（`role=user`，status=pending）→ 提交，保证不丢；
2. 再生成 AI 回复；
3. 成功 → 落 `role=assistant` 消息（status=completed），并把用户消息置 completed；
4. 失败 → 用户消息**保留**，置 status=failed + error_code，并把可读失败原因
   作为一条 `role=assistant` 的 error 消息落库返回，前端能直接渲染文字。
"""

from __future__ import annotations

import json
import logging
import uuid
from datetime import datetime, timezone
from typing import Any

from backend.core.json_list import parse_json_list
from backend.models.db_models import ChatMessage, ChatSession

logger = logging.getLogger(__name__)


def _ensure_session(db, user_id: int, conversation_id: str) -> ChatSession:
    """拿到或新建会话。conversation_id 为空时新建会话并返回其 id。"""
    if conversation_id:
        session = (
            db.query(ChatSession)
            .filter(ChatSession.id == conversation_id, ChatSession.user_id == user_id)
            .first()
        )
        if session is not None:
            return session
    new_id = str(uuid.uuid4())
    session = ChatSession(
        id=new_id,
        user_id=user_id,
        title="GEO 对话",
        scope="global_agent",
        status="active",
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    db.add(session)
    db.commit()
    return session


def _save_message(
    db,
    *,
    session_id: str,
    user_id: int,
    role: str,
    content: str,
    status: str = "completed",
    message_type: str = "text",
    error_code: str | None = None,
    attachments: list | None = None,
) -> ChatMessage:
    """落一条消息并提交（立即持久化，不依赖后续逻辑的事务边界）。"""
    msg = ChatMessage(
        id=str(uuid.uuid4()),
        session_id=session_id,
        user_id=user_id,
        role=role,
        content=content,
        message_type=message_type,
        status=status,
        error_code=error_code,
        attachments=json.dumps(attachments or [], ensure_ascii=False),
        created_at=datetime.now(timezone.utc),
    )
    db.add(msg)
    db.commit()
    db.refresh(msg)
    # 同步会话冗余计数与最后消息时间
    db.query(ChatSession).filter(ChatSession.id == session_id).update(
        {
            "message_count": ChatSession.message_count + 1,
            "last_message_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc),
        },
        synchronize_session=False,
    )
    db.commit()
    return msg


def _msg_to_dict(msg: ChatMessage) -> dict[str, Any]:
    """消息 → 响应 dict。

    ⚠️ FIX-R2：`attachments` 等列在 DB 里是 **JSON 字符串**（写入侧 json.dumps），
    原样返回会让前端 `(t.attachments || []).find(...)` 对字符串调 `.find()` ⇒
    `TypeError: ... .find is not a function` ⇒ 每条回复都「消息显示异常」。
    这里统一走 `parse_json_list` 解析成数组（容错：空串/非法 JSON ⇒ []）。

    同源列 `tool_calls` / `suggestions` / `citations` 同为 JSON 字符串列，
    属同一类缺陷，一并解析（前端对这些字段同样按数组消费）。
    """
    return {
        "id": msg.id,
        "role": msg.role,
        "content": msg.content,
        "status": msg.status,
        "error_code": msg.error_code,
        "attachments": parse_json_list(msg.attachments),
        "tool_calls": parse_json_list(msg.tool_calls),
        "suggestions": parse_json_list(msg.suggestions),
        "citations": parse_json_list(msg.citations),
        "createdAt": msg.created_at.isoformat() if msg.created_at else None,
    }


def persist_user_message(
    db, *, user_id: int, message: str, conversation_id: str
) -> tuple[ChatSession, ChatMessage]:
    """先落用户消息（发之前），返回 (会话, 用户消息)。"""
    session = _ensure_session(db, user_id, conversation_id)
    user_msg = _save_message(
        db,
        session_id=session.id,
        user_id=user_id,
        role="user",
        content=message,
        status="pending",
    )
    return session, user_msg


def persist_assistant_reply(
    db,
    *,
    session: ChatSession,
    user_msg: ChatMessage,
    reply_content: str,
    reply_attachments: list | None = None,
    reply_id: str | None = None,
) -> dict[str, Any]:
    """落 AI 回复并标记用户消息完成，返回 assistant 消息 dict。"""
    assistant_msg = _save_message(
        db,
        session_id=session.id,
        user_id=user_msg.user_id,
        role="assistant",
        content=reply_content,
        status="completed",
        attachments=reply_attachments or [],
    )
    # 用户消息置为已完成（已成功发送并被回答）
    user_msg.status = "completed"
    db.commit()
    return _msg_to_dict(assistant_msg)


def persist_user_failure(
    db,
    *,
    session: ChatSession,
    user_msg: ChatMessage,
    error_message: str,
    error_code: str = "CHAT_SEND_FAILED",
) -> dict[str, Any]:
    """发送失败：保留用户消息（置 failed）并落一条可读的错误回复。

    返回给前端的 assistant 消息 dict（content 为可读失败原因），
    前端直接渲染，不会出现 [object Object]。
    """
    # 用户消息保留，不删除，只标记失败原因
    user_msg.status = "failed"
    user_msg.error_code = error_code[:64]
    db.commit()

    readable = f"消息已保存但发送失败：{error_message}"
    assistant_msg = _save_message(
        db,
        session_id=session.id,
        user_id=user_msg.user_id,
        role="assistant",
        content=readable,
        status="failed",
        message_type="error",
        error_code=error_code,
    )
    return _msg_to_dict(assistant_msg)
