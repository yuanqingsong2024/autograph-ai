# 后端交接 - N5-2（残留第四轮）· 冻结问题集报「内容完全相同」—— 定性结论 + 报错文案指名冲突集

任务卡：t_1982e060 · 分支 `wt/t_n52_r4`（基线 `2e0671e6`）

## ① 定性结论（放最前）

**结论：预期业务规则 ——「同一 Campaign 下不允许存在两个内容完全相同的问题集」应当保留，409 是正确行为。**

论证：

1. **`set_hash` 表达的是「内容身份」而非「对象身份」。** `set_hash = sha256(canonical{locale, [question_hash…]})`（`backend/services/geo_question_service.py:129-135`），内容完全相同 ⇒ 哈希相同。唯一约束 `uq_question_set_hash (user_id, campaign_id, set_hash)`（`backend/models/geo_trusted_models.py:362`）表达的正是「同 user 同 campaign 内，内容身份唯一」。
2. **产品语义上，内容重复的问题集无独立价值。** 问题集冻结后被 GEO 追踪器（AITracker）/ 采样运行绑定，作为「可见度诊断的一次基线快照」。两个内容完全相同的已冻结集在下游是不可区分的——追踪器绑哪个都得到同一批问题的同一批诊断结论，徒增列表噪音、误导用户以为「有两份不同基线」。
3. **草稿期不拦、冻结期才拦，是刻意的宽松设计。** 草稿集 `set_hash` 为 NULL ⇒ 草稿与已冻结集在 DB 层不冲突。用户可以自由新建草稿、复制草稿做实验；只有当他要把一份**内容与已有已冻结集完全相同**的草稿转正（冻结）时才被拦。这一步正是「内容即将成为正式基线快照」的临界点，在此拦截语义最准确。
4. **成本对比。** 保留约束 ⇒ 本次仅需改文案（已在第三轮把 500 修成 409 的基础上）。取消约束 ⇒ 需正规 Alembic revision 放宽唯一索引 + 历史数据影响评估 + 回滚步骤，且要重新定义「内容重复集在下游如何区分」，风险与工作量显著更高，而产品收益为负（见第 2 点）。故保留。

⇒ 冻结内容重复集 ⇒ **409 + `GEO_QUESTION_SET_HASH_CONFLICT` 是正确行为**，本次不动约束，只把文案改到**指名冲突对象**。

## ② 改动清单

| 文件 | 改动 |
|---|---|
| `backend/repositories/geo_question_set_repository.py` | `_raise_hash_conflict()` 在 rollback 后**查询冲突集**（同 user + 同 campaign + 同 `set_hash` 且非本集，按版本升序取最早创建者），把报错文案从「当前 Campaign 下已存在内容完全相同的问题集…」改为**指名冲突集名称 + 版本 + 编号**的可执行提示。日志去掉 `set_hash` 整串，改记 `conflict_set_id`（避免哈希身份泄露到日志）。兜底分支保留无名称的通用提示（并发窗口下冲突集被删时）。 |
| `backend/tests/api/test_geo_question_set_freeze_conflict.py` | `test_duplicate_content_freeze_returns_409_not_500` 增加变异验证锚点断言：message 必含冲突集名称「问题集A」、必含「版本 1」、必含「内容完全相同」、必含可执行建议；并断言 `set_hash` 整串不出现在文案中。 |
| `frontend/src/views/GEO/__tests__/freezeConflictMessage.spec.ts`（新增） | 前端展示契约测试：断言 axios 拦截器 → `showFriendlyError` 把后端 message **全文**渲染到通知（含冲突集名称 + 版本），不回退 axios 英文 / 「服务器错误」，且 `set_hash` 不整串出现。 |

**未改前端业务逻辑。** `DiagnosisWorkspace.vue` 的 `freezeQuestionSet()` 现有实现已正确：`extractBackendMessage(err)` 优先取后端中文 message，且 409 的展示由 axios 拦截器 `showFriendlyError` 承载（`request.ts:144`）。静态核对 `error-handler.ts:477` `customMessage = data?.detail || data?.message`，后端 `error()` 返回的 `message` 字段会被完整采用、不会被改写成英文或「服务器错误」。故**仅新增前端测试守住该契约**，未改前端代码（避免范围膨胀）。

## ③ 新报错文案全文

冲突对象可定位时（正常路径）：

> 已存在内容完全相同的问题集「QA复验-问题集」（版本 1，编号 3），请修改本问题集的问题内容或删除已有问题集

兜底（并发窗口下冲突集已被删除，无法定位）：

> 当前 Campaign 下已存在内容完全相同的问题集，请修改本问题集的问题内容或删除已有问题集

- HTTP 状态码：**409**（不变）
- 错误码：**`GEO_QUESTION_SET_HASH_CONFLICT`**（不变）
- 前端通知最终渲染（拦截器 `showFriendlyError` 加上下文前缀）：
  `请求：业务处理失败\n详细信息：已存在内容完全相同的问题集「QA复验-问题集」（版本 1，编号 3），请修改本问题集的问题内容或删除已有问题集`
  —— 实测见 `frontend/src/views/GEO/__tests__/freezeConflictMessage.spec.ts` 运行日志。

### 文案安全

- ✅ 不含口令 / token / 邮箱明文。
- ✅ 含 set_id（「编号 3」）、冲突集名称、版本。
- ✅ **`set_hash` 不整串写进 message**（旧实现日志记了整串 `set_hash`，本次改为记 `conflict_set_id`；message 本就不含哈希）。服务端测试已断言 `first_hash not in message`。

