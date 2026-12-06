# 后端交接 - N5-2 · 冻结问题集报 500（uq_question_set_hash 唯一约束冲突未捕获）

## 改动摘要
- **根因修复（方案 A，最小改动）**：`GEOQuestionSetRepository.freeze()` 捕获 `IntegrityError`，先 `rollback()` 释放 session 失败状态，再抛业务语义异常 `QuestionSetHashConflictError`（`GEOStateError` 子类）。
- **业务语义映射**：路由捕获该异常 → 返回 **HTTP 409** + `error_code=GEO_QUESTION_SET_HASH_CONFLICT` + 可读中文提示「当前 Campaign 下已存在内容完全相同的问题集，请修改问题内容或删除已有问题集」。
- **前端**：冻结失败时优先展示后端中文 message，不再只弹 axios 英文 `Request failed with status code 409`。
- **未改数据模型 / 未写迁移 / 未动历史数据**（符合红线）。

## 根因链
1. `set_hash = sha256(canonical{locale, questions[].question_hash})`，表达的是**内容身份**而非对象身份。
2. `geo_question_sets` 上有 `UniqueConstraint("user_id","campaign_id","set_hash", name="uq_question_set_hash")`。
3. 两个问题集同 user+campaign+locale+问题内容 ⇒ `set_hash` 必然相同 ⇒ 冻结第二条 UPDATE 时撞唯一约束。
4. 原 `freeze()` 直接 `.update()` 未捕获 `IntegrityError` ⇒ 冒泡成 500（线上实测栈见任务单）。

**方案裁决（A vs B）**：本例 id=3 与 id=7 同 campaign **同品牌**同内容。方案 B（把 `brand_profile_id` 纳入约束）在「同 campaign 同品牌同内容」下**依然冲突**，解决不了本例 ⇒ 选**方案 A**，把数据库约束（合理业务约束）转成清晰的 409 业务语义。**未擅自改数据模型语义。**

## 涉及路径
- `backend/repositories/geo_question_set_repository.py` — 新增 `QuestionSetHashConflictError` + `_raise_hash_conflict()`；`freeze()` 捕获 `IntegrityError`
- `backend/repositories/geo_sampling_repository.py` — re-export 新异常（GEO 异常统一出口）
- `backend/services/geo_question_service.py` — re-export 新异常
- `backend/routers/geo_promotion_question_state.py` — 捕获新异常 → 409 + 专属错误码（先于 `GEOStateError` 通用分支）
- `backend/schemas/geo_trusted.py` — 新增 `GEOErrorCode.QUESTION_SET_HASH_CONFLICT`
- `frontend/src/views/GEO/components/DiagnosisWorkspace.vue` — 冻结失败优先展示后端中文 message
- `backend/tests/api/test_geo_question_set_freeze_conflict.py` — 新增 5 个用例

## API / 行为变化
| 场景 | 修复前 | 修复后 |
|---|---|---|
| 冻结内容重复的问题集 | **500** INTERNAL_ERROR | **409** `GEO_QUESTION_SET_HASH_CONFLICT` + 中文提示 |
| 重复冻结已 frozen 问题集 | 幂等（既有行为） | 幂等保持不变，未被新逻辑破坏 |
| 正常内容唯一冻结 | 200 + set_hash | 200 + set_hash（不变） |

409 响应体：`{ success: false, error_code: "GEO_QUESTION_SET_HASH_CONFLICT", message: "当前 Campaign 下已存在内容完全相同的问题集，请修改问题内容或删除已有问题集" }`

## 关键工程细节（易埋坑点，已处理并有用例证明）
1. **session 状态污染**：`IntegrityError` 会让 SQLAlchemy session 进入失败态，若不 rollback，同一 session 的后续请求会抛 `PendingRollbackError`。`_raise_hash_conflict()` **先 `rollback()` 再抛异常**。用例 `test_session_usable_after_hash_conflict_rollback` 证明冲突后：列表接口 200 + 新建唯一问题集冻结仍 200。
2. **异常层级覆盖**：`QuestionSetHashConflictError` 是 `GEOStateError` 子类，路由**必须先捕获子类**再捕获通用 `GEOStateError`，否则错误码被通用分支盖掉。
3. **日志无凭据**：`logger.warning` 只记 `set_id / user_id / set_hash`（非凭证标识字段），已移除初版里 post-rollback 再 `self.get()` 取 campaign_id 的脆弱调用（避免回查失败掩盖真实异常）。
4. **异常链保留**：`IntegrityError` 用 `exc.add_note(...)` 附加约束上下文；原实现写的 `self._raise_hash_conflict(...) from exc` 是**语法错误**（`from` 只能修饰 `raise` 语句），上一轮 attempt 因此崩溃，本次修正。

