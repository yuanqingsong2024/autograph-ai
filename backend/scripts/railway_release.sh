#!/usr/bin/env bash
# =============================================================================
# railway_release.sh — Railway pre-deploy（releaseCommand）守卫脚本
#
# 背景（RDG-01 · railway-deploy-guard-现状与方案-2026-11-04.md）：
#   railway.json 的 deploy.releaseCommand 原本是无条件执行
#   `cd backend && alembic upgrade head`，任何环境（含未来的 staging 等
#   非生产环境）都会跑迁移。本脚本把「是否执行迁移」改为按 Railway 注入的
#   环境变量判断，避免非生产环境误触发数据库迁移。
#
# 加固（RAIL-GUARD-01 · 2026-11-07）：仅按环境名判定存在致命缺口 ——
#   只要触发器把「任意分支」（例如 develop）推上生产，脚本就会执行生产迁移。
#   因此新增「分支闸门」：生产语义下的迁移还要求 RAILWAY_GIT_BRANCH ∈ 发布
#   白名单，否则 fail-closed（拒绝迁移 + 非零退出码阻塞部署）。
#
# 判定模型（可核对，见 docs/deploy/railway-release-guard.md）：
#   - 依据变量：RAILWAY_ENVIRONMENT_NAME（"The environment name of the
#     service instance"，官方 https://docs.railway.com/variables/reference）
#     与 RAILWAY_GIT_BRANCH（"The branch that triggered the deployment"）。
#   - 第一层（环境）：RAILWAY_ENVIRONMENT_NAME ∈ PROD_ENVS     ⇒ 需要迁移
#                     RAILWAY_ENVIRONMENT_NAME ∈ NON_PROD_ENVS ⇒ 跳过（exit 0）
#                     缺失或未知名：legacy 模式 ⇒ 按历史行为「需要迁移」+ 告警
#                                   strict 模式 ⇒ 拒绝（exit 3 / 4）
#                     ★ 大小写不敏感（RAIL-ENV-CASE · 2026-11-07）：环境名是
#                     面板里用户自定义的值，官方不保证大小写形式（见过 Production）。
#                     比较时两侧统一转小写，日志仍打印原始值 + 归一化比对说明。
#                     名单内容不变（默认生产名单仍只有 production）。
#                     对照：分支名比较**仍大小写敏感**（git 分支名大小写敏感），
#                     故 in_list（精确）用于分支、in_list_ci（忽略大小写）用于环境。
#   - 第二层（分支闸门，仅对「需要迁移」的判定生效）：
#                     RAILWAY_BRANCH_GATE=off          ⇒ 不检查（回滚开关）
#                     RAILWAY_GIT_BRANCH 为空          ⇒ block（exit 5）
#                     RAILWAY_GIT_BRANCH ∉ 白名单      ⇒ block（exit 6）
#                     RAILWAY_GIT_BRANCH ∈ 白名单      ⇒ 执行迁移
#   - 分支闸门的覆盖范围 = 所有最终判定为「需要迁移」的路径（生产名单 + legacy
#     兜底兜到的缺失/未知环境名），因为「执行迁移」才是风险动作本身。
#   - 第三层（库目标守卫，仅对「需要迁移」的判定生效）：
#                     DATABASE_TYPE=sqlite（显式）且 DATABASE_URL 为 postgres 前缀
#                     ⇒ block（exit 7）
#                     理由（RDG-01 §1.9）：resolve_db_url 的优先级里「显式
#                     DATABASE_TYPE=sqlite」**高于** postgres URL ⇒ 迁移会静默落进
#                     容器内 SQLite 文件（RC=0、PG 库零变更 = 静默失效）。这是
#                     fail-closed 的对象，不能只告警放行。
#   - 第三层的覆盖范围 = 所有最终判定为「需要迁移」的路径（生产名单 + legacy
#     兜底兜到的缺失/未知环境名）；skip（非生产）路径不受影响。
#   - 本地安全互锁：若所有 Railway 运行时注入变量均未设置，判定为「非 Railway
#     运行时」，强制 dry-run，绝不执行迁移；此时分支闸门与库目标守卫都只做提示
#     不置非零退出码。
#
# 使用：
#   bash backend/scripts/railway_release.sh            # 按判定执行（Railway 内）
#   bash backend/scripts/railway_release.sh --dry-run  # 只判定并打印，不执行
#   bash backend/scripts/railway_release.sh --check    # 同 --dry-run（只读自查）
#   bash backend/scripts/railway_release.sh --help
#
# 退出码：
#   0 = 跳过迁移 / dry-run / 分支闸门通过且迁移成功
#   2 = 参数错误        3 = strict 模式缺环境名    4 = strict 模式未知环境名
#   5 = 分支闸门拦截：RAILWAY_GIT_BRANCH 缺失（fail-closed）
#   6 = 分支闸门拦截：分支不在发布白名单（fail-closed）
#   7 = 库目标守卫拦截：DATABASE_TYPE=sqlite 且 DATABASE_URL 为 postgres 前缀
#       （fail-closed；显式 sqlite 会覆盖 postgres URL，迁移会静默落进容器内 SQLite）
#
# 可覆盖变量（测试注入用，勿在生产随意设置）：
#   ALEMBIC_BIN                 默认为 alembic，测试可注入桩
#   RAILWAY_RELEASE_MODE        legacy（默认）| strict —— 只影响「环境名缺失/未知」的处置
#   RAILWAY_PROD_ENVS           逗号/空格分隔的「生产环境名」名单，默认 production
#                               匹配时两侧忽略大小写（Production / PRODUCTION 均命中）
#   RAILWAY_NON_PROD_ENVS       逗号/空格分隔的「非生产环境名」名单
#                               默认 "staging develop dev preview test qa"
#                               匹配时同样忽略大小写（Staging / STAGING 均命中）
#   RAILWAY_RELEASE_BRANCHES    发布分支白名单（逗号/空格分隔），默认 release
#                               ⚠ 分支名匹配**大小写敏感**（git 分支名语义），不做归一化
#   RAILWAY_BRANCH_GATE         enforce（默认）| off —— off 完全恢复旧行为（回滚开关）
#   RAILWAY_BRANCH_GATE_MISSING block（默认）| allow —— 仅控制「分支变量缺失」一档
#                               的处置；allow 用于面板确实不注入该变量时的应急放行
#   RAILWAY_RELEASE_FORCE_EXECUTE=1  历史遗留开关；本地互锁优先，仍保持 dry-run
#
# 已知陷阱（RDG-01 §1.9）说明：env.py 侧「DATABASE_TYPE 默认 sqlite 导致
# DATABASE_URL 被忽略」的历史缺陷已由 resolve_db_url 修复，迁移链路不再依赖
# 本脚本。但**面板变量误配**（显式 DATABASE_TYPE=sqlite 与 postgres URL 同时
# 存在）仍会让 resolve_db_url 采用 sqlite，迁移静默落进容器内 SQLite 文件
# （RC=0、PG 库零变更）。本脚本据此新增第三层「库目标守卫」：对「需要迁移」的
# 判定 fail-closed（exit 7）。本脚本不改 env.py、不改 resolve_db_url。
# =============================================================================
set -euo pipefail

