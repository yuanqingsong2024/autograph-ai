# autograph.ai 无用/偏离产品功能分析报告

> 生成时间：2026-10-06
> 基于：`develop` 分支 (a875fda8)

---

## 1. 执行摘要

| 类别 | 数量 | 代码行数 | 风险等级 |
|------|------|----------|----------|
| 无前端入口的后端功能 | 6 个 | ~1,634 行 | 🔴 高 |
| 前端有代码但未启用 | 2 个 | ~500 行 | 🟡 中 |
| 设计文档明确不做但已实现 | 2 个 | ~200 行 | 🟢 低 |
| **总计** | **10 个** | **~2,334 行** | - |

---

## 2. 🔴 高风险 - 无前端入口的后端功能

### 2.1 MCP 兼容接口 (mcp_compatible.py)
| 项目 | 内容 |
|------|------|
| **文件** | `backend/routers/mcp_compatible.py` |
| **代码量** | 629 行 |
| **API 端点** | `/api/v1/mcp/tools/*` |
| **功能描述** | 提供 MCP (Model Context Protocol) 客户端兼容接口，供第三方工具调用 |
| **前端使用情况** | ❌ 无入口 |
| **产品定位** | ❌ 不在核心功能列表 |
| **建议处理** | **标记为实验性功能** / 后续扩展 |

### 2.2 实时数据 (realtime.py)
| 项目 | 内容 |
|------|------|
| **文件** | `backend/routers/realtime.py` |
| **代码量** | 151 行 |
| **API 端点** | `/api/v1/realtime/*` |
| **功能描述** | 关键词/GEO评分/流量/告警的实时快照轮询 |
| **前端使用情况** | ❌ 无入口（仅有 monitoring.ts 配置） |
| **产品定位** | ❌ 设计文档明确"当前 snapshot_polling"，不实现 SSE |
| **建议处理** | **移除或标记 TODO** |

### 2.3 协同编辑 WebSocket (collaboration.py)
| 项目 | 内容 |
|------|------|
| **文件** | `backend/routers/collaboration.py` |
| **代码量** | 39 行 |
| **API 端点** | `/ws/collaboration/*` |
| **功能描述** | 多人实时协同编辑 WebSocket 服务 |
| **前端使用情况** | ⚠️ 富文本编辑器有代码但 `collaborationId` 为空时禁用 |
| **产品定位** | ❌ 设计文档明确"协作持久化（当前 503）" |
| **建议处理** | **保留代码但禁用**，等待产品规划 |

### 2.4 定时审计 (scheduled_audit.py)
| 项目 | 内容 |
|------|------|
| **文件** | `backend/routers/scheduled_audit.py` |
| **代码量** | 312 行 |
| **API 端点** | `/api/v1/scheduled-audits/*` |
| **功能描述** | 定时创建 SEO/GEO 审计任务 |
| **前端使用情况** | ❌ 无入口 |
| **产品定位** | ❌ 未在功能列表中明确 |
| **建议处理** | **评估是否需要** |

### 2.5 团队协作 (team_collaboration.py)
| 项目 | 内容 |
|------|------|
| **文件** | `backend/routers/team_collaboration.py` |
| **代码量** | 150 行 |
| **API 端点** | 待确认 |
| **功能描述** | 团队成员协作功能 |
| **前端使用情况** | ⚠️ 仅有 quota admin 中的 "团队版" 文案 |
| **产品定位** | ❌ 未在核心功能中明确 |
| **建议处理** | **评估是否需要** |

### 2.6 推荐系统 (recommendations.py)
| 项目 | 内容 |
|------|------|
| **文件** | `backend/routers/recommendations.py` |
| **代码量** | 353 行 |
| **API 端点** | `/api/v1/recommendations/*` |
| **功能描述** | 内容/关键词推荐 |
| **前端使用情况** | ❌ 无入口 |
| **产品定位** | ❌ 未在功能列表中明确 |
| **建议处理** | **评估是否需要** |

---

## 3. 🟡 中风险 - 前端有代码但未启用

### 3.1 富文本协同编辑
| 项目 | 内容 |
|------|------|
| **文件** | `frontend/src/components/RichTextEditor/RichTextEditorAdvanced.vue` |
| **代码量** | ~300 行 |
| **依赖** | `y-websocket`, `@tiptap/extension-collaboration` |
| **状态** | 代码存在但 `collaborationId` 为空时不启用 |
| **建议处理** | **保留但禁用**，确认后端 WebSocket 可用 |