## ④ 前端展示确认证据

新增 `frontend/src/views/GEO/__tests__/freezeConflictMessage.spec.ts`，4 用例全过：

1. `409 哈希冲突 → 通知渲染后端 message 全文（含冲突集名称 + 版本）` —— 断言渲染串含「QA复验-问题集」「版本 1」「内容完全相同」。
2. `不回退成 axios 英文或「服务器错误」` —— 断言不含 `Request failed with status code` / `服务器内部错误` / `服务器处理请求时发生错误`。
3. `set_hash 不整串出现在用户可见文案中` —— 断言渲染串无 64 位 sha256 整串。
4. `DiagnosisWorkspace 回退分支` —— 验证 `extractBackendMessage` 等价提取逻辑能原样取出后端 message，且拦截器已弹出时组件不再重复 `ElMessage.error`。

实测渲染串（测试 stderr 抓取）：
```
[BUSINESS_ERROR] { context: '请求', message: '请求：业务处理失败\n详细信息：已存在内容完全相同的问题集「QA复验-问题集」（版本 1，编号 3），请修改本问题集的问题内容或删除已有问题集', ... }
```

⇒ 前端展示的是**后端中文 message 全文（含新文案）**，非 axios 英文、非「服务器错误」。

## ⑤ 变异验证结果

把 `_raise_hash_conflict()` 的文案**改回旧版**（去掉名称/版本，退化为「当前 Campaign 下已存在内容完全相同的问题集，请修改问题内容或删除已有问题集」），重跑目标用例：

```
FAILED tests/api/test_geo_question_set_freeze_conflict.py::test_duplicate_content_freeze_returns_409_not_500
========================= 1 failed, 1 warning in 2.97s =========================
```

⇒ 用例变红，变异验证通过。恢复正确文案后该用例转绿（见全量回归）。

## ⑥ 全量回归数字

**后端**（干净 detached worktree `.worktrees/verify-n52-r4` @ `develop`，主仓 venv，`env -u PYTHONPATH`）：

```
9 failed, 1748 passed, 16 skipped, 2 xfailed, 55 warnings in 97.02s
```

9 个失败全部是既有 `test_pgwrite_*` 环境问题，与基线一致、无新增失败：
```
3 FAILED tests/integration/test_pgwrite_execute_query_commit.py
6 FAILED tests/integration/test_pgwrite_retain_tz.py
```

目标回归文件 `tests/api/test_geo_question_set_freeze_conflict.py`：5 用例全过（409 非 500 / rollback 后 session 不污染 / 重复冻结幂等 / 唯一内容 set_hash 正确写入 / 唯一索引守卫）。

**前端**（本 worktree `t_1982e060/frontend`，`npx vitest run --reporter=dot`）：
- 全量：**Test Files 60 passed (60) / Tests 642 passed | 3 skipped (645)，EXIT=0**（基线 638 passed / 3 skipped + 本卡新增 4 例 = 642，无失败）。
- 新增 `freezeConflictMessage.spec.ts`：**4 passed**。
- ⚠️ `npm run typecheck`：本 worktree 报 `vue-tsc: command not found`（工具链环境问题，非类型错误；worktree 复用主仓 `node_modules` 的 bin 未进 PATH）。未执行成功，未发现类型错误信号。

## 如何验证

- [x] 后端：干净 detached worktree 全量 pytest，无新增失败（仅既有 pgwrite 9 个）。
- [x] 目标回归 5 用例 + 变异验证（改回旧文案 ⇒ 变红）。
- [x] 前端：新增展示契约测试 4 用例过。
- [x] 前端全量 vitest：**642 passed / 3 skipped，EXIT=0**（基线 638 + 新增 4 = 642，无失败）。
- [ ] `npm run typecheck`：本 worktree 工具链缺 `vue-tsc`，未跑通（环境问题，非代码问题）。

## 风险 / 未做项

- **未改前端业务代码**：`DiagnosisWorkspace.vue` 现有 `extractBackendMessage` + 拦截器 `showFriendlyError` 链路已正确承载新文案，仅新增测试锁定契约。若后续发现真实浏览器拦截器有未覆盖的改写路径，需另开卡复核（本卡静态核对 + 单测均确认无改写）。
- **「冻结成功但表格不立即刷新 / 集合哈希不显示」**：本卡未发现该问题——`freezeQuestionSet()` 成功分支调用 `store.fetchQuestionSets(campaignId)` + `store.fetchQuestionSetDetail(set.id)` 立即刷新，且响应含 `set_hash`。未顺手改前端表格逻辑（避免范围膨胀）。
- **兜底文案**：并发窗口下冲突集在 rollback 后被删除 ⇒ 退化为无名称的通用提示。属极小概率，未强行虚构名称。
- **`npm run typecheck` 未跑通**（worktree 工具链 `vue-tsc` 不在 PATH）。本卡仅新增一个 `.spec.ts`，未改任何前端业务代码，类型面无新增风险；如需严格门禁，建议在主仓 frontend 目录复跑。
- **本卡不部署线上**（由 orchestrator 统一合并 + 部署）。
- 未找到用户提到的复验报告 `workspace/autograph-retest-round3-2026-12-08.md`，本卡判据以任务 body 为准。
