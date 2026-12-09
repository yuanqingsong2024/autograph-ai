# ENV-2 报告 · 前端测试并发 flaky 收口

- 卡片：`t_5e926460`（ENV-2 · 前端测试并发 flaky 收口）
- 目标文件：`frontend/src/views/Dashboard/__tests__/overviewTabNoPromiseText.spec.ts`
- 交付提交：`fed06b2c`（已进入交付分支 `merge/qa-p0-20261209`）
- 状态：✅ 已交付并合入

---

## 1. 现象

Vitest **4.1.11**（CI 权威版本）全量并发跑时，「概览底部成本监控区块渲染出真实标题」用例**偶发失败**：断言 `text` 需含「成本监控」，实际只渲染到 `<Suspense>` 的 fallback 骨架屏。

| 场景 | 结果 |
|---|---|
| 单文件连跑 | 稳定绿 |
| 全量并发跑 | 时绿时红（约 1/4 概率） |

## 2. 根因链

1. `OverviewTab.vue` 用 `defineLazyComponent(() => import("@/components/CostMonitor.vue"))` 异步加载 `CostMonitor`（内部即 `defineAsyncComponent`）。
2. 外层再套一层 `<Suspense>` ⇒ 未 resolve 时渲染 fallback 骨架屏（`el-skeleton`）。
3. 原测试的等待策略是**赌一次固定时长**：`flushPromises()` → `setTimeout(50)` → `flushPromises()`。
4. 单文件跑时动态 import 的 chunk 解析 + 模块求值远快于 50ms ⇒ 通过。
5. 全量并发跑时 CPU 被 82 个测试文件抢占，chunk 解析/模块求值被推迟到 50ms 之后 ⇒ `setTimeout(50)` 返回时 `<Suspense>` 仍停在 fallback ⇒ 断言读不到「成本监控」。

⇒ 缺陷在**测试的等待策略**（固定 sleep 不构成完成条件），不是产品代码缺陷（`OverviewTab.vue` 本轮未被任何 P0 卡改动）。

## 3. 修复

把「赌一次固定 sleep」换成「**轮询到组件真正上屏**」：

- 新增 `waitForAsyncContent(wrapper, marker, timeoutMs = 2000)`：
  - 每轮 `await flushPromises()` 逼出微任务队列；
  - 再 `await new Promise(r => setTimeout(r, 0))` 让出**真实宏任务**，给动态 import 的 chunk 求值机会；
  - 轮询直到 `wrapper.text()` 含目标标记，或超过总超时；
  - 超时则**放行到断言**，由既有断言如实报红（**不掩盖真实缺陷**）。
- 两处固定 sleep 全部替换为 `waitForAsyncContent(wrapper, "成本监控")`。

### ⛔ 断言未被削弱

原有两条断言**原样保留**：

```js
expect(text).toContain("成本监控");
expect(text).not.toContain("[object Promise]");
```

未删除、未改写、未放宽；`OBJECT_ORIGINAL_TEXT`（`[object Promise]` / `[object Object]`）检查完整保留。

## 4. 变异打红鉴别力证据（编排方 2026-12-10 03:19 实测）

| 变异 | 操作 | 全量并发跑 8 次 | 判定 |
|---|---|---|---|
| 修复态（`fed06b2c`） | — | **8/8 全绿**（每次均 `Test Files 82 passed (82)` / `Tests 781 passed \| 3 skipped (784)` / 0 failed） | ✅ |
| 变异态 | 把 `waitForAsyncContent(wrapper, "成本监控")` 还原为原固定 `flushPromises → setTimeout(50) → flushPromises` | **第 1 次、第 6 次失败**（`1 failed \| 780 passed \| 3 skipped`），其余 6 次绿 | ✅ **变异后打红** |

⇒ 该用例对目标 flaky **有鉴别力**：变异后仍绿才叫无鉴别力；本次变异稳定复现失败（2/8），修复后 8/8 全绿。

变异用**精确字符串替换**写入并在测试后**原样还原**（未使用 `git checkout` 丢弃改动）。

## 5. 工具链口径

- 权威环境：Vitest **4.1.11** / Vite **8.2.2**（依 `frontend/package-lock.json` 与 CI 的 `npm ci`）。
- 本机顶层 `frontend/node_modules` 为 Vitest 1.6.1 / Vite 5.4.21，**与 CI 不一致** ⇒ 结论一律以 Vitest 4 为准。
- 权威 node_modules 环境：`/Users/yuanqingsong/.hermes/profiles/orchestrator/cache/scratch/vitest4-check/node_modules`（只读复用，⛔ 不 `npm install` 改动）。
- ⛔ 前端全量必须在**真实 git worktree**内跑：scratch 副本不是 git 仓库，`legalDocs.spec.ts` 的「pm-source 必须受版本控制」守卫必然误报；且其 `frontend/node_modules` 为空目录，`element-plus-icons-coverage.spec.ts` 读 `frontend/node_modules/@element-plus/icons-vue/dist/index.js` 必然 ENOENT。交付 worktree 的 `frontend/node_modules` 已软链到 Vitest 4 的 node_modules，两个伪失败均消失。

## 6. 交付分支最终实测（2026-12-10 03:1x）

| 门禁 | 结果 |
|---|---|
| Vitest 4.1.11 全量（真实 worktree） | **82 files / 781 passed / 3 skipped / 0 failed** |
| `vue-tsc --noEmit` | **0 错** |

## 7. 遗留

- 无。本卡不涉及产品代码变更，无生产风险面。
