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
# 判定模型（可核对，见同目录文档 docs/deploy/railway-release-guard.md）：
#   - 判定依据变量：RAILWAY_ENVIRONMENT_NAME
#     （官方变量参考 https://docs.railway.com/variables/reference
#      "The environment name of the service instance"，RDG-01 §7.3 已核实；
#      不用 RAILWAY_ENVIRONMENT —— 官方未在变量参考表给出明确取值语义）
#   - RAILWAY_ENVIRONMENT_NAME ∈ PROD_ENVS     ⇒ 执行迁移（生产语义与现状一致）
#   - RAILWAY_ENVIRONMENT_NAME ∈ NON_PROD_ENVS ⇒ 跳过迁移（仅记录，不阻塞部署）
#   - RAILWAY_ENVIRONMENT_NAME 缺失或不在名单内：
#       legacy 模式（默认）⇒ 按历史行为执行迁移 + 大声告警（不改变生产语义，
#                            不产生 RDG-01 担心的「生产静默跳过迁移」）
#       strict 模式        ⇒ 拒绝执行并报可读错误（退出码 3/4）
#   - 本地安全互锁：若所有 Railway 运行时注入变量（RAILWAY_ENVIRONMENT_NAME /
#     RAILWAY_ENVIRONMENT_ID / RAILWAY_PROJECT_ID / RAILWAY_SERVICE_ID /
#     RAILWAY_DEPLOYMENT_ID）均未设置，判定为「非 Railway 运行时」，
#     强制 dry-run，绝不执行迁移。
#
# 使用：
#   bash backend/scripts/railway_release.sh            # 按判定执行（Railway 内）
#   bash backend/scripts/railway_release.sh --dry-run  # 只判定并打印，不执行
#   bash backend/scripts/railway_release.sh --check    # 同 --dry-run（只读自查）
#   bash backend/scripts/railway_release.sh --help
#
# 可覆盖变量（测试注入用，勿在生产设置）：
#   ALEMBIC_BIN           默认为 alembic，测试可注入桩
#   RAILWAY_RELEASE_MODE  legacy（默认）| strict
#   RAILWAY_PROD_ENVS     逗号/空格分隔的「生产环境名」名单，默认 production
#   RAILWAY_NON_PROD_ENVS 逗号/空格分隔的「非生产环境名」名单
#                         默认 "staging develop dev preview test qa"
#   RAILWAY_RELEASE_FORCE_EXECUTE=1  仅当同时存在一个及以上 Railway 注入变量
#                          时允许真正执行（跳过 --dry-run 的本地互锁；默认关闭）
#
# 已知陷阱（RDG-01 §1.9）说明：env.py 侧「DATABASE_TYPE 默认 sqlite 导致
# DATABASE_URL 被忽略」的历史缺陷已由 resolve_db_url 修复，迁移链路不再依赖
# 本脚本。本脚本仅额外打印脱敏后的库目标类型，供面板日志核对，不改 env.py。
# =============================================================================
set -euo pipefail

SCRIPT_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
REPO_ROOT=$(cd -- "$SCRIPT_DIR/../.." && pwd)
BACKEND_DIR="$REPO_ROOT/backend"
ALEMBIC_BIN="${ALEMBIC_BIN:-alembic}"
MODE="${RAILWAY_RELEASE_MODE:-legacy}"
PROD_ENVS="${RAILWAY_PROD_ENVS:-production}"
NON_PROD_ENVS="${RAILWAY_NON_PROD_ENVS:-staging develop dev preview test qa}"
DRY_RUN=0
CHECK=0

log()  { printf '[railway-release] %s\n' "$*"; }
warn() { printf '[railway-release][WARN]  %s\n' "$*" >&2; }
err()  { printf '[railway-release][ERROR] %s\n' "$*" >&2; }

