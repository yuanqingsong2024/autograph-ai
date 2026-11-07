#!/usr/bin/env bash
# railway_release.sh 本地自测：只使用桩，不连接生产数据库。
#
# 覆盖（RAIL-GUARD-01 加固后语义）：
#   ① 无 Railway 变量 ⇒ 本地互锁 dry-run，绝不调用桩
#   ② production + release ⇒ 执行迁移（调用桩 1 次）
#   ③ production + develop ⇒ 分支闸门拦截，退出码 6，不调用桩
#   ④ production + 无 RAILWAY_GIT_BRANCH ⇒ fail-closed，退出码 5，不调用桩
#   ⑤ production + develop + RAILWAY_BRANCH_GATE=off ⇒ 回滚开关恢复旧行为，调用桩
#   ⑥ staging + 任意分支 ⇒ 跳过，退出码 0，不调用桩
#   ⑦/⑧ strict 模式缺失/未知环境名 ⇒ 退出码 3 / 4，不调用桩
#   ⑨ 白名单覆盖（RAILWAY_RELEASE_BRANCHES=release,hotfix + develop）⇒ 拦截
#   ⑩ 白名单覆盖（... + hotfix）⇒ 执行迁移
#   ⑪ production + release --dry-run ⇒ 不调用桩
#   ⑫~⑱ RAIL-ENV-CASE：环境名大小写不敏感（Production/PRODUCTION 判生产、Staging 判非生产、
#        自定义名单同样忽略大小写）+ 环境名归一化不短路分支闸门 + 分支名仍大小写敏感
set -euo pipefail

SCRIPT_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
GUARD="$SCRIPT_DIR/../railway_release.sh"
TMP_DIR=$(mktemp -d "${TMPDIR:-/tmp}/railway-release-test.XXXXXX")
trap 'rm -rf "$TMP_DIR"' EXIT

STUB="$TMP_DIR/alembic-stub"
STUB_LOG="$TMP_DIR/alembic.log"
printf '%s\n' \
  '#!/usr/bin/env bash' \
  'printf "STUB_ALEMBIC_CALLED args=%s\n" "$*" >> "$ALEMBIC_STUB_LOG"' \
  > "$STUB"
chmod +x "$STUB"
: > "$STUB_LOG"

FAILED=0

run_case() { # run_case <名称> <期望退出码> <期望桩调用增量> <guard 参数(可空)> -- <env 赋值...>
  local name="$1" want_exit="$2" want_calls="$3" guard_args="$4"; shift 4
  [ "${1:-}" = "--" ] && shift
  local output="$TMP_DIR/$name.out" before after delta rc
  before=$(wc -l < "$STUB_LOG" | tr -d ' ')
  rc=0
  # shellcheck disable=SC2086  # guard_args 需要分词传给守卫脚本
  env -i PATH="$PATH" ALEMBIC_BIN="$STUB" ALEMBIC_STUB_LOG="$STUB_LOG" \
    "$@" bash "$GUARD" $guard_args >"$output" 2>&1 || rc=$?
  after=$(wc -l < "$STUB_LOG" | tr -d ' ')
  delta=$((after - before))
  printf '\n===== %s（exit=%s，stub 调用=%s）=====\n' "$name" "$rc" "$delta"
  cat "$output"
  if [ "$rc" -ne "$want_exit" ] || [ "$delta" -ne "$want_calls" ]; then
    printf 'FAIL %s: 期望 exit=%s/stub=%s，实际 exit=%s/stub=%s\n' \
      "$name" "$want_exit" "$want_calls" "$rc" "$delta" >&2
    FAILED=1
  fi
}

# ① 无 Railway 变量：本地安全互锁强制 dry-run，绝不调用桩。
run_case missing-railway-vars 0 0 '' --
run_case missing-railway-vars-check 0 0 '--check' --
# ② production + release：允许执行，由桩替代真实 alembic。
run_case production-release 0 1 '' -- \
  RAILWAY_ENVIRONMENT_NAME=production RAILWAY_PROJECT_ID=local-test RAILWAY_GIT_BRANCH=release
# ③ production + develop：分支闸门拦截（fail-closed）。
run_case production-develop 6 0 '' -- \
  RAILWAY_ENVIRONMENT_NAME=production RAILWAY_PROJECT_ID=local-test RAILWAY_GIT_BRANCH=develop
