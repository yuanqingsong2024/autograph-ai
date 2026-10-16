"""QA-1016 BUG-002 回归（AG-06/AG-09）。

- runtime.run 不再因函数内局部 import AgentToolContext 抛 UnboundLocalError；
- 发消息失败时路由返回正确的 HTTP 状态码，而不是 200 + success:false。
"""
import ast
import asyncio
import importlib.util
from pathlib import Path

import pytest
import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations
from fastapi import HTTPException

BACKEND = Path(__file__).resolve().parents[2]
VERSIONS = BACKEND / "alembic" / "versions"
AGENT_MIGRATIONS = [
    "2026_10_14_add_agent_chat_tables.py",
    "2026_10_14_add_agent_confirmations.py",
    "2026_10_15_extend_agent_confirmations.py",
    "2026_10_15_extend_agent_audit.py",
]


def _apply_agent_migrations(db_file: Path):
    engine = sa.create_engine(f"sqlite:///{db_file}")
    with engine.begin() as conn:
        ops = Operations(MigrationContext.configure(conn))
        for name in AGENT_MIGRATIONS:
            spec = importlib.util.spec_from_file_location(name[:-3], VERSIONS / name)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            mod.op = ops
            mod.upgrade()
    engine.dispose()


def test_run_has_no_local_import_of_agent_tool_context():
    tree = ast.parse((BACKEND / "services" / "agent" / "runtime.py").read_text(encoding="utf-8"))
    for fn in ast.walk(tree):
        if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for node in ast.walk(fn):
                if isinstance(node, ast.ImportFrom):
                    assert "AgentToolContext" not in [a.name for a in node.names], fn.name


@pytest.fixture
def agent_db(tmp_path, monkeypatch):
    db = tmp_path / "agent.db"
    _apply_agent_migrations(db)
    monkeypatch.setenv("SQLITE_DATABASE_FILE", str(db))
    return db


def test_send_message_tool_path_does_not_raise_unbound_local(agent_db):
    from backend.services.agent import AgentRuntime, AgentRequest

    resp = asyncio.run(AgentRuntime().run(AgentRequest(
        user_id=1, organization_id=None, session_id=None,
        content="帮我分析关键词 AI写作工具",
    )))
    assert "AgentToolContext" not in (resp.error_message or "")
    assert "UnboundLocalError" not in (resp.error_message or "")


@pytest.mark.parametrize("code,status", [
    ("AGENT_SESSION_NOT_FOUND", 404),
    ("AGENT_INPUT_TOO_SHORT", 422),
    ("AGENT_UNAVAILABLE", 503),
])
def test_router_maps_failures_to_http_status(monkeypatch, code, status):
    import backend.services.agent as agent_pkg
    from backend.routers import agent as agent_router

    class FakeResp:
        success = False
        error_code = code
        error_message = "x"

    class FakeRuntime:
        async def run(self, req):
            return FakeResp()

    monkeypatch.setattr(agent_pkg, "AgentRuntime", FakeRuntime)
    req = agent_router.SendMessageRequest(content="hello")
    with pytest.raises(HTTPException) as ei:
        asyncio.run(agent_router.send_message(
            session_id="s1", request=req, current_user={"id": 1}, quota=None,
        ))
    assert ei.value.status_code == status
    assert ei.value.detail["error_code"] == code


@pytest.mark.parametrize("dtype", ["navigation", "navigation_suggestions", "capabilities"])
def test_compose_does_not_duplicate_message(dtype):
    """QA-1016 R1 BUG-017（R1-03）：导航类回复不重复。"""
    from backend.services.agent import AgentRuntime
    from backend.services.agent.tool_registry import ToolResult

    msg = "好的，正在打开「关键词研究」"
    text = AgentRuntime()._compose_tool_results([("x", ToolResult(success=True, data={"type": dtype, "message": msg}))])
    assert text.count(msg) == 1


def test_send_message_navigation_reply_not_duplicated(agent_db):
    from backend.services.agent import AgentRuntime, AgentRequest

    resp = asyncio.run(AgentRuntime().run(AgentRequest(
        user_id=1, organization_id=None, session_id=None, content="帮我分析关键词 AI写作工具",
    )))
    content = (resp.assistant_message or {}).get("content", "")
    lines = [l for l in content.splitlines() if l.strip()]
    assert len(lines) == len(set(lines)), content
