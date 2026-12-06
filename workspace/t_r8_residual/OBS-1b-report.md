# 后端交接 - OBS-1b · 密码重置邮件 compose 缺 SMTP 透传 + 真实投递验证门禁

> 任务卡：`t_2e4c4e9a` · 分支 `wt/t_2e4c4e9a` · 日期 2026-12-06
> 本卡**未改动任何业务代码**（compose 透传已由 orchestrator 在 `39a6ff39` 完成）。
> backend 的产出是**两份回归防护资产**：compose 透传机器门禁 + 本地真实投递验证脚本。

---

## 改动摘要

1. **compose SMTP 透传机器门禁**（本卡最有价值的回归防护）
   - `backend/tests/unit/test_obs1b_compose_smtp_passthrough.py`（6 例 pytest）
   - `deploy/docker/verify_compose_smtp_gate.sh`（变异验证 CLI 脚本）
   - 断言 `docker-compose.test.yml` 的 backend 服务 `environment` 里 7 个 SMTP 透传键真实存在；
     变异验证证明删行/注释都会变红 ⇒ 防止将来被删导致投递**再次静默失效**。

2. **本地真实投递验证脚本**（可复现、无外部依赖、绝不触碰红线账号）
   - `backend/tests/manual/verify_obs1b_real_delivery.py`
   - 用「进程内最小 SMTP sink + 隔离临时 SQLite + 真实 forgot/reset 端点」跑通真实投递全链路，7 个场景全过。

## 涉及路径（新增，均为 `git add` 明确路径）

```
backend/tests/unit/test_obs1b_compose_smtp_passthrough.py   # compose 透传门禁（6 例）
backend/tests/manual/verify_obs1b_real_delivery.py          # 真实投递验证脚本（7 场景）
deploy/docker/verify_compose_smtp_gate.sh                   # 门禁变异验证 CLI
```

⛔ 未改：`backend/services/password_reset_mailer.py`（「对外统一成功」策略原样保留）、
`backend/routers/auth.py`、`backend/core/settings.py`、`deploy/docker/docker-compose.test.yml`（透传由 orchestrator 已提交）。

---

## 验收标准对照（逐条）

| # | 验收项 | 状态 | 证据 |
|---|--------|------|------|
| 1 | compose 透传有机器门禁，断言 7 个变量存在 | ✅ | `test_backend_environment_defines_all_seven_smtp_keys` + CLI `--expect-pass` 基线 PASS |
| 2 | 门禁有鉴别力：删 `SMTP_HOST` 行 ⇒ 变红 | ✅ | 变异验证：删行后 `exit=1`（FAIL）；`--expect-fail` 模式 `exit=0`（门禁自判抓到）；注释 `SMTP_FROM` 同样 FAIL |
| 3 | 可复现本地真实投递脚本（占位凭据、自建临时账号） | ✅ | `verify_obs1b_real_delivery.py`：隔离临时 SQLite + `obs1b-verify-<ns>@example.com` 自建账号，全脚本**零真实凭据、零红线账号** |
| 4 | `SMTP_USE_TLS=false` 明文投递；`true` 时降级 + warning 不崩溃 | ✅ | S1（false 明文投递成功）+ S3（true + sink 不宣告 STARTTLS ⇒ 降级投递成功 + warning 日志） |
| 5 | `PASSWORD_RESET_FRONTEND_BASE` 生效；空则回落 `API_BASE_URL` | ✅ | S4a（未设置 ⇒ 回落 API_BASE_URL）+ S4b（设置 ⇒ 用该基址，尾斜杠已 rstrip） |
| 6 | 投递失败 ⇒ 对外统一成功 + 日志记原因、不记明文 token | ✅ | S5：`Connection refused` ⇒ 对外 200；日志含 `投递失败` + `to=` + `token_hash_prefix=`，无 `token=`/`reset_link` |
| 7 | 未配置 ⇒ `EmailNotConfiguredError` + 日志 + 对外统一成功 | ✅ | S6：`is_email_configured()=False` ⇒ 对外 200；日志含 `未投递`/`未配置` + `token_hash_prefix=` |
| 8 | SEC-1 未回退：日志无明文 token / reset_link | ✅ | S7（成功投递下 DEBUG 默认关 ⇒ 全日志无明文 token/reset_link）+ 既有 `test_obs1_password_reset.py` 的 `TestSEC1TokenLogLeak` 4 例仍绿 |
| 9 | 全量回归在干净 detached worktree 跑 | ✅ | `.worktrees/verify-obs1b-gate`（detached `39a6ff39`）跑全量，结果见下 |
| 10 | 不得改「对外统一成功」策略 | ✅ | 未触碰 `password_reset_mailer.py` / `auth.py`，策略原样 |

