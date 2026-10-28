# P2 批次 1 · 生产库迁移状态只读核验报告（AC-P2-14 / AC-P2-15）

- 角色：backend（P2 批次 1 第一件）
- 日期：2026-10-28
- 核验性质：**只读**（仅 SELECT / alembic current / alembic heads / lsof / ping / railway whoami）
- 结论先行：**生产 PG 无法连接（连接失败，非未核验）**；本地/开发库迁移状态已取证。上线计划见文末（AC-P2-15）。

---

## 一、生产连接证据链（不猜测，全部实跑）

### 1. 生产 DATABASE_URL 来源（主仓 autograph.ai/backend/.env）
```
DATABASE_URL=postgresql://user:***@host:5432/autograph
```
（密码已脱敏；user 与 host 均为字面量，host 非真实地址）

### 2. host 解析测试
```
ping: cannot resolve host: Unknown host
```
→ `.env` 中 host 是**占位符**（非可解析域名/IP），无法建立连接。

### 3. 本地 PG 监听
```
lsof -iTCP:5432 -sTCP:LISTEN → 空（无任何 PG 进程监听本机 5432）
```
→ 非「端口转发 / 本地 PG」路径。

### 4. Railway（P2 需求文档提到的生产部署）
```
railway whoami → Unauthorized. Please login with `railway login`
```
→ CLI 未登录，无法获取 Railway 注入的 DATABASE_URL 与只读查询权限。

### 5. psycopg2 直连实测（SQLAlchemy engine，connect_timeout=8）
```
OperationalError: could not translate host name "host" to address: nodename nor servname provided
```
→ 三重复核一致：**生产 PG 当前不可连**。

> ⛔ 按指挥官硬约束：**不猜测、不编造 SQL 审计记录**；连接失败如实上报。
> ⛔ 未对生产 PG 执行任何写操作（无 upgrade / UPDATE / CREATE / DELETE）。
> ⛔ 未擅自切 live / 未擅自上线。

---

## 二、可核验对象（只读已执行）

### 1. alembic 迁移链（worktree autograph-pricing/backend，P1a/P1b 归属链）
```
alembic heads（backend/ 下执行）：
  p1b_saved_keywords_org_v1 (head)

versions 目录关键链：
  p1b_quota_usage_v1        down_revision = p1a_publish_batch_id_v1
  p1b_saved_keywords_org_v1 down_revision = p1b_quota_usage_v1
→ 单链不分叉：… → p1a_publish_batch_id_v1 → p1b_quota_usage_v1 → p1b_saved_keywords_org_v1
```

### 2. 主仓 autograph.ai（真实运行目录）alembic 状态
```
alembic heads（主仓 backend/ 下执行）：
  geo_mentions_sentiment_v1 (head)
alembic current（主仓 database/autograph_ai.db）：
  geo_mentions_sentiment_v1
```
→ ⚠️ **主仓迁移链不含 P1a/P1b 迁移文件**（versions/ 目录仅历史迁移，无 p1a_*/p1b_*），
真实运行库 alembic 版本停在 `geo_mentions_sentiment_v1` —— **从未跑过 P1a/P1b 迁移**。

### 3. worktree 开发库 database/autograph_ai.db（只读 sqlite3）
```
quota_usage:     存在（表）
saved_keywords:  存在（表，0 行）
alembic_version: p1a_publish_batch_id_v1
```
→ ⚠️ worktree 开发库 alembic 版本停在 **p1a_publish_batch_id_v1**，**未跑到 P1b 两个迁移**。
表存在（quota_usage/saved_keywords）是**代码 create_all 建表**的结果，不是 alembic 迁移标记
（这与指挥官 §35「副本库 ≠ 真实运行库」教训一致，0 行 saved_keywords 佐证）。

---

## 三、AC-P2-15：上线计划（待 Daniel 授权，⛔ 不自行执行）

### 目标
在**真实生产库**（远端 PostgreSQL，DATABASE_URL 待真实值）上把 P1a + P1b 迁移跑齐，
使 `alembic_version` 从当前值推进到 `p1b_saved_keywords_org_v1`（head）。

### 前置（阻塞项，需要 Daniel / 部署方提供）
1. **真实 DATABASE_URL**：当前 `.env` host 是占位符，需 Daniel 提供可连的真实远端 PG
   （Railway 注入值或生产 RDS 地址），并确认访问网络可达（本机 -> 生产 5432）。
2. **执行授权**：指挥官明示「不擅自切 live / 不擅自上线 / 不擅自执行 upgrade」→
   必须由 Daniel 授权后，在**真实运行目录**（主仓 autograph.ai/backend，而非 worktree）执行。

### 执行步骤（授权后，只读已核验过链，写步骤待执行）
```bash
# ① 确认迁移文件入主仓（P1a/P1b 迁移需合并进主仓 alembic/versions —— 目前主仓无这些文件）
#    ⚠️ 这步属代码合并（@architect/@orchestrator 协调），不是 DB 写
# ② 真实运行目录 + 真实 DATABASE_URL 下：
cd /Volumes/software/new-code/autograph.ai/backend
export DATABASE_URL='<真实值>'          # Daniel 提供
venv/bin/python -m alembic upgrade head   # 只读链已验证单链不分叉
# ③ 验证（只读）：
venv/bin/python -m alembic current        # 期望 p1b_saved_keywords_org_v1
#    + 只读 SQL：
#    SELECT count(*) FROM quota_usage;
#    SELECT count(*) FROM saved_keywords;
#    SELECT version_num FROM alembic_version;
```

### 风险与回滚
- 迁移幂等（alembic 版本表控制，重复执行 no-op）。
- `p1b_quota_usage_v1` / `p1b_saved_keywords_org_v1` 均有 down_revision 对称
  （可 downgrade 回 p1a_publish_batch_id_v1 / p1b_quota_usage_v1）。
- 存量数据：迁移均为**加列/建表**（organization_id 列 nullable、quota_usage 新表、
  saved_keywords.organization_id），不破坏存量行。

### 待决策项（报指挥官/@pm）
- 生产迁移的**执行窗口**（低峰期？）、**执行人**（Daniel 或授权后 backend 执行）。
- 主仓迁移文件合并的**来源**（worktree 链 → 主仓），是否由 @architect 走 PR。

---

## 四、附：本轮 P2 批次 1 第二件（中间件 503 兜底）已独立提交
- 提交：`feat(p2): PM 决策 34 中间件 503 兜底全落点覆盖（AC-P2-12/13）`
- 2 文件 14+/5-（backend/routers/quota.py + backend/middleware/quota_middleware.py）
- AC-P2-12 实测 PASS（DB 真失败 → 503）；AC-P2-13 实测 PASS（no such table → 容错 None）
- 全量 1181 passed / 0 failed / 2 xfailed（exit=0）
