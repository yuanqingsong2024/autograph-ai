---
name: "git-best-practices"
displayName: "Git 最佳实践指南"
description: "Git 版本控制的最佳实践，包括提交规范、分支策略和常见问题解决方案"
keywords: ["git", "版本控制", "提交规范", "分支策略"]
author: "Kiro Demo"
---

# Git 最佳实践指南

## Overview

这个 Power 提供 Git 版本控制的最佳实践指南，帮助团队保持一致的代码管理规范。

## Onboarding

### 前置条件
- 已安装 Git 2.0+
- 基本了解 Git 命令

### 验证安装
```bash
git --version
```

## 提交规范

### Commit Message 格式
```
<type>(<scope>): <subject>

<body>

<footer>
```

### Type 类型
| Type | 说明 |
|------|------|
| feat | 新功能 |
| fix | Bug 修复 |
| docs | 文档更新 |
| style | 代码格式（不影响功能） |
| refactor | 重构 |
| test | 测试相关 |
| chore | 构建/工具变动 |

### 示例
```bash
git commit -m "feat(auth): 添加用户登录功能"
git commit -m "fix(api): 修复空指针异常"
```

## 分支策略

### 推荐分支命名
- `main` - 主分支，生产代码
- `develop` - 开发分支
- `feature/xxx` - 功能分支
- `hotfix/xxx` - 紧急修复
- `release/x.x.x` - 发布分支

## 常见问题

### 撤销最近一次提交
```bash
# 保留更改
git reset --soft HEAD~1

# 丢弃更改
git reset --hard HEAD~1
```

### 修改最近一次提交信息
```bash
git commit --amend -m "新的提交信息"
```

## Best Practices

- 频繁提交，保持提交粒度小
- 提交前先 pull 最新代码
- 使用有意义的提交信息
- 定期清理已合并的分支
- 重要操作前先备份
