# 第二轮补部署 · 独立复核记录（orchestrator 第二会话）

> 本文件由**第二个并发 orchestrator 会话**独立复核产出。与 `deploy-record-round2.md`（046dd98f，由另一并发会话提交）互相独立。
> 凡与该文件冲突之处，以本文件的**实测证据**为准。

## 合并与构建时序

| 项 | 值 |
|---|---|
| SEC-1 合并 commit | `83a4c3b8`（`merge: fix/ag-r8-sec1-token-log-leak`），父提交含 `c86fdf42` |
| TUNNEL-1 合并 commit | `7fd0fc50`（`merge: fix/ag-r8-tunnel1-launchd-iff`），父提交含 `d84bc4b4` |
| develop head（代码） | `7fd0fc50`，合并时刻 **2026-12-06 10:44:43 CST** |
| 部署记录提交 | `046dd98f`（仅文档，无代码改动） |
| backend / migrate 镜像构建 | **10:46:00 CST** |
| frontend 镜像构建 | **10:46:02 CST**（`--no-cache` 重构建） |
| backend 容器启动 | **10:46:02 CST** |

⛔ 构建时刻（10:46）**晚于**最后一次合并（10:44:43），满足「合并与构建必须同序」。两处合并均 `exit 0`、无冲突标记（`git grep -E '^(<<<<<<<|>>>>>>>)'` 在 backend/ frontend/ deploy/ 下无命中）。

⚠️ frontend 源码在 `8c150a80..develop` 之间 diff 为**空**，故 frontend 层无新代码上线；backend 层含 SEC-1 改动已上线。

## TUNNEL-1 线上生效证据（独立复现）

| 证据 | 结果 |
|---|---|
| 部署脚本输出 | **「已重启 launchd 隧道服务: com.autograph.storyfactory-tunnel」**（修复前该分支恒不进入，恒打印「未找到 launchd 服务」） |
| connector 数量门禁 | 1 connector / 未托管 0 ⇒ PASS |
| 隧道脚本自测套件 | **29 passed / 0 failed** |
| 变异验证 | 变异后 **26 passed / 3 failed** ⇒ 回归用例对目标缺陷有鉴别力，变异被杀死 |
| 还原后 | 29 passed / 0 failed（已还原） |

## SEC-1 线上生效证据（独立复现）

| 证据 | 结果 |
|---|---|
| 部署前旧容器日志 | `grep -c 'token='` = **5**（明文 token 确实落日志） |
| 部署后新日志 | `grep -c 'token='` = **0**；`grep -c 'reset_link'` = 0；`grep -c 'token_hash_prefix='` = 1 ⇒ **保留排障信息，不再落明文** |
| 容器内代码 | `auth.py` 中 `reset_link` 命中数 = 0；`settings.py` 含 `password_reset_debug_log_token` |
| 线上触发 forgot-password | 实际日志：`to=autograph-qa-20261125@example.com; token_hash_prefix=5e5fc91a6f28; 有效期=60 分钟（链接已生成但未投递，明文 token 不落日志）` |
| A-3 回归（负向对照） | 存在邮箱 / 不存在邮箱 的 forgot-password 响应**逐字节相同** ⇒ 账号存在性未泄露 |
| 非法 token 重置 | HTTP 400「重置链接无效或已过期，请重新申请」 |

## ⚠️ 对 046dd98f 的一处事实更正（重要）

`deploy-record-round2.md` 写「id 5–7 为 SEC-1 复验期间新生成」。**此说不准确**：

- 实测 `password_reset_tokens.created_at`（UTC）与 SEC-1 backend 容器启动时刻（10:46:02 CST）对照：
  - id 5 `created_at` = 2026-12-06 **02:11:46 UTC = 10:11:46 CST** ⇒ **早于** SEC-1 上线 ⇒ 走的是**写明文 token 的漏洞分支**
  - id 6 = 10:48:18 CST、id 7 = 10:51:39 CST ⇒ **晚于** SEC-1 ⇒ 安全分支
