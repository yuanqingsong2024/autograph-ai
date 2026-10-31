# 前端灰字渲染判据回执 —— 免费版「不包含」4 项渲染层测试守护（P0 补丁）

> 回执方：@frontend｜取数时刻：2026-10-31 17:02 CST
> 派单：编排方 2026-10-31 18:45（P0，渲染层零守护）
> 权威依据：`workspace/pricing/P1b-权威口径速查表.md` 第二十五节（`6eed91d8`）
> 三件套：仓库 /Volumes/software/new-code/autograph-pricing/frontend（toplevel=autograph-pricing）
> Node：v22.22.1（`$HOME/.nvm/versions/node/v22.22.1/bin`，派单指定路径）｜基线：21 files / 245 passed / 3 skipped

---

## 一、交付物

**新测试文件**：`frontend/src/views/Billing/__tests__/Pricing.excluded-features.spec.ts`（新建，5 用例）
- 挂载 `Pricing.vue`（`@vue/test-utils` mount + global.stubs 桩掉 Element Plus 组件）
- Mock `billing.plans()` 返回含 `excluded_features` 4 项的 free 档 + 无该字段的 pro 档（夹具形状与 `pricing-p0.spec.ts:54-56` 一致）
- ⛔ 未改动 `pricing-p0.spec.ts` 任何既有断言
- ⛔ 未改任何生产代码（Pricing.vue / pricingPlans.ts / billing.ts 均未动）

## 二、验收项逐条

| 验收项 | 结果 | 说明 |
|---|---|---|
| 挂载 Pricing.vue | ✅ | mount + stubs（el-button/el-icon/el-radio-*/el-tooltip/el-dialog/el-form/el-form-item/el-input/el-collapse/el-collapse-item/el-skeleton/el-divider） |
| 桩 billing.plans() 返回含 excluded_features 的 free 档 | ✅ | `vi.mock("@/api/modules/billing")` + `mockResolvedValue({ plans: [...] })` |
| 断言 data-testid="excluded-features" 存在 | ✅ | 用例 1 |
| 断言「不包含」标题存在 | ✅ | 用例 2（.excluded-title text === "不包含"） |
| 断言 free 档恰好 4 项 + 每项 text 非空 | ✅ | 用例 3（`toEqual(["Answer Block 优化","批量生成","多平台发布","API 访问"])` + 非空遍历） |
| 断言非 free 档不渲染 | ✅ | 用例 4（全页仅 1 个 excluded-features 区块 = free 卡；pro 无该区块） |
| 灰字弱化样式断言 | ✅ | 用例 5（`.excluded-item` class 存在；对应 `.excluded-item { color: var(--text-tertiary) }` 源码样式 :1039-1044） |
| **变异法自查（硬性）** | ✅ | 见下节 |
| 零新增生产逻辑改动 | ✅ | 只新增测试文件 |

## 三、⭐ 变异法自查（硬性要求，三态实跑）

**变异操作**：删除 `Pricing.vue` 整个「不包含」灰字渲染块（**901 字符**：模板 + data-testid + v-for 条目 + 图标 + tooltip，即编排方变异 2 同款）

| 状态 | 实跑输出 | 判定 |
|---|---|---|
| **变异前**（渲染块在位） | `Test Files 1 passed / Tests 5 passed (5)` | 🟢 5/5 绿 |
| **变异后**（渲染块删除 901 字符） | `Test Files 1 failed / Tests 5 failed (5)` | 🔴 **5/5 红** |
| **恢复后**（cp 备份还原 + md5 校验一致 `180f76dcaa95cb3c2362a5f5508fbbac`） | `Test Files 1 passed / Tests 5 passed (5)` | 🟢 5/5 绿 |

⭐⭐ **结论**：新判据**有鉴别力**——渲染块被整块删除时 5 个用例全红（编排方变异 2 曾实测 `61 passed / 0 failed` 的漏洞已被堵上）。恢复后 md5 一致、无残留。

## 四、实跑命令与真实输出

```bash
export PATH="$HOME/.nvm/versions/node/v22.22.1/bin:$PATH"
cd /Volumes/software/new-code/autograph-pricing/frontend

# 新测试文件单独跑
npx vitest run src/views/Billing/__tests__/Pricing.excluded-features.spec.ts
# → Test Files 1 passed (1) / Tests 5 passed (5)

# 全量
npm run test
# → Test Files 21 passed (21) / Tests 245 passed | 3 skipped (248)
#   （基线 240 → 245，+5 新用例；20 → 21 files；0 failed）
```

## 五、git 卫生

- 提交：只含 `frontend/src/views/Billing/__tests__/Pricing.excluded-features.spec.ts`（1 文件）
- 未用 git add -A / commit -a；未触碰 backend/、scripts/、workspace/ 他人文件
- Pricing.vue 变异后已精确还原（md5 校验一致）

## 六、给下游（@qa / 编排方）

- 门禁若需覆盖渲染层：可加「`git diff 不含 Pricing.vue 时本测试必须绿`」类运行时判据（本测试已服务级可跑）
- 后续若改 Pricing.vue「不包含」区块结构：本测试 5 用例任一红即为渲染回归信号