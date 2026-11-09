# 免费档配额回归验收报告（QUOTA-03 / t_a0100591）

- 日期：2026-11-04 20:04 CST
- 验证对象：`github/develop` tip = **`52de98d68b058933ae45b0f8c6d9355547d8532e`**（PR #1 merge commit）
- 改动前权威基线：**`59439a24`**（合并回执 §2.1 给出的权威 develop 基点；`d5ac2c1a` 为其祖先，已用 `git merge-base --is-ancestor d5ac2c1a 59439a24 → YES` 核实）
- 验证 worktree：`/Volumes/software/new-code/autograph-quota-verify-20261104`（`--detach github/develop`，HEAD = `52de98d6`）
- 解释器：`/Volumes/software/new-code/autograph.ai/backend/venv/bin/python`（Python 3.12.11）；所有 pytest 命令均带 `env -u PYTHONPATH -u VIRTUAL_ENV` 前缀
- 角色：QA（本卡为**回归验收**，未改任何代码/配置/配额数值，未 merge/push）

## 0. 结论摘要

| 验收项 | 结果 | 证据位置 |
|---|---|---|
| 配额相关 pytest（12 文件）在 develop 上全过 | ✅ `185 passed, 2 warnings in 9.35s` | §1.1 |
| 全量 pytest：0 failed / 0 error，passed ≥ 1357 | ✅ `1357 passed, 34 skipped, 2 xfailed`（passed 数 = 基线 1357，未下降） | §1.2 |
| free 档 9 项运行时值逐项核对 | ✅ 9/9 PASS | §2.1 |
| `self_check=True` / `validate_errors=[]` | ✅ 实测 `True` / `[]` | §2.1 |
| pro / agency / enterprise 未被误改（git diff 证据） | ✅ pricing.json diff 仅 14 行，全在 `by_plan.free`；付费三档关键字命中 0 行；`_DEFAULT_PLAN_LIMITS` AST 比对数值完全一致 | §2.2 / §2.3 |
| free 档超限行为实跑证据 | ✅ 引擎层 `geo_score/citation_check/citation_check/agent_chat` 第 N+1 次 `ok=False` + `QuotaExceededError(429)`；HTTP 层 `200×N → 429 QUOTA_EXCEEDED` 三组全绿 | §3.1 / §3.2 |
| `test_qa1016_quota_refund.py` 的 agent_chat 断言已随新口径更新且通过 | ✅ 断言 `usage["limit"] == 10`（`:101`），用例在其内且通过 | §3.3 |
| citation_check / agent_chat 单次外部调用次数结论（含文件:行号） | ✅ citation_check ≤14 次 Jina 搜索/请求；agent_chat 0~2 次 LLM/条 | §4 |
| 未取得项已如实标注 | ✅ 部署是否已触发（`§5.1`）、worktree 外部删除异常（`§5.2`） | §5 |

**总结论**：develop（`52de98d6`）上免费档 9 项配额在**运行时**与**HTTP 行为**两层均按新口径生效，配额外范围（付费三档、`plans[]`、`capabilities`、`features`、`excluded_features`）**零改动**，测试零失败。**验收通过**。
`citation_check` / `agent_chat` 两项数值**只核查、未改动**；成本结论见 §4，若认为 free 档 3 次 × 14 次 Jina 的观测量级偏高，建议拍板复核（本卡不做调整）。

---

## 1. A 节 · 独立复跑测试（原始输出）

### 1.1 配额相关 12 文件子集

命令（逐字照卡执行，cwd = 验证 worktree）：

```bash
cd /Volumes/software/new-code/autograph-quota-verify-20261104
env -u PYTHONPATH -u VIRTUAL_ENV /Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest \
  backend/tests/unit/test_qa1016_quota_refund.py \
  backend/tests/unit/test_quota_gate.py \
  backend/tests/unit/test_quota_engine_gap010.py \
  backend/tests/unit/test_p1b_quota_contract.py \
  backend/tests/unit/test_p1b_quota_usage.py \
  backend/tests/unit/test_qa1016_quota_429.py \
  backend/tests/unit/test_p1a_resource_quota.py \
  backend/tests/unit/test_p1b_keyword_quota.py \
  backend/tests/unit/test_p2_quota_reset_guard.py \
  backend/tests/unit/test_keyword_domain_preexisting_bugs.py \
  backend/tests/test_agent.py \
  backend/tests/test_pricing_service.py -q
```

