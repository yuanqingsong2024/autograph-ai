# P2 · saved_keywords 缺列穷举核验报告（backend）

- 日期：2026-10-28
- 提交方：@backend
- 快照：HEAD=1884b438
- 性质：**只读**（sqlite uri mode=ro，零写操作；生产 PG 无凭据未核验不猜测）

---

## 一、穷举核验结果（指挥官 §三① 要求）

| 库 | alembic_version | saved_keywords 含 organization_id | quota_usage 表 | 表数 |
|---|---|---|---|---|
| `autograph.ai/database/autograph_ai.db`（主仓真实开发库） | `geo_mentions_sentiment_v1` | **❌ 缺列** | 无 | 109 |
| `autograph.ai/backend/autograph.db`（老空壳） | 无 alembic_version 表 | **❌ 缺列** | 无 | 26 |
| `autograph-pricing/database/autograph_ai.db`（worktree 副本） | `p1a_publish_batch_id_v1` | **✅ 已有列** | 有 | 106 |
| 生产 Railway PostgreSQL | 无凭据（DATABASE_URL host 为占位符字面量）→ **未核验，不猜测** | ❓ | ❓ | — |

**关键发现**：
1. **worktree 副本现已自愈**——`saved_keywords` 已有 `organization_id` 列（此前缺列，@architect 的 `schema_bootstrap.ensure_schema` 已在 main.py lifespan 被调用并补列；这是 B 方案生效的活证据）。
2. **主仓真实开发库缺列**（alembic 停在 geo_mentions_sentiment_v1，从未跑 P1a/P1b 迁移）——⚠️ 这是真实开发库，若跑关键词相关功能会报 `no such column`。
3. 老空壳（autograph.db）亦缺列，但仅 26 表/无业务数据，风险低。

## 二、修复方案（A+B 双轨，§三②）

- **修法 A（alembic 迁移）**：`alembic upgrade head`——只解决「副本库/测试库」；主仓/生产库需 Daniel 授权 + 迁移文件合并进主仓链（P1a/P1b 迁移目前只在 worktree 链）。
- **修法 B（schema_bootstrap 自愈）**：**已落地在链**（cfb5e20d）——`backend/core/schema_bootstrap.py` `ensure_schema(conn)` 用 `sa.inspect` 判列存在（禁 PRAGMA 改表）→ `ALTER TABLE saved_keywords ADD COLUMN organization_id INTEGER`（幂等，列在则跳过）；main.py lifespan（:228/:232）先于 create_all / rebuild_cache 无条件执行（fail-fast）。**任何**未跑迁移的库启动即自愈。
- **防线合并①**：`DELETE FROM quota_usage` 守卫（b35f5c2f）已按「目标库 alembic_version 含 p1b_* 才允许 DELETE」判定——历史库禁删，与指挥官建议一致。

## 三、历史库自愈实测（隔离测试库，不碰真实库）

```
首次 ensure_schema 返回: ['ALTER TABLE saved_keywords ADD COLUMN organization_id INTEGER']
自愈后列: ['id', 'user_id', 'keyword', 'organization_id']
二次 ensure_schema 返回: [] (幂等跳过)
✅ 缺列→补列→幂等 全部通过
```

## 四、待 Daniel 授权项

1. 主仓真实开发库（alembic 停 geo_mentions_sentiment_v1）跑迁移或让其走 schema_bootstrap 自愈（后者零授权，前者需授权）
2. 生产 Railway PG（无凭据；需只读凭据核验 + 授权迁移）