# P1-9-FE 交接报告 · 发布记录「去观察引用」入口（前端）

> 分支 `wt/t_p1_9_fe_publish_citation`（worktree `t_b3acca48`）
> 日期：2026-12-09 · 执行者：frontend
> 本卡是 P1-9 前端半，依赖后端半 `P1-9-BE`（`publish_url` 列 + `has_publish_url` 字段）。

---

## 0. 一句话结论

前端「去观察引用」入口已实现并通过**容错降级**验证：`has_publish_url === true && publish_url 非空` 才显示入口，否则按平台显示原因文案；`CitationTracker` 支持读 query 预填（含新增可选「内容 URL」输入框）；不在发布页发起任何引用检查。全量前端回归 664 passed/3 skipped、typecheck exit 0、变异测试 7 用例打红。

> ⚠️ **上游依赖状态**：`P1-9-BE` 卡（`t_1f0e9030`）当前 `ready`，因 provider rate-limit 反复重排未开工（其 worktree 干净、无 `has_publish_url`）。本卡按「以实测为准 + 容错降级」处理：BE 未落地时 `has_publish_url` 缺失 ⇒ 一律不显示入口，天然不会出现假链接，BE 落地后自动生效。**因此本卡未 block，字段名以 BE 卡原文契约（`publish_url` + `has_publish_url`）为准实现。**

---

## 1. 实际用的列表接口路径（核实结论）

**核实结果：创作中心发布记录实际调用 `api.publishing.getList` → `GET /publishing/list`。`getPublishHistory`（`/publishing/history`）是死路径，未改它。**

| 项 | 事实 | 依据 |
|---|---|---|
| 前端实际在用 | `PublishingTab.vue` 的 `useHistoryList.fetchList: (params) => api.publishing.getList(params)` | `frontend/src/api/modules/content.ts:44` `getList: (params) => service.get("/publishing/list", { params })` |
| 后端路由 | `/list` 与 `/getList` 双装饰器指向同一 handler `get_publish_list` | `backend/routers/publishing.py:372-373` |
| `getPublishHistory` | `advancedPublishing.ts:151` → `GET /publishing/history`；后端**无此路由**；唯一调用方 `Workspace/components/PublishHistory.vue:72/155`，而该组件**无任何父组件 import**（grep 仅命中文件自身与 api 定义） | 结论：对创作中心列表而言是死代码。**按卡要求未改动它** |

### 1.1 与卡描述的现状差异（以实测为准）

1. **平台字段命名不匹配**：BE `/publishing/list` 返回 `platform`（**单数**字符串，`publishing.py:412`），而原 `PublishingTab.vue` 的 `transform` 读的是 `item.platforms`（**复数**数组）⇒ 平台标签此前实际渲染不出来。本卡 `transform` 已做**兼容**（有 `platforms` 用 `platforms`，否则用 `platform` 包成单元素数组）。
2. **「引用观察」Tab 实际走 `checkCitation` 而非 `observeCitation`**：`CitationTracker.vue:659` 注释明确「改前调用 observeCitation（无平台维度且恒 503），改后走 check」。`content_url` 是 `/citation/observe`（`CitationObserveRequest`）的字段，**`/citation/check`（`CitationCheckRequest`）当前无此字段**（`backend/routers/citation_tracker.py:55-61`）。详见 §3。

---

## 2. 入口与原因文案（全文）

### 2.1 显示条件（唯一判定源：`publishCitationEntry.js`）

```
showEntry = (has_publish_url === true) && (publish_url 非空)
```

- **双保险**：后端布尔为真 **且** URL 确实非空，防布尔/字段不同步。
- **容错降级**：`has_publish_url !== true`（含字段缺失/undefined）⇒ 不显示入口。

### 2.2 入口按钮文案

`去观察引用`（带 `View` 图标，`data-testid="citation-entry-<id>"`）。点击 `emit('observe-citation', {url, title})` → `PublishingTab.handleObserveCitation` → `router.push({ path: '/geo/citation-tracker', query: { url, title } })`。

### 2.3 无真实 URL 的原因文案（按平台分）

| 平台 | 原因文案 | 常量 |
|---|---|---|
| 微信 / 其它无 URL | `该平台未返回已发布链接` | `PUBLISH_URL_REASON.NO_LINK` |
| 头条 / 小红书 | `该平台当前只返回创作中心管理页地址，非内容地址` | `PUBLISH_URL_REASON.ADMIN_PAGE_ONLY` |
| 微博但 post_id 有、url 空 | `未获取到已发布链接（仅有帖子 ID）` | `PUBLISH_URL_REASON.POST_ID_ONLY` |

> ⛔ 绝不把帖子 ID 拼成链接、绝不编造链接。单测已断言原因文案不含 `http(s)://`、不含帖子 ID 字面量。

---

## 3. CitationTracker 改动（query 预填 + 内容 URL）

