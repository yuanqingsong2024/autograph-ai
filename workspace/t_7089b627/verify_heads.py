#!/usr/bin/env python3
# QA 独立复核：两端 heads 断言（只读分析，无任何远端写操作）
import re, subprocess, sys
from pathlib import Path

ROOT = Path("/Volumes/software/new-code/autograph.ai")
QA = ROOT / "workspace/t_7089b627"
UP = ROOT / "workspace/t_cd6f5048"

TARGETS = [
    "feat/f14-citation-playbook-verify",
    "feat/perf-login-icons-20261107",
    "feat/f16-geo-audit-fixlist-ui",
    "feat/f17-next-actions-hub",
    "fix/qa-rework-2026-10-17",
    "fix/ui-seo-dash-cards-google",
    "research/openseo-mcp-2026-10-25",
]
PROTECT = "385a278b47406a3e748aa985984e0436adc61b12"
GITEE_BASE = {"dev": "e05df259", "dev-1.0": "cff0a952", "master": "03a816fd"}


def parse(p):
    d = {}
    for line in Path(p).read_text().splitlines():
        line = line.rstrip()
        if not line:
            continue
        parts = line.split("\t")
        if len(parts) != 2:
            print(f"!! 无法解析行: {line!r}")
            continue
        sha, ref = parts
        d[ref.replace("refs/heads/", "")] = sha
    return d


gh_qa = parse(QA / "github-heads-qa.txt")
gj_qa = parse(QA / "gitee-heads-qa.txt")
gh_up_after = parse(UP / "github-heads-after.txt")
gj_up_after = parse(UP / "gitee-heads-after.txt")
gh_up_before = parse(UP / "github-heads-before.txt")
gj_up_before = parse(UP / "gitee-heads-before.txt")

print(f"[计数] GitHub(本次实测)={len(gh_qa)}  Gitee(本次实测)={len(gj_qa)}")
print(f"[计数] GitHub(上游after)={len(gh_up_after)}  Gitee(上游after)={len(gj_up_after)}")
print(f"[计数] GitHub(上游before)={len(gh_up_before)}  Gitee(上游before)={len(gj_up_before)}")

print("\n### 1. 7 个目标分支逐条判定（QA 独立实测）")
all_absent = True
for b in TARGETS:
    ing = b in gh_qa
    inj = b in gj_qa
    all_absent &= (not ing) and (not inj)
    print(f"  {'ABSENT' if (not ing and not inj) else 'PRESENT!!':9s} {b:42s} GitHub={'存在' if ing else '不存在'}  Gitee={'存在' if inj else '不存在'}")

print("\n### 2. 目标分支名子串扫描（防同名近似分支漏检）")
for name, d in (("GitHub", gh_qa), ("Gitee", gj_qa)):
    hits = [k for k in d if any(t.split('/')[-1] in k for t in TARGETS)]
    print(f"  {name}: 尾段命中 {len(hits)} 条 -> {hits}")

print("\n### 3. 受保护分支 tip（要求 == 385a278b...）")
for name, d in (("GitHub", gh_qa), ("Gitee", gj_qa)):
    for br in ("develop", "release", "main"):
        if br in d:
            ok = d[br] == PROTECT
            print(f"  {name:6s} {br:8s} = {d[br]}  {'✅ 一致' if ok else '❌ 不一致'}")
        else:
            print(f"  {name:6s} {br:8s} = <不存在>")

print("\n### 4. Gitee 非目标基线分支 SHA（前缀比对）")
for br, base in GITEE_BASE.items():
    if br in gj_qa:
        ok = gj_qa[br].startswith(base)
        print(f"  Gitee {br:8s} = {gj_qa[br]}  基线 {base}  {'✅ 未变' if ok else '❌ 已变'}")
    else:
        print(f"  Gitee {br:8s} = <不存在>  ❌ 缺失（基线 {base}）")

print("\n### 5. 与上游 after 快照逐字比对（是否同一时点状态）")
def cmp(a, b, label):
    only_a = {k: v for k, v in a.items() if b.get(k) != v}
    only_b = {k: v for k, v in b.items() if a.get(k) != v}
    same = not only_a and not only_b and set(a) == set(b)
    print(f"  {label}: {'✅ 完全一致' if same else '❌ 有差异'}")
    if only_a:
        for k, v in sorted(only_a.items()):
            print(f"     QA实测独有/不同: {k} {v}")
    if only_b:
        for k, v in sorted(only_b.items()):
            print(f"     上游独有/不同:   {k} {v}")
    return same

cmp(gh_qa, gh_up_after, "GitHub QA实测 vs 上游after")
cmp(gj_qa, gj_up_after, "Gitee QA实测 vs 上游after")

print("\n### 6. 非目标分支误删检查（上游 before -> QA 实测 now）")
def deleted(before, now, label):
    gone = sorted(set(before) - set(now))
    added = sorted(set(now) - set(before))
    changed = sorted(k for k in set(before) & set(now) if before[k] != now[k])
    print(f"  {label}: before={len(before)} now={len(now)} 消失={gone} 新增={added} SHA变更={changed}")
    return gone, added, changed

g_gone, g_add, g_chg = deleted(gj_up_before, gj_qa, "Gitee")
h_gone, h_add, h_chg = deleted(gh_up_before, gh_qa, "GitHub")
print(f"  -> Gitee 消失项是否恰为目标分支: {g_gone == ['fix/ui-seo-dash-cards-google'] or g_gone == []}")
print(f"  -> GitHub 消失项: {h_gone if h_gone else '无'}")

print("\n### 7. 本地同名分支保活抽查")
for b in TARGETS:
    r = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--verify", "--quiet", f"refs/heads/{b}"],
                       capture_output=True, text=True)
    print(f"  {'存在' if r.returncode == 0 else '缺失!!'} {b:42s} {r.stdout.strip()[:12]}")

print("\n### 汇总")
print(f"  targets_all_absent={all_absent}")
