#!/usr/bin/env bash
# ============================================================
# check-tunnel-connector-count.sh 自测（BUG-TUNNEL-GATE-01 / -02 / -03）
# ============================================================
# 覆盖 connector 输入、**隧道归属过滤**、托管态边界、孤儿豁免边界、接入点 fail-closed。
#
# ① 0 个 connector                        → 非0（隧道未运行）
# ② 1 个 connector 且被 launchd 托管       → 0
# ③ 2 个 connector（权威 + 孤儿）          → 非0（孤儿互顶）
# ④ 3 个 connector                        → 非0
# ⑤ 1 个 connector 但未被 launchd 托管     → 非0（孤儿独占）
# ⑥ 门禁脚本缺失 ⇒ bring-up 拒绝继续       → 非0 且无任何副作用
# ⑦ 放宽 --max-connectors 2 且存在孤儿     → 非0（孤儿豁免不存在）
# ⑧ 2 个 connector 全部被 launchd 托管      → 非0（数量超上限）
# ⑨ 门禁脚本不可执行 ⇒ bring-up 拒绝继续   → 非0 且无任何副作用
# ⑩ 门禁存在但未通过 ⇒ bring-up 中止       → 非0 且确实执行过后续步骤
# ⑪ ⭐ 混合隧道：本项目隧道 1 个（托管）+ 邻居隧道 1 个（托管）
#                                          → 0 且「检测到 connector 数量：1」
#                                            （BUG-TUNNEL-GATE-03 最核心的回归用例）
# ⑫ ⭐ 精确匹配：--tunnel-name soloforge，进程表里同时有 `run soloforge`
#      与 `run soloforge-preview`            → 0 且数量 1（子串匹配会被证伪）
# ⑬ ⭐ 隧道名只出现在 --config 路径里（不是 run 的目标） → 非0 且数量 0
# ⑭ 参数顺序变化（--config 出现在 run 之后）→ 0 且数量 1（不绑命令行形状）
# ⑮ 只有别的隧道在跑，本项目隧道 0 个        → 非0（数量 0，fail-closed）
# ⑯ ⭐ 接入点（AC-7）：门禁通过时 bring-up 必须 kickstart **本项目**的
#      launchd 服务，且 `cloudflared tunnel info` 查**本项目**的隧道
# ⑰ ⭐ 静态守卫（AC-5 / AC-6）：生产脚本不得再指向 StoryFactory 的服务/隧道/日志
#
# ⚠️ 判据用「真实退出码」：cmd >/dev/null 2>&1; echo $?
#    ⛔ 绝不用管道里的 $?（管道会把退出码换成最后一个命令的）。
#
# ⚠️ 注入的是「原始证据表」（进程表 / launchd 表 / 边缘连接数），
#    connector 数量、隧道归属与托管判定仍由被测脚本计算 —— 避免同义反复。
#
# ⚠️ fixture 里的 PID 是构造值；隧道 UUID / 账号 ID 等标识一律不出现（[REDACTED]）。
# ============================================================
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
GATE="$SCRIPT_DIR/check-tunnel-connector-count.sh"
BRINGUP="$(cd "$SCRIPT_DIR/.." && pwd)/bring-up-test-version.sh"

[ -x "$GATE" ] || chmod +x "$GATE" 2>/dev/null

# ---------- 期望值（本项目隧道的唯一事实源）----------
EXPECT_TUNNEL_NAME="autograph-preview"
EXPECT_LAUNCHD_SERVICE="com.autograph.storyfactory-tunnel"
EXPECT_LOG_SUFFIX="Library/Logs/autograph-cloudflared.log"

# ⛔ 下面这两个串是**判据**：断言生产脚本里不得再出现（AC-5 / AC-6）。
#    它们出现在本文件里正是为了做「不得出现」的断言，不是本项目的配置。
FORBIDDEN_SERVICE="com.soloforge.storyfactory-tunnel"
FORBIDDEN_TUNNEL="soloforge"

pass_cnt=0
fail_cnt=0

WORKDIR="$(mktemp -d "${TMPDIR:-/tmp}/tunnel-gate-selftest.XXXXXX")"
# 调试/取证：KEEP_WORKDIR=1 时保留 fixture、stub 日志与假仓库（用于贴出证据）
cleanup() {
  if [ "${KEEP_WORKDIR:-0}" = "1" ]; then
    [ -n "${WORKDIR:-}" ] && echo "ℹ️  KEEP_WORKDIR=1：临时目录已保留 $WORKDIR" >&2
    return 0
  fi
  [ -n "${WORKDIR:-}" ] && rm -rf "$WORKDIR"
}
trap cleanup EXIT

