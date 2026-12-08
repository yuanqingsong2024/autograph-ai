# OBS-1 · 配置 SMTP 让密码重置邮件能真的发出去（用户操作手册）

**为什么需要你做**：代码链路（生成一次性 token → 写库 → 发邮件 → 重置页）**已经全部做完并上线了**，本地 SMTP sink 也验证过「邮件确实发出、链接确实有效、改密确实成功」。但线上环境**一个真实 SMTP 账号都没有**，仓库和本机也搜不到任何可用凭据 —— 这一步必须由你用自己的邮箱服务商账号来做。

**⛔ 最重要的一条：密码/授权码不要发在聊天里，直接写进文件。**

---

## 第 0 步：先确认你手上有什么（5 分钟）

你需要 **一个能发信的服务商账号** + **它给你的发信凭据**。常见选择：

| 服务商 | 发信凭据是什么 | 端口 | 建议 |
|---|---|---|---|
| **QQ 邮箱** | 客户端授权码（16 位） | 465 | ⭐ 最省事，国内网络直连 |
| **163 邮箱** | 客户端授权码 | 465 | 同上 |
| **Gmail** | 应用专用密码 | 587 | 需开两步验证，国内可能不稳 |
| **阿里云 DirectMail** | AccessKey/Secret + 发信子域名 | 465/80 | 送达率高，但要备案域名 |

> ⭐ **如果你只想尽快跑通，建议用 QQ/163 邮箱 + 客户端授权码**，5 分钟能配完。

### ⚠️ 端口警告（这会直接决定你能不能成功）

本项目的发信代码支持**两种**模式，由 `SMTP_USE_SSL` 开关选择（`backend/services/password_reset_mailer.py:81-94`）：

```python
# backend/services/password_reset_mailer.py:87-94
if settings.smtp_use_ssl:
    server_obj = smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=30)
else:
    server_obj = smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=30)
    if not settings.smtp_use_ssl and settings.smtp_use_tls:
        server_obj.starttls()
```

| 端口 | 加密方式 | 需要设的开关 | 本项目能不能用 |
|---|---|---|---|
| **587** | STARTTLS | `SMTP_USE_SSL=false` + `SMTP_USE_TLS=true` | ✅ **可以**，这是最标准的 |
| **465** | 隐式 SSL（SMTP_SSL） | `SMTP_USE_SSL=true`（`SMTP_USE_TLS` 会被忽略，不报错） | ✅ **可以**（2026-12-06 起支持，见提交 `15ad7f8c`） |
| 25 | 明文 | `SMTP_USE_SSL=false` + `SMTP_USE_TLS=false` | ⚠️ 能连，但不安全，且多数服务商已封 |

**⇒ 怎么选：**
- **默认先用 587**（`SMTP_USE_SSL=false` + `SMTP_USE_TLS=true`）：QQ 邮箱 `smtp.qq.com`、163 邮箱 `smtp.163.com` 都支持 587，无需改代码。
- **服务商只给 465**（QQ/163 的默认端口就是 465）：把 `SMTP_USE_SSL=true` 写进 `.env.test` 即可，**不需要再改代码**。
- ⛔ 465 路径下**绝不能**再调 `starttls()`（对 `SMTP_SSL` 调 `starttls` 会报错）——代码已按开关分支处理，你只要选对开关即可。

---

## 第 1 步：去服务商开 SMTP 并拿授权码

### 以 QQ 邮箱为例

1. 登录 <https://mail.qq.com> → 右上角 **设置** → **账户** → 找到 **「POP3/IMAP/SMTP/Exchange/CardDAV/CalDAV 服务」**
2. 打开 **「IMAP/SMTP 服务」** 开关
3. 打开 **「POP3/SMTP 服务」** 开关
4. 点 **「生成授权码」** → 按提示用手机验证 → 得到 **16 位授权码**
   - ⛔ 这个授权码**只显示一次**，抄下来
   - ⛔ 它就是后面 `SMTP_PASSWORD` 的值，**不是你的 QQ 密码**
   - ⛔ **不要发在聊天里**
5. 确认你的 QQ 邮箱地址（就是后面的 `SMTP_FROM` 和收件测试地址）

> 163 邮箱路径类似：设置 → POP3/SMTP/IMAP → 开启 SMTP → 获取授权码。

---

## 第 2 步：把 7 个变量写进文件

**文件路径（这个文件已经 `.gitignore`，不会被提交到 Git）：**
```
/Volumes/software/new-code/autograph.ai/deploy/docker/.env.test
```

### 打开它
```bash
cd /Volumes/software/new-code/autograph.ai
nano ~/.autograph/credentials/.env.test
```

> ✅ **2026-12-08 起凭据已迁出仓库目录**：真实文件在 `~/.autograph/credentials/.env.test`
> （权限 600），仓库内 `deploy/docker/.env.test` 只是**软链接**，compose 的 `--env-file`
> 照常可用。**不要再把真实值写回仓库目录。**

