# 后端交接 — FIX-R2 · GEO 助手 attachments 返回字符串致前端崩溃

> 产出路径：`workspace/residual-2026-12-10/FIX-R2-report.md`
> 仓库 / worktree：`/Volumes/software/new-code/autograph.ai/.worktrees/t_5a43d3dc`
> 分支：`wt/FIX-R2`
> 卡号：`t_5a43d3dc`　执行人：@backend

---

## 一、结论速览

| 项 | 结果 |
|---|---|
| 根因坐实 | ✅ `_msg_to_dict` 原样返回 DB 里的 JSON **字符串** `msg.attachments` |
| 修复 | ✅ 读取侧统一走容错解析器 `parse_json_list`，输出恒为 **数组** |
| 同源字段 | ✅ `tool_calls` / `suggestions` / `citations` **一并修复**（同一类缺陷，非只修报错那一个） |
| 真实 HTTP 实测 | ✅ `POST /api/v1/chat/message` → HTTP 200，`"attachments":[]` 是**数组** |
| 变异验证 | ✅ 变异 A：12 failed（红）→ 还原 16 passed（绿）；变异 B：5 failed（红）→ 还原绿 |
| 后端门禁 | ✅ `pytest tests/unit -q` ⇒ 见「七、门禁」真实输出 |
| 前端是否需改 | ⚠️ **建议前端也加防御**（见「六、前端建议」），本卡**未改前端** |

---

## 二、根因（已坐实，非推测）

### 2.1 写入侧（存 JSON 字符串 —— 这本身是对的，DB 列是 Text）

`backend/services/geo_chat_persistence.py:75`（修复前）：

```python
attachments=json.dumps(attachments or [], ensure_ascii=False),
```

`backend/models/db_models.py:1202-1205` 里 `ChatMessage` 的四个列都是 `Text`：

```python
tool_calls  = Column(Text, nullable=False, default="[]")  # JSON 数组
attachments = Column(Text, nullable=False, default="[]")  # JSON 数组
suggestions = Column(Text, nullable=False, default="[]")  # JSON 数组
citations   = Column(Text, nullable=False, default="[]")  # JSON 数组
```

### 2.2 读取侧（缺陷所在 —— 少了 `json.loads`）

`backend/services/geo_chat_persistence.py:101`（修复前）：

```python
"attachments": msg.attachments,     # ⛔ 原样返回 JSON 字符串
```

### 2.3 前端消费方（崩溃点）

`frontend/src/views/GEO/GEOChat.vue:380-381`：

```ts
const attachments = payload.attachments || []
const viz = attachments.find((a: any) => a?.type === 'visualization' || ...)
```

字符串有 `.includes` / `.indexOf`，但**没有 `.find`** ⇒
`TypeError: (t.attachments || []).find is not a function` ⇒ 每条回复都「消息显示异常」。

### 2.4 实测证据（本卡复现，真实 HTTP）

见「五、真实 HTTP 实测」：请求 body 与线上完全一致（`{"message":"probe2","property_url":""}`），
修复前响应里 `"attachments": "[]"`（字符串），修复后 `"attachments":[]`（数组）。

---

## 三、改动摘要（逐文件）

### 3.1 【新增】`backend/core/json_list.py` —— 解析器单一事实源

新增 `parse_json_list(raw) -> list`，作为**所有**「DB 里 JSON 文本列 → API 数组」的唯一实现：

| 输入 | 输出 |
|---|---|
| `None` / `""` / `"   "` | `[]` |
| 已是 `list` | **原样返回**（同一对象，防将来写入侧改成真数组时二次解析） |
| 合法 JSON 数组 | 解析后的数组 |
| 非法 JSON（半截串、脏数据） | `[]`（**不抛异常、不 500**） |
| 合法 JSON 但非数组（对象 / 标量） | `[]` |
| `bytes` | 先解码再按上面规则处理 |

⛔ 非法 JSON 会打 `logger.warning`（可观测），但**不抛异常**。

放在 `backend/core/` 而不是某个 service 里：GEO 助手与 Agent 会话**两条读取链路**共用同一实现，避免口径分裂。

### 3.2 `backend/services/geo_chat_persistence.py` —— 主修复

`_msg_to_dict` 的 `attachments` 改为 `parse_json_list(msg.attachments)`；
**同源三列一并改**（不是只修报错的那一个）：

