# L1/L2 部署与本机单栈 · 编排方交接说明

- **日期**：2026-12-08
- **部署 commit**：`44c85928`（merge: wt/t_l1_fix_strip 合入 develop）
- **内含修复**：`5bc3269b`（fix(l1-strip): 登录凭据 trim + 拒登日志可区分，根因一 12-08 型）
- **执行方式**：⛔ 本轮为**编排方（凌霄）直接执行**，未走「派单→独立验收」闭环的部分如下；原因见「边界与归属」一节。

---

## 一、结论速览

| 项 | 状态 | 关键证据 |
|---|---|---|
| L1 根因一（12-08 型，P2）登录凭据空白污染 | ✅ **已修复并上线** | 连续登录全 200；带空格场景 200；错误口令/全大写仍 401 |
| L1 根因二（12-04 型，P1）本机双栈争抢 8488 | ✅ **已消除** | launchd 服务已卸载；5433 空壳容器已删；8488 仅一个监听者 |
| L2 密码重置邮件不送达 | ✅ **已修复并实测送达** | 收件箱实测收到邮件（from=QQ 邮箱，subject=「重置你的登录密码」）；重置页浏览器实测渲染成功 |
| 本机只保留一套运行方式 | 🔄 **进行中** | 运维部分已做（卡 `t_155d994b` 改 `start.sh`，backend 在跑） |
| 线上独立复验 | 🔄 **进行中** | 卡 `t_ef0fb5e2`（qa，已启动） |

---

## 二、L1 根因一：修复内容

### 改动
`backend/routers/auth.py`：
1. `login()`：`login_username = (user_login.username or "").strip()` —— 修掉「用户名带前后空格 ⇒ SQL 精确匹配查无此人 ⇒ 401(~2ms)」。
2. 新增 `_password_matches_with_whitespace_tolerance()`：**两阶段**口令比对 —— 先按原样 `verify_password`，失败后再用 `strip()` 后的口令比对一次。
3. 新增 `_audit_login_rejection()` + 三个枚举 `LOGIN_REJECT_USER_NOT_FOUND`/`LOGIN_REJECT_PASSWORD_MISMATCH`/`LOGIN_REJECT_ACCOUNT_DISABLED`，日志字段 `reason`/`username`/`elapsed_ms`。

### ⛔ 为何是「两阶段」而不是「无条件 strip 口令」
无条件 strip 会改变「口令本身含合法空格」的历史语义（`backend/tests/unit/test_auth.py::test_password_with_spaces` 已锁定该语义），可能让**已存口令失效** —— 违反「修登录逻辑不得让现有账号的密码失效」红线。

两阶段的取舍：原样比对先命中则尊重历史语义；仅当原样失败才用 strip 再试一次 ⇒ 既修掉「客户端 autofill/粘贴多送空白」的假性拒登，又不破坏合法含空格口令。

⛔ 不做大小写不敏感匹配（会削弱安全性）；⛔ 对外响应体与状态码逐字不变（三类拒登仍统一返回「用户名或密码错误」+ 401，不泄露账号存在性）。

### 测试
- `backend/tests/unit/test_login_strip.py`：**新增 18 例**回归（含鉴别力用例）。编排方**实跑**：`18 passed in 10.46s`。
- `backend/scripts/mutate_l1_strip_check.py`：**新增变异验证脚本** —— 对 `auth.py` 依次施加 M1(去 username strip)/M2(还原单阶段比对)/M3(去审计日志) 三个变异，各跑关键用例断言**转红**，最后从备份还原断言**转绿**，退出码 0；⛔ 无论成败都还原源码。
- ⛔ 红线 4 文件（`test_auth.py`/`test_login_is_active.py`/`test_auth_routes.py`/`test_admin_auth.py`）**零改动**（`git diff --stat` 为空）；`verify_password` 本身未改动。

---

## 三、L1 根因二：本机双栈争抢（本轮已消除）