report() {
  local ok="$1" name="$2"; shift 2
  if [ "$ok" -eq 1 ]; then
    pass_cnt=$((pass_cnt + 1))
    printf '✅ %s\n' "$name"
  else
    fail_cnt=$((fail_cnt + 1))
    printf '❌ %s\n' "$name"
  fi
  local d
  for d in "$@"; do printf '      %s\n' "$d"; done
}

# ---------- fixture 构造 ----------
# 权威实例（launchd 托管，带 --config；跑本项目隧道）
AUTH_CMD="/opt/homebrew/bin/cloudflared --config /Users/<user>/.cloudflared/config-autograph.yml --protocol http2 tunnel run $EXPECT_TUNNEL_NAME"
# 孤儿实例（launchd 无记录；实测命令行与权威可完全相同，仅托管态不同）
ORPHAN_CMD="cloudflared tunnel --protocol http2 run $EXPECT_TUNNEL_NAME"
# 邻居项目的实例（跑**别的**隧道，必须不计入）
NEIGHBOR_CMD="/opt/homebrew/bin/cloudflared --config /Users/<user>/.cloudflared/config.yml --protocol http2 tunnel run $FORBIDDEN_TUNNEL"

new_fixture() {
  local tag="$1"
  FIX_PS="$WORKDIR/ps.$tag"
  FIX_LC="$WORKDIR/lc.$tag"
  FIX_EST="$WORKDIR/est.$tag"
  : > "$FIX_PS"; : > "$FIX_EST"
  printf 'PID\tStatus\tLabel\n' > "$FIX_LC"
}

# add_connector <pid> <命令行> [launchd label | -]
add_connector() {
  local pid="$1" cmd="$2" label="${3:--}"
  printf '%s %s\n' "$pid" "$cmd" >> "$FIX_PS"
  printf '%s\t4\n' "$pid" >> "$FIX_EST"
  if [ "$label" != "-" ]; then
    printf '%s\t0\t%s\n' "$pid" "$label" >> "$FIX_LC"
  fi
}

# write_fixtures <connector 数> <首个实例是否被 launchd 托管: yes|no> [其余实例是否也全部被托管: yes|no]
write_fixtures() {
  local n="$1" auth_managed="$2" rest_managed="${3:-no}"
  new_fixture "n.$n.$auth_managed.$rest_managed"
  local i pid cmd label
  for i in $(seq 1 "$n"); do
    pid=$((20000 + i))
    if [ "$i" -eq 1 ]; then cmd="$AUTH_CMD"; else cmd="$ORPHAN_CMD"; fi
    label="-"
    if [ "$i" -eq 1 ] && [ "$auth_managed" = "yes" ]; then label="$EXPECT_LAUNCHD_SERVICE"; fi
    if [ "$i" -gt 1 ] && [ "$rest_managed" = "yes" ]; then label="$EXPECT_LAUNCHD_SERVICE"; fi
    add_connector "$pid" "$cmd" "$label"
  done
}

# ---------- 门禁断言 ----------
GATE_OUT=""
GATE_RC=0

run_gate() {
  GATE_OUT="$("$GATE" "$@" 2>&1)"
  GATE_RC=$?
}

# 门禁输出里的「检测到 connector 数量：N」（唯一权威行）
gate_reported_count() {
  printf '%s\n' "$GATE_OUT" \
    | sed -n 's/^[[:space:]]*检测到 connector 数量：\([0-9][0-9]*\)$/\1/p' \
    | head -1
}

# assert_gate <场景名> <期望: zero|nonzero> <期望数量: N|-|auto> <参数...>
#   auto = 由期望类别的场景给出（zero→1，nonzero→不校验）
assert_gate() {
  local name="$1" expect="$2" want_count="$3"; shift 3
  run_gate "$@"
  local rc="$GATE_RC" ok=1 why=()

  case "$expect" in
    zero)
      [ "$rc" -eq 0 ] || { ok=0; why+=("⛔ 期望退出码 0，实际 $rc"); }
      ;;
    nonzero)
      [ "$rc" -ne 0 ] || { ok=0; why+=("⛔ 期望退出码非 0，实际 $rc"); }
      ;;
  esac

  # ⛔ 自相矛盾防护：判失败的场景输出里不得出现「✅ 通过」类文案
  if [ "$expect" = "nonzero" ] && printf '%s' "$GATE_OUT" | grep -q '✅'; then
    ok=0
    why+=("⛔ 输出含 ✅ 文案但退出码非 0 —— 判据与文案可能脱节")
  fi

  local got
  got="$(gate_reported_count)"

  # connector 数量断言（AC-3：不只看退出码，还要看「只数了 1 个」）
  if [ "$want_count" != "-" ]; then
    if [ "$got" != "$want_count" ]; then
      ok=0
      why+=("⛔ 期望「检测到 connector 数量：${want_count}」，实际「${got:-（未输出该行）}」")
    fi
  fi

  report "$ok" "$name" \
    "退出码 ${rc}（真实退出码回读：cmd >/dev/null 2>&1; echo \$? → ${rc}）" \
    "门禁自报 connector 数量：${got:-（未输出该行）}"
  if [ "$ok" -eq 0 ]; then
    printf '%s\n' "${why[@]}" | sed 's/^/      /'
    printf '%s\n' "$GATE_OUT" | sed 's/^/      | /'
  fi
}

