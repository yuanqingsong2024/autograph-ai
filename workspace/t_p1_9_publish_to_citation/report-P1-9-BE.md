# 后端交接 - P1-9-BE · 发布记录真 URL 列 + has_publish_url 判定

> 任务：`t_1f0e9030`（分支 `wt/t_p1_9_be_publish_url`，基线 `c264fbb8`）
> 报告路径：`workspace/t_p1_9_publish_to_citation/report-P1-9-BE.md`

## 改动摘要

1. **迁移**：`publish_records` 新增真实 URL 列 `publish_url`（String(500), nullable），迁移 `p1_9_publish_url_v1`，`down_revision = obs1_password_reset_v1`。**不含猜测式回填**（存量查证见下）。
2. **模型**：`db_models.PublishRecord` 同步加 `publish_url`，并写明 `response_data` 语义（publisher 原始响应快照，非 URL 载体）。
3. **写入侧**：修正单条/批量两处 INSERT 的**参数错位**——`publish_url` 移到独立列位，`response_data` 位传 `None`（当前流程未采集原始响应）。
4. **读取侧**：列表 SELECT 加 `pr.publish_url`；返回 `publish_url`（不再拿 `platform_post_id` 冒充）+ 新增 `has_publish_url` 布尔（后端统一判定）+ `platform_post_id` 原样返回（语义不变）。
5. **判定规则**：新增常量 `REAL_PUBLISH_URL_PLATFORMS` + 函数 `_has_real_publish_url()`，规则 =「平台白名单 + URL 非空 + http(s) 前缀」。
6. **附带**：`core/quota_reset_guard.py` 的测试链头白名单追加 `p1_9_publish_url_v1`（本迁移成为新 head，沿用既有追加范式）。

## 涉及路径

- `backend/alembic/versions/2026_12_09_p1_9_publish_records_publish_url.py`（新增）
- `backend/models/db_models.py`（PublishRecord）
- `backend/routers/publishing.py`（常量/判定函数/两处 INSERT/列表 SELECT+返回）
- `backend/core/quota_reset_guard.py`（_KNOWN_CHAIN_HEADS 追加）
- `backend/tests/unit/test_p1_9_publish_url.py`（新增单测）
- `backend/tests/migrations/test_p1_9_publish_url_migration.py`（新增迁移测试）

## 逐平台「有/无真实已发布 URL」结论表 + 依据

| 平台 | publisher 文件:行 | `url` 实际值 | 结论 | 依据 |
|---|---|---|---|---|
| **微博 weibo** | `services/publishers/weibo_publisher.py:67-73` | `_build_weibo_url(data)` → `https://weibo.com/{uid}/{bid}`（无 uid 时 `https://m.weibo.cn/status/{idstr}`） | ✅ **有真实内容 URL** | 成功分支返回可直达内容详情页；本卡实测 `url=weibo_url` |
| **头条 toutiao** | `services/publishers/toutiao_playwright.py:121` | `"https://mp.toutiao.com/profile_v4/graphic/articles"` | ❌ **无真实 URL** | 返回的是创作中心**管理页**，非本篇内容地址 |
| **小红书 xiaohongshu** | `services/publishers/xiaohongshu_playwright.py:150` | `"https://creator.xiaohongshu.com/creator/notes"` | ❌ **无真实 URL** | 创作中心**笔记列表管理页**，非本篇内容地址 |
| **微信 wechat** | `services/publishers/wechat_publisher.py:32/41/64/75/83` | 全部 `"url": None` | ❌ **无 URL** | 所有路径 url 恒为 None |
| **其它失败路径** | 各 publisher 失败分支 | `"url": None` | ❌ 无 URL | 失败无内容地址 |

⇒ **裁定落地**：只有微博 `has_publish_url=true`；头条/小红书/微信/其它 = `false`。
⇒ 头条/小红书的管理页 URL **形态上也是 https://**，故判定**不能只看形态，必须按平台白名单**（`_has_real_publish_url` 第二条规则即为此设）。

## 迁移文件与 alembic heads 实测

- 迁移文件：`backend/alembic/versions/2026_12_09_p1_9_publish_records_publish_url.py`
- Revision：`p1_9_publish_url_v1`；`down_revision = obs1_password_reset_v1`

**迁移前（基线 c264fbb8，实测）：**
```
obs1_password_reset_v1 (head)
```

**迁移后（实测）：**
```
p1_9_publish_url_v1 (head)
```
⇒ 始终**单 head**。

**干净库升级验证**（`tests/migrations/test_p1_9_publish_url_migration.py`，3 passed）：
- `test_upgrade_to_head_adds_publish_url`：干净 sqlite 升到 head ⇒ `publish_records` 含 `publish_url`，且 `platform_post_id` 保留。
- `test_downgrade_removes_publish_url`：downgrade 到 `obs1_password_reset_v1` ⇒ `publish_url` 移除。
- `test_heads_is_single`：升到 head 后再次 upgrade 幂等 + `alembic current` 可解析 ⇒ 链一致单 head。

## has_publish_url 判定规则全文

常量（`backend/routers/publishing.py`）：
```python
REAL_PUBLISH_URL_PLATFORMS = {"weibo"}
```
函数：
```python
def _has_real_publish_url(platform, publish_url) -> bool:
    if not platform or not publish_url:
        return False
    if platform not in REAL_PUBLISH_URL_PLATFORMS:   # 平台白名单
        return False
    return publish_url.startswith("http://") or publish_url.startswith("https://")
```
规则：**URL 非空 ∧ 平台 ∈ 白名单（当前仅 weibo） ∧ URL 以 http(s):// 开头**，三者同时成立才为 `true`。
理由注释已写入代码：头条/小红书管理页 URL 同为 https:// 开头，仅凭形态判不出 ⇒ 必须按平台判定。

