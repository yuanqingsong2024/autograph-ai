"""BUG-040 回归：运行时代码不得再引用单数表 generated_content（SQL）。"""
import ast
import re
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[2]
SCAN = ("routers", "services", "repositories", "core", "middleware", "models")
# SQL 中的表名（排除 Python 变量名 generated_content = ...）
TABLE = re.compile(r"\b(?:FROM|INTO|UPDATE|JOIN)\s+generated_content\b(?!s)", re.I)
# 字符串里单独出现的表字面量（INSERT INTO ... 已由上面覆盖；再抓 `generated_content` 作为唯一表名）
BARE = re.compile(r"""['"`]generated_content['"`]""")


def test_no_singular_generated_content_sql():
    bad = []
    for d in SCAN:
        for p in (BACKEND / d).rglob("*.py"):
            try:
                tree = ast.parse(p.read_text(encoding="utf-8"))
            except (SyntaxError, UnicodeDecodeError):
                continue
            for n in ast.walk(tree):
                if isinstance(n, ast.Constant) and isinstance(n.value, str):
                    if TABLE.search(n.value) or (
                        BARE.search(n.value) and "generated_contents" not in n.value
                        and "legacy" not in n.value.lower()
                    ):
                        bad.append(f"{p.relative_to(BACKEND)}:{n.lineno}")
    assert not bad, bad
