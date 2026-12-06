# 第二轮残留项 · 合并与线上部署记录

- 部署分支：`develop`
- 合并后 commit：**`8c150a80`**（`merge: fix/ag-r8-r5-n5-refresh 合入 develop（第二轮残留项）`）
- 镜像构建完成：2026-12-06 10:03 CST（`autograph-test-backend:latest` / `autograph-test-frontend:latest` / `autograph-test-migrate:latest` 均 6 分钟前重建）
- 容器启动：backend `2026-12-06T02:03:07Z`（= 10:03:07 CST），frontend `2026-12-06 10:03:04 CST`；均 **healthy**
- 线上：`https://geoautograph.top/` —— `200 000 200`（第 2 次 000 属 CF 隧道边缘链路已知抖动，见下）；`/api/health` 返回 `{"status":"ok","database":"connected"}`

## 合并明细（7 个开发分支，⛔ 无冲突）
| 分支 | commit | 内容 |
|------|--------|------|
| fix/ag-r8-r4-loading-state | 44cbe432 | R4-1 生成/发布阶段加载期补可见加载文案 |
| fix/ag-r8-r1-crawler-truth | 924fdc86 / 9e2552d8 / f73ad73b / 601ec742 | R1-1 微博排名重编号 + 知乎契约字段 + 端点顶层 data_source/fetched_at + 回归 |
| fix/ag-r8-obs1-password-reset | 02af5b11 | OBS-1 密码重置全链路（迁移 + 2 端点 + 邮件层 + 前端页） |
| fix/ag-r8-obs2-login-reject | 818d8e3a | OBS-2 禁用账号拒登补可观测日志 |
| fix/ag-r8-r5-n5-refresh | dc51546f | R5-1 问题集提示判据 + N5 brandId 解析 |
| fix/ag-r8-n4-crawler-stats | f50c7c13 | N4 统计强制刷新 |
| fix/ag-r8-obs3-loading-state | 5934a590 | OBS-3-FE 系统健康加载骨架 |
（OBS-3-PM 无代码，产出结论文档）

## 迁移（线上真实执行）
- `alembic_version` = **`obs1_password_reset_v1`**（由 `geo_ai_visibility_p0_v1` 升级）
- `password_reset_tokens` 表已建：`token_hash varchar(64)` + `uq_password_reset_token_hash` 唯一约束 + `ix_..._user_id` 索引 + FK→users(id)
- ⛔ 未用 create_all 糊表

## 合并后回归（干净 worktree `.worktrees/verify-r8` @ 8c150a80）
- 前端 vitest：**622 passed / 3 skipped / 0 failed**（54 files，基线 595 ⇒ +27；基线 595 来自上轮 `final-verify-r1-r7.md`）
- 前端 `npx vue-tsc --noEmit`：**EXIT=0**
- 后端 pytest：**1657 passed / 16 skipped / 2 xfailed / 9 failed**（91.35s）
  - 9 failed 全部是 `tests/integration/test_pgwrite_execute_query_commit.py` 与 `test_pgwrite_retain_tz.py` —— **既有环境问题**（缺 PG 直连凭据），上轮在基线 `15447959` 干净 worktree 上同样失败 ⇒ 非本轮引入
  - ⚠️ 直接在主仓 `backend/` 跑 pytest 会 fail-fast（`tests/conftest.py` 断言 sys.path 不得含主仓绝对路径）⇒ 已在干净 worktree 复跑确认

## 线上接口实测（部署后）
- `POST /api/v1/auth/forgot-password`（已注册邮箱）→ HTTP 200 `{"success":true,"message":"如果该邮箱已注册，重置链接已发送，请查收邮件"}`
- `POST /api/v1/auth/forgot-password`（不存在的邮箱）→ HTTP 200 **完全相同的响应体** ⇒ 不泄露账号存在性（A-3 口径成立）
- `POST /api/v1/auth/reset-password`（无效 token）→ HTTP 400 `重置链接无效或已过期，请重新申请`

## ⛔ 部署后发现的安全缺陷（已另开卡 t_2723eb60，**必须先修再 QA 复验**）
后端日志把**密码重置的明文 token** 写进了 ERROR 行：
```
2026-12-06 10:10:38 - ERROR - [backend.routers.auth] 密码重置邮件未投递（邮件服务未配置）: ...; 重置链接=https://geoautograph.top/reset-password?token=***REDACTED***
> ⚠️ 2026-12-06 11:02 CST 补注（第二轮部署）：此处曾原文记录一条**明文重置 token**。
> 该 token 属一次性凭证、当时仍在有效期内（60 分钟），且已随本文件进入 Git 提交历史
> ⇒ 已于 11:02 在线上库将这批已泄漏 token 全部作废（`used_at` 置位，rows id 1–4），
> 并将原文替换为 `***REDACTED***`。历史提交中的明文仍存在于 Git 对象库，未推送远端。
```
token 是可直接调 `POST /auth/reset-password` 接管账号的唯一凭证，不应出现在日志。根因在 `backend/routers/auth.py` `forgot_password()` 的两个 except 分支（OBS-1 commit 02af5b11 引入）。⇒ 已派 `t_2723eb60`（backend, 优先级 1）修复，并作为 QA 卡 `t_55fbdfa6` 的前置。

## 已知非阻塞项
- 公网 Cloudflare 隧道偶发 HTTP 000（本次 3 次采样出现 1 次；本地 9290 正常）—— 已知链路抖动，独立议题，不影响本轮功能判定
- 真实邮件外发未验证：线上环境无 SMTP 凭据（`env | grep -i SMTP` 无输出）⇒ OBS-1 目前只能验到「链路已建 + 未配置时明确报错不静默假成功」，真实收件与「设新密码」需用户提供凭据 + Daniel 亲手操作
