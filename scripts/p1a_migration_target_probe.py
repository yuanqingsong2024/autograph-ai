#!/usr/bin/env python3
"""编排方独立探针：迁移落库 URL 决策判据（⭐⭐ 不读被测者自己的 self_test）

背景（2026-10-31 编排方实跑取证）：
  `backend/alembic/env.py` 的数据库 URL 决策段里 `DATABASE_TYPE` 默认 `sqlite`，
  于是 `DATABASE_URL` 被完全忽略 —— 而 Railway 的 PostgreSQL add-on **只注入
  `DATABASE_URL`**（不保证有 `DATABASE_TYPE`）。
  ⇒ 生产 `alembic upgrade head` 会把迁移写进容器内一个 SQLite 文件，
    RC=0、log 全绿、**线上 schema 永远不变**，且没有任何错误信号。

本探针的定位：
  ⭐⭐ 这是【编排方自建】的独立复核探针，⭐⭐ **不读** `backend/alembic/env.py`
  自带的任何 `--self-test` / 自检输出，⭐⭐ 也**不 import** 它的任何符号。
  ⭐⭐ 做法：把 `env.py` 里那段 URL 决策源码【原样抽出来】在一个受控的
  namespace 里执行，⭐⭐ 然后断言最终 `DB_URL`。
  ⇒ ⭐⭐ 因此「被测者同时删判据又改期望值」的自证假绿在本探针上不可能发生。

被测行为（⭐⭐ 判据的权威定义）：
  A. 只给 `DATABASE_URL=postgresql://...`，**不给** `DATABASE_TYPE`
     ⇒ 必须解析成 postgres URL（⭐⭐ Railway 真实形态）
  B. 给 `DATABASE_TYPE=sqlite` ＋ postgres URL
     ⇒ 必须解析成 sqlite（⭐⭐ 本地开发语义不变，⭐⭐ 不得被"修坏"）
  C. 给 `DATABASE_TYPE=postgresql` ＋ postgres URL
     ⇒ 必须解析成 postgres URL
  D. 只给 `DATABASE_TYPE=postgresql`，无 URL
     ⇒ 走 `PG_*` 回退分支（⭐⭐ 仍须是 postgres）
  E. 什么都不给
     ⇒ sqlite（⭐⭐ 本地默认）

用法：
    python scripts/p1a_migration_target_probe.py           # 跑判据
    python scripts/p1a_migration_target_probe.py --json    # 机器可读

退出码：0 = 全部判据通过；1 = 有判据失败；2 = 无法取到被测行为（⭐⭐ 门禁必须红）
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

# ⭐⭐ 被测源码里 URL 决策段的两个锚点（⭐⭐ 抽段用）
SEG_START_MARKER = "# ── 数据库 URL 决策逻辑"
SEG_END_MARKER = "config.set_main_option"

# ⭐⭐ 假凭据：明显占位，⭐⭐ 不得含真实密钥
FAKE_PG_URL = "postgresql://probe_user:probe_pass@127.0.0.1:55432/probe_db"

# ⭐⭐ 判据表：(用例名, 环境变量, 期望判定, 说明)
CASES = [
    (
        "A_railway_only_database_url",
        {"DATABASE_URL": FAKE_PG_URL},
        "postgres",
        "Railway 真实形态：只注入 DATABASE_URL ⇒ 必须落 postgres",
    ),
    (
        "B_local_sqlite_wins",
        {"DATABASE_TYPE": "sqlite", "DATABASE_URL": FAKE_PG_URL},
        "sqlite",
        "本地开发语义不变：显式 DATABASE_TYPE=sqlite ⇒ 必须仍落 sqlite",
    ),
    (
        "C_explicit_postgresql",
        {"DATABASE_TYPE": "postgresql", "DATABASE_URL": FAKE_PG_URL},
        "postgres",
        "显式 DATABASE_TYPE=postgresql + URL ⇒ 必须落 postgres",
    ),
    (
        "D_postgresql_without_url",
        {"DATABASE_TYPE": "postgresql"},
        "postgres",
        "只有 DATABASE_TYPE=postgresql ⇒ 走 PG_* 回退 ⇒ 仍须是 postgres",
    ),
    (
        "E_default_is_sqlite",
        {},
        "sqlite",
        "什么都不给 ⇒ 本地默认 sqlite",
    ),
]


def _extract_decision_segment(env_py: Path) -> str:
    """从 env.py 里原样抽出 URL 决策段源码（⭐⭐ 不做任何改写）。"""
    src = env_py.read_text(encoding="utf-8")
    try:
        start = src.index(SEG_START_MARKER)
    except ValueError:
        # 锚点文案可能微调（⭐⭐ 允许换行注释的变体）
        m = re.search(r"#.*数据库 URL 决策逻辑", src)
        if not m:
            raise
        start = m.start()
    end = src.index(SEG_END_MARKER, start)
    return src[start:end]


ENV_KEYS = ("DATABASE_TYPE", "DATABASE_URL", "PG_HOST", "PG_PORT",
            "PG_USER", "PG_PASSWORD", "PG_DATABASE", "SQLITE_DATABASE_FILE")


def _resolve_via_public_entrypoint(env_vars: dict[str, str]) -> str | None:
    """⭐⭐ 首选路径：调【公共纯函数入口】。

    ⭐⭐ 被测者把决策逻辑抽成了单一事实源（`backend/core/db_url_resolution.py`
    的 `resolve_db_url`）⇒ ⭐⭐ 这里直接调它。
    ⭐⭐ ⚠️ 注意：⭐⭐ 调公共入口【不读被测者的 self_test / 断言期望值】，
    ⭐⭐ 所以「删判据又改期望值」的自证假绿在这里依然不可能发生。
    """
    module_path = REPO_ROOT / "backend" / "core" / "db_url_resolution.py"
    if not module_path.exists():
        return None
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    try:
        from backend.core.db_url_resolution import resolve_db_url  # type: ignore
    except Exception:
        return None

    saved: dict[str, str | None] = {}
    for key in ENV_KEYS:
        saved[key] = os.environ.get(key)
        os.environ.pop(key, None)
    os.environ.update(env_vars)
    try:
        url, _chosen = resolve_db_url(
            database_type=os.environ.get("DATABASE_TYPE"),
            database_url=os.environ.get("DATABASE_URL", ""),
            sqlite_database_file=os.environ.get("SQLITE_DATABASE_FILE", ""),
            repo_dir=str(REPO_ROOT),
            pg_host=os.environ.get("PG_HOST", "localhost"),
            pg_port=os.environ.get("PG_PORT", "5432"),
            pg_user=os.environ.get("PG_USER", "postgres"),
            pg_password=os.environ.get("PG_PASSWORD", "postgres"),
            pg_database=os.environ.get("PG_DATABASE", "autograph"),
        )
        return str(url)
    finally:
        for key, value in saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


def resolve_db_url(env_vars: dict[str, str], env_py: Path | None = None) -> str:
    """返回被测逻辑算出的 DB_URL。

    ⭐⭐ 两条取值路径（⭐⭐ 都不读被测者的 self_test）：
      ① 公共纯函数入口 `backend/core/db_url_resolution.resolve_db_url`（⭐⭐ 首选）
      ② 兜底：把 `env.py` 里 URL 决策段源码原样抽出 exec（⭐⭐ 决策逻辑仍内联时的旧形态）
    """
    via_entry = _resolve_via_public_entrypoint(env_vars)
    if via_entry is not None:
        return via_entry

    env_py = env_py or (REPO_ROOT / "backend" / "alembic" / "env.py")
    segment = _extract_decision_segment(env_py)

    # ⭐⭐ 保存并清掉相关环境变量，⭐⭐ 保证每个用例从干净状态起算
    saved: dict[str, str | None] = {}
    for key in ENV_KEYS:
        saved[key] = os.environ.get(key)
        os.environ.pop(key, None)
    os.environ.update(env_vars)
    try:
        ns: dict[str, object] = {"os": os, "REPO_DIR": REPO_ROOT}
        if str(REPO_ROOT) not in sys.path:
            sys.path.insert(0, str(REPO_ROOT))
        exec(compile(segment, "env.py-url-decision", "exec"), ns)  # noqa: S102
        return str(ns["DB_URL"])
    finally:
        for key, value in saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


def _kind_of(db_url: str) -> str:
    if db_url.startswith("postgresql://") or db_url.startswith("postgres://"):
        return "postgres"
    if db_url.startswith("sqlite:"):
        return "sqlite"
    return "unknown"


def run_cases() -> list[dict[str, object]]:
    env_py = REPO_ROOT / "backend" / "alembic" / "env.py"
    results: list[dict[str, object]] = []
    for name, env_vars, expected, note in CASES:
        try:
            db_url = resolve_db_url(env_vars, env_py)
        except Exception as exc:  # ⭐⭐ 取不到被测行为 ⇒ 该用例判失败
            results.append({
                "case": name, "expected": expected, "actual": "ERROR",
                "ok": False, "note": note,
                "error": f"{type(exc).__name__}: {exc}",
            })
            continue
        actual = _kind_of(db_url)
        # ⭐⭐ 额外核对：postgres 用例必须真的指向 postgres，⭐⭐ 且 URL 不为空
        ok = actual == expected
        results.append({
            "case": name, "expected": expected, "actual": actual,
            "ok": ok, "note": note, "db_url": db_url,
        })
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="迁移落库 URL 决策判据（独立探针）")
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    args = parser.parse_args()

    results = run_cases()
    passed = sum(1 for r in results if r["ok"])

    if args.json:
        print(json.dumps({"passed": passed, "total": len(results),
                          "results": results}, ensure_ascii=False, indent=2))
    else:
        print("【迁移落库 URL 决策判据】（编排方独立探针 · 不读被测者 self_test）")
        for r in results:
            mark = "✅" if r["ok"] else "❌"
            line = f"  {mark} {r['case']}: 期望={r['expected']} 实际={r['actual']}"
            if not r["ok"] and r.get("error"):
                line += f"  ({r['error']})"
            print(line)
        print(f"  —— {passed}/{len(results)} 通过")

    # ⭐⭐ 全过才 0；⭐⭐ 有失败 ⇒ 1；⭐⭐ 连被测行为都取不到 ⇒ 2
    if passed == len(results):
        return 0
    if any(r["actual"] == "ERROR" for r in results):
        return 2
    return 1


if __name__ == "__main__":
    sys.exit(main())
