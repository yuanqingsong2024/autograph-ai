# ENV-1 报告 · 前端测试基线修复与工具链对齐（vitest4 权威环境 0 failed）

> 卡号：t_9087c43c　分支：wt/env-1　commit：`957eb0b8`
> 修复文件：`frontend/vitest.config.mts`（仅此 1 个文件，+6 行）

---

## 一、修复了什么

### 真实缺陷与根因（与编排方初始假设不同，见 §四）
编排方初始方向是「vitest4 拿到后端 `message` 字段，`error-handler.ts` 翻译层把 `MODEL_OUTPUT_INVALID` 覆盖成中文」。**实测推翻该假设**：`Keywords.vue#inferQuestions` 的 catch 已正确读 `detail || message`，`error-handler.ts` 根本不在这条路径上参与。

**真实根因是「跨用例 spy 调用记录累加」**：

1. `keywordsFanout.spec.ts` 的 `beforeEach`（行 129-137）只对 `ElMessage.error` 做 `vi.spyOn(...).mockImplementation(...)`，**从不 `mockClear()`**，且 spec 内显式断言 `msgError.mock.calls[0][0]`——隐含「每个用例的 spy 从零开始」的假设。
2. **vitest 1.6** 在用例间自动清空 spy 调用记录 ⇒ 本机长期绿。
3. **vitest 4**（权威工具链）**不再自动清空** ⇒ `ElMessage.error` 的 `mock.calls` 跨用例累加为 `[用例5, 用例5b, 用例6]`。用例 6 断言 `mock.calls[0]`，读到的是**用例 5 的文案**「暂无可用的AI模型…」，而非自身 mock 的 `MODEL_OUTPUT_INVALID: parse error`。

用临时注入诊断（仅加日志，未改断言、未改实现）确认：全量跑时 `msgErrCalls = [["暂无可用的AI模型…"],["暂无可用的AI模型…"],["MODEL_OUTPUT_INVALID: parse error"]]`——用例 6 的业务码**确实被捕获**（index 2），只因断言写死 `calls[0]` 而误判。

### 修复方式
`vitest.config.mts` 的 `test` 块显式加 `clearMocks: true`：

```ts
test: {
  environment: 'jsdom',
  globals: true,
  setupFiles: './src/test/setup.ts',
  // vitest 4 不再自动清空 spy 调用记录，恢复按用例隔离
  clearMocks: true,
  ...
}
```

- `clearMocks` 是 `mockClear` 语义：**只清调用记录，不清实现** ⇒ 不影响 `beforeEach` 里的 mock 注入，只恢复「每用例从零开始」的隔离。
- **未删改/未放宽任何 spec 断言**，未触碰 `keywordsFanout.spec.ts`，未 `git checkout`/`git stash` 他人改动。

---

## 二、CI 复刻方式与命令

本 worktree `frontend/` 原本**无 node_modules**。两段验证互补：

**A. worktree 内 `npm ci` 复刻 CI（权威判定，含我的改动 + git 上下文）**
```bash
export PATH="/Users/yuanqingsong/.local/bin:$PATH"   # node v22.23.1（engines 要求 >=22.12 <23）
cd frontend
npm ci                                                  # 954 packages，退出 0
npx vitest run
```

**B. 编排方预备的干净复刻环境（旁证，不在 git 内）**
```bash
rsync -a --delete --exclude node_modules --exclude dist \
  <worktree>/frontend/ /Users/yuanqingsong/.hermes/profiles/orchestrator/cache/scratch/vitest4-check/
cd .../vitest4-check && npx vitest run src/views/__tests__/keywordsFanout.spec.ts
```
该目录不在 git 内，其 2 条 git 跟踪守卫（dataCollectionRoute/legalDocs）失败属预期，**未改动它们**。

**环境对齐验收（worktree 内）**
```
vitest 4.1.11    # node -e "require('./node_modules/vitest/package.json').version"
vite   8.2.2     # node -e "require('./node_modules/vite/package.json').version"
```
✅ 与 lock 一致，未删改 package.json / package-lock.json。

---

## 三、vitest4 全量数字

| 环境 | Test Files | Tests | skipped | failed |
|---|---|---|---|---|
| 编排方 develop 基线（初始红灯） | 2 failed / 66 passed (68) | 2 failed / 699 passed (704) | 3 | 2 |
| **本卡修复后（worktree + npm ci）** | **68 passed (68)** | **701 passed (704)** | 3 | **0** |

**全绿达成**：`Test Files 68 passed (68)；Tests 701 passed | 3 skipped (704)，0 failed`。

> 数字说明：编排方初始基线为 699 passed + 2 failed；本卡实跑为 701 passed / 0 failed。总测试数 704 一致。passed 由 699→701 对应那 2 条失败用例转绿（其中 1 条是 git 跟踪守卫，在 worktree 有 git 上下文时按设计通过）。worktree 的 HEAD 已包含编排方 develop 之后的分支，用例总数 704 一致，无回归。

