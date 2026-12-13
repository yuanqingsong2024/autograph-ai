#!/usr/bin/env bash
# FIX-R1 · 变异鉴别脚本（每项：改坏 ⇒ 打红 ⇒ 还原 ⇒ 转绿）
#
# 用法：cd frontend && bash ../../workspace/residual-2026-12-10/fix-r1-mutations.sh
# 依赖：node v22.x（.nvm/versions/node/v22.22.1）、已 npm install
set -u

export PATH="$HOME/.nvm/versions/node/v22.22.1/bin:$PATH"
unset ALL_PROXY HTTP_PROXY HTTPS_PROXY

FRONTEND_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)/frontend"
cd "$FRONTEND_DIR" || exit 1

WORKTREE_ROOT="$(cd .. && pwd)"

SPEC_C2="src/views/GEO/__tests__/geoChatC2MessagePayload.spec.ts"
SPEC_C2B="src/views/GEO/__tests__/feR2d.residual.spec.ts"
SPEC_AS4="src/api/__tests__/fixR1AuditProbeSilent.spec.ts"
SPEC_CS7="src/views/GEO/__tests__/fixR1CitabilityImpactAndCategory.spec.ts"
SPEC_NC="src/utils/__tests__/fixR1ProviderNotConfigured.spec.ts"

PASS=0
FAIL=0

run_spec() {
  # run_spec <spec...>  ⇒ 退出码 0 = 全绿
  npx vitest run "$@" 2>&1 | tail -6
}

expect_red() {
  # expect_red <label> <spec...>
  local label="$1"; shift
  local out
  out="$(npx vitest run "$@" 2>&1)"
  if echo "$out" | grep -qE "Test Files.*failed|Tests .*failed"; then
    echo "  ✅ [变异打红] $label"
    PASS=$((PASS + 1))
  else
    echo "  ❌ [变异未打红] $label  ⛔ 用例无鉴别力"
    FAIL=$((FAIL + 1))
  fi
}

expect_green() {
  # expect_green <label> <spec...>
  local label="$1"; shift
  local out
  out="$(npx vitest run "$@" 2>&1)"
  if echo "$out" | grep -qE "Test Files.*failed|Tests .*failed"; then
    echo "  ❌ [还原后仍红] $label"
    echo "$out" | tail -12 | sed 's/^/      /'
    FAIL=$((FAIL + 1))
  else
    echo "  ✅ [还原转绿] $label"
    PASS=$((PASS + 1))
  fi
}

backup() {
  cp "$1" "$1.fixr1.bak"
}
restore() {
  [ -f "$1.fixr1.bak" ] && mv "$1.fixr1.bak" "$1"
}

echo "=========================================================="
echo " FIX-R1 变异鉴别验证"
echo " worktree: $WORKTREE_ROOT"
echo " node: $(node -v)  npm: $(npm -v)"
echo "=========================================================="

# ── 基线：全部必须绿 ───────────────────────────────────────────────
echo ""
echo "【基线】四项用例全部绿"
BASE_OUT="$(npx vitest run "$SPEC_C2" "$SPEC_C2B" "$SPEC_AS4" "$SPEC_CS7" "$SPEC_NC" 2>&1)"
if echo "$BASE_OUT" | grep -qE "Test Files.*failed"; then
  echo "  ❌ 基线就红，先修实现"
  echo "$BASE_OUT" | tail -30
  exit 1
fi
echo "$BASE_OUT" | grep -E "Test Files|Tests " | sed 's/^/  /'
PASS=$((PASS + 1))

# ── M1 · C-S2：@click 改回无括号 ────────────────────────────────────
echo ""
echo "【M1】C-S2：@click=\"sendMessage\" 改回无括号（事件对象污染 message）"
backup src/views/GEO/GEOChat.vue
perl -0pi -e 's/\@click="sendMessage\(\)"/\@click="sendMessage"/' src/views/GEO/GEOChat.vue
if grep -q '@click="sendMessage"' src/views/GEO/GEOChat.vue; then
  echo "  （已注入变异）"
else
  echo "  ⛔ 变异注入失败（未找到目标串）"
  FAIL=$((FAIL + 1))
fi
expect_red "M1 点击路径改回无括号" "$SPEC_C2" "$SPEC_C2B"
restore src/views/GEO/GEOChat.vue
expect_green "M1 还原" "$SPEC_C2" "$SPEC_C2B"

# ── M2 · C-S2：@keydown.enter.ctrl 改回无括号 ───────────────────────
echo ""
echo "【M2】C-S2：@keydown.enter.ctrl=\"sendMessage\" 改回无括号"
backup src/views/GEO/GEOChat.vue
perl -0pi -e 's/\@keydown\.enter\.ctrl="sendMessage\(\)"/\@keydown.enter.ctrl="sendMessage"/' src/views/GEO/GEOChat.vue
if grep -q '@keydown.enter.ctrl="sendMessage"' src/views/GEO/GEOChat.vue; then
  echo "  （已注入变异）"
