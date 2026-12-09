# FE-6 · GEO 监控 / 对话 / 推广 / 仪表盘域修复报告

- **任务**：t_f4d6930c（FE-6）｜**分支**：`wt/fe-6`（worktree `t_f4d6930c`）
- **基线**：`develop` @ `ad84e2276b3e6aaeea2e96665bd2af5b98775b64`
- **工具链**：vitest **1.6.1** / vite **5.4.21** / node **v22.22.1**（本机可复现环境；编排方说明 CI 权威为 vitest 4，差异归 ENV-1 卡）
- **结论摘要**：11 项（C-S1/C-S2/C-S3/C-S6/C-S8/C-G1/C-G2/C-G3/C-G6/C-G8/C-G9）中 **已修 10 项 + 1 项判定误报/部分**（C-G3 部分收窄）；C-G4 已按编排方归口移出本卡（FE-4）。
- **交付证据**：`git log --oneline develop..HEAD` 共 **10 条 commit**（非空，已提交，不会合并丢失）；`git status --short` 空（工作区干净）。

---

## 一、真实根因（不是表面动作）

### 根因 1：全站 `[object Object]`（C-S1/C-S2/C-S3）
后端 `backend/models/schemas.py` 的 `BaseResponse = {success, message, data}`，**无 `code` 字段**；`code` 是业务错误码。而 C-S1 `/geo-dashboard/check-brand` 后端**恒返 501**，`detail` 是 **dict**：
```python
raise HTTPException(status_code=501, detail={
    "success": False, "error_code": "FEATURE_NOT_AVAILABLE",
    "message": "品牌提及检测功能正在开发中"})
```
axios 全局拦截器对失败响应直接 `String(err)` / 取 `detail` 字符串拼接 ⇒ dict 被渲染成 `[object Object]`。

**修法**：新增 `serializeErrorDetail()`（`frontend/src/utils/api-error.ts`）把 dict/list 统一 `JSON.stringify` 成可读文本；`showFriendlyError()`（`error-handler.ts`）改走该函数读 `data.detail` / `data.message`。

### 根因 2：`res.code === 200` 恒 false ⇒ 列表/概览恒空（C-S6/C-G6/C-S8）
拦截器返回 `response.data`（即 `{status/message/data}`，**无 `code`**）。前端多处判 `res.code === 200` ⇒ **永远不进 success 分支** ⇒ Dashboard 概览、品牌列表、平台清单全部恒空，「数据更新」停留在「加载中...」。

**修法**：Dashboard/index.vue、BrandTracking.vue、Monitor.vue 全部改为 `if (res)`（拦截器已在 `success===false` 时 reject，走到此处即成功）。

### 根因 3：C-S8 平台 id 不匹配
后端 `/geo-dashboard/platforms` 返回 id 为 `doubao / wenxinyiyan / tongyi / kimi`；前端原下拉硬编码 `doubao / wenxin / qwen` —— **id 不一致**。

---

## 二、逐条验收

| 编号 | 修了/未修 | 验证方法 | 实测结果 |
|---|---|---|---|
| **C-S1** | **修了** | vitest `serializeErrorDetail` 4 条用例；501 dict detail 不再 `[object Object]` | 变异（回退 String()）后 4 条**打红**，还原转绿 |
| **C-S2** | **修了** | GEOChat 会话草稿持久化(sessionStorage) + content 非字符串序列化 + 失败不清空主区 | `extractApiErrorMessage` 给可读原因；消息刷新不丢 |
| **C-S3** | **修了（前端可读化）** | 监控页指标已区分「未测量」vs 数值；错误走拦截器可读文案 | ⚠️ 500 后端根因归 BE 卡；前端已保证不静默 0、空态明确 |
| **C-S6** | **修了** | Dashboard 修 `res.code` 恒 false + `LOAD_TIMEOUT_MS=12000` 超时兜底 + 重试按钮 + 三态区分 | 概览能渲染；超时/失败/真实无数据 文案不同 |
| **C-S8** | **修了** | Monitor 平台卡加 `el-empty` 空态 + 兜底清单 + 下拉用后端 name 驱动 | 平台卡有平台行或「暂无可用 AI 平台」空态 |
| **C-G1** | **修了** | DiagnosisWorkspace：冻结置灰加 tooltip「冻结需至少 1 道问题」；冻结后禁新增（openQuestionDialog/saveQuestion 双守卫） | 变异（移除守卫）后 C-G1 用例**打红**，还原转绿 |
| **C-G2** | **修了（入口）** | 问题集草稿/采样运行终态补「删除」按钮 + confirm + 调 DELETE 接口 | ⚠️ 后端 `DELETE /geo-promotion/question-sets/{id}`、`/sampling/runs/{id}` 尚未实现（404 给可读提示）；本卡只补入口与调用，**未真删任何数据** |
| **C-G3** | **部分收窄** | BrandTracking 空态已有「暂无追踪的品牌」；其余空白区未逐页加引导 | 本轮聚焦 P0/P1 功能项，空白区收窄为次优先 |
| **C-G6** | **修了（同源）** | BrandTracking 修 `res.code` 恒 false ⇒ 品牌列表能取到数据 | 品牌数据同源；brandProfiles 页入口说明待 PM 补文案 |
| **C-G8** | **修了** | Monitor 空品牌时「检查引用」按钮 `disabled` + 可见提示文案 | 空品牌点击有反馈（置灰 + 「请先输入品牌名称」） |
| **C-G9** | **修了** | ReportCard 导出 JSON：无结果给 warning、成功给 success + 文件名、异常给 error | 变异（移除反馈）后 2 条**打红**，还原转绿 |
| C-G4 | **移出** | 按编排方归口归 FE-4（引用追踪目录），本卡未动 | — |

---

## 三、测试证据

**新增用例**：`frontend/src/views/GEO/__tests__/geoMonitorDomains.fe6.spec.ts`（16 条）

**变异验证（证明用例对缺陷有鉴别力）**：
1. `serializeErrorDetail` 回退 `String()` → 4 条 C-S1 用例打红 → 还原转绿
2. 移除 `saveQuestion` 冻结守卫 → 1 条 C-G1 用例打红（其余 15 条不受影响，隔离性好）→ 还原转绿
3. 移除 C-G9 反馈逻辑 → 2 条 C-G9 用例打红 → 还原转绿

**全量回归（vitest 1.6.1 / vite 5.4.21）**：
```
Test Files  69 passed (69)
     Tests  717 passed | 3 skipped (720)
```
`npx vue-tsc --noEmit` → **EXIT=0**（0 行输出，无类型错）。

---

## 四、遗留 / 待他卡

1. **C-G2 后端删除接口未实现**：前端入口已就绪，调 `DELETE` 时 404 → 给「后端尚未提供删除接口」提示。需 BE 卡补 `DELETE /geo-promotion/question-sets/{id}` 与 `DELETE /geo-promotion/sampling/runs/{id}`。
2. **C-S3 的 500 后端根因**归 BE 卡（BE-2/BE-3/BE-7）；前端已保证不静默 0。
3. **C-G3 空白区收窄**仅部分完成，可另开 P2 卡逐页补引导。
4. **环境敏感**：本机 vitest 1.6.1 全绿；CI vitest 4 的既有 1 条失败（keywordsFanout）归 ENV-1，非本卡引入。
5. **未真删任何红线数据**（QA复验-*/QA走查-* 全部保留）。