### 成因时间线（⛔ 已核实，不必重查）
1. **2026-07-20** `dbe9f52e` 引入 `start.sh`：`BACKEND_PORT=8000`、`PG_PORT=5433`（纯本机开发）。
2. **2026-08-23** 按 `PG_PORT=5433` 起 `postgres:16-alpine` 容器 ⇒ 今天的 `autograph-pg`（**遗留开发库**，从无 `alembic_version`、`users` 0 行）。
3. **2026-09-25** `42e01674`（表面是「移除 Electron」的 chore，**提交说明未提及**）把 `BACKEND_PORT` 改成 **8488**。
4. **2026-11-19** `e20a7bb8` 引入 `deploy/docker/docker-compose.test.yml`，也用 **8488**（当时刻意避开 5433/8479，**漏了 8488**）⇒ 两套撞车。
5. launchd `com.autograph.ai.backend` 以 `RunAtLoad=true` + `KeepAlive=true` + `ThrottleInterval=10` 跑 `start.sh backend` ⇒ **每 10 秒重试**抢 8488。

### 放大问题的两个设计缺陷
- `start.sh` 的 `check_port` **只看「端口有没有被占」，不看「被谁占」** ⇒ launchd 那套永远误判「后端已在运行」而从不启动自己的实例 ⇒ **冲突被伪装成正常**（`address already in use` 累计 28,701 次，每次都是容器赢）。
- 后端日志不落盘（12-06 容器重建即丢）⇒ 12-04 那次的直接证据已不可得，只能靠结构证据定性。

### 本轮处置（⛔ 纯运维，编排方直接执行）
| 动作 | 结果 |
|---|---|
| `launchctl bootout gui/$(id -u)/com.autograph.ai.backend` | 已从 launchd 移除；plist 移至 `~/Library/LaunchAgents.disabled/`（**保留可回滚**） |
| `docker stop + docker rm autograph-pg` | 5433 空壳容器已删；volume `766bb8eb505d61815de20380757527c6d6aa4f34c06b89be0946590c1bd62489` **保留可回滚** |
| 线上 4 容器 | 全程 healthy，未受影响 |

### ⛔ 12-04 那次的定性（诚实标注证据强度）
- **可高置信确认**：结构性根因存在 —— 两套后端目标端口同为 8488，归属翻转会使用户在未改任何内容时自行恢复；launchd 那套连的是 5433 **空库**，落到它时查无此人 ⇒ 统一返回「用户名或密码错误」。
- **⛔ 无法直接证明**：12-04 那一刻 8488 究竟归谁。12-06 容器重建丢失 `/app/logs`；launchd 日志只有启动脚本输出（`grep '用户名或密码错误'` 命中 0）；**当日进程快照已不可得**。
- ⇒ 结论按「高置信结构证据 + 直接证据不可得」表述，**不写成已证实**。

### 仍在进行的部分
卡 `t_155d994b`（backend，已启动）：让 `start.sh` 与线上编排彻底错开 —— 后端端口改回 **8000**、PG 改 **5435**（独立库，不污染线上 5434）、并修 `check_port` 使其**区分「本脚本实例」与「他人占用」**（消除 QA 报告第 157 行点名的可观测性缺口）。⛔ 明确禁止改动 `deploy/docker/docker-compose.test.yml`。

---

## 四、L2：SMTP 配置与真实投递

### 唯一配置入口
`/Volumes/software/new-code/autograph.ai/deploy/docker/.env.test` —— 由 `deploy/docker/bring-up-test-version.sh:22-23` 的 `--env-file` 注入 compose。⛔ 容器内**不存在** `/app/.env` 或 `/app/backend/.env`，故 `backend/core/settings.py:357` 的 `Config.env_file=".env"`（相对路径）**提供不了任何值** ⇒ `.env.test` 是唯一入口。

