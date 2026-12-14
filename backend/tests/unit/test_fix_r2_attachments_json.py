#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""FIX-R2 · GEO 助手 attachments 返回 JSON 字符串致前端崩溃 —— 回归用例。

**缺陷**：`services/geo_chat_persistence.py::_msg_to_dict` 把 DB 里的 JSON
字符串原样返回（`"attachments": msg.attachments`），前端
`(t.attachments || []).find(...)` 对字符串调 `.find()` ⇒
`TypeError: ... .find is not a function` ⇒ 每条回复都「消息显示异常」。

**覆盖**：
1. DB 里 `attachments="[]"` ⇒ 返回 `[]`
2. DB 里 `attachments='[{"type":"file","name":"a.pdf"}]'` ⇒ 返回含 1 项的数组
3. DB 里 `attachments=""` / 非法 JSON ⇒ 返回 `[]` 且**不抛异常**
4. 同源列 `tool_calls` / `suggestions` / `citations` 同类缺陷一并覆盖
5. 真实 HTTP：`POST /api/v1/chat/message` 响应里 `attachments` 是数组而非字符串

**变异鉴别力（变异 → 打红 → 还原转绿）**：
- 变异 A：把 `_msg_to_dict` 里的 `parse_json_list(msg.attachments)` 改回
  `msg.attachments`（原样返回字符串）⇒ `test_attachments_*` 三条全部打红
  （`"[]" == []` 为 False、`isinstance(..., list)` 为 False），
  `test_tool_calls_*` 同理打红 ⇒ 还原转绿。
- 变异 B：把 `parse_json_list` 的容错分支（非法 JSON ⇒ []）去掉，改为直接
  `json.loads` 抛错 ⇒ `test_invalid_json_returns_empty_list` 打红（抛
  `JSONDecodeError`）⇒ 还原转绿。

