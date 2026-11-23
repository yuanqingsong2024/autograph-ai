#!/usr/bin/env bash
# ============================================================
# check-tunnel-connector-count.sh 自测（BUG-TUNNEL-GATE-01）
# ============================================================
# 覆盖 4 种 connector 输入 + 1 种托管态边界：
#   ① 0 个 connector                      → 期望退出码 非0（隧道未运行）
#   ② 1 个 connector 且被 launchd 托管     → 期望退出码 0
#   ③ 2 个 connector（权威 + 孤儿）        → 期望退出码 非0（孤儿互顶）
#   ④ 3 个 connector                      → 期望退出码 非0
#   ⑤ 1 个 connector 但未被 launchd 托管   → 期望退出码 非0（孤儿独占）
#
# ⚠️ 判据用「真实退出码」：cmd >/dev/null 2>&1; echo $?
#    ⛔ 绝不用管道里的 $?（管道会把退出码换成最后一个命令的）。
#
# ⚠️ 注入的是「原始证据表」（进程表 / launchd 表 / 边缘连接数），
#    connector 数量与托管判定仍由被测脚本计算 —— 避免同义反复。
#
# fixture 中的 PID / 隧道名取自 2026-11-23 现场取证样本；
#    隧道 UUID / 账号 ID 等标识一律不出现（[REDACTED]）。
# ============================================================
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
GATE="$SCRIPT_DIR/check-tunnel-connector-count.sh"

[ -x "$GATE" ] || chmod +x "$GATE" 2>/dev/null

pass_cnt=0
fail_cnt=0

WORKDIR="$(mktemp -d "${TMPDIR:-/tmp}/tunnel-gate-selftest.XXXXXX")"
cleanup() { [ -n "${WORKDIR:-}" ] && rm -rf "$WORKDIR"; }
trap cleanup EXIT

# ---------- fixture 构造 ----------
# 权威实例（launchd 托管，带 --config）
AUTH_CMD='/opt/homebrew/bin/cloudflared --config /Users/<user>/.cloudflared/config.yml --protocol http2 tunnel run soloforge'
# 孤儿实例（launchd 无记录；实测命令行与权威可完全相同，仅托管态不同）
ORPHAN_CMD='cloudflared tunnel --protocol http2 run soloforge'

write_fixtures() {
  local n="$1"                 # connector 数
  local auth_managed="$2"      # yes/no：唯一/首个实例是否被 launchd 托管
  local ps_f="$WORKDIR/ps.$n.$auth_managed"
  local lc_f="$WORKDIR/lc.$n.$auth_managed"
  local est_f="$WORKDIR/est.$n.$auth_managed"

  : > "$ps_f"; : > "$lc_f"; : > "$est_f"
  printf 'PID\tStatus\tLabel\n' > "$lc_f"

  local i pid cmd
  for i in $(seq 1 "$n"); do
    pid=$((20000 + i))
    if [ "$i" -eq 1 ]; then
      cmd="$AUTH_CMD"
    else
      cmd="$ORPHAN_CMD"
    fi
    printf '%s %s\n' "$pid" "$cmd" >> "$ps_f"
    printf '%s\t4\n' "$pid" >> "$est_f"
    if [ "$i" -eq 1 ] && [ "$auth_managed" = "yes" ]; then
      printf '%s\t0\tcom.soloforge.storyfactory-tunnel\n' "$pid" >> "$lc_f"
    fi
  done

  FIX_PS="$ps_f"; FIX_LC="$lc_f"; FIX_EST="$est_f"
}

# ---------- 断言 ----------
# 用法：assert_exit <期望类别: zero|nonzero> <场景名> <ps> <lc> <est>
assert_exit() {
  local expect="$1" name="$2" ps="$3" lc="$4" est="$5"
  local out rc
  out="$("$GATE" --ps-file "$ps" --launchctl-file "$lc" --est-file "$est" 2>&1)"
  rc=$?
  local ok=1
  case "$expect" in
    zero)   [ "$rc" -eq 0 ] || ok=0 ;;
    nonzero) [ "$rc" -ne 0 ] || ok=0 ;;
  esac
  if [ "$ok" -eq 1 ]; then
    pass_cnt=$((pass_cnt + 1))
    printf '✅ %s：期望 %s，实际退出码 %s\n' "$name" "$expect" "$rc"
  else
    fail_cnt=$((fail_cnt + 1))
    printf '❌ %s：期望 %s，实际退出码 %s\n' "$name" "$expect" "$rc"
    printf '%s\n' "$out" | sed 's/^/      /'
  fi
  printf '      真实退出码回读：cmd >/dev/null 2>&1; echo $? → %s\n' "$rc"
}

# ---------- 场景 ----------
echo "=== 隧道 connector 门禁自测 ==="
echo "被测脚本：$GATE"

# ① 0 个 connector
: > "$WORKDIR/ps.empty"; : > "$WORKDIR/lc.empty"; : > "$WORKDIR/est.empty"
assert_exit nonzero "场景① 0 个 connector（隧道未运行）" \
  "$WORKDIR/ps.empty" "$WORKDIR/lc.empty" "$WORKDIR/est.empty"

# ② 1 个 connector 且被 launchd 托管
write_fixtures 1 yes
assert_exit zero "场景② 1 个权威 connector（launchd 托管）" \
  "$FIX_PS" "$FIX_LC" "$FIX_EST"

# ③ 2 个 connector（权威 + 孤儿）
write_fixtures 2 yes
assert_exit nonzero "场景③ 2 个 connector（权威 + 孤儿）" \
  "$FIX_PS" "$FIX_LC" "$FIX_EST"

# ④ 3 个 connector
write_fixtures 3 yes
assert_exit nonzero "场景④ 3 个 connector" \
  "$FIX_PS" "$FIX_LC" "$FIX_EST"

# ⑤ 1 个 connector 但未被 launchd 托管（孤儿独占）
write_fixtures 1 no
assert_exit nonzero "场景⑤ 1 个 connector 但未被 launchd 托管（孤儿独占）" \
  "$FIX_PS" "$FIX_LC" "$FIX_EST"

# ---------- 汇总 ----------
echo "=== 自测汇总：通过 ${pass_cnt}，失败 ${fail_cnt} ==="
if [ "$fail_cnt" -ne 0 ]; then
  echo "❌ 自测未通过"
  exit 1
fi
echo "✅ 自测全部通过"
exit 0