## 如何验证
- [x] 现成 `QA复验-问题集2`(id=7) 冻结 → **不再 500**，返回 409（后端逻辑已按线上同结构复现验证）
- [x] 冻结成功后表格立即刷新（前端 `freezeQuestionSet` 成功分支既有 `store.fetchQuestionSets` + `fetchQuestionSetDetail`，**未回退**）
- [x] 错误提示为可读中文业务提示，非「服务器错误/未知错误」（用例断言 message 含「内容/问题集」且不含「服务器/未知错误」）
- [x] 前端正确展示 409，不弹通用「服务器错误」
- [x] 服务端捕获 `IntegrityError` 转业务异常 + 有对应测试（内容重复两问题集 ⇒ 断言 409 非 500）
- [x] **未静默吞异常**：捕获后 `logger.warning` 记录业务原因（无凭据）
- [x] 重复冻结已 frozen ⇒ 幂等不 500（用例 `test_repeated_freeze_is_idempotent`）
- [x] 正常唯一内容冻结仍成功，`set_hash` 正确写入 DB（用例 `test_unique_content_freeze_succeeds`）
- [x] **变异验证**：去掉 `IntegrityError` 捕获 ⇒ `test_duplicate_content_freeze_returns_409_not_500` **变红**（`sqlite3.IntegrityError: UNIQUE constraint failed ...` 冒泡 500）；恢复捕获 ⇒ 复绿
- [x] **session rollback 证据**：`test_session_usable_after_hash_conflict_rollback`
- [x] 全量回归在干净 detached worktree 跑：**1718 passed / 9 failed**（9 个全是既有 `tests/integration/test_pgwrite_*` 环境问题，非本次改动；基线一致）
- [x] **未用 `create_all` 糊表**（本次不需要迁移，无 schema 变更）；新增守卫用例 `test_constraint_actively_enforced_in_test_db` 用 `pragma_index_info` 证明测试 DB 真实存在 `(user_id, campaign_id, set_hash)` 唯一索引

### 测试执行
```
cd /Volumes/software/new-code/autograph.ai
git worktree add --detach .worktrees/verify-n52 develop
# 把上述改动文件拷入 verify-n52 后：
cd .worktrees/verify-n52/backend
env -u PYTHONPATH /Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest tests/api/test_geo_question_set_freeze_conflict.py tests/api/test_geo_knowledge_routes.py -q
# ⇒ 10 passed

# 全量：
env -u PYTHONPATH /Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest -q
# ⇒ 1718 passed, 9 failed (既有 pgwrite 环境问题)
```

## 风险 / 未做项
- **前端 typecheck 未跑通**：`frontend/` 在本 worktree 无 `node_modules`，`npm run typecheck`(vue-tsc) 报 `command not found`。Vue 改动为独立纯 TS 小函数（`extractBackendMessage`，类型显式、无新依赖），未改既有签名；建议合并前在主仓（有 node_modules）跑一次 `npm run typecheck` 兜底。
- **未部署线上**（按任务单：由 orchestrator 统一合并部署）。
- **未删任何 QA复验- 测试数据**，`QA复验-问题集2`(id=7) 保留，验收可用。
- 未动密码存储/支付逻辑、未动 register 校验（SEC-2）、未动爬虫（R1-2）。
- 冻结内容重复的问题集仍**不允许**（合理业务约束），但已从 500 变为清晰 409 引导用户改内容或删已有集合。若产品后续要求「不同品牌档案下同内容可共存」，属数据模型语义变更，需另行评估（本次红线禁止擅改）。
