# ACP-03 前端实现报告：免费档 citation_check 平台单选

- **日期**：2026-11-04
- **分支**：`feat/citation-check-single-platform-20261104-frontend`
- **基点**：`github/develop@52de98d68b058933ae45b0f8c6d9355547d8532e`
- **实现提交**：`123bd8d41c2e3773cc9c599fd2bf90a824ddf083`
- **设计契约**：`/Volumes/software/new-code/autograph-acp-backend/docs/design/architecture-citation-check-single-platform-2026-11-04.md`

## 1. 改动文件清单

1. `frontend/src/views/GEO/CitationTracker.vue`
   - 引入 `useSeoStore`，`planName` 仅用于 UI 形态判断；后端仍负责真正权限强制。
   - 检测入口从 `observeCitation` 切换为 `checkCitation`（ADR-002）。
   - 免费档使用 5 选 1 radio 单选，默认 `perplexity`。
   - 付费档使用多选，空数组表示全平台，保留原有付费能力。
   - 增加「升级可全平台」提示。
   - 支持 `/citation/check` 单平台 `data` 和全平台 `results` 两种响应结构。
   - 展示 `total_platforms_checked` 与 `tier_applied`。
2. `frontend/src/api/modules/citationTracker.ts`
   - `checkCitation` 请求类型增加 `platforms?: string[]`。
   - 补充 `CitationCheckSingleData`、`CitationCheckAllData`、`CitationCheckResponse` 等严格类型。
   - 补充 `total_platforms_checked`、`effective_platforms`、`tier_applied` 字段。
3. `frontend/src/views/GEO/citationPlatforms.ts`
   - 新增与后端 ADR-001 一致的免费档白名单：`perplexity`、`youcom`、`phind`、`kimi`、`metaso`。
   - 默认平台为 `perplexity`。
   - 当前 ACP-02 尚未下发 `tier.allowed_platforms`，因此暂用本地契约白名单；后端字段落地后应改为直接消费该字段。
4. `frontend/src/views/GEO/__tests__/citationPlatformTier.spec.ts`
   - 新增 8 个 Vitest 用例，覆盖免费档单选、默认值、升级提示、提交参数、平台切换，以及付费档多选、全平台、子集能力。

`git status` 在实现提交前仅包含上述 4 个文件；未修改后端、配额数值或设计文档。

## 2. free / paid 实际 UI 差异

### free

- 平台控件为 radio 单选，固定 5 项：Perplexity、You.com、Phind、Kimi、秘塔搜索。
- 默认选中 `perplexity`。
- 显示「免费档每次仅检测 1 个平台，升级可全平台」提示。
- 点击检测提交 `platforms: [selectedPlatform]`，平台始终只有 1 个。
- 同时携带契约中的兼容字段 `platform: selectedPlatform`，用于 ACP-02 尚未上线期间兼容旧后端；新后端按 `platforms` 优先解析。

### paid

- 平台控件为多选。
- 不选择平台时提交 `platforms: []`，按设计契约等同不传，后端执行全平台扫描（活路径为 14 个平台）。
- 可选择任意子集并提交该子集。
- 不显示免费档升级提示。

## 3. 提交参数与后端契约对照

设计文档 §4.1 定义：

- 免费档：`platforms` 为空/未传时后端默认为 `perplexity`；长度大于 1 时后端返回 `400 FREE_TIER_SINGLE_PLATFORM`。
- 付费档：不传或传空列表为全平台；传非空列表为指定子集。
- 字段名使用 `platforms`，与契约逐字一致。
- 前端不自行裁剪多平台错误；后端错误 detail 为字符串或 `{error_code, message}` 时，前端展示后端文案。

注意：当前 ACP-02 后端实现尚未合入本分支。前端已保留 `platform` 兼容字段，使旧后端在免费请求中仍能按单平台执行；`platforms`、新增响应字段及后端档位强制需等待 ACP-02 合入后完整生效。

## 4. 验证结果

### 依赖安装

在 Node `v22.22.1` 下执行 `npm ci` 成功：

```text
added 954 packages, and audited 955 packages in 6m
39 vulnerabilities (3 low, 21 moderate, 13 high, 2 critical)
```

未修改 lockfile。

### Vitest

按任务指定命令执行：

```bash
cd /Volumes/software/new-code/autograph-acp-frontend/frontend
export PATH="$HOME/.nvm/versions/node/v22.22.1/bin:$PATH"
npm run test
```

真实结果：

```text
Test Files  22 passed (22)
Tests       257 passed | 3 skipped (260)
Duration    22.09s
```

新增测试文件单独执行结果：

```text
Test Files  1 passed (1)
Tests       8 passed (8)
```

运行期间存在既有 jsdom 提示 `Error: Not implemented: navigation (except hash changes)`，未导致测试失败。

### TypeScript 类型检查

按任务指定命令执行：

```bash
cd /Volumes/software/new-code/autograph-acp-frontend/frontend
export PATH="$HOME/.nvm/versions/node/v22.22.1/bin:$PATH"
npm run typecheck
```

真实结果：命令退出码为 2，报告 24 个既有 TypeScript 错误。改动前基线同样为 24 个错误，且通过逐条比较错误集合确认：

```text
错误总数（基线）：24
错误总数（改后）：24
CitationTracker.vue / citationTracker.ts / citationPlatforms.ts / citationPlatformTier.spec.ts 相关错误：0
错误集合与基线完全一致（无新增无消失）
```

因此本次改动未引入新的 typecheck 错误，但仓库整体 `npm run typecheck` 尚未达到零错误。

### 测试鉴别力

临时将免费档 radio 单选改为不渲染，并临时隐藏升级提示后执行专项测试：

```text
Tests  2 failed | 6 passed (8)
```

恢复实现后专项测试恢复为 `8 passed`，证明单选与升级提示断言能够捕获对应回归。

## 5. PR

- **PR**：https://github.com/yuanqingsong2024/autograph-ai/pull/2
- **状态**：OPEN
- **base**：`develop`
- **head**：`feat/citation-check-single-platform-20261104-frontend`
- **tip SHA**：`123bd8d41c2e3773cc9c599fd2bf90a824ddf083`
- **未合并 develop/main**。

`github/develop` tip 在实现期间保持 `52de98d68b058933ae45b0f8c6d9355547d8532e`，无需 rebase。

## 6. 下游指引

- 等 ACP-02 后端合入后，确认 `/citation/check` 接受 `platforms` 并返回三项新增字段。
- 确认 `/citation/platforms` 下发 `tier.allowed_platforms` 后，将 `citationPlatforms.ts` 的本地白名单替换为后端字段消费；当前本地白名单严格遵循 ACP-01 契约。
- QA 应按 free/pro 两种档位实际回归 UI、请求 payload、单平台/全平台响应映射及后端 400 错误文案。