### 在**文件末尾**追加这 7 行

```bash
# ===== 密码重置邮件（OBS-1）· 2026-12-06 用户配置 =====
# ⛔ 本段含真实授权码，禁止入库、禁止发到聊天里
# 提醒：587 走 STARTTLS（需 SMTP_USE_TLS=true）；465 走隐式 SSL（需 SMTP_USE_SSL=true）
SMTP_HOST=smtp.qq.com
SMTP_PORT=587
SMTP_USERNAME=你的QQ邮箱@qq.com
SMTP_PASSWORD=这里填16位授权码
SMTP_FROM=你的QQ邮箱@qq.com
SMTP_USE_TLS=true
PASSWORD_RESET_FRONTEND_BASE=https://geoautograph.top
```

### ⚠️ 三个容易踩的坑

1. **不要覆盖文件里原有的内容** —— 只在**末尾追加**。原有 40 行（`PG_PASSWORD` / `JWT_SECRET_KEY` / `GSC_*` 等）都是线上正在用的真实凭据，覆盖了会直接把线上搞挂。
2. **`SMTP_FROM` 必须是你有权发信的地址**，且与 `SMTP_USERNAME` 一致。不一致时部分服务商会拒发或进垃圾箱。
3. **`SMTP_PASSWORD` 是授权码，不是登录密码**。QQ/163 都是这样。

---

## 第 3 步：验证配置读对了（不重启，先看变量）

```bash
cd /Volumes/software/new-code/autograph.ai
grep -E '^SMTP_|^PASSWORD_RESET' deploy/docker/.env.test | sed -E 's/(PASSWORD=).*/\1***（已隐藏）/'
```
**期望输出**（密码那行会被隐藏）：
```
SMTP_HOST=smtp.qq.com
SMTP_PORT=587
SMTP_USERNAME=xxx@qq.com
SMTP_PASSWORD=***（已隐藏）
SMTP_FROM=xxx@qq.com
SMTP_USE_TLS=true
PASSWORD_RESET_FRONTEND_BASE=https://geoautograph.top
```

---

## 第 4 步：重启线上测试版让变量生效

SMTP 变量是**容器环境变量**，改 `.env.test` 后必须重建容器才生效。

```bash
cd /Volumes/software/new-code/autograph.ai
bash deploy/docker/bring-up-test-version.sh
```

这个脚本会：重建镜像 → `up -d` → 等 4 个容器 healthy → 检查隧道 connector 门禁 → 重启隧道。

**期望输出**（关键几行）：
```
✅ 容器已全部 healthy
✅ 隧道 connector 门禁通过
```

> ⛔ **不要**手动跑 `scripts/online-up.sh` —— 那个脚本会 `pkill` 共享隧道，把 StoryFactory 那边一起搞挂。

---

## 第 5 步：确认容器真的拿到了变量

```bash
docker --context orbstack exec autograph-test-backend sh -c 'echo "HOST=$SMTP_HOST PORT=$SMTP_PORT FROM=$SMTP_FROM USER=$SMTP_USERNAME TLS=$SMTP_USE_TLS"'
```
**期望**：
```
HOST=smtp.qq.com PORT=587 FROM=xxx@qq.com USER=xxx@qq.com TLS=true
```

> ⚠️ 如果这里还是空的 ⇒ 变量没透传到位（`.env.test` 写错位置/格式，或 compose 没重建）。回头检查第 2、4 步。

---

## 第 5.5 步（可选但推荐）：先测 SMTP 连通性

在真发重置邮件之前，先确认「能连上 + 能认证」：

```bash
cd /Volumes/software/new-code/autograph.ai
docker --context orbstack exec autograph-test-backend python -c "
import smtplib, os
h=os.environ.get('SMTP_HOST'); p=int(os.environ.get('SMTP_PORT','587'))
u=os.environ.get('SMTP_USERNAME'); w=os.environ.get('SMTP_PASSWORD')
s=smtplib.SMTP(h,p,timeout=20)
print('连接成功:', h, p)
try:
    s.starttls(); print('STARTTLS 成功')
except Exception as e:
    print('STARTTLS 失败:', e); raise SystemExit(1)
s.login(u,w); print('认证成功')
s.quit(); print('✅ SMTP 全部就绪')
"
```
- **全绿** ⇒ 直接跳第 6 步
- **`STARTTLS 失败`** ⇒ 端口与加密模式不匹配：587 应配 `SMTP_USE_TLS=true`；若你用的是 465，则应改配 `SMTP_USE_SSL=true`（代码已支持，2026-12-06 起）
- **`认证失败`** ⇒ 授权码错了 / 不是授权码而是登录密码

---

## 第 6 步：端到端验证（真实收件箱）