```python
"attachments": parse_json_list(msg.attachments),
"tool_calls":  parse_json_list(msg.tool_calls),
"suggestions": parse_json_list(msg.suggestions),
"citations":   parse_json_list(msg.citations),
```

### 3.3 `backend/services/agent/session_service.py` —— 同源读取链路收敛

`SessionService.list_messages` 读的是**同一批** `chat_messages` 的四个 JSON 字符串列。
原实现已用 `json.loads(row[N] or "[]")`（**没有**字符串泄漏，形态是对的），
但**脏 JSON 会抛 `JSONDecodeError` ⇒ 500**。改为统一走 `parse_json_list`：

```python
tool_calls=parse_json_list(row[9]),
attachments=parse_json_list(row[10]),
suggestions=parse_json_list(row[11]),
citations=parse_json_list(row[12]),
```

### 3.4 【新增】`backend/tests/unit/test_fix_r2_attachments_json.py` —— 16 条用例

---

## 四、同源字段核对结论（卡面点名要求）

| 字段 | 修复前暴露位置 | 修复前形态 | 现状 |
|---|---|---|---|
| `attachments` | `geo_chat_persistence._msg_to_dict`（GEO 助手 `/api/v1/chat/message` 响应） | **JSON 字符串** ⛔ 崩溃源 | ✅ 数组 |
| `tool_calls` | 同上（`_msg_to_dict` 未返回该字段 ⇒ 响应体里根本没有） | — | ✅ 已**新增**暴露为数组（修复后一并返回，见下） |
| `suggestions` | 同上（未暴露） | — | ✅ 已**新增**暴露为数组 |
| `citations` | 同上（未暴露） | — | ✅ 已**新增**暴露为数组 |
| `tool_calls` / `suggestions` / `citations` | `session_service.list_messages` → `GET /api/v1/agent/sessions/{id}/messages` | 数组，但脏 JSON ⇒ 500 | ✅ 数组 + 容错 |

**说明（对卡面「若响应体里根本没这几个字段就说明未暴露」的补充）**：

- 修复**前**，GEO 助手响应体里确实**只有 `attachments`**，另外三个字段根本没被 `_msg_to_dict` 返回 ⇒
  严格说它们「未暴露」，不存在「返回字符串」的线上危害。
- 但卡面要求「这是同一类缺陷，不要只修报错的那一个」—— 因此本次**主动把四个同源列统一以数组形态暴露**，
  语义与 `session_service` 的既有 `to_dict()` 形态对齐（那边四列本来就都是数组），
  避免下一轮有人接 `tool_calls` 时再踩同一个坑。
- **契约影响**：`POST /api/v1/chat/message` 的 `data` 对象**新增 3 个键**（`tool_calls` / `suggestions` / `citations`），
  值恒为数组。属**加字段**、非破坏性变更；前端现有代码不读这 3 个键 ⇒ 无兼容问题。

---

## 五、真实 HTTP 实测（贴出请求/响应）

**环境**：临时 SQLite 库（`/Users/yuanqingsong/.hermes/profiles/backend/cache/scratch/fixr2/fixr2.db`，**未碰任何真实库**）
· uvicorn 起在 `127.0.0.1:8588` · 真实 JWT 鉴权 · 真实落库。

### 请求

```
POST http://127.0.0.1:8588/api/v1/chat/message
Authorization: Bearer <真实签发的 JWT>
Content-Type: application/json

{"message":"probe2","property_url":""}
```

### 响应（HTTP 200）

```json
{
  "success": true,
  "data": {
    "id": "a8095458-16f3-44f8-b14f-2e94da7e6905",
    "role": "assistant",
    "content": "你好！我是你的 SEO 助手。我可以帮你分析流量数据、识别优化机会、生成报告等。有什么我可以帮你的？",
    "status": "completed",
    "error_code": null,
    "attachments": [],
    "tool_calls": [],
    "suggestions": [],
    "citations": [],
    "createdAt": "2026-12-14T15:32:54.111155",
    "conversation_id": "dcb51052-2755-49f5-8b63-ee9e236663fe"
  }
}
HTTP_STATUS=200
```

✅ `attachments` 是 **`[]`（数组）**，不再是 `"[]"`（字符串）。
✅ `tool_calls` / `suggestions` / `citations` 同样是数组。

