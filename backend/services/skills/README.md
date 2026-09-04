# Autograph.ai Skills 系统

> 基于 Agent Skills 规范的渐进式上下文加载系统
> 参考: x-agent, pi-agent, ifai, Caveman

## 概述

Skills 是 Autograph.ai 的能力封装单元，采用「渐进式披露」原则，支持动态加载、热更新、Token 追踪和 Multi-Agent 协作。

| 层级 | 时机 | 内容 | Token |
|------|------|------|-------|
| **L1** | 启动时 | name + description | ~100/skill |
| **L2** | 匹配时 | SKILL.md 正文 | <5k/skill |
| **L3** | 执行时 | references/ + scripts/ | 按需 |

## 目录结构

```
services/skills/
├── loader.py                    # SkillLoader - 渐进式加载引擎
├── registry.py                  # SkillRegistry + IntentRouter
├── types.py                    # 类型定义
├── parser.py                   # YAML/Frontmatter 解析器
├── skill_workflow_executor.py   # Skill 工作流执行器
├── dynamic_skill_manager.py     # 动态 Skill 管理 (热更新)
├── token_tracker.py             # Token 消耗追踪
├── content_compressor.py        # Caveman 风格压缩
├── multi_agent_orchestrator.py  # Multi-Agent 协作引擎
│
├── seo-analysis/                # SEO 分析技能
├── geo-optimization/            # GEO 优化技能
├── content-generation/          # 内容生成技能
└── multi-platform-publish/      # 多平台发布技能
```

## 核心模块

### 1. 渐进式加载 (loader.py)
```python
from backend.services.skills import SkillLoader, LoadLevel

loader = SkillLoader()
loader.discover(project_root)
skill = loader.load_skill("seo-analysis", LoadLevel.FULL)
```

### 2. 意图路由 (registry.py)
```python
from backend.services.skills import SkillRegistry

registry = SkillRegistry(loader)
registry.initialize(project_root)
matched = registry.route_intent("分析SEO文章")
```

### 3. 动态 Skill 管理 (dynamic_skill_manager.py)
```python
from backend.services.skills import DynamicSkillManager

manager = DynamicSkillManager()
skill = manager.register(name="custom", description="...", body="...")
manager.update("custom", version="1.1.0")
manager.rollback("custom", "1.0.0")
```

### 4. Token 追踪 (token_tracker.py)
```python
from backend.services.skills import TokenTracker

tracker = TokenTracker()
tracker.record(skill_name="seo", input_tokens=1500, output_tokens=800)
stats = tracker.get_statistics()
suggestions = tracker.get_compression_suggestions()
```

### 5. Caveman 压缩 (content_compressor.py)
```python
from backend.services.skills import ContentCompressor, ContentType

compressor = ContentCompressor()
result = compressor.compress(json_data)
```

### 6. Multi-Agent 协作 (multi_agent_orchestrator.py)
```python
from backend.services.skills import MultiAgentOrchestrator, AgentTask

orchestrator = MultiAgentOrchestrator()

tasks = [
    AgentTask(task_id="t1", skill_name="seo-analysis", intent="分析"),
    AgentTask(task_id="t2", skill_name="geo-optimization", intent="优化"),
]
result = await orchestrator.execute_parallel(tasks)
```

## 结果聚合策略

| 策略 | 说明 | 适用场景 |
|------|------|----------|
| `merge` | 合并所有结果 | 综合分析 |
| `first` | 返回第一个成功 | 快速响应 |
| `best` | 返回最佳结果 | 质量优先 |
| `vote` | 投票聚合 | 分类/选择 |
| `chain` | 链式保留 | 流水线 |

## SKILL.md 格式

```markdown
---
name: skill-name
description: "技能功能描述，用于意图路由匹配。"
version: "1.0"
category: "generation|analysis|publishing|optimization"
timeout: 30000
---
# Skill 名称

## 执行流程
1. 步骤一
2. 步骤二

## 输入参数
- `param1`: 描述

## 输出格式
```json
{
  "result": "值"
}
```

## 参考资料
详见 [文档](../references/guide.md)
```

## 测试

```bash
python -m pytest backend/tests/unit/test_skills*.py backend/tests/unit/test_multi_agent.py -v
```

**测试数量**: 65+ 个测试用例
