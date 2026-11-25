#!/usr/bin/env bash
# ============================================================
# 隧道 connector 数量门禁（BUG-TUNNEL-GATE-01 / -02 / -03）
# ============================================================
# 目的：机器保证「本项目自己的隧道，同一时刻只允许 1 个 connector」。
#       背景：该缺陷已复发五次。孤儿 connector 与 launchd 权威实例并存时，
#       两个 connector 向同一条隧道注册并互相顶替 ⇒ 请求随机落到已无有效
#       边缘连接的实例 ⇒ 固定域名出现 curl 000（40s 超时）。
#
# ⭐ BUG-TUNNEL-GATE-03：隧道已拆分，本门禁**只管自己的隧道**。
#   2026-11-25 前 Autograph 与 StoryFactory **共用** `soloforge` 一条隧道，
#   拆分后 Autograph 用独立的 `autograph-preview`（独立 connector 池）。
#   ⇒ 门禁必须只统计「跑本项目隧道」的 connector：
#     别的隧道（如 StoryFactory 的 `soloforge`）的 connector 与本项目故障域无关，
#     ⛔ 计入就会把「邻居在跑」误判成「本项目有 2 个 connector」⇒ 恒红 ⇒ 门禁失效。
#
# 判据（结构性质 / 语义性质，与命令行写法无关）：
#   0) connector 归属：只统计「命令行中 `run` 之后那个参数**恰好等于** TUNNEL_NAME」
#      的 cloudflared 进程。⛔ 不是子串匹配（否则将来的 `soloforge-preview` 会误伤），
#      ⛔ 也不是「命令行里出现过隧道名」（那会命中 `--config ...config-autograph...`），
#      ⛔ 不绑命令行整体形状（参数顺序可任意变化）。
#   1) connector 数 = 0        → 失败（隧道未运行，不算通过；fail-closed）
#   2) connector 数 > MAX      → 失败（超过允许上限；fail-closed）
#   3) 存在未被 launchd 托管的 connector → 失败（孤儿互顶风险；fail-closed）
#      ⛔ 孤儿豁免不存在：放宽 --max-connectors 也不豁免未托管实例。
#   4) 全部 connector 均被 launchd 托管且未超上限 → 通过
#
#   ⛔ BUG-TUNNEL-GATE-02：判定与文案**同源** —— 先算出唯一结论（VERDICT +
#      EXIT_CODE），再由结论渲染文案；⛔ 不存在「数量已超过上限却判通过」的分支。
#
#   「是否被 launchd 托管」的判据 = launchctl list 中存在该 PID 对应的 label。
#   托管状态「未知」按「未托管」处理（无法证明托管 ⇒ fail-closed）。
#   ⛔ 不用「命令行是否含 --config」当主判据（实测只是巧合，形态可能变）。
#   ⛔ 不用「PPID == 1」当权威证据（实测孤儿实例 PPID 同样是 1）。
#   ⛔ 不用 metrics 端口当判据（实测孤儿为随机高位 20242 / 20243，权威 20241）。
#
# 隧道名 / launchd 服务名的**唯一默认值**在下面两个变量里（AC-8）：
#   TUNNEL_NAME / TUNNEL_LAUNCHD_SERVICE（或 --tunnel-name / --launchd-service 覆盖）。
#   ⛔ 正文里不再散落硬编码的字面量，一律引用变量。
#
# 退出码：
#   0 = 通过
#   1 = 失败：connector 数超过允许上限，或存在未托管的孤儿实例
#   2 = 失败：0 个 connector（隧道未运行）
#   3 = 失败：唯一 connector 未被 launchd 托管（孤儿独占）
#   4 = 用法错误（参数非法 / 注入源不可读）
#
# ---------- 判据源可注入（供隔离环境构造坏输入，不依赖真实进程状态）----------
#   --ps-file <path>          进程表快照（与 `ps -Ao pid=,command=` 同形：PID + 空格 + 命令行）
#   --launchctl-file <path>   launchd 表快照（与 `launchctl list` 同形：PID<TAB>Status<TAB>Label）
#   --est-file <path>         边缘连接数快照（PID<TAB>连接数）
#   --list-file <path>        已算好的 connector 清单（PID<TAB>launchd托管<TAB>连接数<TAB>命令行）
#   默认真实来源：`ps -Ao pid=,command=` / `launchctl list` / `lsof`。
#   ⚠️ 注入的是「原始证据表」，connector 数量、隧道归属与托管判定仍由本脚本计算，
#      避免把判据本身写进 fixture 导致自测变成同义反复。
#   ⚠️ --list-file 的第 4 列（命令行）参与隧道归属判定 ⇒ 必须提供。
#
# 凭据边界：本脚本不读取、不打印任何口令 / token / 隧道凭据文件内容；
#   隧道 UUID、账号 ID 等标识一律不落文档（写 [REDACTED]）。
# ============================================================
set -uo pipefail

