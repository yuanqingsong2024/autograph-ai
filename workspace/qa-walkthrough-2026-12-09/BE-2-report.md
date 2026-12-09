# 后端交接 - BE-2 · 错误响应序列化与「数据验证失败」根因

任务：t_eda60100 ｜ 分支 `wt/be-2`（基线 `develop` @ `ad84e227`）｜ 走查报告 2026-12-09

---

## 一、改动摘要

消灭全站 `[object Object]` 与裸 500 的**后端侧**：

1. **统一 422 校验响应**（`backend/main.py`）：新增 `request_validation_error_handler`，拦截 FastAPI 默认 `RequestValidationError`。原先默认返回 `{"detail":[{...},{...}]}`（dict 列表），前端 `error-handler.ts:477` 的 `data?.detail || data?.message` 拿到 list/dict 后 `String()` → `[object Object],[object Object]`。现改为 `message="数据验证失败：<字段> <原因>；..."`（可读中文），并加辅助函数 `_serialize_error_detail` 把任意 dict/list detail 递归展开成 `k=v; k2=v2` 文字。
2. **HTTPException handler 兼容两类 detail**（`backend/main.py` `http_exception_handler`）：
   - **结构化 detail**（`detail={"error_code","message"}`，如 `citation_tracker`）→ **原样保留**，供前端按 `error_code` 分支处理；其 `message` 本就是可读中文。
   - **非结构化 dict/list detail** → 序列化成可读文字，不再回传对象。
   - 顶层 `message` **任何分支都保证可读中文**（前端主渲染字段）。
3. **C-S1 check-brand 真实实现**（`backend/routers/geo_dashboard.py`）：原是 `raise HTTPException(501, detail={dict})` 的空桩（前端 501 不在状态码表 → 落「业务处理失败」，dict → `[object Object]`）。改为真实调用 `GEOAISearchAdapter` 执行一次品牌可见度查询；**入参保持 query 参数**（前端 `geoDashboard.checkBrand` 用 `params` + `body=null`）；失败抛可读文字；空品牌返回可读 400（C-G8）。
4. **A-S2 sample-only 契约对齐**（`backend/routers/geo_workflow.py`）：原把 `queries/brand_name` 声明成裸 query 参数，而前端 `geoWorkflow.sampleOnly` 发 JSON body → FastAPI 422 且 detail 是 dict 列表。改为显式 `SampleOnlyRequest` body 模型；并补空 queries / 空品牌名的可读 400 分支。
5. **C-S3 metrics 不再泄漏原始 SQL**（`backend/routers/geo_promotion_business.py` + `backend/schemas/geo_trusted.py`）：原 `except Exception: return error(409, str(exc), ...)` 把底层 SQLAlchemy 异常整串当文案（复现实测泄漏 `(sqlite3.OperationalError) no such table ... [SQL: SELECT ...]`）。改为：业务不兼容 `GEOComparisonIncompatible` → 409 可读；其余未预期异常 → 500 + 可读文案 `效果监测指标计算失败：采样数据暂不可用...`，原始异常只进日志。新增 `GEOErrorCode.INTERNAL_ERROR`。
6. **`seo_chatbot.py`**：修正 `SUGGEST_OPTIZATION` 拼写为 `SUGGEST_OPTIMIZATION`。

---

## 二、逐条走查编号结论

### A-S2 创作中心采样「必填项均已填仍报数据验证失败 [object Object]」
- **真实根因**：双层。① 前端发 JSON body、后端声明裸 query 参数 → 422；② 默认 422 的 `detail` 是 dict 列表 → 前端 `[object Object]`。**不是**「必填项误判」，而是参数位置不匹配。
- **修了**：body 模型对齐 + 422 统一可读。
- **验证方法**：`test_a_s2_sample_only_valid_body_ok`（正常填参 200）、`test_a_s2_validation_error_serialized_readable`（类型错 422，message 含「数据验证失败」，detail 非 dict）。
- **实测**：正常填参 → `200 {"success":true,"data":{"results":[...]}}`；类型错 → `422 {"message":"数据验证失败：queries 应为列表；brand_name 应为字符串"}`，无 `detail=[...]`。

### C-S1 /geo/monitor 检查引用「业务处理失败 [object Object]」
- **真实根因**：端点是 `501 + dict detail` 空桩，前端 501 未映射 → 「业务处理失败」，dict → `[object Object]`。
- **修了**：真实实现 + query 参数对齐 + 可读失败文案。
- **验证方法**：`test_c_s1_check_brand_query_params_accepted`（200 或 502 可读，绝不 422/501+dict）、`test_c_s1_check_brand_empty_brand_readable`（空品牌 400 可读）。
- **实测**：query 参数 → 200 成功或 502 `检查引用失败：...请确认已配置可用的 AI 模型`（本机未配 AI 模型）；空品牌 → 400 `请输入品牌名称后再检查引用`。

### C-S2 /geo/chat 发送「数据验证失败 [object Object]」
- **后端侧根因**：同 A-S2 ②——默认 422 detail 是 dict 列表。已由全局 handler 统一修掉。
- **前端侧根因（判定为前端缺陷，非本卡范围）**：`GEOChat.vue` 的 `@keydown.enter.ctrl="sendMessage"` 直接把 `KeyboardEvent` 传给 `sendMessage(text?)`，`message` 变成 event 对象 → 后端 422。**需前端修**（改成 `@keydown.enter.ctrl="sendMessage()"` 或 `() => sendMessage()`）。
- **验证方法**：`test_c_s2_chat_message_ok`（合法 body 200）、`test_c_s2_chat_validation_readable`（缺 message 422 可读中文）。
- **实测**：合法 body → `200 {"success":true,"data":{...}}`；缺字段 → `422 {"message":"数据验证失败：message 缺失"}`。

