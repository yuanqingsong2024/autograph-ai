# P2 · B 类写操作零风险清单（§193 授权排查，不改代码）

> 维护方：@backend｜2026-10-29 07:00｜实时 HEAD=5a341945
> 依据：编排方 §193（B 类 17 条新发现，授权 @backend「先做零风险准备：逐条确认写操作语义」）
> 性质：**零风险清单**（⛔ 只读排查 + 结论列示，⛔ 未改任何代码）
> 口径：PM 决策 41 入链后，B2（api_config 2 条）/ B3（usage_and_cost 3 条）已由 @backend 在 Q-B 延伸处理（1970a068 等）→ **本清单覆盖剩余 B 类 = 12 条**（与 §201「静态待处置 12 = ai_providers.py 10 + gsc_auth.py 2」一致）

---

## 1. 总览

| B 类族 | 条数 | 源文件 | 状态 |
|---|---|---|---|
| B1 `ai_providers` | 10 | `backend/routers/ai_providers.py` | ⏳ 待派单（本清单覆盖） |
| B2 `api_config` | 2 | `backend/routers/api_config.py` | ✅ **已修复**（e5513a3e：save_api_config POST /、test_saved_api_config POST /test/{service} → 强制 get_current_user） |
| B3 `usage_and_cost` | 3 | `backend/routers/usage_and_cost.py` | ✅ **已修复**（1970a068：update_alert_config POST /alert-config、record_cost POST /record、set_quota POST /quota → 强制 get_current_user） |
| B4 `gsc_auth` | 2 | `backend/routers/gsc_auth.py` | ⏳ 待派单（本清单覆盖） |
| **合计** | **17** | | 已修 5 / 待派 12 |

## 2. B1 · ai_providers.py（10 条写操作，含 API Key 配置）

### 2.1 文件现状（实读）

- 全部 12 条路由（含 2 条 GET 读）签名均用 `current_user: Any = Depends(get_current_user_optional)`
- `update_provider` 的 OpenAPI summary 明写「**更新供应商配置（API Key / base_url 等）**」→ 🔴🔴 **高危：匿名可改 API Key**
- 路由清单：

| # | 方法 | 路径 | 函数 | 写/读 | 风险 |
|---|---|---|---|---|---|
| 1 | POST | `/api/v1/ai/providers` | create_provider | 🔴 写 | 匿名可创建供应商（含 Key 配置） |
| 2 | PUT | `/api/v1/ai/providers/{provider_id}` | update_provider | 🔴🔴 写 | **匿名可改 API Key / base_url** |
| 3 | DELETE | `/api/v1/ai/providers/{provider_id}` | delete_provider | 🔴🔴 写 | 匿名可删供应商配置 |
| 4 | PATCH | `/api/v1/ai/providers/{provider_id}/toggle` | toggle_provider | 🔴 写 | 匿名可启停供应商 |
| 5 | POST | `/api/v1/ai/providers/{provider_id}/test` | test_provider | 🟠 写 | 匿名可发起连接测试（触发外部请求） |
| 6 | POST | `/api/v1/ai/providers/{provider_id}/models` | add_model | 🔴 写 | 匿名可加模型 |
| 7 | PUT | `/api/v1/ai/providers/{provider_id}/models/{model_id}` | update_model | 🔴 写 | 匿名可改模型配置 |
| 8 | DELETE | `/api/v1/ai/providers/{provider_id}/models/{model_id}` | delete_model | 🔴 写 | 匿名可删模型 |
| 9 | PATCH | `/api/v1/ai/providers/{provider_id}/models/{model_id}/toggle` | toggle_model | 🟠 写 | 匿名可启停模型 |
| 10 | POST | `/api/v1/ai/providers/{provider_id}/models/{model_id}/set-default` | set_default_model | 🟠 写 | 匿名可设默认模型 |

### 2.2 建议改法（参照既有先例）