# ④ production + 缺分支变量：fail-closed（缺哪一项由脚本日志说明）。
run_case production-missing-branch 5 0 '' -- \
  RAILWAY_ENVIRONMENT_NAME=production RAILWAY_PROJECT_ID=local-test
# ⑤ 回滚开关：闸门关闭 ⇒ 恢复加固前行为（生产迁移照旧执行）。
run_case production-gate-off 0 1 '' -- \
  RAILWAY_ENVIRONMENT_NAME=production RAILWAY_PROJECT_ID=local-test RAILWAY_GIT_BRANCH=develop \
  RAILWAY_BRANCH_GATE=off
# ⑥ 非 production：跳过迁移。
run_case staging 0 0 '' -- \
  RAILWAY_ENVIRONMENT_NAME=staging RAILWAY_PROJECT_ID=local-test RAILWAY_GIT_BRANCH=develop
# ⑦/⑧ 严格模式：缺环境名 / 未知环境名均拒绝。
# 注：⑧ 的输入在 RAIL-ENV-CASE 后已由 `Production` 改为真正未知名 —— `Production`
# 在新语义下属于生产名（见 ⑫/⑬），仍用它会变成重复用例；断言本身（未知名 ⇒ exit 4）未放宽。
run_case strict-missing-name 3 0 '' -- \
  RAILWAY_PROJECT_ID=local-test RAILWAY_RELEASE_MODE=strict RAILWAY_GIT_BRANCH=release
run_case strict-unknown-name 4 0 '' -- \
  RAILWAY_ENVIRONMENT_NAME=unknown-env-xyz RAILWAY_PROJECT_ID=local-test \
  RAILWAY_RELEASE_MODE=strict RAILWAY_GIT_BRANCH=release
# ⑨/⑩ 白名单覆盖：develop 仍拦、hotfix 放行。
run_case whitelist-block-develop 6 0 '' -- \
  RAILWAY_ENVIRONMENT_NAME=production RAILWAY_PROJECT_ID=local-test RAILWAY_GIT_BRANCH=develop \
  RAILWAY_RELEASE_BRANCHES=release,hotfix
run_case whitelist-allow-hotfix 0 1 '' -- \
  RAILWAY_ENVIRONMENT_NAME=production RAILWAY_PROJECT_ID=local-test RAILWAY_GIT_BRANCH=hotfix \
  RAILWAY_RELEASE_BRANCHES=release,hotfix
# ⑪ dry-run 证明 production 正常分支也不会真正调用迁移。
run_case production-dry-run 0 0 '--dry-run' -- \
  RAILWAY_ENVIRONMENT_NAME=production RAILWAY_PROJECT_ID=local-test RAILWAY_GIT_BRANCH=release

# ===================== RAIL-ENV-CASE：环境名大小写不敏感 =====================
# ⑫ 首字母大写（Railway 面板实际见过 Production）+ strict ⇒ 判定为生产环境，执行迁移。
run_case env-case-Production 0 1 '' -- \
  RAILWAY_ENVIRONMENT_NAME=Production RAILWAY_PROJECT_ID=local-test \
  RAILWAY_RELEASE_MODE=strict RAILWAY_GIT_BRANCH=release
# ⑬ 全大写 PRODUCTION + strict ⇒ 同样判定为生产环境。
run_case env-case-PRODUCTION 0 1 '' -- \
  RAILWAY_ENVIRONMENT_NAME=PRODUCTION RAILWAY_PROJECT_ID=local-test \
  RAILWAY_RELEASE_MODE=strict RAILWAY_GIT_BRANCH=release
# ⑭ 大小写混合的非生产名 Staging + strict ⇒ 判定为非生产，跳过（exit 0，不调桩）。
run_case env-case-Staging 0 0 '' -- \
  RAILWAY_ENVIRONMENT_NAME=Staging RAILWAY_PROJECT_ID=local-test \
  RAILWAY_RELEASE_MODE=strict RAILWAY_GIT_BRANCH=develop
