"""JSON 数组列的读取侧解析（单一事实源）。

**为什么需要**：库里 `chat_messages.attachments` / `tool_calls` / `suggestions` /
`citations` 都是 `Text` 列，写入侧存的是 **JSON 字符串**（`json.dumps`）。
读取侧若原样返回字符串，前端 `(t.attachments || []).find(...)` 会对字符串调
`.find()` ⇒ `TypeError: ... .find is not a function` ⇒ 整条消息渲染崩溃。

**契约**（所有调用方一致）：
- `None` / 空串 / 空白 ⇒ `[]`
- 已是 `list` ⇒ 原样返回（防将来写入侧改成真数组时二次解析）
- 合法 JSON 数组 ⇒ 解析后的数组
- 非法 JSON / JSON 非数组（对象、标量）⇒ `[]`（⛔ 不抛异常、不把字符串透出去）

放在 `backend/core/` 而不是某个 service 里：`services/geo_chat_persistence.py` 与
`services/agent/session_service.py` 两条读取链路共用同一实现，避免口径分裂。
"""

from __future__ import annotations

import json
import logging
from typing import Any

logger = logging.getLogger(__name__)


def parse_json_list(raw: Any) -> list:
    """把 DB 里的 JSON 文本列解析成 ``list``（容错，绝不抛异常）。"""
    if raw is None:
        return []
    # 已经是数组（写入侧将来可能直接存 JSON / ORM 可能返回已解析值）⇒ 原样返回
    if isinstance(raw, list):
        return raw
    if isinstance(raw, (bytes, bytearray)):
        raw = raw.decode("utf-8", errors="replace")
    if not isinstance(raw, str):
        return []
    text = raw.strip()
    if not text:
        return []
    try:
        parsed = json.loads(text)
    except (ValueError, TypeError):
        # 脏数据（如手工写入的半截 JSON）⇒ 归零而不是 500
        logger.warning("JSON 数组列解析失败，按空数组处理（长度=%d）", len(text))
        return []
    if isinstance(parsed, list):
        return parsed
    # JSON 合法但不是数组（对象/标量）⇒ 同样归零，避免前端拿到非数组结构
    logger.warning("JSON 数组列解析结果不是数组（类型=%s），按空数组处理", type(parsed).__name__)
    return []