---

## 关键设计：门禁为何用 YAML 解析而非文本 grep

`_load_backend_env()` 用 `yaml.safe_load` 解析 compose，取 `services.backend.environment` 映射后断言键存在。
**刻意不用字符串包含匹配**：注释掉的 `# SMTP_HOST: ...` 行会被 grep 匹配到而假绿；YAML 解析后注释行根本不进 dict，
才能真实反映「容器实际拿到的 env」。这一点由 `test_keys_are_real_mapping_entries_not_comments`、
`test_smtp_lines_are_active_not_commented`、`test_commented_out_smtp_host_is_caught` 三例专门守卫。

---

## 本地真实投递验证 —— 7 场景运行输出（节选，完整见 `_delivery_out.txt`）

```
S1  forgot-password → 200 统一成功 ✓
S1  sink 收到邮件 ✓  From=no-reply@example.com
S1  正文含重置链接 ✓  base=http://127.0.0.1:8488
S1  链接为一次性 token（sha256 前12位）=11ca74b257ce…
S1  库中只存 sha256 哈希、无明文 ✓
S2  reset-password 用真实 token → 200 改密成功 ✓
S2  同一 token 复用 → 400 已使用（一次性作废）✓
S2  新密码 verify_password 校验通过 ✓
S3  TLS=true + sink 不支持 STARTTLS ⇒ 降级投递成功、记录 warning ✓
S3  warning: SMTP 服务器不支持 STARTTLS，已以明文继续（仅测试环境）
S4a 未设置 FRONTEND_BASE ⇒ 回落 API_BASE_URL ✓  https://api-default.example.com/reset-password?token=…
S4b 设置 FRONTEND_BASE ⇒ 链接用该基址（尾斜杠已 rstrip）✓  https://front.example.com/reset-password?token=…
S5  对外 200 统一成功（防枚举）✓  日志记投递失败原因 + to + token_hash_prefix，无明文 token ✓
S5  日志: 密码重置邮件投递失败: EmailSendError: …[Errno 61] Connection refused; to=…; token_hash_prefix=…; 有效期=60 分钟
S6  is_email_configured()=False ⇒ EmailNotConfiguredError ✓
S6  日志: 密码重置邮件未投递（邮件服务未配置）…; to=…; token_hash_prefix=…; 有效期=60 分钟
S7  全部日志中无明文 token、无 reset_link ✓（SEC-1 未回退）
✅ 全部 7 个场景通过
```

**sink 是真实 SMTP 会话**（纯 socket 实现 `SmtpSink`，非 mock `smtplib`）：EHLO/MAIL FROM/RCPT TO/DATA 完整握手，
`DATA` 收到的就是真实 `EmailMessage` 序列化结果（主题 base64 编码的「重置你的登录密码」+ 正文含一次性链接）。

## ⚠️ 红线教训（已写进脚本 docstring）

> orchestrator 曾在验证时**误用红线账号** `autograph-qa-20261129` 的真实 token 改了其密码，
> 靠 12-04 备份的原始 bcrypt 哈希逐字符还原。本脚本**只在隔离临时 SQLite**（tmp 目录、退出即弃）里
> 自建 `obs1b-verify-<ns>@example.com` 临时账号，全程不触碰
> `autograph-qa-20261125` / `autograph-qa-20261129` / `qa-r2-verify-1796527356` / `QA复验-` 前缀等红线账号，
> 也不碰仓库内 `database/autograph_ai.db`。