# ⑮ 环境名归一化不得短路分支闸门：Production 判为生产后，develop 仍被分支闸门拦下（exit 6）。
run_case env-case-Production-develop-gate 6 0 '' -- \
  RAILWAY_ENVIRONMENT_NAME=Production RAILWAY_PROJECT_ID=local-test \
  RAILWAY_RELEASE_MODE=strict RAILWAY_GIT_BRANCH=develop
# ⑯ 用户自定义生产名单同样大小写不敏感：名单 Production + 环境 PRODUCTION ⇒ 生产。
run_case env-case-custom-prod-list 0 1 '' -- \
  RAILWAY_ENVIRONMENT_NAME=PRODUCTION RAILWAY_PROJECT_ID=local-test \
  RAILWAY_RELEASE_MODE=strict RAILWAY_GIT_BRANCH=release \
  RAILWAY_PROD_ENVS=Production
# ⑰ 用户自定义非生产名单同样大小写不敏感：名单 Stage + 环境 STAGE ⇒ 非生产跳过。
run_case env-case-custom-nonprod-list 0 0 '' -- \
  RAILWAY_ENVIRONMENT_NAME=STAGE RAILWAY_PROJECT_ID=local-test \
  RAILWAY_RELEASE_MODE=strict RAILWAY_GIT_BRANCH=release \
  RAILWAY_NON_PROD_ENVS=Stage
# ⑱ 对照证据：分支名匹配仍**大小写敏感** —— Release ≠ 白名单 release ⇒ exit 6。
run_case branch-case-sensitive 6 0 '' -- \
  RAILWAY_ENVIRONMENT_NAME=production RAILWAY_PROJECT_ID=local-test RAILWAY_GIT_BRANCH=Release
# ⑲ 回归：非 C locale 下必须正常工作。
#     背景：bash 3.2 在非 C locale 下会把 "$VAR" 之后紧跟的多字节字符当作变量名的一部分，
#     导致 "unbound variable" 崩溃（exit 127）。此前 run_case 的 env -i 未设置任何 locale 变量，
#     子进程 locale 落到 C，恰好掩盖了该缺陷 —— 2026-11-07 由编排方独立探针在
#     LC_CTYPE=en_US.UTF-8 下抓到（env -i 会清空 LC_ALL，但显式传入的 LC_CTYPE 仍生效）。
run_case locale-utf8-production-release 0 1 '' -- \
  LC_ALL=en_US.UTF-8 LC_CTYPE=en_US.UTF-8 \
  RAILWAY_ENVIRONMENT_NAME=production RAILWAY_PROJECT_ID=local-test RAILWAY_GIT_BRANCH=release
# ⑳ 回归：非 C locale + 分支闸门拦截路径也必须正常（exit 6，不是 127）。
run_case locale-utf8-develop-gate 6 0 '' -- \
  LC_ALL=en_US.UTF-8 LC_CTYPE=en_US.UTF-8 \
  RAILWAY_ENVIRONMENT_NAME=Production RAILWAY_PROJECT_ID=local-test \
  RAILWAY_RELEASE_MODE=strict RAILWAY_GIT_BRANCH=develop
# ㉑ 静态防护：脚本里不得出现「未加花括号的 $VAR 紧跟非 ASCII 字符」的写法。
#     该写法在 bash 3.2 + 非 C locale 下会崩，属于静默潜伏型缺陷，必须静态拦截。
if grep -nE '\$[A-Za-z_][A-Za-z0-9_]*[^[:print:][:space:]]' "$GUARD" >/dev/null 2>&1; then
  printf 'FAIL locale-guard-static: 守卫脚本存在未加花括号且紧跟非 ASCII 的 $VAR 写法：\n' >&2
  grep -nE '\$[A-Za-z_][A-Za-z0-9_]*[^[:print:][:space:]]' "$GUARD" >&2
  FAILED=1
else
  printf '\n===== locale-guard-static（exit=0，stub 调用=0）=====\n通过：未发现未加花括号且紧跟非 ASCII 的 $VAR 写法。\n'
fi

printf '\n===== 汇总 =====\n'
if [ "$FAILED" -ne 0 ]; then
  echo '存在失败用例（见上方 FAIL 行）' >&2
  exit 1
fi
printf '%s\n' '全部用例通过：只有 production + 发布白名单分支调用桩；其余一律不调用桩。'
printf '%s\n' '本测试从未调用真实 alembic；ALEMBIC_BIN 全程注入本地桩。'