# ---------- bring-up 接入点断言 ----------
# 在隔离的假仓库里跑 bring-up，用 stub 屏蔽 docker / launchctl / cloudflared / curl，
# ⇒ **不产生任何真实副作用**。
# 用法：assert_bringup <场景名> <模式: missing|notexec|gate_fail|gate_pass> <期望副作用: none|some|full>
assert_bringup() {
  local name="$1" mode="$2" expect_effect="${3:-none}"
  local fake="$WORKDIR/fakerepo.$mode"
  local stubs="$WORKDIR/stubs.$mode"
  local logd="$WORKDIR/logs.$mode"
  mkdir -p "$fake/deploy/docker/scripts" "$stubs" "$logd"

  cp "$BRINGUP" "$fake/deploy/docker/bring-up-test-version.sh"
  chmod +x "$fake/deploy/docker/bring-up-test-version.sh"
  : > "$fake/deploy/docker/.env.test"

  local ps_f lc_f est_f
  case "$mode" in
    missing)
      rm -f "$fake/deploy/docker/scripts/check-tunnel-connector-count.sh"
      ;;
    notexec)
      cp "$GATE" "$fake/deploy/docker/scripts/check-tunnel-connector-count.sh"
      chmod -x "$fake/deploy/docker/scripts/check-tunnel-connector-count.sh"
      ;;
    gate_fail)
      cp "$GATE" "$fake/deploy/docker/scripts/check-tunnel-connector-count.sh"
      chmod +x "$fake/deploy/docker/scripts/check-tunnel-connector-count.sh"
      new_fixture "bringup-fail"   # 0 个 connector ⇒ 门禁退出码 2
      ps_f="$FIX_PS"; lc_f="$FIX_LC"; est_f="$FIX_EST"
      ;;
    gate_pass)
      cp "$GATE" "$fake/deploy/docker/scripts/check-tunnel-connector-count.sh"
      chmod +x "$fake/deploy/docker/scripts/check-tunnel-connector-count.sh"
      new_fixture "bringup-pass"   # 1 个被托管的本项目 connector ⇒ 门禁退出码 0
      add_connector 95035 "$AUTH_CMD" "$EXPECT_LAUNCHD_SERVICE"
      ps_f="$FIX_PS"; lc_f="$FIX_LC"; est_f="$FIX_EST"
      ;;
  esac

  # ---- stub：全部副作用写日志，便于断言「有没有被继续执行 / 目标对不对」----
  cat > "$stubs/docker" <<'EOF'
#!/usr/bin/env bash
echo "docker $*" >> "$STUB_LOG_DIR/docker.log"
case "$*" in
  *"ps --filter name=autograph-test"*) echo "autograph-test-backend healthy" ;;
esac
exit 0
EOF
  # launchctl stub 必须同时仿真两个子命令的真实语义（TUNNEL-1 根因就在这里）：
  #   print gui/<uid>/<label>  服务存在 ⇒ exit 0；不存在 ⇒ exit 非 0（本机实测 113）
  #   list                     吐出本机真实存在的两个隧道 label（含邻居项目的），
  #                            这样「bring-up 指向了哪个服务」才由 bring-up 自己的变量决定。
  # ⛔ stub 自己不判断 bring-up 该走哪个分支；它只忠实回放 launchd 表。
  cat > "$stubs/launchctl" <<EOF
#!/usr/bin/env bash
echo "launchctl \$*" >> "\$STUB_LOG_DIR/launchctl.log"
case "\$1" in
  list)
    printf 'PID\\tStatus\\tLabel\\n'
    printf '95035\\t0\\t$EXPECT_LAUNCHD_SERVICE\\n'
    printf '3733\\t0\\t$FORBIDDEN_SERVICE\\n'
    exit 0
    ;;
  print)
    # 第 2 个参数形如 gui/<uid>/<label>；label 是否存在由 LAUNCHCTL_PRINT_RC 决定。
    # 默认：本项目服务与邻居服务均视为存在（exit 0），其余不存在（exit 113）。
    svc="\${2##*/}"
    case "\$svc" in
      "$EXPECT_LAUNCHD_SERVICE"|"$FORBIDDEN_SERVICE") exit "\${LAUNCHCTL_PRINT_RC_EXIST:-0}" ;;
      *) exit "\${LAUNCHCTL_PRINT_RC_MISSING:-113}" ;;
    esac
    ;;
