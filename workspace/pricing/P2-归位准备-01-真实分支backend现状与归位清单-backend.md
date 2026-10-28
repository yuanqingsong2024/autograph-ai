# P2 归位准备-01 · 真实运行分支 backend 现状核验与归位清单

> 维护方：@backend｜2026-10-29 01:10｜实时 HEAD=d621bbb5（§135 已落盘）
> 性质：**只读核验**（不改任何文件；两份冲突文件合并预案见 `P2-归位准备-02-冲突文件合并预案-backend.md`；批次 2 方案见 `P2-归位准备-03-批次2零鉴权改造方案-backend.md`）
> 依据：指挥官 §135（`d621bbb5`）第 ⑤ 项「只读准备：核实真实运行分支 backend/ 现状，出『归位后真实分支将获得什么』清单」

---

## 1. 核验方法

全部只读命令（未修改任何文件、未 checkout、未 merge）：
- `git show research/openseo-mcp-2026-10-25:backend/models/db_models.py` → SavedKeyword 模型
- `git ls-tree research/openseo-mcp-2026-10-25 --name-only backend/alembic/versions/` → 迁移文件
- `git ls-tree research/openseo-mcp-2026-10-25 --name-only backend/services/ backend/core/ backend/middleware/` → 服务/核心/中间件
- `git show research/openseo-mcp-2026-10-25:backend/services/quota_engine.py` / `:backend/main.py` / `:backend/middleware/quota_middleware.py` / `:backend/routers/keyword_research.py` → 关键文件实况
- 对照：当前工作仓 HEAD（d621bbb5）

---

## 2. 真实分支（research/openseo-mcp-2026-10-25）backend 现状

### 2.1 模型层：P1a/P1b 列全缺

| 模型 | 真实分支 | 工作仓 | 差异 |
|---|---|---|---|
| `SavedKeyword`（db_models.py:338-351） | **无 `organization_id`** | :348 有 `organization_id = Column(Integer, nullable=True, index=True)` | P1b §3.2（决策 18）列缺失 |
| `GeneratedContent` / `CollectedData` / `PublishRecord` | **无 `organization_id`（实跑确认）**：真实分支 db_models.py 中 CollectedData 类 :97、GeneratedContent 类 :118、PublishRecord 类 :196，均无该列；:46/:866/:1148 的 organization_id 属于 Organization 及其他模型（§139 补正一，指挥官实跑 + 本清单核对一致） | 有（P1a/P1b 决策 18 组织级 ownership） | P1a 组织归属缺失 |
| `QuotaUsage` | **无此类** | 有（P1b quota_usage DB 权威表） | 无 DB 持久化配额表 |

### 2.2 迁移层：P1a/P1b 迁移零存在

| 项 | 真实分支 | 工作仓 |
|---|---|---|
| `backend/alembic/versions/` 文件数 | **34** | 39 |
| `p1a_org_ownership` / `p1a_publish_batch_id` / `p1a_publish_org_id` | **0** | 有 |
| `p1b_quota_usage_v1` / `p1b_saved_keywords_org_v1` | **0** | 有 |

**结论**：与指挥官 §135 更正 2 一致 —— **P1a/P1b 整段缺失**（非仅迁移文件缺）。

### 2.3 服务层：P1a/P1b 关键服务全部缺失，仅存旧版半成品

| 文件 | 真实分支 | 工作仓 | 说明 |
|---|---|---|---|
| `services/quota_engine.py` | ⚠️ **有（旧版 478 行）** | 新版 940 行 | 旧版 = Redis/memory 双后端（`:6-8` REDIS_ENABLE）；**无 quota_usage DB 持久化、无 consume_or_raise 契约结构、无 reset_quota_engine_for_tests**。`run_quota_self_check` 存在（main.py:646 可 import） |
| `services/resource_quota.py` | **0** | 有（625 行契约版） | P1a 资源总量型契约缺失 |
| `services/resource_quota_service.py` | **0** | 有（69 行兼容层） | 缺失 |
| `services/pricing_service.py` | **0**（真实分支连 `pricing.json` 都没有，仅前端有 Billing/Pricing.vue） | 有，实际路径 `backend/services/billing/pricing_service.py`（§139 实跑确认） | P0 定价统一缺失（详见 §3.1 整套语义，非单文件） |
| `services/org_context.py` | ⚠️ **有（旧版）** | 新版 | 真实分支的 org_context 无 `get_user_org_by_db` 组织归属唯一入口（P1b 决策判定）；main 引用行为待核 |
| `services/schema_bootstrap.py` | **0** | 有 | 历史库自愈缺失 |
| `core/quota_reset_guard.py` | **0** | 有 | 守卫缺失 |
| `middleware/quota_middleware.py` | ⚠️ **有（旧版 239 行）** | 新版 261 行 | 旧版 = F6/QA-1016 早期形态（`require_quota` 依赖工厂已在），但无 `resolve_quota_subject` 503 兜底 / `except HTTPException: raise` / 429/422 契约细节 |