### C-S3 /geo/promotion 效果监测 500 + 指标全 0
- **真实根因**：metrics 端点 `except Exception: return error(409, str(exc))` 把底层 SQLAlchemy 异常整串当 `message` 回传（实测泄漏 `no such table ... [SQL: SELECT geo_sampling_runs...]`）。
- **修了**：区分业务不兼容（409 可读）与未预期异常（500 可读 + 日志）。
- **验证方法**：`test_c_s3_metrics_missing_run_no_sql_leak`（run 不存在 → 409「采样运行不存在」，无 SQL 片段）、`test_c_s3_metrics_unexpected_error_readable`（monkeypatch 抛 `RuntimeError` 含 SQL → 500 可读，不含 SQL）。
- **实测**：run 不存在 → `409 {"message":"采样运行不存在"}`；未预期异常 → `500 {"message":"效果监测指标计算失败：采样数据暂不可用，请稍后重试或联系管理员"}`。
- **说明**：复现脚本初次出现 `no such table` 是脚本未走 conftest 建表的假象；测试库经 `Base.metadata.create_all` 后表存在。指标「全 0」在无有效采样结果时是正确空态（前端已有 `measured=false`→「未测量」提示）。

---

## 三、涉及路径

- `backend/main.py` — `_serialize_error_detail` + `request_validation_error_handler` + `http_exception_handler`
- `backend/routers/geo_dashboard.py` — check-brand 真实实现
- `backend/routers/geo_workflow.py` — sample-only body 模型
- `backend/routers/geo_promotion_business.py` — metrics 异常分层
- `backend/schemas/geo_trusted.py` — 新增 `GEOErrorCode.INTERNAL_ERROR`
- `backend/services/seo_chatbot.py` — 枚举拼写
- `backend/tests/api/test_be2_error_contract.py` — 新增回归用例（13 条）

---

## 四、自动化用例的鉴别力（变异 → 打红 → 还原转绿）

| 变异内容 | 打红用例 | 还原 |
|---|---|---|
| C-S3 metrics 回退成 `return error(409, str(exc))` | `test_c_s3_metrics_unexpected_error_readable` | ✅ 转绿 |
| 注释掉 `@app.exception_handler(RequestValidationError)` | `test_a_s2_validation_error_serialized_readable`、`test_c_s2_chat_validation_readable` | ✅ 转绿 |
| sample-only 回退成裸 query 参数 | `test_a_s2_sample_only_valid_body_ok`、`..._empty_queries_...`、`..._empty_brand_...`（3 条） | ✅ 转绿 |
| handler 把结构化 detail 也扁平化（误伤契约） | citation `test_free_invalid_platform_returns_400_without_charge` 等 4 条 | ✅ 已加 `TestStructuredDetailContract` 2 条锁定 |

---

## 五、如何验证

```bash
cd /Volumes/software/new-code/autograph.ai/.worktrees/t_eda60100
export PATH="/Volumes/software/new-code/autograph.ai/backend/venv/bin:$PATH"
export PYTHONPATH=$PWD
# BE-2 用例
env -u VIRTUAL_ENV pytest backend/tests/api/test_be2_error_contract.py -q
# → 13 passed
# 全量 API 回归
env -u VIRTUAL_ENV pytest backend/tests/api -q
# → 240 passed, 3 skipped
```

- [x] 统一错误契约：顶层 `message` 全分支可读；非结构化 dict/list detail 序列化成文字；结构化 detail（`error_code`+可读 message）保留
- [x] A-S2 根因查明并修（参数位置不匹配 + 422 dict）；错误详情可读
- [x] C-S1 根因查明并修（501+dict 桩）；空品牌也给反馈
- [x] C-S2 后端侧根因修（422 dict）；前端 event 对象误传为前端缺陷，已在报告标注
- [x] C-S3 根因查明并修（`str(exc)` 泄漏 SQL）；不再静默 0
- [x] 新增后端用例断言响应体不出现 dict 型 details
- [x] pytest 通过；报告给出逐条实测输出

---

## 六、风险 / 未做项 / 待决策

- **C-S2 前端缺陷未修**（不在后端职责）：`GEOChat.vue` `@keydown.enter.ctrl="sendMessage"` 把 KeyboardEvent 当 message。前端修一行即可。后端 422 现已可读，但事件对象问题仍需前端配合。
- **走查 C-S3「切标签即 500」的前端触发链未逐帧确认**：前端 `MonitoringWorkspace.onMounted` 只调 `listMonitoringSchedules`（不调 metrics）；本次后端修的是 metrics 端点的 SQL 泄漏（确定缺陷）。若「切标签」还有第二个 500 源头，需前端联调确认具体请求。
- **结构化 detail 契约**：本卡保留 `detail={"error_code","message"}` 结构（citation_tracker 等在用）。若后续要求全站 detail 也必须是纯字符串，需一并改造这些路由 + 前端分支读取，属架构决策，未擅动。
- 未部署线上；未改 `deploy/docker/.env.test`；未动 CF 隧道；未删改任何「QA复验-」测试数据。