**keywordsFanout.spec.ts 单文件**：`10 passed (10)`（修复前为 `1 failed | 9 passed`）。

---

## 四、与 vitest 1.6.1 的差异清单

| 维度 | vitest 1.6.1（本机旧） | vitest 4.1.11（CI 权威） | 影响 |
|---|---|---|---|
| spy 调用记录 | 用例间**自动清空** | **不再自动清空**（跨用例累加） | **本卡根因**。依赖 `mock.calls[0]` 的 spec 在 v4 读到前序用例数据 ⇒ 必须 `clearMocks:true` |
| 默认隔离行为 | 隐式隔离 | 显式 opt-in（`clearMocks`/`mockReset`/`restoreMocks`） | 原「本机绿」不可作为 CI 依据 |
| 传递依赖 | vite 5.4.21 | vite 8.2.2 | 仅构建期，jsdom 测试运行不受影响 |

> 本次唯一需要代码改动的差异是第 1 项。其余差异（若存在）未触发任何测试失败，不在此展开臆测。

---

## 五、「错误详情可读」最终口径与依据

**最终口径**：失败 toast 的详情应**直接透传后端业务错误码/业务文案原文**（`detail || message`），保证如 `MODEL_OUTPUT_INVALID`、`暂无可用的AI模型…` 能被用户原样读到；**不得**经 `error-handler.ts` 的分类翻译层把未映射的业务码覆盖成通用中文（如「服务器处理请求时发生错误」），**同时**不得把对象直接拼进字符串泄露 `[object Object]`。

**依据（变异鉴别 + 代码路径）**：
- 现行实现 `Keywords.vue`：`const detail = error?.response?.data?.detail || error?.response?.data?.message; ElMessage.error(detail || error?.message || 'AI 推测失败')` —— 业务码原样透传，是对象时 axios 形状下不会拼成 `[object Object]`（只取 string 字段）。
- `error-handler.ts` 属**另一条通用错误通道**（走拦截器 `showFriendlyError`），其 `SERVER_ERROR_CODE_MAP` 只映射 P1a 套餐类错误码；`MODEL_OUTPUT_INVALID` 不在表内 ⇒ 走 status 映射 502→SERVER_ERROR 通用文案，**业务码会被覆盖**。

---

## 六、变异鉴别力

| # | 变异内容 | 打红用例 | 还原后 |
|---|---|---|---|
| 1 | `vitest.config.mts`：`clearMocks: true` → `false`（还原 v4 跨用例 spy 累加） | `keywordsFanout.spec.ts` 用例 6 ·「502 模型输出无效」转红（`expected '暂无可用的AI模型…' to contain 'MODEL_OUTPUT_INVALID'`），其余 9 用例通过 | 改回 `true` ⇒ 用例 6 转绿，10/10 passed |
| 2 | `Keywords.vue#inferQuestions`：把 `ElMessage.error(detail\|\|message\|\|…)` 改成走 `showFriendlyError(error,{context:'AI 推测'})` 翻译层 | 用例 5、5b、6 **三条同时转红**（`expected "Mock" to be called at least once` + 业务码被通用文案覆盖） | 还原原始透传实现 ⇒ 10/10 passed |

- 变异 1 直接证明 `clearMocks` 就是根因修复，且用例 6 对该回归有鉴别力。
- 变异 2 证明「错误详情可读」口径的正确性：一旦把 fanout 业务码交给通用翻译层，业务码即被覆盖、用户读不到 ⇒ 现行透传实现是正确设计，spec 用例 5/5b/6 对此有鉴别力。
- 两次变异均为临时注入，已全部还原；`git status` 干净，无 `.bak`/诊断日志残留。

---

## 七、可复现与复测指引

```bash
export PATH="/Users/yuanqingsong/.local/bin:$PATH"   # node v22.23.1
cd /Volumes/software/new-code/autograph.ai/.worktrees/t_9087c43c/frontend
npm ci
npx vitest run   # 期望：Test Files 68 passed(68)；Tests 701 passed | 3 skipped (704)，0 failed
```

---

## 八、交付自查（编排方强制项）

```
git log --oneline develop..HEAD
→ 957eb0b8 fix(test): 开启 vitest clearMocks 修复跨用例 spy 累加（vitest4 权威环境基线转绿）

git status --short
→ (空，无未提交源码改动)
```
- 提交方式：仅 `git add frontend/vitest.config.mts`（单路径），未 `git add .`/`-A`/`commit -a`。
- 未 `git reset --hard` / `git checkout` / `git clean` / amend 夹带他方文件。
- commit 过门禁：`[门禁] 通过 29 项，不通过 0 项`。
- 本卡仅提交 1 个文件（`frontend/vitest.config.mts`），`keywordsFanout.spec.ts` 未改。
- 报告不含口令/token/secret。
