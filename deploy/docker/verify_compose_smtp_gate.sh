#!/usr/bin/env bash
# OBS-1b · compose SMTP 透传门禁的变异验证脚本
# 验证门禁「有鉴别力」：删掉 compose 里 SMTP_HOST 行 ⇒ 门禁必须变红。
set -uo pipefail

REPO="/Volumes/software/new-code/autograph.ai/.worktrees/t_2e4c4e9a"
PY=/Volumes/software/new-code/autograph.ai/backend/venv/bin/python
GATE="$REPO/backend/tests/unit/test_obs1b_compose_smtp_passthrough.py"
COMPOSE="$REPO/deploy/docker/docker-compose.test.yml"
TMPDIR_GATE=$(mktemp -d)
trap 'rm -rf "$TMPDIR_GATE"' EXIT

echo "===== 1. 基线：真实 compose ⇒ 门禁应 PASS（exit 0）====="
env -u PYTHONPATH -u VIRTUAL_ENV "$PY" "$GATE" "$COMPOSE" --expect-pass
echo "基线 exit=$? （0=PASS，符合预期）"

echo
echo "===== 2. 变异：删掉 SMTP_HOST 行 ⇒ 门禁应 FAIL（exit 1）====="
MUTATED="$TMPDIR_GATE/compose.mutated.yml"
grep -v '^[[:space:]]*SMTP_HOST:' "$COMPOSE" > "$MUTATED"
echo "确认变异生效（真实 compose 里 SMTP_HOST 行数 / 变异后）："
echo -n "  变异前: "; grep -c '^[[:space:]]*SMTP_HOST:' "$COMPOSE" || true
echo -n "  变异后: "; grep -c '^[[:space:]]*SMTP_HOST:' "$MUTATED" || true
env -u PYTHONPATH -u VIRTUAL_ENV "$PY" "$GATE" "$MUTATED" --expect-pass
echo "变异后（期望 pass 模式）exit=$? （非 0=门禁变红，符合预期）"
echo "--- 用 --expect-fail 模式复核（门禁应自我判定抓到）---"
env -u PYTHONPATH -u VIRTUAL_ENV "$PY" "$GATE" "$MUTATED" --expect-fail
echo "expect-fail 模式 exit=$? （0=门禁确实抓到变异）"

echo
echo "===== 3. 变异：注释掉 SMTP_FROM 行 ⇒ 门禁应 FAIL ====="
MUT2="$TMPDIR_GATE/compose.comment.yml"
sed 's/^\([[:space:]]*\)SMTP_FROM:/\1# SMTP_FROM:/' "$COMPOSE" > "$MUT2"
env -u PYTHONPATH -u VIRTUAL_ENV "$PY" "$GATE" "$MUT2" --expect-pass >/dev/null 2>&1
echo "注释 SMTP_FROM 后（期望 pass 模式）exit=$? （非 0=门禁变红，符合预期）"