### 配置内容（⛔ 含真实授权码，禁止入库/外传）
`SMTP_HOST=smtp.qq.com`、`SMTP_PORT=587`、`SMTP_USERNAME`/`SMTP_FROM`（均为同一 QQ 邮箱）、`SMTP_PASSWORD`（16 位 QQ 客户端授权码）、`SMTP_USE_TLS=true`、`SMTP_USE_SSL=false`、`PASSWORD_RESET_FRONTEND_BASE=https://geoautograph.top`。

⛔ 调试中发现的错：用户首版把 `SMTP_USERNAME` 写成了带中文前缀的地址（模板占位符残留）⇒ **已由用户改正**（编排方不代写凭据）。

### ⛔ 实测证据（不信文件，只信运行中进程）
```
docker exec autograph-test-backend python -c "from backend.core.settings import settings; ..."
→ smtp_username == smtp_from : True
→ smtp_password 长度 16，全星号=False
→ is_email_configured() = True      （此前为 False）
```
容器重建命令：`docker --context orbstack compose -f docker-compose.test.yml --env-file .env.test up -d --build backend`（退出码 0），后端 healthy。

### ⛔ 端到端真实投递（不只是「提示已发送」）
1. `POST /api/v1/auth/forgot-password` ⇒ **HTTP 200** `{"success":true,"message":"如果该邮箱已注册，重置链接已发送，请查收邮件"}`
2. 后端日志：`INFO - [backend.services.password_reset_mailer] 密码重置邮件已投递至 <测试账号注册邮箱>`
3. **Mailinator 公开收件箱实测收到**：`from` = 该 QQ 发件地址，`subject=重置你的登录密码`（⛔ 完整邮箱与授权码不入库、不进本文件）
4. 从邮件 MIME `parts` 递归提取链接 ⇒ `https://geoautograph.top/reset-password?token=<43字符>`
5. **sha256(token)** 命中库中 `password_reset_tokens` 一条 `used_at IS NULL AND expires_at>now()` 记录（md5 命中 0 ⇒ 确认算法是 sha256；⛔ 库中只存 `token_hash`，不存明文 token —— 设计正确）
6. **浏览器实测打开该页** ⇒ 标题「重置密码 - Autograph.ai」，渲染出「设置新密码」+ 两个密码框（placeholder「至少 8 位」「再次输入新密码」）+「重置密码」按钮

### ⛔ token 已作废
编排方在浏览器里打开过该 token（浏览器工具不过滤 URL，token 出现在工具回显里）⇒ 已执行 `UPDATE password_reset_tokens SET used_at=now() WHERE used_at IS NULL`（6 条 → 未用 0 条）。⇒ **用户需自己重新触发一次 `forgot-password`**，从自己邮箱点开链接。

---

## 五、L1 上线后行为验收（编排方实跑）

| 场景 | 期望 | 实测 |
|---|---|---|
| 正常登录 | 200 | 200 |
| 用户名前加空格 | 200 | 200 |
| 用户名尾加空格 | 200 | 200 |
| 口令前加 1 空格 | 200 | 200 |
| 口令尾加 1 空格 | 200 | 200 |
| 口令尾加 2 空格 | 200 | 200 |
| 错误口令 | 401 | 401 |
| 口令全大写 | 401 | 401 |

连续登录终检（脚本 `/Users/yuanqingsong/.hermes/profiles/orchestrator/cache/scratch/l1_final_check.py`，退出码 0）：
```
本地 8488:            ['200','200','200','200','200'] -> PASS
线上 geoautograph.top:['200','200','200','200','200'] -> PASS
本地 8488 错误口令反向: 401 -> PASS
线上 geoautograph.top 错误口令反向: 401 -> PASS
```

---

## 六、边界与归属（⛔ 明确区分）

