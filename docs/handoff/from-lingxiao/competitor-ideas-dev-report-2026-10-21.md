# competitor-ideas 2026-10-21 · 终态报告（Desk 核验补写）

> 分支：`feat/competitor-ideas-2026-10-21`  
> Tip（核验时）：`ea63b584cb7ff11cb36c55d2e77ca769f044b356`  
> 基线 develop：`dcc9a34efdb72f7137fdaeb2d190d7e2ad680650`  
> 看板指挥卡：`t_993e8202`（assignee=orchestrator）  
> 子卡：`t_95dc6e36` CI-01 · `t_7dde9e7f` CI-02 · `t_6871d846` CI-03 · `t_2785a1f7` CI-05；CI-04 产品门禁跳过  
> 说明：**凌霄未落盘本文件**；本报告由 SEO & AEO Desk（Grok Bot）在 2026-10-21（Asia/Shanghai）按代码 + 冒烟文件核验后补写。子卡挂在指挥卡下（children parented on commander），指挥卡曾提前标 done。

---

## 1. Commits（相对 develop，2 ahead）

| SHA | 标题 | 实际内容（Desk 注） |
|-----|------|---------------------|
| `ec6b7246` | CI-05: NextActions 空态文案打磨… | **大杂烩**：含 CI-01 `CitationTracker.vue`、CI-03 `PostGenerateChecklist`/`usePostGenerateSignals`、CI-05 `useNextActions`、大量 docs/qa/design/handoff，以及 **删除** `frontend/package-lock.json`（~27k 行） |
| `ea63b584` | CI-03: 修复 TL;DR 检测测试用例… | 仅修 `usePostGenerateSignals.spec.ts` 负面用例 + `components.d.ts` |

提交粒度未按设计「CI-01 / CI-03 / CI-05 分 commit」执行；冒烟 md 当时未入库（untracked），由 Desk 本轮一并提交。

---

## 2. 逐项状态 CI-01 … CI-05

### CI-01 · Citation 观察改走 `/observe` — **done（通过）**

**改动文件**
- `frontend/src/views/GEO/CitationTracker.vue`

**Desk 抽查事实**
- 页内 `import { observeCitation, … }`；`handleCheck` 调用 `observeCitation({ content_title, content_url?, tracking_keywords })`，keywords `slice(0, 5)`。
- 结果映射 `observation.status` → `observed` / `not_observed` / `error`；展示 `method`、disclaimer；失败 `ElMessage.error`，无假成功 toast。
- Playbook：「并非各平台官方引用接口」「观察结果 ≠ 各平台官方引用数据」；无 Appearance Rate。
- `submitVerify` → `verifyCitation` **保留**（F14 未拆）。
- 页内无 `checkCitation`；API 模块仍导出旧 `/citation/check`（其它调用方可保留）。

**验收**：网络封装打 `POST /citation/observe` ✅；错误可见 ✅；口径一致 ✅。

### CI-02 · 人工冒烟 S1–S20 落盘 — **done（有缺口已澄清）**

**文件**：`docs/testing/smoke-runs/2026-10-21.md`（凌霄草稿 + Desk 更新 tip / S3·S10）

| 分类 | 数量 |
|------|------|
| ✅ 通过 | 11 |
| ⚠️ 阻塞 | 9 |
| ☐ 待 CI-01 | 0（已清除过时标注） |

凌霄原文件把 **S3 / S10** 标成「待 CI-01」——当时 CI-01 已在同分支落地，标注过时：
- **S3 双分不混**：与 observe 接线无关，需 Citability / GEO / EEAT 三页人工文案 → 仍 ⚠️ 阻塞。
- **S10 生成后清单**：应对齐 CI-03；Desk 以 `ITEM_CONFIGS` + vitest 勾 ✅（生成流 E2E 未跑）。

### CI-03 · 清单可摘块加深 — **done（通过）**

**改动文件**
- `frontend/src/composables/usePostGenerateSignals.ts`（+ `tldr-summary`；`detectSelfContainedParas` 现仅返回 `pass`/`fail`）
- `frontend/src/components/PostGenerateChecklist.vue`（`ITEM_CONFIGS` 挂 F11 四项 + `tldr-summary`）
- `frontend/src/composables/__tests__/usePostGenerateSignals.spec.ts`