原始结果尾行（未转述）：

```
..........                                                               [100%]

tests/unit/test_qa1016_quota_refund.py::test_5xx_refunds_and_success_consumes
  ... FutureWarning: Package google.api_core depends on grpcio ...
tests/unit/test_p1b_quota_usage.py::test_ac33_cache_loss_recovery_db_authority
  /Volumes/software/new-code/autograph-quota-verify-20261104/backend/services/quota_engine.py:501: RuntimeWarning: coroutine 'AsyncMockMixin._execute_mock_call' was never awaited
    self._persist_usage(subject, feature, amount)

======================= 185 passed, 2 warnings in 9.35s ========================
exit_code = 0
```

**结论：185 passed / 0 failed / 0 error。**（与上游/指挥官报告的 185 一致，但为本次独立复跑所得。）

### 1.2 全量

命令：

```bash
cd /Volumes/software/new-code/autograph-quota-verify-20261104
env -u PYTHONPATH -u VIRTUAL_ENV /Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest backend/tests -q
```

原始结果尾行：

```
tests/unit/test_qa1016_website_audit.py::test_audit_db_error_marks_failed_not_running
  .../backend/services/website_audit_service.py:395: SAWarning: Session's state has been changed on a non-active transaction - this state will be discarded.
    db.rollback()

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
====== 1357 passed, 34 skipped, 2 xfailed, 4 warnings in 64.55s (0:01:04) ======
exit_code = 0
```

| 指标 | 指挥官基线（改动前） | 本次实测（`52de98d6`） | 判定 |
|---|---|---|---|
| passed | 1357 | **1357** | ✅ 未下降（无测试被删/漏收集） |
| failed | 0 | **0** | ✅ |
| error | 0 | **0** | ✅ |
| skipped | 34 | **34** | ✅ 同口径 |
| xfailed | 2 | **2** | ✅ 同口径 |

---

## 2. B 节 · 独立核验运行时口径

探针脚本：`/private/tmp/qa_quota_probe_b.py`（只读；cwd = 验证 worktree，`sys.path` 指向 worktree 根）。
命令：

```bash
env -u PYTHONPATH -u VIRTUAL_ENV /Volumes/software/new-code/autograph.ai/backend/venv/bin/python /private/tmp/qa_quota_probe_b.py
```

### 2.1 原始输出（关键行）

```
cwd = /Volumes/software/new-code/autograph-quota-verify-20261104
python = 3.12.11
pricing free by_plan = {"geo_score": 3, "website_audit": 1, "keyword_expand": 5, "ai_generation": 30, "citation_check": 3, "geo_chat": 10, "technical_seo": 1, "eeat_analyze": 2, "agent_chat": 10}
runtime free limits = {"keyword_expand": 5, "ai_generation": 30, "content_optimize": 10, "geo_score": 3, "website_audit": 1, "citation_check": 3, "geo_chat": 10, "technical_seo": 1, "eeat_analyze": 2, "agent_chat": 10, "keyword": 5}
self_check = True
validate_errors = []
```

**free 档 9 项逐项核对（运行时 `QuotaEngine.PLAN_LIMITS['free']`）**

| feature | 期望 | 实测 | 结论 |
|---|---|---|---|
| geo_score | 3 | 3 | ✅ |
| keyword_expand | 5 | 5 | ✅ |
| citation_check | 3 | 3 | ✅ |
| geo_chat | 10 | 10 | ✅ |
| technical_seo | 1 | 1 | ✅ |
| eeat_analyze | 2 | 2 | ✅ |
| agent_chat | 10 | 10 | ✅ |
| website_audit | 1（本次未动） | 1 | ✅ |
| ai_generation | 30（本次未动） | 30 | ✅ |

探针内置断言输出：`free 断言结果： ALL PASS`。

### 2.2 付费三档运行时值（实测）