esac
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

  local out rc
  out="$(cd "$fake" && \
    PATH="$stubs:$PATH" STUB_LOG_DIR="$logd" \
    CONNECTOR_PS_FILE="$ps_f" \
    CONNECTOR_LAUNCHCTL_FILE="$lc_f" \
    CONNECTOR_EST_FILE="$est_f" \
    bash deploy/docker/bring-up-test-version.sh 2>&1)"
  rc=$?

  local docker_called=0 launchctl_called=0
  [ -s "$logd/docker.log" ] && docker_called=1
  [ -s "$logd/launchctl.log" ] && launchctl_called=1

  local ok=1 why=()

  case "$expect_effect" in
    none)
      [ "$rc" -ne 0 ] || { ok=0; why+=("⛔ 期望退出码非 0，实际 $rc"); }
      printf '%s' "$out" | grep -q '门禁脚本缺失或不可执行' \
        || { ok=0; why+=("⛔ 输出缺少「门禁脚本缺失或不可执行」的 fail-closed 说明"); }
      [ "$docker_called" -eq 0 ] || { ok=0; why+=("⛔ 门禁缺失/不可执行时仍执行了 docker（未 fail-closed 中止）"); }
      [ "$launchctl_called" -eq 0 ] || { ok=0; why+=("⛔ 门禁缺失/不可执行时仍执行了 launchctl（未 fail-closed 中止）"); }
      ;;
    some)
      [ "$rc" -ne 0 ] || { ok=0; why+=("⛔ 期望退出码非 0，实际 $rc"); }
      [ "$docker_called" -eq 1 ] || { ok=0; why+=("⛔ 期望门禁之前的步骤已执行（docker 被调用），实际未调用"); }
      [ "$launchctl_called" -eq 0 ] || { ok=0; why+=("⛔ 门禁未通过却仍执行了 launchctl（隧道重启没有被门禁拦住）"); }
      ;;
    full)
      # ⭐ AC-7：门禁通过后，bring-up 操作的目标必须**是本项目自己的**隧道/服务
      [ "$rc" -eq 0 ] || { ok=0; why+=("⛔ 期望退出码 0（门禁通过 ⇒ 流程走完），实际 $rc"); }
      local expect_kick="kickstart -k gui/$(id -u)/$EXPECT_LAUNCHD_SERVICE"
      local expect_info="tunnel info $EXPECT_TUNNEL_NAME"
      grep -qF "$expect_kick" "$logd/launchctl.log" 2>/dev/null \
        || { ok=0; why+=("⛔ bring-up 未 kickstart 本项目服务：期望日志含「${expect_kick}」"); }
      grep -qF "$expect_info" "$logd/cloudflared.log" 2>/dev/null \
        || { ok=0; why+=("⛔ bring-up 未查本项目隧道：期望日志含「${expect_info}」"); }
      if grep -qF "$FORBIDDEN_TUNNEL" "$logd/launchctl.log" 2>/dev/null; then
        ok=0; why+=("⛔ bring-up 竟对邻居项目的 launchd 服务执行了操作（日志含 ${FORBIDDEN_TUNNEL}）")
      fi
      if grep -qF "$FORBIDDEN_TUNNEL" "$logd/cloudflared.log" 2>/dev/null; then
        ok=0; why+=("⛔ bring-up 竟查询/运行了邻居项目的隧道（日志含 ${FORBIDDEN_TUNNEL}）")
      fi
      ;;
  esac

  report "$ok" "$name" \
    "退出码 ${rc}（真实退出码回读：cmd >/dev/null 2>&1; echo \$? → ${rc}）" \
    "副作用：docker=$docker_called launchctl=$launchctl_called"
  if [ "$ok" -eq 0 ]; then
    printf '%s\n' "${why[@]}" | sed 's/^/      /'
    printf '%s\n' "$out" | sed 's/^/      | /'
    for lf in "$logd"/launchctl.log "$logd"/cloudflared.log; do
      [ -s "$lf" ] && { printf '      | %s:\n' "$(basename "$lf")"; sed 's/^/      |   /' "$lf"; }
    done
  fi
}

# assert_static <场景名> <文件> <正则> <期望: must|mustnot> [说明]
assert_static() {
  local name="$1" file="$2" pat="$3" expect="$4" note="${5:-}"
  local ok=1 why=()
  if grep -qE "$pat" "$file"; then
    [ "$expect" = "must" ] || { ok=0; why+=("⛔ $file 里出现了不该出现的：/$pat/ ${note}"); }
  else
    [ "$expect" = "mustnot" ] || { ok=0; why+=("⛔ $file 里缺少必需的：/$pat/ ${note}"); }
  fi
  report "$ok" "$name" "文件：$(basename "$file")；判据：/$pat/ 期望 $expect"
  if [ "$ok" -eq 0 ]; then printf '%s\n' "${why[@]}" | sed 's/^/      /'; fi
}

