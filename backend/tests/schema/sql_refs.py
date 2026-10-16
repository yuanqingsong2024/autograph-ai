"""从运行时代码的原始 SQL 字符串中静态提取表/列引用（尽力而为，QA R5 BUG-030）。

只分析 routers/services/repositories/core/middleware 下 .py 文件中的字符串常量（含 f-string 的常量部分）。
提取规则：
- 表：FROM / JOIN / INTO / UPDATE 后的标识符；
- 列：INSERT INTO t (c1, c2) 的列清单；UPDATE t SET c = ... 的被赋值列；
  单表 SELECT（无 JOIN、无子查询）的选择列表与 WHERE/ORDER BY 中的裸列名。
SQLite 系统表、CTE 名与明显非表的词会被忽略。
"""
from __future__ import annotations

import ast
import re
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[2]
SCAN_DIRS = ("routers", "services", "repositories", "core", "middleware")
SQL_HINT = re.compile(r"\b(SELECT|INSERT\s+INTO|UPDATE|DELETE\s+FROM)\b", re.I)
IDENT = r"[A-Za-z_][A-Za-z0-9_]*"
TABLE_RE = re.compile(rf"\b(?:FROM|JOIN|INTO|UPDATE)\s+[\"`]?({IDENT})[\"`]?", re.I)
INSERT_RE = re.compile(rf"INSERT\s+INTO\s+[\"`]?({IDENT})[\"`]?\s*\(([^)]*)\)", re.I | re.S)
UPDATE_RE = re.compile(rf"\bUPDATE\s+[\"`]?({IDENT})[\"`]?\s+SET\s+(.*?)(?:\bWHERE\b|$)", re.I | re.S)
IGNORE_TABLES = {
    "sqlite_master", "sqlite_sequence", "information_schema", "pg_catalog", "pg_tables", "dual",
    "select", "set", "the", "a", "an", "it", "this", "your", "where", "values", "generate_series",
    "pragma_table_info", "json_each", "lateral", "unnest",
}
SQL_WORDS = {
    "select", "distinct", "from", "where", "and", "or", "not", "null", "is", "as", "in", "like", "between",
    "order", "by", "group", "having", "limit", "offset", "desc", "asc", "case", "when", "then", "else", "end",
    "count", "sum", "avg", "min", "max", "coalesce", "ifnull", "date", "lower", "upper", "length", "substr",
    "true", "false", "current_timestamp", "exists", "cast", "integer", "text", "real", "distinct", "round",
    "abs", "nulls", "first", "last", "on", "conflict", "do", "nothing", "excluded", "returning", "over",
    "partition", "row_number", "strftime", "julianday", "datetime", "now", "interval", "escape", "all", "any",
    "trim", "replace", "instr", "total", "group_concat", "string_agg", "json", "float", "varchar", "numeric",
}


def _strings(path: Path):
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except (SyntaxError, UnicodeDecodeError):
        return
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            yield node.lineno, node.value
        elif isinstance(node, ast.JoinedStr):
            parts = [v.value if isinstance(v, ast.Constant) else " __expr__ " for v in node.values]
            yield node.lineno, "".join(parts)


def _cols(text: str):
    out = []
    for raw in text.split(","):
        name = raw.strip().strip('"`').split()[0] if raw.strip() else ""
        if re.fullmatch(IDENT, name) and name.lower() not in SQL_WORDS and not name.startswith("__"):
            out.append(name)
    return out


def _select_cols(sql: str):
    """单表 SELECT：返回 (table, [columns])；复杂语句返回 None。"""
    s = re.sub(r"'(?:[^']|'')*'", "''", sql)
    if re.search(r"\bJOIN\b|\(\s*SELECT\b|\bUNION\b|\bWITH\b|__expr__", s, re.I):
        return None
    m = re.search(rf"\bSELECT\s+(.*?)\s+FROM\s+({IDENT})(?:\s+(?:AS\s+)?({IDENT}))?(.*)$", s, re.I | re.S)
    if not m:
        return None
    sel, table, alias, rest = m.groups()
    if alias and alias.lower() in {"where", "order", "group", "limit", "having"}:
        rest, alias = f"{alias} {rest}", None
    cols = []
    for item in re.split(r",(?![^()]*\))", sel):
        item = item.strip()
        if not item or item == "*" or "(" in item:
            continue
        item = re.split(r"\s+(?:AS\s+)?", item, flags=re.I)[0]
        if alias and item.startswith(alias + "."):
            item = item[len(alias) + 1:]
        if re.fullmatch(IDENT, item) and item.lower() not in SQL_WORDS:
            cols.append(item)
    where = re.search(r"\bWHERE\b(.*?)(?:\bGROUP\b|\bORDER\b|\bLIMIT\b|$)", rest, re.I | re.S)
    if where:
        for c in re.findall(rf"\b({IDENT})\s*(?:=|<|>|<=|>=|!=|<>|\bIS\b|\bIN\b|\bLIKE\b)", where.group(1), re.I):
            if c.lower() not in SQL_WORDS:
                cols.append(c)
    return table, cols


def extract_refs():
    """返回 {table: {"cols": set, "where": [file:line]}}。"""
    refs: dict[str, dict] = {}
    for d in SCAN_DIRS:
        for path in (BACKEND / d).rglob("*.py"):
            rel = path.relative_to(BACKEND).as_posix()
            for lineno, s in _strings(path):
                if not SQL_HINT.search(s) or len(s) < 12:
                    continue
                if not re.search(r"\b(FROM|INTO|UPDATE)\b", s):  # 只看大写 SQL，避免自然语言误报
                    continue
                ctes = {m.lower() for m in re.findall(rf"\b({IDENT})\s+AS\s*\(", s, re.I)}
                where = f"{rel}:{lineno}"

                def add(t, cols=()):
                    if t.lower() in IGNORE_TABLES or t.lower() in ctes or t.startswith("__"):
                        return
                    e = refs.setdefault(t, {"cols": set(), "where": set()})
                    e["cols"].update(cols)
                    e["where"].add(where)

                for t in TABLE_RE.findall(s):
                    add(t)
                for t, cols in INSERT_RE.findall(s):
                    add(t, _cols(cols))
                for t, sets in UPDATE_RE.findall(s):
                    add(t, [c for c in re.findall(rf"({IDENT})\s*=", sets) if c.lower() not in SQL_WORDS])
                sel = _select_cols(s)
                if sel:
                    add(*sel)
    return refs


def missing_against(inspector, refs=None):
    refs = refs or extract_refs()
    tables = set(inspector.get_table_names())
    missing_tables, missing_cols = {}, {}
    for t, e in sorted(refs.items()):
        if t not in tables:
            missing_tables[t] = sorted(e["where"])
            continue
        have = {c["name"] for c in inspector.get_columns(t)}
        lack = sorted(c for c in e["cols"] if c not in have)
        if lack:
            missing_cols[t] = (lack, sorted(e["where"]))
    return missing_tables, missing_cols
