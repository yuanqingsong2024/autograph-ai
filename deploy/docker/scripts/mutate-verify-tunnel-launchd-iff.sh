#!/usr/bin/env bash
# ============================================================
# TUNNEL-1 端到端变异验证（mutation testing）
# ------------------------------------------------------------
# 目的：证明「测试套件真能抓到 TUNNEL-1」——不是永远绿的同义反复。
# 做法：在**临时仓库树**里把生产脚本的 launchd 存在性判断退回旧写法
#   `launchctl list | grep -q`，再把测试套件指向这棵变异树跑一遍。
# 期望：场景㉑b（旧写法被 list 误导 ⇒ 必须判 WARN）打红 ⇒ 套件 exit 非 0。
# ⛔ 只在 tmp 目录操作，不碰真实仓库、不产生任何真实副作用。
# ============================================================
set -uo pipefail

REPO_ROOT="${1:?用法: $0 <仓库根>}"
SRC_BRINGUP="$REPO_ROOT/deploy/docker/bring-up-test-version.sh"
SRC_SUITE="$REPO_ROOT/deploy/docker/scripts/test-check-tunnel-connector-count.sh"
SRC_GATE="$REPO_ROOT/deploy/docker/scripts/check-tunnel-connector-count.sh"

MUT="$(mktemp -d "${TMPDIR:-/tmp}/tunnel1-mutrepo.XXXXXX")"
trap '[ -n "$MUT" ] && rm -rf "$MUT"' EXIT
mkdir -p "$MUT/deploy/docker/scripts"

cp "$SRC_BRINGUP" "$MUT/deploy/docker/bring-up-test-version.sh"
cp "$SRC_SUITE"   "$MUT/deploy/docker/scripts/test-check-tunnel-connector-count.sh"
cp "$SRC_GATE"    "$MUT/deploy/docker/scripts/check-tunnel-connector-count.sh"
chmod +x "$MUT/deploy/docker/bring-up-test-version.sh" \
         "$MUT/deploy/docker/scripts/check-tunnel-connector-count.sh"

# ---- 注入变异：把 launchd_service_exists 退回旧写法 ----
python3 - "$MUT/deploy/docker/bring-up-test-version.sh" <<'PY'
import sys, io
path = sys.argv[1]
with open(path, encoding='utf-8') as f:
    src = f.read()
new_fn = 'launchd_service_exists() {\n  launchctl print "gui/$(id -u)/$1" >/dev/null 2>&1\n}'
old_fn = 'launchd_service_exists() {\n  launchctl list | grep -q "$1"\n}'
assert new_fn in src, "未找到待替换的新写法函数（可能已被改回？）"
src = src.replace(new_fn, old_fn, 1)
with open(path, 'w', encoding='utf-8') as f:
    f.write(src)
print("已注入变异：launchd_service_exists -> launchctl list | grep -q")
PY

echo "=== 在变异树上跑测试套件（期望场景㉑b 打红）==="
set +e
bash "$MUT/deploy/docker/scripts/test-check-tunnel-connector-count.sh" 2>&1 | \
  sed -n '/场景㉑/,$p'
rc=${PIPESTATUS[0]}
echo ""
echo "=== 变异树套件退出码：$rc ==="
if [ "$rc" -ne 0 ]; then
  echo "✅ 变异被杀死：套件在退回旧写法后打红（exit 非 0）⇒ 测试有效"
  exit 0
else
  echo "❌ 变异未被杀死：套件在退回旧写法后仍然全绿 ⇒ 测试是空洞的"
  exit 1
fi
