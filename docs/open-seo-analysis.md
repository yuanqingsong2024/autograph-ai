# OpenSEO 项目分析与借鉴

> 基于 [every-app/open-seo](https://github.com/every-app/open-seo) 的研究分析

## OpenSEO 项目概述

OpenSEO 是一个开源 SEO 工具（10.3k ⭐），作为 Semrush 和 Ahrefs 的替代方案。

### 核心功能
- 关键词研究 (Keyword research)
- 排名追踪 (Rank tracking)
- 竞争对手分析 (Competitor Insights)
- 反向链接分析 (Backlinks)
- 网站审计 (Site Audits)
- AI 可见性 (AI Visibility)

---

## 技术栈分析

| 组件 | OpenSEO | Autograph (现状) |
|------|---------|------------------|
| **前端框架** | Vite + TypeScript + TanStack Start | Vue 3 + TypeScript + Vite |
| **后端框架** | - | FastAPI (Python) ✅ |
| **数据库** | Drizzle ORM + PostgreSQL | SQLAlchemy + PostgreSQL |
| **包管理** | pnpm (workspace) | pip + npm |
| **测试** | Vitest + Playwright | pytest + Playwright |
| **部署** | Docker + Cloudflare Workers | Docker |
| **AI 集成** | MCP Server | ✅ MCP Server (已实现) |

---

## 关键设计模式

### 1. MCP (Model Context Protocol) 架构

**OpenSEO 的实现:**
```
Claude Code ←→ MCP Server ←→ SEO Tools
                  ↓
            PostgreSQL DB
```

**Autograph 已实现:**
```
Claude Code ←→ MCP Server ←→ SEO Services
                  ↓              ↓
            PostgreSQL      DataForSEO API
```

**借鉴点:**
- ✅ MCP Server 架构 - **已实现**
- ✅ 工具按功能模块化 - **已实现**
- ⬜ MCP 工具发现机制优化

### 2. 数据源集成

**OpenSEO:**
- DataForSEO API - 核心 SEO 数据
- Google Search Console MCP - Google 数据

**Autograph:**
- DataForSEO API - 已集成
- Google Search Console - 待集成

**借鉴点:**
- ⬜ 集成 Google Search Console MCP
- ⬜ 添加更多数据源 (Bing Webmaster, Majestic, etc.)

### 3. 自托管与 SaaS 双模式

**OpenSEO:**
- 简单模式: Docker 单机部署
- 高级模式: Cloudflare Workers (多设备/团队)

**借鉴点:**
- ⬜ 简化 Docker 部署
- ⬜ Cloudflare Workers 部署选项
- ⬜ 团队协作功能

### 4. TanStack Start 架构

OpenSEO 使用 TanStack Start 的路由架构：

```
src/
├── routeTree.gen.ts    # 自动生成的路由树
├── router.tsx          # 路由配置
├── routes/
│   ├── index.tsx       # 首页
│   ├── keywords.tsx    # 关键词页面
│   └── ...
└── serverFunctions/    # 服务端函数
```

**Autograph 现状:**
- Vue Router 架构
- API 路由分离

**借鉴点:**
- ⬜ 考虑迁移部分功能到 API 路由
- ⬜ 标准化 API 响应格式

### 5. Drizzle ORM Schema 设计

OpenSEO 使用 Drizzle ORM 管理数据库 Schema：

```typescript
// 示例 Schema
export const keywords = pgTable('keywords', {
  id: serial('id').primaryKey(),
  keyword: text('keyword').notNull(),
  searchVolume: integer('search_volume'),
  difficulty: integer('difficulty'),
  createdAt: timestamp('created_at').defaultNow(),
});

// 迁移文件命名: 0000_fantastic_vanisher.sql
```

**Autograph 现状:**
- SQLAlchemy ORM
- Alembic 迁移

**借鉴点:**
- ✅ SQLAlchemy 同样成熟
- ⬜ Schema 文档化改进

---

## 差距分析

### 已完成 (Autograph)
1. ✅ MCP Server 实现
2. ✅ SEO 工具模块化
3. ✅ DataForSEO API 集成
4. ✅ 排名追踪、关键词研究、竞品分析、站点审计

### 进行中
- 🔄 MCP 工具完善
- 🔄 Agent Skills 工作流

### 待实现 (借鉴 OpenSEO)
1. **Google Search Console MCP 集成**
   - 真实搜索数据
   - 点击量、展示量
   - CTR 分析

2. **AI 可见性功能**
   - AI 搜索结果中的可见性
   - 引用追踪

3. **自动化工作流**
   - 定时任务
   - 报告自动生成
   - 告警通知

4. **多数据源**
   - Majestic API
   - Screaming Frog
   - Google Analytics

5. **部署优化**
   - Cloudflare Workers
   - 边缘计算
   - 无服务器架构

6. **团队协作**
   - 多用户支持
   - 权限管理
   - 协作编辑

---

## 实施路线图

### Phase 1: MCP 增强 (当前)
- [x] MCP Server 架构
- [x] 核心工具实现
- [x] Claude Code 配置
- [ ] Agent Skills 工作流
- [ ] 工具文档完善

### Phase 2: 数据源扩展
- [ ] Google Search Console MCP
- [ ] Google Analytics 集成
- [ ] 更多 SEO API 支持

### Phase 3: 功能增强
- [ ] AI 可见性分析
- [ ] 自动化报告
- [ ] 智能告警

### Phase 4: 部署与协作
- [ ] Cloudflare Workers 部署
- [ ] 团队协作功能
- [ ] SaaS 模式

---

## 代码质量对比

| 方面 | OpenSEO | Autograph |
|------|---------|-----------|
| **类型安全** | TypeScript 完整类型 | TypeScript + Pydantic |
| **测试覆盖** | Vitest + Playwright | pytest + Playwright |
| **代码规范** | ESLint + Prettier | ESLint + Prettier |
| **文档** | 完整 README + 文档站点 | API 文档 |
| **迁移管理** | Drizzle migrations | Alembic migrations |
| **日志** | 结构化日志 | 结构化日志 |

---

## 总结

OpenSEO 是一个设计精良的开源 SEO 工具，其 MCP 架构和 AI Agent 集成理念与 Autograph 的发展方向高度一致。Autograph 已经在以下方面做了很好的实现：

1. **MCP Server 架构** - 已完整实现
2. **SEO 工具模块化** - 按功能分离
3. **API 集成** - DataForSEO 已对接

未来可以借鉴的方向：

1. **数据源扩展** - Google Search Console 等
2. **AI 可见性** - 新兴的 AI 搜索优化
3. **部署架构** - Cloudflare Workers
4. **团队协作** - 多用户/多站点支持

---

## 参考资源

- [OpenSEO GitHub](https://github.com/every-app/open-seo)
- [MCP 协议文档](https://modelcontextprotocol.io)
- [Claude Code 文档](https://docs.anthropic.com/claude-code)
- [DataForSEO API](https://docs.dataforseo.com/)
