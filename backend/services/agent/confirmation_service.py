"""
ConfirmationService - 二次确认管理服务

负责：
- 创建确认 token
- 校验 token（一次性、归属、过期、input_hash 一致）
- 状态机转换（pending → used / cancelled / expired）
- 审计日志记录
"""
from __future__ import annotations

from backend.core.db_path import get_sqlite_db_path
import hashlib
import json
import logging
import sqlite3
import time
import uuid
from datetime import datetime, timedelta
from typing import Dict, Optional, Any, List
from dataclasses import dataclass

from .feature_flags import FeatureFlag
from .error_codes import AgentErrorCode, get_http_status, get_default_message
from .idempotency import get_idempotency_cache, IdempotencyCache

logger = logging.getLogger(__name__)


# 状态枚举
class ConfirmationStatus:
    PENDING = "pending"
    EXECUTING = "executing"
    USED = "used"
    CANCELLED = "cancelled"
    EXPIRED = "expired"
    FAILED = "failed"


# 审计动作
class AuditAction:
    REQUEST = "request"  # 写动作识别
    CONFIRM = "confirm"  # 用户确认
    EXECUTE = "execute"  # 工具执行
    SUCCESS = "success"  # 执行成功
    FAIL = "fail"        # 执行失败
    CANCEL = "cancel"    # 取消


class AuditStatus:
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    CANCELLED = "cancelled"
    EXPIRED = "expired"