```bash
cd /Volumes/software/new-code/autograph.ai
curl -s -X POST https://geoautograph.top/api/v1/auth/forgot-password \
  -H 'Content-Type: application/json' \
  -d '{"email":"autograph-qa-20261129@mailinator.com"}' \
  -w '\nHTTP=%{http_code}\n'
```
**期望**：
```json
{"success":true,"message":"如果该邮箱已注册，重置链接已发送，请查收邮件"}
HTTP=200
```

然后**去 mailinator.com 收件箱看**（这个测试账号的邮箱就是 mailinator.com）。

---

## 第 7 步：确认后端日志

```bash
docker --context orbstack logs autograph-test-backend --since 5m | grep -i "邮件"
```
**期望看到这一行**：
```
密码重置邮件已投递至 autograph-qa-20261129@mailinator.com
```
⚠️ **注意**：日志里**只会有 `to=` 和 `token_hash_prefix=`，不会有明文 token**（这是 SEC-1 红线，别担心也别去要求它打明文）。

---

## 第 8 步：走完最后一步（Daniel 亲自操作）

1. 打开 mailinator.com 收件箱 → 收到「重置你的登录密码」邮件
2. 点邮件里的链接 → 打开 `https://geoautograph.top/reset-password?token=...`
3. 设新密码 → 提交
4. 用新密码登录 ⇒ 成功即 OBS-1 完全闭环

---

## ⛔ 红线（务必遵守）

| 红线 | 说明 |
|---|---|
| **不要把授权码发在聊天里** | 只写进 `.env.test`。发了就等于泄露，须立刻去服务商后台吊销重置 |
| **不要覆盖 `.env.test` 原有内容** | 只在**末尾追加**。原有内容是线上正在用的真实凭据 |
| **不要把 `.env.test` 提交到 Git** | 已在 `.gitignore`（`git check-ignore -v` 可自证）。⛔ 禁 `git add .` / `git add -A` |
| **不要删测试账号** | `autograph-qa-20261125` / `autograph-qa-20261129` |
| **不要删 `QA复验-` 数据** | Campaign / 品牌档案 / 问题集 / 问题集2 / 追踪器 |
| **不要跑 `scripts/online-up.sh`** | 会 `pkill` 共享隧道，波及 StoryFactory |

---

## 出问题怎么找我

把这几条命令的输出贴给我（**授权码那行已经脱敏，随便贴**）：

```bash
# 1. 变量读对了没
grep -E '^SMTP_|^PASSWORD_RESET' /Volumes/software/new-code/autograph.ai/deploy/docker/.env.test | sed -E 's/(PASSWORD=).*/\1***/'

# 2. 容器拿到没
docker --context orbstack exec autograph-test-backend sh -c 'echo "$SMTP_HOST $SMTP_PORT $SMTP_FROM $SMTP_USERNAME $SMTP_USE_TLS"'

# 3. 连不上时的具体错误
docker --context orbstack logs autograph-test-backend --since 10m | grep -i "邮件"
```

---

## 附：成功配好后，线上还剩什么

配置完 SMTP 后，OBS-1 从「阻塞」变成「通过」，第三轮 6 项就**全部通过**了。

**唯一还需要人工的**是第 8 步的「设新密码」——按复验口径这步由 Daniel 本人操作，QA 只做到打开重置页为止。

---

## ⛔ 待办：轮换 SMTP 授权码（2026-12-08 记录）

**原因**：2026-12-08 在执行"凭据迁出仓库"核验时，运行了
`docker compose config`，该命令会把 env-file 的**全部变量原样打印**到终端，
导致真实 SMTP 授权码被输出到当时的会话记录中。

**影响面**：仅 SMTP 授权码（QQ 客户端授权码）。该授权码只用于向 `smtp.qq.com` 发信，
泄露后果是他人可用它以你的邮箱身份发信。**不影响任何 Autograph 账号密码**。

**轮换步骤**（需 Daniel 亲手做）：

1. 登录 QQ 邮箱网页版 → 设置 → 账号 → POP3/IMAP/SMTP/Exchange/CardDAV/CalDAV 服务
2. 找到「SMTP 服务」→ 点「生成授权码」→ 手机验证 → 得到**新的 16 位授权码**
   （旧的会同时失效）
3. 更新文件（**只改这一行**，不要动其它内容）：
   ```bash
   nano ~/.autograph/credentials/.env.test
   # 找到 SMTP_PASSWORD= 那一行，替换为新授权码
   ```
4. 重建后端容器使新值生效：
   ```bash
   cd /Volumes/software/new-code/autograph.ai/deploy/docker && ./bring-up-test-version.sh
   ```
5. 验证（**不打印真实值**）：
   ```bash
   docker exec autograph-test-backend python -c \
     "import backend.services.password_reset_mailer as m; print('is_email_configured =', m.is_email_configured())"
   ```
   期望：`is_email_configured = True`

**⛔ 以后核验 SMTP 配置一律不要用 `docker compose config`**（它会打印全部变量）。
正确做法是只读单个变量名是否存在，或直接看容器的 `is_email_configured()`。
