#!/usr/bin/env bash
# railway_release.sh 本地自测：只使用桩，不连接生产数据库。
set -euo pipefail

SCRIPT_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
GUARD="$SCRIPT_DIR/../railway_release.sh"
TMP_DIR=$(mktemp -d "${TMPDIR:-/tmp}/railway-release-test.XXXXXX")
trap 'rm -rf "$TMP_DIR"' EXIT

STUB="$TMP_DIR/alembic-stub"
STUB_LOG="$TMP_DIR/alembic.log"
cat > "$STUB" <<'EOF'
#!/usr/bin/env bash
printf 'STUB_ALEMBIC_CALLED args=%s\n' "$*" >> "$ALEMBIC_STUB_LOG"
EOF
chmod +x "$STUB"

run_case() {
  name="$1"
  expected="$2"
  shift 2
  output="$TMP_DIR/$name.out"
  set +e
  env -i PATH="$PATH" ALEMBIC_BIN="$STUB" ALEMBIC_STUB_LOG="$STUB_LOG" "$@" >"$output" 2>&1
  actual=$?
  set -e
  if [ "$actual" -ne "$expected" ]; then
    printf 'FAIL %s: expected exit=%s actual exit=%s\n' "$name" "$expected" "$actual" >&2
    cat "$output" >&2
    exit 1
  fi
  printf '\n===== %s（exit=%s）=====\n' "$name" "$actual"
  cat "$output"
}

# ① 无 Railway 变量：本地安全互锁强制 dry-run，绝不调用桩。
run_case missing-railway-vars 0 bash "$GUARD" --check
if grep -q 'STUB_ALEMBIC_CALLED' "$STUB_LOG" 2>/dev/null; then
  echo 'FAIL missing-railway-vars unexpectedly invoked migration stub' >&2
  exit 1
fi

# ② production：允许执行，但仍由桩替代真实 alembic。
run_case production 0 env \
  RAILWAY_ENVIRONMENT_NAME=production \
  RAILWAY_PROJECT_ID=local-test-project \
  ALEMBIC_STUB_LOG="$STUB_LOG" \
  bash "$GUARD"

# ③ 非 production：跳过迁移，桩调用次数不增加。
run_case staging 0 env \
  RAILWAY_ENVIRONMENT_NAME=staging \
  RAILWAY_PROJECT_ID=local-test-project \
  ALEMBIC_STUB_LOG="$STUB_LOG" \
  bash "$GUARD"

# 严格模式额外覆盖：缺失环境名 / 未知环境均拒绝，不执行桩。
run_case strict-missing-name 3 env \
  RAILWAY_PROJECT_ID=local-test-project \
  RAILWAY_RELEASE_MODE=strict \
  ALEMBIC_STUB_LOG="$STUB_LOG" \
  bash "$GUARD"
run_case strict-unknown-name 4 env \
  RAILWAY_ENVIRONMENT_NAME=Production \
  RAILWAY_PROJECT_ID=local-test-project \
  RAILWAY_RELEASE_MODE=strict \
  ALEMBIC_STUB_LOG="$STUB_LOG" \
  bash "$GUARD"

# production 只出现一次桩调用；staging、missing、strict 均未调用。
count=$(grep -c 'STUB_ALEMBIC_CALLED args=upgrade head' "$STUB_LOG" 2>/dev/null || true)
if [ "$count" -ne 1 ]; then
  echo "FAIL expected exactly one stub migration invocation, got $count" >&2
  cat "$STUB_LOG" 2>/dev/null || true
  exit 1
fi

# --dry-run 证明 production 分支也不会真正调用迁移。
: > "$STUB_LOG"
run_case production-dry-run 0 env \
  RAILWAY_ENVIRONMENT_NAME=production \
  RAILWAY_PROJECT_ID=local-test-project \
  ALEMBIC_STUB_LOG="$STUB_LOG" \
  bash "$GUARD" --dry-run
if [ -s "$STUB_LOG" ]; then
  echo 'FAIL production-dry-run invoked migration stub' >&2
  exit 1
fi

printf '\n===== 迁移执行证明 =====\n'
printf '%s\n' 'missing-railway-vars/staging/strict/--dry-run 均未调用桩；只有 production 正常分支调用一次桩。'
printf '%s\n' '本测试从未调用真实 alembic；ALEMBIC_BIN 全程注入本地桩。'
printf '全部 Railway release guard 自测通过。\n'