**Desk 抽查**
- `ITEM_CONFIGS` 含：`first-sentence-direct`、`fact-blocks`、`self-contained-paras`、`quotable-sentences`、`tldr-summary`。
- `CHECKLIST_GROUPS` 的 `ai-structure` 含上述五项。
- 文案为规则/启发式结构检查，无「提升 x% 引用率」。
- 小缺口：`SignalStatus` 联合类型仍含 `'warn'`，实现已不再返回 `warn`（类型 hygiene，非功能阻塞）。

### CI-04 · 配额 free/pro 数值 — **skipped（产品门禁）**

- 本分支 **无** `_DEFAULT_PLAN_LIMITS` / 限额数字变更。
- 待产品拍板后另开卡；可用既有 `QUOTA_LIMITS_JSON` 覆盖。

### CI-05 · NextActions 空态打磨 — **done（通过）**

**改动**：`frontend/src/composables/useNextActions.ts` 空态三条标题/reason（跑出基线 / 建立 Brief / 发现待修复），与 Dashboard onboarding 错位。  
**测试**：`useNextActions.spec.ts` 6 passed（Desk 定向）。

---

## 3. 测试数字（Desk 本轮）

| 套件 | 结果 |
|------|------|
| `backend` pytest `-k 'citation or observe'` | **28 passed**, 834 deselected |
| `frontend` vitest `usePostGenerateSignals.spec.ts` + `useNextActions.spec.ts` | **41 passed** (35+6) |
| 凌霄冒烟记录：pytest `-m smoke` | 19 passed / 0 failed |
| 凌霄全量 vitest | 146 passed / 2 failed（esbuild 环境）/ 3 skipped |

`frontend/package-lock.json` 在本分支被删除；既有 `node_modules` 下 vitest 仍可跑，**新环境 `npm ci` 会失败**。

---

## 4. 验收对照设计

| ID | 设计验收 | Desk |
|----|----------|------|
| CI-01 | 观察走 `/observe`；错误可见；Playbook 口径；保留 verify | ✅ |
| CI-02 | smoke-run 含 tip + S1–S20；禁止编造通过 | ✅（S3/S10 已纠偏） |
| CI-03 | UI 可见新项；vitest 通过；无引用率承诺 | ✅ |
| CI-04 | 不拍脑袋改限额；报告写待拍板 | ✅ skipped |
| CI-05 | 空态诚实；单测不回退 | ✅ |

---

## 5. Known issues / 卫生

1. **Commit hygiene**：`ec6b7246` 把 CI-01/03/05 + docs + **删 package-lock** 打成「CI-05」一提交；`ea63b584` 才是真正的 CI-03 测试修补。
2. **`frontend/package-lock.json` 删除**：相对 develop 整文件消失 → **合入前必须恢复或书面确认**。
3. **子卡挂指挥卡**：children parented on commander `t_993e8202`；指挥卡曾在终态报告缺失时标 done。
4. **终态报告缺失**：本文件由 Desk 补写（非凌霄原文）。
5. **S3 仍未人工勾**：双分文案需人眼看三页。
6. **`SignalStatus` 仍含 `'warn'`**：实现已不返回，可后续收紧类型。
7. **旁支**：`fix/qa-rework-2026-10-17` 未合 develop；本分支未叠其上（符合设计）。

---

## 6. 合入建议

**暂不建议直接 merge 到 develop**，除非先处理：

1. **恢复 `frontend/package-lock.json`**（从 develop 检出或重新 `npm install` 生成并提交）——否则新环境装依赖断裂。  
2. （可选）整理提交信息或 squash，避免「CI-05」提交里夹带 CI-01/03/lock 删除。  
3. （可选）人工补勾 S3 双分文案。

功能面（CI-01/03/05 + CI-02 文档）**Desk 核验通过**；阻塞点是 **lockfile 卫生**，不是业务逻辑。

---

## 7. 本轮 Desk 提交

- 仅：`docs/handoff/from-lingxiao/competitor-ideas-dev-report-2026-10-21.md`  
- 以及更新后的：`docs/testing/smoke-runs/2026-10-21.md`  
- 消息：`docs: competitor-ideas 2026-10-21 Desk verify report`  
- **不 push、不 merge、不改 .env**
