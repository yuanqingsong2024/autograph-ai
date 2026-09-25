# Dashboard 首页数据接入架构评估

## 1. 结论

当前 Dashboard 首页的三个业务指标尚未完成真实数据接入，建议新增一个面向首页的聚合查询接口：

`GET /api/v1/dashboard/summary`

该接口一次返回待发布内容、本周关键词机会、GEO 平均分，并携带统一的时间范围、数据更新时间和数据可用性状态。前端刷新按钮触发该接口重新请求，禁止继续使用随机数或静态降级值伪造业务指标。

现有后端能力可以复用，但不建议前端直接并行拼接多个底层接口：

| 指标 | 可复用后端能力 | 当前是否可直接作为首页接口 |
|---|---|---|
| 待发布内容 | `generated_contents` 状态、`publish_records` 发布状态；统计路由 `/statistics/user`、发布路由 | 否，现有统计字段是 draftCount/已发布等旧口径，未提供首页“待发布”定义 |
| 本周关键词机会 | `GET /api/v1/keywords/quick-wins/analyze`、`/top-opportunities`，依赖 `property_url` 和 GSC 数据 | 否，要求前端提供 property_url，默认分析 90 天，不是本周聚合 |
| GEO 平均分 | `WebsiteAuditReport.geo_score_avg`、审计历史；GEO 分析/评分路由 | 否，没有按当前用户和首页时间口径返回平均分的稳定查询接口；部分 GEO Dashboard 数据仍是占位/演示数据 |

## 2. 当前实现核验

### 2.1 前端

Dashboard 页面：`frontend/src/views/Dashboard/index.vue`

三个统计卡目前固定显示 `—`，文案为“暂无待发布内容”“连接 GSC 或配置关键词数据”“完成一次 GEO 分析”，没有绑定统计状态，也没有首页刷新按钮。

旧数据层：

- `frontend/src/views/Dashboard/composables/useDashboardData.js`
- `frontend/src/services/dashboard-stats-service.js`

旧组合式函数会调用多个旧统计端点，但随后对 `pendingPublish` 使用 `Math.random()`；统计服务在数据全为 0 或请求失败时返回 fallback/mock 数据。因此该路径不能作为真实数据接入基础，应收敛为单一 Dashboard summary 查询。

### 2.2 后端

已存在但粒度不匹配的能力：

- `backend/routers/statistics.py`：`/getUserStats`、`/user`、`/overview`，字段包含 `draftCount`、已发布数量等，但没有本周关键词机会和 GEO 平均分。
- `backend/routers/keyword_quick_wins.py`：`/api/v1/keywords/quick-wins/analyze`、`/top-opportunities`，要求 `property_url`，默认窗口为 90 天。
- `backend/routers/website_audit.py`：审计历史能力，可读取网站审计报告。
- `backend/models/db_models.py`：`WebsiteAuditReport.geo_score_avg`、`AuditPage.geo_score` 已提供 GEO 分数存储字段。
- `backend/routers/geo_dashboard.py`、`geo_score.py`、`geo_audit.py`：提供 GEO 相关能力，但不构成首页稳定聚合查询；`geo_dashboard.py` 中存在演示/占位返回，不能作为首页真实指标源。

## 3. 指标口径

### 3.1 待发布内容

P1 建议定义为：当前用户拥有、尚未成功发布、且处于可发布队列中的内容数。

推荐实现口径：

- 统计 `generated_contents` 中当前用户的内容；
- 状态为 `draft` 或 `ready_to_publish` 的内容计入；
- 已存在成功发布记录的内容不重复计入；
- `pending` 发布记录是否计入由产品确认。若“待发布”指发布任务队列，优先统计 `publish_records.status = 'pending'`；若指内容工作队列，统计内容状态并在接口文档中固定为内容口径。

建议 P1 先采用“发布任务队列”口径，因为首页卡片文案和 `/workspace` 的发布动作更接近发布记录：

`pending_publish = COUNT(publish_records WHERE user_id = current_user AND status = 'pending')`

### 3.2 本周关键词机会

“本周”定义为当前用户时区下的自然周，周一 00:00:00 至下周一 00:00:00。接口参数使用 `timezone`，默认用户配置时区，缺省为 `Asia/Shanghai`。

“机会”复用 Quick-Win 检测逻辑，基于 GSC 快照筛选排名 4-20、具有展示量且未进入首页的关键词。由于现有 Quick-Win 默认使用 90 天窗口，新增聚合服务应显式传入本周时间范围；若 GSC 数据按天快照不足，返回 `available=false` 和原因，不得以随机或静态值填充。

### 3.3 GEO 平均分

P1 建议定义为当前用户最近有效审计报告的页面 GEO 分数平均值：

- 过滤当前用户的 `WebsiteAuditReport.status = 'completed'`；
- 使用 `geo_score_avg` 非空记录；
- 默认取最近一次完成的报告，避免不同网站、不同审计周期混合造成误导；
- 同时返回 `report_id`、`audit_time`、`analyzed_pages` 和数据状态。

若产品明确要求“所有项目平均分”，再扩展为当前用户全部有效报告的加权平均，权重为 `analyzed_pages`，不要在 P1 阶段同时支持多种隐式口径。

## 4. 新增接口方案

### 4.1 请求

`GET /api/v1/dashboard/summary`

查询参数：

