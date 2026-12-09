# P0-3 · 问题地图「AI 推测追问」改接真实 `POST /questions/fanout`

**任务 ID**: t_55c9069c · **分支**: `autograph-ai/t_55c9069c-p0-3-ai-post-questions-fanout` · **完成人**: frontend（星河）

---

## 一、结论摘要

删除 `Keywords.vue` `inferQuestions()` 里两条写死的示例问题，改为调用后端**已存在**的 `POST /api/v1/keywords/questions/fanout`。成功写入对应簇并标「AI 推测·未验证」，失败（503/502）明确报错且不写入任何兜底问题。同时修复 `saveBrief()` 在簇模式下取到 0 个问题 + `source` 硬编码谎报两个既有缺陷。

**实测发现并与本卡描述不符的一处差异**（详见第三节）：后端全局异常处理器把 HTTPException 统一包装成 `{status, error_code, message}`，**无 `detail` 字段**。已按实测为准修正前端读取逻辑（兼容 `detail` 与 `message` 两种契约）。

---

## 二、改动文件清单

| 文件 | 改动 |
|---|---|
| `frontend/src/api/modules/seo.ts` | 新增 `seoKeywords.fanoutQuestions(params)` → `service.post('/keywords/questions/fanout')`。**裁定走 `service`**（与同文件 `expand` 一致），不在 `keywordResearch.ts` 加裸 axios。 |
| `frontend/src/api/modules/geoBriefs.ts` | `BriefQuestion.source` 枚举补 `'ai_inferred'`（后端是自由 str，前端枚举漏了它，否则「如实保留 ai_inferred」typecheck 失败）。 |
| `frontend/src/views/SEO/Keywords.vue` | ① 删写死示例数组 + `TODO`；② `inferQuestions()` 改接真实 fanout：传 `seed_keyword`/`clusters`(已加载簇 ID)/`existing_questions`(已有问题文本数组)；`source`/`text` 取后端返回；`disclaimer` 存 `fanoutDisclaimer` ref 并在模板展示；错误读 `error.response.data.detail \|\| message`，`ElMessage.error` 不静默；③ 修 `saveBrief()`/`copyMarkdown()` 簇模式取不到问题（展平 `questionClusters`）+ `source` 如实保留；④ 加 `.ai-disclaimer` 模板 + 样式。 |
| `frontend/src/views/__tests__/keywordsFanout.spec.ts` | 新增 10 条单测（成功写入簇 / 请求体断言 / disclaimer / 503·502 失败不写入不静默 / source 标签 / 保存 Brief source 如实保留 / 两种错误契约兼容）。 |

---

## 三、实测证据（真实后端 + 浏览器端到端）

### 环境说明
本机后端 `.env` 声明 `DATABASE_TYPE=sqlite`，但 8488 端口被 OrbStack 占用、且 resolve 默认连远程 postgres（不可达）。实测用 sqlite 模式起后端到 8901，vite proxy 临时指向 8901（**测后已还原 vite.config.mjs**，git status 干净）。测试账号 `fanoutqa2`（本会话一次性创建）。

### ① 请求/响应实测（503 场景，浏览器 XHR 捕获）
- **请求 URL**: `POST /api/v1/keywords/questions/fanout`
- **请求体**:
  ```json
  {"seed_keyword":"跨境物流","clusters":["howto","definition"],"existing_questions":["如何跨境物流","如何 跨境物流","怎么 跨境物流","什么是跨境物流"]}
  ```
- **响应（HTTP 503）**:
  ```json
  {"status":"error","error_code":"SERVICE_UNAVAILABLE","message":"暂无可用的AI模型，请先在设置中配置AI模型API密钥","timestamp":"2026-12-09T18:13:29"}
  ```
- **失败后列表状态（浏览器实测）**: 仍只有发现阶段已有的 4 条规则扩展候选问题；`hasExample=false`、AI 标签数=0 ⇒ **未写入任何示例/兜底问题（新增=0）**。