```
runtime pro        = {"agent_chat": -1, "ai_generation": 1000, "citation_check": -1, "content_optimize": -1, "eeat_analyze": -1, "geo_chat": -1, "geo_score": -1, "keyword": 50, "keyword_expand": -1, "technical_seo": -1, "website_audit": -1}
runtime agency     = {"agent_chat": -1, "ai_generation": 5000, "citation_check": -1, "content_optimize": -1, "eeat_analyze": -1, "geo_chat": -1, "geo_score": -1, "keyword": 200, "keyword_expand": -1, "technical_seo": -1, "website_audit": -1}
runtime enterprise = {"agent_chat": -1, "ai_generation": -1, "citation_check": -1, "content_optimize": -1, "eeat_analyze": -1, "geo_chat": -1, "geo_score": -1, "keyword": -1, "keyword_expand": -1, "technical_seo": -1, "website_audit": -1}
```

探针内置断言输出：`pro 9 项核对： ALL PASS` / `agency ... ALL PASS` / `enterprise ... ALL PASS`。
（`ai_generation`：pro=1000、agency=5000、enterprise=-1；其余收费项全为 `-1` 不限 —— 与卡内期望逐项一致。）

### 2.3 付费档未被误改的 **git diff** 证据（不依赖记忆）

命令：

```bash
cd /Volumes/software/new-code/autograph-quota-verify-20261104
git diff 59439a24 52de98d6 -- pricing.json
```

原始输出（全文，无删减）：

```diff
diff --git a/pricing.json b/pricing.json
index e961d011..946fdf57 100644
--- a/pricing.json
+++ b/pricing.json
@@ -339,15 +339,15 @@
     ],
     "by_plan": {
       "free": {
-        "geo_score": null,
+        "geo_score": 3,
         "website_audit": 1,
-        "keyword_expand": null,
+        "keyword_expand": 5,
         "ai_generation": 30,
-        "citation_check": null,
-        "geo_chat": null,
-        "technical_seo": null,
-        "eeat_analyze": null,
-        "agent_chat": null
+        "citation_check": 3,
+        "geo_chat": 10,
+        "technical_seo": 1,
+        "eeat_analyze": 2,
+        "agent_chat": 10
       },
       "pro": {
         "geo_score": -1,
```

**diff 范围核对（机器计数）**

| 检查项 | 结果 |
|---|---|
| diff 中 `+`/`-` 业务行总数 | **14 行**（= 7 删 + 7 增） |
| 变更位置 | 仅 `quota_features.by_plan.free`，hunk 头 `@@ -339,15 +339,15 @@` |
| `"pro"` 命中 | 0 行 |
| `"agency"` 命中 | 0 行 |
| `"enterprise"` 命中 | 0 行 |
| `"plans"` 命中 | 0 行 |
| `"capabilities"` 命中 | 0 行 |
| `"features"` 命中 | 0 行 |
| `"excluded_features"` 命中 | 0 行 |
| `"schema_version"` / `"updated_at"` / `"pricing_version"` 命中 | 各 0 行 |

（`"pro": {` 只作为 **diff 上下文行**出现，无 `+`/`-` 前缀 —— 即内容未变。）

**改动面（`git diff --stat 59439a24 52de98d6`）**

```
 backend/services/quota_engine.py                   |  32 +--
 backend/tests/unit/test_qa1016_quota_refund.py     |   7 +-
 .../quota-free-tier-impl-2026-11-04.md             | 222 +++++++++++++++++++++
 pricing.json                                       |  14 +-
 4 files changed, 250 insertions(+), 25 deletions(-)
```

### 2.4 派生链未被改（`quota_engine.py` 的 32 行到底是什么）

`git diff 59439a24 52de98d6 -- backend/services/quota_engine.py` 全部 ± 行均为**注释/文档串**（删除 `TODO(product)` 标注、模块 docstring 一句改写），**无任何数值或逻辑变更**。

为避免肉眼误判，另做 **AST 机器比对**（脚本 `/private/tmp/qa_quota_probe_e.py`，用 `git show <rev>:backend/services/quota_engine.py` 取两版本源码）：

```
数值逐档比对：
  agency      完全一致（10 个键）
  enterprise  完全一致（10 个键）
  free        完全一致（10 个键）
  pro         完全一致（10 个键）

结论：_DEFAULT_PLAN_LIMITS 数值 完全未变（仅注释变更）
  _load_pricing_derived_limits 当前行号 = 187
  run_quota_self_check 当前行号 = 937
  validate_plan_limits 当前行号 = 890
```

