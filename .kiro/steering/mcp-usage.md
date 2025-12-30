---
inclusion: always
---

# MCP 工具使用指南

## 可用的 MCP 服务器

本项目配置了以下 MCP 服务器，请根据场景合理使用：

### 1. Sequential Thinking (深度思考)

**用途**：复杂问题分析、架构设计、Bug 排查

**何时使用**：
- 重构超过 3 个文件的代码
- 排查难以复现的 Bug
- 设计新功能架构
- 分析性能问题

**调用方式**：
```
使用 mcp_sequential_thinking_sequentialthinking 工具
```

### 2. Context7 (文档查询)

**用途**：查询第三方库的最新文档

**何时使用**：
- 不确定某个 API 的用法
- 需要查看库的最新特性
- 验证某个功能是否存在

**调用方式**：
```
1. 先调用 mcp_context7_resolve_library_id 获取库 ID
2. 再调用 mcp_context7_get_library_docs 获取文档
```

**常用库 ID**：
- Vue 3: `/vuejs/vue`
- Element Plus: `/element-plus/element-plus`
- FastAPI: `/tiangolo/fastapi`
- Pinia: `/vuejs/pinia`

### 3. Memory (知识图谱)

**用途**：存储和检索项目知识

**何时使用**：
- 记录重要的架构决策
- 存储 Bug 修复方案
- 保存配置变更历史
- 记录用户偏好

**调用方式**：
```
# 创建实体
mcp_memory_create_entities

# 搜索知识
mcp_memory_search_nodes

# 读取完整图谱
mcp_memory_read_graph
```

**实体类型建议**：
- `Decision`: 架构决策
- `Bug`: Bug 记录
- `Feature`: 功能特性
- `Config`: 配置项
- `Pattern`: 代码模式

### 4. Puppeteer (网页读取)

**用途**：读取网页内容、截图

**何时使用**：
- 用户提供了 URL 链接
- 需要查看在线文档
- 验证网页内容

**调用方式**：
```
1. mcp_puppeteer_puppeteer_navigate - 导航到 URL
2. mcp_puppeteer_puppeteer_screenshot - 截图
3. mcp_puppeteer_puppeteer_evaluate - 执行 JS 获取内容
```

**注意事项**：
- 不要根据训练记忆猜测网页内容
- 必须实际访问获取最新信息

## 使用优先级

1. **简单问题**：直接回答，无需 MCP
2. **API 用法**：使用 Context7 查询文档
3. **复杂分析**：使用 Sequential Thinking
4. **知识存储**：使用 Memory 记录重要信息
5. **外部链接**：使用 Puppeteer 读取

## 组合使用场景

### 场景 1：实现新功能
```
1. Sequential Thinking - 分析需求，设计方案
2. Context7 - 查询相关库文档
3. Memory - 记录设计决策
```

### 场景 2：排查 Bug
```
1. Sequential Thinking - 分析问题根因
2. Memory - 搜索是否有类似问题记录
3. Memory - 记录修复方案
```

### 场景 3：学习新技术
```
1. Context7 - 查询官方文档
2. Puppeteer - 读取教程/博客
3. Memory - 记录学习要点
```

## 自动批准的工具

以下工具已配置自动批准，无需用户确认：

- Context7: `resolve-library-id`, `get-library-docs`
- Memory: `create_entities`, `create_relations`, `add_observations`, `search_nodes`, `open_nodes`, `read_graph`
- Sequential Thinking: `sequentialthinking`
