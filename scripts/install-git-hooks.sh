#!/usr/bin/env bash
# 安装仓库的 git hooks（版本化，团队共享）
#
# 为什么需要：`core.hooksPath` 是**本地** git 配置，不随 `git clone` 分发。
# 所以新克隆的仓库必须显式执行一次本脚本，pre-commit 凭据门禁才会生效。
#
# 用法：
#   bash scripts/install-git-hooks.sh
#
# 验证是否已启用：
#   git config --get core.hooksPath
set -euo pipefail

REPO_ROOT="$(git rev-parse --show-toplevel)"
cd "$REPO_ROOT"

HOOKS_DIR=".githooks"

if [ ! -d "$HOOKS_DIR" ]; then
  echo "⛔ 找不到 $HOOKS_DIR 目录，请在仓库根目录执行本脚本。"
  exit 1
fi

chmod +x "$HOOKS_DIR"/* 2>/dev/null || true

current="$(git config --get core.hooksPath || echo '')"
if [ "$current" = "$HOOKS_DIR" ]; then
  echo "✅ 已启用：core.hooksPath = $current"
  exit 0
fi

git config core.hooksPath "$HOOKS_DIR"
echo "✅ 已设置 core.hooksPath = $HOOKS_DIR"
echo ""
echo "生效的钩子："
for h in "$HOOKS_DIR"/*; do
  [ -f "$h" ] || continue
  echo "  - $(basename "$h")"
done
echo ""
echo "提示：门禁判红时会拒绝提交。切勿用 --no-verify 绕过；"
echo "      确有正当理由需绕过时，请在提交信息里写明理由。"
