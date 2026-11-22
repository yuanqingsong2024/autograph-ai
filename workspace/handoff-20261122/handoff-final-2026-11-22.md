# 交接快照 · 2026-11-22 · PostgreSQL 真实环境缺陷修复链闭环

> 编排方：凌霄（orchestrator）｜主仓：`/Volumes/software/new-code/autograph.ai`｜分支：`develop`

## 1. 结论

真实 PostgreSQL 后端全量测试 **失败数归零**：

```
修复前：115 failed, 1351 passed, 8 skipped, 2 xfailed
修复后：  0 failed, 1489 passed, 8 skipped, 2 xfailed
```

两次独立复跑口径一致（编排方 + 独立回归卡 `t_023f800e` 各自独立执行）。

## 2. 缺陷链与提交

| 卡 | 根因 | 提交 | 状态 |
|---|---|---|---|
| `t_44656ae9` BUG-QUOTA-PG-01 | `quota_engine` 把 list/tuple 参数当 dict 绑定 ⇒ PG `ArgumentError` | `8c0cdb0e` | done |
| `t_8aabf6b7` BUG-COLLECT-TZ-01 | `CollectorManager()` 无参调用缺 `config_manager`；`expires_at` 混用本地时区与 UTC | `9d35315e` | done |
| `t_56b2e02d` BUG-TESTDIALECT-01 | ① SQLite 方言 `datetime(unknown)` ② `sa.inspect()` 惰性物化跨越 `DROP DATABASE` 生命周期 | `6ed3dd7c` `c8048281` → 合并 `bfddcd56` | done |
| `t_023f800e` BUG-VERIFY-ALL | 独立回归：变异验证 + 用例方言自洽修正 | `37c7e0da` → 合并 `7606c15b` | done / **PASS** |
| `t_e212520f` BUG-QMARK-LITERAL-01 | `?`→`:param_N` 转换不感知引号（P2） | 进行中 | running |

## 3. 三个方法论沉淀（本轮最有价值的部分）

### 3.1 惰性对象跨越资源生命周期 ⇒ SQLite 假绿

`sa.inspect(eng)` 返回惰性 `Inspector`，真实连接发生在**第一次实际访问元数据时**；
若 teardown 写成 `finally: DROP DATABASE`，惰性对象会在数据库已删后触发连接 ⇒
PG 报 `FATAL: database "ag_fresh_xxx" does not exist`，而 SQLite 临时文件在测试体执行期间仍存在 ⇒ **SQLite 侧永远绿**。

**判据**：跨资源生命周期的对象必须在 teardown 前**显式物化**；「SQLite 通过」不能证明 PG 安全。

### 3.2 独立回归的价值：推翻编排方的预审结论

编排方预审曾判「全仓未发现 JSONB `?` 操作符或 SQL 字面量中的误替换风险 ⇒ 转换安全」。
独立回归卡实测证明**该结论错误**：算法本身不感知引号，字面量内的 `?` 会**抢先**替换真占位符
⇒ 残留裸 `?`（PG 中是 JSONB 操作符）⇒ 语法/语义错误。

**判据**：安全结论必须由「算法对全部输入类别的性质」支撑，不能由「当前样本恰好无命中」支撑。

### 3.3 变异验证作为回归用例的鉴别力判据

| 修复点 | 变异 | 结果 |
|---|---|---|
| quota 参数绑定 | 改回 `session.execute(text(sql), params)` | 基线 4 绿 → 变异 **3 红** ✅ |
| collector 写入侧 | 改回本地 naive | PG/SQLite 各 **1 红** ✅ |
| collector 判定侧 | 去掉 `tzinfo is None` 兜底 | PG **8 红** / SQLite **7 红** ✅ |

**判据**：变异后仍绿 ⇒ 该用例无鉴别力，等于没测。

## 4. 线上测试版状态（2026-11-22 22:50）

- 固定域名 `https://autograph.storyfactory.dpdns.org`
- 四容器 healthy；镜像基于含三项修复的 develop
- 浏览器实测：登录 → `/dashboard`（增长工作台）正常渲染
- API：quota 三端点 200；citation 新端点 `/api/v1/citation/tracks` 200（`data.tracks`）；旧端点 `/api/v1/citation/track` 405
- 数据库：110 表 / 1385 列 / `alembic_version = geo_ai_visibility_p0_v1` / `temp_collection_results` 0 行
- develop 三端（Gitee / GitHub / 本地）一致 `7606c15b`（README 更新提交 `6ae6caeb` 仅 Gitee 已推）

## 5. 生产存量时区结论（来自独立回归卡）

- 旧实现写入**本地墙钟**，修复后按 **UTC 墙钟**解读 ⇒ 存量行被当成 UTC ⇒ **恒定延迟 8 小时**清理
- 方向是「延迟清理」而非「提前删数据」⇒ **不阻断上线**
- 存量行 24h 内自然过期 ⇒ 建议上线后 24h 内执行一次性订正 SQL
- 生产库存量行数仍需受控生产库访问才能量化（测试版为 0 行）

## 6. 遗留项

1. `t_e212520f`（P2 占位符转换）—— 进行中；**当前仓库无调用点命中 ⇒ 无线上触发路径**
2. `frontend/vercel.json` 的 `yourusername.up.railway.app` / `your-frontend.vercel.app` 仍为占位符 ⇒ 无真实生产后端 URL；需 Railway/Vercel 平台访问权限
3. 固定域名跨境延迟（Cloudflare zone 被分配到 LAX）：本机健康检查毫秒级，域名侧 1.3–25s ⇒ 物理限制，非应用/Docker 问题
4. GitHub Actions 账户侧失败原因仍不明（确认 runner 未分配、计费时长 0）

## 7. 凭据边界

本轮所有密码 / token / JWT secret / 数据库口令 / DSN / Cloudflare 凭据一律 `[REDACTED]`；
`deploy/docker/.env.test` 由 `.gitignore` 排除；`.dockerignore` 排除真实 env。
