"""QA R4 BUG-021：运行时代码不得使用 SQLite 专有的 datetime('now'...)（PostgreSQL 不支持）。"""
import re
from pathlib import Path

from backend.core.sql_time import utc_ago

BACKEND = Path(__file__).resolve().parents[2]
SKIP = {"tests", "migrations", "alembic", "venv", ".venv", "__pycache__"}


def test_no_sqlite_datetime_now_in_runtime_sql():
    bad = []
    for p in BACKEND.rglob("*.py"):
        if SKIP & set(p.relative_to(BACKEND).parts) or p.name == "sql_time.py":
            continue
        for i, line in enumerate(p.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
            if re.search(r"datetime\(\s*'now'", line):
                bad.append(f"{p.relative_to(BACKEND)}:{i}")
    assert not bad, bad


def test_utc_ago_format():
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}", utc_ago(days=7))