### 团队流程产出（派单 → 角色执行 → 独立验收）
- 卡 `t_155d994b`（backend）· 本机单栈代码部分 —— **进行中**
- 卡 `t_ef0fb5e2`（qa）· L1/L2 线上独立复验 —— **进行中**
- 卡 `t_51470ab7` —— 卡面 assignee 被标成 `qa`（派发时 backend/qa 抢同一张卡，backend 实际拿到工作树并完成实现，卡状态与 assignee 标签错乱）⇒ **⛔ 该卡面不可作为验收依据**；其实现产出由编排方独立复核（见下）

### 编排方直接执行（符合方案 A「线上实时运维操作自己做」）
- `launchctl bootout` 卸载 launchd 服务、移走 plist
- `docker stop/rm autograph-pg`
- `git merge --no-ff wt/t_l1_fix_strip` → develop（`44c85928`）
- `docker compose --env-file .env.test up -d --build backend`（重建后端容器）
- 触发 `forgot-password`、读 Mailinator 收件箱、浏览器打开重置页（**均为线上实时操作，须看着上一步结果决定下一步**）
- L1 连续登录终检脚本

### 编排方对 `t_51470ab7` 产出的独立复核（不采信交接文档，实跑验证）
| 复核项 | 结果 |
|---|---|
| `test_login_strip.py` 实跑 | **18 passed in 10.46s**（编排方亲自跑，非引用文档） |
| 红线 4 文件 diff | **空**（零改动）✅ |
| `verify_password` 是否被改 | **未改** ✅ |
| 含空格口令语义测试 | `test_auth.py:230 test_password_with_spaces` **存在且未被改** ✅ |
| 变异验证脚本性质 | 是**变异测试**（改源码副本、用完还原），**不是改库脚本** ✅ |
| 密码是否泄漏进提交 | 交接文档称提交前 grep 暂存区确认无凭据泄漏（编排方未逐字复核，⛔ 列为待 QA 复核项 D4） |

⛔ **未做**：L1 修复的**独立**验收（编排方自己实现 + 自己验证 = 自己给自己发合格证）⇒ 已派卡 `t_ef0fb5e2` 给 qa，验收标准明确写「核心价值不是复跑测试，而是质疑编排方给出的口径是否成立」，并点名 A4（两阶段比对的兼容/安全取舍）与 D2（变异鉴别力）为质疑重点。

---

## 七、密码重置全流程最终闭环（2026-12-08 16:21，Daniel 亲手完成）

⛔ **设新密码一步由 Daniel 亲手执行**（按任务要求不由 QA 代劳）；以下为编排方在其操作后取的**侧证**（⛔ 新密码明文不进任何文件/日志/聊天）。

| 验证项 | 判据 | 实测 |
|---|---|---|
| 旧密码反向 | 旧口令必须 401（两个端点各 3 次） | 本地 `['401','401','401']` ✅ / 线上 `['401','401','401']` ✅ |
| 新密码正向 | Daniel 自证可登录 | ✅（Daniel 确认） |
| token 一次性 | 最新 token `used_at` 非空 | id=15 `consumed=t` ✅ |
| 口令确已变更 | `updated_at` 推进且 ≠ `created_at` | `created_at=2026-11-29 03:39:30` → `updated_at=2026-12-08 08:21:04` ✅；哈希仍 `$2b$12$`/60 字符 |
| 账号健康 | 不得被删/禁用 | id=34 `is_active=true` ✅ |
| 另一红线账号 | `autograph-qa-20261125` 不得受影响 | id=9 存在、`is_active=true` ✅ |
| L1 可观测性 | 拒登日志 reason 可区分 | 真实日志 `reason=password_mismatch, elapsed_ms=212.9~251.1`（bcrypt 分支量级）✅ |
| ⛔ 日志不含口令 | 无口令/哈希形态 | `password_hash|\$2b\$|password=` 命中 **0** 行 ✅ |