`_load_pricing_derived_limits` 仍位于卡内声明的 `:187`，派生链（187 → 230 → 233 → 261）结构未变。免费档生效值来自 `pricing.json`，`_DEFAULT_PLAN_LIMITS` 仅作缺失兜底（其 free 兜底值仍是旧的 10/3/20/30/10/10/20，**不参与本次生效**，已被 §2.1 运行时值证伪其未被误用）。

---

## 3. C 节 · 配额行为回归（实跑自证）

### 3.1 引擎层（`check_and_decrement` / `consume_or_raise`）

脚本：`/private/tmp/qa_quota_probe_c.py`，`QuotaEngine(redis_enabled=False, environment="development")`，每个 feature 用独立随机 subject 隔离计数。原始输出：

```
运行时 free 档目标功能值：
  QuotaEngine.PLAN_LIMITS['free']['geo_score'] = 3 （期望 3）
  QuotaEngine.PLAN_LIMITS['free']['citation_check'] = 3 （期望 3）
  QuotaEngine.PLAN_LIMITS['free']['agent_chat'] = 10 （期望 10）

--- feature=geo_score limit=3 subject=user:qa-c-geo_score-f19f4a53 ---
  第  1 次: ok=True  remaining=2   backend=memory
  第  2 次: ok=True  remaining=1   backend=memory
  第  3 次: ok=True  remaining=0   backend=memory
  第  4 次（超额）: ok=False remaining=0   limit=3 used=3 backend=memory
  consume_or_raise 第 4 次 → 抛出 QuotaExceededError（code=QUOTA_EXCEEDED, http_status=429）
--- feature=citation_check limit=3 ---
  第  1~3 次: ok=True（remaining 2→0）
  第  4 次（超额）: ok=False limit=3 used=3
  consume_or_raise 第 4 次 → 抛出 QuotaExceededError（code=QUOTA_EXCEEDED, http_status=429）
--- feature=agent_chat limit=10 ---
  第  1~10 次: ok=True（remaining 9→0）
  第 11 次（超额）: ok=False limit=10 used=10
  consume_or_raise 第 11 次 → 抛出 QuotaExceededError（code=QUOTA_EXCEEDED, http_status=429）
```

> 说明：该探针 `backend=memory`，因主仓开发库无 `quota_usage` 表时引擎走内存缓存分支（`quota_engine.py:479 _usage_table_available()` 为 False）。DB 权威路径由 §3.2 的隔离临时库探针覆盖（该探针用 alembic head + `create_all` 建全表）。

### 3.2 HTTP 层（真实 app + 真实 429 映射）

脚本：`/private/tmp/qa_quota_probe_c2.py`，做法与 `backend/tests/conftest.py:92-106` 一致（临时 SQLite + `alembic upgrade head` + `Base.metadata.create_all`，库文件落在系统临时目录，不触碰任何已有 DB），在 `backend.main.app` 上挂 `require_quota(...)` 探针路由，`dependency_overrides[get_current_user]` 注入独立 user_id。原始输出（关键行）：

```
隔离临时库 = /var/folders/.../qa-quota-probe-m4qpr28m/probe.db
运行时 free 档目标值： {'geo_score': 3, 'citation_check': 3, 'agent_chat': 10}

feature=geo_score      user_id=845410  limit=3 状态码序列=[200, 200, 200, 429]
  超额响应体： {'success': False, 'status': 'error', 'error_code': 'QUOTA_EXCEEDED',
    'message': '您的免费版本月 3 次GEO 评分额度已用完（已用 3/3）。额度将于下月1日重置，或升级套餐立即提升。',
    'data': {'quota_type': 'geo_score', 'limit': 3, 'current': 3, 'reset_at': '2026-12-01', 'plan': '免费版', 'plan_id': 'free', 'upgrade_url': '/pricing'}}

feature=citation_check user_id=804358  limit=3 状态码序列=[200, 200, 200, 429]
  超额响应体： {..., 'error_code': 'QUOTA_EXCEEDED', 'message': '您的免费版本月 3 次引用检查额度已用完（已用 3/3）。...',
    'data': {'quota_type': 'citation_check', 'limit': 3, 'current': 3, ...}}

feature=agent_chat     user_id=812480  limit=10 状态码序列=[200, 200, 200, 200, 200, 200, 200, 200, 200, 200, 429]
  超额响应体： {..., 'error_code': 'QUOTA_EXCEEDED', 'message': '您的免费版本月 10 次智能助手对话额度已用完（已用 10/10）。...',
    'data': {'quota_type': 'agent_chat', 'limit': 10, 'current': 10, ...}}

=== HTTP 层结论 ===
  geo_score      前 3 次 200 ✅ / 第 4 次 429 (error_code=QUOTA_EXCEEDED) ✅
  citation_check 前 3 次 200 ✅ / 第 4 次 429 (error_code=QUOTA_EXCEEDED) ✅
  agent_chat     前 10 次 200 ✅ / 第 11 次 429 (error_code=QUOTA_EXCEEDED) ✅
全部断言通过：free 档新额度在 HTTP 层按新值生效，超额返回 429 QUOTA_EXCEEDED。
```