SCRIPT_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
REPO_ROOT=$(cd -- "$SCRIPT_DIR/../.." && pwd)
BACKEND_DIR="$REPO_ROOT/backend"
ALEMBIC_BIN="${ALEMBIC_BIN:-alembic}"
MODE="${RAILWAY_RELEASE_MODE:-legacy}"
PROD_ENVS="${RAILWAY_PROD_ENVS:-production}"
NON_PROD_ENVS="${RAILWAY_NON_PROD_ENVS:-staging develop dev preview test qa}"
BRANCH_GATE="${RAILWAY_BRANCH_GATE:-enforce}"
BRANCH_GATE_MISSING="${RAILWAY_BRANCH_GATE_MISSING:-block}"

# 发布白名单：显式设置（含显式设为空）优先，未设置则默认 release。
if [ -n "${RAILWAY_RELEASE_BRANCHES+x}" ]; then
  RELEASE_BRANCHES_RAW="$RAILWAY_RELEASE_BRANCHES"
else
  RELEASE_BRANCHES_RAW="release"
fi
# 逗号/空白统一成单空格分隔，便于 in_list 按词比较。
RELEASE_BRANCHES=$(printf '%s' "$RELEASE_BRANCHES_RAW" | tr ',' ' ' | tr -s '[:space:]' ' ')
RELEASE_BRANCHES="${RELEASE_BRANCHES# }"
RELEASE_BRANCHES="${RELEASE_BRANCHES% }"