⛔ **邮件正文提取的两个坑（供后续复用）**：
1. Mailinator 公开网页路径已改版 ⇒ 正确入口是 `/v4/public/inboxes.jsp?inbox=<name>`（旧的 `/inbox/...`、`/email/inboxes/...` 全部 404）；⛔ 但带 `?inbox=` 参数时页面仍可能显示 "Currently Empty"（JS 渲染滞后），**权威判据是 API**：`GET /api/v2/domains/public/inboxes/<name>`。
2. 取正文必须用**精确的 message id**（`/api/v2/domains/public/inboxes/<name>/messages/<id>`）；列表接口返回的 `id` 需逐字复制，**拼接错一个数字会返回空对象 `{}`**。
3. 库中只存 `token_hash`（sha256），**无明文 token** ⇒ 无法从库反推链接，必须从邮件正文取。

---

## 八、⛔ 遗留 / 待办

1. ~~**用户需亲手做**：从自己邮箱点重置链接 → 设新密码~~ ⇒ ✅ **已由 Daniel 完成（16:21）**，见第七节。
2. ✅ **已推送**：`develop` 已推送远端（`52080cb5..686cc42d`，fast-forward）；⛔ 推送前已做凭据泄漏扫描（连续 32+ hex / QQ 授权码形态 / password-secret-token 字面量赋值）全部 0 命中。
3. **进行中**：卡 `t_155d994b`（backend，`start.sh` 改端口/库/可观测性）、卡 `t_ef0fb5e2`（qa，独立复验）。
4. **不在本轮范围**：`t_03dd20b6`（DocuMind v7.1）仍为 `review`，与本轮无关。
5. **⛔ 未证实项**：两阶段比对是否引入口令碰撞（`abc` 与 `abc ` 均被接受）—— 这是设计意图，但属口径变化，已交 QA 复核（卡内 A4 项）。

---

## 九、可回滚点

| 项 | 回滚方式 |
|---|---|
| launchd 服务 | `mv ~/Library/LaunchAgents.disabled/com.autograph.ai.backend.plist ~/Library/LaunchAgents/` + `launchctl bootstrap gui/$(id -u) <plist>` |
| `autograph-pg` 容器 | `docker run` 重建并挂回 volume `766bb8eb...`（volume 未删） |
| L1 合并 | `git revert -m 1 44c85928` |
| SMTP 配置 | `deploy/docker/.env.test` 移除 7 个 SMTP 键 + 重建容器（会退回 `is_email_configured()=False`） |

---

## 十、相关文件

- 修复提交：`5bc3269b` · 合并提交：`44c85928`
- `backend/routers/auth.py` · `backend/tests/unit/test_login_strip.py` · `backend/scripts/mutate_l1_strip_check.py`
- `deploy/docker/.env.test`（⛔ gitignored，含真实凭据）
- `deploy/docker/docker-compose.test.yml` · `deploy/docker/bring-up-test-version.sh`
- `backend/services/password_reset_mailer.py` · `backend/core/settings.py`
- 原始 QA 报告：`workspace/t_l1_login_repro/qa-report/bug-report-login-intermittent-reject.md` · `workspace/t_l2_mail_repro/qa-report/bug-report-l2-mail-not-delivered.md`
- 运维手册：`workspace/t_r8_residual/OBS-1-smtp-user-guide.md`
- 派单说明：`workspace/t_l1_l2_online_verify_brief.md` · `workspace/t_local_single_stack_brief.md`

---

## 十一、凭据安全收敛（2026-12-08 收尾）

### 11.1 真实凭据已迁出仓库目录

| 文件 | 迁移前 | 迁移后 |
|---|---|---|
| `deploy/docker/.env.test` | 仓库内真实文件（600） | **软链接** → `~/.autograph/credentials/.env.test` |
| `deploy/docker/.env.qa-credentials` | 仓库内真实文件（600） | **软链接** → `~/.autograph/credentials/.env.qa-credentials` |

- 真实文件权限 600，位于 `~/.autograph/credentials/`（沿用项目既有的 `~/.autograph/` 凭据约定）。
- compose 的 `--env-file deploy/docker/.env.test` **照常可用**（已实测：`bring-up-test-version.sh` 重建后
  `is_email_configured() = True`，`geoautograph.top/api/health` 200，4 个容器全 healthy）。