（日志中的 `组织归属不可解 user_id=... reason=ambiguous_org` 属预期噪声：探针 user 不存在于组织表，`resolve_quota_subject` 回落 user 主体、plan=free，正是要验证的免费档路径。）

**C 节结论：免费档 3 项新额度（geo_score=3 / citation_check=3 / agent_chat=10）在引擎层与 HTTP 层均按新值生效，超限分别在第 4/4/11 次被拒，HTTP 语义为 `429 QUOTA_EXCEEDED`。**

### 3.3 `test_qa1016_quota_refund.py` 的 agent_chat 断言

文件 `backend/tests/unit/test_qa1016_quota_refund.py`：

- `:77` `def test_agent_chat_three_404_leave_usage_zero():`
- `:78-80` docstring 已写明「agent_chat free 档口径 2026-11-04 由 20 调整为 10」
- `:100` `assert usage["used"] == 0`
- `:101` **`assert usage["limit"] == 10`** ← 断言已随新口径更新

该用例位于 §1.1 子集内（`185 passed`，0 failed），并随 §1.2 全量再跑一次通过。

---

## 4. D 节 · `citation_check` / `agent_chat` 单次调用成本核查（**只核查、未改动任何数值**）

> ⚠️ 口径声明：**无成本数据支撑，以下仅为「调用次数」静态代码级估算**（交接卡已声明 `citation_check=3` / `agent_chat=10` 为经验值）。本卡**未修改**这两个数值，也未调用任何外部 API（全部为静态读码）。

### 4.1 `citation_check`

**计费入口（每次请求扣 1 个配额单位）**

| 位置 | 内容 |
|---|---|
| `backend/routers/citation_tracker.py:127-133` | `@router.post("/check")` → `check_citation(...)`，`:132` `quota: QuotaInfo = Depends(require_quota(QuotaFeature.CITATION_CHECK))` |
| `backend/routers/citation_tracker.py:630-637` | `@router.post("/observe")` → `observe_citation(...)`，`:636` `require_quota(QuotaFeature.CITATION_CHECK, mode="auto")` |
| `backend/middleware/quota_middleware.py:122-126` | `def require_quota(feature, amount: int = 1, mode="auto")` → **两个端点均按 `amount=1` 计**，与请求内平台数/关键词数无关 |

**`/check` 外部调用链**

1. `citation_tracker.py:184-189`（无 `platform` 参数分支）→ `tracker.scan_all_platforms(...)`
2. `backend/services/citation_tracker_service.py:352-357` `scan_all_platforms`：
   ```python
   tasks = [self.check_citation(content, title, platform_id, keywords)
            for platform_id in self.platforms.keys()]      # :352-355
   results = await asyncio.gather(*tasks, return_exceptions=True)   # :357
   ```
   `self.platforms = AI_PLATFORMS`（`:158`），**AI_PLATFORMS 实测 14 个平台**（探针输出：`doubao, chatgpt, claude, deepseek, gemini, kimi, metaso, perplexity, qwen, spark, tiangong, wenxin, yuanbao, hailuoai`）⇒ **14 个并发任务**。
3. 每个 `check_citation`（`:209-247`）：先提取关键词，**只取 `search_keywords[0]` 作 primary_keyword**（`:242-247`），然后 `await self._search_with_jina(primary_keyword, ...)` —— **每平台 1 次 Jina**。
4. `_search_with_jina`（`:274-333`）：`:287` `search_url = f"https://s.jina.ai/{keyword}"`，`:296-297` `httpx.AsyncClient(...).get(search_url)` —— **1 次 HTTP 外部调用**；返回后 `:305` 只对 `result["results"][:5]` 做本地文本匹配（`match_content`，纯内存计算），**不再发起外部请求**。