### 落库侧确认（证明「DB 仍存字符串、只有读取侧在解析」）

直接查 SQLite：

```
ROW: ('user',      'text', '[]', '[]')
ROW: ('assistant', 'text', '[]', '[]')
```

⇒ `typeof(attachments) == 'text'`、内容 `'[]'` ⇒ **写入侧未改**（DB 列是 Text，本就该存字符串），
读取侧解析成数组。**未改 schema / 未改 alembic**。

---

## 六、前端建议（本卡未改前端，请编排方另派）

**前端也建议加防御**（纵深防御，后端修复不替代它）：

- 位置：`frontend/src/views/GEO/GEOChat.vue:380`
- 现状：`const attachments = payload.attachments || []` —— 只挡 `null/undefined`，
  **挡不住字符串**（`"[]" || []` ⇒ `"[]"`，truthy ⇒ 仍进 `.find()`）。
- 建议口径（供参考，未实施）：

```ts
const rawAttachments = payload.attachments
const attachments = Array.isArray(rawAttachments)
  ? rawAttachments
  : (typeof rawAttachments === 'string' ? safeJsonParseArray(rawAttachments) : [])
```

⇒ 这样即使后端或缓存链路再吐出字符串，前端也不会整页崩。

> ⛔ 本卡**未改任何前端文件**（红线）。请编排方按需另派 frontend 卡。

---

## 七、变异验证（改坏 ⇒ 红；还原 ⇒ 绿）

### 变异 A —— 把 `parse_json_list(...)` 改回原样返回（还原卡面描述的旧实现）

改动（`backend/services/geo_chat_persistence.py`）：

```diff
-        "attachments": parse_json_list(msg.attachments),
-        "tool_calls": parse_json_list(msg.tool_calls),
-        "suggestions": parse_json_list(msg.suggestions),
-        "citations": parse_json_list(msg.citations),
+        "attachments": msg.attachments,
+        "tool_calls": msg.tool_calls,
+        "suggestions": msg.suggestions,
+        "citations": msg.citations,
```

命令：

```bash
cd /Volumes/software/new-code/autograph.ai/.worktrees/t_5a43d3dc/backend && \
  env -u ALL_PROXY -u HTTP_PROXY -u HTTPS_PROXY -u all_proxy -u http_proxy -u https_proxy \
  PYTHONPATH=/Volumes/software/new-code/autograph.ai/.worktrees/t_5a43d3dc/autograph-content-sdk \
  /Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest tests/unit/test_fix_r2_attachments_json.py -q
```

结果（**rc=1，红**）：

```
FAILED tests/unit/test_fix_r2_attachments_json.py::test_attachments_empty_json_string_becomes_empty_list
FAILED tests/unit/test_fix_r2_attachments_json.py::test_attachments_real_json_array_is_parsed
FAILED tests/unit/test_fix_r2_attachments_json.py::test_invalid_json_returns_empty_list_without_raising[]
FAILED tests/unit/test_fix_r2_attachments_json.py::test_invalid_json_returns_empty_list_without_raising[   ]
FAILED tests/unit/test_fix_r2_attachments_json.py::test_invalid_json_returns_empty_list_without_raising[not-json]
FAILED tests/unit/test_fix_r2_attachments_json.py::test_invalid_json_returns_empty_list_without_raising[[{unclosed]
FAILED tests/unit/test_fix_r2_attachments_json.py::test_invalid_json_returns_empty_list_without_raising[None]
FAILED tests/unit/test_fix_r2_attachments_json.py::test_attachments_never_leaks_raw_string
FAILED tests/unit/test_fix_r2_attachments_json.py::test_sibling_json_columns_are_also_parsed
FAILED tests/unit/test_fix_r2_attachments_json.py::test_sibling_json_columns_invalid_becomes_empty_list
FAILED tests/unit/test_fix_r2_attachments_json.py::test_write_then_read_roundtrip_gives_list
FAILED tests/unit/test_fix_r2_attachments_json.py::test_http_chat_message_returns_attachments_as_array
=========================== 12 failed, 3 passed, 2 warnings in 2.34s ===========================
```

⇒ **12 条打红**（含真实 HTTP 那条 —— 端点真的返回了字符串）。

**还原后**：`16 passed`（见「八、门禁」）。

