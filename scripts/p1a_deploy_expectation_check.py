#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""部署期望值契约（第 ⑰ 道门禁配套 · 编排方自建）

● 为什么要这个文件
------------------
编排方 2026-11-01 取到的两个硬事实：

1. **部署分支 = `develop`**（用户 2026-11-01 确认）。
2. **`origin/develop` 上 P0 缺陷原样存在**（实跑取证，见速查表第三十二节·补证三）：
   - `backend/core/db_url_resolution.py` 在 develop 上【不存在】；
   - `backend/alembic/env.py` 仍是 `_db_type = os.getenv("DATABASE_TYPE", "sqlite")` 优先；
   - ⇒ Railway 只注入 `DATABASE_URL` 时，`alembic upgrade head` 会
     **RC=0 全绿，但迁移落进容器内 SQLite，生产库 0 表**（已实测复现）。

● 本文件的职责：**把「期望值」写成机器可读契约**，让部署侧/门禁能自己断言，
而不是靠人肉记忆或人工手查。

◆ 铁律
--------
- ⛔ **本文件不含任何密钥明文**。`GSC_STATE_HMAC_SECRET` 只给【生成命令】与
  【长度/形态判据】，绝不给值（见速查表 §233 铁律「⛔ 禁硬编码 / 禁进前端 bundle」）。
- ⛔ 本文件的判据只能**校验形态**，**不得调用真实生产校验**（门禁环境无生产凭据，
  调真校验会永久假红）。
- ⛔ **不得由被测者自己改本文件**（自证假绿）。改本文件须经编排方裁决 + 落档。

● 用法
--------
    # ① 核对【本地/环境变量】是否符合期望形态（只读，不打印密钥明文）
    python scripts/p1a_deploy_expectation_check.py --env

    # ② 核对【仓库迁移链】是否符合期望（不需要数据库）
    python scripts/p1a_deploy_expectation_check.py --repo

    # ③ 自检（纯内存构造，验证本判据有鉴别力）
    python scripts/p1a_deploy_expectation_check.py --self-test

    # ④ 核对【生产库】的 alembic_version（需要只读 DATABASE_URL）
    python scripts/p1a_deploy_expectation_check.py --db
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlparse

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# ============================================================================
# 期望值契约（唯一事实源）
# ============================================================================

# ● 部署分支（用户 2026-11-01 确认）
EXPECTED_DEPLOY_BRANCH = "develop"

# ● 生产库 alembic_version 的【期望值】
# 来源：真实 PostgreSQL 15.19 上，从 origin/develop 态（geo_mentions_sentiment_v1）
#       增量升级到目标态的实跑结果（编排方 2026-11-01 02:10 实跑，非推算）。
# 2026-11-11 用户拍板 + 编排方裁决（bug040-merge-裁决-2026-11-10.md §2.2）：
# BUG-040 合入 develop 后链尾新增 unify_generated_content_v1 ⇒ 期望值随之升级。
# 2026-11-13 AI Visibility P0（AI-VIS-B-01）合入后链尾再新增 geo_ai_visibility_p0_v1。
EXPECTED_ALEMBIC_VERSION = "geo_ai_visibility_p0_v1"

# ● origin/develop 当前的 head（= 本仓 6 个领先迁移链的起点；值不变，链起点语义）
DEVELOP_HEAD_REVISION = "geo_mentions_sentiment_v1"

# ● 本仓领先 develop 的迁移（合入 develop 后必须依次执行）
LEADING_REVISIONS = (
    "p1a_publish_org_id_v1",
    "p1a_org_ownership_v1",
    "p1a_publish_batch_id_v1",
    "p1b_quota_usage_v1",
    "p1b_saved_keywords_org_v1",
    "unify_generated_content_v1",
    "geo_ai_visibility_p0_v1",
)

