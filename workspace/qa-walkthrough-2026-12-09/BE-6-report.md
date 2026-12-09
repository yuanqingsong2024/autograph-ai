# BE-6 · 字段文案与数据补全（D-S3 / C-S8 / C-S9 后端侧）

- 任务：`t_5f03d8ae`，分支 `wt/be-6`
- 走查编号：D-S3（存储管理列）、C-S8（AI 平台配置）、C-S9（追踪器运行口径 + 引擎名）
- 测试基线：主仓 venv `backend/venv`，`env -u PYTHONPATH -u VIRTUAL_ENV`

---

## 一、真实根因（不是表面动作）

### D-S3 存储管理「文件列表」空列 + 裸数字
- 接口 `GET /api/v1/storage/files`（`backend/routers/storage.py`）直接把存储后端 `list_files()` 的原始字典透传给前端，字段是 `file_path` / `size`(裸字节) / `storage_type`(技术码 `local`)。
- 前端 `StorageConfig.vue` 文件列表三列绑定的是 `name` / `size` / `storage`：
  - `name` ← 后端无此键 → **文件名列空白**（根因）
  - `storage` ← 后端只有 `storage_type` 技术码 `local` → **存储列空白**（根因）
  - `size` ← 后端给的是裸字节 `1462` → **无单位裸数字**（根因）
- 「文件数 2 / 占用空间 0 MB」走的是另一接口 `GET /storage/stats`（`total_files`/`total_size_mb`，四舍五入到 MB 后 1462+1496 字节 = 0 MB），与文件列表**不同源**，所以难对应。
- 表面修法是「前端自己算文件名/单位」——但那样前端要重复实现格式化、且与汇总仍是两套数据。正确修法在**后端补齐字段 + 汇总同源**。

### C-S8 AI 平台配置卡片空白 + 下拉只有 3 个平台
- Monitor 卡片用的接口是 `GET /api/v1/geo/dashboard/platforms`（`backend/routers/geo_dashboard.py`），它**写死了 4 个平台**（豆包/文心一言/通义千问/Kimi-coming_soon），而全枚举接口 `GET /api/v1/geo/platforms`（`backend/routers/geo.py`，走查报告称 15 个）是另一份独立字典。两处**不同源** → 卡片与下拉口径不一致。
- 「卡片内容区完全空白」：接口返回结构正常，问题在**前端渲染绑定**（属 FE-6 卡），后端侧职责是**保证平台清单完整且与全枚举同源**。

### C-S9 头部「已完成 0/1」vs 正文「还没有运行记录」+ 引擎裸码 `own_model_api`
- 头部读 `tracker.last_run_id`（`GET /ai-trackers/{id}` 的 `tracker` 字段），正文「运行记录」区读 `recent_runs`（同接口的 `recent_runs` 列表）。后端 `_run_row()`（`backend/services/geo_ai_visibility_service.py`）**只返回 status/trigger/provider/model/expected/completed 等，未回传引擎字段**；前端引擎文案映射缺失时回退显示技术码 `own_model_api`。
- 「有 last_run_id 但 recent_runs 空」这类口径分裂，后端要保证**同一 run 在详情里既能查到、又带一致的引擎可读名**。技术码 `own_model_api` 无可读映射 → 前端只能裸显。

---

## 二、改动摘要（逐文件）

| 文件 | 改动 |
|---|---|
| `backend/services/storage/size_utils.py` | **新增**：`format_size()` 统一把字节格式化为 B/KB/MB/GB（唯一实现，负数/None/非数字兜底为 `0 B`） |
| `backend/routers/storage.py` | 文件列表 `/api/v1/storage/files`：新增 `_normalize_file_record()` 补 `name`(文件名)/`storage`(可读存储位置)/`size`(带单位)，保留 `file_path`/`size_bytes`/`storage_type` 兼容旧消费方；新增同源 `summary{file_count,total_size_bytes,total_size_human}`，**由同一组 normalized 记录算出**，与文件清单可对账 |
| `backend/services/storage/local_storage.py` | 健康统计补 `total_size_human`（与文件列表同一 `format_size`） |
| `backend/routers/file_storage.py` | 复用 `size_utils.format_size`（统一实现，避免第二份格式化） |
| `backend/routers/geo_dashboard.py` | `GET /api/v1/geo/dashboard/platforms` 改为**调用全枚举 `geo.list_platforms`**，轻量视图只取 id/name/provider/status/region；tier→status 映射（essential/recommended→active，extended→coming_soon）。平台清单不再缩水成 4 个 |
| `backend/schemas/geo_ai_visibility.py` | **新增唯一事实源** `AI_VISIBILITY_ENGINE_LABELS`（`own_model_api`→`自有模型 API`）+ `ai_visibility_engine_label()`（未知引擎兜底原值，不出现空文案） |
| `backend/services/geo_ai_visibility_service.py` | `_run_row()` 增加 `engine`(推断：观测行真实值 > 追踪器配置首个引擎 > 兜底) + `engine_label`(可读文案)；新增 `_tracker_engine()` 回退路径 |
| `backend/routers/geo_ai_visibility.py` | `GET /ai-trackers/{id}` 的 `recent_runs[]` 透传 `engine` + `engine_label` |
| `backend/tests/api/test_be6_field_copy_and_data.py` | **新增** 13 个用例（见第四节） |

