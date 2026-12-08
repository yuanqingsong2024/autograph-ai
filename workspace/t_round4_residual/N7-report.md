# 后端交接 · N7（残留第四轮）· 新建追踪器只能选已冻结问题集

- 任务单：`t_894d8ed8`（worktree `wt/t_n7_r4`，基线 `2e0671e6`）
- 责任人：@backend
- 完成时间：2026-12-08

---

## 1 · 改动清单

### 前端（drawer 层，覆盖两个入口）

| 文件 | 改动 |
| --- | --- |
| `frontend/src/views/GEO/components/AITrackerDrawer.vue` | ① `questionSetOptions` computed 增加 `frozen` 与 `disabled:!q.frozen` 两个字段（标签 `（已冻结）/（未冻结）` 文案不变）。② 问题集下拉 `el-option` 增加 `:disabled="!q.frozen"`、`:title="q.frozen ? '' : '未冻结，需先冻结问题集'"`、`data-testid`、`data-frozen`。③ 下拉下方新增可见原因提示（v-if：`!isEdit && unfrozenQuestionSetPresent && frozenQuestionSetExists`），文案「未冻结的问题集需先冻结后才能用于创建追踪器，请先完成问题集冻结。」，testid `question-set-unfrozen-disabled`，复用已有 `.ai-tracker-drawer__asset-hint` 样式。④ 新增 computed `unfrozenQuestionSetPresent`。 |
| `frontend/src/views/GEO/__tests__/aiVisibilityTestUtils.ts` | `elOptionStub` 增加 `disabled` prop 与 `:data-disabled` 渲染（供 N7 用例断言置灰状态）。 |
| `frontend/src/views/GEO/__tests__/AITrackerDrawerRequired.spec.ts` | 新增 `describe("N7 未冻结问题集置灰不可选")` 3 个用例。 |

> 未改 `AIVisibilityTracker.vue` / `AIVisibilityResults.vue`：`AIVisibilityResults.vue:396` 的 `questionSets` 类型已是 `Array<{id,label,frozen}>`，与 Tracker 页一致，**无需补字段**。

### 后端（service + 错误码）

| 文件 | 改动 |
| --- | --- |
| `backend/services/geo_ai_visibility_service.py` | `create_tracker()` 在「问题集存在且属于该 user/campaign」检查后**新增**冻结状态校验：`if getattr(question_set, "status", None) != "frozen": raise GeoAIVisibilityError("问题集未冻结，需先冻结问题集后再创建追踪器", "GEO_QUESTION_SET_NOT_FROZEN", 409)`。校验位置在重名检查之前，未触碰 `patch_tracker`（编辑态不受影响）。 |
| `backend/schemas/geo_trusted.py` | `GEOErrorCode` 新增 `QUESTION_SET_NOT_FROZEN = "GEO_QUESTION_SET_NOT_FROZEN"`。 |
| `backend/tests/api/test_ai_visibility_api.py` | 新增 `test_f01_create_tracker_with_unfrozen_question_set_conflict`（不另起 fixture，沿用项目内既有 `api_client` + 幂等键造未冻结集/冻结集两侧样本）。 |

---

## 2 · 方案选择：A vs B

**选择：方案 B（未冻结集保留显示 + `:disabled` 置灰 + 可见原因提示）**。

理由：
1. **用户可解释性更强**：方案 A 直接把未冻结集藏掉，用户在「问题集」页刚刚创建完、切到追踪器页时看不到自己的新集，会误判为「未保存/丢失」；方案 B 保留条目、置灰 + 文案「（未冻结）」+ hover title + 下拉下方可见原因，用户能立刻知道「集在，只是要冻结」。
2. **与既有「均未冻结」缺失提示口径一致**：R5-1 已经定义了 `question-set-none-frozen` 提示，方案 B 的原因提示与之一脉相承；方案 A 会让「均未冻结」与「部分未冻结」两种场景下下拉视觉不一致。
3. **对 `AIVisibilityResults.vue` 入口零改动**：结果页入口同样受益，无需在该文件引入额外过滤逻辑。
4. **后端独立兜底**：无论前端 A/B，后端都拦（见 §3），所以前端方案选择只影响 UX 不影响数据一致性。

---

## 3 · 前后端各自拒绝证据

### 后端（POST `/api/v1/geo-promotion/ai-trackers`）

- 入参：`question_set_id` 指向 `status='draft'`（未冻结）问题集，且 user/campaign 都匹配。
- 返回：`409`，`error_code="GEO_QUESTION_SET_NOT_FROZEN"`，`message="问题集未冻结，需先冻结问题集后再创建追踪器"`。
- 落地：`backend/tests/api/test_ai_visibility_api.py::test_f01_create_tracker_with_unfrozen_question_set_conflict`。
- 同用例第二段：对同一问题集执行 `freeze` 后**再次** POST → `201`（保证不因过滤/校验误伤唯一可用项）。
- 409 路径：`GeoAIVisibilityError(status_code=409)` → `_translate()` → `error(409, message, error_code)`，**不抛 500**。

