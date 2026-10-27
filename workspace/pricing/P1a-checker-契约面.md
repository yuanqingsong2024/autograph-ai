# P1a checker 测试契约面（QA → 指挥官/后端，2026-10-27 修订版）

> 本文件回答指挥官 §三①-⑤ 的逐条契约问题。
> **重要结论先行（2026-10-27 修订）**：**契约与实现已一致**。`test_p1a_resource_quota.py`
> 的 14 个用例**本来就是按契约测的**（4 元组解包 + reason 断言 + exclude_owner）——
> 正因用例证明了契约已落地，本文件 §0 此前误判为「分歧」是**基于旧快照**（读了
> `resource_quota_service.py` 转发层的旧内容），现按**运行时反射**（`inspect.signature`）订正。

## §0 契约与实现已一致（修订：删除旧分歧表）

> 旧版 §0 曾误判四项「分歧」（模块路径/签名/返回值/exclude_owner），**全部与实跑不符**。

**实跑证据（运行时反射 `backend.services.resource_quota`，2026-10-27）**：
```
check_website_quota (db, org_id: 'int', plan_id: 'str', delta: 'int' = 1) -> Tuple[bool, int, int, Optional[str]]
check_seat_quota     (db, org_id: 'int', plan_id: 'str', delta: 'int' = 1, exclude_owner: 'bool' = True) -> Tuple[bool, int, int, Optional[str]]
check_publish_quota  (db, org_id: 'int', plan_id: 'str', month_start=None, delta: 'int' = 1) -> Tuple[bool, int, int, Optional[str]]
check_resource_quota (db, feature: 'str', user_id: 'int', org_id: 'Optional[int]' = None, delta: 'int' = 1, exclude_owner: 'bool' = True) -> Tuple[bool, int, int, Optional[str]]
check_and_raise      (db, feature: 'str', user_id: 'int', org_id: 'Optional[int]' = None, delta: 'int' = 1) -> None
```

**结论**：
- 实现模块 = **`backend/services/resource_quota.py`**（`resource_quota_service.py` 仅是 re-export 兼容层）
- `plan_id` / `exclude_owner` / `reason` **全部已在代码落地**，不是早期草案
- 三个 checker 与统一入口**均为 4 元组** `(allowed, usage, limit, reason)`（reason 为英文机器码，第 4 位）

## §1 ① checker 精确签名（实跑反射，resource_quota.py）

```python
def check_website_quota(db, org_id: int, plan_id: str, delta: int = 1) -> Tuple[bool, int, int, Optional[str]]
def check_seat_quota(db, org_id: int, plan_id: str, delta: int = 1, exclude_owner: bool = True) -> Tuple[bool, int, int, Optional[str]]
def check_publish_quota(db, org_id: int, plan_id: str, month_start=None, delta: int = 1) -> Tuple[bool, int, int, Optional[str]]
def check_resource_quota(db, feature: str, user_id: int, org_id: Optional[int] = None, delta: int = 1, exclude_owner: bool = True) -> Tuple[bool, int, int, Optional[str]]
def check_and_raise(db, feature: str, user_id: int, org_id: Optional[int] = None, delta: int = 1) -> None
```

- 参数名 `db`（不是 `db_manager`）；limit 由 `plan_id` 经 `get_limits_for_plan` 查定价派生，调用方不传 limit
- `exclude_owner: bool = True` 是**关键字参数**（仅 seat），控制「排除 OWNER」口径
- `check_publish_quota` 第 4 参是 `month_start`（月度窗口起点，可选），**不是** `content_ids: list`；本次发布量用 `delta` 表达（单篇=1，批量 N 篇=N）
- 统一入口 feature ∈ `{"website", "seat", "publish"}`（架构 cee153e2：发布维度规范 feature 名 = `publish`，**非 `publish_daily`**）

## §2 ② 返回值结构

