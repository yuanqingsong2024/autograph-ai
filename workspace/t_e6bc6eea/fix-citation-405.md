# BUG-CIT405-01 · 前端修复交接文档

- **任务**：Kanban `t_e6bc6eea`（BUG-CIT405-01 · 修复前端 GET /citation/track 405 + 响应字段读取错误）
- **上游**：QA 复现报告 `workspace/t_d16ba4fc/bug-report-pg-write-and-citation-405.md`（缺陷 2 部分）
- **下游**：`t_08eac8c5`（BUG-PGWRITE-03 独立回归验收）
- **日期**：2026-11-21（CST）
- **仓库**：`/Volumes/software/new-code/autograph.ai`，worktree `.worktrees/t_e6bc6eea`，分支 `wt/bug-cit405-frontend`

---

## 一、根因（与 QA 报告一致）

| # | 缺陷 | 位置 | 现象 |
|---|------|------|------|
| 1 | URL + 方法错 | `frontend/src/composables/useNextActions.ts`（原 :153） | `service.get('/citation/track', { params: { limit: 1 } })` —— 后端 `/citation/track` 仅支持 POST（`backend/routers/citation_tracker.py:432` `@router.post`）⇒ GET 得 **405** |
| 2 | 响应字段错（静默失效） | 同文件（原 :159-160） | 读 `response.data?.items`，而列表端点返回 `data.tracks`（QA 实测 data keys = page/page_size/total/tracks，无 items）⇒ 即使 URL 改对，`citationTrackerViewed` 恒为 false 且不报错 |

**影响范围（以 QA 报告为准）**：仅仪表盘"建议下一步"卡片（`OverviewTab.vue → NextActionsPanel.vue → useNextActions`）。QA 已确认全仓无其它"前端 GET 打到只有 POST 端点"的位置。

## 二、改动点清单

### 1. `frontend/src/composables/useNextActions.ts`（修复文件）

| 行号（修复后） | 改动 |
|---|---|
| :15-19 | 移除 `import { service } from '@/api/client'`（本文件不再直接拼 URL） |
| :19 | 新增 `import { getCitationTracks } from '@/api/modules/citationTracker'`（复用已有正确封装） |
| :145-170 | `loadCitationSignals()` 重写：`service.get('/citation/track', { params: { limit: 1 } })` → `getCitationTracks({ page: 1, page_size: 1 })`；`response.data?.items` → `response.data?.tracks`（类型同步为 `{ page?; page_size?; total?; tracks: any[] }`） |

修复前后请求/响应对照：

```
修复前：GET {base}/api/v1/citation/track?limit=1          → 405 {"detail":"Method Not Allowed"}
修复后：GET {base}/api/v1/citation/tracks?page=1&page_size=1 → 200 {"success":true,"data":{"total":N,"page":1,"page_size":1,"tracks":[...]}}

修复前：response.data?.items   → undefined ⇒ citationTrackerViewed 恒 false（静默失效）
修复后：response.data?.tracks   → 数组 ⇒ citationTrackerViewed = (tracks.length ?? 0) > 0
```

### 2. `frontend/src/composables/__tests__/useNextActions.spec.ts`（新增/修改测试）

- 新增 mock：`@/api/modules/citationTracker` → `getCitationTracks: vi.fn()`
- 原两处 `service.get` 引用追踪 mock（无记录）→ `getCitationTracks({...tracks: []})`
- 新增 describe「引用追踪信号（BUG-CIT405-01）」共 **4 条**用例：
  1. 请求列表端点参数正确（`{ page: 1, page_size: 1 }`）且不直接调 `service.get` → **URL 第一必改点**
  2. 有追踪记录（只给 `tracks` 不给 `items`）→ `citationTrackerViewed=true` 且不再推荐引用追踪行动 → **字段第二必改点**
  3. 无追踪记录（`tracks: []`）→ `citationTrackerViewed=false` 且保留该行动
  4. 契约异常（`tracks: undefined`）→ 按未查看处理，不误报已查看

### 3. `backend/tests/integration/test_citation_405_contract.py`（QA 回归用例适配版）

⚠️ **重要说明**：本文件是 QA 在 `t_d16ba4fc`（commit `8bb58c51`）落盘的回归用例的**适配版**。适配必要性与内容详见本文档第五节。

## 三、验证与测试结果（全部真实执行）

### 1. 前端测试全量

```
Test Files  31 passed (31)
Tests       335 passed | 3 skipped (338)
```

基线 `331 passed / 3 skipped`（develop）+ 新增 4 条 = **335 passed / 3 skipped** ✓

