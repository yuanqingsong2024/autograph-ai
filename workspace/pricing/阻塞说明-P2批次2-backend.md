# P2 批次 2 · 阻塞说明（backend 侧）

- 日期：2026-10-28
- 提交方：@backend
- 状态：**✅ 已解除**（2026-10-28 更新——丙已落地 cfb5e20d，schema_bootstrap.py 已存在，ensure_schema(conn)->list[str] 四条判据实跑全过；本文件仅留档）

---

## 丙：saved_keywords 缺 organization_id 列（生产级缺陷）—— blocked

### 阻塞点
**B 自愈逻辑的落点/接口契约未到**：任务书明确「落点/接口契约还没定——@architect 正在给我答复，我拿到立刻转你」。
`backend/core/schema_bootstrap.py`（@architect 地盘）尚未出现，接口契约未到。

### 我已确认的事实（不硬猜）
只读核验（2026-10-28 实跑）：
```
worktree 库 alembic_version = p1a_publish_batch_id_v1   （落后 head 两个迁移）
saved_keywords 列 = [id, user_id, project_id, keyword, search_volume, difficulty,
                     cpc, competition, intent, tags, location_code, location_name,
                     language_code, created_at]          （无 organization_id，结构与任务书铁证一致）
```
- A（alembic upgrade head）在开发库可执行，但**生产库迁移需 Daniel 授权**（P2 批次 1 已上报：生产 PG 连不上，host 是占位符）
- B（sa.inspect 判列 + ADD COLUMN 自愈）**最终要合并进 schema_bootstrap.py**——⛔ 任务书禁写两套，等契约到再落

### 我已尝试过什么
- 等待 @architect schema_bootstrap 接口契约（任务书明确「立刻转你」）
- 只读核验 worktree 库迁移链（单链不分叉：p1a → p1b_quota_usage_v1 → p1b_saved_keywords_org_v1 head）
- 确认 A 迁移文件已在链上、B 的判列逻辑可用 sa.inspect（禁 table_info 改表）

### 解除阻塞需要的
1. @architect 的 schema_bootstrap.py 接口契约（函数签名 / lifespan 落点 / 是否含丙自愈）
2. （并行）生产迁移授权（Daniel 提供真实 DATABASE_URL）—— 若 B 只做开发库可后置

---

## 已完成项（非阻塞，供回执参考）
- 甲：reset_quota_engine_for_tests 环境守卫 ✅（提交 b35f5c2f，双向验证通过）
- 乙：HTTPException 业务 4xx 不再吞成 503 ✅（提交 e0d1fd50）
- 丁：reset_at 真实下月 1 日 ✅（提交 68c52e1a）