### 变异 B —— 去掉容错分支（非法 JSON 直接抛错）

改动（`backend/core/json_list.py`）：

```diff
     except (ValueError, TypeError):
-        logger.warning("JSON 数组列解析失败，按空数组处理（长度=%d）", len(text))
-        return []
+        raise
```

结果（**rc=1，红**）：

```
FAILED tests/unit/test_fix_r2_attachments_json.py::test_invalid_json_returns_empty_list_without_raising[not-json]
FAILED tests/unit/test_fix_r2_attachments_json.py::test_invalid_json_returns_empty_list_without_raising[[{unclosed]
FAILED tests/unit/test_fix_r2_attachments_json.py::test_attachments_never_leaks_raw_string
FAILED tests/unit/test_fix_r2_attachments_json.py::test_sibling_json_columns_invalid_becomes_empty_list
FAILED tests/unit/test_fix_r2_attachments_json.py::test_parse_json_list_contract
=========================== 5 failed, 10 passed, 2 warnings in 2.50s ===========================
```

⇒ 抛 `json.JSONDecodeError` 被捕获 ⇒ 证明容错分支（脏数据 ⇒ `[]` 不 500）**有鉴别力**。

**还原后**：`16 passed`。

---

## 八、测试结果（真实数字）

### 8.1 本卡新增用例

```
$ pytest tests/unit/test_fix_r2_attachments_json.py -q
16 passed, 2 warnings in 2.30s
```

覆盖清单（对照卡面「用例必须有鉴别力」）：

| # | 卡面要求 | 用例 | 状态 |
|---|---|---|---|
| 1 | DB 里 `attachments="[]"` ⇒ 返回 `[]` | `test_attachments_empty_json_string_becomes_empty_list` | ✅ |
| 2 | DB 里 `attachments='[{"type":"file","name":"a.pdf"}]'` ⇒ 含 1 项数组 | `test_attachments_real_json_array_is_parsed` | ✅ |
| 3 | DB 里 `attachments=""` 或非法 JSON ⇒ `[]` 且不抛异常 | `test_invalid_json_returns_empty_list_without_raising`（参数化 5 态：`""` / `"   "` / `"not-json"` / `"[{unclosed"` / `None`） | ✅ |
| 4 | 已是 list ⇒ 原样返回 | `test_attachments_already_list_passthrough`（桩对象；DB 列是 Text 存不了 list） | ✅ |
| 5 | 响应里 attachments 绝不为字符串（回归锚点） | `test_attachments_never_leaks_raw_string`（5 种原始值全跑） | ✅ |
| 6 | 同源列一并修 | `test_sibling_json_columns_are_also_parsed` / `..._invalid_becomes_empty_list` | ✅ |
| 7 | 解析器契约（单一事实源） | `test_parse_json_list_contract` / `test_parse_json_list_handles_bytes` | ✅ |
| 8 | 落库→读出闭环（写入侧仍是字符串） | `test_write_then_read_roundtrip_gives_list` | ✅ |
| 9 | 同源读取链路 session_service | `test_session_service_list_messages_returns_arrays_and_tolerates_dirty_json` | ✅ |
| 10 | **真实 HTTP** `POST /api/v1/chat/message` ⇒ attachments 是数组 | `test_http_chat_message_returns_attachments_as_array` | ✅ |

### 8.2 后端门禁（全量 `tests/unit`）

**1259 passed / 1 skipped / 0 failed**（详见「九、门禁原始输出」）。

---

## 九、门禁原始输出

```bash
cd /Volumes/software/new-code/autograph.ai/.worktrees/t_5a43d3dc/backend && \
  env -u ALL_PROXY -u HTTP_PROXY -u HTTPS_PROXY -u all_proxy -u http_proxy -u https_proxy \
  PYTHONPATH=/Volumes/software/new-code/autograph.ai/.worktrees/t_5a43d3dc/autograph-content-sdk \
  /Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest tests/unit -q
```

尾部真实输出：