EXIT_OK=0
EXIT_MULTI=1
EXIT_NONE=2
EXIT_UNMANAGED=3
EXIT_USAGE=4

# ---------- 本项目隧道的唯一默认值（AC-8：只在这里出现）----------
DEFAULT_TUNNEL_NAME="autograph-preview"
DEFAULT_LAUNCHD_SERVICE="com.autograph.storyfactory-tunnel"

TUNNEL_NAME="${TUNNEL_NAME:-$DEFAULT_TUNNEL_NAME}"
LAUNCHD_SERVICE="${TUNNEL_LAUNCHD_SERVICE:-$DEFAULT_LAUNCHD_SERVICE}"

# 允许同时存在的 connector 数量上限（唯一权威实例 = 1）
MAX_ALLOWED_CONNECTORS="${TUNNEL_MAX_CONNECTORS:-1}"
EDGE_PORT="${TUNNEL_EDGE_PORT:-7844}"

PS_FILE="${CONNECTOR_PS_FILE:-}"
LAUNCHCTL_FILE="${CONNECTOR_LAUNCHCTL_FILE:-}"
EST_FILE="${CONNECTOR_EST_FILE:-}"
LIST_FILE="${CONNECTOR_LIST_FILE:-}"

usage() {
  cat <<'EOF'
用法：
  check-tunnel-connector-count.sh [选项]

选项：
  --tunnel-name <name>      只统计跑这条隧道的 connector（默认 autograph-preview）
  --launchd-service <label> 本项目隧道的 launchd 服务名
                            （默认 com.autograph.storyfactory-tunnel）
  --ps-file <path>          进程表快照（PID 空格 命令行）
  --launchctl-file <path>   launchd 表快照（PID<TAB>Status<TAB>Label）
  --est-file <path>         边缘 ESTABLISHED 连接数快照（PID<TAB>数量）
  --list-file <path>        已算好的 connector 清单
                            （PID<TAB>launchd托管 yes|no<TAB>连接数<TAB>命令行）
  --edge-port <port>        边缘连接端口，默认 7844
  --max-connectors <n>      允许的 connector 数上限，默认 1
  -h, --help                显示本帮助

环境变量等价项：TUNNEL_NAME / TUNNEL_LAUNCHD_SERVICE / CONNECTOR_PS_FILE /
                CONNECTOR_LAUNCHCTL_FILE / CONNECTOR_EST_FILE /
                CONNECTOR_LIST_FILE / TUNNEL_EDGE_PORT / TUNNEL_MAX_CONNECTORS

退出码：0 通过 / 1 超过上限 / 2 无 connector / 3 单实例未被 launchd 托管 / 4 用法错误
EOF
}

