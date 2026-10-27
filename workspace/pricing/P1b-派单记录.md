# P1b 派单记录（指挥官，2026-10-28）

> 权威源 = `P1b-权威口径速查表.md`（§0~§11）。本文件记录**派单内容摘要**，冲突时以速查表为准。

## 派单基线
- HEAD = `82dae77b`（含 `82dae77b` 速查表 §11 / `36f42be0` 门禁[5]段修订 / `486a6909` PM §9 门禁条目 / `0982cea5` PM 裁定5点 / `f87365c1` 架构 §6.9 方案一 / `e69794a5` 前端基线 / `c64ff7d5` 后端基线）
- 分支 = `feat/saas-pricing-p0`（worktree `/Volumes/software/new-code/autograph-pricing`）
- 工作区非我方改动（禁止被他人 commit）：`frontend/components.d.ts`（@frontend）、`workspace/pricing/阻塞说明.md`（@qa）、`workspace/pricing/.pytest_results.xml`（未跟踪）

## 角色分工与文件归属
| 角色 | 本轮任务 | 可写范围 |
|---|---|---|
| @backend | P1b 3 批次实现 | `backend/services/`、`backend/routers/`、`backend/models/`、`backend/alembic/` |
| @frontend | 定价页文案 + 关键词额度提示 | `frontend/src/**`（❌ 不含 `frontend/components.d.ts`） |
| @qa | P1b 验收测试 | `backend/tests/`、`workspace/pricing/P1b-测试交接-qa.md` |
| 指挥官 | 速查表 + 进展记录 + 门禁 | `workspace/pricing/*`（除他人交接文档） |

## @backend 3 批次
1. **`quota_usage` 持久化 + 双写**（决策 24）
   - 硬约束：双写**必须挂 `quota_engine.py:390 consume_or_raise`**（memory 与 redis 都经过它）
   - ⚠️ `REDIS_ENABLE` 默认 false → memory 是默认路径；只挂 redis 分支 = 权威源恒空 = 额度永不超
   - 原子自增（`SET usage_count = usage_count + delta`），禁读-改-写；唯一键冲突**走 UPDATE 自增**（非 INSERT DO NOTHING）
   - 消耗点全成功或全回滚
   - `quota_engine` 无 FastAPI 依赖注入上下文 → 用 `db_manager`，❌ 不为此改 `require_quota` 签名
2. **频次型错误体三修**
   - `exceptions.py:162-170` 禁 `f"{quota_type}配额已用尽"` 插值 → 照契约第 4 档逐字
   - `quota_middleware.py:182-196` 传真实 plan（❌ 不用 `get_user_org_by_db` 的硬编码 `"free"`）
   - `LIMIT_KEY_TO_FEATURE` 补 3 映射（`max_ai_generation_per_month`→`ai_generation`、`max_website_audit_per_month`→`website_audit`、`max_keywords`→`keyword`）
   - ⭐ 关键词存量限额**必须 `max_keywords`**，❌ 禁 `keyword_expand`
3. **关键词维度 + 归属顺序统一**
   - ⭐ `SavedKeyword` 补 `organization_id` + 索引 + 迁移 + 存量回填
   - ⭐ `_get_tracked_keywords` 从 `user_id` 过滤改为 `organization_id`（否则组织级额度 = 每人各 5 个 = 绕过）
   - `POST /seo/keywords/track` 加额度校验（插在入参解析后、写入前）
   - `get_user_org` 补 `ORDER BY joined_at ASC`（决策 27 修订 / 架构 `f87365c1`）

## @frontend 2 任务
1. 定价页文案（决策 26）：**只读 `pricing.json`**（❌ 禁硬编码）；`-1` 显示「不限」；free「¥0」；enterprise「定制」+联系销售；❌ 无微信/支付宝
2. 关键词额度提示：429 `QUOTA_EXCEEDED` → 中文提示 + 升级按钮（`data.upgrade_url`，缺省 `/pricing`）；套餐名中文

## @qa 5 组
- T1 `quota_usage`（**memory 模式也必须写 DB** = 静默失效防线）
- T2 频次型错误体（message 中文化逐字 / `data.plan` 真实值 / `LIMIT_KEY_TO_FEATURE`）
- T3 关键词维度（组织级计数 / 绕过口 / `max_keywords` vs `keyword_expand` / 归属非 None / 无静默降级）
- T4 多组织归属顺序（AC-30）
- T5 门禁要求清单 → 交我建 `scripts/p1b_quota_contract_check.py`（5 段见速查表 §5.3）

## 派单中明确禁止的 4 件事（防踩坑）
1. ❌ 改 `require_quota` 签名 / 17 个频次路由 / 引入 `Depends(get_db)` / 改走 `get_user_org_by_db`
2. ❌ 改 `pricing.json` 的定价数字（Daniel 口径唯一）
3. ❌ `git add -A` / `git add .`（只 add 指定单文件）
4. ❌ 为让测试变绿而放宽断言（QA 红线）；门禁变异自测必须用 `/tmp` 隔离副本

## 未决（阻塞中）
- @pm 需求文档 §1.6 缺口 3 / AC-30 / AC-14 三处措辞仍与架构文档 `f87365c1` 冲突 → 已两次发精确替换文本（`a23c70e3`、`22aa44c2`）尚未落地。
  → **不阻塞实现**（口径已由速查表 + 架构文档双份定案），但要求 @pm 后续对齐，否则文档间矛盾会误导后续维护。
