我已经把现状整理成一套可以按顺序执行的重构任务。建议采用“先前端 UI 基础，再拆大组件，再收后端架构债，最后补测试”的顺序推进，这样每一步都能独立验证、风险可控。

## 总体执行原则
- 每个任务都先做现状收敛，再做拆分或替换，避免边改边欠新债。
- 先处理“用户可见、收益最大”的 UI 问题，再处理“内部架构、收益更大但影响更广”的后端问题。
- 每个任务完成后都做最小可验证检查，再进入下一项。

## 任务清单（按执行顺序）

### 1) 统一前端主题系统，收敛 UI 样式债
目标：把当前碎片化的主题实现收拢到更稳定的 CSS 变量和设计系统上，减少 `dark-unified.css`、页面级覆盖和硬编码颜色。

重点范围：
- `frontend/src/styles/themes/dark-unified.css`
- `frontend/src/styles/pages/data-collection-dark-theme.css`
- `frontend/src/styles/components/dark-theme-unified.css`
- `frontend/src/utils/theme-system.ts`
- `frontend/src/config/theme.ts`
- `frontend/src/styles/index.css`

要做的事：
- 梳理当前主题切换链路，明确到底是 `html.dark`、`theme-*` class、`data-theme` 还是 CSS 变量为主。
- 清理明显重复的页面级暗色覆盖，保留真正必要的局部修正。
- 将高频硬编码颜色逐步替换为设计令牌。
- 统一按钮、卡片、导航、表单等基础组件的视觉语义。

验收标准：
- 主题切换行为不变。
- 页面级重复覆盖显著减少。
- 新增样式尽量只依赖设计变量，不再新增硬编码颜色。

---

### 2) 拆分最重的前端大组件，降低 UI 维护成本
目标：把超大 Vue 文件从“页面 + 业务 + 状态 + 样式”混合结构，拆成更清晰的容器组件、展示组件和 composable。

优先拆分对象：
- `frontend/src/views/DataCollection/components/CollectionHistory.vue`
- `frontend/src/views/DataCollection/components/CollectionProgress.vue`
- `frontend/src/views/DataCollection/components/CollectionForm.vue`
- `frontend/src/views/DataCollection/components/CollectionMethodDialog.vue`
- `frontend/src/views/CreationCenter/components/DataCollectionTab.vue`
- `frontend/src/views/CreationCenter/components/AIGenerationTab.vue`
- `frontend/src/views/CreationCenter/components/PublishingTab.vue`
- `frontend/src/views/Publishing/index.vue`
- `frontend/src/views/AIGeneration/index.vue`
- `frontend/src/views/GEO/GEOOptimize.vue`

要做的事：
- 先提取纯展示子组件。
- 再把复杂状态和 API 调用下沉到 composable 或领域 store。
- 统一重复的加载态、空状态、操作按钮和消息提示。
- 去掉单文件中最明显的职责混杂。

验收标准：
- 大文件行数明显下降。
- 样式、状态、逻辑边界更清晰。
- 复用率提高，重复实现减少。

---

### 3) 统一前端交互规范，修正不一致的 UI 体验
目标：让按钮、消息、加载态、空状态、响应式布局更统一，避免“同类页面体验不一致”。

重点范围：
- `frontend/src/layout/components/Navbar.vue`
- `frontend/src/layout/components/Sidebar.vue`
- `frontend/src/views/Settings/**`
- `frontend/src/views/Publishing/**`
- `frontend/src/views/AIGeneration/**`
- `frontend/src/views/DataCollection/**`

要做的事：
- 统一按钮风格和状态反馈方式。
- 统一 `ElMessage` / `ElNotification` 的使用规范。
- 补足移动端适配断点。
- 把页面级重复交互抽成通用模式。

验收标准：
- 主要页面的操作反馈一致。
- 移动端布局不再明显错位。
- 导航和工具区交互更统一。

---

### 4) 收敛后端数据库访问层，消除多套并行实现
目标：把 `get_db()`、`db_manager.execute_query()`、原生 `sqlite3` 等并行路径收拢到更单一、更可维护的访问方式。

重点范围：
- `backend/core/database.py`
- `backend/core/database_config.py`
- `backend/core/sqlite_database.py`
- `backend/models/db_models.py`
- 相关服务和仓库层

要做的事：
- 明确主数据库访问路径。
- 清掉明显的重复封装和过渡兼容层。
- 让同步/异步边界更清晰。
- 统一事务、异常和会话生命周期处理。

验收标准：
- 主路径只保留一套。
- 新代码不再新增并行数据库通道。
- 常见查询路径更容易测试和追踪。

---

### 5) 拆分最重的后端服务，先处理采集体系和配置管理
目标：优先处理最重、最混杂、最容易出问题的服务单体。

重点范围：
- `backend/services/collector_manager.py`
- `backend/services/config_manager.py`
- `backend/services/rank_tracking_service.py`
- `backend/services/recommendation_service.py`
- `backend/services/event_tracker_service.py`
- `backend/services/trending_service.py`
- `backend/services/technical_seo_service.py`
- `backend/services/crawlers/**`
- `backend/services/collectors/**`

要做的事：
- 将采集调度、适配器注册、结果归一化、成本统计拆开。
- 明确 `crawlers` 和 `collectors` 的边界，减少双体系并存。
- 把配置管理拆成更小的职责模块。

验收标准：
- 单文件职责更清楚。
- 旧实现和新实现不再长期并存。
- 关键链路更容易补测试。

---

### 6) 统一 ORM 模型归属，清理 services 里的模型定义
目标：把散落在服务里的 ORM 模型集中起来，降低 Alembic 和测试复杂度。

重点范围：
- `backend/services/api_key_manager.py`
- `backend/services/usage_tracker.py`
- `backend/services/content_optimizer.py`
- `backend/services/ai_model_service.py`
- `backend/services/ai_provider_service.py`
- `backend/services/seo_quota.py`
- `backend/repositories/competitor_analysis_repository.py`

要做的事：
- 把模型迁移到统一的 `backend/models/`。
- 去掉服务内部重复 `declarative_base()`。
- 清理仓库层内部动态定义模型的写法。

验收标准：
- 模型定义集中化。
- 迁移和测试更稳定。
- 服务层只保留业务逻辑。

---

### 7) 为重构过的关键模块补测试，建立回归保护
目标：每做完一块重构，就补对应测试，避免后续返工。

优先补测模块：
- `collector_manager`
- `config_manager`
- `rank_tracking_service`
- `recommendation_service`
- `geo` 路由和 GEO 相关逻辑
- 前端关键交互如果有测试框架可接入，也优先补最核心的路径

要做的事：
- 先补单元测试，再补集成测试。
- 针对重构前后的关键行为写回归用例。
- 保证每次拆分都能被验证。

验收标准：
- 重构过的模块有对应测试覆盖。
- 关键路径变更不会“改完才发现坏了”。

## 推荐的实际落地顺序
如果你要我“逐个完成”，我建议按这个顺序执行：
1. 前端主题系统收敛
2. 前端大组件拆分
3. 前端交互规范统一
4. 后端数据库访问层统一
5. 后端采集/配置等重服务拆分
6. ORM 模型集中化
7. 补测试闭环

## 这套顺序的原因
- 前三项先解决用户能直接看到的 UI 问题，改动反馈最直观。
- 后三项解决长期维护和架构问题，适合在前端视觉债收拢后推进。
- 每一步都可以独立验证，不需要一次性改太多地方。

如果你批准这份计划，我下一步就按第 1 项开始执行，并在每个任务完成后继续推进下一项。