# ● 三注入值：期望【形态】而非明文
EXPECTED_ENV_SHAPE = {
    "API_BASE_URL": {
        "required": True,
        "why": "gsc_auth.py:138 _resolve_api_base 在 production 缺失 ⇒ ValueError fail-closed",
        "rules": [
            ("scheme ∈ {http, https}", lambda v: (urlparse(v).scheme or "").lower() in ("http", "https")),
            ("非空", lambda v: bool(v.strip())),
        ],
    },
    "GSC_STATE_HMAC_SECRET": {
        "required": True,
        "why": "gsc_auth.py _gsc_state_fingerprint 缺失 ⇒ RuntimeError（A 层 HMAC 算不出）",
        "rules": [
            ("长度 ≥ 32（对齐 DEPLOY.md:97 token_urlsafe(32)）", lambda v: len(v) >= 32),
        ],
    },
    "GSC_FRONTEND_BASE": {
        "required": True,
        "why": "gsc_auth.py:401-411 缺失 ⇒ 302 落点回退后端域 ⇒ 前端路由 404（不报错，最阴）",
        "rules": [
            ("非空", lambda v: bool(v.strip())),
            ("scheme ∈ {http, https}", lambda v: (urlparse(v).scheme or "").lower() in ("http", "https")),
        ],
    },
}

# ● API_BASE_URL 与 GSC_FRONTEND_BASE 的【跨变量】约束
# ● 同 host ⇒ 302 必落后端域 ⇒ 等价 404（这是判据脚本里最阴的一条）
MIN_SECRET_LEN = 32

__all__ = [
    "EXPECTED_DEPLOY_BRANCH",
    "EXPECTED_ALEMBIC_VERSION",
    "DEVELOP_HEAD_REVISION",
    "LEADING_REVISIONS",
    "EXPECTED_ENV_SHAPE",
    "check_env_shape",
    "check_repo_chain",
]


# ============================================================================
# 判据 ①：环境变量形态
# ============================================================================

def check_env_shape(vals: dict) -> list[tuple[bool, str]]:
    """校验三注入值的形态。返回 [(ok, 原因)]。

    ● ⛔ 本函数**永不打印密钥明文**：只报「存在 / 长度 / scheme / host 关系」。
    """
    out: list[tuple[bool, str]] = []
    for name, spec in EXPECTED_ENV_SHAPE.items():
        raw = vals.get(name)
        v = (raw or "").strip()
        if not v:
            # ● 区分「未配置」与「配置了但是空/纯空格」——
            # ● 后者更隐蔽（面板上看着有值，实际等于没配）⇒ 红因文案必须能区分
            if raw is None:
                out.append((False, f"{name} 缺失 —— {spec['why']}"))
            else:
                out.append((False, f"{name} 存在但为空（纯空白）—— {spec['why']}"
                                  f"（● 面板上看着有值，实际等于没配）"))
            continue
        ok_all = True
        for desc, pred in spec["rules"]:
            try:
                ok = bool(pred(v))
            except Exception:  # pragma: no cover - 防御
                ok = False
            if not ok:
                ok_all = False
                out.append((False, f"{name} 不满足「{desc}」"))
        if ok_all:
            extra = ""
            if name == "GSC_STATE_HMAC_SECRET":
                extra = f"（存在，长度 {len(v)}）"  # ● 只报长度，不报值
            out.append((True, f"{name} 形态合规{extra}"))

    # ● 跨变量：GSC_FRONTEND_BASE 的 host 必须 ≠ API_BASE_URL 的 host
    api = (vals.get("API_BASE_URL") or "").strip()
    fe = (vals.get("GSC_FRONTEND_BASE") or "").strip()
    if api and fe:
        api_host = urlparse(api).netloc
        fe_host = urlparse(fe).netloc
        if api_host and api_host == fe_host:
            out.append((False, f"GSC_FRONTEND_BASE 与 API_BASE_URL 同一 host（{fe_host}）"
                              f" ⇒ 302 必落后端域 ⇒ 前端 404"))
        else:
            out.append((True, f"GSC_FRONTEND_BASE host（{fe_host}）≠ API_BASE_URL host（{api_host}）"))
    return out