### 2. typecheck

```
vue-tsc --noEmit → RC=0
```

### 3. 只读 lint（lint:ci，非 --fix）

```
RC=0，0 errors（16033 warnings 为全仓既有 prettier 风格历史项，与本次改动无关；本卡不跑写盘版 lint）
```

### 4. 变异鉴别力验证（验收标准硬性要求，真实红→绿→红）

| 变异 | 操作 | 结果 |
|------|------|------|
| 变异 A（URL 回归） | 把 `getCitationTracks({ page:1, page_size:1 })` 改回 `service.get('/citation/track', { params: { limit: 1 } })`（含恢复 service import） | **2 failed**：`应请求列表端点...toHaveBeenCalledTimes(1)` 红（期望 getCitationTracks 调用 1 次实际 0 次）+ `有追踪记录...citationTrackerViewed=true` 红（405 路径静默失效） |
| 变异 B（字段回归） | 把 `response.data?.tracks` 读取改回 `response.data?.items` | **1 failed**：`有追踪记录...citationTrackerViewed=true` 红（expected false → true，静默失效鉴别）+ TS 类型层报 `Property 'items' does not exist` |
| 还原 | git 恢复正确代码 | **14/14 全绿** |

### 5. QA 回归用例（适配版）实测

```
test_current_code_contract_violation PASSED
test_full_fix_passes                PASSED
test_url_regression_goes_red        PASSED
test_field_regression_goes_red      PASSED
==================== 4 passed, 1 warning in 2.42s ====================
```

指令：`/Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest backend/tests/integration/test_citation_405_contract.py -v`（worktree 根执行）

## 四、运行时实测证据（真实环境）

环境：本机 docker 编排（OrbStack）——后端 :8488、前端网关 :9290（nginx 反代 /api→backend，与生产同源拓扑）、PG :5434。测试账号 `qa_cit405_bug`（id=3，admin，口令不入报告 [REDACTED]，存于 /tmp/cit405_testpw.txt 权限 600）。

### 1. 契约层（curl 直连后端）

```
GET /api/v1/citation/track?limit=1                 → HTTP 405（旧 URL，缺陷复现）
GET /api/v1/citation/tracks?page=1&page_size=1     → HTTP 200 {"success":true,"data":{"total":0...,"tracks":[]}}（新 URL，无 items）
```

### 2. 浏览器实测（vite dev :8455，`/api` 代理到 :8488，与 nginx 反代同语义）

登录 `qa_cit405_bug` → 仪表盘：

**分支 1（无追踪记录）**：
- ❌ 无 "Method Not Allowed" 弹窗（toast 检查为空）
- "建议下一步"卡片正常渲染，**含"了解 AI 引用追踪"行动** ⇒ `citationTrackerViewed=false` ✓

**分支 2（插入 1 条 citation_tracks 后刷新）**：
- ❌ 无 405 弹窗
- "了解 AI 引用追踪"行动**消失**（卡片仍正常）⇒ `citationTrackerViewed=true` ✓（此现象只在"URL 正确 + 读 data.tracks"双条件同时成立时出现——若仍读 items 或 URL 仍 405，该行动不会消失）

**浏览器网络捕获（决定性证据）**：`performance.getEntriesByType('resource')` 显示前端实际发出的唯一引用追踪请求为

```
http://localhost:8455/api/v1/citation/tracks?page=1&page_size=1
```

无任何 `/citation/track` 请求。

验证完成后已删除测试追踪记录，恢复 0 记录状态（QA 后续自行造数验证不受污染）。

### 3. nginx 网关层（:9290，即生产同源拓扑）

```
curl http://localhost:9290/api/v1/citation/tracks?page=1&page_size=1 -H "Authorization: Bearer ***"
→ HTTP 200 {"success":true,..."data":{"total":1,...,"tracks":[{id:1,"content_title":"QA-CIT405 追踪记录",...}]}}
curl http://localhost:9290/api/v1/citation/track?limit=1 -H "Authorization: Bearer ***"
→ HTTP 405（对照）
```

nginx access log 中对应记录的就是这条 **200** 请求（docker logs 在 headless 会话被 OrbStack daemon 限制无法直接读取——`docker ps/logs` 全部挂起超时；已用等价的 9290 同源拓扑实测 200 替代，且浏览器端经 vite 同语义反代也有真实 200 链路证据）。

## 五、QA 回归用例适配说明（务必阅读）

QA 落盘的 `test_citation_405_contract.py` 原始版本在**修复后源码**上运行会出现 **2 failed**（`test_url_only_fix_still_red` / `test_field_only_fix_still_red`），原因：

