#!/usr/bin/env python3
"""第 ⑫ 道门禁：历史库自愈契约（`ensure_schema` 返回值语义）检查。

为什么必须有这道（指挥官 2026-10-28 实跑取证，§110.1）：
- P2 批次 2「丙」修复了一个**生产级缺陷**：历史库 `saved_keywords` 表缺
  `organization_id` 列 → 4 个使用点报 `OperationalError: no such column`
  （`routers/seo_keywords.py:35/:56/:79` + `services/resource_quota.py:444`）
  → Daniel 定的 free 档「5 关键词追踪」硬指标**无法计量**；
- 自愈实现在 `backend/core/schema_bootstrap.py` 的 `ensure_schema(conn) -> list[str]`；
- ⭐⭐⭐ **契约的关键语义 = 「返回值空列表 = 无需变更」** —— 这是**幂等判据**，
  也是**「自愈有没有真的跑」的唯一可观测信号**。一旦这个语义被破坏
  （比如有人改成永远返回空列表、或返回 bool、或吞掉 DDL），
  历史库会**静默不再自愈** → 缺陷复发且**没有任何报错**。

⭐⭐⭐⭐⭐ 判据设计（★ 与第 ⑪ 道同源的方法论，§100.2）：
- ⛔⛔⛔ **禁源码文本包含式判据**（如「文件里必须出现 ADD COLUMN」）
  —— 那只能证明「写过这行字」，**不能证明「真的执行了 DDL」**；
  ⭐⭐⭐ 而且源码扫描型判据**会命中 docstring 里的散文**
  （教训：§「PRAGMA 散文假阳性」——「禁 PRAGMA」的说明被当成了违反规则）。
- ⛔⛔⛔ **禁只做「函数存在 + 签名对」的静态判据** —— 那同样证明不了行为。
- ✅ **唯一正确判据 = 【行为判定】**：
  1. 造一个**真的缺列**的历史库（SQLite，表存在但无 `organization_id`）；
  2. 跑真实 `ensure_schema(conn)` → 断言返回**非空**且**含 ADD COLUMN**；
     （⭐ 这一条证明「真执行了 DDL」而不是「表碰巧有列」）
  3. 再跑一次 → 断言返回**空列表**（⭐ 幂等）
  4. 断言该历史库的 `alembic_version` **未被改动**（自愈不越权）
  5. 断言该历史库的 `saved_keywords` 表**已含** `organization_id` 列（自愈生效）

⭐⭐⭐⭐⭐ **「造一个就是违规的隔离 app/库」是本脚本的自我证明机制**：
- ⭐ 变异 A：把副本里的 `ensure_schema` 改成**永远返回空列表**（吞掉 DDL）
  → 门禁必须转红（判据 2 失败）
- ⭐ 变异 B：把副本里的 `ensure_schema` 改成**只查列不执行 DDL**
  → 门禁必须转红（判据 2 失败）
- ⭐ 变异 C：把副本里的 `ensure_schema` 改成**会动 `alembic_version`**
  → 门禁必须转红（判据 4 失败）
- ⭐ 还原后必须回绿。

⚠️ 失败路径自测（★ 硬约束，技能 gate-script-self-test-safety）：
- **绝不允许修改工作区文件**做变异 → 复制到临时目录副本再变异。
- 双向自测：① 注入违规 → 必须转红 ② 还原 → 必须回绿。
- ⛔ 副本变异**只改副本**，工作区文件**全程 md5 校验**。

用法：
    python scripts/p1a_schema_bootstrap_check.py          # 检查当前仓库
    python scripts/p1a_schema_bootstrap_check.py --self-test  # 双向变异自测
"""

from __future__ import annotations

import hashlib
import importlib
import os
import shutil
import sqlite3
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"

# ⭐ 自愈目标表与列（与 `backend/core/schema_bootstrap.py` 的 `_REQUIRED_COLUMNS` 对应）
TARGET_TABLE = "saved_keywords"
TARGET_COLUMN = "organization_id"

# ⭐ 被检查的实现模块（真实生产实现）
IMPL_MODULE = "backend.core.schema_bootstrap"
IMPL_ATTR = "ensure_schema"