- **新增 `useRoute()` + `applyQueryPrefill()`**（`CitationTracker.vue`）：挂载时若有 `url`/`title` query ⇒ 预填 `checkForm.title` / `checkForm.content_url`，并切到「引用观察」Tab。**只预填，挂载时不自动发起任何检测请求。**
- **新增可选「内容 URL」输入框**：`data-testid="citation-content-url"`，绑定 `checkForm.content_url`。
- **提交时透传 `content_url`**（非空才传）到 `checkCitation`。

> ⚠️ **契约差异（如实记录）**：`/citation/check`（`CitationCheckRequest`）当前**未声明** `content_url` 字段。Pydantic BaseModel 默认**忽略**未知字段 ⇒ 透传不影响现有检测、不报错；这是**前向兼容**写法，待 `/check` 契约正式纳入 `content_url` 后即原生生效。若产品要求本次就让 `/check` 真正消费 URL，属后端改动（归 `P1-9-BE` 或新卡），**前端不擅自改后端契约**。
>
> 另：卡片原文假设「`observeCitation` 后端契约已支持 content_url，只是表单没暴露」。实测「引用观察」Tab 已从 `observeCitation` 迁移到 `checkCitation`，故本卡按实际在用的 `check` 请求透传，未引入第二套 API。

---

## 4. 与 BE 字段的核对结论

| 字段 | 来源 | 前端用法 |
|---|---|---|
| `publish_url` | BE 列表项（可能 null） | 跳转 query `url`；非空才可显示入口 |
| `has_publish_url` | BE 布尔（平台白名单+URL非空+http(s)前缀） | 唯一显示开关，前端**只信这个布尔** |
| `platform_post_id` | BE（帖子 ID，语义不变） | 仅用于「微博有 post_id 但无 url」的原因文案，**绝不拼链接** |
| `platform` | BE（单数字符串） | 按平台给原因文案（头条/小红书=管理页；微博=帖子ID；其它=无链接） |

> ⚠️ BE 未落地 ⇒ 上述字段当前列表不返回 ⇒ `has_publish_url` 为 undefined ⇒ 全部记录显示原因文案、无入口。**这是预期降级行为，不是缺陷。** BE 落地后前端无需再改。

---

## 5. 变异测试结果

**变异方法**：把 `publishCitationEntry.js` 的 `showEntry = hasFlag && url.length > 0` 弱化为 `showEntry = url.length > 0`（「publish_url 非空即显示」）。

| 阶段 | 结果 |
|---|---|
| **变异前** | 14 passed（2 个新测试文件全绿） |
| **变异后** | **7 failed / 7 passed** —— 头条/小红书/容错降级/变异探针共 7 用例变红（头条/小红书管理页 URL 非空被错误放行） |
| **还原后** | 14 passed（恢复全绿） |

> 变异证明：显示条件确实由 `has_publish_url` 布尔把关，不是「URL 非空就行」。头条/小红书正是「URL 形态非空但 has_publish_url=false」的边界，变异后被错误放行 ⇒ 断言打红。

---

## 6. 改动文件清单

**新增**
- `frontend/src/views/CreationCenter/composables/publishCitationEntry.js` —— 入口判定 + 原因文案单一判定源
- `frontend/src/views/CreationCenter/composables/__tests__/publishCitationEntry.spec.ts` —— 9 用例（含变异探针）
- `frontend/src/test/publishingCitationEntry.spec.ts` —— 5 用例（组件挂载渲染级，含变异探针）

**修改**
- `frontend/src/views/CreationCenter/components/PublishingTab.vue` —— `transform` 透传 `publish_url`/`has_publish_url`/`platform_post_id` + 兼容 `platform` 单值；新增 `handleObserveCitation` 跳转（只跳转，不调引用检查）
- `frontend/src/views/CreationCenter/components/PublishingHistoryList.vue` —— 渲染「去观察引用」入口 / 原因文案，emit `observe-citation`
- `frontend/src/views/GEO/CitationTracker.vue` —— `useRoute()` query 预填 + 新增「内容 URL」输入框 + check 请求透传 `content_url`
- `frontend/src/views/GEO/__tests__/citationPlatformTier.spec.ts` —— 夹具补 router（我新增 `useRoute()` 暴露的历史缺口，见 §7）

---

## 7. 回归修复（诚实记录）

新增 `useRoute()` 后，既有 `citationPlatformTier.spec.ts`（8 用例）挂载崩溃：`injection "Symbol(route location) not found"` —— 该测试此前直接 `mount` 组件、**未装 router**。这是被我的改动暴露的**历史夹具缺口**，地道修法是给夹具补真实 router（组件用 `useRoute()` 是正常写法），**未给组件加防御性回退**（那会掩盖真实环境问题）。补 router 后 8 用例恢复全绿。

---

## 8. typecheck / vitest 实跑输出

**环境**：`node v22.23.1`（`$HOME/.local/bin`，满足 engines `>=22.12 <23`）；worktree 无 `node_modules`，已 `npm ci` 安装。