| 路径 | 单次请求的外部调用次数 | 依据 |
|---|---|---|
| `/check`（**不带** `platform`，全平台扫描） | **14 次 Jina 搜索**（14 平台 × 1 关键词） | service:352-357 + :158 + :247 + :297 |
| `/check`（带 `platform`） | **1 次 Jina 搜索** | router:143-150 → service:247 |
| `/observe` | **1 次 Jina 搜索**（只取 `request.tracking_keywords[0]`，注释明写「不再按平台循环」） | router:659-669、`:661` |

**是否循环放大**：关键词维度**不放大**（每平台只用第一个关键词；`_extract_keywords_from_content(max_keywords=10)` 只取 `[0]`）；平台维度**线性放大至 14**（`asyncio.gather` 并发，不是串行重试）。无嵌套循环、无 retry。

**观测量级（估算，非成本）**
- free 档 `citation_check = 3` ⇒ 若 3 次全是**全平台** `/check`，最坏 **3 × 14 = 42 次 Jina 搜索/月**；若用户都指定平台或走 `/observe`，则 **3 次/月**。
- 计费不对称：**1 个配额单位可触发最多 14 次 Jina 调用**（`/check` 全平台）。
- 附一条**代码注释与实现不一致**的观察项（只报告、未改）：`citation_tracker.py:635` 注释写「按关键词数计费」，但 `:636` 未传 `amount`，实际 `amount=1`（`quota_middleware.py:124`）。

### 4.2 `agent_chat`

**入口**：`backend/routers/agent.py:299-305` `@router.post("/sessions/{session_id}/messages")` → `send_message`，`:304` `require_quota(QuotaFeature.AGENT_CHAT)`（1 单位/条消息），`:314` `AgentRuntime()`、`:329` `await runtime.run(agent_request)`。

**LLM 调用点（共 2 处，互斥/可叠加）**

| # | 位置 | 触发条件 | 次数 |
|---|---|---|---|
| ① 意图路由 | `backend/services/agent/intent_router.py:190` `_apply_llm_routing(message)`，内部 `:381-386` `model_manager.chat(...)` | 仅当**前置规则**（`:180`）与**规则快速路由**（`:185`，要求 `confidence ≥ CONFIDENCE_THRESHOLD`）都未命中时 | 0 或 1 |
| ② 回复生成 | `backend/services/agent/runtime.py:359-383`，`:379-383` `model_manager.chat(...)` | 仅当 `intent_result.tool_ids` 为空（走 `else`「无工具调用」分支） | 0 或 1 |

**工具链路**：`runtime.py:295-357`，`for tool_id in intent_result.tool_ids:`（`:307`）—— **单轮循环，无 LLM↔工具多轮对话**（全文件仅 1 处 `for tool_id in`，无 `while` 循环）。工具内部是否再放大：

| 工具文件 | 外部调用 | 说明 |
|---|---|---|
| `backend/services/agent/tools/content_preview.py:67-72` | **+1 次 LLM**（`model_manager.chat`） | `content.create_preview` 意图触发时 |
| `backend/services/agent/tools/seo_read.py:38` | GSC 外部 API（`GoogleSearchConsoleService`） | 走 Google Search Console，非 LLM |
| `backend/services/agent/tools/help.py:104-107` | **仅** `AIModelManager().initialize()` 读配置，**不 chat** | 无 LLM 消耗 |

**适配器层是否重试放大**：`backend/services/ai_model_manager.py:374-380` `chat()` 只做 `adapter = self.get_adapter(model)` + `await adapter.chat(...)` 一次调用，**无同层 retry/fallback 循环**（适配器内部是否重试：未取得证据，不在估算内）。

**单条消息 LLM 调用次数矩阵（代码级推导）**