- 三个 checker **与统一入口均为 4 元组**：`(allowed: bool, usage: int, limit: int, reason: Optional[str])`
- `reason` 是**英文机器码**：`"LIMIT_REACHED"` / `"BATCH_TOO_LARGE"` / `"FEATURE_DISABLED"` / `None`（允许）；中文文案走 `message`
- `check_and_raise` 负责抛错（PlanLimitExceededError=403 / PlanQuotaExceededError=429 / PlanFrozenError=403）

## §3 ③ 判定式边界（QA 用例实际断言，与契约一致）

| 维度 | 判定式 | QA 用例 |
|---|---|---|
| 网站 | `(usage + delta) <= limit` 才允许；usage=COUNT(active)，delta=新增数 | `test_website_at_limit_rejects_next` |
| 席位 | `usage = max(成员行数 - OWNER数, 0)`（exclude_owner=True 时）；`(usage + delta) <= limit` | `test_seat_agency_eleventh_allowed` / `test_seat_agency_twelfth_rejected` |
| 发布 | `usage = COUNT(DISTINCT content_id) WHERE org AND COALESCE(publish_time, created_at) >= month_start`；`(usage + delta) <= limit` | `test_publish_at_limit_rejects_next` |

**边界语义**：`<=` 允许（count==limit 时**不加**；加 delta 后 >limit 拒绝）。

## §4 ④ 三个边界值用例的确切预期

| 场景 | QA 用例 | 预期 |
|---|---|---|
| `max_websites == 0` | check_website_quota 内 `limit==0 → return False, 0, 0, FEATURE_DISABLED` | **拒绝所有新增**（0=禁用语义） |
| `max_websites == -1` | `test_website_enterprise_unlimited`（enterprise 全 -1） | **永不拒绝**（`limit==-1 → return True`）；用例断言 10 个 active 仍 allowed=True |
| `max_publish_per_month == 0` | `test_publish_free_zero_rejected`（free 档） | **拒绝所有发布**（`limit==0 → False, FEATURE_DISABLED`） |
| `max_seats == 0` | `test_seat_free_max_zero_owner_only_allowed` | **仅本人特例**（PM 决策 5）：排除 OWNER 后 usage=0，delta=0 允许 / delta=1 拒绝 |

## §5 ⑤ 发布去重口径

- `check_publish_quota`/`count_published_contents`：**COUNT(DISTINCT content_id) 查 publish_records 表已有记录**（按 org + 月度窗口）。
- QA `test_publish_distinct_content_dedupe` 构造：**预插 4 行**（content_id=1 发 weibo+wechat、content_id=2 发 x+weibo），断言 usage==2、allowed=True、limit==100（pro）。
- 即：checker 接收的是**查询数据库已有去重数**（usage），不是「本次要发布的 content_id 列表」；本次发布量用 `delta` 表达（1 篇=1，单批 N 篇=N）。
- ⚠️ 由此 A 层「批量入口带 content_id」仍由**写库路径**保证（publishing.py 写 publish_records 带 content_id），checker 不接收列表 —— 与派单 §四的 A 层断言（行数==发布次数、批量带 content_id）不冲突，落在 `test_p1a_publish_consistency.py`。

## §6 模块路径确认

- **确认**：实现模块 = `backend/services/resource_quota.py`；`resource_quota_service.py` 是 re-export 兼容层（`from backend.services.resource_quota import (...)`），QA 测试经 `rq = resource_quota_service` 间接指向同一实现。
- **QA 测试不需要改 import**：`from backend.services import resource_quota_service as rq` 解析到同一符号集（转发层）。

## §7 当前测试基线（2026-10-27 修订后实跑）

```
test_p1a_resource_quota.py：14 passed / 0 failed / 0 skipped（真实 checker，4 元组契约）
test_p1a_stripe_webhook.py：9 passed（@backend 已修未知 plan 归一）
test_p1a_error_contract.py：24 passed（403/429 口径 + 独立 handler + detail 中文，2026-10-27 扩充）
test_p1a_unknown_plan.py：8 passed
test_p1a_publish_consistency.py：10 passed（迁移 fresh 口径 + 可空/索引 + 回填双态）
P1a 5 文件合计：65 passed / 0 failed / 0 skipped
```
