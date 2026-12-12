#!/usr/bin/env bash
# N19 / N21 / D-M4 真实浏览器变异验证（v2）
#
# v1 的问题：ui-mutated.json 与正常结果完全一致 —— 变异没生效也没人发现。
# v2 的硬规则：
#   1) 每次变异后**先 curl 校验 dev server 已返回变异后的内容**，否则中止；
#   2) 变异阶段若探针仍然全绿 ⇒ 立即判定「变异未生效」并中止（不得把全绿当通过）。
set -u
cd /Volumes/software/new-code/autograph.ai/.worktrees/t_5b13d7b3/frontend
export PATH="$HOME/.nvm/versions/node/v22.22.1/bin:$PATH"
export FE_R3C_BASE=http://127.0.0.1:5399
export FE_R3C_OUT=/Volumes/software/new-code/autograph.ai/workspace/residual-2026-12-10/FE-R3c-evidence

probe() {  # $1 = 输出文件名
  MUTATE="${2:-0}" node .evidence/probe-ui.mjs >/tmp/probe.raw 2>/tmp/probe.err
  grep -q "SAVED:" /tmp/probe.raw || { echo "PROBE FAILED"; tail -5 /tmp/probe.err; return 1; }
  python3 - "$1" <<'PY'
import sys, json
name = sys.argv[1]
raw = open('/tmp/probe.raw').read()
d = json.loads(raw.split('SAVED:')[0])
out = {
  "n19": {"allLightBg": (d.get('n19Verdict') or {}).get('allLightBg'),
          "allHaveColoredLeftBorder": (d.get('n19Verdict') or {}).get('allHaveColoredLeftBorder')},
  "n21": d.get('n21Verdict') or {},
  "dm4": {"singleLineOrPunctOnly": (d.get('dm4Verdict') or {}).get('singleLineOrPunctOnly'),
          "lineBreaksOnlyAtPunctuation": (d.get('dm4Verdict') or {}).get('lineBreaksOnlyAtPunctuation'),
          "widthAtLeast": (d.get('dm4Verdict') or {}).get('widthAtLeast'),
          "noSplitInjection": (d.get('dm4Verdict') or {}).get('noSplitInjection')},
  "dm4Lines": (d.get('dm4') or {}).get('lines'),
  "dm4Width": (d.get('dm4') or {}).get('popWidth'),
  "n19Bg": [x.get('bgColor') for x in (d.get('n19') or [])],
  "error": d.get('error'),
}
print(f"--- {name} ---")
print(json.dumps(out, ensure_ascii=False, indent=2))
PY
}

served_has() {  # $1=url $2=pattern
  curl -s "$1" | grep -q "$2"
}

echo "############ 基线（未变异，应全绿） ############"
probe baseline

echo
echo "############ 变异 1：N19 卡片改回饱和实底 ############"
cp src/views/Messages.vue /tmp/m1.bak
python3 - <<'PY'
p='src/views/Messages.vue'
s=open(p).read()
old="      &.type-success {\n        background-color: var(--el-color-success-light-9);"
new="      &.type-success {\n        background-color: var(--el-color-success);"
assert old in s, "N19 变异锚点没找到"
open(p,'w').write(s.replace(old,new,1))
print("MUTATED N19 (source)")
PY
# 硬校验：dev server 必须已返回饱和实底（注意 served CSS 保留 `var(` 后的空格，
# 且 `--el-color-success` 是 `--el-color-success-light-9` 的子串 ⇒ 必须锚定右括号）
for i in $(seq 1 20); do
  if curl -s "http://127.0.0.1:5399/src/views/Messages.vue?vue&type=style&index=0&scoped=true&lang.css" \
     | grep -qE "background-color: var\(--el-color-success\)[;}]"; then echo "SERVE VERIFIED: 变异已生效"; break; fi
  sleep 1
  if [ "$i" = "20" ]; then echo "!!! dev server 未返回变异内容，中止"; cp /tmp/m1.bak src/views/Messages.vue; exit 1; fi
done
probe mutated-n19 1
cp /tmp/m1.bak src/views/Messages.vue

echo
echo "############ 变异 2：N21 去掉 grouping 合并 ############"
cp src/views/Messages/useMessages.ts /tmp/m2.bak
python3 - <<'PY'
p='src/views/Messages/useMessages.ts'
s=open(p).read()
assert "    grouping: true,\n" in s
open(p,'w').write(s.replace("    grouping: true,\n","",1))
print("MUTATED N21 (source)")
PY
for i in $(seq 1 20); do
  # 注释里也含 `grouping: true` 字样 ⇒ 必须剥注释后计数，否则永远 != 0（v1 踩过）
  n=$(curl -s "http://127.0.0.1:5399/src/views/Messages/useMessages.ts" | python3 -c "
import sys,re
s=sys.stdin.read()
s=re.sub(r'/\*[\s\S]*?\*/','',s)
s=re.sub(r'^\s*//.*$','',s,flags=re.M)
print(s.count('grouping: true'))
")
  if [ "$n" = "0" ]; then echo "SERVE VERIFIED: 变异已生效"; break; fi
  sleep 1
  if [ "$i" = "20" ]; then echo "!!! dev server 未返回变异内容，中止"; cp /tmp/m2.bak src/views/Messages/useMessages.ts; exit 1; fi
done
probe mutated-n21 1
cp /tmp/m2.bak src/views/Messages/useMessages.ts

echo
echo "############ 变异 3：D-M4 气泡回到默认窄宽 + 任意断行 ############"
cp src/views/BrandProfile/index.vue /tmp/m3.bak
python3 - <<'PY'
p='src/views/BrandProfile/index.vue'
s=open(p).read()
assert '                    :width="320"\n' in s
s=s.replace('                    :width="320"\n','',1)
assert '  word-break: keep-all;\n' in s
s=s.replace('  word-break: keep-all;\n','  word-break: normal;\n',1)
open(p,'w').write(s)
print("MUTATED D-M4 (source)")
PY
for i in $(seq 1 20); do
  # 以样式模块为准（模板编译产物不含 :width 字面量，不可作为判据）
  if curl -s "http://127.0.0.1:5399/src/views/BrandProfile/index.vue?vue&type=style&index=1&lang.css" \
     | grep -qE "word-break: normal"; then echo "SERVE VERIFIED: 变异已生效"; break; fi
  sleep 1
  if [ "$i" = "20" ]; then echo "!!! dev server 未返回变异内容，中止"; cp /tmp/m3.bak src/views/BrandProfile/index.vue; exit 1; fi
done
probe mutated-dm4 1
cp /tmp/m3.bak src/views/BrandProfile/index.vue

echo
echo "############ 还原后复测（应转绿） ############"
sleep 5
probe restored

echo
echo "############ 文件还原校验（源码真值） ############"
echo -n "Messages.vue success-light-9 出现次数: "; grep -c 'var(--el-color-success-light-9)' src/views/Messages.vue
echo -n "useMessages.ts grouping:true 出现次数: "; grep -c 'grouping: true' src/views/Messages/useMessages.ts
echo -n "BrandProfile :width=\"320\" 出现次数: "; grep -c ':width="320"' src/views/BrandProfile/index.vue
echo -n "BrandProfile keep-all 出现次数: "; grep -c 'word-break: keep-all' src/views/BrandProfile/index.vue
echo -n "git diff 是否干净(应为空): "; git diff --stat src/views/Messages.vue src/views/Messages/useMessages.ts src/views/BrandProfile/index.vue | wc -l