### 3.2 监控仪表盘
| 项目 | 内容 |
|------|------|
| **文件** | `frontend/src/components/MonitoringDashboard.vue` |
| **代码量** | ~200 行 |
| **功能** | 实时统计数据展示 |
| **状态** | 有代码但实际使用情况不明 |
| **建议处理** | **确认使用场景** |

---

## 4. 🟢 低风险 - 设计文档明确不做但已实现

### 4.1 知乎一键发布
| 项目 | 内容 |
|------|------|
| **说明** | 设计文档明确"不做知乎发布" |
| **实际情况** | 可能有相关代码 |
| **建议处理** | 搜索并清理相关代码 |

### 4.2 40+ 平台分发
| 项目 | 内容 |
|------|------|
| **说明** | 设计文档明确"不做 40+ 平台分发" |
| **实际情况** | 有平台配置代码 |
| **建议处理** | 确认实际支持平台，清理多余配置 |

---

## 5. 已注册但可能冗余的后端路由

| 路由文件 | 说明 | 建议 |
|----------|------|------|
| `versions.py` | 版本管理 | 确认使用场景 |
| `temp_results.py` | 临时结果 | 确认是否需要 |
| `sort_order.py` | 排序配置 | 前端有使用（AI Providers），保留 |

---

## 6. geo_promotion 子模块分析

`geo_promotion` 被拆分为多个子模块但统一由 `geo_promotion.py` 注册：

| 子模块 | 功能 | 前端入口 |
|--------|------|----------|
| `geo_promotion_brand.py` | 品牌管理 | 待确认 |
| `geo_promotion_business.py` | 商业信息 | 待确认 |
| `geo_promotion_import.py` | 导入功能 | 待确认 |
| `geo_promotion_knowledge.py` | 知识库 | 待确认 |
| `geo_promotion_questions.py` | 问题管理 | 待确认 |
| `geo_promotion_revision.py` | 修订历史 | 待确认 |
| `geo_promotion_sampling.py` | 采样功能 | 待确认 |
| `geo_promotion_sources.py` | 来源管理 | 待确认 |

**建议**：确认这些子模块是否都被 `geo_promotion.py` 正确使用。

---

## 7. 清理建议

### 立即处理 (🔴)
1. **MCP 兼容接口** - 标记为实验性，或添加前端入口
2. **Realtime 端点** - 评估是否需要，如不需要移除
3. **定时审计** - 确认产品需求，无需求则移除

### 后续评估 (🟡)
1. **团队协作** - 与产品确认路线图
2. **推荐系统** - 评估是否有商业价值
3. **协同编辑** - 确认后端 WebSocket 稳定性

### 确认后清理 (🟢)
1. **知乎发布代码** - 搜索并清理
2. **多余平台配置** - 确认实际支持列表

---

## 8. 代码统计汇总

| 功能模块 | 文件路径 | 代码行数 | 风险 |
|----------|----------|----------|------|
| MCP 兼容 | `backend/routers/mcp_compatible.py` | 629 | 🔴 |
| 推荐系统 | `backend/routers/recommendations.py` | 353 | 🟡 |
| 定时审计 | `backend/routers/scheduled_audit.py` | 312 | 🔴 |
| 实时数据 | `backend/routers/realtime.py` | 151 | 🔴 |
| 团队协作 | `backend/routers/team_collaboration.py` | 150 | 🟡 |
| 协同编辑 | `frontend/src/components/RichTextEditor/RichTextEditorAdvanced.vue` | ~300 | 🟡 |
| 监控仪表盘 | `frontend/src/components/MonitoringDashboard.vue` | ~200 | 🟡 |
| **总计** | - | **~2,095 行** | - |

---

## 9. 决策事项

请确认以下事项以便制定清理计划：

1. [ ] MCP 接口是否需要保留作为扩展能力？
2. [ ] 实时数据功能是否有产品路线图？
3. [ ] 协同编辑是否计划在后续版本实现？
4. [ ] 推荐系统是否有商业价值？
5. [ ] 定时审计是否来自客户需求？

---

*报告生成：autograph.ai 产品分析工具*
