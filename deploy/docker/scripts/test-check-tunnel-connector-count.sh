#!/usr/bin/env bash
# ============================================================
# check-tunnel-connector-count.sh 自测（BUG-TUNNEL-GATE-01 / -02）
# ============================================================
# 覆盖 connector 输入、托管态边界、孤儿豁免边界、接入点 fail-closed：
#   ① 0 个 connector                        → 期望退出码 非0（隧道未运行）
#   ② 1 个 connector 且被 launchd 托管       → 期望退出码 0
#   ③ 2 个 connector（权威 + 孤儿）          → 期望退出码 非0（孤儿互顶）
#   ④ 3 个 connector                        → 期望退出码 非0
#   ⑤ 1 个 connector 但未被 launchd 托管     → 期望退出码 非0（孤儿独占）
#   ⑥ 门禁脚本缺失 ⇒ bring-up 拒绝继续       → 期望退出码 非0 且无任何副作用
#   ⑦ 放宽 --max-connectors 2 且存在孤儿     → 期望退出码 非0（孤儿豁免不存在）
#   ⑧ 2 个 connector 全部被 launchd 托管      → 期望退出码 非0（数量超上限）
#   ⑨ 门禁脚本不可执行 ⇒ bring-up 拒绝继续   → 期望退出码 非0 且无任何副作用
#   ⑩ 门禁存在但未通过 ⇒ bring-up 中止       → 期望退出码 非0 且确实执行过后续步骤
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
BRINGUP="$(cd "$SCRIPT_DIR/.." && pwd)/bring-up-test-version.sh"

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

# write_fixtures <connector 数> <首个实例是否被 launchd 托管: yes|no> [其余实例是否也全部被托管: yes|no]
write_fixtures() {
  local n="$1"                 # connector 数
  local auth_managed="$2"      # yes/no：唯一/首个实例是否被 launchd 托管
  local rest_managed="${3:-no}" # yes/no：其余实例是否也全部被 launchd 托管
  local tag=".$n.$auth_managed.$rest_managed"
  local ps_f="$WORKDIR/ps$tag"
  local lc_f="$WORKDIR/lc$tag"
  local est_f="$WORKDIR/est$tag"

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
    elif [ "$i" -gt 1 ] && [ "$rest_managed" = "yes" ]; then
      printf '%s\t0\tcom.soloforge.storyfactory-tunnel\n' "$pid" >> "$lc_f"
    fi
  done

  FIX_PS="$ps_f"; FIX_LC="$lc_f"; FIX_EST="$est_f"
}

# ---------- 断言 ----------
# 用法：assert_exit <期望类别: zero|nonzero> <场景名> <ps> <lc> <est> [额外参数...]
assert_exit() {
  local expect="$1" name="$2" ps="$3" lc="$4" est="$5"; shift 5
  local out rc
  out="$("$GATE" --ps-file "$ps" --launchctl-file "$lc" --est-file "$est" "$@" 2>&1)"
  rc=$?
  local ok=1
  case "$expect" in
    zero)   [ "$rc" -eq 0 ] || ok=0 ;;
    nonzero) [ "$rc" -ne 0 ] || ok=0 ;;
  esac
  # ⛔ 自相矛盾防护：判失败的场景输出里不得出现「✅ 通过」类文案
  if [ "$expect" = "nonzero" ] && printf '%s' "$out" | grep -q '✅'; then
    ok=0
    printf '      ⛔ 输出含 ✅ 文案但退出码非 0 —— 判据与文案可能脱节\n'
  fi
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

# ---------- bring-up 接入点断言 ----------
# 构造一个隔离的假仓库（只含 bring-up 脚本与 .env.test），用 stub 屏蔽
# docker / launchctl / cloudflared / curl，从而**不产生任何真实副作用**。
# 用法：assert_bringup <场景名> <gate 模式: missing|notexec|present> [期望副作用: none|some]
assert_bringup() {
  local name="$1" mode="$2" expect_effect="${3:-none}"
  local fake="$WORKDIR/fakerepo.$mode"
  local stubs="$WORKDIR/stubs.$mode"
  local logd="$WORKDIR/logs.$mode"
  mkdir -p "$fake/deploy/docker/scripts" "$stubs" "$logd"

  cp "$BRINGUP" "$fake/deploy/docker/bring-up-test-version.sh"
  chmod +x "$fake/deploy/docker/bring-up-test-version.sh"
  : > "$fake/deploy/docker/.env.test"

  case "$mode" in
    missing)  rm -f "$fake/deploy/docker/scripts/check-tunnel-connector-count.sh" ;;
    notexec)
      cp "$GATE" "$fake/deploy/docker/scripts/check-tunnel-connector-count.sh"
      chmod -x "$fake/deploy/docker/scripts/check-tunnel-connector-count.sh"
      ;;
    present)
      cp "$GATE" "$fake/deploy/docker/scripts/check-tunnel-connector-count.sh"
      chmod +x "$fake/deploy/docker/scripts/check-tunnel-connector-count.sh"
      ;;
  esac

  # ---- stub：全部副作用写日志，便于断言「有没有被继续执行」----
  cat > "$stubs/docker" <<'EOF'
#!/usr/bin/env bash
echo "docker $*" >> "$STUB_LOG_DIR/docker.log"
case "$*" in
  *"ps --filter name=autograph-test"*) echo "autograph-test-backend healthy" ;;
esac
exit 0
EOF
  cat > "$stubs/launchctl" <<'EOF'