测试卫生：SQLite 内存库（每用例独立），不触碰任何真实库。
"""
from __future__ import annotations

import json
import uuid

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.core.json_list import parse_json_list
from backend.models.db_models import Base, ChatMessage, ChatSession
from backend.services.geo_chat_persistence import _msg_to_dict, _save_message


@pytest.fixture()
def db():
    """SQLite 内存库，仅建目标表（避免 create_all 拉起全部 FK 依赖）。"""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine, tables=[ChatSession.__table__, ChatMessage.__table__])
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = Session()
    yield session
    session.close()
    engine.dispose()


def _make_msg(db, **overrides) -> ChatMessage:
    """造一条消息（可覆盖 attachments / tool_calls 等列的原始存储值）。"""
    session = ChatSession(id=str(uuid.uuid4()), user_id=7, title="t", scope="global_agent")
    db.add(session)
    db.commit()
    payload = {
        "session_id": session.id,
        "user_id": 7,
        "role": "assistant",
        "content": "本周自然流量 1200。",
        "status": "completed",
    }
    payload.update(overrides)
    msg = ChatMessage(
        id=str(uuid.uuid4()),
        attachments=payload.pop("attachments", "[]"),
        tool_calls=payload.pop("tool_calls", "[]"),
        suggestions=payload.pop("suggestions", "[]"),
        citations=payload.pop("citations", "[]"),
        **payload,
    )
    db.add(msg)
    db.commit()
    db.refresh(msg)
    return msg


# =========================== 1. attachments 三态 ===========================

def test_attachments_empty_json_string_becomes_empty_list(db):
    """DB 里 attachments="[]" ⇒ 返回 []（不是字符串 "[]"）。"""
    msg = _make_msg(db, attachments="[]")
    data = _msg_to_dict(msg)
    assert data["attachments"] == []
    assert isinstance(data["attachments"], list)


def test_attachments_real_json_array_is_parsed(db):
    """DB 里 attachments='[{"type":"file","name":"a.pdf"}]' ⇒ 返回含 1 项的数组。"""
    raw = '[{"type":"file","name":"a.pdf"}]'
    msg = _make_msg(db, attachments=raw)
    data = _msg_to_dict(msg)
    assert isinstance(data["attachments"], list)
    assert len(data["attachments"]) == 1
    assert data["attachments"][0]["name"] == "a.pdf"


@pytest.mark.parametrize("raw", ["", "   ", "not-json", "[{unclosed", None])
def test_invalid_json_returns_empty_list_without_raising(db, raw):
    """DB 里 attachments 为空串/空白/非法 JSON/None ⇒ 返回 [] 且不抛异常。"""
    msg = _make_msg(db, attachments=raw)
    data = _msg_to_dict(msg)  # ⛔ 不得抛异常（更不得 500）
    assert data["attachments"] == []
    assert isinstance(data["attachments"], list)


def test_attachments_already_list_passthrough(db):
    """已经是 list ⇒ 原样返回（防将来写入侧改成真数组时二次解析）。

    注：DB 列是 Text，无法真的存 list ⇒ 这里用轻量桩对象模拟 ORM 返回 list 的情形
    （某些驱动/未来 schema 变更可能让 ORM 直接给出 list）。
    """
    payload = [{"type": "file", "name": "a.pdf"}]

    class _StubMsg:
        id = "stub"
        role = "assistant"
        content = "x"
        status = "completed"
        error_code = None
        created_at = None
        attachments = payload
        tool_calls = []
        suggestions = []
        citations = []

    data = _msg_to_dict(_StubMsg())
    assert data["attachments"] == payload
    assert data["attachments"] is payload


def test_attachments_never_leaks_raw_string(db):
    """回归锚点：响应里 attachments 永远是 list，绝不是 JSON 字符串。"""
    for raw in ("[]", '[{"type":"file"}]', "", "garbage", '{"a":1}'):
        msg = _make_msg(db, attachments=raw)
        data = _msg_to_dict(msg)
        assert not isinstance(data["attachments"], str), (
            f"attachments 仍是字符串（原始值={raw!r}）⇒ 前端 .find() 会抛 TypeError"
        )
        assert isinstance(data["attachments"], list)


# =========================== 2. 同源列：tool_calls / suggestions / citations ===========================

def test_sibling_json_columns_are_also_parsed(db):
    """同源 JSON 字符串列（tool_calls/suggestions/citations）一并解析成数组。"""
    msg = _make_msg(
        db,
        attachments="[]",
        tool_calls='[{"name":"gsc"}]',
        suggestions='[{"text":"加标题"}]',
        citations='[{"url":"https://x"}]',
    )
    data = _msg_to_dict(msg)
    assert isinstance(data["tool_calls"], list) and len(data["tool_calls"]) == 1
    assert isinstance(data["suggestions"], list) and len(data["suggestions"]) == 1
    assert isinstance(data["citations"], list) and len(data["citations"]) == 1


def test_sibling_json_columns_invalid_becomes_empty_list(db):
    """同源列脏数据 ⇒ []，不抛异常。"""
    msg = _make_msg(db, tool_calls="oops", suggestions="", citations="{")
    data = _msg_to_dict(msg)
    assert data["tool_calls"] == []
    assert data["suggestions"] == []
    assert data["citations"] == []


# =========================== 3. parse_json_list 单一事实源 ===========================

def test_parse_json_list_contract():
    """解析器契约：None/空串/非法/非数组 ⇒ []；合法数组 ⇒ 解析；已是 list ⇒ 原样。"""
    assert parse_json_list(None) == []
    assert parse_json_list("") == []
    assert parse_json_list("   ") == []
    assert parse_json_list("not-json") == []
    assert parse_json_list('{"a": 1}') == []      # 合法 JSON 但非数组 ⇒ []
    assert parse_json_list('"str"') == []          # 标量 ⇒ []
    assert parse_json_list("[]") == []
    assert parse_json_list('[{"a": 1}]') == [{"a": 1}]
    original = [{"a": 1}]
    assert parse_json_list(original) is original


def test_parse_json_list_handles_bytes():
    """bytes 形态（部分驱动返回 bytes）也能解析，不抛异常。"""
    assert parse_json_list(b'[{"a": 1}]') == [{"a": 1}]
    assert parse_json_list(b"") == []


# =========================== 4. 落库→读出闭环 ===========================

def test_write_then_read_roundtrip_gives_list(db):
    """闭环：`_save_message` 落 JSON 字符串 ⇒ `_msg_to_dict` 读出必须是数组。"""
    msg = _save_message(
        db,
        session_id=_make_msg(db).session_id,
        user_id=7,
        role="assistant",
        content="回复",
        attachments=[{"type": "chart", "data": {"type": "comparison"}}],
    )
    db.expire_all()
    stored = db.query(ChatMessage).filter(ChatMessage.id == msg.id).first()
    # 落库侧确实是 JSON 字符串（这是根因所在）
    assert isinstance(stored.attachments, str)
    assert json.loads(stored.attachments)[0]["type"] == "chart"
    # 读取侧必须解析成数组
    data = _msg_to_dict(stored)
    assert isinstance(data["attachments"], list)
    assert len(data["attachments"]) == 1


# =========================== 5. 同源读取链路：session_service ===========================

def test_session_service_list_messages_returns_arrays_and_tolerates_dirty_json(tmp_path):
    """同源读取链路（Agent 会话列表）同样必须返回数组，脏 JSON 不得 500。

    `services/agent/session_service.py::list_messages` 读的是同一批
    `chat_messages` 的 JSON 字符串列 —— 属同一类缺陷，一并覆盖。
    """
    import asyncio
    from backend.core import compat_db
    from backend.models.db_models import Base
    from backend.services.agent.session_service import SessionService

    db_file = tmp_path / "agent_chat.db"
    engine = create_engine(
        f"sqlite:///{db_file}", connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(
        engine, tables=[ChatSession.__table__, ChatMessage.__table__]
    )
    Session = sessionmaker(bind=engine, expire_on_commit=False)
    s = Session()
    session_id = str(uuid.uuid4())
    s.add(ChatSession(id=session_id, user_id=7, title="t", scope="global_agent"))
    s.add(
        ChatMessage(
            id=str(uuid.uuid4()),
            session_id=session_id,
            user_id=7,
            role="assistant",
            content="hi",
            attachments='[{"type":"file"}]',
            tool_calls="[]",
            suggestions="not-json",       # 脏数据
            citations="",
        )
    )
    s.commit()
    s.close()
    engine.dispose()

    svc = SessionService(str(db_file))
    msgs = asyncio.run(svc.list_messages(session_id=session_id, user_id=7))
    assert len(msgs) == 1
    m = msgs[0]
    assert isinstance(m.attachments, list) and len(m.attachments) == 1
    assert isinstance(m.tool_calls, list)
    assert m.suggestions == []          # 脏 JSON ⇒ 归零，不抛异常
    assert m.citations == []
    d = m.to_dict()
    assert isinstance(d["attachments"], list)
    assert isinstance(d["tool_calls"], list)
    assert isinstance(d["suggestions"], list)
    assert isinstance(d["citations"], list)


# =========================== 6. 真实 HTTP 端点 ===========================

@pytest.fixture()
def http_client():
    """真实 HTTP 链路：TestClient 打 `POST /api/v1/chat/message`。"""
    from fastapi.testclient import TestClient
    from backend.core.database import get_db
    from backend.main import app
    from backend.middleware.auth_middleware import get_current_user

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    session = factory()
    from backend.models.db_models import User

    session.add(User(id=1, username="owner", password_hash="hash"))
    session.commit()

    app.dependency_overrides[get_current_user] = lambda: {
        "id": 1, "username": "owner", "role": "user", "permissions": ["read", "write"],
    }
    app.dependency_overrides[get_db] = lambda: session
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c
    app.dependency_overrides.clear()
    session.close()
    engine.dispose()


def test_http_chat_message_returns_attachments_as_array(http_client):
    """真实 HTTP：响应里 attachments 是数组 []，不是字符串 "[]"。"""
    resp = http_client.post(
        "/api/v1/chat/message",
        json={"message": "probe2", "property_url": ""},
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["success"] is True
    data = body["data"]
    assert isinstance(data["attachments"], list), (
        f"attachments 是 {type(data['attachments']).__name__} 而非 list：{data['attachments']!r}"
    )
    # 同源列同样必须是数组
    for key in ("tool_calls", "suggestions", "citations"):
        assert key in data, f"响应缺少同源列 {key}"
        assert isinstance(data[key], list), f"{key} 不是数组：{data[key]!r}"