# ---------- 场景 ----------
echo "=== 隧道 connector 门禁自测（BUG-TUNNEL-GATE-01 / -02 / -03）==="
echo "被测脚本：$GATE"
echo "被测接入点：$BRINGUP"
echo "本项目隧道：$EXPECT_TUNNEL_NAME ；launchd 服务：$EXPECT_LAUNCHD_SERVICE"
echo ""

# ① 0 个 connector
new_fixture "empty"
assert_gate "场景① 0 个 connector（隧道未运行）" nonzero 0 \
  --ps-file "$FIX_PS" --launchctl-file "$FIX_LC" --est-file "$FIX_EST"

# ② 1 个 connector 且被 launchd 托管
write_fixtures 1 yes
assert_gate "场景② 1 个权威 connector（launchd 托管）" zero 1 \
  --ps-file "$FIX_PS" --launchctl-file "$FIX_LC" --est-file "$FIX_EST"

# ③ 2 个 connector（权威 + 孤儿）
write_fixtures 2 yes
assert_gate "场景③ 2 个 connector（权威 + 孤儿）" nonzero - \
  --ps-file "$FIX_PS" --launchctl-file "$FIX_LC" --est-file "$FIX_EST"

# ④ 3 个 connector
write_fixtures 3 yes
assert_gate "场景④ 3 个 connector" nonzero - \
  --ps-file "$FIX_PS" --launchctl-file "$FIX_LC" --est-file "$FIX_EST"

# ⑤ 1 个 connector 但未被 launchd 托管（孤儿独占）
write_fixtures 1 no
assert_gate "场景⑤ 1 个 connector 但未被 launchd 托管（孤儿独占）" nonzero 1 \
  --ps-file "$FIX_PS" --launchctl-file "$FIX_LC" --est-file "$FIX_EST"

# ⑥ 门禁脚本缺失 ⇒ bring-up 必须 fail-closed 拒绝继续（缺口 1）
assert_bringup "场景⑥ 门禁脚本缺失 ⇒ bring-up 拒绝继续" missing none

# ⑦ 放宽 --max-connectors 2 且存在孤儿 ⇒ 门禁仍须非 0（孤儿豁免不存在）
write_fixtures 2 yes
assert_gate "场景⑦ 放宽 --max-connectors 2 且存在孤儿 ⇒ 仍拒绝" nonzero - \
  --ps-file "$FIX_PS" --launchctl-file "$FIX_LC" --est-file "$FIX_EST" --max-connectors 2

# ⑧ 2 个 connector 全部被 launchd 托管 ⇒ 数量超上限，仍须非 0
write_fixtures 2 yes yes
assert_gate "场景⑧ 2 个 connector 全部被托管 ⇒ 仍超过上限" nonzero - \
  --ps-file "$FIX_PS" --launchctl-file "$FIX_LC" --est-file "$FIX_EST"

# ⑨ 门禁脚本不可执行 ⇒ bring-up 必须 fail-closed 拒绝继续
assert_bringup "场景⑨ 门禁脚本不可执行 ⇒ bring-up 拒绝继续" notexec none

# ⑩ 门禁存在但未通过 ⇒ bring-up 在门禁处中止（接入点自身也被测到）
assert_bringup "场景⑩ 门禁存在但未通过 ⇒ bring-up 中止" gate_fail some

# ⑪ ⭐ 混合隧道（BUG-TUNNEL-GATE-03 核心回归）：本项目隧道 + 邻居隧道各 1 个，都托管
new_fixture "mixed"
add_connector 95035 "$AUTH_CMD" "$EXPECT_LAUNCHD_SERVICE"
add_connector 95015 "$NEIGHBOR_CMD" "$FORBIDDEN_SERVICE"
assert_gate "场景⑪ 混合隧道：本项目 1 个 + 邻居 1 个，只数本项目 ⇒ 通过" zero 1 \
  --ps-file "$FIX_PS" --launchctl-file "$FIX_LC" --est-file "$FIX_EST"

# ⑫ ⭐ 精确匹配（子串匹配会被证伪）：soloforge 与 soloforge-preview 并存
new_fixture "prefix"
add_connector 30001 "cloudflared --protocol http2 tunnel run $FORBIDDEN_TUNNEL" "$FORBIDDEN_SERVICE"
add_connector 30002 "cloudflared --protocol http2 tunnel run $FORBIDDEN_TUNNEL-preview" "$FORBIDDEN_SERVICE"
assert_gate "场景⑫ 精确隧道名：run soloforge 与 run soloforge-preview ⇒ 只数 1 个" zero 1 \
  --ps-file "$FIX_PS" --launchctl-file "$FIX_LC" --est-file "$FIX_EST" \
  --tunnel-name "$FORBIDDEN_TUNNEL"