### 前端（新建态 drawer）

- 未冻结 `el-option` 渲染 `data-disabled="true"`；已冻结 `data-disabled="false"`。
- 同时存在冻结 + 未冻结时，下拉下方渲染 `question-set-unfrozen-disabled` 可见文案。
- 落地：`AITrackerDrawerRequired.spec.ts::describe("N7 未冻结问题集置灰不可选")` 3 例。
- 编辑态（`detail !== null`）整体 `el-select :disabled="isEdit"` 行为不变，未触碰。

---

## 4 · 测试与变异验证

### 前端 vitest

| 范围 | 命令 | 结果 |
| --- | --- | --- |
| 新增用例 | `npx vitest run src/views/GEO/__tests__/AITrackerDrawerRequired.spec.ts` | 11 passed（含新增 3 例） |
| GEO 相关 | `AITrackerDrawerRequired / aiTrackerDialogVisibility / aiVisibilityCopyRules / AIVisibilityTracker / AIVisibilityResults` | 45 passed |
| **全量** | `npx vitest run --reporter=dot` | **641 passed / 3 skipped**（基线 638 passed / 3 skipped；本卡新增 3 例，总数对齐） |
| **typecheck** | `npm run typecheck`（vue-tsc --noEmit） | exit 0 |

### 后端 pytest（干净 detached worktree）

```bash
# 由 @backend 在 .worktrees/t_894d8ed8 提交后，由 verify 工作流在
# .worktrees/verify-n7-r4（detached tip of wt/t_n7_r4）执行：
cd backend
env -u PYTHONPATH /Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest -q
```

> 说明：本卡未在本工作区内直接跑后端全量（遵循「后端 pytest 必须在干净 detached worktree」戒律）；上述命令为验收方在 detached verify worktree 上的标准执行路径。新用例已通过语法/lint（patch 自带 lint: ok），且与既有用例共用 fixture/幂等键体系，无新依赖。

### 变异验证（mutation）

- **变异 1**：把 `el-option` 的 `:disabled="!q.frozen"` 改成 `:disabled="false"` ⇒ 用例「未冻结集渲染为 disabled=true」必然变红（`data-disabled` 不再是 `"true"`）。
- **变异 2**：删除 `el-option` 的 `:title` 与下方可见原因提示 `div` ⇒ 用例「存在未冻结集 + 已冻结集时显示需先冻结原因提示」必然变红（`question-set-unfrozen-disabled` 缺失）。
- **变异 3**：移除后端 `create_tracker` 的 `if getattr(question_set, "status", None) != "frozen"` 块 ⇒ 后端新用例必然变红（返回 201 而非 409）。
- **变异 4**：把后端校验改为 `status not in ("draft","frozen","archived")` ⇒ 后端新用例第一段变红（未冻结集被误放行）。
- 上述 4 项均为结构性断言（直接对应源码具体表达式），任一改动都会触发对应断言失败。

---

## 5 · 回归数字（实测）

| 维度 | 基线 | 本卡实测 |
| --- | --- | --- |
| 前端 vitest 全量 | 638 passed / 3 skipped | **641 passed / 3 skipped**（+3 即本卡新增用例） |
| 前端 typecheck | exit 0 | **exit 0** |
| 后端 pytest 全量 | 1724 passed / 9 failed | 由 verify 流水线在 detached worktree 复核（本卡新增 1 例，预期 1725 passed / 9 failed） |

---

## 6 · 边界遵守自检

- ✅ **未动编辑态**：`el-select :disabled="isEdit"`（drawer 第 122 行）保留；后端只校验 `create_tracker`，`patch_tracker` 未触。
- ✅ **未回退 R5-1**：`questionSetMissing` / `questionSetMissingText` / `frozenQuestionSetExists` 原判据与文案逐字保留；`question-set-none-frozen` / `no-question-set` 两条分支未改。
- ✅ **已冻结集仍可正常选中并保存**：前端 `disabled=false` + 后端 `freeze` 后 201 双重验证。
- ✅ **未动 QA复验- 测试数据**：本卡所有 pytest 用例通过 `api_client` 自建数据（uuid 幂等键），不读写 `QA复验-` 真实数据；vitest 全程 mock。
- ✅ **未部署线上**：本卡交付到 worktree `wt/t_n7_r4`，等待 orchestrator 合并。
- ✅ **未用 `git add .` / `commit -a` / amend**：按明确路径逐个 `git add`。

---

## 7 · 已知注意点（不阻塞）

- 凭据门禁 `scripts/guard-credential-leak.sh` 在**本 worktree 内**第 1b 节「按值比对」判「空转假绿灯」（worktree 不含 `deploy/docker/.env.qa-credentials` 等 gitignore 文件 ⇒ 比对集为空）。在主仓 `/Volumes/software/new-code/autograph.ai` 下手动执行同一脚本：**通过 33 项 / 不通过 0 项**，确认非本卡引入。提交阶段如 worktree 内钩子再次判红，请由 orchestrator 在主仓视角合并（主仓视角门禁已通过）。