### ② ⚠️ 与本卡描述的差异（已按实测修正）
- **本卡描述**: 503 响应为 `{detail:"暂无可用的AI模型…"}`，前端读 `error.response.data.detail`。
- **实测**: 后端 `backend/main.py:509 http_exception_handler` 把**所有** HTTPException 统一包装成 `{status:"error", error_code, message, timestamp}`——`detail` 被**移入 `message`**，响应体里**没有 `detail` 字段**。原始实现读 `detail` 得 `undefined`，回退到 axios 默认 `error.message`="Request failed with status code 503"，用户看不到真实原因。
- **裁定/修正**: 前端读 `error.response.data.detail || error.response.data.message`，**兼容两种契约**（原生 FastAPI `{detail}` 与本项目全局包装 `{message}`）。修正后浏览器实测提示变为「暂无可用的AI模型，请先在设置中配置AI模型API密钥」。单测 `用例5`（message 契约）+ `用例5b`（detail 契约）双覆盖。
- **后端 fanout 契约未改**（`backend/routers/keyword_research.py` 零改动）；这是全局异常中间件行为，非 fanout 端点特有。**建议后端/编排方留意**：本卡验收标准写的 `detail` 契约与实际全局包装不符，是否要统一收敛由 PM/后端裁决。

### ③ 未配置模型场景
即上述 503 场景：明确报错提示 + 列表新增 0。502 路径（`MODEL_OUTPUT_INVALID`）由单测用例 6 覆盖（需真实 AI 密钥才能在后端触发，故以单测坐实前端行为）。

---

## 四、变异测试结果（变异前后）

基线：`keywordsFanout.spec.ts` **10 passed**（绿）。

| 变异 | 变异后结果 |
|---|---|
| ① `existing_questions` 传空数组 | **1 failed / 8 passed**（用例2「请求体携带已有问题文本」转红） |
| ② 503 catch 写入兜底示例问题 | **2 failed / 7 passed**（用例5「不写兜底」+「不含示例文案」转红） |
| ③ `saveBrief` source 一律写 `'keyword_expand'` | **2 failed / 7 passed**（用例8/9「source 如实保留 ai_inferred」转红） |

三处变异均被新单测捕获（打红），变异后已全部还原。

---

## 五、typecheck 输出

```
> autograph-ai-frontend@1.0.0 typecheck
> vue-tsc --noEmit
（无输出，exit 0）
```
Node: v22.23.1（`/Users/yuanqingsong/.local/bin`）。

## 六、全量回归

```
Test Files  61 passed (61)
Tests  660 passed | 3 skipped (663)
```
（含本卡新增 `keywordsFanout.spec.ts` 10 条）

---

## 七、验收标准对照

- [x] 示例问题 grep 返回 0 行（`grep -n "GEO 优化第一步做什么\|生成式引擎优化的核心是什么"` → exit 1/0 行）
- [x] 浏览器网络面板可见 `POST /api/v1/keywords/questions/fanout`（实测 XHR 捕获，URL+请求体+响应见第三节）
- [x] 请求体含 `seed_keyword` / `clusters`(已加载簇 ID，至少一个) / `existing_questions`(文本数组非 id)
- [x] `items` 逐条写入对应簇，`source`/`text` 取后端返回，不编造
- [x] 生成项显示「AI 推测·未验证」（复用既有 `q.source==='ai_inferred'` 分支，未新增第二套）
- [x] `disclaimer` 用作提示文案展示（`fanoutDisclaimer` ref + 模板；成功场景填充，失败响应无此字段故不显示）
- [x] 未配置模型(503)：提示后端原因，列表新增 0
- [x] 502：明确失败不写入（单测坐实）
- [x] 失败不静默：`ElMessage.error` 沿用，catch 必报错
- [x] 推测问题不标「高频」/搜索数据；来源标签仅「规则扩展候选」+「AI 推测·未验证」两种
- [x] 可保存进 Brief：修好簇模式取值 + `source` 如实保留（`ai_inferred`/`rule_expansion`）
- [x] 新增 10 条单测（调用 fanout、写入簇、失败不写入、source 标签、两种错误契约）
- [x] 变异后打红（3 处变异均转红，见第四节）
- [x] `npm run typecheck` 通过（exit 0）
- [x] 未新增后端接口；未改 `keyword_research.py` fanout 契约

---

## 八、给下游（QA / PM）的指引

1. **成功路径端到端**需在配好 AI 模型密钥的环境复测：预期 `items` 写入对应簇、显示「AI 推测·未验证」标签、展示 disclaimer「由模型推测生成，未经搜索数据验证」。本机无真实密钥，成功路径以单测坐实前端逻辑，线上 502（模型输出无效）路径同理建议 QA 在有密钥环境补测。
2. **契约差异待裁决**：本卡写的「503 detail=…」与后端全局异常包装 `{message}` 不符，前端已做双兼容。若后端后续统一收敛错误契约，前端此处的 `detail || message` 读取两者都覆盖，无需再改。
3. **未部署线上**（留给编排方）。