# ⑬ ⭐ 隧道名只出现在 --config 路径里（不是 run 的目标）⇒ 数量 0，不得误判
new_fixture "configpath"
add_connector 40001 "cloudflared --config /Users/<user>/.cloudflared/config-$EXPECT_TUNNEL_NAME.yml --protocol http2 tunnel run $FORBIDDEN_TUNNEL" "$FORBIDDEN_SERVICE"
assert_gate "场景⑬ 隧道名只出现在 --config 路径 ⇒ 不计入（数量 0，未运行）" nonzero 0 \
  --ps-file "$FIX_PS" --launchctl-file "$FIX_LC" --est-file "$FIX_EST"

# ⑭ 参数顺序变化（--config 在 run 之后）⇒ 仍须识别（不绑命令行形状）
new_fixture "order"
add_connector 50001 "cloudflared tunnel --protocol http2 --config /Users/<user>/.cloudflared/config-autograph.yml run $EXPECT_TUNNEL_NAME" "$EXPECT_LAUNCHD_SERVICE"
assert_gate "场景⑭ 参数顺序变化（--config 在 run 之后）⇒ 仍识别" zero 1 \
  --ps-file "$FIX_PS" --launchctl-file "$FIX_LC" --est-file "$FIX_EST"

# ⑮ 只有别的隧道在跑 ⇒ 本项目隧道 0 个 ⇒ fail-closed
new_fixture "neighboronly"
add_connector 95015 "$NEIGHBOR_CMD" "$FORBIDDEN_SERVICE"
assert_gate "场景⑮ 只有邻居隧道在跑 ⇒ 本项目数量 0，fail-closed" nonzero 0 \
  --ps-file "$FIX_PS" --launchctl-file "$FIX_LC" --est-file "$FIX_EST"

# ⑯ ⭐ AC-7：门禁通过时，bring-up 必须操作本项目自己的服务与隧道
assert_bringup "场景⑯ 接入点：门禁通过后 kickstart 本项目服务 + 查本项目隧道" gate_pass full

# ---------- TUNNEL-1：launchd 存在性判断的直接断言 ----------
# 场景⑯只断言「最终 kickstart 了本项目服务」，但它的 launchctl stub 的 `list`
# 输出只有 2 行 ⇒ 不足以触发 SIGPIPE ⇒ 即使 bring-up 退回旧写法 `list|grep -q`
# 也能侥幸通过（假绿）。这两个场景**直接**断言 bring-up 里那个判断函数本身：
#   • 判据 = launchd 表里服务条目的真实存在性（launchctl print 的真实退出码）
#   • 变体验证：把判断函数换回旧写法 ⇒ 服务存在却判不存在 ⇒ 必须打红
assert_launchd_iff() {
  local name="$1" fn_src="$2" stubdir="$3" want="$4"
  # ⛔ 不能用 bash -c "$fn_src; if ..."：多行函数定义拼接进 -c 会让解析器把
  #    后面的 `if` 当成函数体残留 ⇒ syntax error。必须落成临时脚本再执行。
  local probe rc out ok
  probe="$WORKDIR/probe.$(printf '%s' "$name" | cksum | cut -d' ' -f1).sh"
  {
    printf '%s\n' "$fn_src"
    printf 'if launchd_service_exists "%s"; then echo KICKSTART; else echo WARN; fi\n' \
      "$EXPECT_LAUNCHD_SERVICE"
  } > "$probe"
  out="$(PATH="$stubdir:$PATH" bash "$probe")"
  rc=$?
  ok=1
  if [ "$out" != "$want" ]; then
    ok=0
    printf '      ⛔ 期望判定 %s，实际 %s（rc=%s）\n' "$want" "${out:-（无输出）}" "$rc"
  fi
  printf '%s  期望 %s / 实际 %s\n' \
    "$( [ "$ok" -eq 1 ] && printf 'PASS' || printf 'FAIL' )" "$want" "${out:-（无输出）}"
  printf '      name=%s stub=%s\n' "$name" "$(basename "$stubdir")"
  if [ "$ok" -eq 1 ]; then pass_cnt=$((pass_cnt + 1)); else fail_cnt=$((fail_cnt + 1)); fi
}