### 2.4 core 层

| 项 | 真实分支 | 工作仓 |
|---|---|---|
| `core/` 文件数 | 16 | 更多 |
| `core/contract_handlers.py` | **0** | 有（§59 落点） |
| `core/schema_bootstrap.py` | **0** | 有 |
| `core/quota_reset_guard.py` | **0** | 有 |
| `core/exceptions.py` | 有（旧版） | 新版（含 `PlanLimitExceededError` 等 P1 契约异常） |

### 2.5 main.py：引用旧 quota_engine，能启动但无 P1a/P1b 装配

- 真实分支 main.py `sed 640-655`：
  ```python
  from backend.services.quota_engine import run_quota_self_check   # 存在（旧版）
  run_quota_self_check()
  # ... 路由注册
  API_PREFIX = "/api/v1"
  ```
- **无** P1 的 `require_quota` 全局装配 / 契约 handler 注册 / 503 兜底 / lifespan 里 quota_usage 重建。
- **能启动**（旧 quota_engine 自检存在），但启动后 quota 语义是 Redis/memory 双后端、**无 DB 权威**。

---

## 3. 归位后真实分支将获得什么（工作仓 → 真实分支的增量清单）

归位 = 把工作仓（feat/saas-pricing-p0）的 P0/P1a/P1b/P2 成果合并到真实分支（research/openseo-mcp-2026-10-25）。真实分支将获得：

### 3.1 P0 定价统一（不是只新增 service 文件）

归位后必须整体获得「**4 档硬编码 → `pricing.json` 唯一事实源 + fail-fast + 异常不泄露**」语义：

- **真实分支现状**：`backend/routers/billing.py:161-172` 的 `/plans` 直接硬编码 free/pro/agency/enterprise 四档价格与 features；真实分支仓库根也**没有 `pricing.json`**。
- **工作仓归位后形态**：`pricing.json` 为唯一事实源；`backend/services/billing/pricing_service.py` 负责读取/解析；`/plans` 通过 `get_pricing_service().get_plans()` 返回，不保留旧硬编码。
- **fail-fast**：`pricing.json` 缺失或解析失败时，main.py lifespan 启动失败，不静默回退旧价格。
- **异常安全**：`/plans` 对业务 `HTTPException` 原样传播；其他异常记录服务端日志并返回通用 500（「服务暂时不可用」），不向客户端泄露内部路径、SQL、密钥或堆栈。
- **部署核对（必须单独验收）**：Railway 部署产物必须包含仓库根 `pricing.json`；因 `railway.json` 的 `releaseCommand = "cd backend && alembic upgrade head"` 后会启动服务，pricing.json 缺失会触发 lifespan fail-fast，导致部署失败。归位/部署前必须检查构建上下文、打包忽略规则和运行目录均能读取 `/app/pricing.json`（不得把 pricing.json 仅留在本地工作仓）。

归位清单：
1. 合并 `pricing.json`（根目录唯一事实源）与 `backend/services/billing/pricing_service.py`（实际路径在 `services/billing/`，不是 services 根目录）。
2. 合并 billing `/plans` 路由改造和 main.py lifespan fail-fast。
3. 部署前只读检查 Railway 产物是否含 `pricing.json`；未确认前不得 push 部署分支。