# 分支值归一化：容忍 refs/heads/ 与 origin/ 前缀（日志/面板可能带前缀）。
BRANCH_RAW="${RAILWAY_GIT_BRANCH:-}"
BRANCH="${BRANCH_RAW#refs/heads/}"
BRANCH="${BRANCH#origin/}"

DRY_RUN=0
CHECK=0
LOCAL_ONLY=0
DECISION=""
GATE="pass"

log()  { printf '[railway-release] %s\n' "$*"; }
warn() { printf '[railway-release][WARN]  %s\n' "$*" >&2; }
err()  { printf '[railway-release][ERROR] %s\n' "$*" >&2; }

usage() {
  cat <<'EOF'
用法: railway_release.sh [--check|--dry-run|--help]

判定并（在 Railway 运行时内）按环境与分支执行 alembic 迁移。
  --check / --dry-run  只打印判定与环境自查，不执行迁移
  --help               显示本帮助

退出码: 0 跳过/dry-run/迁移成功; 2 参数错误; 3 strict 缺环境名;
        4 strict 未知环境名; 5 分支变量缺失被闸门拦截; 6 分支不在白名单被闸门拦截;
        7 库目标守卫拦截(DATABASE_TYPE=sqlite + postgres DATABASE_URL)
EOF
}

for arg in "$@"; do
  case "$arg" in
    --check)   CHECK=1; DRY_RUN=1 ;;
    --dry-run) DRY_RUN=1 ;;
    --help)    usage; exit 0 ;;
    *)
      err "未知参数: $arg"
      usage >&2
      exit 2
      ;;
  esac
done

# ---------- 可读失败信息：哪一行失败 / 哪个环境 / 哪个分支 / 决策 ----------
trap 'err "脚本失败于第 ${LINENO} 行（mode=${MODE}, gate=${BRANCH_GATE}, env=${RAILWAY_ENVIRONMENT_NAME:-<unset>}, branch=${RAILWAY_GIT_BRANCH:-<unset>}, decision=${DECISION:-n/a}, gate_result=${GATE:-n/a}）；未完成迁移" ' ERR

# ---------- 工具函数 ----------
in_list() { # in_list needle "a b c" → 0/1（按空格分词、精确比较；用于分支名）
  local needle="$1" item
  for item in $2; do
    [ "$item" = "$needle" ] && return 0
  done
  return 1
}

# 环境名专用的小写归一化。环境名是面板里的自定义值（官方不保证大小写形式），
# 比较时必须忽略大小写；只影响「比较」，调用方仍负责打印原始值。
# 注意：bash 3.2 无 ${var,,}，统一用 tr 实现。
to_lower() { printf '%s' "${1:-}" | tr '[:upper:]' '[:lower:]'; }

in_list_ci() { # in_list_ci needle "A B C" → 0/1（按空格分词、忽略大小写；用于环境名）
  local needle_lc item
  needle_lc=$(to_lower "$1")
  for item in $2; do
    [ "$(to_lower "$item")" = "$needle_lc" ] && return 0
  done
  return 1
}