while [ "$#" -gt 0 ]; do
  case "$1" in
    --tunnel-name)    [ "$#" -ge 2 ] || { echo "❌ --tunnel-name 缺少参数" >&2; exit "$EXIT_USAGE"; }; TUNNEL_NAME="$2"; shift 2 ;;
    --tunnel-name=*)  TUNNEL_NAME="${1#*=}"; shift ;;
    --launchd-service)   [ "$#" -ge 2 ] || { echo "❌ --launchd-service 缺少参数" >&2; exit "$EXIT_USAGE"; }; LAUNCHD_SERVICE="$2"; shift 2 ;;
    --launchd-service=*) LAUNCHD_SERVICE="${1#*=}"; shift ;;
    --ps-file)        [ "$#" -ge 2 ] || { echo "❌ --ps-file 缺少参数" >&2; exit "$EXIT_USAGE"; }; PS_FILE="$2"; shift 2 ;;
    --ps-file=*)      PS_FILE="${1#*=}"; shift ;;
    --launchctl-file) [ "$#" -ge 2 ] || { echo "❌ --launchctl-file 缺少参数" >&2; exit "$EXIT_USAGE"; }; LAUNCHCTL_FILE="$2"; shift 2 ;;
    --launchctl-file=*) LAUNCHCTL_FILE="${1#*=}"; shift ;;
    --est-file)       [ "$#" -ge 2 ] || { echo "❌ --est-file 缺少参数" >&2; exit "$EXIT_USAGE"; }; EST_FILE="$2"; shift 2 ;;
    --est-file=*)     EST_FILE="${1#*=}"; shift ;;
    --list-file)      [ "$#" -ge 2 ] || { echo "❌ --list-file 缺少参数" >&2; exit "$EXIT_USAGE"; }; LIST_FILE="$2"; shift 2 ;;
    --list-file=*)    LIST_FILE="${1#*=}"; shift ;;
    --edge-port)      [ "$#" -ge 2 ] || { echo "❌ --edge-port 缺少参数" >&2; exit "$EXIT_USAGE"; }; EDGE_PORT="$2"; shift 2 ;;
    --edge-port=*)    EDGE_PORT="${1#*=}"; shift ;;
    --max-connectors) [ "$#" -ge 2 ] || { echo "❌ --max-connectors 缺少参数" >&2; exit "$EXIT_USAGE"; }; MAX_ALLOWED_CONNECTORS="$2"; shift 2 ;;
    --max-connectors=*) MAX_ALLOWED_CONNECTORS="${1#*=}"; shift ;;
    -h|--help)        usage; exit "$EXIT_OK" ;;
    *)                echo "❌ 未知参数：$1" >&2; usage >&2; exit "$EXIT_USAGE" ;;
  esac
done

case "$MAX_ALLOWED_CONNECTORS" in
  ''|*[!0-9]*) echo "❌ --max-connectors 必须是非负整数：$MAX_ALLOWED_CONNECTORS" >&2; exit "$EXIT_USAGE" ;;
esac

# 隧道名 / 服务名必须非空且不含空白（空白会让 token 精确匹配失去意义）
case "$TUNNEL_NAME" in
  '') echo "❌ --tunnel-name 不能为空" >&2; exit "$EXIT_USAGE" ;;
  *[[:space:]]*) echo "❌ --tunnel-name 不能包含空白：$TUNNEL_NAME" >&2; exit "$EXIT_USAGE" ;;
esac
case "$LAUNCHD_SERVICE" in
  '') echo "❌ --launchd-service 不能为空" >&2; exit "$EXIT_USAGE" ;;
esac

for f in "$PS_FILE" "$LAUNCHCTL_FILE" "$EST_FILE" "$LIST_FILE"; do
  if [ -n "$f" ] && [ ! -r "$f" ]; then
    echo "❌ 无法读取注入源文件：$f" >&2
    exit "$EXIT_USAGE"
  fi
done

PIDS=()
MANAGED=()      # yes / no / unknown
LABELS=()       # launchd label（MANAGED=yes 时）
EST=()          # 整数或 unknown
CMDS=()

# ---------- 隧道归属判定（AC-1：精确 token，不绑命令行形状）----------
# 判据：「按空白切分后，某个 token 恰好是 run，紧随其后的 token 恰好等于 TUNNEL_NAME」。
#   ✅ 精确 token 相等 ⇒ 不是子串匹配（`soloforge` 不会命中 `soloforge-preview`）
#   ✅ 只看 run 的下一个 token ⇒ 不会命中 `--config .../config-autograph.yml`
#   ✅ 不关心 run 之前有几个参数、顺序如何 ⇒ 不绑命令行整体形状
#   ⛔ 不要改成 grep 隧道名（子串匹配会误伤同前缀的其它隧道）
cmd_runs_tunnel() {
  local cmd="$1" tok found=0
  local -a toks=()
  IFS=$' \t' read -r -a toks <<< "$cmd"
  for tok in "${toks[@]}"; do
    if [ "$found" -eq 1 ]; then
      [ "$tok" = "$TUNNEL_NAME" ] && return 0
      return 1
    fi
    [ "$tok" = "run" ] && found=1
  done
  return 1
}

