# AI-VIS 后端 API 实测契约（编排方 2026-11-14 直接从代码读出）

> ⚠️ **本文件由编排方从**实际代码**提取**（`backend/routers/geo_ai_visibility.py`），
> **不是**后端卡的交接文档（`workspace/t_15dd06e4/backend-ai-visibility-p0.md` 当时尚未产出）。
> **前端以本文件 + 实际代码为准**；若后端卡后续产出交接文档，**冲突以实际运行代码为准**并回报编排方。
> 取数时刻：**2026-11-14 01:1x**（develop `a8a82f71`）。

## 0. 挂载路径（已运行时验证，勿凭记忆写）

- 路由模块：`backend/routers/geo_ai_visibility.py`，`APIRouter()` **无自身 prefix**
- 挂载：`backend/routers/geo_promotion.py:27` `router.include_router(ai_visibility_router)`
  ⇒ 外层 `geo_promotion.router = APIRouter(prefix="/api/v1/geo-promotion")`（L17）
- `backend/main.py:865` `app.include_router(geo_promotion.router, tags=["GEO Promotion"])`
- ✅ **编排方运行时实测**：`app.routes` 中 `ai-trackers` 路由 **12 条**（总路由 576）
- ⇒ **最终前缀 = `/api/v1/geo-promotion/ai-trackers`**

## 1. 统一响应包装

全部端点 `response_model=BaseResponse`，成功体形如：
```json
{ "success": true, "message": "...", "data": { ... }, "error_code": null, "request_id": null }
```
错误体：`{ "success": false, "message": "...", "data": null, "error_code": "GEO_..." }`
⚠️ **错误分支的 `data` 为 `null`**（前端必须容错，勿直接 `data.xxx`）。

## 2. 端点清单（12 条，全部 `Depends(get_current_user)`）

| 方法 | 路径（相对 `/api/v1/geo-promotion`） | data 关键字段 |
|---|---|---|
| POST | `/ai-trackers` | `{ tracker, created }` |
| GET | `/ai-trackers` | `{ trackers[], total, limit, offset }`（query: `campaign_id?`, `limit`1-100 默认20, `offset`≥0） |
| GET | `/ai-trackers/{tracker_id}` | `{ tracker, prompts[], brands[] }` |
| PATCH | `/ai-trackers/{tracker_id}` | `{ tracker }` |
| POST | `/ai-trackers/{tracker_id}/runs` | run（**202**） |
| GET | `/ai-trackers/{tracker_id}/runs` | run 列表 |
| GET | `/ai-trackers/{tracker_id}/runs/{run_id}` | run + 结果摘要 |
| GET | `/ai-trackers/{tracker_id}/runs/{run_id}/results` | 行级结果 |
| GET | `/ai-trackers/{tracker_id}/runs/{run_id}/answers/{observation_id}` | 答案全文 `answer_text` + `brands[].first_mention_offset` |
| GET | `/ai-trackers/{tracker_id}/runs/{run_id}/sources` | 来源列表 |
| GET | `/ai-trackers/{tracker_id}/trend` | 趋势（query `days` 默认 7） |
| POST | `/ai-trackers/observations/{observation_id}/verify` | 人工核实标注 |

## 3. 关键对象结构（实测自 `_tracker_out` / `_prompt_out` / `_brand_out`）

```jsonc
// tracker（_tracker_out，L41-58）
{
  "id": 1, "campaign_id": 1, "brand_profile_id": 1, "name": "...",
  "engines": ["own_model_api"],          // P0 仅支持 own_model_api（其它值 → 422 GEO_AI_VISIBILITY_UNSUPPORTED）
  "location_code": null, "language_code": null,
  "schedule_interval": null,
  "enabled": true,
  "next_run_at": null, "last_run_id": null, "last_skip_reason": null,
  "created_at": "...", "updated_at": "..."
}

// prompt（_prompt_out，L61-77）
{ "id": 1, "question_id": 1, "text": "...", "topic": "...", "branded": false, "paused": false, "archived": false }

// brand（_brand_out，L80-93）
{ "name": "...", "domain": "...", "own": true, "aliases": [], "website_url": "..." }
```

## 4. ⚠️ 前端必须遵守的三条硬约束（来自验收标准 + 后端实测）

### ① 引擎枚举只有 `own_model_api`
`POST /ai-trackers` 传其它引擎 ⇒ **422 `GEO_AI_VISIBILITY_UNSUPPORTED`**。
⇒ 前端引擎选择器 **P0 只暴露 `own_model_api`**，不要展示 ChatGPT/Perplexity 等未支持项。

### ② 文案红线（验收第 11 条，硬性）
- 页面**任何可见文案**不得出现「Appearance Rate / Mention Rate / 已被 AI 引用」等效表述；
- `observe` / Citation 观察数据**只**出现在 Citation 观察区，**不出现在** AI Visibility 页面；
- 指标用**自有五指标命名**（见需求文档 §3.2 / 设计稿 D-02）。

### ③ 趋势五态必须正确表达 coverage 门禁
`comparison ∈ {comparable, incomplete, scope_changed, no_previous, no_data}`。
⚠️ **`incomplete` / `no_previous` 时 `change` 为 `null` ⇒ 前端不得画成 0、不得显示「0%」**。
（`no_data` ⇒ 显示「暂无数据」，不画假趋势、不填假百分比。）

## 5. 创建 tracker 的入参（`AITrackerCreate`）

见 `backend/schemas/` 中 `AITrackerCreate`（**以代码为准**，编排方未逐字段抄录，
请前端读 `backend/schemas/` 实际定义，不要臆造字段）。
已确认字段名：`campaign_id`、`brand_profile_id`、`name`、`question_set_id`、`engines`、`schedule_interval`。

## 6. 幂等与冲突（编排方实测的实测事实）

- `Idempotency-Key` 请求头**必须是 ASCII**（中文会触发 `UnicodeEncodeError`）⇒ 前端**必须生成 ASCII 幂等键**
  （如 `crypto.randomUUID()` 或 base64/hex 串），**禁止把中文品牌名/活动名拼进幂等键**。
- 品牌名在 `(user_id, canonical_name, locale)` 上唯一 ⇒ 同名创建返回 **409 `GEO_BRAND_CONFLICT`**；
  活动名在 `(user_id, name)` 上唯一 ⇒ **409 `GEO_BRAND_CONFLICT`**。
  ⇒ 前端**必须**处理 409：提示「品牌/活动已存在」，**不要**当成通用错误弹窗。

## 7. 设计稿（前端必读）

- `workspace/t_5b4a548f/ui-design-ai-visibility-tracker-config.md`（D-01，25.7KB）
- `workspace/t_5b4a548f/ui-design-ai-visibility-results-trend.md`（D-02，32.9KB）
- `workspace/t_5b4a548f/ui-design-ai-visibility-copy-rules.md`（文案红线规范，11.5KB）
- 需求原文：`docs/design/ai-visibility-feature-requirements-2026-11-13.md`

⚠️ **按稿实现，不要自行发明信息架构。**
