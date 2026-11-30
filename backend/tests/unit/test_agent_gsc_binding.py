"""AUTH-DEFECTS-01 · D-2 回归：Agent 的「GSC 是否已绑定」检查必须两条路径都可达。

历史缺陷（`handle_capabilities_read` 内）：
  1. `async for db in get_db()` 迭代**同步** generator ⇒ TypeError；
  2. 裸字符串 + `?` 直接交给 SQLAlchemy 2.0 `Session.execute` ⇒ ArgumentError；
  3. 整段被 `except Exception: pass` 静默吞掉 ⇒ 永远走不到「已绑定」分支。

另有一处同属「恒报未绑定」的根因：查询的表名是 `user_config`（单数，运行时无写入方，
恒为空），而配置 API 实际读写的是 `user_configs`（复数）。

本文件覆盖验收点：

* B-1 / B-2  走 `db_manager.execute_query`（方言安全路径，`?` 占位符 + 参数绑定）。
* B-3        失败时不得静默吞异常；日志只含脱敏信息（异常类型名，无 SQL/凭据）。
* B-4 / B-5  「已绑定」与「未绑定」两条路径都可达、结果可区分且正确。
* B-7        只读：不调用任何写接口。

⚠️ 全部用 mock / 临时夹具，不依赖线上真实用户数据。
"""

import logging
import os

import pytest

from backend.services.agent.tools import help as help_tool
from backend.services.agent.tool_registry import AgentToolContext


@pytest.fixture
def tool_context() -> AgentToolContext:
    return AgentToolContext(user_id=90210)


@pytest.fixture(autouse=True)
def stub_ai_model(monkeypatch):
    """隔离 AI 模型初始化（与 GSC 判定无关，避免测试去读真实模型配置）。"""

    class _StubAIModelManager:
        def __init__(self, *args, **kwargs):
            self.adapters = [object()]

        async def initialize(self):
            return None

    import backend.services.ai_model_manager as ai_model_manager

    monkeypatch.setattr(ai_model_manager, "AIModelManager", _StubAIModelManager)


@pytest.fixture(autouse=True)
def forbid_writes(monkeypatch):
    """B-7：该检查是读操作，任何写调用都应让测试直接失败。"""
    from backend.core.database_config import db_manager

    def _no_write(*args, **kwargs):
        raise AssertionError("GSC 绑定检查不得执行写操作（execute_update/execute_insert）")

    monkeypatch.setattr(db_manager, "execute_update", _no_write)
    monkeypatch.setattr(db_manager, "execute_insert", _no_write)


def _patch_config_rows(monkeypatch, rows):
    """替换方言安全查询入口，记录实际下发的 SQL 与参数。"""
    from backend.core.database_config import db_manager

    seen = {}

    def _query(query, params=None):
        seen["query"] = query
        seen["params"] = params
        if isinstance(rows, Exception):
            raise rows
        return rows

    monkeypatch.setattr(db_manager, "execute_query", _query)
    return seen


def _patch_token_path(monkeypatch, path, exists: bool):
    """控制 per-user GSC token 文件是否存在（不触碰真实 ~/.autograph）。"""
    import backend.services.google_search_console as gsc_module

    monkeypatch.setattr(gsc_module, "gsc_token_file_path", lambda user_id: str(path))
    if exists:
        path.write_text("{}", encoding="utf-8")
    elif os.path.exists(path):
        os.remove(path)


def _gsc_entry(result):
    """从 capabilities 结果里取出 gsc 缺口项（没有则 None）。"""
    entries = [c for c in result.data["missing_configs"] if c["id"] == "gsc"]
    return entries[0] if entries else None


