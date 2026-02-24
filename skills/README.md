# Skills

Skills 是为 AI Agent 扩展能力的专用模块。每个 Skill 包含一组指令、脚本或资源，用于帮助 AI 此项目的特定上下文中更高效、准确地执行任务。

## 目录结构

建议每个 Skill 作为一个独立的文件夹，包含至少一个 `SKILL.md` 文件：

```
skills/
  ├── skill_name/
  │   ├── SKILL.md       # 核心指令文件，包含 frontmatter 元数据
  │   ├── scripts/       # (可选) 辅助脚本
  │   └── examples/      # (可选) 示例代码或模板
```

## 如何使用

当您需要 AI 处理特定领域的复杂任务时，AI 会根据任务上下文主动读取相关 Skill 的指导文件。
您也可以显式指示 AI：“请使用 code_audit skill 审查这段代码”。

## 现有 Skills

- **code_audit**: 基于项目全局规则的代码审计与质量检查指南。
