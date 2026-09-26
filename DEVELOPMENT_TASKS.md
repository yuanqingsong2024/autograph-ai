# Autograph.ai 开发任务包

> **版本**: v1.0  
> **生成日期**: 2026-09-11  
> **基于**: PRODUCT_ROADMAP.md  

---

## 📋 任务总览

| 阶段 | 任务数 | 预计工时 | 状态 |
|------|--------|----------|------|
| 阶段一：质量筑基 | 4 | 2-4 周 | ⬜ |
| 阶段二：商业化冲刺 | 4 | 3-4 周 | ⬜ |
| 阶段三：差异化竞争 | 4 | 4-6 周 | ⬜ |
| 阶段四：平台化生态 | 4 | 4-6 周 | ⬜ |
| **总计** | **16** | **13-20 周** | ⬜ |

---

## 阶段一：质量筑基

### T1.1：E2E 测试管道集成

**前置条件**: 无  
**依赖任务**: 无  
**优先级**: P0  

**任务清单**:
- [ ] 1.1.1 在 `frontend/package.json` 添加 Playwright 测试脚本
- [ ] 1.1.2 配置 `.github/workflows/ci.yml` E2E 测试 job
- [ ] 1.1.3 添加 Playwright 浏览器缓存配置
- [ ] 1.1.4 创建测试覆盖矩阵文档
- [ ] 1.1.5 补充关键用户旅程 E2E 测试（≥5 个）

**交付物**:
- `frontend/package.json` 更新
- `.github/workflows/ci.yml` E2E job
- `frontend/e2e/` 新增测试文件

---

### T1.2：后端集成测试

**前置条件**: T1.1  
**依赖任务**: T1.1  
**优先级**: P0  

**任务清单**:
- [ ] 1.2.1 创建 `backend/tests/integration/` 目录结构
- [ ] 1.2.2 编写 `conftest.py` 共享 fixture
- [ ] 1.2.3 编写 `test_auth.py` 认证链路测试
- [ ] 1.2.4 编写 `test_quota.py` 配额系统测试
- [ ] 1.2.5 编写 `test_seo.py` SEO 分析链路测试
- [ ] 1.2.6 编写 `test_content.py` 内容生成链路测试
- [ ] 1.2.7 编写 `test_publish.py` 发布链路测试
- [ ] 1.2.8 配置 CI PostgreSQL 迁移测试 job

**交付物**:
- `backend/tests/integration/` 完整测试套件
- ≥100 个集成测试用例
- CI 迁移测试 job

---

### T1.3：Sentry 监控集成

**前置条件**: 无  
**依赖任务**: 无  
**优先级**: P1  

**任务清单**:
- [ ] 1.3.1 创建 `backend/core/sentry_config.py` 后端配置
- [ ] 1.3.2 在 `main.py` 初始化 Sentry SDK
- [ ] 1.3.3 创建 `frontend/src/plugins/sentry.ts` 前端插件
- [ ] 1.3.4 配置 `frontend/src/main.ts` Sentry 初始化
- [ ] 1.3.5 配置 `vercel.json` Sentry 环境变量
- [ ] 1.3.6 实现 `beforeSend` 脱敏处理

**交付物**:
- `backend/core/sentry_config.py`
- `frontend/src/plugins/sentry.ts`
- Sentry DSN 配置文档

---

### T1.4：错误处理标准化

**前置条件**: T1.3  
**依赖任务**: T1.3  
**优先级**: P1  

**任务清单**:
- [ ] 1.4.1 创建 `backend/core/exceptions.py` 错误代码体系
- [ ] 1.4.2 实现 `AppException` 基类和工厂函数
- [ ] 1.4.3 创建 `backend/core/handlers.py` 全局异常处理器
- [ ] 1.4.4 实现 RFC 7807 Problem Details 响应格式
- [ ] 1.4.5 添加 Correlation ID 到所有响应头
- [ ] 1.4.6 更新所有 API 路由使用统一异常