@pytest.mark.asyncio
async def test_gsc_bound_by_config_row(monkeypatch, tmp_path, tool_context):
    """「已绑定」路径 1：user_configs 里有属性配置 ⇒ 不报未绑定。"""
    seen = _patch_config_rows(monkeypatch, [{"config_value": "https://example.com/"}])
    _patch_token_path(monkeypatch, tmp_path / "no-token.json", exists=False)

    result = await help_tool.handle_capabilities_read(
        spec=None,  # 本 handler 不使用 spec
        context=tool_context,
        input_data={},
    )

    assert result.success is True
    assert _gsc_entry(result) is None, "已配置 GSC 属性时不应再提示未绑定"
    # B-2：SQL 走方言安全路径（? 占位符 + 位置参数），且读的是真实配置表 user_configs
    assert "user_configs" in seen["query"]
    assert "?" in seen["query"]
    assert seen["params"] == [tool_context.user_id, help_tool.GSC_PROPERTY_CONFIG_KEY]


@pytest.mark.asyncio
async def test_gsc_bound_by_token_file(monkeypatch, tmp_path, tool_context):
    """「已绑定」路径 2：无属性配置，但已有 OAuth token 落盘 ⇒ 视为已绑定。"""
    seen = _patch_config_rows(monkeypatch, [])
    _patch_token_path(monkeypatch, tmp_path / ".gsc_token_90210.json", exists=True)

    result = await help_tool.handle_capabilities_read(
        spec=None,
        context=tool_context,
        input_data={},
    )

    assert result.success is True
    assert _gsc_entry(result) is None, "已完成 OAuth 授权时不应再提示未绑定"
    # 判定必须真的走过方言安全查询（否则「不报未绑定」可能来自异常被静默吞掉）
    assert "user_configs" in seen.get("query", "")


@pytest.mark.asyncio
async def test_gsc_unbound_reports_missing(monkeypatch, tmp_path, tool_context):
    """「未绑定」路径：无配置且无 token ⇒ 明确提示未绑定（可区分）。"""
    _patch_config_rows(monkeypatch, [])
    _patch_token_path(monkeypatch, tmp_path / "no-token.json", exists=False)

    result = await help_tool.handle_capabilities_read(
        spec=None,
        context=tool_context,
        input_data={},
    )

    entry = _gsc_entry(result)
    assert entry is not None
    assert entry["message"] == "尚未绑定 GSC，无法查询 SEO 数据"
    assert entry["path"] == "/settings/seo"


@pytest.mark.asyncio
async def test_empty_config_value_is_treated_as_unbound(monkeypatch, tmp_path, tool_context):
    """空字符串配置不算「已绑定」。"""
    _patch_config_rows(monkeypatch, [{"config_value": "   "}])
    _patch_token_path(monkeypatch, tmp_path / "no-token.json", exists=False)

    result = await help_tool.handle_capabilities_read(
        spec=None,
        context=tool_context,
        input_data={},
    )

    assert _gsc_entry(result) is not None


@pytest.mark.asyncio
async def test_query_failure_is_logged_not_swallowed(monkeypatch, tmp_path, tool_context, caplog):
    """B-3：异常不得被静默吞掉；日志不得含 SQL 文本 / 凭据。"""
    leaky = RuntimeError(
        "SELECT config_value FROM user_configs WHERE u=? ; password=hunter2 ; dsn=postgresql://u:p@h/db"
    )
    _patch_config_rows(monkeypatch, leaky)
    _patch_token_path(monkeypatch, tmp_path / "no-token.json", exists=False)

    with caplog.at_level(logging.WARNING, logger="backend.services.agent.tools.help"):
        result = await help_tool.handle_capabilities_read(
            spec=None,
            context=tool_context,
            input_data={},
        )

    # 失败可见：有 WARNING 记录，且只含脱敏上下文（异常类型名）
    assert any(rec.levelno == logging.WARNING for rec in caplog.records), "异常必须被记录"
    assert "RuntimeError" in caplog.text
    # 脱敏：不得把 SQL 内容 / 凭据写入日志
    assert "SELECT" not in caplog.text
    assert "hunter2" not in caplog.text
    assert "postgresql://" not in caplog.text
    # 失败仍返回可用结果（不阻塞其它能力项），且按未绑定处理
    assert result.success is True
    assert _gsc_entry(result) is not None