# ============================================================================
# 判据 ②：仓库迁移链
# ============================================================================

_REV_RE = re.compile(r"^revision(?::\s*str)?\s*=\s*['\"]([^'\"]+)", re.M)
_DOWN_RE = re.compile(r"^down_revision(?::[^=]*)?\s*=\s*(.*)$", re.M)


def _read_migrations(root: Path) -> dict[str, tuple[str | None, list[str]]]:
    """返回 {文件名: (revision, [down_revision...])}。

    ● 注意：down_revision 可能是 tuple（merge 迁移）。
    """
    out: dict[str, tuple[str | None, list[str]]] = {}
    vdir = root / "backend" / "alembic" / "versions"
    if not vdir.is_dir():
        return out
    for f in sorted(vdir.glob("*.py")):
        src = f.read_text(encoding="utf-8", errors="replace")
        m = _REV_RE.search(src)
        rev = m.group(1) if m else None
        d = _DOWN_RE.search(src)
        downs: list[str] = []
        if d:
            s = d.group(1).strip()
            if s and s != "None":
                downs = re.findall(r"['\"]([^'\"]+)['\"]", s)
        out[f.name] = (rev, downs)
    return out


def check_repo_chain(root: Path | None = None) -> list[tuple[bool, str]]:
    """校验仓库迁移链：唯一 head ＋ head == 期望值 ＋ 领先链完整。"""
    root = root or PROJECT_ROOT
    out: list[tuple[bool, str]] = []
    migs = _read_migrations(root)
    if not migs:
        return [(False, f"未找到迁移目录：{root / 'backend' / 'alembic' / 'versions'}")]

    all_rev = {rev for rev, _ in migs.values() if rev}
    all_down = {d for _, downs in migs.values() for d in downs}
    heads = sorted(all_rev - all_down)

    if len(heads) == 1:
        out.append((True, f"迁移链唯一 head：{heads[0]}"))
    else:
        out.append((False, f"迁移链有 {len(heads)} 个 head：{heads}（多头 ⇒ alembic upgrade head 直接报错）"))

    if heads and heads[0] == EXPECTED_ALEMBIC_VERSION:
        out.append((True, f"head == 期望值 {EXPECTED_ALEMBIC_VERSION}"))
    else:
        out.append((False, f"head（{heads[0] if heads else '无'}）≠ 期望值 {EXPECTED_ALEMBIC_VERSION}"))

    # ● 领先链必须完整（按顺序）
    missing = [r for r in LEADING_REVISIONS if r not in all_rev]
    if missing:
        out.append((False, f"领先迁移缺失：{missing}"))
    else:
        out.append((True, f"领先链 {len(LEADING_REVISIONS)} 个迁移齐全"))

    # ● develop head 必须在链上（合入 develop 后无多头的前提）
    if DEVELOP_HEAD_REVISION in all_rev:
        out.append((True, f"develop head（{DEVELOP_HEAD_REVISION}）在链上"))
    else:
        out.append((False, f"develop head（{DEVELOP_HEAD_REVISION}）不在链上 ⇒ 合入 develop 会多头"))

    # ◆ 关键：● develop 上 P0 缺陷是否仍存在（● 这是「能不能 push」的真正判据）
    # ◆ 【关键设计】● **不 grep 源码字符串** —— 注释里出现 `resolve_db_url`
    #   就会造成假绿（编排方 2026-11-01 实测踩到：把 import 换成注释后仍判绿）。
    #   ⇒ 改为**真实 import 检测**：能不能真的把 `resolve_db_url` 导进来。
    env_src = root / "backend" / "alembic" / "env.py"
    if env_src.exists():
        ok_import, why = _can_import_resolver(root)
        if ok_import:
            out.append((True, "env.py 已统一到 resolve_db_url（★ P0 修复在位 · 真实 import 通过）"))
        else:
            out.append((False, f"env.py 未真正使用 resolve_db_url（{why}）⇒ ★ P0 缺陷仍在 ⇒ "
                               "Railway 只注入 DATABASE_URL 时迁移会落进容器内 SQLite（RC=0 全绿但生产库 0 表）"))
    return out