# stub：`print` 严格仿真真实 launchctl（存在 exit 0 / 不存在 exit 113）。
#   mode=normal      list 与 print 一致（服务存在）
#   mode=diverge     ⭐ 决定性分离：list 里查不到本项目服务（如 launchctl 被裁剪 / 只返回
#                    部分域），但 print 报「存在」。真实世界等价于「状态源不同步」。
#                    专用于分离新旧两种判据：旧写法（list|grep -q）看 list ⇒ WARN；
#                    新写法（print）看 print ⇒ KICKSTART。结论相反 ⇒ 变异被确定性杀死。
#   mode=svc-missing list 与 print 一致（服务不存在，label 改为 NOSUCH）
make_launchctl_stub() {
  local dir="$1" mode="${2:-normal}"
  mkdir -p "$dir"
  local exist_label="$EXPECT_LAUNCHD_SERVICE"
  local list_has="yes"
  local print_exist_rc="0"
  case "$mode" in
    diverge)
      # list 查不到该项目服务（模拟 launchctl list 输出不含本项目 label）
      list_has="no"
      print_exist_rc="0"
      ;;
    svc-missing)
      exist_label="com.autograph.NOSUCH-XYZ"
      list_has="no"
      print_exist_rc="113"
      ;;
  esac
  {
    echo '#!/usr/bin/env bash'
    echo "SVC_EXIST='$exist_label'"
    echo "LIST_HAS='$list_has'"
    echo "PRINT_EXIST_RC='$print_exist_rc'"
    echo 'case "$1" in'
    echo '  list)'
    echo "    printf 'PID\\tStatus\\tLabel\\n'"
    echo '    if [ "$LIST_HAS" = "yes" ]; then'
    echo '      printf "94706\\t1\\t%s\\n" "$SVC_EXIST"'
    echo '    fi'
    echo '    exit 0 ;;'
    echo '  print)'
    echo '    svc="${2##*/}"'
    echo '    case "$svc" in'
    echo '      "$SVC_EXIST") exit "$PRINT_EXIST_RC" ;;'
    echo '      *) exit 113 ;;'
    echo '    esac ;;'
    echo 'esac'
    echo 'exit 0'
  } > "$dir/launchctl"
  chmod +x "$dir/launchctl"
}

# 从 bring-up 抽取真实的 launchd_service_exists 定义（判据与生产代码同源）
FN_SRC="$(awk '/^launchd_service_exists\(\)/,/^}/' "$BRINGUP")"
if [ -z "$FN_SRC" ]; then
  report 0 "TUNNEL-1 前置：bring-up 含 launchd_service_exists 定义" "未抽取到函数定义"
else
  make_launchctl_stub "$WORKDIR/stub.svc-exist"
  # 「服务不存在」情形：list 与 print 都报不存在（mode=svc-missing 在 stub 内处理 label）
  make_launchctl_stub "$WORKDIR/stub.svc-missing" svc-missing

  # ⑲ 服务存在 ⇒ 判定存在
  assert_launchd_iff "场景⑲ TUNNEL-1：launchd 服务存在 ⇒ 判定存在（会 kickstart）" \
    "$FN_SRC" "$WORKDIR/stub.svc-exist" KICKSTART
  # ⑳ 服务不存在 ⇒ 判定不存在
  assert_launchd_iff "场景⑳ TUNNEL-1：launchd 服务不存在 ⇒ 判定不存在（不 kickstart）" \
    "$FN_SRC" "$WORKDIR/stub.svc-missing" WARN

  # ㉑ ⭐⭐ 变体验证（确定性，不依赖 SIGPIPE 时序）：
  #    SIGPIPE(141) 是真实竞态——只有真实 launchctl（启动慢、写到已关闭的管道）
  #    才稳定触发；纯 bash stub 无论输出多大都会在 grep 退出前写完 ⇒ rc=0，不可靠。
  #    因此用「list 与 print 结论分离」这一确定性变异来杀旧写法（见㉑b）。
  #    ㉑ 先单独确认旧写法在「list 正常含本项目服务」时判存在（保证变异体的前提成立，
  #       不是因为 stub 太小而侥幸通过）。
  MUTANT_SRC='launchd_service_exists() { launchctl list | grep -q "$1"; }'
  assert_launchd_iff "场景㉑ TUNNEL-1 变异前提：旧写法在 list 含该项目服务时判存在" \
    "$MUTANT_SRC" "$WORKDIR/stub.svc-exist" KICKSTART
  # ㉑b ⭐ 决定性分离：list 报「不存在」但 print 报「存在」的 stub。
  #    这是「生产代码到底信任哪个状态源」的决定性检验：
  #    ⇒ 旧写法（list|grep -q）判 WARN（被 list 误导）
  #    ⇒ 新写法（print）判 KICKSTART（信任真实状态源）
  #    结论相反 ⇒ 把生产代码退回旧写法必然打红（变异被确定性杀死）。
  make_launchctl_stub "$WORKDIR/stub.diverge" diverge
  assert_launchd_iff "场景㉑b TUNNEL-1 变异：旧写法被 list 误导 ⇒ 判不存在（打红）" \
    "$MUTANT_SRC" "$WORKDIR/stub.diverge" WARN
  assert_launchd_iff "场景㉑c TUNNEL-1 反向：同一 stub 下新写法（print）判存在" \
    "$FN_SRC" "$WORKDIR/stub.diverge" KICKSTART
fi