- 仓库内软链接被 `.gitignore` 覆盖，不会入库。

### 11.2 机器门禁 `scripts/guard-credential-leak.sh`

四层检查：① 凭据文件 ignore 覆盖（按**实际存在的文件**判定，非模式猜测）② 真实凭据值按字面量比对已跟踪内容
（不靠形态猜）③ 同内容副本兜底（换文件名也逃不掉）④ 已跟踪内容中的密钥形态 + 暂存区。

**变异验证 7/7 全部被抓住**：注入 bcrypt 形态 / 豁免行号漂移 / 注入真 AIza / 强制 `git add -f` 凭据 /
凭据副本换未覆盖命名 / **注入真实 SMTP 授权码** / 注入真实口令明文。基线耗时约 28s。

**⛔ 过程中发现并修正一个假绿灯**：初版 1b 节用 glob `***` 匹配占位符，而 shell glob 中 `*` 匹配任意字符
⇒ 所有敏感值都被 `continue` 掉，整节检查形同虚设（注入真实授权码仍判绿）。已修正，并加了
「本节实际比对了 N 个敏感值（非空转）」自检 —— 今后若过滤规则再次吃光全部值，门禁会直接判红。

### 11.3 门禁查出的真实入库泄漏（待 QA 脱敏）

`Demo******` 明文口令在 **6 个已跟踪文件、10 处**。该口令对 `demo2026` / `autograph-qa-20261129` /
`autograph-qa-20261125` **全部已 401**（废弃口令，无当前有效风险），但仍属明文入库。
已派卡 `t_36f42078`（qa）执行脱敏 + 变异自证。

### 11.4 ⛔ 待 Daniel 亲手做：轮换 SMTP 授权码

**原因**：本轮执行凭据迁址核验时运行了 `docker compose config`，该命令会把 env-file 的**全部变量原样打印**
⇒ 真实 SMTP 授权码被输出到当时的会话记录中。

**影响面**：仅 QQ SMTP 授权码（只用于向 `smtp.qq.com` 发信）。**不影响任何 Autograph 账号密码。**

**步骤**（详见 `workspace/t_r8_residual/OBS-1-smtp-user-guide.md` 末节）：
QQ 邮箱设置 → SMTP 服务 → 生成新授权码（旧的同时失效）→ 更新
`~/.autograph/credentials/.env.test` 的 `SMTP_PASSWORD` → `cd deploy/docker && ./bring-up-test-version.sh`
→ `docker exec autograph-test-backend python -c "import backend.services.password_reset_mailer as m; print(m.is_email_configured())"`
期望 `True`。

**⛔ 以后核验 SMTP 配置一律不要用 `docker compose config`**（会打印全部变量）。只读 `is_email_configured()`。

### 11.5 本机单栈收敛（提交 `3d290e08`）

`start.sh` 与线上编排彻底错开，实测端口矩阵完全不相交：

| | backend | frontend | pg | redis |
|---|---|---|---|---|
| 本地 `start.sh` | **8000** | 8455（Vite dev，热重载） | **5435** | 8479 |
| 线上 Docker 栈 | 8488 | 9290（nginx） | 5434 | 8480 |

- `check_port` 新增占用者可区分：撞上线上时实测报
  「端口 8488 已被【Docker 容器 autograph-test-backend（端口映射 :8488）】占用，非本脚本启动的实例」，
  退出码 1，**线上容器毫发无损**（原实现误报「服务已在运行」，正是双栈争抢的成因）。
- backend 顺带修一个真实 bug：`DATABASE_URL` 默认口令字段是错误占位字面量，导致本地后端启动即
  `Application startup failed`；现改为容器初始化与连接串共用 `LOCAL_PG_PASSWORD`。
- 回滚：保留废弃 volume `766bb8eb...` 未动；launchd plist 在 `~/Library/LaunchAgents.disabled/`。