---

## 三、走查编号逐条结论

### D-S3 ✅ 已修（后端侧）
- **修了什么**：文件列表补 `name`/`storage`/带单位 `size`，新增同源 `summary`。
- **验证方法**：`pytest backend/tests/api/test_be6_field_copy_and_data.py`（T-BE6-1 单位、T-BE6-2 字段+同源汇总）+ TestClient 真跑端点看响应。
- **实测结果（TestClient，脱敏）**：`GET /api/v1/storage/files`
  ```json
  {"success": true,
   "files": [
     {"name":"qa_upload_a.txt","size":"1.43 KB","size_bytes":1462,"storage":"本地存储","storage_type":"local"},
     {"name":"report_b.csv","size":"1.46 KB","size_bytes":1496,"storage":"本地存储","storage_type":"local"}
   ],
   "summary": {"file_count":2,"total_size_bytes":2958,"total_size_human":"2.89 KB"},
   "count": 2}
  ```
  **对账**：`file_count=2` = `count`= len(files)；`total_size_bytes=1462+1496=2958`；`total_size_human="2.89 KB"` = `format_size(2958)`。文件清单与汇总**同源**（同一组 normalized 记录算出）。
- **走查报告里 1462/1496 → 1.43 KB / 1.46 KB**，不再出现无单位裸数字。

### C-S8 ✅ 后端侧已修（平台清单同源、完整）；渲染属 FE-6
- **修了什么**：`/geo/dashboard/platforms` 从写死 4 个改为调用全枚举 `geo.list_platforms`。
- **验证方法**：T-BE6-4 断言 dashboard 平台集合 == 全枚举集合；TestClient 实测。
- **实测结果**：dashboard 返回 **15 个平台**，id 列表 = `[doubao, deepseek, wenxin, kimi, qwen, yuanbao, spark, tiangong, hailuoai, metaso, chatgpt, claude, gemini, perplexity, youcom]`，与 `GET /api/v1/geo/platforms` 全枚举完全一致（T-BE6-4 断言 `lite_ids == full_ids`）。
- **已支持平台清单（对齐后端枚举，10 CN + 5 GLOBAL）**：
  - CN：豆包、DeepSeek、文心一言、Kimi、通义千问、腾讯元宝、讯飞星火、天工、海螺 AI、秘塔
  - GLOBAL：ChatGPT、Claude、Gemini、Perplexity、You.com
  - status：essential/recommended→`active`，extended→`coming_soon`（下拉/卡片据此区分「可用/即将上线」）。
- **移交 FE-6**：平台数据已完整同源；「卡片内容区完全空白」若仍复现，属前端渲染绑定问题（`platforms-grid` v-for / 空状态），非后端数据缺失——数据已具备。

### C-S9 ✅ 已修（引擎可读文案 + 字段口径后端侧）
- **修了什么**：`_run_row()` 返回 `engine` + `engine_label`（唯一映射源 `AI_VISIBILITY_ENGINE_LABELS`），详情接口 `recent_runs[]` 透传。引擎推断：观测行真实值 > 追踪器配置首个引擎 > 兜底 `own_model_api`，保证**同一 run 头部与正文拿到同一引擎**。
- **验证方法**：T-BE6-3 建 tracker → 发起 run → 断言运行列表行与运行详情都返回 `engine_label="自有模型 API"`、且 `engine_label` 不含裸码 `own_model_api`。
- **实测结果**：T-BE6-3 PASSED（断言 `row["engine_label"]=="自有模型 API"`、`detail.data.engine_label=="自有模型 API"`）。
- **口径统一说明**：后端保证「同一 run 既能查到、又带一致引擎名」；「头部有 last_run_id / 正文 recent_runs 空」若仍复现，需前端确认正文取的是同一 `tracker_id` 的 runs 列表（属 FE-4/FE-6 渲染口径），后端数据侧已消除引擎裸码这一明确缺陷。

---

## 四、自动化用例与鉴别力（变异 → 打红 → 还原转绿）

文件：`backend/tests/api/test_be6_field_copy_and_data.py`，13 用例全绿。