# ㉒ 静态守卫：生产脚本不得用 list 子串匹配判 launchd 存在性（TUNNEL-1 根因写法）
assert_static "场景㉒ TUNNEL-1 静态守卫：接入点不用 list 子串匹配判 launchd 存在性" \
  "$BRINGUP" 'launchctl list[[:space:]]*\|[[:space:]]*grep' mustnot \
  "（pipefail 下 grep -q 早退可致上游 SIGPIPE(141) ⇒ 条件被判假）"
assert_static "场景㉒b TUNNEL-1 静态守卫：接入点用 launchctl print 判存在性" \
  "$BRINGUP" 'launchctl print "gui/\$\(id -u\)/\$1" >/dev/null 2>&1' must \
  "（不经过管道 ⇒ 无 SIGPIPE；判据是 launchd 表里的真实服务条目）"

# ⑰ ⭐ 静态守卫：生产脚本不得再指向 StoryFactory 的服务 / 隧道 / 日志
assert_static "场景⑰a 接入点不含邻居项目的 launchd 服务名" "$BRINGUP" "$FORBIDDEN_SERVICE" mustnot "（kickstart 它 = 重启别人的隧道）"
assert_static "场景⑰b 接入点不含邻居项目的隧道名" "$BRINGUP" "tunnel (info|run) +\"?${FORBIDDEN_TUNNEL}\"?( |$)" mustnot "（查/起别人的隧道）"
assert_static "场景⑰c 接入点日志路径为本项目日志" "$BRINGUP" "$EXPECT_LOG_SUFFIX" must "（AC-5 要求的日志路径）"
assert_static "场景⑰d 门禁文案不指向邻居项目的 launchd 服务" "$GATE" "$FORBIDDEN_SERVICE" mustnot "（AC-6 提示文案）"

# ⑱ ⭐⭐ BUG-TUNNEL-GATE-04：$VAR 紧跟多字节 UTF-8 字符 ⇒ bash 把该字符的
#     首字节当成变量名的一部分 ⇒ `unbound variable` 误报（实测：
#     `$TUNNEL_LAUNCHD_SERVICE，` ⇒ `TUNNEL_LAUNCHD_SERVICE?: unbound variable`）。
#     ⛔ 这类缺陷在 mock 注入式自测里不会暴露（自测不真跑 bash 解析），
#     ⛔ 必须用「真实执行一次 bash 解析」来验，不能只 grep。
#     本场景做静态扫描：任何生产脚本里出现 `$VAR` + 非 ASCII 字符 ⇒ 失败。
#     ⛔ 用 python3 实现，不用 `grep -P`：macOS 自带 BSD grep 不支持 -P
#        （实测 `grep: invalid option -- P`），且 `|| true` 会把该错误吞掉
#        ⇒ 场景恒绿 = 假阳性。⛔ python3 不可用时必须判失败（fail-closed）。
assert_no_raw_unicode_var() {
  local name="$1" file="$2" ok=1 hits=""
  local out
  if ! command -v python3 >/dev/null 2>&1; then
    report 0 "$name" "判据：\$VAR 紧跟非 ASCII 字符 期望 mustnot（⛔ python3 不可用，无法判定 ⇒ fail-closed）"
    return
  fi
  out="$(python3 - "$file" <<'PYEOF'
import re, sys
pat = re.compile(r'\$[A-Za-z_][A-Za-z0-9_]*[^\x00-\x7f]')
try:
    with open(sys.argv[1], encoding='utf-8') as f:
        for i, line in enumerate(f, 1):
            for m in pat.finditer(line):
                print(f"{i}:{m.group()!r}")
except Exception as e:
    print(f"__ERROR__ {e}", file=sys.stderr)
    sys.exit(2)
PYEOF
)" || { report 0 "$name" "判据：\$VAR 紧跟非 ASCII 字符 期望 mustnot（⛔ 扫描失败 ⇒ fail-closed）"; return; }
  if [ -n "$out" ]; then ok=0; hits="$out"; fi
  report "$ok" "$name" "文件：$(basename "$file")；判据：\$VAR 紧跟非 ASCII 字符 期望 mustnot"
  if [ "$ok" -eq 0 ]; then printf '%s\n' "$hits" | sed 's/^/      /'; fi
}
assert_no_raw_unicode_var "场景⑱ 接入点无「\$VAR 紧跟多字节字符」（unbound variable 陷阱）" "$BRINGUP"
assert_no_raw_unicode_var "场景⑱ 门禁无「\$VAR 紧跟多字节字符」（unbound variable 陷阱）" "$GATE"


# ---------- 汇总 ----------
echo ""
echo "=== 自测汇总：通过 ${pass_cnt}，失败 ${fail_cnt} ==="
if [ "$fail_cnt" -ne 0 ]; then
  echo "❌ 自测未通过"
  exit 1
fi
echo "✅ 自测全部通过"
exit 0