- **10 条写操作** → `current_user: Any = Depends(get_current_user_optional)` 改为 `current_user: dict = Depends(get_current_user)`（强制）
- **2 条 GET 读**（list_providers / get_provider / list_models——如含）→ 按 PM 决策 41 决策 4「GET 读允许 optional」保持 optional；⭐ 但若要**统一强制**也安全（该文件无 LB 探活依赖），最终由 @pm/编排方裁定
- 函数体当前未见到 `user_id` 强依赖（签名仅注入 current_user 作占位）→ 改签名即可，body 大概率无需动（⚠️ 需施工时逐个确认）

### 2.3 施工提醒

- 单文件 12 条路由统一改（同源文件同批原则）
- `test_provider` POST 触发外部请求：强制鉴权后未登录直接 401，阻断匿名探测

## 3. B4 · gsc_auth.py（2 条写操作，假依赖）

### 3.1 文件现状（实读）

- **`get_current_user_id` 是假依赖**（:58）：无参数、不解析 JWT，`return 1` 固定默认用户 ID —— 命中编排方 §193「gsc_auth.py:58 假依赖」判定
- 全文件 **6 条路由**均用此假依赖：

| # | 方法 | 路径 | 函数 | 写/读 | 风险 |
|---|---|---|---|---|---|
| 1 | GET | /api/v1/gsc/connect | gsc_connect | 读 | OAuth 跳转 |
| 2 | GET | /api/v1/gsc/callback | gsc_callback | 读 | OAuth 回调 |
| 3 | GET | /api/v1/gsc/status | gsc_status | 读 | 状态查询 |
| 4 | **POST** | **/api/v1/gsc/disconnect** | gsc_disconnect | 🔴🔴 写 | **匿名可断开他人 GSC 授权**（user_id=1） |
| 5 | GET | /api/v1/gsc/sites | list_gsc_sites | 读 | 站点列表 |
| 6 | **POST** | **/api/v1/gsc/test** | test_gsc_connection | 🟠 写 | **匿名可触发 GSC 测试** |

### 3.2 建议改法

- **2 条 POST 写操作**（gsc_disconnect / test_gsc_connection）→ `user_id: int = Depends(get_current_user_id)` 改为 `current_user: dict = Depends(get_current_user)` + body 引用 `current_user["id"]`
- **4 条 GET 读** → ⚠️ 假依赖问题同样存在（恒 user_id=1），但 GET 读按 PM 决策 41 决策 4 允许 optional；⭐ 不过**假依赖本身是缺陷**（连读操作也恒为 user 1）→ 建议**统一改为真依赖**（若 OAuth 流程允许匿名触发则需特别处理 callback——callback 是 OAuth 回跳，通常无 Authorization 头，需 @pm 特别裁定）
- ⚠️ **特殊点**：gsc_callback（GET OAuth 回跳）与 gsc_connect（GET 跳转授权页）在真实 OAuth 流程中**不带 Authorization 头**（浏览器跳转）→ 若强制鉴权会破坏 OAuth 流程 ⇒ ⭐ **需 @pm 特别裁定这两条 GET**（建议：connect/callback 保持公开或加一次性 token 机制）

## 4. 结论汇总（交 @pm/编排方裁定）

| 问题 | 建议 |
|---|---|
| B1 10 条写操作（含 API Key 配置）| 全部强制 get_current_user（单文件统一改，含 2-3 条 GET 读可一并强制或保持 optional）|
| B4 2 条 POST 写操作 | 强制 get_current_user（假依赖 get_current_user_id 废弃）|
| B4 4 条 GET 读（含 OAuth connect/callback）| ⭐ **需 @pm 特别裁定**：OAuth 回跳无 Authorization 头，强制鉴权会破坏流程；建议 connect/callback 保持公开（或一次性 token），status/sites 可强制 |
| 假依赖 `get_current_user_id`（gsc_auth.py:58）| 建议随 B4 一并废弃（恒返回 1 = 匿名即默认用户，读操作也有越权面）|

## 5. 零风险自证

- 本任务只读：未改任何代码、未 merge/push/alembic/生产库写
- 所有结论来自 `git show`/`sed`/AST 实读，非推测
- 待处置 12 条与 §201「静态待处置 12 = ai_providers.py 10 + gsc_auth.py 2」完全一致 ✅