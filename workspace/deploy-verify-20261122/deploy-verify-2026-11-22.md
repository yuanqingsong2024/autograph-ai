# 本机 Docker 线上测试版 · 部署与验收报告（2026-11-22）

## 一、固定域名端到端验收（真实公网）

| 路径 | HTTP | 备注 |
|---|---|---|
| `/` | 200 | 首页 |
| `/login` | 200 | 登录页，浏览器实测渲染正常 |
| `/dashboard` | 200 | 登录后跳转成功，仪表盘完整渲染 |
| `/geo/ai-visibility` | 200 | AI 可见度追踪页，**零资源错误** |
| `/api/health` | 200 | 健康检查 |

固定域名：`https://autograph.storyfactory.dpdns.org`

## 二、缺陷修复的线上实证（真实 PostgreSQL）

| 缺陷 | 验证方式 | 结果 |
|---|---|---|
| BUG-PGWRITE-02（PG 写事务静默丢失） | 线上 POST `/api/v1/brand-profiles` | ✅ `success:true`，id=5，version_no=1；后端日志**无** ForeignKeyViolation |
| BUG-CIT405-01（GET /citation/track 405） | ① 旧端点仍 405（后端契约未改，符合预期）② 新端点 `GET /citation/tracks?page=1&page_size=1` 返回 `{"total":0,"page":1,"page_size":1,"tracks":[]}` | ✅ 前端期望的 `data.tracks` 字段与后端契约完全对齐 |

## 三、测试基线（develop `329d1389`，worktree `.worktrees/verify-develop`）

- 后端（SQLite 默认环境）：`1465 passed / 3 failed` —— 3 个失败是
  `test_pgwrite_execute_query_commit.py` 的 **fail-closed 守卫**
  （用例要求 `AG_TEST_DATABASE_URL` 为 PostgreSQL，SQLite 下主动失败），非缺陷。
- 后端（真实 PostgreSQL 16，127.0.0.1:55432）：同一文件 `4 passed`
  （含变异鉴别力用例）✅
- 后端（真实 PostgreSQL，**全量**）：`114 failed / 1352 passed / 8 skipped / 2 xfailed`
  → 失败全部集中在**配额链路**，根因唯一：
  `backend/services/quota_engine.py:54` → `sqlalchemy.exc.ArgumentError:
  List argument must consist only with dictionaries`。
  该缺陷已派单 `t_44656ae9`（running），实测证据见
  `workspace/t_44656ae9/quota-pg-evidence.md`。
- 前端：`32 files / 351 passed / 3 skipped`，typecheck RC=0。

## 四、隧道与链路（重要限制）

### 修复的问题
1. **僵尸 connector**：曾有两个 `cloudflared` 进程指向同一隧道（一个无 `--config`
   的孤儿），Cloudflare 侧只保留一个，导致间歇 530。
   已清理，现在 `ps` 中只有一个，launchd 服务
   `com.soloforge.storyfactory-tunnel` 为唯一权威实例。
2. **QUIC 流僵死**：日志 `failed to accept QUIC stream: timeout: no recent network activity`
   ⇒ 请求 30s 超时而隧道无 ERR。已将 launchd plist 改为 `--protocol http2`
   （备份：`com.soloforge.storyfactory-tunnel.plist.bak-http2`），
   隧道现注册 4 条 http2 连接（lax01/05/09/13），`total_requests` 计数正常增长。

### 仍存在的限制（物理层面，非配置缺陷）
- 本机公网出口在中国，Cloudflare 把该 zone 分配到 **LAX（洛杉矶）** 边缘
  （`cf-ray` 头可见 `-LAX`）。基础 RTT **190ms+**，抖动时 TLS 握手可达 10s+。
- 连续 15 次采样：`13/15` 成功，延迟 1.3s–26s，2 次 30s 超时。
- 对照组：老域名 `storyfactory.dpdns.org` 表现**相同**（同样超时），
  证明与 autograph 的应用、Docker、隧道配置**无关**。
- 分层定位结论：本地 9290 = 6ms / 本地后端 8488 = 120ms /
  边缘 TCP = 190ms+ / 隧道计数正常增长 ⇒ 判定为**跨境链路限制**。

**含义**：本测试版适合功能验收与内部试用；面向国内用户的正式上线
应改用境内或香港/日本边缘的部署（Railway/Vercel 亚洲区或国内云）。

## 五、遗留

| 卡 | 状态 | 内容 |
|---|---|---|
| `t_44656ae9` | running | quota_engine PG 参数绑定缺陷（影响面大：PG 下 ~115 个测试失败，配额类端点全 500） |
| `t_8aabf6b7` | running | `CollectorManager()` 缺 `config_manager` + `is_session_expired` 时区错位 |

## 六、口径更正记录

- 「Actions 分钟用尽」——**撤回**，只能证明 runner 未分配（`duration_ms=0`、`billable=null`）。
- 「PG 事务写入影响 15+ 服务层文件」——**更正**为 3 个写点
  （`brand_profile_service.py:94`、`workflows.py:362`、`temp_results.py:610`）。
- 「`frontend/vercel.json` 指向真实生产后端」——**证伪**，仓库无真值；
  `yourusername.up.railway.app` 为未替换占位符（返回 `Application not found`）。

所有数据库口令、JWT secret、Cloudflare 凭据、token、测试账号密码均为 `[REDACTED]`。
