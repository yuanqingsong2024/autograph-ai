#!/usr/bin/env bash
# FE-R2c 变异验证：逐条把修复改坏，跑用例确认打红，再还原确认转绿。
# 输出只记 "变异 → 结果"，不保留 .mutbak（结束前删除）。
set -uo pipefail
cd /Volumes/software/new-code/autograph.ai/.worktrees/t_19dee305/frontend || exit 1
export PATH="$HOME/.nvm/versions/node/v22.22.1/bin:$PATH"

TS_VUE=src/views/TechnicalSEO/TechnicalSEO.vue
AUDIT=src/views/WebsiteAudit/WebsiteAudit.vue
COMP=src/views/SEO/Competitors.vue
SCORE=src/views/TechnicalSEO/composables/useTechnicalSeoScoring.ts

run_spec() { # $1=spec path
  npx vitest run "$1" 2>&1 | grep -E "^ *Tests +[0-9]" | tail -1
}

mutate() { # $1=file  $2=sed-expr  $3=label  $4=spec
  local file="$1" expr="$2" label="$3" spec="$4"
  cp "$file" "$file.mutbak"
  # macOS sed 需要 -i ''
  sed -i '' "$expr" "$file"
  if cmp -s "$file" "$file.mutbak"; then
    echo "[$label] !! 变异未生效（sed 未匹配）"
    mv "$file.mutbak" "$file"
    return
  fi
  local red; red=$(run_spec "$spec")
  mv "$file.mutbak" "$file"
  local green; green=$(run_spec "$spec")
  echo "[$label] 变异后: $red  |  还原后: $green"
}

echo "===== M1 B-S8 点击零反馈：去掉右侧加载态 ====="
mutate "$TS_VUE" 's/v-else-if="analyzeLoading"/v-else-if="false"/' "M1-去加载态" \
  src/views/TechnicalSEO/__tests__/technicalSeoResidual.spec.ts

echo "===== M2 B-S8 失败静默：去掉本页常驻错误块 ====="
mutate "$TS_VUE" 's/v-else-if="analyzeError"/v-else-if="false"/' "M2-去错误块" \
  src/views/TechnicalSEO/__tests__/technicalSeoResidual.spec.ts

echo "===== M3 B-S5 额度：去掉按钮旁重置时间块 ====="
mutate "$AUDIT" 's/v-if="quotaBlockedReason"/v-if="false"/' "M3-去审计重置时间" \
  src/views/WebsiteAudit/__tests__/websiteAuditResidual.spec.ts

echo "===== M4 B-S5 校验一致性：把按钮禁用条件改成只判 URL ====="
mutate "$AUDIT" 's/:disabled="startDisabled"/:disabled="!form.url.trim()"/' "M4-禁用条件脱钩" \
  src/views/WebsiteAudit/__tests__/websiteAuditResidual.spec.ts

echo "===== M5 B-G3 速度分：改回读不存在的 page_speed_hints.score ====="
mutate "$SCORE" 's/let score = 100;/let score = Number((result as any).page_speed_hints?.score ?? 100);/' "M5-速度分读错字段" \
  src/views/TechnicalSEO/__tests__/technicalSeoScoringResidual.spec.ts

echo "===== M6 B-G7 统计卡：把平均 DA 改成写死常量 ====="
mutate "$COMP" "s/? (daValues.reduce((sum, value) => sum + value, 0) \/ daValues.length).toFixed(1)/? '0.0'/" "M6-统计卡写死" \
  src/views/SEO/__tests__/competitorsResidual.spec.ts

echo "===== 清理残留备份 ====="
find src -name '*.mutbak' -print -delete
echo "done"