#!/usr/bin/env bash
echo "launchctl $*" >> "$STUB_LOG_DIR/launchctl.log"
exit 0
EOF
  cat > "$stubs/cloudflared" <<'EOF'
#!/usr/bin/env bash
echo "cloudflared $*" >> "$STUB_LOG_DIR/cloudflared.log"
echo "  CONNECTOR ID 00000000-0000-0000-0000-000000000000"
exit 0
EOF
  cat > "$stubs/curl" <<'EOF'
#!/usr/bin/env bash
echo "curl $*" >> "$STUB_LOG_DIR/curl.log"
echo 200
exit 0
EOF
  chmod +x "$stubs"/*

  # present 模式下让门禁确定失败（0 个 connector ⇒ 退出码 2）
  : > "$WORKDIR/ps.empty2"; : > "$WORKDIR/lc.empty2"; : > "$WORKDIR/est.empty2"
  printf 'PID\tStatus\tLabel\n' > "$WORKDIR/lc.empty2"

  local out rc
  out="$(cd "$fake" && \
    PATH="$stubs:$PATH" STUB_LOG_DIR="$logd" \
    CONNECTOR_PS_FILE="$WORKDIR/ps.empty2" \
    CONNECTOR_LAUNCHCTL_FILE="$WORKDIR/lc.empty2" \
    CONNECTOR_EST_FILE="$WORKDIR/est.empty2" \
    bash deploy/docker/bring-up-test-version.sh 2>&1)"
  rc=$?

  local docker_called=0 launchctl_called=0
  [ -s "$logd/docker.log" ] && docker_called=1
  [ -s "$logd/launchctl.log" ] && launchctl_called=1

  local ok=1
  [ "$rc" -ne 0 ] || { ok=0; printf '      ⛔ 期望退出码非 0，实际 %s\n' "$rc"; }
  printf '%s' "$out" | grep -q '门禁脚本缺失或不可执行' || {
    [ "$mode" = "present" ] || { ok=0; printf '      ⛔ 输出缺少「门禁脚本缺失或不可执行」的 fail-closed 说明\n'; }
  }
  if [ "$expect_effect" = "none" ]; then
    [ "$docker_called" -eq 0 ] || { ok=0; printf '      ⛔ 门禁缺失/不可执行时仍执行了 docker（说明未 fail-closed 中止）\n'; }
    [ "$launchctl_called" -eq 0 ] || { ok=0; printf '      ⛔ 门禁缺失/不可执行时仍执行了 launchctl（说明未 fail-closed 中止）\n'; }
  else
    [ "$docker_called" -eq 1 ] || { ok=0; printf '      ⛔ 期望门禁之前的步骤已执行（docker 被调用），实际未调用\n'; }
    [ "$launchctl_called" -eq 0 ] || { ok=0; printf '      ⛔ 门禁未通过却仍执行了 launchctl（隧道重启没有被门禁拦住）\n'; }
  fi

  if [ "$ok" -eq 1 ]; then
    pass_cnt=$((pass_cnt + 1))
    printf '✅ %s：退出码 %s（副作用：docker=%s launchctl=%s）\n' \
      "$name" "$rc" "$docker_called" "$launchctl_called"
  else
    fail_cnt=$((fail_cnt + 1))
    printf '❌ %s：退出码 %s（副作用：docker=%s launchctl=%s）\n' \
      "$name" "$rc" "$docker_called" "$launchctl_called"
    printf '%s\n' "$out" | sed 's/^/      /'
  fi
  printf '      真实退出码回读：cmd >/dev/null 2>&1; echo $? → %s\n' "$rc"
}

# ---------- 场景 ----------
echo "=== 隧道 connector 门禁自测 ==="
echo "被测脚本：$GATE"
echo "被测接入点：$BRINGUP"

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

# ⑥ 门禁脚本缺失 ⇒ bring-up 必须 fail-closed 拒绝继续（缺口 1）
assert_bringup "场景⑥ 门禁脚本缺失 ⇒ bring-up 拒绝继续" missing none

# ⑦ 放宽 --max-connectors 2 且存在孤儿 ⇒ 门禁仍须非 0（缺口 3：孤儿豁免不存在）
write_fixtures 2 yes
assert_exit nonzero "场景⑦ 放宽 --max-connectors 2 且存在孤儿 ⇒ 仍拒绝" \
  "$FIX_PS" "$FIX_LC" "$FIX_EST" --max-connectors 2

# ⑧ 2 个 connector 全部被 launchd 托管 ⇒ 数量超上限，仍须非 0（缺口 2 的判据源）
write_fixtures 2 yes yes
assert_exit nonzero "场景⑧ 2 个 connector 全部被托管 ⇒ 仍超过上限" \
  "$FIX_PS" "$FIX_LC" "$FIX_EST"

# ⑨ 门禁脚本不可执行 ⇒ bring-up 必须 fail-closed 拒绝继续
assert_bringup "场景⑨ 门禁脚本不可执行 ⇒ bring-up 拒绝继续" notexec none

# ⑩ 门禁存在但未通过 ⇒ bring-up 在门禁处中止（证明接入点自身也被测到）
assert_bringup "场景⑩ 门禁存在但未通过 ⇒ bring-up 中止" present some

# ---------- 汇总 ----------
echo "=== 自测汇总：通过 ${pass_cnt}，失败 ${fail_cnt} ==="
if [ "$fail_cnt" -ne 0 ]; then
  echo "❌ 自测未通过"
  exit 1
fi
echo "✅ 自测全部通过"
exit 0