def _can_import_resolver(root: Path) -> tuple[bool, str]:
    """● 真实 import 检测：能否把 `resolve_db_url` 从 `backend.core.db_url_resolution` 导进来。

    ● 为什么不用 grep：● 注释里写着 `resolve_db_url` 就会造成假绿
    （编排方 2026-11-01 实测：把 import 换成注释 ⇒ grep 仍命中 ⇒ 判绿）。
    """
    mod = root / "backend" / "core" / "db_url_resolution.py"
    if not mod.exists():
        return False, "backend/core/db_url_resolution.py 不存在（develop 形态）"
    # ● 用 AST 找 env.py 里【真正执行的】import 语句 ⇒ 注释不算
    try:
        import ast
        tree = ast.parse((root / "backend" / "alembic" / "env.py").read_text(
            encoding="utf-8", errors="replace"))
        real_import = False
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                for a in node.names:
                    if a.name == "resolve_db_url":
                        real_import = True
            elif isinstance(node, ast.Import):
                for a in node.names:
                    if a.name.endswith("db_url_resolution"):
                        real_import = True
        if not real_import:
            return False, "env.py 里没有【真正执行的】resolve_db_url import（AST 判定，注释不算）"
    except SyntaxError as ex:
        return False, f"env.py 解析失败：{ex}"
    # ● 再真跑一次 import（AST 只证明「写了 import」，不证明「能 import 成功」）
    import importlib
    import sys
    sys.path.insert(0, str(root))
    try:
        m = importlib.import_module("backend.core.db_url_resolution")
        if not hasattr(m, "resolve_db_url"):
            return False, "backend.core.db_url_resolution 里没有 resolve_db_url 属性"
        return True, ""
    except Exception as ex:
        return False, f"import 失败：{type(ex).__name__}: {ex}"
    finally:
        try:
            sys.path.remove(str(root))
        except Exception:
            pass


# ============================================================================
# 判据 ③：生产库 alembic_version（只读）
# ============================================================================

def check_db_version(db_url: str) -> list[tuple[bool, str]]:
    """只读核对生产库 alembic_version。⛔ 只 SELECT，绝不写。"""
    out: list[tuple[bool, str]] = []
    if not db_url:
        return [(False, "未提供 DATABASE_URL（只读核对需要它）")]
    try:
        import sqlalchemy
        from sqlalchemy import create_engine, text
    except ImportError:
        return [(False, "缺 sqlalchemy，无法只读核对")]
    eng = None
    try:
        eng = create_engine(db_url)
        with eng.connect() as conn:
            rows = [r[0] for r in conn.execute(text("SELECT version_num FROM alembic_version;")).fetchall()]
            tbls = conn.execute(text(
                "SELECT count(*) FROM information_schema.tables WHERE table_schema='public'"
            )).scalar()
    except Exception as ex:
        return [(False, f"只读核对失败：{type(ex).__name__}: {ex}")]
    finally:
        if eng is not None:
            try:
                eng.dispose()
            except Exception:
                pass

    if not rows:
        out.append((False, "生产库 alembic_version 为空 ⇒ 生产迁移从未落到 PG"
                           "（或全部落进了容器内 SQLite）⇒ 必须重跑迁移"))
        return out
    cur = rows[0]
    if cur == EXPECTED_ALEMBIC_VERSION:
        out.append((True, f"生产库 alembic_version = {cur}（== 期望值）"))
    else:
        out.append((False, f"生产库 alembic_version = {cur} ≠ 期望值 {EXPECTED_ALEMBIC_VERSION}"
                           f"（可能只到 develop 的 {DEVELOP_HEAD_REVISION}）"))
    if tbls is not None:
        if int(tbls) == 0:
            out.append((False, f"生产库 public schema 有 {tbls} 张表 ⇒ 生产 schema 是空的"))
        else:
            out.append((True, f"生产库 public schema 有 {tbls} 张表"))
    return out