# ---------- 原始证据读取 ----------

# 进程表 → "PID<TAB>命令行"
read_ps_table() {
  if [ -n "$PS_FILE" ]; then
    cat "$PS_FILE"
  else
    ps -Ao pid=,command= 2>/dev/null
  fi
}

# launchd 表 → "PID<TAB>Label"
read_launchctl_table() {
  if [ -n "$LAUNCHCTL_FILE" ]; then
    cat "$LAUNCHCTL_FILE"
  else
    launchctl list 2>/dev/null
  fi
}

# 边缘 ESTABLISHED 连接数：PID → 数量
read_est_table() {
  if [ -n "$EST_FILE" ]; then
    cat "$EST_FILE"
    return 0
  fi
  command -v lsof >/dev/null 2>&1 || return 0
  lsof -nP -a -iTCP -sTCP:ESTABLISHED 2>/dev/null \
    | awk -v port=":${EDGE_PORT} (ESTABLISHED)" '
        index($0, port) {
          pid = $2
          c[pid]++
        }
        END {
          for (p in c) printf "%s\t%d\n", p, c[p]
        }'
}

# 该 PID 是否被 launchd 托管；命中则输出 label，否则输出空
launchd_label_for_pid() {
  local target="$1" lpid llbl
  while IFS=$'\t' read -r lpid llbl; do
    case "$lpid" in ''|-|*[!0-9]*) continue ;; esac
    if [ "$lpid" = "$target" ]; then
      printf '%s' "$llbl"
      return 0
    fi
  done < <(read_launchctl_table | awk 'NR>1 && NF>=3 {print $1"\t"$3}')
  return 0
}

est_for_pid() {
  local pid="$1" n
  n="$(read_est_table | awk -v p="$pid" -F'\t' '$1==p {print $2; found=1} END {if(!found) print "unknown"}')"
  case "$n" in ''|*[!0-9]*) n=unknown ;; esac
  printf '%s' "$n"
}

# ---------- 采集 connector 记录 ----------
# 别的隧道 / 非隧道运行器的 cloudflared 进程只做计数（诊断用），⛔ 不进 PIDS。
OTHER_TUNNEL_PIDS=()
OTHER_CLOUDFLARED=0

if [ -n "$LIST_FILE" ]; then
  MODE="已算好的 connector 清单：$LIST_FILE"
  while IFS= read -r line || [ -n "$line" ]; do
    case "$line" in ''|'#'*) continue ;; esac
    pid="$(printf '%s' "$line" | cut -f1)"
    managed="$(printf '%s' "$line" | cut -f2)"
    est="$(printf '%s' "$line" | cut -f3)"
    rest="$(printf '%s' "$line" | cut -f4-)"
    [ -n "$pid" ] || continue
    # 清单同样受隧道归属过滤（第 4 列必须是命令行）
    if ! cmd_runs_tunnel "$rest"; then
      OTHER_TUNNEL_PIDS+=("$pid")
      continue
    fi
    case "$managed" in yes|no) ;; *) managed=unknown ;; esac
    case "$est" in ''|*[!0-9]*) est=unknown ;; esac
    PIDS+=("$pid"); MANAGED+=("$managed"); LABELS+=(""); EST+=("$est"); CMDS+=("$rest")
  done < "$LIST_FILE"
