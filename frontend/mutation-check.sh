#!/bin/bash
# FE-R1d 变异验证：把每处修复改回缺陷写法，用例必须变红；还原后必须转绿。
# 覆盖 11 组：B-G1 / N1 / A-S5 / N5(动画上限) / N5(缓存名单) / A-G5 /
#            A-S4(文案兜底) / A-S4(世代丢弃) / D-G8(目标失效) / D-G8(未注册路由)
#
# 用法：bash frontend/mutation-check.sh
# 注意：需要 Node v22.22.1（默认 node 会让 vitest 假失败）
set -u
cd "$(dirname "$0")"
export PATH="$HOME/.nvm/versions/node/v22.22.1/bin:$PATH"

SPEC_UTIL=src/utils/__tests__/residual-logic.spec.ts
SPEC_LAYOUT=src/layout/__tests__/residual-n5-dg8.spec.ts
SPEC="$SPEC_UTIL"
run() { npx vitest run "$SPEC" 2>&1 | grep -E "Tests +[0-9]" | tail -1; }

mutate() { # $1=file $2=from $3=to $4=label
  cp "$1" "$1.bak"
  python3 -c '
import sys
p, old, new = sys.argv[1], sys.argv[2], sys.argv[3]
s = open(p, encoding="utf-8").read()
assert old in s, "mutation anchor not found in " + p
open(p, "w", encoding="utf-8").write(s.replace(old, new, 1))
' "$1" "$2" "$3"
  echo "### 变异: $4"
  run
  mv "$1.bak" "$1"
  echo "### 还原后: $4"
  run
  echo
}

echo "===== 基线（utility 组）====="
run

mutate src/components/SystemMonitor.vue \
  ':show-text="false"' ':show-text="true"' \
  "B-G1 CPU 进度条恢复显示数字（同一指标两个精度）"

mutate src/utils/tracker-count.ts \
  'return Math.max(declared, listLength);' 'return declared;' \
  "N1 追踪总数回到只认接口 total"

mutate src/views/Workspace/index.vue \
  'score: quality.score,' 'score: 85,' \
  "A-S5 分数回到写死 85"

mutate src/layout/Layout.vue \
  ':duration="VIEW_TRANSITION_MAX_MS"' ':duration="undefined"' \
  "N5 去掉视图切换动画时长上限"

mutate src/utils/workflow-readiness.ts \
  'return hasDefaultModel && apiConfigured;' 'return true;' \
  "A-G5 就绪恒为 true（配置未完成也显示就绪）"

mutate src/utils/error-handler.ts \
  '    .replace(/\[object Object\]/g, "（错误详情无法解析）")' \
  '    .replace(/__nope__/g, "")' \
  "A-S4 去掉 [object Object] 兜底"

mutate src/utils/navbar-counters.ts \
  'aiGeneration: { path: "/content-library", query: { type: "generated" } },' \
  'aiGeneration: { path: "", query: {} },' \
  "D-G8 AI生成 计数器跳转目标失效"

mutate src/utils/request.ts \
  'if (requestedEpoch !== undefined && requestedEpoch !== getNoticeEpoch()) {' \
  'if (false) {' \
  "A-S4 去掉响应侧世代丢弃（旧会话错误弹到新会话）"

echo "===== 基线（Layout 挂载组）====="
SPEC="$SPEC_LAYOUT"
run

mutate src/layout/Layout.vue \
  'const cachedViews = computed(() => resolveCachedViews(router.options.routes));' \
  'const cachedViews = computed(() => ["Dashboard", "DataCollection", "AiGeneration"]);' \
  "N5 退回硬编码缓存名单（名单与真实组件名对不上）"

mutate src/utils/navbar-counters.ts \
  'aiGeneration: { path: "/content-library", query: { type: "generated" } },' \
  'aiGeneration: { path: "/nowhere-404", query: { type: "generated" } },' \
  "D-G8 AI生成 跳到未注册路由"

echo "===== 最终确认 ====="
run
SPEC="$SPEC_UTIL"
run