@dataclass
class ConfirmationData:
    """确认项数据"""
    id: str
    user_id: int
    session_id: str
    message_id: Optional[str]
    tool_id: str
    tool_version: Optional[str] = None
    tool_input: Dict[str, Any] = None
    input_snapshot: Optional[Dict[str, Any]] = None
    display_summary: Optional[str] = None
    input_hash: str = ""
    risk_level: str = "low"
    status: str = "pending"
    expires_at: Optional[datetime] = None
    used_at: Optional[datetime] = None
    cancelled_at: Optional[datetime] = None
    confirmed_at: Optional[datetime] = None
    executed_at: Optional[datetime] = None
    result_message_id: Optional[str] = None
    result_ref: Optional[str] = None
    error_code: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "session_id": self.session_id,
            "message_id": self.message_id,
            "tool_id": self.tool_id,
            "tool_input": self.tool_input,
            "input_hash": self.input_hash,
            "risk_level": self.risk_level,
            "status": self.status,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "used_at": self.used_at.isoformat() if self.used_at else None,
            "cancelled_at": self.cancelled_at.isoformat() if self.cancelled_at else None,
            "result_message_id": self.result_message_id,
            "result_ref": self.result_ref,
            "error_code": self.error_code,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class ConfirmationService:
    """二次确认服务"""

    def __init__(self, db_path: str | None = None):
        self.db_path = db_path or get_sqlite_db_path()

    def _get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    @staticmethod
    def hash_input(tool_input: Dict[str, Any]) -> str:
        """计算输入参数的哈希（防参数被篡改）"""
        # 排序键以保证一致哈希
        canonical = json.dumps(tool_input, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    def create_confirmation(
        self,
        user_id: int,
        session_id: str,
        tool_id: str,
        tool_input: Dict[str, Any],
        risk_level: str,
        message_id: Optional[str] = None,
        tool_version: Optional[str] = None,
        display_summary: Optional[str] = None,
        ttl_seconds: Optional[int] = None,
    ) -> ConfirmationData:
        """
        创建确认 token

        Args:
            user_id: 用户 ID
            session_id: 会话 ID
            tool_id: 工具 ID
            tool_input: 工具输入参数
            risk_level: 风险等级
            message_id: 关联的助手消息 ID
            ttl_seconds: 有效期（秒），默认从 feature flag 读取

        Returns:
            确认项数据
        """
        if ttl_seconds is None:
            ttl_seconds = FeatureFlag.confirmation_ttl_seconds()

        confirmation_id = str(uuid.uuid4())
        now = datetime.now()
        expires_at = now + timedelta(seconds=ttl_seconds)
        input_hash = self.hash_input(tool_input)

        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("""
                INSERT INTO chat_confirmations (
                    id, user_id, session_id, message_id, tool_id, tool_input,
                    input_hash, risk_level, status, expires_at, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                confirmation_id,
                user_id,
                session_id,
                message_id,
                tool_id,
                json.dumps(tool_input),
                input_hash,
                risk_level,
                ConfirmationStatus.PENDING,
                expires_at,
                now,
                now,
            ))
            conn.commit()

            # 记录审计
            self._write_audit(
                cursor=cursor,
                user_id=user_id,
                session_id=session_id,
                confirmation_id=confirmation_id,
                tool_id=tool_id,
                action=AuditAction.REQUEST,
                input_hash=input_hash,
                status="pending",
            )
            conn.commit()

            return ConfirmationData(
                id=confirmation_id,
                user_id=user_id,
                session_id=session_id,
                message_id=message_id,
                tool_id=tool_id,
                tool_version=tool_version or "v1",
                tool_input=tool_input,
                input_snapshot=tool_input,
                display_summary=display_summary,
                input_hash=input_hash,
                risk_level=risk_level,
                status=ConfirmationStatus.PENDING,
                expires_at=expires_at,
                created_at=now,
                updated_at=now,
            )

        finally:
            conn.close()

    def get_confirmation(
        self,
        confirmation_id: str,
        user_id: int,
    ) -> Optional[ConfirmationData]:
        """
        获取确认项（带归属校验）

        Args:
            confirmation_id: 确认项 ID
            user_id: 用户 ID（用于归属校验）

        Returns:
            确认项数据或 None
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("""
                SELECT id, user_id, session_id, message_id, tool_id, tool_input,
                       input_hash, risk_level, status, expires_at, used_at,
                       cancelled_at, result_message_id, result_ref, error_code,
                       created_at, updated_at
                FROM chat_confirmations
                WHERE id = ? AND user_id = ?
            """, (confirmation_id, user_id))

            row = cursor.fetchone()
            if not row:
                return None

            # 检查是否过期
            expires_at = datetime.fromisoformat(row["expires_at"])
            if row["status"] == ConfirmationStatus.PENDING and expires_at < datetime.now():
                # 标记为过期
                self._expire_confirmation(cursor, confirmation_id, user_id)
                conn.commit()
                return ConfirmationData(
                    id=row["id"],
                    user_id=row["user_id"],
                    session_id=row["session_id"],
                    message_id=row["message_id"],
                    tool_id=row["tool_id"],
                    tool_input=json.loads(row["tool_input"] or "{}"),
                    input_hash=row["input_hash"],
                    risk_level=row["risk_level"],
                    status=ConfirmationStatus.EXPIRED,
                    expires_at=expires_at,
                    used_at=datetime.fromisoformat(row["used_at"]) if row["used_at"] else None,
                    cancelled_at=datetime.fromisoformat(row["cancelled_at"]) if row["cancelled_at"] else None,
                    result_message_id=row["result_message_id"],
                    result_ref=row["result_ref"],
                    error_code=row["error_code"],
                    created_at=datetime.fromisoformat(row["created_at"]) if row["created_at"] else None,
                    updated_at=datetime.fromisoformat(row["updated_at"]) if row["updated_at"] else None,
                )

            return ConfirmationData(
                id=row["id"],
                user_id=row["user_id"],
                session_id=row["session_id"],
                message_id=row["message_id"],
                tool_id=row["tool_id"],
                tool_input=json.loads(row["tool_input"] or "{}"),
                input_hash=row["input_hash"],
                risk_level=row["risk_level"],
                status=row["status"],
                expires_at=expires_at,
                used_at=datetime.fromisoformat(row["used_at"]) if row["used_at"] else None,
                cancelled_at=datetime.fromisoformat(row["cancelled_at"]) if row["cancelled_at"] else None,
                result_message_id=row["result_message_id"],
                result_ref=row["result_ref"],
                error_code=row["error_code"],
                created_at=datetime.fromisoformat(row["created_at"]) if row["created_at"] else None,
                updated_at=datetime.fromisoformat(row["updated_at"]) if row["updated_at"] else None,
            )

        finally:
            conn.close()

    def list_pending(
        self,
        user_id: int,
        session_id: str,
    ) -> List[ConfirmationData]:
        """
        列出会话未决确认项（用于前端状态恢复）

        Args:
            user_id: 用户 ID
            session_id: 会话 ID

        Returns:
            未决确认项列表
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            now = datetime.now()
            cursor.execute("""
                SELECT id, user_id, session_id, message_id, tool_id, tool_input,
                       input_hash, risk_level, status, expires_at, used_at,
                       cancelled_at, result_message_id, result_ref, error_code,
                       created_at, updated_at
                FROM chat_confirmations
                WHERE user_id = ? AND session_id = ?
                  AND status = ?
                  AND expires_at > ?
                ORDER BY created_at DESC
            """, (user_id, session_id, ConfirmationStatus.PENDING, now))

            rows = cursor.fetchall()
            return [
                ConfirmationData(
                    id=row["id"],
                    user_id=row["user_id"],
                    session_id=row["session_id"],
                    message_id=row["message_id"],
                    tool_id=row["tool_id"],
                    tool_input=json.loads(row["tool_input"] or "{}"),
                    input_hash=row["input_hash"],
                    risk_level=row["risk_level"],
                    status=row["status"],
                    expires_at=datetime.fromisoformat(row["expires_at"]),
                    used_at=datetime.fromisoformat(row["used_at"]) if row["used_at"] else None,
                    cancelled_at=datetime.fromisoformat(row["cancelled_at"]) if row["cancelled_at"] else None,
                    result_message_id=row["result_message_id"],
                    result_ref=row["result_ref"],
                    error_code=row["error_code"],
                    created_at=datetime.fromisoformat(row["created_at"]) if row["created_at"] else None,
                    updated_at=datetime.fromisoformat(row["updated_at"]) if row["updated_at"] else None,
                )
                for row in rows
            ]

        finally:
            conn.close()

    def confirm_and_execute(
        self,
        confirmation_id: str,
        user_id: int,
        tool_input: Dict[str, Any],
        idempotency_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        原子确认（架构 4.5）

        校验：归属、状态、过期、flag、input_hash 一致性、跨键复用
        状态变更：pending → executing
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            # 1. 查询
            cursor.execute("""
                SELECT id, user_id, session_id, tool_id, tool_input, input_hash,
                       risk_level, status, expires_at
                FROM chat_confirmations
                WHERE id = ? AND user_id = ?
            """, (confirmation_id, user_id))

            row = cursor.fetchone()
            if not row:
                return self._error_result(AgentErrorCode.CONFIRMATION_NOT_FOUND)

            # 2. 状态检查
            if row["status"] != ConfirmationStatus.PENDING:
                if row["status"] in (ConfirmationStatus.USED, ConfirmationStatus.EXECUTING):
                    return self._error_result(
                        AgentErrorCode.CONFIRMATION_CONFLICT,
                        f"确认项已被消费（当前状态: {row['status']}）"
                    )
                if row["status"] == ConfirmationStatus.EXPIRED:
                    return self._error_result(AgentErrorCode.CONFIRMATION_EXPIRED)
                if row["status"] == ConfirmationStatus.CANCELLED:
                    return self._error_result(
                        AgentErrorCode.CONFIRMATION_CONFLICT, "确认项已被取消"
                    )
                if row["status"] == ConfirmationStatus.FAILED:
                    return self._error_result(
                        AgentErrorCode.CONFIRMATION_CONFLICT,
                        "确认项已失败（需重新发起）"
                    )
                return self._error_result(
                    AgentErrorCode.CONFIRMATION_CONFLICT,
                    f"确认项状态无效: {row['status']}"
                )

            # 3. 过期检查
            expires_at = datetime.fromisoformat(row["expires_at"])
            if expires_at < datetime.now():
                self._expire_confirmation(cursor, confirmation_id, user_id)
                conn.commit()
                return self._error_result(AgentErrorCode.CONFIRMATION_EXPIRED)

            # 4. input_hash 一致性
            new_hash = self.hash_input(tool_input)
            if new_hash != row["input_hash"]:
                return self._error_result(
                    AgentErrorCode.CONFIRMATION_CONFLICT,
                    "输入参数与创建时不一致"
                )

            # 5. 跨键校验（架构 5.1）
            if idempotency_key:
                cache = get_idempotency_cache()
                hash_value = IdempotencyCache.hash_key(
                    user_id=user_id, tool_id=row["tool_id"],
                    idempotency_key=idempotency_key,
                )

                # 先用 exists_raw 区分"不存在"和"跨键拒绝"
                if cache.exists_raw(hash_value):
                    # hash 存在但被跨键拒绝（user_id / tool_id / confirmation_id 不匹配）
                    return self._error_result(
                        AgentErrorCode.CONFIRMATION_CONFLICT,
                        "幂等键跨项复用（user/tool/confirmation 不匹配）"
                    )

                cached = cache.get(
                    hash_value, user_id=user_id, tool_id=row["tool_id"],
                    confirmation_id=confirmation_id,
                )
                if cached:
                    if cached.get("status") == "in_progress":
                        return self._error_result(AgentErrorCode.IDEMPOTENCY_IN_PROGRESS)
                    if cached.get("status") in ("success", "completed", "failed"):
                        return {
                            "ok": True,
                            "idempotent_replay": True,
                            "duplicate_request": True,
                            "result": cached.get("result"),
                        }
                    return {
                        "ok": True,
                        "idempotent_replay": True,
                        "result": cached.get("result"),
                    }
                # 抢占执行权
                cache.set(
                    hash_value, result={"status": "in_progress"},
                    status="in_progress", user_id=user_id, tool_id=row["tool_id"],
                    confirmation_id=confirmation_id,
                )

            # 6. 原子状态变更：pending → executing
            now = datetime.now()
            cursor.execute("""
                UPDATE chat_confirmations
                SET status = ?, confirmed_at = ?, updated_at = ?
                WHERE id = ? AND user_id = ? AND status = ?
            """, (
                ConfirmationStatus.EXECUTING, now, now,
                confirmation_id, user_id, ConfirmationStatus.PENDING
            ))

            if cursor.rowcount != 1:
                if idempotency_key:
                    self._cleanup_idempotency(user_id, row["tool_id"], idempotency_key, confirmation_id)
                conn.rollback()
                return self._error_result(
                    AgentErrorCode.CONFIRMATION_CONFLICT,
                    "确认项已被其他请求抢占"
                )

            # 7. 记录审计
            self._write_audit(
                cursor=cursor, user_id=user_id, session_id=row["session_id"],
                confirmation_id=confirmation_id, tool_id=row["tool_id"],
                action=AuditAction.CONFIRM, input_hash=row["input_hash"],
                status=AuditStatus.RUNNING, risk_level=row["risk_level"],
                idempotency_key_hash=self._hash_idempotency_key(idempotency_key) if idempotency_key else None,
            )
            conn.commit()

            return {
                "ok": True,
                "confirmation": {
                    "id": row["id"],
                    "session_id": row["session_id"],
                    "tool_id": row["tool_id"],
                    "tool_input": json.loads(row["tool_input"] or "{}"),
                    "risk_level": row["risk_level"],
                },
                "idempotency_key": idempotency_key,
            }

        finally:
            conn.close()

    def cancel(
        self,
        confirmation_id: str,
        user_id: int,
    ) -> Dict[str, Any]:
        """
        取消确认

        Args:
            confirmation_id: 确认项 ID
            user_id: 用户 ID

        Returns:
            操作结果
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("""
                SELECT id, user_id, session_id, tool_id, status
                FROM chat_confirmations
                WHERE id = ? AND user_id = ?
            """, (confirmation_id, user_id))

            row = cursor.fetchone()
            if not row:
                return {
                    "ok": False,
                    "error_code": "AGENT_CONFIRMATION_NOT_FOUND",
                    "message": "确认项不存在或不属于当前用户"
                }

            if row["status"] != ConfirmationStatus.PENDING:
                return {
                    "ok": False,
                    "error_code": "AGENT_CONFIRMATION_CONFLICT",
                    "message": f"确认项状态为 {row['status']}，不可取消"
                }

            now = datetime.now()
            cursor.execute("""
                UPDATE chat_confirmations
                SET status = ?, cancelled_at = ?, updated_at = ?
                WHERE id = ? AND status = ?
            """, (ConfirmationStatus.CANCELLED, now, now, confirmation_id, ConfirmationStatus.PENDING))

            if cursor.rowcount != 1:
                conn.rollback()
                return {
                    "ok": False,
                    "error_code": "AGENT_CONFIRMATION_CONFLICT",
                    "message": "确认项状态已变更"
                }

            # 记录审计
            self._write_audit(
                cursor=cursor,
                user_id=user_id,
                session_id=row["session_id"],
                confirmation_id=confirmation_id,
                tool_id=row["tool_id"],
                action=AuditAction.CANCEL,
                status="success",
            )
            conn.commit()

            return {"ok": True}

        finally:
            conn.close()

    def mark_used(
        self,
        confirmation_id: str,
        user_id: int,
        result_ref: Optional[str] = None,
        result_message_id: Optional[str] = None,
    ) -> None:
        """
        标记为 used（执行成功）

        状态转换：executing → used
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            now = datetime.now()
            cursor.execute("""
                UPDATE chat_confirmations
                SET status = ?, used_at = ?, executed_at = ?,
                    result_ref = ?, result_message_id = ?, updated_at = ?
                WHERE id = ? AND user_id = ? AND status = ?
            """, (
                ConfirmationStatus.USED, now, now,
                result_ref, result_message_id, now,
                confirmation_id, user_id, ConfirmationStatus.EXECUTING
            ))
            conn.commit()
        finally:
            conn.close()

    def mark_failed(
        self,
        confirmation_id: str,
        user_id: int,
        error_code: Optional[str] = None,
    ) -> None:
        """
        标记为 failed（执行失败）

        状态转换：executing → failed
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            now = datetime.now()
            cursor.execute("""
                UPDATE chat_confirmations
                SET status = ?, executed_at = ?, error_code = ?, updated_at = ?
                WHERE id = ? AND user_id = ? AND status = ?
            """, (
                ConfirmationStatus.FAILED, now, error_code, now,
                confirmation_id, user_id, ConfirmationStatus.EXECUTING
            ))
            conn.commit()
        finally:
            conn.close()

    def record_audit(
        self,
        confirmation_id: str,
        user_id: int,
        action: str,
        success: bool,
        result_ref: Optional[str] = None,
        error_code: Optional[str] = None,
        latency_ms: Optional[int] = None,
        result_summary: Optional[str] = None,
    ) -> None:
        """
        记录工具执行结果审计（架构 6.2）

        Args:
            confirmation_id: 确认项 ID
            user_id: 用户 ID
            action: 动作（success / fail）
            success: 是否成功
            result_ref: 业务结果 ID
            error_code: 错误码
            latency_ms: 耗时
            result_summary: 脱敏摘要
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("""
                SELECT session_id, tool_id, input_hash, risk_level
                FROM chat_confirmations WHERE id = ?
            """, (confirmation_id,))
            row = cursor.fetchone()
            if row:
                self._write_audit(
                    cursor=cursor,
                    user_id=user_id,
                    session_id=row["session_id"],
                    confirmation_id=confirmation_id,
                    tool_id=row["tool_id"],
                    action=AuditAction.SUCCESS if success else AuditAction.FAIL,
                    input_hash=row["input_hash"],
                    status=AuditStatus.SUCCESS if success else AuditStatus.FAILED,
                    error_code=error_code,
                    result_ref=result_ref,
                    risk_level=row["risk_level"],
                    latency_ms=latency_ms,
                    result_summary=result_summary,
                )
            conn.commit()
        finally:
            conn.close()

    def record_execution_result(
        self,
        confirmation_id: str,
        user_id: int,
        success: bool,
        result_message_id: Optional[str] = None,
        result_ref: Optional[str] = None,
        error_code: Optional[str] = None,
        latency_ms: Optional[int] = None,
    ) -> None:
        """
        记录工具执行结果

        Args:
            confirmation_id: 确认项 ID
            user_id: 用户 ID
            success: 是否成功
            result_message_id: 关联的助手消息 ID
            result_ref: 业务结果 ID（如草稿 ID）
            error_code: 错误码
            latency_ms: 耗时
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            # 更新确认项
            cursor.execute("""
                UPDATE chat_confirmations
                SET result_message_id = ?, result_ref = ?, error_code = ?,
                    updated_at = ?
                WHERE id = ? AND user_id = ?
            """, (
                result_message_id,
                result_ref,
                error_code,
                datetime.now(),
                confirmation_id,
                user_id
            ))

            # 记录审计
            cursor.execute("""
                SELECT session_id, tool_id, input_hash FROM chat_confirmations WHERE id = ?
            """, (confirmation_id,))
            row = cursor.fetchone()
            if row:
                self._write_audit(
                    cursor=cursor,
                    user_id=user_id,
                    session_id=row["session_id"],
                    confirmation_id=confirmation_id,
                    tool_id=row["tool_id"],
                    action=AuditAction.SUCCESS if success else AuditAction.FAIL,
                    input_hash=row["input_hash"],
                    status="success" if success else "failed",
                    error_code=error_code,
                    result_ref=result_ref,
                    latency_ms=latency_ms,
                )

            conn.commit()

        finally:
            conn.close()

    def _expire_confirmation(self, cursor, confirmation_id: str, user_id: int):
        """内部方法：标记为过期"""
        cursor.execute("""
            UPDATE chat_confirmations
            SET status = ?, updated_at = ?
            WHERE id = ? AND user_id = ? AND status = ?
        """, (
            ConfirmationStatus.EXPIRED,
            datetime.now(),
            confirmation_id,
            user_id,
            ConfirmationStatus.PENDING,
        ))

    def _error_result(self, error_code: str, message: Optional[str] = None) -> Dict[str, Any]:
        """构造统一错误响应"""
        return {
            "ok": False,
            "error_code": error_code,
            "message": message or get_default_message(error_code),
            "http_status": get_http_status(error_code),
        }

    @staticmethod
    def _hash_idempotency_key(key: Optional[str]) -> Optional[str]:
        if not key:
            return None
        return hashlib.sha256(key.encode("utf-8")).hexdigest()

    @staticmethod
    def _cleanup_idempotency(
        user_id: int, tool_id: str, idempotency_key: str, confirmation_id: str
    ):
        """清理幂等 in_progress 占位"""
        cache = get_idempotency_cache()
        hash_value = IdempotencyCache.hash_key(
            user_id=user_id, tool_id=tool_id,
            idempotency_key=idempotency_key,
        )
        cache.clear_entry(hash_value)

    def _write_audit(
        self,
        cursor,
        user_id: int,
        session_id: str,
        confirmation_id: Optional[str],
        tool_id: str,
        action: str,
        status: str,
        input_hash: Optional[str] = None,
        error_code: Optional[str] = None,
        result_ref: Optional[str] = None,
        latency_ms: Optional[int] = None,
        risk_level: Optional[str] = None,
        idempotency_key_hash: Optional[str] = None,
        result_summary: Optional[str] = None,
    ) -> None:
        """写入审计日志"""
        audit_id = str(uuid.uuid4())
        cursor.execute("""
            INSERT INTO agent_action_audit (
                id, user_id, session_id, confirmation_id, tool_id, action,
                input_hash, status, result_ref, idempotency_key_hash,
                error_code, risk_level, result_summary, latency_ms, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            audit_id,
            user_id,
            session_id,
            confirmation_id,
            tool_id,
            action,
            input_hash,
            status,
            result_ref,
            idempotency_key_hash,
            error_code,
            risk_level,
            result_summary,
            latency_ms,
            datetime.now(),
        ))


def get_confirmation_service() -> ConfirmationService:
    """获取确认服务实例"""
    return ConfirmationService()
