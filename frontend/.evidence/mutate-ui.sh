#!/usr/bin/env bash
# N19 / N21 / D-M4 真实浏览器变异验证：改坏 → 探针打红 → 还原 → 转绿
set -u
cd /Volumes/software/new-code/autograph.ai/.worktrees/t_5b13d7b3/frontend
export PATH="$HOME/.nvm/versions/node/v22.22.1/bin:$PATH"
export FE_R3C_BASE=http://127.0.0.1:5399
export FE_R3C_OUT=/Volumes/software/new-code/autograph.ai/workspace/residual-2026-12-10/FE-R3c-evidence

run_probe() {
  MUTATE=1 node .evidence/probe-ui.mjs 2>/dev/null | python3 -c "
import sys,json
t=sys.stdin.read(); d=json.loads(t.split('SAVED:')[0])
print(json.dumps({'n19':{k:(d.get('n19Verdict') or {}).get(k) for k in ('allLightBg','allHaveColoredLeftBorder')},
                  'n21':(d.get('n21Verdict') or {}),
                  'dm4':{k:(d.get('dm4Verdict') or {}).get(k) for k in ('singleLineOrPunctOnly','widthAtLeast','lineBreaksOnlyAtPunctuation')}},
                 ensure_ascii=False))
"
}

echo "=========== 变异 1：N19 卡片改回饱和实底 ==========="
cp src/views/Messages.vue /tmp/m1.bak
python3 - <<'PY'
p='src/views/Messages.vue'
s=open(p).read()
old="""      &.type-success {
        background-color: var(--el-color-success-light-9);"""
new="""      &.type-success {
        background-color: var(--el-color-success);"""
assert old in s, "N19 变异锚点没找到"
s=s.replace(old,new,1)
open(p,'w').write(s)
print("MUTATED N19")
PY
sleep 4; run_probe
cp /tmp/m1.bak src/views/Messages.vue

echo "=========== 变异 2：N21 去掉 grouping 合并 ==========="
cp src/views/Messages/useMessages.ts /tmp/m2.bak
python3 - <<'PY'
p='src/views/Messages/useMessages.ts'
s=open(p).read()
assert "grouping: true," in s
s=s.replace("    grouping: true,\n","",1)
open(p,'w').write(s)
print("MUTATED N21")
PY
sleep 4; run_probe
cp /tmp/m2.bak src/views/Messages/useMessages.ts

echo "=========== 变异 3：D-M4 气泡回到默认窄宽 + 任意断行 ==========="
cp src/views/BrandProfile/index.vue /tmp/m3.bak
python3 - <<'PY'
p='src/views/BrandProfile/index.vue'
s=open(p).read()
assert '                    :width="320"\n' in s
s=s.replace('                    :width="320"\n','',1)
s=s.replace('  word-break: keep-all;\n','  word-break: normal;\n',1)
open(p,'w').write(s)
print("MUTATED D-M4")
PY
sleep 4; run_probe
cp /tmp/m3.bak src/views/BrandProfile/index.vue

echo "=========== 还原后复测（应转绿） ==========="
sleep 4; run_probe

echo "=========== 文件还原校验 ==========="
grep -c 'var(--el-color-success-light-9)' src/views/Messages.vue
grep -c 'grouping: true' src/views/Messages/useMessages.ts
grep -c 'width="320"' src/views/BrandProfile/index.vue
grep -c 'word-break: keep-all' src/views/BrandProfile/index.vue