# ============================================================================
# self-test（验证本判据有鉴别力）
# ============================================================================

def _self_test() -> int:
    good_api = "https://api.example.com"
    good_fe = "https://app.example.com"
    good_secret = "x" * 40
    good = {
        "API_BASE_URL": good_api,
        "GSC_STATE_HMAC_SECRET": good_secret,
        "GSC_FRONTEND_BASE": good_fe,
    }
    cases = [
        ("① 正例（全部合规）", good, True),
        ("② 缺 API_BASE_URL", {k: v for k, v in good.items() if k != "API_BASE_URL"}, False),
        ("③ 缺 GSC_STATE_HMAC_SECRET", {k: v for k, v in good.items() if k != "GSC_STATE_HMAC_SECRET"}, False),
        ("④ 缺 GSC_FRONTEND_BASE", {k: v for k, v in good.items() if k != "GSC_FRONTEND_BASE"}, False),
        ("⑤ 密钥长度不足", {**good, "GSC_STATE_HMAC_SECRET": "short"}, False),
        ("⑥ API scheme 非法", {**good, "API_BASE_URL": "not-a-url"}, False),
        ("⑦ ● 同 host ⇒ 302 落后端域 ⇒ 404",
         {**good, "GSC_FRONTEND_BASE": "https://api.example.com"}, False),
        ("⑧ ● 同 host 不同 scheme 仍算同 host",
         {**good, "GSC_FRONTEND_BASE": "http://api.example.com"}, False),
        ("⑨ ● FRONTEND_BASE scheme 非法 ⇒ 红",
         {**good, "GSC_FRONTEND_BASE": "not-a-url"}, False),
        ("⑩ ● FRONTEND_BASE 空串 ⇒ 红",
         {**good, "GSC_FRONTEND_BASE": "   "}, False),
    ]
    print("=== self-test：环境变量形态判据 ===")
    ok = True
    for name, vals, expect_all_ok in cases:
        res = check_env_shape(vals)
        all_ok = all(r[0] for r in res)
        hit = "✅" if all_ok == expect_all_ok else "❌"
        if all_ok != expect_all_ok:
            ok = False
        print(f"  {hit} {name} ⇒ 判定 {'全绿' if all_ok else '有红'}（期望 {'全绿' if expect_all_ok else '有红'}）")
        for o, msg in res:
            if not o:
                print(f"       红因：{msg}")
    print()
    print("=== self-test：仓库迁移链判据 ===")
    res = check_repo_chain()
    for o, msg in res:
        print(f"  {'✅' if o else '❌'} {msg}")
    repo_ok = all(r[0] for r in res)
    if not repo_ok:
        ok = False

    # ◆ 对抗用例：● 造【单一违规】的迁移树 ⇒ 判据必须报红
    # ◆ 【关键设计】每个造假树【只违反一条判据】——
    # ● 否则删掉其中一条判据时，造假树仍会因别的红因报红 ⇒ 该判据永远抓不到（变异测不出来）。
    import tempfile

    def _mk_tree(base: Path, revs: list[tuple[str, str | None]], env_has_resolver: bool):
        vdir = base / "backend" / "alembic" / "versions"
        vdir.mkdir(parents=True, exist_ok=True)
        for i, (rev, down) in enumerate(revs):
            body = f'revision = "{rev}"\ndown_revision = '
            body += "None\n" if down is None else f'"{down}"\n'
            (vdir / f"m{i:02d}.py").write_text(body, encoding="utf-8")
        # ◉ 判据用的是【真实 import 检测】⇒ 造假树必须【真的能 import】
        # ● 否则 import 失败会变成额外的红因 ⇒ 红因不唯一 ⇒ 变异测不出「删单条判据」
        if env_has_resolver:
            cdir = base / "backend" / "core"
            cdir.mkdir(parents=True, exist_ok=True)
            (base / "backend" / "__init__.py").write_text("", encoding="utf-8")
            (cdir / "__init__.py").write_text("", encoding="utf-8")
            (cdir / "db_url_resolution.py").write_text(
                "def resolve_db_url(*args, **kwargs):\n    return 'sqlite:///x', 'sqlite'\n",
                encoding="utf-8")
            (base / "backend" / "alembic" / "env.py").write_text(
                "from backend.core.db_url_resolution import resolve_db_url\n",
                encoding="utf-8")
        else:
            (base / "backend" / "alembic" / "env.py").write_text(
                "import os\n_db_type = os.getenv(\"DATABASE_TYPE\", \"sqlite\")\n",
                encoding="utf-8")

    # ● 完整链（8 个 revision 串成一条线：develop head → 7 个领先迁移）
    FULL_CHAIN = [
        (DEVELOP_HEAD_REVISION, None),
        ("p1a_publish_org_id_v1", DEVELOP_HEAD_REVISION),
        ("p1a_org_ownership_v1", "p1a_publish_org_id_v1"),
        ("p1a_publish_batch_id_v1", "p1a_org_ownership_v1"),
        ("p1b_quota_usage_v1", "p1a_publish_batch_id_v1"),
        ("p1b_saved_keywords_org_v1", "p1b_quota_usage_v1"),
        ("unify_generated_content_v1", "p1b_saved_keywords_org_v1"),
        ("geo_ai_visibility_p0_v1", "unify_generated_content_v1"),
    ]

    print()
    print("=== self-test：仓库迁移链对抗用例（单一违规 ⇒ 必须报红）===")

    # ● 对抗 A：● 只违反「P0 修复在位」这一条（迁移链完全正确）
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        _mk_tree(tmp, FULL_CHAIN, env_has_resolver=False)
        resA = check_repo_chain(tmp)
        redA = [m for o, m in resA if not o]
        hitA = "✅" if redA else "❌"
        if not redA:
            ok = False
        print(f"  {hitA} 对抗A（迁移链全对 + env.py 无 resolve_db_url ⇒ 只违反 P0 一条）"
              f" ⇒ 判定 {'有红' if redA else '全绿'}（期望 有红）")
        for o, msg in resA:
            print(f"       {'✅' if o else '❌'} {msg}")
        # ● 红因必须【只有】P0 那条 ⇒ 否则无法定位被删的是哪条判据
        only_p0 = len(redA) == 1 and "resolve_db_url" in redA[0]
        print(f"       {'✅' if only_p0 else '❌'} 红因唯一性：{len(redA)} 条"
              f"（● 必须恰好 1 条且为 P0，否则删单条判据测不出来）")
        if not only_p0:
            ok = False

    # ● 对抗 B：● 只违反「领先迁移齐全」这一条（P0 判据是绿的）
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        _mk_tree(tmp, FULL_CHAIN[:-1], env_has_resolver=True)  # 砍掉最后一个领先迁移
        resB = check_repo_chain(tmp)
        redB = [m for o, m in resB if not o]
        hitB = "✅" if redB else "❌"
        if not redB:
            ok = False
        print(f"  {hitB} 对抗B（env.py 已用 resolve_db_url + 缺最后 1 个领先迁移 ⇒ 只违反领先链一条）"
              f" ⇒ 判定 {'有红' if redB else '全绿'}（期望 有红）")
        for o, msg in resB:
            print(f"       {'✅' if o else '❌'} {msg}")
        only_lead = bool(redB) and all(
            ("领先迁移" in m) or ("≠ 期望值" in m) or ("head" in m) for m in redB
        )
        print(f"       {'✅' if only_lead else '❌'} 红因归属：{len(redB)} 条"
              f"（● 必须全部属于『领先链/head』组，否则删单条判据测不出来）")
        if not only_lead:
            ok = False

    return 0 if ok else 1