else
  echo "  ⛔ 变异注入失败"
  FAIL=$((FAIL + 1))
fi
expect_red "M2 键盘路径改回无括号" "$SPEC_C2" "$SPEC_C2B"
restore src/views/GEO/GEOChat.vue
expect_green "M2 还原" "$SPEC_C2" "$SPEC_C2B"

# ── M3 · C-S2：函数内防御被移除 ─────────────────────────────────────
echo ""
echo "【M3】C-S2：移除函数内 typeof text === 'string' 防御"
backup src/views/GEO/GEOChat.vue
perl -0pi -e "s/const explicitText = typeof text === 'string' \? text : ''\n  const message = explicitText \|\| inputMessage\.value\.trim\(\)/const message = text || inputMessage.value.trim()/" src/views/GEO/GEOChat.vue
if grep -q "const message = text || inputMessage.value.trim()" src/views/GEO/GEOChat.vue; then
  echo "  （已注入变异）"
else
  echo "  ⛔ 变异注入失败"
  FAIL=$((FAIL + 1))
fi
expect_red "M3 移除入参防御" "$SPEC_C2" "$SPEC_C2B"
restore src/views/GEO/GEOChat.vue
expect_green "M3 还原" "$SPEC_C2" "$SPEC_C2B"

# ── M4 · A-S4：useNextActions 的 silent 标记被删 ─────────────────────
echo ""
echo "【M4】A-S4：删除 useNextActions 里审计探测请求的 { silent: true }"
backup src/composables/useNextActions.ts
perl -0pi -e 's/websiteAudit\.getReport\(latestAudit\.id, \{ silent: true \}\)/websiteAudit.getReport(latestAudit.id)/' src/composables/useNextActions.ts
if grep -q "getReport(latestAudit.id)" src/composables/useNextActions.ts; then
  echo "  （已注入变异）"
else
  echo "  ⛔ 变异注入失败"
  FAIL=$((FAIL + 1))
fi
expect_red "M4 删掉 silent 标记" "$SPEC_AS4"
restore src/composables/useNextActions.ts
expect_green "M4 还原" "$SPEC_AS4"

# ── M5 · A-S4：拦截器 silent 分支被删（改为无条件弹窗） ─────────────
echo ""
echo "【M5】A-S4：删除 client.ts 的 silent 分支（拦截器变回无条件弹窗）"
backup src/api/client.ts
perl -0pi -e 's/if \(\(err as \{ config\?\: \{ silent\?\: boolean \} \}\)\?\.config\?\.silent === true\) \{[\s\S]*?\n    \}\n\n//' src/api/client.ts
if grep -q "config?.silent === true" src/api/client.ts; then
  echo "  ⛔ 变异注入失败（silent 分支仍在）"
  FAIL=$((FAIL + 1))
else
  echo "  （已注入变异）"
fi
expect_red "M5 拦截器 silent 分支被删" "$SPEC_AS4"
restore src/api/client.ts
expect_green "M5 还原" "$SPEC_AS4"

# ── M6 · N-A：score_points 单位改回百分比 ───────────────────────────
echo ""
echo "【M6】N-A：formatImpactByUnit 的 score_points 分支改回百分比"
backup src/views/GEO/citabilityDisplay.ts
perl -0pi -e "s/if \(normalized === 'score_points'\) \{[\s\S]*?\n  \}\n/if (normalized === 'score_points') {\n    return \`\\\${numeric.toFixed(0)}%\`;\n  }\n/" src/views/GEO/citabilityDisplay.ts
if grep -q "score_points" src/views/GEO/citabilityDisplay.ts && grep -q "toFixed(0)}%" src/views/GEO/citabilityDisplay.ts; then
  echo "  （已注入变异）"
else
  echo "  ⛔ 变异注入失败"
  FAIL=$((FAIL + 1))
fi
expect_red "M6 score_points 改回百分比" "$SPEC_CS7"
restore src/views/GEO/citabilityDisplay.ts
expect_green "M6 还原" "$SPEC_CS7"

# ── M7 · N-B：删掉一个分类码映射 ────────────────────────────────────
echo ""
echo "【M7】N-B：删掉 answer_block 的中文映射"
backup src/views/GEO/citabilityDisplay.ts
perl -0pi -e "s/  answer_block: '答案块',\n//" src/views/GEO/citabilityDisplay.ts
if grep -q "answer_block:" src/views/GEO/citabilityDisplay.ts; then
  echo "  ⛔ 变异注入失败"
  FAIL=$((FAIL + 1))