**交付物**:
- `backend/core/exceptions.py`
- `backend/core/handlers.py`
- 统一的错误响应格式

---

## 阶段二：商业化冲刺

### T2.1：多用户支持（组织）

**前置条件**: T1.4  
**依赖任务**: T1.4  
**优先级**: P0  

**任务清单**:
- [ ] 2.1.1 创建 Alembic 迁移脚本 `add_organizations_v2.py`
- [ ] 2.1.2 创建 `backend/models/organization_models.py` 组织模型
- [ ] 2.1.3 实现 `backend/core/organization_deps.py` RBAC 中间件
- [ ] 2.1.4 创建 `backend/routers/organizations.py` 组织 API 路由
- [ ] 2.1.5 创建 `frontend/src/stores/organization.ts` Pinia store
- [ ] 2.1.6 创建 `frontend/src/components/OrganizationSwitcher.vue` 组织切换器
- [ ] 2.1.7 添加组织创建/编辑/删除前端页面
- [ ] 2.1.8 实现成员邀请和角色管理

**交付物**:
- 组织管理完整 CRUD API
- 组织切换 UI 组件
- 完整的 RBAC 权限系统

---

### T2.2：Stripe 支付集成

**前置条件**: T2.1  
**依赖任务**: T2.1  
**优先级**: P0  

**任务清单**:
- [ ] 2.2.1 创建 `backend/services/billing/stripe_service.py` 支付服务
- [ ] 2.2.2 实现订阅创建/更新/取消逻辑
- [ ] 2.2.3 创建 `backend/routers/billing.py` 支付 API 路由
- [ ] 2.2.4 实现 Stripe Webhook 处理端点
- [ ] 2.2.5 创建定价套餐页面组件
- [ ] 2.2.6 创建结账流程前端组件
- [ ] 2.2.7 添加 Stripe Billing Portal 集成
- [ ] 2.2.8 实现支付成功/失败通知

**交付物**:
- `backend/services/billing/stripe_service.py`
- 完整的支付前端结账流程
- Webhook 处理逻辑

---

### T2.3：Redis 配额引擎

**前置条件**: T2.1  
**依赖任务**: T2.1  
**优先级**: P0  

**任务清单**:
- [ ] 2.3.1 创建 `backend/services/quota_engine.py` 配额服务
- [ ] 2.3.2 实现 Redis Lua 原子操作扣减
- [ ] 2.3.3 配置套餐配额限制（free/pro/agency/enterprise）
- [ ] 2.3.4 创建配额检查中间件
- [ ] 2.3.5 实现配额重置逻辑（月度自动滚动）
- [ ] 2.3.6 添加配额使用查询 API
- [ ] 2.3.7 创建配额不足前端提示组件

**交付物**:
- `backend/services/quota_engine.py`
- Redis 配额原子操作
- 完整的配额管理 API

---

### T2.4：管理后台

**前置条件**: T2.2, T2.3  
**依赖任务**: T2.2, T2.3  
**优先级**: P1  

**任务清单**:
- [ ] 2.4.1 创建 `backend/routers/admin.py` 管理 API
- [ ] 2.4.2 实现管理员认证中间件
- [ ] 2.4.3 创建用户管理 API（列表/暂停/删除）
- [ ] 2.4.4 创建组织管理 API
- [ ] 2.4.5 创建账单管理 API
- [ ] 2.4.6 创建系统健康检查 API
- [ ] 2.4.7 创建审计日志 API
- [ ] 2.4.8 创建 `frontend/src/views/Admin/` 管理页面
- [ ] 2.4.9 创建用户管理组件
- [ ] 2.4.10 创建组织管理组件
- [ ] 2.4.11 创建账单概览组件

**交付物**:
- `backend/routers/admin.py`
- `frontend/src/views/Admin/` 完整管理后台
- 审计日志系统

---

## 阶段三：差异化竞争

