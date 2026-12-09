#!/bin/bash
# BE-5 变异验证脚本：逐个把修复改回原缺陷，证明用例打红；还原后转绿。
# 用法：bash backend/tests/api/mutation_be5.sh
set -u
cd "$(dirname "$0")/../../.." || exit 1
PY="backend/venv/bin/python"
[ -x "$PY" ] || PY="/Volumes/software/new-code/autograph.ai/backend/venv/bin/python"
TEST="backend/tests/api/test_be5_persist_and_validate.py"

run() {
  echo "===== $1 ====="
  env -u PYTHONPATH -u VIRTUAL_ENV "$PY" -m pytest "$TEST" -q 2>&1 | tail -3
}

echo "########## 基线（修复在位） ##########"
run "baseline"

echo "########## 变异1：爬虫配置不落库（复现 D-S2①原缺陷） ##########"
cp backend/routers/crawler_management.py /tmp/cm.bak
# 把 _save_platform_config 调用注释掉
sed -i '' 's|        _save_platform_config(platform, requested)|        pass  # MUT: not saving|' backend/routers/crawler_management.py
run "mut1-crawler-no-save (期望打红)"
cp /tmp/cm.bak backend/routers/crawler_management.py

echo "########## 变异2：偏好设置丢弃 animationsEnabled（复现 D-S2②原缺陷） ##########"
cp backend/routers/user_profile.py /tmp/up.bak
# 把 animations 写入那行改成 pass
sed -i '' 's|            current_prefs\[.animationsEnabled.\] = animations_enabled|            pass  # MUT: drop animations|' backend/routers/user_profile.py
run "mut2-prefs-drop-animations (期望打红)"
cp /tmp/up.bak backend/routers/user_profile.py

echo "########## 变异3：品牌名称去掉必填校验（复现 D-S4 原缺陷） ##########"
cp backend/routers/brand.py /tmp/br.bak
# 把 field_validator 函数体改成直接 return v
sed -i '' 's|            raise ValueError("品牌名称不能为空")|            pass  # MUT: allow blank|' backend/routers/brand.py
run "mut3-brand-allow-blank (期望打红)"
cp /tmp/br.bak backend/routers/brand.py

echo "########## 还原后（转绿） ##########"
run "restored"

git status --short