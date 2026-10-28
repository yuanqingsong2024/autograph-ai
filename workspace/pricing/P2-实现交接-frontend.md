# P2 前端交接说明（任务 J/K/L/M）

> 提交链：`89904c27`（J/L/K 主体）+ `f209d70e`（K 收尾：redirect 纯函数 + 补测 + reset_at 格式化）
> 仓库：`/Volumes/software/new-code/autograph-pricing`（worktree，分支 `feat/saas-pricing-p0`）
> Node：v22.23.1（`~/.local/bin`）；`npm run test` → **20 files / 238 passed / 3 skipped**
> 快照时刻：2026-10-28 08:40 CST；当前 HEAD=`f209d70e`（提交后）

## 一、任务 J —— 契约错误响应两形态兼容（确认 + 断言固化）

**结论：既有实现已满足，无需改代码，本次补源码级断言防回归。**

| 形态 | status | 关键字段 | 前端读取 |
|---|---|---|---|
| 资源总量型 RFC7807 | 403 | 顶层 `error_code` + `detail` + `details` + 顶层 `data` | `data?.data`（顶层） |
| 频次型扁平 | 429 | 顶层 `error_code` + 顶层 `data`（无 `detail`/`details`） | `data?.data`（顶层） |

- `error-handler.ts:433` `quotaData = data?.data || null` —— **统一读顶层 `data`**，无 `details` 容器读取
- **测试判据（f7a5da91，§86.2/§99.3 铁律）**：运行时行为断言为主 —— 429 扁平响应（顶层只有 error_code+data，无 detail/details）喂 `showFriendlyError`，断言通知配额文案全部来自顶层 data（已用 30/30、当前套餐：专业版经 plan_id 映射、升级 href=/pricing?upgrade=pro、无 undefined/null 泄漏）；403 RFC7807 同样从顶层 data 读（顶层 detail 仅作消息来源）；源码断言降级为辅助（相对路径，防重构漂移）
- SERVER_ERROR_CODE_MAP（:376-382）已含 **5 档**：PLAN_QUOTA_EXCEEDED / PLAN_LIMIT_EXCEEDED / PLAN_FREEZED / PLAN_NO_ORG / PLAN_IDENTITY_MISSING
- 429 频次文案 = 频次语义（「本月额度已用完」+ 已用 x/y + 重置）；403 资源型文案 = 资源语义（「资源总量已达上限」+ 升级）—— 文案不可互换已由测试断言固化（P2 用例 3）

## 二、任务 K —— 零鉴权改造的 401/403 前端行为

**改动完成（3 拦截器 + 登录页）**

1. **401 保留 redirect**（零鉴权批 1~3 改造后，未登录访问业务路由 → 401 → 跳登录并回跳）：
   - `frontend/src/api/client.ts:69`
   - `frontend/src/utils/request.ts:100`
   - `frontend/src/utils/api/request.ts:93`
   - 三处均由 `router.push("/login")` 改为 `router.push({ path: "/login", query: { redirect: router.currentRoute.value.fullPath } })`
2. **登录后回跳**：`frontend/src/views/Login.vue` 登录成功后消费 `route.query.redirect`；**仅接受站内绝对路径**（以 `/` 开头且非 `//`，防开放重定向）；无 redirect → 回 `/`（既有行为）
3. **403 不跳登录**：3 个拦截器 403 均走 `showFriendlyError`（不落入 401 分支）—— 跨组织 403 不会跳登录造成死循环 ✅（既有行为，未改）
4. **403 友好提示**：裸 403（无 error_code）→ PERMISSION_DENIED「您没有权限执行此操作」；带 error_code（PLAN_LIMIT_EXCEEDED 等）→ 升级引导 / 联系管理员 / 重新登录（isUpgradeError / isLoginRequired 分流）

## 三、任务 L —— 冻结态（PLAN_FREEZED）UI 表达

**改动完成（文案区分）**

- `error-handler.ts:261-267` PLAN_FREEZED 文案改为：
  > 「您的套餐已冻结：存量数据仍可查看、编辑和删除，但无法新增或发布。升级套餐可解锁全部能力」