### T3.1：NLP GEO 对话式分析

**前置条件**: T2.4  
**依赖任务**: T2.4  
**优先级**: P0  

**任务清单**:
- [ ] 3.1.1 创建 `backend/services/geo_chatbot.py` 对话引擎
- [ ] 3.1.2 实现意图分类器（6 种查询类型）
- [ ] 3.1.3 实现对话上下文管理
- [ ] 3.1.4 创建 `backend/routers/seo_chat.py` 聊天 API
- [ ] 3.1.5 创建 `frontend/src/stores/geoChat.ts` Chat store
- [ ] 3.1.6 创建 `frontend/src/views/GEO/GEOChat.vue` 聊天 UI
- [ ] 3.1.7 实现快捷问题按钮
- [ ] 3.1.8 实现 Markdown 渲染组件
- [ ] 3.1.9 实现数据可视化组件集成

**交付物**:
- `backend/services/geo_chatbot.py`
- `frontend/src/views/GEO/GEOChat.vue`
- 自然语言 SEO 查询功能

---

### T3.2：Answer Block 深度优化

**前置条件**: T3.1  
**依赖任务**: T3.1  
**优先级**: P1  

**任务清单**:
- [ ] 3.2.1 创建 `backend/services/answer_block_optimizer.py` 优化器
- [ ] 3.2.2 实现 HowTo 检测和模板生成
- [ ] 3.2.3 实现 FAQ 检测和模板生成
- [ ] 3.2.4 实现 Definition 检测和模板生成
- [ ] 3.2.5 实现 Steps 检测和模板生成
- [ ] 3.2.6 实现 Schema 生成器
- [ ] 3.2.7 创建 Answer Block 分析 API
- [ ] 3.2.8 创建前端 Answer Block 建议组件
- [ ] 3.2.9 实现内容优化建议展示

**交付物**:
- `backend/services/answer_block_optimizer.py`
- Answer Block 优化建议前端组件
- 完整的 Schema 生成逻辑

---

### T3.3：实时数据流

**前置条件**: T3.2  
**依赖任务**: T3.2  
**优先级**: P1  

**任务清单**:
- [ ] 3.3.1 创建 `backend/routers/realtime.py` 实时 API
- [ ] 3.3.2 实现 SSE 流端点（SEO 实时更新）
- [ ] 3.3.3 实现关键词排名实时更新端点
- [ ] 3.3.4 配置 Redis Pub/Sub 消息通道
- [ ] 3.3.5 实现心跳保活机制
- [ ] 3.3.6 创建前端 SSE 连接管理 Hook
- [ ] 3.3.7 创建实时数据看板组件
- [ ] 3.3.8 实现连接状态指示器

**交付物**:
- `backend/routers/realtime.py`
- SSE 实时流后端
- 前端实时数据组件

---

### T3.4：3D 可视化报告

**前置条件**: T3.3  
**依赖任务**: T3.3  
**优先级**: P2  

**任务清单**:
- [ ] 3.4.1 创建 `frontend/src/components/visualization/GEO3DRadar.vue`
- [ ] 3.4.2 实现 Three.js 3D 雷达图组件
- [ ] 3.4.3 添加 OrbitControls 交互
- [ ] 3.4.4 创建 GEO 评分仪表盘
- [ ] 3.4.5 实现 3D 图表动画效果
- [ ] 3.4.6 优化移动端渲染性能

**交付物**:
- `frontend/src/components/visualization/GEO3DRadar.vue`
- Three.js 3D 可视化组件
- 交互式 GEO 仪表盘

---

## 阶段四：平台化生态

### T4.1：插件系统

**前置条件**: T3.4  
**依赖任务**: T3.4  
**优先级**: P1  