usage() {
  cat <<'EOF'
用法: railway_release.sh [--check|--dry-run|--help]

判定并（在 Railway 运行时内）按环境执行 alembic 迁移。
  --check / --dry-run  只打印判定与环境自查，不执行迁移
  --help               显示本帮助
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
trap 'err "脚本失败于第 ${LINENO} 行（mode=${MODE}, env=${RAILWAY_ENVIRONMENT_NAME:-<unset>}, branch=${RAILWAY_GIT_BRANCH:-<unset>}, decision=${DECISION:-n/a}）；未完成迁移" ' ERR

# ---------- 工具函数 ----------
in_list() { # in_list needle "a b c" → 0/1（按空格分词比较）
  local needle="$1" item
  for item in $2; do
    [ "$item" = "$needle" ] && return 0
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
  log "  RAILWAY_PROJECT_NAME     = ${RAILWAY_PROJECT_NAME:-<unset>}"
  log "  RAILWAY_SERVICE_NAME     = ${RAILWAY_SERVICE_NAME:-<unset>}"
  log "  RAILWAY_GIT_BRANCH       = ${RAILWAY_GIT_BRANCH:-<unset>}"
  log "  RAILWAY_GIT_COMMIT_SHA   = ${RAILWAY_GIT_COMMIT_SHA:-<unset>}"
  log "  RAILWAY_RELEASE_MODE     = ${MODE} (RAILWAY_RELEASE_MODE)"
}

# ---------- 库目标脱敏检查（只打印类型前缀，绝不打印连接串） ----------
print_db_target() {
  local db_type="${DATABASE_TYPE:-<unset>}"
  local url="${DATABASE_URL:-}"
  local prefix="<unset>"
  case "$url" in
    postgresql://*) prefix="postgresql://" ;;
    postgres://*)   prefix="postgres://" ;;
    sqlite:*)       prefix="sqlite:" ;;
    "")             prefix="<unset>" ;;
    *)              prefix="<other-非标准前缀>" ;;
  esac
  log "  DATABASE_TYPE            = ${db_type}"
  log "  DATABASE_URL 前缀(脱敏)  = ${prefix}"
  if [ "${db_type}" = "sqlite" ] && { [ "$prefix" = "postgresql://" ] || [ "$prefix" = "postgres://" ]; }; then
    warn "检测到 DATABASE_TYPE=sqlite 但 DATABASE_URL 为 postgres 前缀。"
    warn "env.py 的 resolve_db_url 优先级中「显式 DATABASE_TYPE=sqlite」会覆盖 DATABASE_URL（RDG-01 §1.9），"
    warn "迁移会落入容器内 SQLite。请在 Railway 面板修正变量（RDG-01 §3.5 确认项 4），本脚本不改 env.py。"
  fi
  if [ "$prefix" = "<unset>" ] && [ "$db_type" != "sqlite" ]; then
    warn "DATABASE_URL 未设置：若真的执行迁移，将落到默认 SQLite，请先在面板确认变量（RDG-01 §3.5）。"
  fi
}

# ---------- 本地安全互锁：非 Railway 运行时强制 dry-run ----------
if ! any_railway_var_set; then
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

# ---------- 决策 ----------
DECISION=""
ENV_NAME="${RAILWAY_ENVIRONMENT_NAME:-}"

if [ -z "$ENV_NAME" ]; then
  log "  RAILWAY_ENVIRONMENT_NAME=<unset>（branch=${RAILWAY_GIT_BRANCH:-<unset>}）"
  if [ "$MODE" = "strict" ]; then
    err "未取到 Railway 官方注入变量 RAILWAY_ENVIRONMENT_NAME（参考 https://docs.railway.com/variables/reference ）；"
    err "strict 模式下拒绝执行迁移，避免环境判定失配。branch=${RAILWAY_GIT_BRANCH:-<unset>}"
    exit 3
  fi
  warn "未取到 RAILWAY_ENVIRONMENT_NAME；legacy 模式按历史行为继续执行迁移（不改变生产语义），"
  warn " 并请到面板/部署日志核对该变量的实际取值（RDG-01 §3.4）。"
  DECISION="migrate"
elif in_list "$ENV_NAME" "$PROD_ENVS"; then
  log "  环境名 '$ENV_NAME' ∈ 生产名单（${PROD_ENVS}）"
  DECISION="migrate"
elif in_list "$ENV_NAME" "$NON_PROD_ENVS"; then
  log "  环境名 '$ENV_NAME' ∈ 非生产名单（${NON_PROD_ENVS}）"
  DECISION="skip"
else
  log "  环境名 '$ENV_NAME' 不在生产名单（${PROD_ENVS}），也不在非生产名单（${NON_PROD_ENVS}）"
  if [ "$MODE" = "strict" ]; then
    err "strict 模式下未知环境名 '$ENV_NAME'，拒绝执行迁移（宁可阻塞部署，不做静默跳过）。branch=${RAILWAY_GIT_BRANCH:-<unset>}"
    exit 4
  fi
  warn "legacy 模式下未知环境名按历史行为执行迁移（不改变生产语义）；若这是非生产环境，请把它加入 RAILWAY_NON_PROD_ENVS。"
  DECISION="migrate"
fi

# ---------- 执行 ----------
if [ "$DECISION" = "skip" ]; then
  log "决策=skip：环境 '$ENV_NAME' 判定为非生产，跳过数据库迁移（仅记录，不阻塞部署）。"
  exit 0
fi

if [ "$DRY_RUN" -eq 1 ]; then
  log "决策=migrate，但处于 dry-run/check 模式：本次未执行迁移。"
  log "  将执行的命令（未运行）：(cd backend && ${ALEMBIC_BIN} upgrade head)"
  exit 0
fi

log "决策=migrate：开始执行数据库迁移（行为与历史 releaseCommand 一致）。"
cd "$BACKEND_DIR"
"$ALEMBIC_BIN" upgrade head
log "数据库迁移执行完成（exit=0）。"