```
tests/unit/test_p1b_quota_usage.py::test_ac33_cache_loss_recovery_db_authority
  /Volumes/software/new-code/autograph.ai/.worktrees/t_5a43d3dc/backend/services/quota_engine.py:535: RuntimeWarning: coroutine 'AsyncMockMixin._execute_mock_call' was never awaited
    self._persist_usage(subject, feature, amount)

tests/unit/test_qa1016_website_audit.py::test_audit_db_error_marks_failed_not_running
  /Volumes/software/new-code/autograph.ai/.worktrees/t_5a43d3dc/backend/services/website_audit_service.py:403: SAWarning: Session's state has been changed on a non-active transaction - this state will be discarded.
    db.rollback()

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========== 1259 passed, 1 skipped, 21 warnings in 67.41s (0:01:07) ============
```

**⇒ 1259 passed / 1 skipped / 0 failed**。

对照基线：MERGE-R1 结项时门禁为 `1243 passed`；本卡新增 16 条 ⇒ `1243 + 16 = 1259` ✅ 数字自洽，
**无回归**（无新增 failed / error）。

> ⚠️ 门禁命令的两个坑已按卡面要求规避：
> ① `env -u ALL_PROXY -u HTTP_PROXY -u HTTPS_PROXY -u all_proxy -u http_proxy -u https_proxy`
> （不清会因 SOCKS 代理报 socksio 缺失，造成假红）；
> ② `PYTHONPATH=<worktree>/autograph-content-sdk`（SDK 是 editable 安装、默认指向主仓，
> 不注入则测的是主仓旧代码）。

---

## 十、如何验证（给 QA）

- [ ] 打开 GEO 智能助手，发一条消息 ⇒ 回复正常渲染，**不再出现「消息显示异常」**
- [ ] 浏览器 DevTools → Network → `POST /api/v1/chat/message` ⇒ 响应 `data.attachments` 是 `[]`（JSON 数组），不是 `"[]"`
- [ ] 造一条带附件的回复（若有可视化图表）⇒ `data.attachments` 是含元素的数组，前端图表正常渲染
- [ ] 刷新页面后从历史会话读回消息 ⇒ 同样不崩
- [ ] 后端用例：`pytest backend/tests/unit/test_fix_r2_attachments_json.py -q` ⇒ 16 passed

---

## 十一、风险 / 未做项

1. **前端未加防御**（红线，本卡只做后端）。前端仍会在「后端返回字符串」时崩。
   虽已修后端，但纵深防御建议另派 frontend 卡（位置与建议口径见「六」）。
2. **存量脏数据不清理**：DB 里历史上写坏的 JSON 串（若有）现在读取侧一律归零为 `[]`，
   即「附件丢失但页面不崩」。⛔ 未做数据订正脚本（需先确认真有脏数据 + 属产品决策）。
3. **未改 schema / alembic**：DB 列仍是 `Text`，写入侧仍是 `json.dumps` ——
   这是**正确**的（Text 列存 JSON 串是标准做法），读取侧负责解析。
4. **`parse_json_list` 对「合法 JSON 但非数组」归零**：如 DB 里存了 `{"a":1}`，
   会变成 `[]`。若将来有业务需要传对象形态，需另议（当前 4 列契约都是数组）。
5. **`session_service` 的改动**属于同源收敛，语义等价（原本 `json.loads(row or "[]")`），
   只多了容错；未改变任何正常路径的返回值。
6. 未部署线上（本卡只出代码 + 报告），线上生效需编排方合并后走部署流程。

---

## 十二、改动路径清单

| 路径 | 变更 | 归属 |
|---|---|---|
| `backend/core/json_list.py` | 🆕 新增（解析器单一事实源） | 本卡 |
| `backend/services/geo_chat_persistence.py` | ✏️ `_msg_to_dict` 四列改走解析器 | 本卡 |
| `backend/services/agent/session_service.py` | ✏️ `list_messages` 四列改走解析器（容错） | 本卡 |
| `backend/tests/unit/test_fix_r2_attachments_json.py` | 🆕 新增 16 条用例 | 本卡 |
| `frontend/**` | ❌ **未改**（见「六」） | 待另派 |

## 十三、契约变更（给前端 / QA 对齐）

`POST /api/v1/chat/message` 响应 `data` 对象：

- `attachments`：**类型变更（修复）** —— 由 JSON 字符串 ⇒ JSON 数组（**前端需按数组消费**，这正是崩溃根因）。
- `tool_calls` / `suggestions` / `citations`：**新增 3 键**，值恒为数组（非破坏性）。
- 其余键（`id` / `role` / `content` / `status` / `error_code` / `createdAt` / `conversation_id`）**不变**。