def _md5(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def _make_legacy_db(db_path: Path) -> None:
    """造一个「历史库」：表存在，但**没有** `organization_id` 列。

    ⭐ 同时放一条 `alembic_version`（值随意）→ 用来验证「自愈不动 alembic_version」。
    """
    conn = sqlite3.connect(str(db_path))
    try:
        cur = conn.cursor()
        cur.execute(
            f"CREATE TABLE {TARGET_TABLE} ("
            "id INTEGER PRIMARY KEY, "
            "user_id INTEGER, "
            "keyword TEXT)"
        )
        # ⭐ alembic_version 表也要造（否则「自愈不动 alembic_version」这条判据无从验）
        cur.execute("CREATE TABLE alembic_version (version_num VARCHAR(32) NOT NULL)")
        cur.execute("INSERT INTO alembic_version (version_num) VALUES ('p1a_publish_batch_id_v1')")
        conn.commit()
    finally:
        conn.close()


def _columns(db_path: Path) -> set[str]:
    conn = sqlite3.connect(str(db_path))
    try:
        cur = conn.cursor()
        cur.execute(f"PRAGMA table_info({TARGET_TABLE})")
        return {r[1] for r in cur.fetchall()}
    finally:
        conn.close()


def _alembic_version(db_path: Path) -> str:
    conn = sqlite3.connect(str(db_path))
    try:
        cur = conn.cursor()
        try:
            cur.execute("SELECT version_num FROM alembic_version LIMIT 1")
            row = cur.fetchone()
        except sqlite3.OperationalError:
            return "<无 alembic_version 表>"
        return str(row[0]) if row else "<空>"
    finally:
        conn.close()


def _load_impl(repo_root: Path):
    """从**指定仓库根**加载真实实现的 `ensure_schema`。

    ⭐ `repo_root` 可指向副本 → 这是「副本变异」能生效的关键
    （否则 import 到的是已缓存的本机模块）。
    """
    # ⭐ 必须把 repo_root 放到 sys.path 最前，并清掉相关模块缓存
    for name in list(sys.modules):
        if name == "backend" or name.startswith("backend."):
            del sys.modules[name]
    repo_str = str(repo_root)
    if repo_str in sys.path:
        sys.path.remove(repo_str)
    sys.path.insert(0, repo_str)
    mod = importlib.import_module(IMPL_MODULE)
    return getattr(mod, IMPL_ATTR)


def _restore_sys_path(original: list[str]) -> None:
    sys.path[:] = original


def _check_once(repo_root: Path) -> list[str]:
    """在 `repo_root` 下跑一遍完整行为判定，返回失败项列表（空 = 通过）。"""
    fails: list[str] = []
    tmpdir = Path(tempfile.mkdtemp(prefix="ag-gate12-"))
    original_path = list(sys.path)
    try:
        db_path = tmpdir / "legacy.db"
        _make_legacy_db(db_path)

        # ⭐ 前置：确认历史库真的缺列（否则下面的断言就是空转）
        pre_cols = _columns(db_path)
        if TARGET_COLUMN in pre_cols:
            fails.append(f"❌ 前置失败：造出的历史库本应缺 {TARGET_COLUMN}，但列已存在")
            return fails
        pre_alembic = _alembic_version(db_path)

        try:
            ensure_schema = _load_impl(repo_root)
        except Exception as exc:  # noqa: BLE001
            fails.append(f"❌ 无法加载 {IMPL_MODULE}.{IMPL_ATTR}：{type(exc).__name__}: {exc}")
            return fails

        # ⭐ 判据 1：函数可调用且接受一个连接
        from sqlalchemy import create_engine

        engine = create_engine(f"sqlite:///{db_path}")
        try:
            with engine.begin() as conn:
                applied = ensure_schema(conn)
        except Exception as exc:  # noqa: BLE001
            fails.append(
                f"❌ ensure_schema 执行抛异常：{type(exc).__name__}: {exc}"
            )
            return fails
        finally:
            engine.dispose()

        # ⭐ 判据 2：返回非空且含 ADD COLUMN（⭐ 证明「真执行了 DDL」）
        if not isinstance(applied, list):
            fails.append(
                f"❌ 返回值类型应为 list[str]，实际为 {type(applied).__name__}：{applied!r}"
            )
        elif not applied:
            fails.append(
                "❌ 缺列历史库上返回了空列表 —— ⭐ 自愈【没有真正执行 DDL】（"
                "或被静默吞掉）→ 历史库缺陷会复发且无任何报错"
            )
        else:
            joined = " | ".join(str(x) for x in applied)
            if "ADD COLUMN" not in joined.upper():
                fails.append(f"❌ 返回值未描述 ADD COLUMN 操作：{joined!r}")
            if TARGET_COLUMN not in joined:
                fails.append(f"❌ 返回值未提及目标列 {TARGET_COLUMN}：{joined!r}")

        # ⭐ 判据 3：列确实已被加上（自愈生效）
        post_cols = _columns(db_path)
        if TARGET_COLUMN not in post_cols:
            fails.append(
                f"❌ 历史库执行后仍缺 {TARGET_COLUMN} 列 —— ⭐ 自愈未生效"
            )

        # ⭐ 判据 4：alembic_version 未被改动（自愈不越权）
        post_alembic = _alembic_version(db_path)
        if post_alembic != pre_alembic:
            fails.append(
                f"❌ 自愈改动了 alembic_version：{pre_alembic!r} → {post_alembic!r}"
                " ⭐ 自愈只管缺列，迁移是 alembic 的职责"
            )

        # ⭐ 判据 5：幂等（二次调用必须返回空列表）
        engine2 = create_engine(f"sqlite:///{db_path}")
        try:
            with engine2.begin() as conn:
                applied2 = ensure_schema(conn)
        except Exception as exc:  # noqa: BLE001
            fails.append(f"❌ 二次 ensure_schema 抛异常：{type(exc).__name__}: {exc}")
            applied2 = None
        finally:
            engine2.dispose()
        if applied2 is not None:
            if not isinstance(applied2, list):
                fails.append(
                    f"❌ 二次返回值类型应为 list[str]，实际为 {type(applied2).__name__}"
                )
            elif applied2:
                fails.append(
                    f"❌ 二次调用应返回空列表（幂等），实际返回 {applied2!r}"
                    " ⭐ 不幂等 → 每次启动都会重复执行 DDL"
                )
    finally:
        _restore_sys_path(original_path)
        shutil.rmtree(tmpdir, ignore_errors=True)
    return fails


def _self_test() -> int:
    """双向变异自测（★ 绝不动工作区文件）。

    ⭐ 每个变异都在**临时副本**里做，且每个副本只改**副本内**的那一个文件。
    ⭐ 变异用例必须「就是违规」—— 否则证明不了门禁有效。
    """
    impl_path = BACKEND / "core" / "schema_bootstrap.py"
    if not impl_path.exists():
        print(f"❌ 找不到实现文件：{impl_path}")
        return 1

    work_md5 = _md5(impl_path)
    work_bytes = impl_path.read_bytes()

    mutations = [
        (
            "变异 A：ensure_schema 永远返回空列表（吞掉 DDL）",
            'return applied',
            'return []  # MUTATION-A: 吞掉 DDL',
        ),
        (
            "变异 B：只查列不执行 DDL（applied 不记录）",
            "applied.append(ddl)",
            "pass  # MUTATION-B: 不执行也不记录",
        ),
        (
            "变异 C：篡改 alembic_version（自愈越权）",
            "applied.append(ddl)",
            "conn.execute(text('UPDATE alembic_version SET version_num = \"mutated\"'))"
            "  # MUTATION-C\n            applied.append(ddl)",
        ),
    ]

    failures: list[str] = []
    for label, old, new in mutations:
        tmp_root = Path(tempfile.mkdtemp(prefix="ag-gate12-mut-"))
        try:
            repo = tmp_root / "repo"
            shutil.copytree(ROOT, repo, ignore=shutil.ignore_patterns(
                ".git", "node_modules", "__pycache__", "venv", ".pytest_cache"
            ))
            mpath = repo / "backend" / "core" / "schema_bootstrap.py"
            text = mpath.read_text()
            if old not in text:
                failures.append(f"❌ {label}：副本里找不到变异锚点 {old!r}（实现已变，判据需更新）")
                continue
            mpath.write_text(text.replace(old, new, 1))

            fails = _check_once(repo)
            if fails:
                print(f"✅ 变异被捕获：{label}")
                for f in fails:
                    print(f"    {f}")
            else:
                failures.append(
                    f"❌ 变异【未被捕获】（门禁对它无效 = 假护栏）：{label}"
                )
        finally:
            shutil.rmtree(tmp_root, ignore_errors=True)

    # ⭐ 基线：真实工作区必须绿
    base_fails = _check_once(ROOT)
    if base_fails:
        failures.append("❌ 基线（真实工作区）不通过：")
        failures.extend("    " + f for f in base_fails)
    else:
        print("✅ 基线（真实工作区）通过 → 门禁在正确实现上是绿的")

    # ⭐ 工作区未被污染
    if _md5(impl_path) != work_md5 or impl_path.read_bytes() != work_bytes:
        failures.append("❌ 工作区实现文件被改动（自测绝不允许污染工作区）")
    else:
        print("✅ 工作区实现文件 md5 一致 → 自测零污染")

    if failures:
        print()
        for f in failures:
            print(f)
        print(f"\n❌ 自测失败：{len(failures)} 项")
        return 1
    print("\n✅ 自测通过：3 个变异全部被捕获，基线绿，工作区零污染")
    return 0


def main() -> int:
    if "--self-test" in sys.argv:
        return _self_test()

    fails = _check_once(ROOT)
    if fails:
        print(f"❌ 历史库自愈契约检查失败：{len(fails)} 项")
        for f in fails:
            print(f"    {f}")
        return 1
    print("✅ 历史库自愈契约检查通过（自愈生效 / 返回值非空 / 幂等 / alembic_version 未动）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
