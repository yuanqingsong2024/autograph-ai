"""QA R4 BUG-021：运行时代码不得使用 SQLite 专有的 datetime('now'...)（PostgreSQL 不支持）。"""
import re
from pathlib import Path

from backend.core.sql_time import utc_ago

BACKEND = Path(__file__).resolve().parents[2]
# QA R5 BUG-027/032: 同时禁止 INSERT OR IGNORE/REPLACE、last_insert_rowid()、changes()
PATTERN = re.compile(
    r"datetime\(\s*'now'|INSERT\s+OR\s+(IGNORE|REPLACE)\b|last_insert_rowid\s*\(|\bchanges\s*\(\s*\)"
    # QA R7: 其余 SQLite 专有函数/语法
    r"|(?<![.\w])(date|time|datetime|strftime|julianday)\(\s*'now'"
    r"|(?<![.\w])(strftime|julianday)\s*\("      # Python 的 obj.strftime(...) 有前导 '.'，不计
    r"|\bsubstr\s*\(|\bifnull\s*\(|\bgroup_concat\s*\(|\binstr\s*\(|\btotal_changes\s*\("
    r"|\brandomblob\s*\(|\bsqlite_master\b|\bPRAGMA\b",
    re.I,
)
# 大小写敏感：仅匹配 SQL 关键字写法（避免误伤 SQLAlchemy 的 autoincrement=True / Path.glob）
PATTERN_CS = re.compile(r"\bAUTOINCREMENT\b|\bGLOB\b")
# 方言分支内合法使用时，在该行写 `# sql-portability: sqlite-branch`
ALLOW_MARKER = "sql-portability: sqlite-branch"
SKIP = {"tests", "migrations", "alembic", "venv", ".venv", "__pycache__", "scripts"}
# 独立的一次性 SQLite 迁移脚本（不在运行时加载）
SKIP_FILES = {"sql_time.py", "run_migration.py", "run_content_tags_migration.py"}


def test_no_sqlite_only_sql_in_runtime_code():
    bad = []
    for p in BACKEND.rglob("*.py"):
        if SKIP & set(p.relative_to(BACKEND).parts) or p.name in SKIP_FILES:
            continue
        # ⚠️ §P2 批次2 裁定：docstring/注释散文不是代码——用 ast 取 docstring 行号排除，
        #    避免「规则的书面的说明被当成违反规则」（如守卫 docstring 写「禁 PRAGMA」）。
        #    （根治「散文 ≠ 代码」的通用能力，非为单条豁免打补丁。）
        import ast as _ast
        try:
            tree = _ast.parse(p.read_text(encoding="utf-8", errors="ignore"))
        except SyntaxError:
            tree = None
        doc_lines: set[int] = set()
        if tree is not None:
            for node in _ast.walk(tree):
                if isinstance(node, (_ast.Module, _ast.ClassDef, _ast.FunctionDef, _ast.AsyncFunctionDef)):
                    ds = _ast.get_docstring(node, clean=False)
                    if ds:
                        lineno = (node.body[0].lineno if hasattr(node.body[0], "lineno") else node.lineno)
                        for _ln in range(lineno, lineno + ds.count("\n") + 1):
                            doc_lines.add(_ln)
        for i, line in enumerate(p.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
            if ALLOW_MARKER in line or i in doc_lines:
                continue
            code = line.split("#", 1)[0]  # 忽略注释
            if PATTERN.search(code) or PATTERN_CS.search(code):
                bad.append(f"{p.relative_to(BACKEND)}:{i}")
    assert not bad, bad


def test_utc_ago_format():
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}", utc_ago(days=7))


def test_register_writes_real_db():
    """BUG-021：注册走真实测试库（SQLite 临时库 / PG 测试库），不 mock SQL。"""
    import uuid
    from fastapi.testclient import TestClient
    from backend.main import app
    name = "r4_" + uuid.uuid4().hex[:8]
    with TestClient(app) as c:
        r = c.post("/api/auth/register", json={
            "username": name, "email": f"{name}@example.com",
            "password": "Password123!", "confirm_password": "Password123!",
        })
    assert r.status_code == 200, r.text
    assert r.json()["user"]["username"] == name


def test_execute_insert_returns_id_in_same_transaction():
    """QA R5 BUG-027：RETURNING id 取代 last_insert_rowid()，SQLite/PG 通用。"""
    from backend.core.database_config import db_manager
    q = ("INSERT INTO generated_contents (user_id, title, content, status, created_at, updated_at) "
         "VALUES (?, ?, ?, 'draft', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)")
    a = db_manager.execute_insert(q, [1, "r5-a", "x"])
    b = db_manager.execute_insert(q, [1, "r5-b", "y"])
    assert isinstance(a, int) and b == a + 1
    assert db_manager.execute_query("SELECT title FROM generated_contents WHERE id = ?", [b])[0]["title"] == "r5-b"


def test_tag_relation_insert_is_idempotent():
    import uuid
    from backend.core.database_config import db_manager
    name = "r5-tag-" + uuid.uuid4().hex[:8]
    tag = db_manager.execute_insert(
        "INSERT INTO content_tags (user_id, name, color, created_at) VALUES (?, ?, ?, CURRENT_TIMESTAMP)",
        [1, name, "#000"])
    # ⚠️ content_id 必须**每次唯一**：content_tag_relations 的唯一约束是 (content_id, tag_id)，
    #    而 tag_id 每次新建都不同 ⇒ 固定 content_id 会让历史轮次留下的行被一起 COUNT 进来
    #    （SQLite 临时库每轮全新 ⇒ 从不暴露；PG 测试库跨轮次复用 ⇒ n 累积 → 假红）。
    content_id = 900000000 + (int(uuid.uuid4().int % 900000000))
    sql = ("INSERT INTO content_tag_relations (content_id, tag_id, created_at) VALUES (?, ?, CURRENT_TIMESTAMP) "
           "ON CONFLICT (content_id, tag_id) DO NOTHING")
    db_manager.execute_update(sql, [content_id, tag])
    db_manager.execute_update(sql, [content_id, tag])
    n = db_manager.execute_query("SELECT COUNT(*) AS n FROM content_tag_relations WHERE content_id = ?", [content_id])[0]["n"]
    assert n == 1