any_railway_var_set() {
  [ -n "${RAILWAY_ENVIRONMENT_NAME:-}" ] && return 0
  [ -n "${RAILWAY_ENVIRONMENT_ID:-}" ]   && return 0
  [ -n "${RAILWAY_PROJECT_ID:-}" ]       && return 0
  [ -n "${RAILWAY_SERVICE_ID:-}" ]       && return 0
  [ -n "${RAILWAY_DEPLOYMENT_ID:-}" ]    && return 0
  return 1
}

# ---------- 环境自查（只读，输出不留密钥） ----------
print_envs() {
  log "环境自查:"
  log "  RAILWAY_ENVIRONMENT_NAME = ${RAILWAY_ENVIRONMENT_NAME:-<unset>}"
  log "  环境名归一化比对         = 原文 '${RAILWAY_ENVIRONMENT_NAME:-<unset>}' → 比较值 '$(to_lower "${RAILWAY_ENVIRONMENT_NAME:-}")'（环境名匹配忽略大小写）"
  log "  名单归一化比对           = 生产 '$(to_lower "$PROD_ENVS")' / 非生产 '$(to_lower "$NON_PROD_ENVS")'（同样忽略大小写）"
  log "  分支名比较策略           = 大小写敏感（git 语义；不做归一化）"
  log "  RAILWAY_PROJECT_NAME     = ${RAILWAY_PROJECT_NAME:-<unset>}"
  log "  RAILWAY_SERVICE_NAME     = ${RAILWAY_SERVICE_NAME:-<unset>}"
  # 注意：变量后紧跟中文时必须用 ${VAR} 花括号形式。bash 3.2 在非 C locale 下
  # 会把 $VAR 之后的多字节字符当作变量名的一部分，导致 "unbound variable" 崩溃
  # （编排方 2026-11-07 实测：LC_CTYPE=C.UTF-8 下 $BRANCH） 直接 exit 127）。
  log "  RAILWAY_GIT_BRANCH       = ${RAILWAY_GIT_BRANCH:-<unset>}${BRANCH:+（归一化: ${BRANCH}）}"
  log "  RAILWAY_GIT_COMMIT_SHA   = ${RAILWAY_GIT_COMMIT_SHA:-<unset>}"
  log "  RAILWAY_RELEASE_MODE     = ${MODE} (RAILWAY_RELEASE_MODE)"
  log "  发布分支白名单           = ${RELEASE_BRANCHES:-<empty>} (RAILWAY_RELEASE_BRANCHES)"
  log "  RAILWAY_BRANCH_GATE      = ${BRANCH_GATE}（缺分支处置=${BRANCH_GATE_MISSING}）"
}

