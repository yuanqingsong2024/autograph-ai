# 后端交接 - OBS-1c · 密码重置邮件支持 465 隐式 SSL（SMTP_USE_SSL 开关）

## 改动摘要
- `settings.py` 新增 `smtp_use_ssl: bool = Field(default=False, ...)`，默认 False ⇒ 不改现有行为（不配就是原来的 STARTTLS 路径）。
- `password_reset_mailer._smtp_send()` 支持两条路径，共用同一套 `login()`/`send_message()`：
  - `smtp_use_ssl=True` ⇒ `smtplib.SMTP_SSL(host, port, timeout=30)`（465 隐式 SSL），该路径**不再调** `starttls()`（代码注释写明「SSL 路径下 smtp_use_tls 被忽略」，TLS 开关同开也不报错阻断）。
  - `smtp_use_ssl=False` ⇒ 保持原 `smtplib.SMTP(...)` + 可选 `starttls()` 行为，一行未变（回归红线）。
- compose 新增一行 `SMTP_USE_SSL: ${SMTP_USE_SSL:-false}`（与既有 SMTP_* 行同风格、带注释）。
- compose 门禁扩展到 `SMTP_USE_SSL`（只加断言，未削弱任何既有断言；脚本模式 required 列表同步）。
- 新增 `test_password_reset_mailer_ssl.py`，6 例（≥验收要求 4 例），全程 mock `smtplib`，断言被调用对象与顺序。

## 涉及路径
- `backend/core/settings.py`（smtp_use_ssl 声明）
- `backend/services/password_reset_mailer.py`（_smtp_send 双路径）
- `deploy/docker/docker-compose.test.yml`（SMTP_USE_SSL 透传）
- `backend/tests/unit/test_obs1b_compose_smtp_passthrough.py`（门禁扩展）
- `backend/tests/unit/test_password_reset_mailer_ssl.py`（新增）
- 提交：`15ad7f8c feat(obs1c): 密码重置邮件支持 465 隐式 SSL（SMTP_USE_SSL 开关）`

## API / 行为变化
- 无对外契约变化。`/forgot-password`、`/reset-password` 行为不变。
- 仅部署/配置层新增可选开关：默认不配 ⇒ 行为与改动前完全一致。

## 如何验证
- [x] 新增单元测试：`pytest backend/tests/unit/test_password_reset_mailer_ssl.py` → 6 passed
- [x] compose 门禁（含扩展）+ 集成回归：`pytest backend/tests/unit/test_obs1b_compose_smtp_passthrough.py backend/tests/integration/test_obs1_password_reset.py` → 22 passed
- [x] manual sink 脚本仍跑通：`python backend/tests/manual/verify_obs1b_real_delivery.py` → 7 场景全过
- [x] 变异验证（隔离副本 `git archive HEAD`，未改共享 worktree）：
  - 变异1 SMTP_SSL→SMTP ⇒ 3 例变红（ssl_true_uses_smtp_ssl / no_mixed / tls_flag_ignored）
  - 变异2 去掉 `not smtp_use_ssl` 条件（SSL 路径也调 starttls）⇒ 同 3 例变红
  - 变异后 `git diff HEAD` 对 tracked 文件为空 ⇒ worktree 生产文件字节未变；变异副本已移出至 scratch
- 覆盖的 4+ 条路径：①SSL=True→SMTP_SSL 且不 starttls ②SSL=False+TLS=True→SMTP+starttls ③SSL=False+TLS=False→SMTP 明文 ④SSL=True 无混合调用（另加：TLS 同开被忽略、默认 False 走原路径）

## 风险 / 未做项
- 未改 `deploy/docker/.env.test`（用户文件）；本卡未写入/读取/覆盖任何真实凭据，测试用假凭据 `user@example.com`/`secret`。
- 未碰 SEC-1（token 不落日志）、未改密码存储与支付逻辑、未改忘记/重置密码对外契约。
- 真实 465 投递需用户在 `.env.test` 配 `SMTP_HOST/PORT=465/SMTP_USE_SSL=true` + 凭据后自测（编排方已实测 163/QQ企业邮/阿里云/AWS SES/Resend/Brevo 的 465 网络可达）。
- 注：`.env.test` 若配 `SMTP_USE_SSL=true`，compose 透传已就位；线上启用属用户操作，不在本卡范围。