### 3.2 P1a 发布额度拦截（组织级）
- `services/resource_quota_service.py` + `services/resource_quota.py`（625 行契约版）
- 3 个迁移：`p1a_org_ownership` / `p1a_publish_batch_id` / `p1a_publish_org_id`
- GeneratedContent/CollectedData/PublishRecord 的 `organization_id` 列
- 发布计数口径（COUNT DISTINCT）+ 批次号并发取号

### 3.3 P1b 频次额度持久化 + 契约
- `services/quota_engine.py` 新版 940 行（quota_usage DB 权威 + consume_or_raise + reset_quota_engine_for_tests 守卫）
- `core/quota_reset_guard.py`（check_reset_safety 纯函数，PG/SQLite 守卫）
- `core/contract_handlers.py`（AppException 单一注册 + RFC7807）
- `core/schema_bootstrap.py`（saved_keywords.organization_id 历史库自愈）
- 迁移：`p1b_quota_usage_v1` + `p1b_saved_keywords_org_v1`
- `org_context.get_user_org_by_db` 组织归属唯一入口

### 3.4 P2 双导入根治
- `core.*` / `services.*` → `backend.*` 单源（44+90 处收敛，生产裸 from core./services. = 0）
- alembic/env.py + migrations 006/010 的 sys.path 仓库根注入

### 3.5 影响面 / 风险

| 项 | 风险 | 说明 |
|---|---|---|
| **schema 漂移** | 🔴 高 | 归位合并后：模型有 organization_id / QuotaUsage，但真实分支生产库没建列/表 → **必须先跑迁移**（railway releaseCommand 已自动 `alembic upgrade head`）→ **必须等 Daniel 提供 DATABASE_URL + 只读核验完成后再 merge/push**（§135 新红线③） |
| **旧 quota_engine 替换** | 🟡 中 | 真实分支旧 quota_engine.py（478 行）被工作仓新版（940 行）覆盖；**合并时可能冲突或静默覆盖** —— 预案见 02 文档 |
| **main.py 装配** | 🟡 中 | 真实分支 main.py 的 `run_quota_self_check` 会被工作仓新版 main 替代（工作仓 main 已含 P1 装配）。归位后旧 main 丢弃即可 |
| **2 个关键词域冲突文件** | 🟡 中 | `keyword_research.py` + `keyword_research_service.py` —— 10 个 OpenSEO 提交的工作 → 手工合并预案见 02 文档 |

---

## 4. 与 §135 口径对照

| §135 表述 | 本清单核验 | 一致 |
|---|---|---|
| 真实分支领先仅 10 提交，OpenSEO 关键词/引用域 | 未重跑 merge-base（沿用 §135 `e5676292`）；核验了 2 冲突文件确为关键词域 | ✅ |
| 冲突仅 2 文件 | `git diff research/openseo-mcp-2026-10-25 HEAD --stat -- backend/routers/keyword_research.py backend/services/keyword_research_service.py` 确认 2 文件有差异（127+/386-） | ✅（merge 冲突预判沿用 `git merge-tree` §135） |
| 真实分支模型无 organization_id | `git show research/openseo-mcp-2026-10-25:backend/models/db_models.py` SavedKeyword :338-351 无 | ✅ |
| 真实分支迁移无 P1 文件 | `git ls-tree ... backend/alembic/versions/` = 34 个，无 p1a/p1b | ✅ |

**补充发现**（§135 未列）：真实分支**存在旧版半成品配额链路**（quota_engine 478 行 + quota_middleware 239 行 + org_context 旧版）——不是「配额代码缺失」而是「配额代码是 P1b 前形态」。归位时**必须是新版覆盖旧版**，不能两版并存（否则双实现分叉）。

---

## 5. 待办 / 等待项

1. ⏳ **P0**：等 Daniel 提供生产 DATABASE_URL（拿到后只读核验：quota_usage/saved_keywords.organization_id/alembic_version）
2. ⏳ **P0**：等 @pm 对分支归位方案的最终裁定（§135 已摆事实，待拍板：甲/乙/丙-迁 + 2 冲突文件合并）
3. ⏳ 批次 2 零鉴权批 1（5 文件加鉴权 + 仓级统一导入前缀）—— 方案见 03 文档，等 P0 定后落代码

**⛔ 我遵守**：不 merge 到 research/openseo-mcp-2026-10-25、不 push 任何部署分支、不自行连生产库、不跑 alembic upgrade。