- 原版两个「部分修复模拟」变体是从**buggy 源码字面量**出发做字符串替换（把 `service.get('/citation/track', { params: { limit: 1 } })` 等替换为修复形态）
- 本卡修复后 `useNextActions.ts` 已改用 `getCitationTracks()` 模块调用，**源码中不再存在这些 buggy 字面量** ⇒ 原版 replace 变 no-op ⇒ 模拟不出"部分修复"中间态 ⇒ 断言"仍应红"必然失败

这不是修复错误，而是原版测试与"任务卡建议的修复形态（复用 getCitationTracks）"之间的锚点失配。适配版处理（**语义与鉴别力保持**）：

| 原版 | 适配版 | 语义 |
|------|--------|------|
| `_url_only_fix_src`（模拟"只修 URL"） | `_url_regression_src`（把修复后 `getCitationTracks(...)` 替换回 `service.get('/citation/track', { params: { limit: 1 } })`） | 第一必改点回归 → 必须红（FAIL_URL_405） |
| `_field_only_fix_src`（模拟"只修字段"） | `_field_regression_src`（把 `response.data?.tracks` 读回 `response.data?.items`） | 第二必改点回归 → 必须红（FAIL_FIELD） |
| `test_url_only_fix_still_red` | `test_url_regression_goes_red` | 断言 `bad & FAIL_URL_405` |
| `test_field_only_fix_still_red` | `test_field_regression_goes_red` | 断言 `bad & FAIL_FIELD` |
| `test_current_code_contract_violation` / `test_full_fix_passes` | 保持不变 | 修复后分别为「当前代码合规」绿 / 「完整修复通过」绿 |

适配版实测 **4 passed**（见第三节第 5 条），且两个回归变异确实红（鉴别力自证维持）。

⚠️ **合入冲突预警**：QA 原版在 commit `8bb58c51`（QA worktree 分支，尚未合入 develop）。若编排方后续单独合入 QA 分支，与本卡适配版同路径会产生 add/add 冲突，**请以本卡适配版为准**（原版在修复后源码上必然 2 红，属于测试自证锚点失效问题）。

## 六、验收标准对照

- [x] useNextActions.ts 不再对只支持 POST 的端点发 GET；改用列表端点且参数名正确（`getCitationTracks({ page:1, page_size:1 })`）
- [x] 读取字段与后端实际返回结构一致（`data.tracks`），无"改完 URL 仍恒 false"静默失效（变异 B 证明）
- [x] 浏览器实测登录后仪表盘不再弹 "Method Not Allowed"；同源网关（9290/nginx 拓扑）该请求返回 200（docker logs 读取受环境限制，已用等价证据替代，见第四节 #3）
- [x] citationTrackerViewed 在有/无追踪记录两种情况下均正确（浏览器实测两种分支 + 单测双分支）
- [x] QA 落盘回归用例由红转绿（适配版 4 passed；原始版 2 个自证锚点失效问题见第五节）
- [x] 前端既有测试全绿 **335 passed / 3 skipped** + typecheck RC=0 + 只读 lint RC=0
- [x] 新增测试变异鉴别力验证：变异 A（URL 回归）红 2 条、变异 B（字段回归）红 1 条、还原全绿
- [x] QA 报告未指出其它 GET→POST 位置（报告确认仅仪表盘一处；全仓 grep 仅此一处）
- [x] 提交只包含本任务相关文件，禁 git add . / commit -a / amend

## 七、提交文件清单

```
frontend/src/composables/useNextActions.ts                        （修复）
frontend/src/composables/__tests__/useNextActions.spec.ts          （测试）
backend/tests/integration/test_citation_405_contract.py            （QA 回归用例适配版，见第五节）
workspace/t_e6bc6eea/fix-citation-405.md                           （本文档）
```

## 八、遗留/风险

1. **docker logs 不可读**（OrbStack daemon 对 headless 会话挂起）：nginx access log 的直接文本证据未能抓取，已用 9290 同源拓扑实测 200 + 浏览器端真实链路替代。QA 验收卡（t_08eac8c5）部署后可在固定域名复核 nginx access log。
2. **QA 回归用例适配版合入冲突**：见第五节预警。
3. **与后端缺陷解耦**：QA 报告缺陷 1（PG execute_query 不 commit）与附加缺陷（quota_engine `_db_query_rows` PG 参数绑定 500）属后端卡 `t_f263321b` 范围；其中 quota 缺陷导致 `POST /citation/track` 500，但不影响本卡（列表端点无配额闸）。本卡仅改前端。