else
  echo "  （已注入变异）"
fi
expect_red "M7 删掉 answer_block 映射" "$SPEC_CS7"
restore src/views/GEO/citabilityDisplay.ts
expect_green "M7 还原" "$SPEC_CS7"

# ── M8 · N-B：未知码回落改成原样返回机器码 ───────────────────────────
echo ""
echo "【M8】N-B：未知码回落改成「原样返回机器码」"
backup src/views/GEO/citabilityDisplay.ts
perl -0pi -e "s/  return CITABILITY_SUGGESTION_CATEGORY_LABELS\[key\] \?\? '其它建议';/  return CITABILITY_SUGGESTION_CATEGORY_LABELS[key] ?? String(category);/" src/views/GEO/citabilityDisplay.ts
if grep -q "?? String(category)" src/views/GEO/citabilityDisplay.ts; then
  echo "  （已注入变异）"
else
  echo "  ⛔ 变异注入失败"
  FAIL=$((FAIL + 1))
fi
expect_red "M8 未知码原样返回" "$SPEC_CS7"
restore src/views/GEO/citabilityDisplay.ts
expect_green "M8 还原" "$SPEC_CS7"

# ── M9 · N-C：删掉未配置错误码映射 ──────────────────────────────────
echo ""
echo "【M9】N-C：删掉 error-handler 里 CITATION_PROVIDER_UNAVAILABLE 的映射"
backup src/utils/error-handler.ts
perl -0pi -e 's/  CITATION_PROVIDER_UNAVAILABLE: "PROVIDER_NOT_CONFIGURED",\n//' src/utils/error-handler.ts
if grep -q "CITATION_PROVIDER_UNAVAILABLE: \"PROVIDER_NOT_CONFIGURED\"" src/utils/error-handler.ts; then
  echo "  ⛔ 变异注入失败"
  FAIL=$((FAIL + 1))
else
  echo "  （已注入变异）"
fi
expect_red "M9 删掉未配置错误码映射" "$SPEC_NC"
restore src/utils/error-handler.ts
expect_green "M9 还原" "$SPEC_NC"

# ── M10 · N-C：未配置态文案加回「稍后重试」 ─────────────────────────
echo ""
echo "【M10】N-C：未配置态 actions 加回「稍后重试」"
backup src/utils/error-handler.ts
perl -0pi -e 's/      "前往「设置 → API 服务」填写 JINA_READER_API_KEY",\n/      "前往「设置 → API 服务」填写 JINA_READER_API_KEY",\n      "稍后重试",\n/' src/utils/error-handler.ts
if grep -q '"稍后重试",' src/utils/error-handler.ts && grep -q "JINA_READER_API_KEY" src/utils/error-handler.ts; then
  echo "  （已注入变异）"
else
  echo "  ⛔ 变异注入失败"
  FAIL=$((FAIL + 1))
fi
expect_red "M10 未配置态加回「稍后重试」" "$SPEC_NC"
restore src/utils/error-handler.ts
expect_green "M10 还原" "$SPEC_NC"

# ── M11 · N-C：详情不再取中文 message（JSON 整坨泄漏） ──────────────
echo ""
echo "【M11】N-C：删掉 extractDetailMessage 调用（JSON 整坨泄漏给用户）"
backup src/utils/error-handler.ts
perl -0pi -e 's/      extractDetailMessage\(data\?\.detail\) \?\?\n      extractDetailMessage\(data\?\.message\) \?\?\n//' src/utils/error-handler.ts
if grep -q "extractDetailMessage(data?.detail)" src/utils/error-handler.ts; then
  echo "  ⛔ 变异注入失败（调用点仍在）"
  FAIL=$((FAIL + 1))
else
  echo "  （已注入变异）"
fi
expect_red "M11 详情不再取中文 message" "$SPEC_NC"
restore src/utils/error-handler.ts
expect_green "M11 还原" "$SPEC_NC"

# ── 清理：确认没有残留 .bak ────────────────────────────────────────
echo ""
echo "【清理】检查是否有残留备份文件"
LEFTOVER="$(find src -name '*.fixr1.bak' 2>/dev/null | head -20)"
if [ -z "$LEFTOVER" ]; then
  echo "  ✅ 无残留 .bak 文件"
  PASS=$((PASS + 1))
else
  echo "  ❌ 有残留："
  echo "$LEFTOVER" | sed 's/^/      /'
  FAIL=$((FAIL + 1))
fi

echo ""
echo "=========================================================="
echo " 变异鉴别汇总：通过 $PASS · 失败 $FAIL"
echo "=========================================================="
[ "$FAIL" -eq 0 ]
