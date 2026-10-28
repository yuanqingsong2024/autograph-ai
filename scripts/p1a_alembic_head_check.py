#!/usr/bin/env python3
"""第 ⑪ 道门禁：迁移链【单 head】检查（防未来再次分叉）。

为什么必须有这道（指挥官 2026-10-28 实跑取证，§100.2）：
- 主仓 `alembic/versions/` 与 worktree 的 p1a/p1b 迁移文件是**两份**；
  合并时若 `down_revision` 接错 → 出现**第二个 head** → `alembic upgrade head`
  直接报 `Multiple head revisions are present` → 上线流程中断。
- @architect §17.4.2 已实跑确认「当前合并不会产生多 head」，
  但那是**一次性结论** → 必须有门禁**持续守护**，否则下次加迁移就会重新分叉。

⭐⭐⭐⭐⭐ 判据设计（★ 踩过的坑，§100.2）：
- ⛔⛔⛔ **禁静态正则扫 `down_revision`** —— 主仓那些迁移用**元组形式**
  `down_revision = ("a", "b")` 或 `None` → 正则只抓第一个 token → 会把
  正常迁移误判成独立 root → **假红**。指挥官本人第一轮就是这么算错的。
- ⛔⛔⛔ **禁源码文本包含式判据**（如数 `revision =` 出现次数）——
  原理上无法区分「一个 head」与「一个 head + 一个孤立 root」。
- ✅ **唯一正确判据 = `alembic heads` 亲跑的真实输出** → 解析 revision 行 → 计数。

⚠️ 失败路径自测（★ 硬约束，技能 gate-script-self-test-safety）：
- **绝不允许修改工作区文件**做变异 → 复制到临时目录副本再变异。
- 双向自测：① 注入「第二个 head」→ 必须转红 ② 还原 → 必须回绿。

用法：
    python scripts/p1a_alembic_head_check.py          # 检查当前仓库
    python scripts/p1a_alembic_head_check.py --self-test  # 双向变异自测
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"

# ⭐ 解析 `alembic heads` 输出：形如 "p1b_saved_keywords_org_v1 (head)"
_HEAD_LINE = re.compile(r"^\s*([A-Za-z0-9_]+)\s*\(head\)\s*$")


def _run_alembic_heads(backend_dir: Path) -> tuple[int, str, str]:
    """在指定 backend 目录亲跑 `alembic heads`。

    返回 (returncode, stdout, stderr)。
    ⚠️ 不依赖 alembic.ini 里的 url —— `alembic heads` 只读版本目录，
    不连数据库。
    """
    env = dict(os.environ)
    # 避免继承外部 DATABASE_URL 造成的干扰（heads 不连库，但保持环境干净）
    env.pop("SQLITE_DATABASE_FILE", None)
    proc = subprocess.run(
        [sys.executable, "-m", "alembic", "heads"],
        cwd=str(backend_dir),
        capture_output=True,
        text=True,
        env=env,
    )
    return proc.returncode, proc.stdout, proc.stderr


def parse_heads(stdout: str) -> list[str]:
    """从 `alembic heads` 的真实输出解析 head revision 列表。

    ⚠️ 只认「revision (head)」形式的行 —— 这是 alembic 对**真实 head**
    （无下游引用的节点）的标记。普通 revision 行（无 (head)）不是 head。
    """
    heads: list[str] = []
    for line in stdout.splitlines():
        m = _HEAD_LINE.match(line)
        if m:
            rev = m.group(1)
            if rev not in heads:
                heads.append(rev)
    return heads


def check(backend_dir: Path) -> tuple[bool, str]:
    """检查迁移链是否单 head。返回 (ok, 详情文本)。"""
    rc, out, err = _run_alembic_heads(backend_dir)
    if rc != 0:
        return False, (
            f"alembic heads 执行失败（rc={rc}）\n"
            f"    stderr: {err.strip()[:300] or '(空)'}\n"
            f"    ⛔ 无法确认迁移链状态 → 判红（宁严勿松）"
        )
    heads = parse_heads(out)
    if len(heads) == 1:
        return True, f"迁移链单 head：{heads[0]}"
    if not heads:
        return False, (
            "alembic heads 未解析出任何 head → 判红\n"
            f"    原始输出: {out.strip()[:300] or '(空)'}\n"
            "    ⚠️ 可能 alembic 环境异常，或版本目录为空"
        )
    return False, (
        f"迁移链分叉：{len(heads)} 个 head\n"
        + "".join(f"    - {h}\n" for h in heads)
        + "    ⛔ 多 head 会使 `alembic upgrade head` 报 "
          "`Multiple head revisions are present` → 上线中断"
    )


def _make_isolated_copy(src_backend: Path) -> Path:
    """把 backend 目录复制到临时目录（只复制 alembic 相关，够 alembic heads 用）。

    ⚠️⭐⭐⭐ **失败路径自测绝不能改工作区文件**（技能 gate-script-self-test-safety）
    → 变异全部发生在副本里，工作区零污染。
    """
    tmp = Path(tempfile.mkdtemp(prefix="alembic-head-selftest-"))
    dst = tmp / "backend"
    dst.mkdir(parents=True, exist_ok=True)
    # alembic.ini
    ini = src_backend / "alembic.ini"
    if ini.exists():
        shutil.copy2(ini, dst / "alembic.ini")
    # alembic/ 目录（env.py + versions/）
    shutil.copytree(src_backend / "alembic", dst / "alembic",
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    return dst


def _inject_second_head(backend_copy: Path) -> str:
    """在【副本】里注入一个真正的第二 head。

    做法：复制一个 p1b 迁移文件，把它的 revision 改成新名字、
    down_revision 设为 None → 它就成了一个独立的第二 head。

    ⚠️ 只在副本操作，工作区零污染。
    """
    versions = backend_copy / "alembic" / "versions"
    src = None
    for p in sorted(versions.glob("*.py")):
        if "p1b_saved_keywords_org" in p.name:
            src = p
            break
    if src is None:
        for p in sorted(versions.glob("*.py")):
            if "p1b" in p.name:
                src = p
                break
    if src is None:
        raise RuntimeError("找不到可复制的 p1b 迁移文件用于变异")
    text = src.read_text(encoding="utf-8")
    text = re.sub(r'^revision\s*=\s*["\'][^"\']+["\']',
                  'revision = "p1b_injected_second_head_v1"', text, flags=re.M)
    text = re.sub(r'^down_revision\s*=\s*["\']?[^"\'\n]+["\']?',
                  'down_revision = None', text, flags=re.M)
    (versions / "p1b_injected_second_head.py").write_text(text, encoding="utf-8")
    return src.name


def self_test() -> int:
    """双向变异自测：注入分叉 → 必须转红；移除 → 必须回绿。"""
    print("═══ 第 ⑪ 道门禁 · 双向变异自测（副本内变异，工作区零污染）═══\n")
    tmp_root = Path(tempfile.mkdtemp(prefix="alembic-head-selftest-root-"))
    try:
        copy = _make_isolated_copy(BACKEND)

        # ── 基线：副本应与仓库一致（单 head → 绿）────────────────────
        ok_base, detail_base = check(copy)
        print(f"[基线] 副本迁移链：{detail_base}")
        if not ok_base:
            print("❌ 基线就非单 head → 自测前提不成立，中止")
            return 1
        print("  ✅ 基线绿（副本 = 仓库，单 head）\n")

        # ── 变异 A：注入第二个 head → 必须转红 ────────────────────────
        print("[变异 A] 注入第二个 head（down_revision=None）…")
        _inject_second_head(copy)
        ok_mut, detail_mut = check(copy)
        print(f"  结果：{detail_mut.splitlines()[0]}")
        if ok_mut:
            print("  ❌ 变异后仍绿 → 门禁【无效】（抓不住分叉）")
            return 1
        print("  ✅ 变异后转红 → 门禁能抓住分叉\n")

        # ── 变异 B：移除注入文件 → 必须回绿 ───────────────────────────
        print("[变异 B] 移除注入文件（还原）…")
        (copy / "alembic" / "versions" / "p1b_injected_second_head.py").unlink()
        ok_restore, detail_restore = check(copy)
        print(f"  结果：{detail_restore.splitlines()[0]}")
        if not ok_restore:
            print("  ❌ 还原后仍红 → 门禁【假红】（会永远红）")
            return 1
        print("  ✅ 还原后回绿 → 门禁无假红\n")

        print("✅ 第 ⑪ 道双向变异自测通过：能抓分叉 + 不假红")
        return 0
    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)


def main() -> int:
    if "--self-test" in sys.argv:
        return self_test()
    print("── [11] 迁移链单 head（alembic heads 亲跑输出判定）──")
    ok, detail = check(BACKEND)
    print(f"  {'✅' if ok else '❌'} {detail}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