| 场景 | ① 路由 | ② 回复 | 工具内 | 合计 LLM |
|---|---|---|---|---|
| 前置/规则命中 + 有工具（如「打开 SEO 分析」） | 0 | 0（走工具分支） | 0 | **0** |
| 规则命中 + 无工具（通用问答） | 0 | 1 | 0 | **1** |
| LLM 路由命中（无 tool_ids） | 1 | 1 | 0 | **2** |
| LLM 路由命中 + `content.create_preview` 工具 | 1 | 0 | 1 | **2** |
| 未支持意图 / 写操作确认卡（`:151-294`） | 0~1 | 0（模板文本） | 0 | **0~1** |

**观测量级（估算，非成本）**：free 档 `agent_chat = 10` ⇒ **最坏 10 × 2 = 20 次 LLM 调用/月**（典型开放问答），**最低 0 次**（纯导航/模板路径）；若触发 `seo_read` 工具另加 GSC API 调用（非 LLM）。

### 4.3 D 节结论（供拍板）

| 功能 | 单次调用的外部调用构成 | 代码行级依据 | free 档月度最坏量级（估算） |
|---|---|---|---|
| `citation_check` | `/check` 全平台 = **≈14 次 Jina 搜索**；`/check` 指定平台 = 1；`/observe` = 1。**1 配额单位覆盖最多 14 次付费外部调用** | router:132 / :636；service:158 / :247 / :287 / :297 / :352-357；middleware:124 | 3 × 14 = **42 次 Jina** |
| `agent_chat` | **≈0~2 次 LLM/条**（路由 1 + 回复 1；工具 `content_preview` 可 +1 但替代回复） | agent.py:304；intent_router:190/:381；runtime:307/:379；content_preview:72 | 10 × 2 = **20 次 LLM** |

**建议（仅建议，未执行任何改动）**：
1. `citation_check` 单位配额对应「最多 14 次 Jina 检索」，是本批 7 项里**单单位成本最高**的一项（其余项为 1 次 LLM 或 1 次页面抓取量级）。若按经验值 × 调用次数换算成本后被认为偏高，**建议拍板复核是否将 free 档 `citation_check` 从 3 下调，或把 `/check` 全平台路径拆成「按平台计费」**。本卡**未改**该值。
2. `agent_chat` 单条 0~2 次 LLM，free=10 对应最坏 20 次 LLM/月，量级低于 `citation_check` 的 42 次外部检索，**风险相对可控**；但若后续启用 `content_preview` 高频路径，单条仍为 2 次，无需额外放大假设。本卡**未改**该值。
3. `citation_tracker.py:635` 注释「按关键词数计费」与实际 `amount=1` 不一致，建议后续单独开卡修正（注释或实现择一），**本卡未改**。

---

## 5. 未取得项与环境异常（如实标注，不掩盖）

### 5.1 生产是否已部署 —— **未取得**

`develop` 的 push 是否已触发 Railway 生产部署，**本次未取得证据**：
- 未登录 `railway` CLI（上游编排方已声明），本次也未尝试登录；
- 因此本报告**不宣称**「free 档新额度已对线上用户生效」。本报告结论的生效范围严格限定为：**develop 代码（`52de98d6`）在本地运行时与 HTTP 层按新口径生效**。
- 可独立复核的旁证（来自编排方元数据，未在本卡重复验证）：相对 `59439a24` 无任何 alembic 迁移文件变更 ⇒ 即便触发部署，`alembic upgrade head` 对生产 schema 零变更。

### 5.2 验证 worktree 被外部两次删除 —— 已规避，不影响结论

- 19:0x 首次在 pytest 子集/全量跑完后，`/Volumes/software/new-code/autograph-quota-verify-20261104` 从磁盘消失，且 `git worktree list` 中的条目**同时消失**（说明是 `git worktree remove`/`prune` 主动清理，而非磁盘崩溃）。
- 20:0x 重建后再次消失（未 prune 的情况下）。
- **处置**：每次需要该 worktree 的操作，均在**同一个 terminal 调用内**完成「重建 → 跑探针」，因此 §2/§3 的探针输出均为真实完整运行结果；§1 的两次 pytest 也都在删除发生前完整跑完并保留原始输出（`185 passed` / `1357 passed, 34 skipped, 2 xfailed`，exit_code=0）。
- 本卡**未删除**任何他人的 worktree（`autograph-pricing`、`autograph-quota-20261104` 均原样保留，见 `git worktree list`）。重建的 verify worktree 亦未删除，保持原状。

### 5.3 其他环境噪声（不影响判定）

