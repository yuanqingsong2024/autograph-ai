# P0-1 WebsiteAudit API 契约对齐报告

## 改动文件清单

- `frontend/src/views/WebsiteAudit/WebsiteAudit.vue`
  - 移除 6 处 `code === 0 || code === 200` 成功判断，依赖 `service` 响应拦截器 resolve/reject。
  - 启动审计用 `res.data.report_id` 构造 `currentAudit`，并将其写入 `currentAudit.id`。
  - 状态、报告、页面详情直接读取 `res.data`。
  - 页面列表读取 `res.data.pages` 与 `res.data.pagination.total`。
  - 历史列表读取 `res.data.reports`。
- `frontend/src/views/WebsiteAudit/__tests__/WebsiteAudit.response-unpack.spec.ts`
  - 新增组件级回归测试，覆盖历史 `reports`、页面 `pages`/分页总数、启动 `report_id` 轮询链路，并验证报告 `fix_categories` 区块可见。
- `workspace/t_p0_1_website_audit_contract/report-P0-1.md`
  - 本交接报告。

未修改后端 API，也未修改 `frontend/src/utils/request.ts`。

## 验收证据

### 1. 移除业务 code 成功判断

命令：

```bash
grep -n "code === 0\|code === 200" frontend/src/views/WebsiteAudit/WebsiteAudit.vue
```

实际输出：无输出，退出码 1（无匹配）。

目标响应读取命令：

```bash
grep -n "res.data\.reports\|res.data\.pages\|res.data\.pagination\.total\|res.data\.report_id\|report.value = res.data\|pageDetail.value = res.data" frontend/src/views/WebsiteAudit/WebsiteAudit.vue
```

实际输出：

```text
570:        id: res.data.report_id,
641:    report.value = res.data;
667:    pages.value = res.data.pages;
668:    pagesTotal.value = res.data.pagination.total;
681:    history.value = res.data.reports;
721:    pageDetail.value = res.data;
```

### 2. 历史读取真实 `reports`

单测命令：

```bash
export PATH="/Users/yuanqingsong/.local/bin:$PATH"
npx vitest run src/views/WebsiteAudit/__tests__/WebsiteAudit.response-unpack.spec.ts
```

实际输出：

```text
Test Files  1 passed (1)
Tests       3 passed (3)
```

其中测试 `读取 data.reports 并渲染历史列表` 使用响应 `{ data: { reports: [historyItem], pagination: ... } }`，断言渲染出 1 个 `.history-item` 和真实 URL。

### 3. 页面读取真实 `pages` 与 `pagination.total`

同一单测实际通过：

```text
✓ 读取 data.pages 和 data.pagination.total
```

测试使用响应 `{ data: { pages: [...], pagination: { total: 9, ... } } }`，通过页面排序交互触发 `loadPages`，断言 `getPages` 使用报告 ID、分页参数正确，并断言页面 URL 渲染到 `.page-row`。

### 4. 启动使用 `report_id`

同一单测实际通过：

```text
✓ 启动后使用 data.report_id 作为轮询 ID
```

测试使用启动响应 `{ data: { report_id: 42, ... } }`，点击真实启动按钮后推进 3000ms 轮询，实际断言：

```text
apiMocks.getStatus 被调用，参数为 42
```

因此 `currentAudit.id` 不会是 `undefined`。

### 5. 报告与 `fix_categories`

`loadReport` 直接赋值 `report.value = res.data`。回归测试的报告 fixture 含 1 个 `fix_categories`，实际断言：

```text
wrapper.find(".fix-categories-card").exists() === true
```

该单测通过，说明解包不会再挡住 `fix_categories` 区块。

### 6. 页面详情

`handlePageRowClick` 直接赋值 `pageDetail.value = res.data` 并打开详情。该路径与报告、状态使用相同拦截器 resolve 约定，未新增业务码分支。

### 7. 有数据时列表不为空

组件级单测实际通过：

```text
Test Files  1 passed (1)
Tests       3 passed (3)
```

历史用例断言 1 个历史项，页面用例断言 1 个页面行。

### 8. 变异测试

变异操作：将生产代码临时改为：

```ts
history.value = res.data.data.items;
```

然后运行相同专项单测，实际结果：

```text
Test Files  1 failed (1)
Tests       2 failed | 1 passed (3)
MUTATION_TEST_EXIT=1
```

失败内容包含：

```text
TypeError: Cannot read properties of undefined (reading 'items')
AssertionError: expected [] to have a length of 1 but got 0
```

随后已恢复为：

```ts
history.value = res.data.reports;
```

恢复后的专项单测再次实际通过 `3 passed`。

### 9. typecheck

环境：

```text
node v22.23.1
/Users/yuanqingsong/.local/bin/node
```

命令：

```bash
export PATH="/Users/yuanqingsong/.local/bin:$PATH"
npm run typecheck
```

实际输出：

```text
> autograph-ai-frontend@1.0.0 typecheck
> vue-tsc --noEmit
```

退出码：`0`。

### 10. 全量前端测试

命令：

```bash
export PATH="/Users/yuanqingsong/.local/bin:$PATH"
npm test
```

实际输出摘要：

```text
Test Files  61 passed (61)
Tests       653 passed | 3 skipped (656)
```

退出码：`0`。运行过程中 jsdom 输出了既有的 `Error: Not implemented: navigation (except hash changes)` 诊断，但不影响测试退出码和通过统计。

## 结论

响应解包已与当前后端统一信封契约对齐：拦截器 resolve 后直接消费 `res.data` 载荷，错误交由 `catch` 处理；启动、状态、报告、页面列表、历史、页面详情六条读取链路已覆盖。专项单测、变异测试和 typecheck 均按上述实际结果完成。