else
  if [ -n "$PS_FILE" ]; then
    MODE="进程表快照 + launchd 表快照（注入）"
  else
    MODE="真实进程状态 + launchd 表"
  fi
  while IFS= read -r line || [ -n "$line" ]; do
    [ -n "$line" ] || continue
    # 进程表行形态：<PID> <空格...> <命令行>
    pid="$(printf '%s' "$line" | sed -E 's/^[[:space:]]*([0-9]+)[[:space:]].*$/\1/')"
    cmd="$(printf '%s' "$line" | sed -E 's/^[[:space:]]*[0-9]+[[:space:]]+//')"
    case "$pid" in ''|*[!0-9]*) continue ;; esac
    [ -n "$cmd" ] || continue
    # 只认 cloudflared 进程
    # ⛔ 不用 basename：macOS 的 basename 遇到 "-xxx" 形态的进程名会报 illegal option
    argv0="${cmd%% *}"
    case "$argv0" in
      */*) argv0="${argv0##*/}" ;;
    esac
    [ "$argv0" = "cloudflared" ] || continue
    OTHER_CLOUDFLARED=$((OTHER_CLOUDFLARED + 1))
    # ⭐ 隧道归属：只保留「跑本项目隧道」的隧道运行器
    if ! cmd_runs_tunnel "$cmd"; then
      case "$cmd" in *tunnel*) OTHER_TUNNEL_PIDS+=("$pid") ;; esac
      continue
    fi
    label="$(launchd_label_for_pid "$pid")"
    if [ -n "$label" ]; then
      PIDS+=("$pid"); MANAGED+=("yes"); LABELS+=("$label")
    else
      PIDS+=("$pid"); MANAGED+=("no"); LABELS+=("")
    fi
    EST+=("$(est_for_pid "$pid")")
    CMDS+=("$cmd")
  done < <(read_ps_table)
fi

count="${#PIDS[@]}"
other_count="${#OTHER_TUNNEL_PIDS[@]}"

# ---------- 事实采集（判定与文案共用同一份数据）----------
# 未被 launchd 托管的 PID 清单。托管状态「未知」按未托管处理 ⇒ fail-closed。
UNMANAGED_PIDS=()
UNKNOWN_PIDS=()
i=0
while [ "$i" -lt "$count" ]; do
  case "${MANAGED[$i]}" in
    yes) ;;
    no)  UNMANAGED_PIDS+=("${PIDS[$i]}") ;;
    *)   UNMANAGED_PIDS+=("${PIDS[$i]}"); UNKNOWN_PIDS+=("${PIDS[$i]}") ;;
  esac
  i=$((i + 1))
done
UNMANAGED_COUNT="${#UNMANAGED_PIDS[@]}"

# ---------- 输出（事实）----------
echo "隧道 connector 门禁（BUG-TUNNEL-GATE-01 / -02 / -03）"
echo "  判据源：$MODE"
echo "  目标隧道：${TUNNEL_NAME}（只统计跑这条隧道的 connector）"
echo "  权威 launchd 服务：$LAUNCHD_SERVICE"
echo "  允许的 connector 数上限：$MAX_ALLOWED_CONNECTORS"
echo "  检测到 connector 数量：$count"
echo "  其中未被 launchd 托管（含托管状态未知）：$UNMANAGED_COUNT"
echo "  不计入的其它隧道 connector 数量：$other_count"
if [ "$other_count" -gt 0 ]; then
  echo "    其它隧道的 PID（与本项目故障域无关，不影响判定）：${OTHER_TUNNEL_PIDS[*]}"
fi

i=0
while [ "$i" -lt "$count" ]; do
  case "${MANAGED[$i]}" in
    yes) mtxt="是（launchd 服务 ${LABELS[$i]:-未知}）" ;;
    no)  mtxt="否（launchd 无记录 ⇒ 孤儿实例）" ;;
    *)   mtxt="未知（无法证明被 launchd 托管）" ;;
  esac
  printf '  - PID %s | launchd 托管: %s | 边缘 ESTABLISHED 连接数: %s\n' \
    "${PIDS[$i]}" "$mtxt" "${EST[$i]}"
  printf '    命令行: %s\n' "${CMDS[$i]}"
  i=$((i + 1))
done

# ---------- 判定（唯一事实源）----------
# ⛔ BUG-TUNNEL-GATE-02 缺口 2：判据与文案必须同源。
#    这里先算出唯一结论（VERDICT + EXIT_CODE），下面再**由结论**渲染文案；
#    ⛔ 不允许存在「数量已超过上限却判通过」的分支（那会让判据与文案脱节）。
#
# 规则（按顺序短路）：
#   R1 count = 0                       → 失败（隧道未运行）
#   R2 count > 上限                    → 失败（超过允许上限）
#   R3 count >= 2 且存在未托管 connector → 失败（孤儿存在；放宽上限也不豁免）
#   R4 count = 1 且未托管/状态未知      → 失败（孤儿独占）
#   R5 其余（全部被 launchd 托管）      → 通过
if [ "$count" -eq 0 ]; then
  VERDICT="no_connector"
  EXIT_CODE=$EXIT_NONE