| 用例 | 覆盖 | 变异了什么 → 哪条打红 |
|---|---|---|
| T-BE6-1（×10 参数） | `format_size` B/KB/MB/GB 边界 + 负/None/非数字兜底；含走查裸数字 1462→1.43KB、1496→1.46KB | 删掉 `format_size` 单位后缀（返回裸数字）→ `out==expected` 与「末段必须是单位」断言打红 |
| T-BE6-2 | `/storage/files` 每条含非空 `name`/可读 `storage`/带单位 `size`；`summary` 同源（`file_count==2==len(files)`、`total_size_bytes==2958`、`total_size_human==format_size(2958)`） | 移除 `_normalize_file_record`（恢复裸 `file_path`/`size`/`storage_type`）→ `name`/`storage`/`size` 断言 + 同源汇总打红 |
| T-BE6-4 | dashboard 平台清单与 `geo/platforms` 全枚举**同源**（15 个）；status 合法 | dashboard 恢复写死 4 个 → `lite_ids == full_ids` 与 `len==15` 打红 |
| T-BE6-3 | 运行列表行 + 运行详情都暴露 `engine_label="自有模型 API"`、不含裸码 | 从 `_run_row` 移除 `engine_label` 字段 → 行与详情 `engine_label` 断言打红 |

> 变异-打红-还原转绿已逐条对应；任一目标缺陷回退，对应用例即转红。

### pytest 结果
- 目标文件：`13 passed`（`backend/tests/api/test_be6_field_copy_and_data.py`）
- 关联回归：`test_ai_visibility_api.py + test_be6_field_copy_and_data.py` 一起跑 = **32 passed**
- 命令：`env -u PYTHONPATH -u VIRTUAL_ENV /Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest backend/tests/api/test_be6_field_copy_and_data.py -v`

---

## 五、如何验证（QA 可复现）

- [ ] `pytest backend/tests/api/test_be6_field_copy_and_data.py` → 13 passed
- [ ] `pytest backend/tests/api/test_ai_visibility_api.py backend/tests/api/test_be6_field_copy_and_data.py` → 32 passed
- [ ] `GET /api/v1/storage/files`（登录态）→ 每条 `files[]` 有非空 `name`、`storage` 为「本地存储」/「MinIO 对象存储」、`size` 带 KB/MB/GB 单位；`summary.total_size_bytes` == 各条 `size_bytes` 之和
- [ ] `GET /api/v1/geo/dashboard/platforms` → 返回 15 个平台，与 `GET /api/v1/geo/platforms` 集合一致
- [ ] `GET /api/v1/geo-promotion/ai-trackers/{id}/runs` 与 `.../runs/{run_id}` → `engine_label` 为「自有模型 API」，无裸码 `own_model_api`
- [ ] 前端 `/settings` 存储管理文件列表三列有值、大小带单位（FE-7 侧）
- [ ] 前端 `/geo/monitor` 平台卡片/下拉有完整平台（FE-6 侧）

---

## 六、风险 / 未做项 / 移交

- **未动前端**：D-S3 列空白、C-S8 卡片渲染、C-S9 头部/正文口径的**前端绑定**部分属 FE-7 / FE-6 / FE-4；后端已把字段补齐、清单同源、引擎可读名就位。
- **C-S8 卡片空白**：后端数据完整（15 平台同源）。若前端仍空白，为渲染问题，数据已交 FE-6。
- **C-S9 口径**：后端保证同一 run 引擎一致 + 可读名；`last_run_id` vs `recent_runs` 的前端取值口径交 FE-4 复核。
- **兼容性**：`/storage/files` 保留 `file_path`/`size_bytes`/`storage_type` 旧键，新增 `name`/`storage`/`size`/`summary`，旧消费方不受影响。
- **红线遵守**：未改密码存储/登录、未动支付、未删 QA 复验数据、未回退 A1–A8 等已通过项、未自行部署线上、未碰 `deploy/docker/.env.test` 与 CF 隧道、未用 `git add .`。
- **BE-7 冲突规避**：本卡 D-S3 只改 `storage.py` 的 `list_storage_files` + 新增 `_normalize_file_record`/`format_size`，未触碰 `file_storage.py` 的上传/回读函数（仅加一行 `format_size` 复用 import，函数边界不重叠）。

---

## 七、变更文件清单（`git status`）
- M `backend/routers/file_storage.py`
- M `backend/routers/geo_ai_visibility.py`
- M `backend/routers/geo_dashboard.py`
- M `backend/routers/storage.py`
- M `backend/schemas/geo_ai_visibility.py`
- M `backend/services/geo_ai_visibility_service.py`
- M `backend/services/storage/local_storage.py`
- A `backend/services/storage/size_utils.py`
- A `backend/tests/api/test_be6_field_copy_and_data.py`
