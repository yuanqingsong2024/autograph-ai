"""可信 GEO 推广路由的共享辅助函数。"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import Any

from fastapi.responses import JSONResponse

from backend.schemas.geo_trusted import BaseResponse, GEOErrorCode

# 进程内幂等响应缓存：(user, idempotency_key) -> (request_hash, status_code, body)
# 业务数据本身已持久化到真实数据库，此缓存仅用于同键重放返回原响应。
_idempotency: dict[tuple[int, str], tuple[str, int, dict[str, Any]]] = {}


def user_id(current_user: dict[str, Any]) -> int:
    """读取认证依赖提供的用户 ID，不接受请求体中的用户 ID。"""
    return int(current_user["id"])


def response(message: str, data: Any = None) -> BaseResponse:
    """构造统一成功响应。"""
    return BaseResponse(message=message, data=data)


def error(status_code: int, message: str, error_code: str) -> JSONResponse:
    """构造统一错误响应。"""
    return JSONResponse(
        status_code=status_code,
        content=BaseResponse(
            success=False,
            message=message,
            error_code=error_code,
        ).model_dump(mode="json"),
    )


def payload_hash(payload: Any) -> str:
    """计算规范化请求哈希，用于幂等重放判断。"""
    if hasattr(payload, "model_dump"):
        value = payload.model_dump(mode="json")
    else:
        value = payload
    encoded = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def replay_or_conflict(user: int, key: str | None, request_hash: str) -> BaseResponse | JSONResponse | None:
    """返回幂等重放结果，或返回同键不同请求的冲突响应。"""
    if not key:
        return None
    stored = _idempotency.get((user, key))
    if stored is None:
        return None
    stored_hash, status_code, body = stored
    if stored_hash != request_hash:
        return error(409, "幂等键已用于其他请求", GEOErrorCode.IDEMPOTENCY_CONFLICT)
    return JSONResponse(status_code=status_code, content=body)


def remember_response(user: int, key: str | None, request_hash: str, status_code: int, body: BaseResponse) -> None:
    """保存成功写请求的幂等响应。"""
    if key:
        _idempotency[(user, key)] = (
            request_hash,
            status_code,
            body.model_dump(mode="json"),
        )


def reset_idempotency() -> None:
    """清空进程内幂等缓存（测试隔离用）。"""
    _idempotency.clear()


def check_if_match(record: dict[str, Any], if_match: str | None) -> JSONResponse | None:
    """检查可变资源版本，兼容裸版本号、引号版本号和通配符。"""
    if if_match is None or if_match == "*":
        return None
    candidate = if_match.strip('"')
    expected_values = {str(record["version"])}
    if record.get("content_hash") is not None:
        expected_values.add(str(record["content_hash"]))
    if candidate not in expected_values:
        return error(412, "资源版本已变化", GEOErrorCode.PRECONDITION_FAILED)
    return None


def not_found(message: str = "资源不存在") -> JSONResponse:
    """返回不会泄露跨用户资源存在性的 404。"""
    return error(404, message, GEOErrorCode.NOT_FOUND)


def invalid_state(message: str, error_code: str = GEOErrorCode.KNOWLEDGE_INVALID_STATE) -> JSONResponse:
    """返回状态机冲突。"""
    return error(409, message, error_code)