**任务清单**:
- [ ] 4.1.1 创建 `backend/services/plugin_system/plugin_manager.py`
- [ ] 4.1.2 实现插件 Manifest 规范
- [ ] 4.1.3 实现插件沙箱隔离
- [ ] 4.1.4 创建插件注册表 API
- [ ] 4.1.5 创建插件安装/卸载逻辑
- [ ] 4.1.6 创建插件商店前端页面
- [ ] 4.1.7 实现插件配置 UI
- [ ] 4.1.8 实现插件生命周期管理

**交付物**:
- `backend/services/plugin_system/plugin_manager.py`
- 插件商店前端
- 完整的插件生命周期管理

---

### T4.2：团队协作

**前置条件**: T4.1  
**依赖任务**: T4.1  
**优先级**: P1  

**任务清单**:
- [ ] 4.2.1 创建 `backend/routers/team_collaboration.py`
- [ ] 4.2.2 实现团队活动流 API
- [ ] 4.2.3 实现评论和讨论 API
- [ ] 4.2.4 实现共享内容库 API
- [ ] 4.2.5 创建团队成员管理组件
- [ ] 4.2.6 创建活动流组件
- [ ] 4.2.7 创建评论组件
- [ ] 4.2.8 实现 @ 提及和通知

**交付物**:
- `backend/routers/team_collaboration.py`
- 团队协作前端组件
- 完整的团队协作功能

---

### T4.3：国际化

**前置条件**: T4.2  
**依赖任务**: T4.2  
**优先级**: P2  

**任务清单**:
- [ ] 4.3.1 创建 `frontend/src/locales/zh-CN.json` 中文翻译
- [ ] 4.3.2 创建 `frontend/src/locales/en.json` 英文翻译
- [ ] 4.3.3 创建 `frontend/src/locales/ja.json` 日文翻译
- [ ] 4.3.4 配置 vue-i18n
- [ ] 4.3.5 创建语言切换组件
- [ ] 4.3.6 更新所有前端文案使用 i18n key
- [ ] 4.3.7 添加 RTL 支持（可选）

**交付物**:
- `frontend/src/locales/` 翻译文件
- 语言切换组件
- 完整的国际化配置

---

### T4.4：企业部署

**前置条件**: T4.3  
**依赖任务**: T4.3  
**优先级**: P2  

**任务清单**:
- [ ] 4.4.1 更新 `docker-compose.yml` 企业配置
- [ ] 4.4.2 配置 PostgreSQL 主从复制
- [ ] 4.4.3 配置 Redis Sentinel/Failover
- [ ] 4.4.4 配置 Nginx 反向代理
- [ ] 4.4.5 配置 SSL/TLS 证书
- [ ] 4.4.6 创建 Kubernetes 部署清单（可选）
- [ ] 4.4.7 创建部署文档
- [ ] 4.4.8 配置日志聚合

**交付物**:
- `docker-compose.yml` 企业级配置
- 部署文档
- 完整的部署配置

---

## 执行记录

> **诚实状态（2026-09-26，AG-GAP-011）**：以下以代码现状为准，不再将「文件存在 / 演示 JSON」记为完成。
> P0 AG-GAP-001～006 与 P1 AG-GAP-007～010 已在分支 `fix/p0-gap-001-006` 部分落地；下表覆盖 DEVELOPMENT_TASKS 原四阶段任务。

