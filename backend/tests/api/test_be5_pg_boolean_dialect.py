"""BE-5 补充 · PostgreSQL 方言回归（编排方 2026-12-10 在真实 PG 上抓到）

## 缺陷

走查现象 D-S2「爬虫平台配置保存后重开仍为 10」的修复（BE-5，`5c0fa5cb`）把配置真实写进
`system_settings` 表。BE-5 的用例在 **SQLite** 上全绿，但 `system_settings.is_active`
在 PostgreSQL 里是 **BOOLEAN** 列，而 INSERT 语句里写的是**整数字面量 1**：

    INSERT INTO system_settings (..., is_active, ...)
    VALUES (?, ?, 'json', ?, 1, ?, ?)

⇒ PG 报 `psycopg2.errors.DatatypeMismatch: column "is_active" is of type boolean
but expression is of type integer` ⇒ PUT /crawler/config/{platform} 返回 500
⇒ **走查现象在生产 PostgreSQL 上原样存在**（SQLite 弱类型把整数当布尔，掩盖了它）。

## 本文件的用例

1. `test_is_active_column_is_boolean_on_postgresql`
   真实 PG 上读 `information_schema.columns`，断言 `system_settings.is_active`
   的 `data_type` 是 `boolean`。若某天列型变成 integer，本用例立刻红 ——
   它锁住的是**前提**，不是实现细节。
2. `test_save_platform_config_insert_has_no_integer_literal_for_is_active`
   静态断言：INSERT 语句不得把 `is_active` 写成整数字面量。
   变异回 `VALUES (?, ?, 'json', ?, 1, ?, ?)` ⇒ 本用例打红。
3. `test_save_platform_config_writes_row_on_postgresql`
   真实 PG 上真写一行并重读，断言行存在且 `is_active` 为真。
   在未修复版本上，本用例报 DatatypeMismatch 而失败。

## 为什么单独成文件

BE-5 的原用例文件在 SQLite 上永远绿 —— 它**没有鉴别力**，无法区分
「写对了」和「SQLite 恰好能接受整数」。方言差异类缺陷必须有一个
**在目标数据库上真跑**的用例，否则就是假绿。

## 运行

    cd <仓库根>
    AG_TEST_DATABASE_URL='postgresql://<user>:<password>@127.0.0.1:5434/<db>_test' \
        backend/venv/bin/python -m pytest backend/tests/api/test_be5_pg_boolean_dialect.py -v

无 PG 时本文件整体 skip（不产生假绿，也不产生假红）。
"""

import json

import pytest
from sqlalchemy import text

from backend.core.database_config import db_manager
from backend.routers.crawler_management import _platform_config_key, _save_platform_config

_QA_PLATFORM = "qawalk-bepg-platform"
_QA_KEY = _platform_config_key(_QA_PLATFORM)


def _on_postgresql() -> bool:
    return getattr(db_manager, "db_type", "sqlite") == "postgresql"


pytestmark = pytest.mark.skipif(
    not _on_postgresql(),
    reason="本用例必须在 PostgreSQL 上运行（SQLite 弱类型会掩盖 boolean/integer 方言差异）",
)


@pytest.fixture
def _cleanup():
    """用例结束后删掉自己写的行，不留垃圾数据。"""
    yield
    try:
        db_manager.execute_update("DELETE FROM system_settings WHERE setting_key = ?", [_QA_KEY])
    except Exception:  # pragma: no cover - 清理失败不应掩盖用例结论
        pass


def test_is_active_column_is_boolean_on_postgresql():
    """前提锁：system_settings.is_active 必须是 boolean 列。

    若该列型是 integer，则「写 True」与「写 1」都能过，本模块的用例就失去鉴别力。
    """
    rows = db_manager.execute_query(
        "SELECT data_type FROM information_schema.columns "
        "WHERE table_name = ? AND column_name = ?",
        ["system_settings", "is_active"],
    )
    assert rows, "system_settings 表缺少 is_active 列"
    assert rows[0]["data_type"] == "boolean", (
        f"system_settings.is_active 应为 boolean，实际 {rows[0]['data_type']!r} —— "
        "若列型变更，本模块用例的鉴别力前提已失效，需同步调整"
    )


def test_save_platform_config_insert_has_no_integer_literal_for_is_active():
    """静态锁：INSERT 语句不得把 is_active 写成整数字面量。

    变异回「VALUES (?, ?, 'json', ?, 1, ?, ?)」⇒ 本用例打红。
    """
    import inspect

    from backend.routers import crawler_management

    src = inspect.getsource(crawler_management)
    assert "VALUES (?, ?, 'json', ?, 1, ?, ?)" not in src, (
        "爬虫配置 INSERT 仍把 is_active 写成整数字面量 1 —— "
        "PostgreSQL 的 is_active 是 boolean 列，会报 DatatypeMismatch"
    )
    # 同时要求确实以参数形式写入了布尔值
    assert "?, ?, ?, ?)" in src and "True, now, now" in src, (
        "爬虫配置 INSERT 未以参数形式传入布尔值 True"
    )


def test_save_platform_config_writes_row_on_postgresql(_cleanup):
    """真实写库 + 重读：PG 上不得因列型不匹配而失败。"""
    payload = {"enabled": True, "rate_limit": 9, "cache_ttl": 300}
    _save_platform_config(_QA_PLATFORM, payload)

    rows = db_manager.execute_query(
        "SELECT setting_value, setting_type, is_active FROM system_settings WHERE setting_key = ?",
        [_QA_KEY],
    )
    assert rows, "配置未真正落库（system_settings 无对应行）"
    row = rows[0]
    assert row["setting_type"] == "json"
    assert json.loads(row["setting_value"]) == payload
    assert row["is_active"] in (True, 1), "is_active 应为真值"
