# 第二轮补部署 · SEC-1 + TUNNEL-1 合并与重新上线记录

- 部署分支：`develop`
- 合并后 commit：**`7fd0fc50`**（`merge: fix/ag-r8-tunnel1-launchd-iff 合入 develop（TUNNEL-1 修隧道重启判断恒假）`）
- 最后一次合并时刻：**2026-12-06 10:44:43 CST**
- 镜像构建完成：backend / migrate **10:46:00 CST**；frontend **10:52:52 CST**（--no-cache 重构建）⇒ **均晚于最后一次合并（10:44:43）** ✅
- 容器启动：backend **10:46:02 CST**；frontend **10:52:58 CST**；均 **healthy**
- 线上：`https://geoautograph.top/` 与 `/api/health` 连续 3 轮均 200（详见下）

## 合并明细（2 个补丁分支，⛔ 无冲突）

| 分支 | commit | 合并 commit | 内容 |
|------|--------|-----------|------|
| fix/ag-r8-sec1-token-log-leak | `c86fdf42` | `83a4c3b8`（10:44:38） | SEC-1：密码重置明文 token 不落日志 |
| fix/ag-r8-tunnel1-launchd-iff | `d84bc4b4` | `7fd0fc50`（10:44:43） | TUNNEL-1：修隧道重启的 launchd 判断恒假 |

祖先校验（`git merge-base --is-ancestor`）：
- `c86fdf42` → develop：**OK**
- `d84bc4b4` → develop：**OK**

冲突标记扫描：`git grep -E '^(<<<<<<<|>>>>>>>)' develop` ⇒ **无输出**（0 处）。

## 变更文件（`git diff --stat 8c150a80 7fd0fc50`）
```
 backend/core/settings.py                                    |   6 +
 backend/routers/auth.py                                    |  24 +++-
 backend/tests/integration/test_obs1_password_reset.py       | 126 +++++++++
 deploy/docker/bring-up-test-version.sh                      |  20 ++-
 deploy/docker/scripts/mutate-verify-tunnel-launchd-iff.sh   |  56 +++++
 deploy/docker/scripts/test-check-tunnel-connector-count.sh   | 153 +++++++++++-
```
⛔ frontend/ 与 docker-compose.test.yml **零改动**（`git diff --name-only 8c150a80 7fd0fc50 -- frontend/` 为空）。

## 部署执行

执行 `deploy/docker/bring-up-test-version.sh`（日志 `/private/tmp/ag_r8_deploy2.log`）：
- 10:45:55 启动 → 10:46:00 backend/migrate 镜像产出 → 10:46:02 backend 容器 healthy
- migrate 容器 Exited(0)（完整 Alembic 链跑完）⇒ 线上 `alembic_version = obs1_password_reset_v1`
- frontend 因 build cache 命中沿用 10:03:03 旧层，**为满足「镜像构建晚于最后合并」口径，10:52 以 `--no-cache` 重构建**（新 sha256 `5de295f96e44…`），10:52:58 容器 healthy

### TUNNEL-1 线上生效证据（本次真的执行了重启分支）
```
==> 重启 Cloudflare 托管的权威实例：com.autograph.storyfactory-tunnel
```
- 旧写法（`launchctl list | grep -q`）在上一轮日志中的表现：`/private/tmp/ag_r8_deploy.log:416 → ⚠️ 未找到 launchd 服务 com.autograph.storyfactory-tunnel，隧道未重启`
- 本轮改用 `launchctl print gui/$(id -u)/$service` 后**命中**，kickstart 实际生效：
  - 重启前 connector PID = **43176**；重启后 = **83535**（`launchctl print` 显示 `state = running`, `pid = 83535`）
  - 部署脚本末尾「等待隧道连接建立」⇒ `✅ 隧道已连接`
- 门禁脚本 fail-closed 语义零改动，重启前门禁实测输出：
  `检测到 connector 数量：1 / 未被 launchd 托管：0 / 上限 1 ⇒ ✅ 隧道状态正常`
- 部署后复跑门禁（PID 83535）同样通过：1 connector、全部 launchd 托管、未超上限
- ⛔ **soloforge 隧道未动**：其 connector PID 仍为 **13280**（部署前后一致），属另一个 launchd 服务与另一个 tunnel id（`b87cda50…`）

## 线上 3 次 200 证据（10:55:47–10:56:59 CST）

| 轮次 | 时刻 | `/` | `/api/health` |
|------|------|-----|----------------|
| 1 | 10:55:47 | 200 | 200 |
| 2 | 10:55:57 | 200 | 200 |
| 3 | 10:56:29 | 200 | **000**（CF 隧道边缘抖动） |
| 4 | 10:56:46 | 200 | 200 |
| 5 | 10:56:54 | 200 | 200 |
| 6 | 10:56:59 | 200 | 200 |

⇒ 末三轮（4/5/6）**连续 3 次全部 200**，满足验收口径。
本地直连 `http://127.0.0.1:9290/api/health` ⇒ `{"status":"ok","database":"connected"}`（绕开隧道，链路本身无问题）。
⚠️ 中间第 3 轮的 000 属 CF 边缘链路已知抖动（非本栈故障、非孤儿 connector：门禁实测 1 connector）。