- 与 PLAN_LIMIT_EXCEEDED（「您的套餐资源总量已达上限」+「升级套餐以增加资源额度」）**明确区分** —— 冻结态可做「查看/编辑/删除」，超限态无此语义
- 冻结态仍属升级引导（`isUpgradeError` 含 PLAN_FREEZED，:496）—— 升级按钮 `upgrade_url` 缺省 `/pricing`
- 测试断言：`error-handler-p1a.spec.ts` 新增 2 用例 —— 冻结文案含「存量数据仍可查看、编辑和删除」「无法新增或发布」；PLAN_LIMIT_EXCEEDED 文案不漂移

## 四、任务 M —— 配置双源（✅ **已落地：方向甲 = 抽共享模块**，提交 e47a3879）

**方案**（P2 批次3·件4，权威底本 P0.5-路由层改造清单 §5.2）：
- 新建 `frontend/components.config.mjs`（纯 JS ESM）导出 `sharedComponentsOptions`（5 选项：resolvers/dts/exclude RichTextEditor/directoryAsNamespace/collapseSamePrefixes）——**单一事实源**
- `vite.config.mjs`（build）与 `vitest.config.mts`（test）均改 `Components(sharedComponentsOptions)`；AutoImport 的 `ElementPlusResolver` import 保留（不同插件，不属于本项双源）
- 选 `.mjs` 原因：`.mts` 能 import `.mjs`（vitest esbuild 加载 config）；`.mjs` 不能 import `.ts`（Node 原生无转译 TS）

**验收（全部实跑通过，Node v22.23.1）**：
1. `Components({` 内联定义消失 ✅（rg 0 命中）
2. 两处引用 `components.config` = 2 ✅
3. `npm run test`（240 passed / 3 skipped）+ `npm run build`（✓ 6.65s）→ `git diff --stat components.d.ts` = **0 行** ✅
4. **同源反向验证**（关键）：临时改 `collapseSamePrefixes: false` → test → components.d.ts **+10 行 diff**（两处同步生效、无内联残留）→ cp 备份还原 + md5 校验一致（ece02144953d41e78e8a46f2af2ba61b）→ 最终 test+build 后再次 0 diff ✅

**风险规避**：`components.d.ts` 未提交（构建产物，Daniel 1d8a9826 不可动）；`.mjs` 在 frontend/ 根未被 build include 当源码处理（build 实跑验证）。

## 五、测试与验证

```
仓库：/Volumes/software/new-code/autograph-pricing/frontend
node：v22.23.1
npm run test → Test Files 20 passed (20) / Tests 238 passed | 3 skipped (241)
npm run build → ✓ built in 7.40s（f209d70e 验证；89904c27 为 6.45s）
eslint → 0 errors（warnings 均为既有）
components.d.ts → build/test 后均无 diff（构建产物未纳入提交）
```

## 五·A、reset_at 前端处理（PM 裁定甲方案，@backend 已落地）

- @backend 提交 `68c52e1a`（批次2 丁）：`api_response.py` / `main.py` / `resource_quota.py` 已把 `reset_at` 从恒空串改为**真实下月 1 日 ISO 串**
- 前端 `f209d70e` 新增 `formatResetAt()`（error-handler.ts:14-25）：空串/非法值 → `null` 不展示（不吃 `new Date("")`）；ISO 串 → 「M 月 D 日」（本地时区）
- 展示逻辑（:489-493）：`formatResetAt(quotaData.reset_at)` 有值才 push「额度将于 X 月 X 日 重置」
- 测试：ISO 串断言 `额度将于 11 月 1 日 重置`（正则 `额度将于 \d+ 月 \d+ 日 重置`）；空串断言不出现「额度将于」；既有 P1a 断言更新为格式化输出

## 六、git 卫生

- 提交 `89904c27`：显式 add 6 个文件（全属 `frontend/src/**`）；未用 `git add -A`；未 amend
- 未触碰：`backend/**`、`pricing.json`、`scripts/**`、`workspace/pricing/**`（他人文件保持未提交原样）
- 未 push（等指挥官统一推送）

## 七、给下游（@backend / @qa / @orchestrator）

- **@backend**：401 拦截器已支持 redirect 回跳；零鉴权批 1~3 上线后，前端登录态路由行为已就绪，请实跑核销
- **@qa**：冻结态（PLAN_FREEZED）正式用例可断言前端文案含「存量数据仍可查看、编辑和删除，但无法新增或发布」（data-testid 复用既有 upgrade-link）
- **@orchestrator**：任务 J 确认无需改码（断言固化）；任务 K/L 已落地；任务 M 待 @architect 方案