| 参数 | 类型 | 默认值 | 说明 |
|---|---|---:|---|
| `timezone` | string | 用户配置或 `Asia/Shanghai` | 本周边界计算时区 |
| `week_start` | date | 当前自然周周一 | 可选，主要用于测试和回放 |
| `force_refresh` | boolean | false | 仅表示跳过应用层短缓存，不触发外部 GSC/GEO 重算 |

认证：沿用 `get_current_user`，所有数据按当前用户隔离。

### 4.2 返回结构

```json
{
  "success": true,
  "data": {
    "pending_publish": {
      "value": 3,
      "available": true,
      "source": "publish_records",
      "definition": "status=pending"
    },
    "keyword_opportunities": {
      "value": 12,
      "available": true,
      "source": "gsc_quick_wins",
      "window": {
        "timezone": "Asia/Shanghai",
        "start": "2026-09-21T00:00:00+08:00",
        "end": "2026-09-28T00:00:00+08:00"
      },
      "property": "https://example.com",
      "total_potential_clicks": 86
    },
    "geo_average_score": {
      "value": 78.5,
      "available": true,
      "unit": "score",
      "source": "website_audit_reports",
      "report_id": 42,
      "audit_time": "2026-09-23T10:20:00+08:00",
      "analyzed_pages": 18
    },
    "refreshed_at": "2026-09-24T10:00:00+08:00"
  }
}
```

无数据时返回 `value: null`、`available: false` 和 `reason`，例如 `gsc_not_configured`、`no_completed_audit`，HTTP 仍返回 200，避免首页因单个数据源缺失整体失败。

### 4.3 服务边界

新增 `DashboardSummaryService`，只负责聚合和口径编排，不重复实现 Quick-Win 或 GEO 评分算法：

- `PendingPublishQuery`：查询发布队列；
- `KeywordOpportunityQuery`：调用已有 QuickWinDetector，传入本周窗口；
- `GeoAverageScoreQuery`：查询最近有效 WebsiteAuditReport；
- `DashboardSummaryCache`：按 `user_id + timezone + week_start` 缓存短 TTL 结果。

底层单项接口可继续保留给 SEO/GEO 专用页面使用；首页只依赖聚合接口。

## 5. 刷新机制

1. Dashboard 首次挂载调用 `GET /api/v1/dashboard/summary`。
2. 刷新按钮调用同一查询函数，设置 `force_refresh=true`，显示 loading 状态并禁用重复点击。
3. 成功后原子替换三个指标和 `refreshed_at`，避免三个卡片处于不同时间点。
4. 单个数据源不可用时保留其他卡片，缺失卡片显示“暂无数据/需配置”，不显示 0，避免误导。
5. 建议前端 query cache TTL 为 60 秒；手动刷新只跳过该缓存，不触发 GSC 同步或重新 GEO 审计。
6. GSC 同步和 GEO 审计属于异步任务，完成后通过重新点击刷新或后续事件通知更新首页。

## 6. 前端改造范围

- `frontend/src/views/Dashboard/index.vue`
  - 引入 Dashboard summary composable；
  - 将三个 `—` 替换为真实字段；
  - 增加页面级刷新按钮及 loading/错误状态。
- 新增 `frontend/src/api/modules/dashboard.ts` 或在现有 API client 中增加 `getDashboardSummary`；
- 新增/重写 `useDashboardData`，移除随机 `pendingPublish`、静态 fallback 业务值和多接口拼接；
- 保留卡片跳转行为；点击“查看机会”和“查看分析”进入详情页。
- 类型定义固定 `value: number | null`、`available`、`reason`，避免把缺失值误渲染为 0。

## 7. 后端改造范围

- 新增 `backend/routers/dashboard.py`，注册 `/api/v1/dashboard`；
- 新增 `DashboardSummaryService` 及三个只读查询对象；
- 为 `publish_records(user_id, status)`、`website_audit_reports(user_id, status, completed_at)` 增加或确认复合索引；
- 扩展 QuickWinDetector 支持显式 `start_at/end_at`，不要在聚合层通过字符串或默认 90 天间接推导；
- 从用户配置或工作区配置获取 GSC `property_url`，没有配置时返回明确不可用原因；
- 使用统一 Pydantic response schema，并在测试中固定自然周边界和时区行为。

## 8. 不建议的方案

- 不建议首页直接并行请求 `/statistics/user`、`quick-wins/analyze`、GEO 页面接口：请求数多、时间口径不一致、错误处理复杂。
- 不建议复用 `DashboardStatsService` 当前 fallback 逻辑：它会在全零或失败时返回模拟数据，无法满足真实数据验收。
- 不建议刷新按钮触发完整 GSC 同步或 GEO 审计：这会造成高延迟、外部 API 成本和重复任务。刷新只重新读取已落库数据。

## 9. 验收标准

- 三个卡片均来自同一次 summary 响应，不再出现随机值、静态业务值或假数据；
- 当前用户无法读取其他用户的内容、发布记录、GSC 或审计数据；
- 本周边界覆盖周一、周日、跨月和跨年测试；
- 无 GSC 配置、无 GEO 报告时显示可解释的 unavailable 状态；
- 手动刷新可观察到新的 `refreshed_at`，且不会启动新的外部审计任务；
- 后端接口、服务层和前端 composable 均有单元测试，至少包含聚合部分失败场景。