## 存量回填：先查后回填（结论：无可回填行）

对开发库 `database/autograph_ai.db`（唯一有数据的库，工作树 database/ 无 db）实测：

| 查证 | SQL | 结果 |
|---|---|---|
| 各平台行数 | `SELECT platform, status, COUNT(*) ... GROUP BY platform,status` | wechat/success=73；xiaohongshu/success=34（共 107 行） |
| response_data 非空行数 | `SELECT COUNT(*) FROM publish_records WHERE response_data IS NOT NULL` | **0** |
| 形如 http% 的可回填行 | `... WHERE response_data LIKE 'http%'` | **0** |

**依据**：历史 bug 是把 `publish_url` 错位传给 `response_data` **参数位**；但失败/无 URL 路径下 `publish_url` 本身就是 `None`，且 107 条存量均为 wechat/xiaohongshu（这两类本就无内容 URL）。因此 `response_data` 恒为 NULL，**无 URL 可回填**。
⇒ **按卡「查不清就不回填」**：迁移**未写任何回填语句**，全部存量 `publish_url` 保持 NULL（页面显示「无 URL」）。**回填 0 行。**

## 变异测试结果

将 `_has_real_publish_url` 的平台白名单判定改为「URL 非空 + http(s) 即真」（去掉白名单）：

**变异前：** `tests/unit/test_p1_9_publish_url.py` → **11 passed**
**变异后：** → **4 failed, 7 passed**，变红的正是头条/小红书用例：
- `TestHasPublishUrlJudgment::test_toutiao_admin_url_false` FAILED
- `TestHasPublishUrlJudgment::test_xiaohongshu_admin_url_false` FAILED
- `TestMutationNonEmptyIsTrue::test_toutiao_admin_url_not_treated_real` FAILED
- `TestMutationNonEmptyIsTrue::test_xiaohongshu_admin_url_not_treated_real` FAILED

⇒ 证明单测确实守住了「平台白名单」这条规则（仅看形态会让头条/小红书管理页 URL 误判为真）。变异已**还原**，还原后恢复 11 passed。

## pytest 实跑输出

**目标用例（发布相关 + 迁移 + 守卫）：**
```
90 passed, 2 xfailed (tests/unit/test_p1_9_publish_url.py + migrations + test_publishing +
publishers + p1a_publish_consistency + qa_r2_batch_publish_status + integration/publishing_routes +
p2_quota_reset_guard)
```

**单测+迁移全量：**
```
1018 passed, 3 skipped (tests/unit tests/migrations)
```

**集成 tests/integration：**
```
216 passed, 9 failed, 10 skipped, 2 xfailed
```
9 个 failed **全部为既有 PG 环境用例**（`test_pgwrite_*`），失败原因实测为环境守卫主动跳转：
`Failed: 本用例必须在 PostgreSQL 环境运行（AG_TEST_DATABASE_URL=postgresql://.../xxx_test）… 当前 db_type='sqlite'`
—— 与本卡改动无关（工作树无 PG 测试凭据，沿用记忆中的既有 9 failed(pgwite) 基线）。

## 如何验证

- [x] `publish_records` 有真实 URL 列 `publish_url`（alembic 迁移新增）
- [x] `alembic heads` 迁移前/后均为单 head（贴输出）
- [x] 干净库能升到 head（迁移测试 3 passed）
- [x] `PublishRecord` 同步加 `publish_url`
- [x] 单条+批量两处 INSERT 参数错位已修正；`response_data` 语义在注释写明
- [x] 列表 SELECT 含 `pr.publish_url`；不再用 `platform_post_id` 冒充
- [x] `has_publish_url` 布尔，规则=平台白名单+非空+http(s) 前缀；微博 true / 头条小红书微信 false
- [x] 判定规则有常量+注释说明「为什么头条/小红书不算」
- [x] 存量回填先查后回填：查了什么/回 0 行/依据 已记录
- [x] 不改 `platform_post_id` 语义（原样返回）
- [x] 单测覆盖：微博成功 true / 头条小红书 false / 微信失败 false / url 与 post_id 独立
- [x] 变异后打红：去白名单⇒4 用例变红（附前后结果），已还原
- [x] pytest 通过（目标 90 passed；unit+migrations 全量 1018 passed）

## 风险 / 未做项

- **口径待产品确认（已按卡白名单先行）**：「哪些平台算真实 URL」当前白名单仅 weibo。若后续头条/小红书能产出真正内容详情页 URL，需评估加入白名单；若有平台要求把管理页也算「可跳转链接」，属产品口径，本卡未采纳（按卡裁定：管理页≠内容地址）。
- **response_data 未采集**：本卡将该列语义定为「publisher 原始响应快照（诊断用）」，当前发布流程传 `None`；若日后需要原始响应诊断，需另行采集，不在本卡范围。
- **未动前端**：`P1-9-FE` 依赖本卡的 `publish_url` + `has_publish_url` 字段（已就绪）。
- **既有 PG 用例**：`tests/integration/test_pgwrite_*` 9 failed 为环境缺失（无 PG 测试库凭据），非本卡引入。