```
# npm run typecheck
> autograph-ai-frontend@1.0.0 typecheck
> vue-tsc --noEmit
typecheck exit: 0

# npx vitest run  （全量）
Test Files  62 passed (62)
     Tests  664 passed | 3 skipped (667)
   Duration  15.63s
```

> 基线（develop）为 650 passed/3 skipped；本卡净增 14 个新用例 ⇒ 664，**无既有用例被破坏**。

**变异前/后/还原**（新测试文件）：
```
变异前: Tests  14 passed (14)
变异后: Tests  7 failed | 7 passed (14)
还原后: Tests  14 passed (14)
```

---

## 9. 验收标准自查

- [x] 只有 `has_publish_url` 为真显示入口；点击跳 `/geo/citation-tracker` 带 `url`/`title` query
- [x] `CitationTracker.vue` 支持 query 预填（含新增可选「内容 URL」输入框）
- [x] 无真实 URL 显示原因，不显示假链接（原因文案不含 http(s)://、不含帖子 ID）
- [x] 头条/小红书不显示入口，显示管理页原因文案
- [x] 微信/其它不显示入口，显示「该平台未返回已发布链接」
- [x] 发布页不发起引用检查（`PublishingTab`/`PublishingHistoryList`/`publishCitationEntry.js` 无 `observeCitation`/`checkCitation` 调用，仅注释）
- [x] 单测覆盖：有真实 URL→入口；无 URL→原因；头条/小红书→不显示入口且有原因
- [x] 变异后打红（7 用例，附前后结果）
- [x] `npm run typecheck` 通过（exit 0）
- [x] `vitest` 相关用例全绿（14/14 新增 + 全量 664）

> 未勾选项：无。（「不在发布页发起引用检查」已由 grep 证据核验。）

---

## 10. 给下游的指引

1. **BE 落地后无需改前端**：字段名严格对齐 BE 卡契约（`publish_url` + `has_publish_url`）。若 BE 最终字段名不同（如 `has_real_publish_url`），只需改 `PublishingTab.vue` 的 `transform` 映射一行。
2. **若要 `/check` 真正消费 `content_url`**：属后端改动，需在 `CitationCheckRequest` 加字段。前端已就绪透传。
3. **不建议**把 `getPublishHistory`（`/publishing/history`，死路径）一并清理——超出本卡范围，且涉及未挂载组件，留给专门的技术债卡。
4. **未部署线上**（留给编排方）。未提交（等待编排方决定是否合并 BE 后一并处理）。

---

## 11. 上游落地后的独立复验（本轮 · 2026-12-09 18:20）

> 本节为父任务 `P1-9-BE`（commit `d94c01fd`）**已 completed 之后**，由新 run 对「§0–§9 的实现」做的独立复验，不依赖上一次 run 的自述。

### 11.1 与 BE 字段的实测核对
- BE 提交 `d94c01fd`：`feat(publish): publish_records 新增真实 URL 列 publish_url + has_publish_url 统一判定 (P1-9-BE)`。
- 前端 `PublishingTab.vue` transform（第 272–274 行）读取 `item.publish_url` / `item.has_publish_url === true` / `item.platform_post_id`，**字段名与 BE 契约逐字一致** ⇒ **BE 落地后前端无需再改**，卡片正文「以 BE 实测为准、写明差异」的核验结论为：**无字段名差异**。

### 11.2 typecheck / vitest 实跑（本轮）
```
# npm run typecheck（node v22.23.1）
typecheck exit: 0

# npx vitest run（两个新测试文件 + 受影响 citationPlatformTier 回归）
Test Files  3 passed (3)
     Tests  22 passed (22)      # = 14 个 P1-9 新用例 + 8 个 citationPlatformTier 回归
```

### 11.3 变异测试复验（本轮重做）
- **变异**：将 `publishCitationEntry.js` 的 `const showEntry = hasFlag && url.length > 0;` 弱化为 `const showEntry = url.length > 0;`（「publish_url 非空即显示」）。
- **变异后**：`Tests  14 failed (14)` —— 全部新用例打红（头条/小红书管理页 URL 非空被错误放行、容错降级、变异探针均失败）。
- **还原**：`git checkout --` 还原该文件，`git status` 干净、第 82 行恢复 `hasFlag && url.length > 0`；重跑 ⇒ `22 passed`。

> 结论：显示开关确实由 `has_publish_url` 布尔把关，非「URL 非空即显示」；变异 ⇒ 打红，还原 ⇒ 全绿，复验成立。

### 11.4 不在发布页发起引用检查（本轮 grep 复核）
- `PublishingTab.vue` / `PublishingHistoryList.vue` 中 `observeCitation|checkCitation` 命中数 = **1**，且为注释（`PublishingTab.vue:637`「⛔ 这里绝不调用 observeCitation / checkCitation」），**无任何调用**。

### 11.5 本轮复验结论
实现（commit `14332dc0`）在父任务落地后**无需改动**，验收标准逐条复核通过（详见 §9 自查 + 本节实测）。前端半完成，待编排方合并。