# ---------- 库目标脱敏检查（只打印类型前缀，绝不打印连接串） ----------
# DB_TARGET_GATE 取值：
#   pass          = 库目标配置无静默失效风险
#   block-sqlite  = 显式 DATABASE_TYPE=sqlite 且 DATABASE_URL 为 postgres 前缀
#                    ⇒ resolve_db_url 会采用 sqlite（覆盖 postgres URL），
#                      迁移会静默落进容器内 SQLite 文件（RC=0、PG 库零变更）。
#                    这是**静默失效**，必须 fail-closed（exit 7），不能只告警。
# 本函数只做判定与脱敏打印；是否置非零退出码由「需要迁移」的判定结果决定
# （非生产 skip 路径不报错；本地安全互锁路径只提示）。
DB_TARGET_GATE="pass"
print_db_target() {
  local db_type="${DATABASE_TYPE:-<unset>}"
  local url="${DATABASE_URL:-}"
  local prefix="<unset>"
  # 归一化后的类型（与 resolve_db_url 一致：strip + lower ⇒ "SQLite " 等价 "sqlite"）
  local db_type_norm
  db_type_norm=$(printf '%s' "$db_type" | tr -d '[:space:]' | tr '[:upper:]' '[:lower:]')
  case "$url" in
    postgresql://*) prefix="postgresql://" ;;
    postgres://*)   prefix="postgres://" ;;
    sqlite:*)       prefix="sqlite:" ;;
    "")             prefix="<unset>" ;;
    *)              prefix="<other-非标准前缀>" ;;
  esac
  log "  DATABASE_TYPE            = ${db_type}"
  log "  DATABASE_URL 前缀(脱敏)  = ${prefix}"
  if [ "$db_type_norm" = "sqlite" ]; then
    # 与 resolve_db_url 第 2 档一致的判据：URL 以 postgres 开头（含 postgres:// / postgresql://）。
    # 只比对前缀，绝不打印 URL 本体（口令不得出现在日志里）。
    local url_lc
    url_lc=$(printf '%s' "$url" | tr '[:upper:]' '[:lower:]')
    case "$url_lc" in
      postgres*)
        warn "检测到 DATABASE_TYPE=sqlite 但 DATABASE_URL 为 postgres 前缀。"
        warn "env.py 的 resolve_db_url 优先级中「显式 DATABASE_TYPE=sqlite」会覆盖 DATABASE_URL（RDG-01 §1.9），"
        warn "迁移会落入容器内 SQLite。请在 Railway 面板修正变量（RDG-01 §3.5 确认项 4），本脚本不改 env.py。"
        DB_TARGET_GATE="block-sqlite"
        ;;
    esac
  fi
  if [ "$prefix" = "<unset>" ] && [ "$db_type_norm" != "sqlite" ]; then
    warn "DATABASE_URL 未设置：若真的执行迁移，将落到默认 SQLite，请先在面板确认变量（RDG-01 §3.5）。"
  fi
}

# ---------- 本地安全互锁：非 Railway 运行时强制 dry-run ----------
if ! any_railway_var_set; then
  LOCAL_ONLY=1
  warn "未检测到任何 Railway 运行时注入变量"
  warn "  （RAILWAY_ENVIRONMENT_NAME / RAILWAY_ENVIRONMENT_ID / RAILWAY_PROJECT_ID / RAILWAY_SERVICE_ID / RAILWAY_DEPLOYMENT_ID 均未设置）。"
  warn "  判定为本地/非 Railway 运行时，强制 dry-run —— 本次绝不执行迁移。"
  if [ "${RAILWAY_RELEASE_FORCE_EXECUTE:-0}" = "1" ]; then
    warn "  注：RAILWAY_RELEASE_FORCE_EXECUTE=1 但无任何 Railway 注入变量，仍保持 dry-run（互锁优先）。"
  fi
  DRY_RUN=1
fi

print_envs
print_db_target

# 白名单为空的兜底：显式清空会被解释为「无任何分支可迁移」，极易误阻塞，改为
# 回落到默认 release 并大声告警（fail-closed 的是「分支不在白名单」，不是白名单本身失效）。
if [ -z "$RELEASE_BRANCHES" ]; then
  warn "RAILWAY_RELEASE_BRANCHES 归一化后为空（收到 '${RELEASE_BRANCHES_RAW}'）；回落到默认白名单 'release'。"
  RELEASE_BRANCHES="release"
fi

# ---------- 第一层决策：环境 ----------
# 环境名比较忽略大小写（RAIL-ENV-CASE）：Railway 的 RAILWAY_ENVIRONMENT_NAME 是面板
# 里用户自定义的值，官方不保证大小写形式；比较前两侧统一转小写，日志仍打印原始值。
# 名单内容不变（默认生产名单仍然只有 production）。
ENV_NAME="${RAILWAY_ENVIRONMENT_NAME:-}"
ENV_NAME_LC=$(to_lower "$ENV_NAME")
PROD_ENVS_LC=$(to_lower "$PROD_ENVS")
NON_PROD_ENVS_LC=$(to_lower "$NON_PROD_ENVS")