- 且部署前旧容器日志实测有 **5** 处 `token=`，而 046dd98f 处置的只有 4 条（id 1–4）⇒ **id 5 的明文 token 曾进日志但未被作废**。
- id 5 的 `expires_at` = 2026-12-06 03:11:46 UTC = **11:11:46 CST**，在本会话复核时（11:07）**仍在有效期内**。

⇒ **本会话已作废 id 5**（`used_at = CURRENT_TIMESTAMP`，UPDATE 1 行）。同时作废本会话自测产生的 id 8。
⇒ id 6、id 7 由安全分支生成、明文未落日志，**保持有效属正确**，未作废。

## token 作废后终态

| id | hash 前 12 位 | created_at (CST) | 来源路径 | used_at |
|---|---|---|---|---|
| 1 | ae0579650939 | 10:10:38 | 漏洞分支 | 已作废（前序） |
| 2 | 5d622ff4bdab | 10:10:49 | 漏洞分支 | 已作废（前序） |
| 3 | e17a7e2591d4 | 10:11:04 | 漏洞分支 | 已作废（前序） |
| 4 | b7db17a56b58 | 10:11:04 | 漏洞分支 | 已作废（前序） |
| 5 | ef6ce6af1ed8 | 10:11:46 | **漏洞分支** | **已作废（本会话补作废）** |
| 6 | 651a5180af8b | 10:48:18 | 安全分支 | 有效（正确） |
| 7 | 2db83ea5e6cd | 10:51:39 | 安全分支 | 有效（正确） |
| 8 | — | 11:08:xx | 安全分支（本会话自测） | 已作废（本会话自测产物） |

## 未误伤确认

- `users` id 10 / 34：`password_hash` len=60、`updated_at` 未被本轮改动（id10 = 2026-11-26 05:40；id34 = 2026-12-05 14:55）
- 测试账号 `autograph-qa-20261125` / `autograph-qa-20261129` 均存在且 `is_active = true`（⛔ 未删）
- QA复验- 测试数据：`geo_campaigns` 中 `QA复验%` 1 条仍在（⛔ 未删）

## 公网可达性

| 检查 | 结果 |
|---|---|
| `/` + `/api/health` 连续 3 次 200（第 3 次达成，第 1、2 组各有 1 次 000） | **达成 3/3**，另两组复跑亦 3/3、3/3 |
| 本机 `127.0.0.1:9290/` | 8/8 = 200 |
| 本机 `127.0.0.1:8488/api/health` | 4/4 = 200 |
| frontend nginx 访问日志（近 10 min） | **87 条 200，1 条 400（畸形请求），0 条 5xx** |

⇒ 000 **未到达应用层**（nginx 侧无对应非 200 记录），属 CF 跨境边缘/connector 链路抖动，与本栈代码无关；应用层零错误。

## 已知非阻塞项（如实记录）

- 线上**无 SMTP 凭据** ⇒ OBS-1 真实收件与「点链接→设新密码→用新密码登录」仍无法验证，需用户配置 `SMTP_HOST/SMTP_PORT/SMTP_USERNAME/SMTP_PASSWORD/SMTP_FROM/SMTP_USE_TLS/PASSWORD_RESET_FRONTEND_BASE` 后由用户本人完成收件与设密。
- 明文 token 仍存在于**本地 Git 对象库**历史提交 `2509f782`。已核实该提交**从未推送远端**（`git ls-remote github/develop` = `52080cb5`，`git merge-base --is-ancestor 2509f782 52080cb5` = NO）。清除需改写本地历史（破坏性），本轮未擅自执行；且 token 已全部作废，即使被读到也无法再用于接管账号。
- 公网偶发 HTTP 000 的历史抖动仍在（本次 6 轮采样出现 1 次），已定位到边缘层而非应用层。

## 报告产出

`workspace/t_r8_residual/deploy-record-round2-verify.md`（本文件）