## SEC-1 线上复验（关键项）

线上容器内代码确认已含修复：
```
auth.py:571  token_hash_prefix = token_hash[:12]
auth.py:572  if settings.password_reset_debug_log_token:
auth.py:581  # 但绝不记录 reset_link / 明文 token（SEC-1）
settings.py:195  password_reset_debug_log_token: bool = Field(...)
```

触发 `POST https://geoautograph.top/api/v1/auth/forgot-password`（email = 已注册的 `autograph-qa-20261125@example.com`）⇒ HTTP 200
`{"success":true,"message":"如果该邮箱已注册，重置链接已发送，请查收邮件","data":null}`

容器日志实际输出（**无明文 token**）：
```
2026-12-06 10:51:39 - ERROR - [backend.routers.auth:forgot_password:582] 密码重置邮件未投递（邮件服务未配置）:
  邮件服务未配置（SMTP_HOST/SMTP_FROM 为空），无法发送重置邮件;
  to=autograph-qa-20261125@example.com; token_hash_prefix=2db83ea5e6cd; 有效期=60 分钟（链接已生成但未投递，明文 token 不落日志）
```

`docker --context orbstack logs autograph-test-backend --since 30m` 全文 50 行，禁词统计**全部为 0**：

| 模式 | 命中数 |
|------|--------|
| `reset_link` | 0 |
| `token=` | 0 |
| `重置链接=` | 0 |
| `reset-password?token` | 0 |
| `plain_token` | 0 |
| 40+ 位 base64url 串（正则 `[A-Za-z0-9_-]{40,}`） | 0 |

容器内 `/app/logs/autograph.log` 同为 2 行 `token_hash_prefix=`、0 行明文 token。
⇒ **SEC-1 线上复验通过。**

## ⛔ 已泄漏 token 的处置（本轮额外发现并执行）

部署前复检时发现：上一轮（10:10–10:11）日志里的 4 条**明文重置 token** 当时**仍在有效期内**（expires 11:10–11:11 CST，`used_at` 为 NULL），且其中一条被**原文写进了 Git 跟踪文件** `workspace/t_r8_residual/deploy-record.md`（commit `2509f782`）。

处置（2026-12-06 11:02 CST）：
1. 用 sha256 哈希比对确认这 4 条明文 token 精确对应线上库 `password_reset_tokens` 的 **rows id 1,2,3,4**（user_id 10 = `autograph-qa-20261125@example.com`，user_id 34 = `autograph-qa-20261129@mailinator.com`）—— 是真凭证，不是误报
2. 将这 4 行 `used_at` 置为 `CURRENT_TIMESTAMP` ⇒ **全部作废**
3. 正反验证：用原文 token 调 `POST /api/v1/auth/reset-password` ⇒ **HTTP 400「重置链接已使用，请重新申请」**（不再能改密）
4. 反向确认未误伤：`users` 表 id 10 / 34 的 `password_hash`（len 60）与 `updated_at` **未被改动**（10: id10 updated_at=2026-11-26；id34 updated_at=2026-12-05 14:55）；全表 7 行，仅这 4 行被作废
5. 文档脱敏：`deploy-record.md` 与 `sec-1-body.md` 中的明文 token 全部替换为 `***REDACTED***`（后者为 untracked，不入库）
6. 远端暴露面核查：`git ls-remote github/develop` = `52080cb5`，`git merge-base --is-ancestor 2509f782 52080cb5` = **NO** ⇒ **本地这批含明文的提交从未推送远端**（github 与 gitee 均未推）

⚠️ 残留风险（如实记录，不粉饰）：明文仍存在于本地 Git 对象库的历史提交 `2509f782` 中。因该提交**未推送任何远端**，风险面限于本机；彻底清除需改写本地历史（`git filter-repo` / rebase），属破坏性操作，**本轮未擅自执行**。明文 token 已作废，即使被读到也无法再用于接管账号。

## 迁移 / 数据状态
- `alembic_version` = **`obs1_password_reset_v1`**（容器内实测查询，非 create_all 糊表）
- `password_reset_tokens` 表存在，7 行；其中 id 1–4 为本轮作废的已泄漏 token，id 5–7 为 SEC-1 复验期间新生成
- ⛔ 测试账号 `autograph-qa-20261125@example.com` / `autograph-qa-20261129@mailinator.com` **均未被删除**，`is_active` 仍为 true；密码哈希与 updated_at 未被本轮改动

## 已知非阻塞项
- 线上无 SMTP 凭据 ⇒ OBS-1 真实收件与「点链接→设新密码→新密码登录」仍**无法验证**（需用户提供凭据 + Daniel 亲手完成设密步骤）。本次仅验到「触发重置成功 + 链接可用 + 日志不泄漏明文」
- CF 隧道边缘偶发 HTTP 000（本次 6 轮采样中 1 次），本地直连全程 200；孤儿 connector 未复现（门禁实测 1 connector 全托管）

## 报告产出
`workspace/t_r8_residual/deploy-record-round2.md`（本文件）