if [ -z "$ENV_NAME" ]; then
  log "  RAILWAY_ENVIRONMENT_NAME=<unset>（branch=${BRANCH:-<unset>}）"
  if [ "$MODE" = "strict" ]; then
    err "未取到 Railway 官方注入变量 RAILWAY_ENVIRONMENT_NAME（参考 https://docs.railway.com/variables/reference ）；"
    err "strict 模式下拒绝执行迁移，避免环境判定失配。branch=${BRANCH:-<unset>}"
    exit 3
  fi
  warn "未取到 RAILWAY_ENVIRONMENT_NAME；legacy 模式按历史行为继续走「需要迁移」判定，"
  warn " 并请到面板/部署日志核对该变量的实际取值（RDG-01 §3.4）。"
  DECISION="migrate"
elif in_list_ci "$ENV_NAME" "$PROD_ENVS"; then
  log "  环境名 '$ENV_NAME' ∈ 生产名单（原始名单 '${PROD_ENVS}'；忽略大小写比较值 '${ENV_NAME_LC}' ∈ '${PROD_ENVS_LC}'）"
  DECISION="migrate"
elif in_list_ci "$ENV_NAME" "$NON_PROD_ENVS"; then
  log "  环境名 '$ENV_NAME' ∈ 非生产名单（原始名单 '${NON_PROD_ENVS}'；忽略大小写比较值 '${ENV_NAME_LC}' ∈ '${NON_PROD_ENVS_LC}'）"
  DECISION="skip"
else
  log "  环境名 '$ENV_NAME'（忽略大小写比较值 '${ENV_NAME_LC}'）不在生产名单（原始 '${PROD_ENVS}'；比较值 '${PROD_ENVS_LC}'），也不在非生产名单（原始 '${NON_PROD_ENVS}'；比较值 '${NON_PROD_ENVS_LC}'）"
  if [ "$MODE" = "strict" ]; then
    err "strict 模式下未知环境名 '$ENV_NAME'，拒绝执行迁移（宁可阻塞部署，不做静默跳过）。branch=${BRANCH:-<unset>}"
    exit 4
  fi
  warn "legacy 模式下未知环境名按历史行为走「需要迁移」判定（不改变生产语义）；若这是非生产环境，请把它加入 RAILWAY_NON_PROD_ENVS。"
  DECISION="migrate"
fi

# ---------- 执行前早退：非生产跳过 ----------
if [ "$DECISION" = "skip" ]; then
  log "决策=skip：环境 '$ENV_NAME' 判定为非生产，跳过数据库迁移（仅记录，不阻塞部署）。"
  exit 0
fi

# ---------- 第三层决策：库目标守卫（仅对「需要迁移」） ----------
# 判据：显式 DATABASE_TYPE=sqlite 且 DATABASE_URL 为 postgres 前缀。
# 依据 RDG-01 §1.9 / §3.5 确认项 4：resolve_db_url 的优先级里「显式 sqlite」
# 覆盖 postgres URL ⇒ 迁移会静默落进容器内 SQLite 文件（RC=0、PG 库零变更）。
# 这是静默失效，必须 fail-closed（exit 7）阻塞部署，不能只告警放行。
#
# 放在分支闸门**之前**：这是与分支无关的「面板变量误配」事实，先报出来对运维
# 更有指向性；且使生产 + 误配组合的退出码恒为 7，不被分支闸门的 5/6 掩盖。
if [ "$DB_TARGET_GATE" = "block-sqlite" ]; then
  err "库目标守卫拒绝执行迁移（fail-closed，阻塞本次部署）。"
  err "  判定到的环境名     : ${ENV_NAME:-<unset>}"
  err "  判定到的分支       : ${BRANCH:-<unset>}"
  err "  冲突项             : DATABASE_TYPE=sqlite 与 DATABASE_URL 的 postgres 前缀同时存在"
  err "  影响               : resolve_db_url 优先采用显式 sqlite（忽略 DATABASE_URL），"
  err "                       迁移会落入容器内 SQLite 文件，生产 PG 库零变更（静默失效）"
  err "  处置：① 在 Railway 面板删除/修正 DATABASE_TYPE=sqlite（保持 DATABASE_URL 指向 postgres）；"
  err "       ② 若确需 sqlite 语义，说明这不是生产发布路径，应把该环境加入 RAILWAY_NON_PROD_ENVS；"
  err "       ③ 应急回滚：本守卫没有 off 开关（它挡住的是静默失效，不是流程摩擦）。"
  err "  说明：前置脚本未执行 alembic，数据库未被改动；错误信息仅含类型与前缀，不含连接串/口令。"
  if [ "$LOCAL_ONLY" -eq 1 ]; then
    warn "本地安全互锁优先：本次为非 Railway 运行时的自查，库目标守卫结论仅提示，不置非零退出码（仍绝不执行迁移）。"
  else
    exit 7
  fi
