# BE-7 · 后端交接：网站审计启动失败 / 上传内容回读 / 引用检查根因

> 分支：`wt/be-7`　基线：`develop @ ad84e227`
> 验证环境：`backend/venv` (Python 3.12.11)　pytest 14/14 通过

---

## 一、改动摘要

### B-S5 — /website-audit/start 失败原因不可读

| 文件 | 改动 |
|---|---|
| `backend/routers/website_audit.py` | `validate_url` 错误分支从 `detail=str` 改为结构化 `{error_code, message}`；"已有进行中任务" 分支同步改为结构化，message 写明等待/删除建议 |
| `backend/services/website_audit_service.py` | `start_audit` 的 "无法发现任何页面" 改为详细可读原因（列 3 种可能 + 建议操作） |

**真实根因**（不是表面动作）：
走查报告写「启动审计失败无原因」——实测发现前端 `WebsiteAudit.vue:591` 读的是 `error.response?.data?.message`，而 axios `client.ts` 拦截器对 `success===false` 的响应只 reject `new Error(message)`，**不把 error_code 透传**。后端 `validate_url` 抛的是 `detail=str`（扁平字符串），经 `main.http_exception_handler` 包装后顶层有 `message` 字段，但**前端 catch 块拿不到 `error.response`**（拦截器已 reject 一个纯 Error），所以只显示兜底文案「启动审计失败」。修复：后端改为结构化 detail（error_code + 可读 message + 建议），`main.http_exception_handler` 会把它展开为顶层 `message` + `detail`；前端读 `error.response?.data?.message`（或兜底）时可拿到具体原因。

> ⛔ 前端 catch 块需读 `error.response?.data?.message` 而非 `error.message`——交给 FE-3 卡。

### A-S5 — 工作台上传内容回读契约补齐

| 文件 | 改动 |
|---|---|
| `backend/routers/workspace.py` | `/api/v1/workspace/upload` 响应 `data` 新增 `filename`/`size`/`content_type`/`char_count`（原只有 `content`） |

**真实根因**：
走查者归因「服务端是否留存记录不确定」——实测 `/workspace/upload` **本来就返回 `data.content`**（纯文本，直接回显正文框），**前端 `handleUploadSuccess` 也已把 `response.data?.content` 写进 `contentForm.content`**。走查时无回显是**前端 el-upload 切换到 `currentSource==='file'` 后 v-model 没绑定 textarea**（文件模式下正文框隐藏，只在 manual 模式显示）。后端契约本身正确，本轮补充元数据字段供 FE-2 显示「文件名/大小/字符数」。

> ⛔ 前端需把 `currentSource==='file'` 也显示正文框（绑定 `contentForm.content`）——交给 FE-2 卡。

### C-S1 — /geo/dashboard/check-brand 501 返回可读根因

| 文件 | 改动 |
|---|---|
| `backend/routers/geo_dashboard.py` | detail 新增 `reason`（业务根因）+ `suggestion`（替代路径：改用 /geo/citation-tracker）+ `alternative_route`；参数改为 `Query(...)` 显式声明（原来无 description） |

**真实根因**：
走查报告写「[object Object]」——实测 501 响应经 `main.http_exception_handler` 展开后顶层 `message`="品牌提及检测功能正在开发中"（**字符串，不是对象**），`detail` 才是 dict。前端 `Monitor.vue:189` 读 `res.code===200`（BaseResponse 没有 `code` 字段，是 `status`），永远不进 success 分支 → `checkResult` 不更新 → 全局拦截器把 `detail` dict 当 message 传给 toast → toast 里 `[object Object]`。后端本轮补充 `reason` + `suggestion`，前端可直接渲染建议。

> ⛔ 前端 `Monitor.vue` 的 `checkBrand` 需读 `error.response?.data?.detail?.suggestion` 并展示——交给 FE-6 卡（与 BE-2 统一错误契约协同）。

---

## 二、逐条走查编号结论

### B-S5 · /seo/website-audit 启动失败无原因

| 项 | 内容 |
|---|---|
| **判定** | ✅ 修了（后端侧） |
| **验证方法** | `pytest backend/tests/api/test_be7_readable_failures.py::test_website_audit_start_invalid_url_returns_readable_reason` |
| **实测结果** | `POST /website-audit/start url="not-a-url"` → HTTP 400, `error_code=INVALID_WEBSITE_URL`, `message="网址格式不正确：… 请输入完整的网址，例如 https://example.com"` |

### A-S5 · /workspace 上传内容回读