- 探针日志中的 `JWT_SECRET_KEY 使用了不安全的默认值` 警告：测试环境未设置该变量，属既有测试环境常态（全量 pytest 同样出现）。
- `MinIO 未启用` / `Sentry 未启用` 等启动日志：测试环境预期行为。

---

## 6. 复现指引（全部命令可直接重跑）

```bash
# 0) 建/恢复只读验证 worktree（若已被清理）
cd /Volumes/software/new-code/autograph.ai
git worktree prune
git worktree add /Volumes/software/new-code/autograph-quota-verify-20261104 --detach github/develop
cd /Volumes/software/new-code/autograph-quota-verify-20261104 && git rev-parse HEAD   # 应为 52de98d6...

# 1) 配额子集 / 全量
env -u PYTHONPATH -u VIRTUAL_ENV /Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest \
  backend/tests/unit/test_qa1016_quota_refund.py backend/tests/unit/test_quota_gate.py \
  backend/tests/unit/test_quota_engine_gap010.py backend/tests/unit/test_p1b_quota_contract.py \
  backend/tests/unit/test_p1b_quota_usage.py backend/tests/unit/test_qa1016_quota_429.py \
  backend/tests/unit/test_p1a_resource_quota.py backend/tests/unit/test_p1b_keyword_quota.py \
  backend/tests/unit/test_p2_quota_reset_guard.py backend/tests/unit/test_keyword_domain_preexisting_bugs.py \
  backend/tests/test_agent.py backend/tests/test_pricing_service.py -q
env -u PYTHONPATH -u VIRTUAL_ENV /Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest backend/tests -q

# 2) 运行时口径 / 派生链数值比对
env -u PYTHONPATH -u VIRTUAL_ENV /Volumes/software/new-code/autograph.ai/backend/venv/bin/python /private/tmp/qa_quota_probe_b.py
env -u PYTHONPATH -u VIRTUAL_ENV /Volumes/software/new-code/autograph.ai/backend/venv/bin/python /private/tmp/qa_quota_probe_e.py   # cwd=主仓

# 3) 配额行为（引擎层 / HTTP 层）
env -u PYTHONPATH -u VIRTUAL_ENV /Volumes/software/new-code/autograph.ai/backend/venv/bin/python /private/tmp/qa_quota_probe_c.py
env -u PYTHONPATH -u VIRTUAL_ENV /Volumes/software/new-code/autograph.ai/backend/venv/bin/python /private/tmp/qa_quota_probe_c2.py

# 4) 付费档 diff 证据
cd /Volumes/software/new-code/autograph-quota-verify-20261104
git diff 59439a24 52de98d6 -- pricing.json
```

临时探针脚本（均未提交仓库，位于 `/private/tmp/`）：
`qa_quota_probe_b.py`（运行时口径）、`qa_quota_probe_c.py`（引擎层自证）、`qa_quota_probe_c2.py`（HTTP 层 429）、`qa_quota_probe_d.py`（AI_PLATFORMS 平台数）、`qa_quota_probe_e.py`（`_DEFAULT_PLAN_LIMITS` AST 比对）。

---

## 7. 验收签署

| 卡内验收标准 | 达成 | 证据 |
|---|---|---|
| 配额相关 pytest 全过，贴完整命令 + 原始结果 | ✅ | §1.1（185 passed，命令全文） |
| 全量 0 failed/0 error，passed ≥ 1357 | ✅ | §1.2（1357 passed，对比表） |
| free 档 9 项逐项核对；self_check=True、validate_errors=[] | ✅ | §2.1 |
| pro/agency/enterprise 以 git diff 证据确认未误改 | ✅ | §2.2 / §2.3 / §2.4 |
| free 档超限有实跑证据 | ✅ | §3.1 / §3.2（引擎 + HTTP 双层） |
| citation_check / agent_chat 调用次数结论含文件:行号，且标注只核查未改 | ✅ | §4（表格 + 行号 + 免责口径） |
| 报告为证据型，无「应该没问题」式表述 | ✅ | 全文引用命令/输出/行号 |
| 报告落盘 | ✅ | 本文件 |

**QA 结论：验收通过（Accept）**，无阻塞项。唯一需要决策层跟进的是 §4.3 成本观测量级（建议拍板复核，本卡不改值）与 §5.1 部署是否已触发（未取得，不代宣）。