fi

# ---------- 第二层决策：分支闸门（仅对「需要迁移」） ----------
GATE="pass"
if [ "$BRANCH_GATE" = "off" ]; then
  warn "分支闸门已关闭（RAILWAY_BRANCH_GATE=off）：不检查分支，等同加固前的历史行为。"
elif [ -z "$BRANCH" ]; then
  if [ "$BRANCH_GATE_MISSING" = "allow" ]; then
    warn "RAILWAY_GIT_BRANCH 未注入（RAILWAY_BRANCH_GATE_MISSING=allow ⇒ 应急放行，fail-open）：本次按历史行为继续。"
  else
    GATE="block-missing"
  fi
elif in_list "$BRANCH" "$RELEASE_BRANCHES"; then
  log "分支闸门通过：branch '$BRANCH' ∈ 发布白名单（${RELEASE_BRANCHES}）"
else
  GATE="block-branch"
fi

if [ "$GATE" != "pass" ]; then
  err "分支闸门拒绝执行迁移（fail-closed，阻塞本次部署）。"
  err "  判定到的环境名 : ${ENV_NAME:-<unset>}"
  err "  判定到的分支   : ${BRANCH:-<unset>}"
  err "  发布白名单     : ${RELEASE_BRANCHES}（来自 RAILWAY_RELEASE_BRANCHES）"
  if [ "$GATE" = "block-missing" ]; then
    err "  缺失项         : RAILWAY_GIT_BRANCH 未注入 —— 无法证明本次部署来自发布分支"
  else
    err "  不符项         : RAILWAY_GIT_BRANCH=${BRANCH} 不在发布白名单内"
  fi
  err "  处置：① 面板把该服务 Trigger Branch 改为发布分支（默认 release），并让发布分支承载迁移；"
  err "       ② 如确有多个发布分支，在面板设置 RAILWAY_RELEASE_BRANCHES=release,hotfix 覆盖白名单；"
  err "       ③ 应急回滚：设置 RAILWAY_BRANCH_GATE=off 恢复旧行为（生产迁移照旧执行，风险自担）。"
  err "  说明：前置脚本未执行 alembic，数据库未被改动。"
  if [ "$LOCAL_ONLY" -eq 1 ]; then
    warn "本地安全互锁优先：本次为非 Railway 运行时的自查，闸门结论仅提示，不置非零退出码（仍绝不执行迁移）。"
  elif [ "$GATE" = "block-missing" ]; then
    exit 5
  else
    exit 6
  fi
fi

# ---------- 执行 ----------
if [ "$DRY_RUN" -eq 1 ]; then
  log "决策=migrate，但处于 dry-run/check 模式：本次未执行迁移。"
  log "  将执行的命令（未运行）：(cd backend && ${ALEMBIC_BIN} upgrade head)"
  exit 0
fi

log "决策=migrate：开始执行数据库迁移（分支 '${BRANCH}' 已通过闸门）。"
cd "$BACKEND_DIR"
"$ALEMBIC_BIN" upgrade head
log "数据库迁移执行完成（exit=0）。"