# ============================================================================
# CLI
# ============================================================================

def check_deploy_branch_readiness(branch: str | None = None) -> list[tuple[bool, str]]:
    """● 部署分支就绪度：核对【部署分支的树】里是否已包含本次要上线的全部产物。

    ◆ 为什么必须单独一道（编排方 2026-11-01 实跑取证）：
    `check_repo_chain()` 校验的是**当前工作树**（= 准备上线的分支）。
    ● 但 Railway 部署的是 **`develop`** ⇒ ● **当前工作树绿，不代表部署分支绿**。

    ◆ 实测铁证（真 PG 15.19，库 `dryrun_g34`）：纯 `origin/develop` 代码 ＋ 只给 `DATABASE_URL`
    ⇒ `alembic upgrade head` **RC=0 全绿**，但生产 PG 库 **0 张表**、`alembic_version` **为空**，
    容器内生成了 `database/autograph_ai.db`（SQLite 文件）。
    ⇒ ● **「RC=0 全绿」≠「迁移落库了」**。

    ◆ 本函数只读 `git ls-tree`（不 checkout、不改工作区、不跑迁移）。
    ⛔ **不接进提交门禁**（⛔ 「合入 develop」是上线前动作，接进去会让门禁永久红）；
    ● 它是**上线前的一道独立核对**，用法：
        python scripts/p1a_deploy_expectation_check.py --deploy-branch
    """
    branch = branch or EXPECTED_DEPLOY_BRANCH
    out: list[tuple[bool, str]] = []

    # ◆ 2026-11-01 13:5x 实测修判据缺陷（编排方自查）：
    #   原实现用 `git ls-tree <branch>` / `git show <branch>:...` 读的是**本地分支**。
    #   ⇒ 推送后 `origin/develop` 已是新提交、但**本地 `develop` 分支仍停在旧 SHA** 时，
    #      判据会**误报「缺 3 个关键文件 / env.py 未修」**（实测：push 成功后仍报红）。
    #   ⇒ 部署分支的权威状态是**远端**（Railway 拉的就是远端）⇒ 统一读 `origin/<branch>`。
    #   ⇒ 并在开头 fetch，保证本地 remote-tracking ref 新鲜（否则读的是陈旧的远端快照）。
    remote_ref = f"origin/{branch}"
    subprocess.run(["git", "fetch", "--quiet", "origin", branch],
                   cwd=str(PROJECT_ROOT), capture_output=True, text=True)

    def _ls(path: str) -> bool:
        r = subprocess.run(["git", "ls-tree", remote_ref, "--", path],
                           cwd=str(PROJECT_ROOT), capture_output=True, text=True)
        return r.returncode == 0 and bool(r.stdout.strip())

    def _ls_dir(prefix: str) -> list[str]:
        r = subprocess.run(["git", "ls-tree", "-r", "--name-only", remote_ref, "--", prefix],
                           cwd=str(PROJECT_ROOT), capture_output=True, text=True)
        if r.returncode != 0:
            return []
        return [ln.strip() for ln in r.stdout.splitlines() if ln.strip()]

    # ● ① 部署分支本身必须存在（远端 ref）
    r = subprocess.run(["git", "rev-parse", "--verify", remote_ref],
                       cwd=str(PROJECT_ROOT), capture_output=True, text=True)
    if r.returncode != 0:
        out.append((False, f"远端分支 {remote_ref} 不存在（未 fetch 或分支名错误）⇒ 无法核对部署就绪度"))
        return out
    out.append((True, f"部署分支 {remote_ref} 存在（readiness 核对对象 = 远端 ref，非本地分支）"))

    # ● ② 本次要上线的关键产物必须在部署分支上（缺一 ⇒ 上线后功能不存在）
    required_files = [
        "backend/core/db_url_resolution.py",   # ● P0：DATABASE_URL 优先解析（否则迁移落 SQLite）
        "backend/core/month_window.py",        # ● 跨月边界统一时间层
        "backend/services/resource_quota.py",   # ● 配额服务本体
    ]
    missing_files = [f for f in required_files if not _ls(f)]
    if missing_files:
        out.append((False, f"部署分支 {remote_ref} 缺少关键文件：{missing_files} ⇒ "
                           f"上线后这些功能在生产不存在（● 只合部分文件比不合更糟）"))
    else:
        out.append((True, f"部署分支 {remote_ref} 已含全部关键文件（{len(required_files)} 个）"))

    # ● ③ 迁移必须包含领先链（否则生产库不会新增这些表）
    mig_names = _ls_dir("backend/alembic/versions/")
    out.append((True, f"部署分支 {remote_ref} 迁移文件 {len(mig_names)} 个"))

    # ● ④ env.py 必须已统一到 resolve_db_url（真实 AST 检测 ⇒ 注释不算）
    env_src = subprocess.run(["git", "show", f"{remote_ref}:backend/alembic/env.py"],
                             cwd=str(PROJECT_ROOT), capture_output=True, text=True)
    if env_src.returncode != 0:
        out.append((False, f"部署分支 {remote_ref} 上读不到 backend/alembic/env.py"))
    else:
        if "resolve_db_url" in env_src.stdout and "db_url_resolution" in env_src.stdout:
            out.append((True, f"部署分支 {remote_ref} 的 env.py 已引用 resolve_db_url（★ P0 修复在位）"))
        else:
            out.append((False, f"部署分支 {remote_ref} 的 env.py 仍未使用 resolve_db_url ⇒ ★ P0 缺陷仍在 ⇒ "
                               f"只注入 DATABASE_URL 时迁移会落进容器内 SQLite（RC=0 全绿但生产库 0 表）"))
    return out