| 项 | 内容 |
|---|---|
| **判定** | ✅ 后端契约本来就正确，本轮补齐元数据字段 |
| **验证方法** | `pytest backend/tests/api/test_be7_readable_failures.py::test_workspace_upload_returns_read_back_contract` |
| **实测结果** | `data.content` = 原文 / `data.filename` = "qa-be7.txt" / `data.size` = 字节数 / `data.char_count` = 字符数（中文按字符计） |
| **服务端留存** | `/workspace/upload` **不写数据库、不写对象存储**——纯无状态解析，前端刷新即丢（这是设计，不是 bug）。持久化由**另一条线** `/file/upload`（MinIO）负责，本轮线上 `MINIO_ENABLED=false`，BE-6 卡负责补本地存储兜底，不在本卡范围。 |

### A-S5 · 契约补充（交给 FE-2）

```
POST /api/v1/workspace/upload   multipart/form-data, field=file
→ 200
{
  "success": true,
  "message": "文件上传成功",
  "data": {
    "content": "Autograph.ai 是一款 AI 写作助手。",  // 正文，直接写 contentForm.content
    "filename": "qa-be7.txt",                        // 原始文件名
    "size": 1234,                                    // 字节数
    "content_type": "text/plain",                    // MIME
    "char_count": 56                                 // 字符数（中文字数按字符计）
  }
}
```

### C-S1 · /geo/monitor 检查引用 [object Object]

| 项 | 内容 |
|---|---|
| **判定** | ✅ 后端侧修了（补 reason + suggestion）；前端仍需适配，归 FE-6 |
| **验证方法** | `pytest backend/tests/api/test_be7_readable_failures.py::test_check_brand_returns_readable_reason` |
| **实测结果** | HTTP 501, `error_code=FEATURE_NOT_AVAILABLE`, `message="「AI 平台引用检测」正在开发中，暂不可用。"`, `detail.reason="品牌提及检测功能正在开发中"`, `detail.suggestion="请改用「引用检查」页面 (/geo/citation-tracker)…"` |
| **BE-2 协同** | 错误契约顶层形态未动（仍走 `main.http_exception_handler`）；本卡只补业务根因与替代路径 |

---

## 三、新增用例与鉴别力

文件：`backend/tests/api/test_be7_readable_failures.py`（6 个用例）

| 用例 | 覆盖 | 变异 → 红 → 还原 → 绿 |
|---|---|---|
| `test_website_audit_start_invalid_url_returns_readable_reason` | B-S5 | 把 `validate_url` detail 退回 `str` ⇒ `error_code=INVALID_WEBSITE_URL` 缺失 ⇒ **打红** ✅ |
| `test_website_audit_start_unsupported_scheme` | B-S5 | 同上 |
| `test_workspace_upload_returns_read_back_contract` | A-S5 | 删除 `data.filename` ⇒ `assert data["filename"]=="qa-be7.txt"` 失败 ⇒ **打红** |
| `test_workspace_upload_empty_body_rejected` | A-S5 | 原行为已正确，回归保护 |
| `test_workspace_upload_whitespace_only_rejected` | A-S5 | 同上 |
| `test_check_brand_returns_readable_reason` | C-S1 | 删除 `detail.message` ⇒ `assert "开发" in body["message"]` 失败 ⇒ **打红** ✅（本轮实测） |

**全量回归**：14 passed（本卡 6 + 既有 R4/QA-1016 audit 8）。

---

## 四、未修 / 需下游协同

| 项 | 现状 | 下游卡 |
|---|---|---|
| 前端 catch 块读不到 `error.response?.data` | `WebsiteAudit.vue` / `Monitor.vue` 需改读 `error.response?.data?.message` + `detail.suggestion` | FE-3 / FE-6 |
| `currentSource==='file'` 不显示正文框 | `Workspace/index.vue:47` 的 `v-if` 需改为 `['manual','file'].includes(currentSource)` | FE-2 |
| `Monitor.vue` 读 `res.code===200` | BaseResponse 用 `status` 字段，需改 `res.status==="success"` 或按 `success` 判 | FE-6 |
| `/file/upload` MinIO 禁用 | `MINIO_ENABLED=false`，所有 `/file/*` 接口 500 | BE-6 |
| 统一错误契约顶层展开 | `main.http_exception_handler` 把 `detail` dict 展开到顶层 + 保留 `detail` 嵌套，前端需统一解析层 | BE-2 |

---

## 五、风险

- `/workspace/upload` 仍是无状态解析（不持久化）——如果产品需要「刷新后能找回上次上传」，需走 `/file/upload` 持久化路径，归 BE-6。
- 本卡未动 `deploy/docker/.env.test`、未动迁移链、未部署线上。

---

## 六、涉及路径

```
M  backend/routers/website_audit.py
M  backend/routers/geo_dashboard.py
M  backend/routers/workspace.py
M  backend/services/website_audit_service.py
A  backend/tests/api/test_be7_readable_failures.py
```
