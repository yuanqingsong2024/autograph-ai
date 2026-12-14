"""
SessionService - 会话和消息仓储

处理 Agent 会话的 CRUD 操作。
"""
from __future__ import annotations

from backend.core import compat_db
from backend.core.json_list import parse_json_list
import json
import logging
import uuid
from datetime import datetime
from typing import Dict, List, Optional, Any, AsyncIterator
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class ChatSessionData:
    """会话数据"""
    id: str
    user_id: int
    organization_id: Optional[int] = None
    title: str = "新会话"
    scope: str = "global_agent"
    status: str = "active"
    route_context: Dict[str, Any] = None
    message_count: int = 0
    last_message_at: Optional[datetime] = None
    created_at: datetime = None
    updated_at: datetime = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "organization_id": self.organization_id,
            "title": self.title,
            "scope": self.scope,
            "status": self.status,
            "route_context": self.route_context or {},
            "message_count": self.message_count,
            "last_message_at": self.last_message_at.isoformat() if self.last_message_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


@dataclass
class ChatMessageData:
    """消息数据"""
    id: str
    session_id: str
    user_id: int
    role: str  # user, assistant, system, tool
    content: str
    message_type: str = "text"
    intent: Optional[str] = None
    model: Optional[str] = None
    provider: Optional[str] = None
    tool_calls: List[Dict[str, Any]] = None
    attachments: List[Dict[str, Any]] = None
    suggestions: List[Dict[str, Any]] = None
    citations: List[Dict[str, Any]] = None
    prompt_tokens: Optional[int] = None
    completion_tokens: Optional[int] = None
    status: str = "completed"
    error_code: Optional[str] = None
    created_at: datetime = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "session_id": self.session_id,
            "user_id": self.user_id,
            "role": self.role,
            "content": self.content,
            "message_type": self.message_type,
            "intent": self.intent,
            "model": self.model,
            "provider": self.provider,
            "tool_calls": self.tool_calls or [],
            "attachments": self.attachments or [],
            "suggestions": self.suggestions or [],
            "citations": self.citations or [],
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "status": self.status,
            "error_code": self.error_code,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class SessionService:
    """会话服务"""

    def __init__(self, db_path: str | None = None):
        # QA R4 BUG-024: SQLite 时为文件路径；PostgreSQL 时为 None（走应用引擎）
        self.db_path = compat_db.resolve_db_path(db_path)

    def _get_connection(self):
        """获取数据库连接（应用配置的 SQLAlchemy 引擎，兼容 sqlite3 用法）"""
        return compat_db.connect(self.db_path)

    async def create_session(
        self,
        user_id: int,
        organization_id: Optional[int] = None,
        title: str = "新会话",
        route_context: Optional[Dict[str, Any]] = None
    ) -> ChatSessionData:
        """
        创建新会话

        Args:
            user_id: 用户 ID
            organization_id: 组织 ID
            title: 会话标题
            route_context: 路由上下文

        Returns:
            创建的会话数据
        """
        session_id = str(uuid.uuid4())
        now = datetime.now()
        route_context = route_context or {}

        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("""
                INSERT INTO chat_sessions (
                    id, user_id, organization_id, title, scope, status,
                    route_context, message_count, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                session_id,
                user_id,
                organization_id,
                title,
                "global_agent",
                "active",
                json.dumps(route_context),
                0,
                now,
                now
            ))
            conn.commit()

            return ChatSessionData(
                id=session_id,
                user_id=user_id,
                organization_id=organization_id,
                title=title,
                scope="global_agent",
                status="active",
                route_context=route_context,
                message_count=0,
                created_at=now,
                updated_at=now
            )

        finally:
            conn.close()

    async def get_session(self, session_id: str, user_id: int) -> Optional[ChatSessionData]:
        """
        获取会话

        Args:
            session_id: 会话 ID
            user_id: 用户 ID（用于校验归属）

        Returns:
            会话数据或 None
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("""
                SELECT id, user_id, organization_id, title, scope, status,
                       route_context, message_count, last_message_at, created_at, updated_at
                FROM chat_sessions
                WHERE id = ? AND user_id = ? AND status != 'deleted'
            """, (session_id, user_id))

            row = cursor.fetchone()
            if not row:
                return None

            return ChatSessionData(
                id=row[0],
                user_id=row[1],
                organization_id=row[2],
                title=row[3],
                scope=row[4],
                status=row[5],
                route_context=json.loads(row[6] or "{}"),
                message_count=row[7],
                last_message_at=datetime.fromisoformat(row[8]) if row[8] else None,
                created_at=datetime.fromisoformat(row[9]) if row[9] else None,
                updated_at=datetime.fromisoformat(row[10]) if row[10] else None,
            )

        finally:
            conn.close()

    async def list_sessions(
        self,
        user_id: int,
        status: str = "active",
        limit: int = 20,
        offset: int = 0
    ) -> List[ChatSessionData]:
        """
        列出用户的会话

        Args:
            user_id: 用户 ID
            status: 会话状态过滤
            limit: 返回数量限制
            offset: 偏移量

        Returns:
            会话列表
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("""
                SELECT id, user_id, organization_id, title, scope, status,
                       route_context, message_count, last_message_at, created_at, updated_at
                FROM chat_sessions
                WHERE user_id = ? AND status = ?
                ORDER BY updated_at DESC
                LIMIT ? OFFSET ?
            """, (user_id, status, limit, offset))

            rows = cursor.fetchall()
            return [
                ChatSessionData(
                    id=row[0],
                    user_id=row[1],
                    organization_id=row[2],
                    title=row[3],
                    scope=row[4],
                    status=row[5],
                    route_context=json.loads(row[6] or "{}"),
                    message_count=row[7],
                    last_message_at=datetime.fromisoformat(row[8]) if row[8] else None,
                    created_at=datetime.fromisoformat(row[9]) if row[9] else None,
                    updated_at=datetime.fromisoformat(row[10]) if row[10] else None,
                )
                for row in rows
            ]

        finally:
            conn.close()

    async def create_message(
        self,
        session_id: str,
        user_id: int,
        role: str,
        content: str,
        message_type: str = "text",
        intent: Optional[str] = None,
        model: Optional[str] = None,
        provider: Optional[str] = None,
        tool_calls: Optional[List[Dict[str, Any]]] = None,
        attachments: Optional[List[Dict[str, Any]]] = None,
        suggestions: Optional[List[Dict[str, Any]]] = None,
        citations: Optional[List[Dict[str, Any]]] = None,
        prompt_tokens: Optional[int] = None,
        completion_tokens: Optional[int] = None,
        status: str = "completed",
        error_code: Optional[str] = None
    ) -> ChatMessageData:
        """
        创建消息

        Args:
            session_id: 会话 ID
            user_id: 用户 ID
            role: 角色
            content: 内容
            ... 其他可选参数

        Returns:
            创建的消息数据
        """
        message_id = str(uuid.uuid4())
        now = datetime.now()
        tool_calls = tool_calls or []
        attachments = attachments or []
        suggestions = suggestions or []
        citations = citations or []

        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("""
                INSERT INTO chat_messages (
                    id, session_id, user_id, role, content, message_type,
                    intent, model, provider, tool_calls, attachments, suggestions,
                    citations, prompt_tokens, completion_tokens, status, error_code, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                message_id,
                session_id,
                user_id,
                role,
                content,
                message_type,
                intent,
                model,
                provider,
                json.dumps(tool_calls),
                json.dumps(attachments),
                json.dumps(suggestions),
                json.dumps(citations),
                prompt_tokens,
                completion_tokens,
                status,
                error_code,
                now
            ))

            # 更新会话统计
            cursor.execute("""
                UPDATE chat_sessions
                SET message_count = message_count + 1,
                    last_message_at = ?,
                    updated_at = ?
                WHERE id = ?
            """, (now, now, session_id))

            conn.commit()

            return ChatMessageData(
                id=message_id,
                session_id=session_id,
                user_id=user_id,
                role=role,
                content=content,
                message_type=message_type,
                intent=intent,
                model=model,
                provider=provider,
                tool_calls=tool_calls,
                attachments=attachments,
                suggestions=suggestions,
                citations=citations,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                status=status,
                error_code=error_code,
                created_at=now
            )

        finally:
            conn.close()

    async def list_messages(
        self,
        session_id: str,
        user_id: int,
        limit: int = 50,
        offset: int = 0
    ) -> List[ChatMessageData]:
        """
        列出会话消息

        Args:
            session_id: 会话 ID
            user_id: 用户 ID（用于校验归属）
            limit: 返回数量限制
            offset: 偏移量

        Returns:
            消息列表
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("""
                SELECT id, session_id, user_id, role, content, message_type,
                       intent, model, provider, tool_calls, attachments, suggestions,
                       citations, prompt_tokens, completion_tokens, status, error_code, created_at
                FROM chat_messages
                WHERE session_id = ? AND user_id = ?
                ORDER BY created_at ASC
                LIMIT ? OFFSET ?
            """, (session_id, user_id, limit, offset))

            rows = cursor.fetchall()
            return [
                ChatMessageData(
                    id=row[0],
                    session_id=row[1],
                    user_id=row[2],
                    role=row[3],
                    content=row[4],
                    message_type=row[5],
                    intent=row[6],
                    model=row[7],
                    provider=row[8],
                    tool_calls=parse_json_list(row[9]),
                    attachments=parse_json_list(row[10]),
                    suggestions=parse_json_list(row[11]),
                    citations=parse_json_list(row[12]),
                    prompt_tokens=row[13],
                    completion_tokens=row[14],
                    status=row[15],
                    error_code=row[16],
                    created_at=datetime.fromisoformat(row[17]) if row[17] else None,
                )
                for row in rows
            ]

        finally:
            conn.close()

    async def delete_session(self, session_id: str, user_id: int) -> bool:
        """
        删除会话（软删除）

        Args:
            session_id: 会话 ID
            user_id: 用户 ID（用于校验归属）

        Returns:
            是否成功
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("""
                UPDATE chat_sessions
                SET status = 'deleted', updated_at = ?
                WHERE id = ? AND user_id = ? AND status != 'deleted'
            """, (datetime.now(), session_id, user_id))

            conn.commit()
            return cursor.rowcount > 0

        finally:
            conn.close()