| 日期 | 任务 ID | 操作 | 执行者 | 状态 |
|------|---------|------|--------|------|
| 2026-09-11 | T1.1 | E2E 测试管道集成 | Sisyphus | ⚠️ 部分（有 e2e 配置；覆盖面有限） |
| 2026-09-11 | T1.2 | 后端集成测试 | Sisyphus | ⚠️ 部分（`backend/tests` 存在；勿宣称固定通过数） |
| 2026-09-11 | T1.3 | Sentry 监控集成 | Sisyphus | ⚠️ 部分（依赖 env；未全量验证） |
| 2026-09-11 | T1.4 | 错误处理标准化 | Sisyphus | ⚠️ 部分（AppException 有；非全路由） |
| 2026-09-11 | T2.1 | 多用户支持（组织） | Sisyphus | ⚠️ 部分（组织模型/路由有；产品化未满） |
| 2026-09-26 | T2.2 | Stripe 支付集成 | — | ⚠️ 部分（AG-GAP-005：org 解析+env 键；需配置 Stripe） |
| 2026-09-26 | T2.3 | Redis 配额引擎 | — | ⚠️ 部分（AG-GAP-010：compose Redis + 内存回退；调用面仍有限） |
| 2026-09-26 | T2.4 | 管理后台 | — | ⚠️ 部分（AG-GAP-004：鉴权修复；无完整 Admin 前端） |
| 2026-09-26 | T3.1 | NLP GEO 对话式分析 | — | ⚠️ 部分（AG-GAP-003：GEOChat 已接后端；依赖模型可用性） |
| 2026-09-11 | T3.2 | Answer Block 深度优化 | Sisyphus | ⚠️ 部分（服务存在；端到端产品化未充分验收） |
| 2026-09-26 | T3.3 | 实时数据流 | — | ❌ 未完成（AG-GAP-007/012：仅 snapshot 轮询，非 SSE） |
| 2026-09-11 | T3.4 | 3D 可视化报告 | Sisyphus | ❌ 未完成 |
| 2026-09-26 | T4.1 | 插件系统 | — | ❌ 实验/规划（有 plugin_manager 骨架；无商店/安装闭环） |
| 2026-09-26 | T4.2 | 团队协作 | — | ❌ 未开放（AG-GAP-009：无持久化，入口隐藏） |
| 2026-09-11 | T4.3 | 国际化 | Sisyphus | ⚠️ 部分（勿宣称三语完整） |
| 2026-09-11 | T4.4 | 企业部署 | Sisyphus | ⚠️ 部分（compose 含 MinIO/Redis；非完整企业清单） |

图例：✅ 可交付完成 · ⚠️ 代码有但验收未满 / 有条件 · ❌ 未完成或仅演示

---

## 验收标准

### 阶段一验收
- [x] E2E 测试配置存在（稳定率与覆盖面需按 CI 实跑确认，不写死通过数）
- [ ] ≥100 个集成测试用例稳定通过（以当次 pytest 实跑为准，文档不虚构数量）
- [ ] Sentry 在目标环境捕获前后端错误（需配置 DSN 并验证）
- [x] AppException / Problem Details 基础能力已实现（覆盖率未保证 100%）

### 阶段二验收
- [x] 组织相关 API/模型存在
- [ ] RBAC 全产品面验证完成
- [ ] Stripe webhook 在真实 Stripe 环境验证
- [x] 配额超额返回统一 `QUOTA_EXCEEDED`；无 Redis 时开发可内存回退 / 生产需 Redis（AG-GAP-010）
- [x] Admin API 鉴权有效（非管理员 403）；完整管理 UI 仍缺

### 阶段三验收
- [x] GEOChat / seo_chat 可真实请求后端（失败可见，非 mock 成功）
- [ ] Answer Block 优化端到端产品验收
- [ ] SSE 实时流（当前仅为 HTTP 快照轮询，见 `/api/v1/realtime/meta`）
- [ ] 3D 可视化正常工作

### 阶段四验收
- [ ] 插件系统可安装/卸载并有商店 UI（当前为实验骨架）
- [ ] 团队协作持久化 + 组织隔离 + 产品入口（当前未开放）
- [ ] 中/英/日三种语言完整支持
- [ ] 企业级 Docker/K8s 部署清单验收

### 相关缺口工单（gap-report / handoff-pack）
- P0 AG-GAP-001～006：已处理（审计路由、平台文案、GEOChat、Admin、Billing org、content 假生成）
- P1 AG-GAP-007～010：已处理（仪表盘空态、geo.ts、协作隐藏、Redis 配额）
- P2 AG-GAP-011～012：本文档与对外宣称降噪