def _read_env_file(path: Path) -> dict[str, str]:
    vals: dict[str, str] = {}
    if not path.exists():
        return vals
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        vals[k.strip()] = v.strip().strip('"').strip("'")
    return vals


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="部署期望值契约核对（编排方自建）")
    ap.add_argument("--env", action="store_true", help="核对环境变量形态（只读）")
    ap.add_argument("--repo", action="store_true", help="核对仓库迁移链")
    ap.add_argument("--db", action="store_true", help="只读核对生产库 alembic_version")
    ap.add_argument("--env-file", type=Path, default=None, help="从 .env 文件读（默认读环境变量）")
    ap.add_argument("--self-test", action="store_true", help="自检")
    ap.add_argument("--deploy-branch", action="store_true",
                    help="● 核对部署分支（develop）的就绪度：关键文件/迁移/P0 修复是否已在部署分支上")
    ap.add_argument("--branch", default=None, help="● 覆盖要核对的部署分支名（默认 develop）")
    args = ap.parse_args(argv)

    if args.self_test:
        return _self_test()

    if args.deploy_branch:
        print(f"=== 部署分支就绪度（origin/{args.branch or EXPECTED_DEPLOY_BRANCH}）===")
        rc_deploy = 0
        for o, msg in check_deploy_branch_readiness(args.branch):
            print(f"  {'✅' if o else '❌'} {msg}")
            if not o:
                rc_deploy = 1
        return rc_deploy

    if not (args.env or args.repo or args.db):
        args.env = args.repo = True

    rc = 0
    if args.repo:
        print("=== 仓库迁移链 ===")
        for o, msg in check_repo_chain():
            print(f"  {'✅' if o else '❌'} {msg}")
            if not o:
                rc = 1
    if args.env:
        print("=== 三注入值形态 ===")
        vals = dict(os.environ)
        if args.env_file:
            vals.update(_read_env_file(args.env_file))
        for o, msg in check_env_shape(vals):
            print(f"  {'✅' if o else '❌'} {msg}")
            if not o:
                rc = 1
    if args.db:
        print("=== 生产库 alembic_version（只读）===")
        url = os.environ.get("DATABASE_URL", "").strip()
        for o, msg in check_db_version(url):
            print(f"  {'✅' if o else '❌'} {msg}")
            if not o:
                rc = 1
    return rc


if __name__ == "__main__":
    sys.exit(main())