elif [ "$count" -gt "$MAX_ALLOWED_CONNECTORS" ]; then
  VERDICT="exceeds_limit"
  EXIT_CODE=$EXIT_MULTI
elif [ "$UNMANAGED_COUNT" -gt 0 ]; then
  if [ "$count" -eq 1 ]; then
    VERDICT="single_unmanaged"
    EXIT_CODE=$EXIT_UNMANAGED
  else
    VERDICT="orphan_present"
    EXIT_CODE=$EXIT_MULTI
  fi
else
  VERDICT="ok"
  EXIT_CODE=$EXIT_OK
fi

# ---------- 文案（由结论渲染，绝不另行拼字符串）----------
case "$VERDICT" in
  no_connector)
    echo "❌ 隧道未运行：未检测到任何跑隧道 ${TUNNEL_NAME} 的 cloudflared connector（0 个）。"
    if [ "$other_count" -gt 0 ]; then
      echo "   注意：另有 ${other_count} 个 connector 在跑【别的】隧道，按设计不计入本项目判定。"
    fi
    echo "   处置：用 launchd 拉起本项目的权威实例，例如"
    echo "     launchctl kickstart -k gui/\$(id -u)/${LAUNCHD_SERVICE}"
    echo "   ⛔ 不要用裸 cloudflared 命令手工起隧道（那是孤儿 connector 的来源）。"
    ;;
  exceeds_limit)
    echo "❌ 检测到 ${count} 个跑隧道 ${TUNNEL_NAME} 的 connector 并存，超过允许上限 ${MAX_ALLOWED_CONNECTORS}："
    echo "   孤儿实例与权威实例会互相顶替，表现为固定域名间歇性 curl 000（40s 超时）"
    echo "   —— 这不是跨境延迟，必须先清掉孤儿再下结论。"
    echo "   处置：只 kill 未被 launchd 托管的孤儿 PID；"
    echo "     权威实例（launchd 托管）用 launchctl kickstart -k gui/\$(id -u)/${LAUNCHD_SERVICE} 重启。"
    echo "   ⛔ 不要 kill 权威实例。"
    ;;
  single_unmanaged)
    if [ "${#UNKNOWN_PIDS[@]}" -gt 0 ]; then
      echo "❌ 唯一 connector 的 launchd 托管状态未知（无法证明被 launchd 托管）⇒ 按未托管处理。"
    else
      echo "❌ 唯一 connector 未被 launchd 托管（孤儿独占）：权威实例未运行。"
    fi
    echo "   处置：先 kill 该孤儿 PID，再用 launchctl kickstart -k 拉起本项目 launchd 服务 ${LAUNCHD_SERVICE}。"
    ;;
  orphan_present)
    echo "❌ 检测到 ${count} 个跑隧道 ${TUNNEL_NAME} 的 connector，其中 ${UNMANAGED_COUNT} 个未被 launchd 托管（孤儿实例）。"
    echo "   孤儿实例与权威实例会互相顶替 ⇒ 固定域名间歇性 curl 000（40s 超时）。"
    echo "   ⛔ 放宽上限（当前 ${MAX_ALLOWED_CONNECTORS}）**不豁免**孤儿：孤儿豁免不存在。"
    echo "   处置：只 kill 未被 launchd 托管的孤儿 PID（上面已逐一列出）；"
    echo "     权威实例（launchd 托管）用 launchctl kickstart -k gui/\$(id -u)/${LAUNCHD_SERVICE} 重启。"
    echo "   ⛔ 不要 kill 权威实例。"
    ;;
  ok)
    echo "✅ 检测到 ${count} 个跑隧道 ${TUNNEL_NAME} 的 connector，全部被 launchd 托管，且未超过允许上限 ${MAX_ALLOWED_CONNECTORS}：隧道状态正常。"
    ;;
esac

exit "$EXIT_CODE"