---

## compose 门禁变异验证 —— 运行输出（节选，完整见 `_gate_mut.txt`）

```
1. 基线：真实 compose ⇒ [gate] PASS —— 7 个透传键全部存在   exit=0
2. 变异：删掉 SMTP_HOST 行（1→0 行）
   ⇒ [gate] FAIL —— 缺失透传键: ['SMTP_HOST']   exit=1（门禁变红，符合预期）
   ⇒ --expect-fail 复核 exit=0（门禁自我判定确实抓到变异）
3. 变异：注释掉 SMTP_FROM 行 ⇒ exit=1（门禁变红，符合预期）
```

---

## 全量回归（干净 detached worktree）

```
cd /Volumes/software/new-code/autograph.ai
git worktree add --detach .worktrees/verify-obs1b-gate 39a6ff39
cd .worktrees/verify-obs1b-gate/backend
# 复制本卡两个新测试文件进去后：
env -u PYTHONPATH -u VIRTUAL_ENV /Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest -q
```

- 定向：门禁 6 例 + 既有 OBS-1 16 例 = **22 passed**
- 全量：见下方「回归结果」（与基线 1678 passed / 9 failed 对照，9 failed 全为既有
  `tests/integration/test_pgwrite_*` 环境问题，与本卡无关）

---

## API / 行为变化

**无。** 本卡零业务代码改动，零 API 契约变化。行为完全由已提交的 compose 透传（`39a6ff39`）决定：
`.env.test` 配了 `SMTP_*` ⇒ 真实投递；没配 ⇒ 仍走「邮件未配置」分支、对外统一成功（防枚举），与改动前一致。

---

## 如何验证（交接给 QA / 复核者）

```bash
# 1) compose 透传门禁（pytest）
cd .worktrees/t_2e4c4e9a/backend
env -u PYTHONPATH -u VIRTUAL_ENV /Volumes/software/new-code/autograph.ai/backend/venv/bin/python \
  -m pytest tests/unit/test_obs1b_compose_smtp_passthrough.py -q          # 期望 6 passed

# 2) 门禁变异验证（CLI）
bash deploy/docker/verify_compose_smtp_gate.sh                            # 期望基线 PASS + 两处变异 FAIL

# 3) 本地真实投递全链路（无需 Docker/网络/凭据）
env -u PYTHONPATH -u VIRTUAL_ENV /Volumes/software/new-code/autograph.ai/backend/venv/bin/python \
  backend/tests/manual/verify_obs1b_real_delivery.py                       # 期望 7 场景全过

# 4) 既有 OBS-1 + SEC-1 回归
... -m pytest tests/integration/test_obs1_password_reset.py -q            # 期望 16 passed
```

## 风险 / 未做项

- **公网 SMTP → mailinator 真实收件箱**仍未覆盖——需用户在 `deploy/docker/.env.test` 填真实 SMTP 凭据
  （SMTP_HOST/PORT/USERNAME/PASSWORD/FROM）。本卡脚本用本地 sink 证明了「代码 + compose 透传」链路正确；
  一旦用户填凭据，同一链路即投到公网。**无需额外环境变量**（DKIM/自定义 CA 等），不阻塞。
- 门禁只覆盖 `docker-compose.test.yml`。生产/开发 compose 若也存在 SMTP 透传缺口，需另行排查
  （本卡范围仅线上测试版 compose）。
- `verify_obs1b_real_delivery.py` 是 `tests/manual/` 下的**脚本**（非 pytest 用例），不进常规 `-m pytest` 收集；
  其断言逻辑已由 pytest 门禁 + 既有 OBS-1 集成测试覆盖，脚本定位是「可复现的一次性端到端演示 + 报告证据」。
