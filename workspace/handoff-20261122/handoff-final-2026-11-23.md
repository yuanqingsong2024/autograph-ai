# 最终交接 · 2026-11-23 · 本机 Docker 线上测试版 + PostgreSQL 真实环境缺陷修复链（全闭环）

> 编排方：凌霄（orchestrator）｜主仓 `/Volumes/software/new-code/autograph.ai`｜分支 `develop` @ `7e2d6ad5`
> 固定域名：<https://autograph.storyfactory.dpdns.org>

## 1. 一句话结论

**真实 PostgreSQL 下后端全量测试失败数 = 0**，线上测试版四容器 healthy，固定域名浏览器端到端可用。

```
起点：115 failed, 1351 passed, 8 skipped, 2 xfailed
终点：  0 failed, 1502 passed, 8 skipped, 2 xfailed   ← 编排方在合并后的 develop 上亲自复跑
```

## 2. 缺陷链全表

| 卡 | 缺陷 | 严重度 | 提交 | 状态 |
|---|---|---|---|---|
| `t_44656ae9` | `quota_engine` PG list 参数当 dict 绑定 ⇒ `ArgumentError` | P0 | `8c0cdb0e` | done |
| `t_8aabf6b7` | `CollectorManager()` 缺 `config_manager`；`expires_at` 时区混用 | P0/P1 | `9d35315e` | done |
| `t_56b2e02d` | SQLite 方言 + `sa.inspect()` 惰性跨越 `DROP DATABASE` 生命周期 | P1 | `6ed3dd7c` `c8048281` → `bfddcd56` | done |
| `t_023f800e` | 独立回归验收（变异验证 + 用例方言自洽） | — | `37c7e0da` → `7606c15b` | done **PASS** |
| `t_e212520f` | `?`→`:param_N` 转换不感知引号（字面量内 `?` 抢先替换真占位符） | P2 | `cc1af0fa` → 合并 `7e2d6ad5` | done **PASS** |
| `t_3498884f` | `Procfile` 启动契约（`main:app` ⇒ 必现 ImportError） | P0 | `cb45787c` | done |
| `t_f0772e47` | `frontend/vercel.json` 占位符后端 URL | P1 | `329d1389` | done |

**远端**：Gitee / GitHub / 本地 develop 三端一致 `7e2d6ad5`（`git ls-remote` 直查确认）。

## 3. 五个方法论沉淀（本轮真正的产出）

### 3.1 惰性对象跨越资源生命周期 ⇒ SQLite 假绿
`sa.inspect(eng)` 惰性连接，真实连接发生在首次访问元数据时；若 teardown 写 `finally: DROP DATABASE`，
则 PG 报 `database does not exist`，而 SQLite 临时文件在测试体执行期间仍存在 ⇒ **SQLite 永远绿**。
**判据**：跨资源生命周期的对象必须在 teardown 前显式物化。

### 3.2 安全结论不能由「当前样本无命中」支撑
编排方曾判「全仓无 JSONB `?` 操作符 ⇒ 转换无误伤风险」⇒ **被独立回归卡推翻**：
算法本身不感知引号。**判据**：安全结论须由算法对全部输入类别的性质支撑。

### 3.3 变异验证 = 回归用例的鉴别力判据
quota（改回 `execute(text, params)`）4 绿→3 红；collector 写入侧 1 红；collector 判定侧 PG 8 红/SQLite 7 红；
qmark（编排方亲自把实现替换成旧算法）13 绿→**13 红**。
**判据**：变异后仍绿 ⇒ 该用例无鉴别力，等于没测。

### 3.4 ERROR ≠ FAILURE：守卫阻断要单独识别
`quota_reset_guard` 因验收库名不含 `test` 而 `raise RuntimeError` ⇒ 表现为 **13 errors**（setup 阶段），
不是 failures。若只看计数会误判「用例坏了」⇒ 判据须看「是否进入测试体」。

### 3.5 同一算法多处实现 = 口径分裂温床
qmark 缺陷在 4 处（quota_engine / database_config ×2 / **execute_insert**）。卡面只点名 2 条，
worker 主动把 `execute_insert` 一并收敛并显式登记供复核 ⇒ 判断正确。

## 4. 线上测试版验收（2026-11-23 00:40）

| 项 | 结果 |
|---|---|
| 容器 | backend / frontend / pg / redis **全部 healthy** |
| 本地网关 `9290/api/health` | 200，6.4 ms |
| 固定域名 `/api/health` | 200，3.7 s（跨境 LAX 链路） |
| quota 三端点 | 200 / 200 / 200 |
| citation 新端点 `/api/v1/citation/tracks?page_size=1` | 200（`data.tracks`） |
| citation 旧端点 `/api/v1/citation/track` | 405（预期） |
| 后端近 10 分钟历史错误签名计数 | **0** |
| 数据库 | 110 表 / head `geo_ai_visibility_p0_v1` / `temp_collection_results` 0 行 |
| 浏览器 | 登录 → `/dashboard` 正常；`/geo/ai-visibility` 正常渲染 |

## 5. 生产存量时区结论（重要）

旧实现写**本地墙钟**，修复后按 **UTC 墙钟**解读 ⇒ 存量行被当 UTC ⇒ **恒定延迟 8 小时**清理。
- 方向是「延迟清理」而非「提前删数据」⇒ **不阻断上线**
- 存量行 24h 内自然过期 ⇒ 建议上线后 24h 内执行一次性订正 SQL
- 存量行数仍需受控生产库访问才能量化（测试版 0 行）

## 6. 遗留项

1. **PG JSONB 存在操作符 `data ? 'key'`** 与位置占位符同形，词法扫描无法区分 ⇒ 本转换会当占位符。
   全仓 grep 无命中 ⇒ 无线上触发路径。规避写法：dict 参数分支 / `@>` / `jsonb_exists()`。
2. **dollar-quoted 字符串 `$$…$$`** 未处理（词法扫描固有盲区），仓库无此写法。
3. `frontend/vercel.json` 的 `yourusername.up.railway.app` / `your-frontend.vercel.app` 仍为占位符
   ⇒ 无真实生产后端 URL；需 Railway / Vercel 平台访问权限。
4. 固定域名跨境延迟（Cloudflare zone 被分配到 LAX）：本机毫秒级、域名侧 1.3–25 s ⇒ 物理限制。
5. GitHub Actions 账户侧失败原因不明（确认 runner 未分配、计费时长 0）。

## 7. 凭据边界

密码 / token / JWT secret / 数据库口令 / DSN / Cloudflare 凭据全部 `[REDACTED]`；
`deploy/docker/.env.test` 由 `.gitignore` 排除；`.dockerignore` 排除真实 env。
