# Autograph AI · 线上测试版部署指南

本机 Docker 起一套完整 Autograph（PostgreSQL + Redis + 后端 + 前端网关），
通过 Cloudflare 隧道以固定域名对外暴露，作为**线上测试版**。

---

## 0. 现状摘要（取数时刻 2026-11-25 +0800）

| 项 | 值 |
|---|---|
| 容器运行时 | **OrbStack 2.2.5**（`/usr/local/bin/docker` 指向 OrbStack 的 xbin） |
| Docker context | 默认是 `desktop-linux`（Docker.app 是空壳 ⇒ socket 无响应 ⇒ 命令挂起）<br>⇒ **必须显式 `--context orbstack`** |
| Compose | v2.39.2 |
| 隧道 | `cloudflared` + **本项目独立隧道 `autograph-preview`**（配置 `~/.cloudflared/config-autograph.yml`，launchd 服务 `com.autograph.storyfactory-tunnel`），**已在运行**<br>⚠️ 与 soloforge-storyfactory 的 `soloforge` 隧道**完全独立**（故障域隔离，见第 3.1 节） |
| 域名 | `geoautograph.top`（主，DNS CNAME → `autograph-preview`，已生效）<br>`autograph.storyfactory.dpdns.org`（镜像备用，共用同一套后端/数据库） |
| 宿主机端口 | 前端网关 `9290`、后端 `8488`、PG `5434`、Redis `8480`（本机 `autograph-redis` 占 8479，故本方案用 8480；见第 5.6 节） |

---

## 1. 一次性准备

### 1.1 生成凭据文件

```bash
cd /Volumes/software/new-code/autograph.ai
cp deploy/docker/.env.test.example deploy/docker/.env.test
```

编辑 `deploy/docker/.env.test`，至少设置：

| 变量 | 说明 |
|---|---|
| `JWT_SECRET_KEY` | **必填**，生产模式要求 ≥32 字符<br>`python -c "import secrets;print(secrets.token_urlsafe(48))"` |
| `PG_PASSWORD` | PostgreSQL 口令 |
| `ALLOWED_ORIGINS` | `https://geoautograph.top,https://www.geoautograph.top,https://autograph.storyfactory.dpdns.org` |
| `API_BASE_URL` | `https://geoautograph.top`（GSC OAuth redirect_uri 与 cookie Secure 共用；契约 3.5.1 生产必填，缺失则 GSC A 层 fail-closed） |
| `GSC_STATE_HMAC_SECRET` | **GSC 必填**，≥32 字符<br>`openssl rand -hex 32`。用于 OAuth state 的 HMAC 会话绑定（防 OAuth 劫持）；⛔ 禁入库，仅经本文件注入 |
| `GSC_CREDENTIALS_PATH` | 容器内凭据路径，默认 `/home/autograph/.autograph/gsc_credentials.json` |
| `GSC_TOKEN_PATH` | 容器内 per-user token 目录，默认 `/home/autograph/.autograph/gsc_tokens` |

> `deploy/docker/.env.test` 已加入 `.gitignore`，且被 `.dockerignore` 排除 ⇒ 不会入库、不会进镜像。

### 1.1b GSC（Search Console）凭据投放

GSC OAuth 需要**一份 Google OAuth 客户端凭据 JSON**（Google Cloud Console → API 和服务 → 凭据 → 创建 OAuth 客户端 ID → 下载 JSON）。

```bash
# 1) 放到宿主机 ~/.autograph/（已被 compose bind mount 进容器）
cp ~/Downloads/client_secret_*.json ~/.autograph/gsc_credentials.json

# 2) Google Cloud Console 里登记的【授权重定向 URI】必须与线上一致：
#    https://geoautograph.top/api/v1/gsc/callback
#    （由 API_BASE_URL 推导；换域名必须同步改这里）
```

**投放后的检查**：

```bash
docker exec autograph-test-backend ls -l /home/autograph/.autograph/gsc_credentials.json
docker exec autograph-test-backend printenv | grep GSC_
```

**未投放时的表现**：`GET /api/v1/gsc/connect` 返回 500，message 为
`GSC credentials 文件未找到。请先配置 Google OAuth 客户端凭证。`（这是**预期**行为，非缺陷）。

⛔ 凭据 JSON 与 token 一律落在宿主机 `~/.autograph/`，**绝不进仓库、绝不进镜像**。

### 1.2 确认容器运行时可用

```bash
docker --context orbstack ps
docker --context orbstack compose version
```

---

## 2. 构建与启动

```bash
cd /Volumes/software/new-code/autograph.ai

# 构建两个镜像
docker --context orbstack compose -f deploy/docker/docker-compose.test.yml \
  --env-file deploy/docker/.env.test build

# 起服务（pg / redis 会先 healthy，migrate 跑一次 alembic upgrade head，backend 再起）
docker --context orbstack compose -f deploy/docker/docker-compose.test.yml \
  --env-file deploy/docker/.env.test up -d
```

### 2.1 验收：容器状态

```bash
docker --context orbstack compose -f deploy/docker/docker-compose.test.yml \
  --env-file deploy/docker/.env.test ps
```

期望：`pg` / `redis` / `backend` / `frontend` 均 `Up (healthy)`，`migrate` 为 `Exited (0)`。

### 2.2 验收：迁移真的执行了（不是 create_all 假绿）

```bash
docker --context orbstack exec autograph-test-pg psql -U autograph -d autograph \
  -tAc "select version_num from alembic_version"
```

期望输出：`geo_ai_visibility_p0_v1`

```bash
docker --context orbstack exec autograph-test-pg psql -U autograph -d autograph \
  -tAc "select count(*) from information_schema.tables where table_schema='public'"
```

⚠️ **判读**：必须同时满足「`alembic_version` 存在且为 head」+「表数 > 100」。
只看到表多而 `alembic_version` 不存在 ⇒ 是 `create_all` 半迁移假绿库，**不可信**。

### 2.3 验收：HTTP

```bash
curl -fsS http://127.0.0.1:8488/api/health
curl -fsSI http://127.0.0.1:9290/ | head -1
```

### 2.4 创建测试账号

```bash
docker --context orbstack exec -e SEED_USERNAME=testadmin \
  -e SEED_PASSWORD='<你的密码>' \
  autograph-test-backend python -m scripts.seed_test_user
```

脚本 `scripts/seed_test_user.py`：幂等、bcrypt 哈希（与 `backend/routers/auth.py` 同算法）、
凭据只从环境变量读取（不硬编码）。

---

## 3. 隧道与固定域名

### 3.1 DNS 记录（已完成）

```bash
cloudflared tunnel route dns --overwrite-dns autograph-preview geoautograph.top
```

DNS CNAME 指向 **`autograph-preview`** 隧道（本项目独立隧道）⇒ 解析到 Cloudflare 代理 IP。

> ⭐ **2026-11-25 隧道已独立**：拆分为 `autograph-preview`（本项目）与 `soloforge`
> （soloforge-storyfactory 项目）两条**完全独立**的隧道 —— 不同 tunnel name ⇒
> 不同 connector 池 ⇒ 不同边缘连接 ⇒ **故障域隔离**。
> ⛔ 不要再把本项目的 hostname 挂到 `soloforge` 上（那会重新回到共用隧道）。

### 3.2 ingress 路由

本项目的 ingress 在**独立配置文件** `~/.cloudflared/config-autograph.yml` 里（已写入）：

```yaml
tunnel: 6d11e265-3eb8-4167-b10f-776ec000db68   # 隧道资源 ID（非凭据，可公开）
credentials-file: ~/.cloudflared/<TUNNEL-UUID>.json  # 凭据文件，内容一律不落文档

ingress:
  - hostname: geoautograph.top
  - hostname: www.geoautograph.top
    service: http://127.0.0.1:9290
  - service: http_status:404
```

> ⛔ 本项目的 ingress **不再**混在 `~/.cloudflared/config.yml` 里 —— 那份配置属于
> soloforge-storyfactory 的 `soloforge` 隧道，两边各改各的，互不影响。
> ⚠️ 改完需**重启 cloudflared 隧道进程**才生效（ingress 在启动时读取）：
> 用下面的 `launchctl kickstart -k`，不要直接 `kill`。

### 3.3 隧道重启

本项目隧道由 launchd 服务 `com.autograph.storyfactory-tunnel` 托管（`KeepAlive`）：

```bash
# 确认当前 cloudflared 进程跑的是哪条隧道（本机可能同时有两个，属正常）
ps -Ao pid=,command= | grep '[c]loudflared'

# 只重启本项目自己的 launchd 服务
launchctl kickstart -k gui/$(id -u)/com.autograph.storyfactory-tunnel
```

⛔ **不要** `kickstart` 别的项目的服务（例如 `com.soloforge.storyfactory-tunnel`）——
那等于重启别人正在用的隧道。
⛔ **不要**用裸 `cloudflared tunnel run autograph-preview` 手工起隧道 —— 那正是孤儿
connector 的来源（见第 7.1 节）。

### 3.4 验收

```bash
curl -fsSI https://geoautograph.top/ | head -1
curl -fsS https://geoautograph.top/api/health
```

浏览器打开 <https://geoautograph.top>，用测试账号登录。

---

## 4. 重建（清库重来）

```bash
docker --context orbstack compose -f deploy/docker/docker-compose.test.yml \
  --env-file deploy/docker/.env.test down -v
docker --context orbstack compose -f deploy/docker/docker-compose.test.yml \
  --env-file deploy/docker/.env.test up -d --build
```

`-v` 会删除 `autograph_test_pgdata` / `autograph_test_redisdata` 卷 ⇒ 数据全清。

---

## 5. 排查手册

### 5.1 `docker` 命令挂起（无响应）

**症状**：`docker --version` 一直不返回。
**原因**：context 是 `desktop-linux`，但 `Docker.app` 只是空壳目录（无 daemon）。
**处置**：加 `--context orbstack`。

### 5.2 构建时 apt / pip / npm 拉不动

**症状**：`Unable to locate package curl` / `npm error ERESOLVE` / pip 超时。
**原因**：容器内直连 `deb.debian.org` / `pypi.org` / `registry.npmjs.org` 会被**宿主代理的
fake-IP DNS**（198.18.x.x）污染 —— 解析得到假 IP，但没有对应出口。
**处置**：Dockerfile 已显式指定国内镜像源：

| 用途 | 源 | 可覆盖的 build-arg |
|---|---|---|
| apt | `mirrors.aliyun.com/debian` | `APT_MIRROR` / `APT_SECURITY_MIRROR` |
| pip | `mirrors.aliyun.com/pypi/simple/` | `PIP_INDEX_URL` |
| npm | `registry.npmmirror.com` | `NPM_REGISTRY` |

境外构建环境用 `--build-arg` 覆盖回官方源即可。

### 5.3 前端容器 `npm ci` 报 ERESOLVE

**原因**：`frontend/.npmrc` 里有 `legacy-peer-deps=true`，但 Dockerfile 若漏 COPY 该文件，
容器内 npm 就会因 peer 冲突失败（而本机 npm ci 因读到该文件所以成功）。
**处置**：Dockerfile 已 `COPY frontend/.npmrc`；勿删。

### 5.4 后端启动报 `CoreEeaTRuntimeUnavailable`

**原因**：`backend/vendor/aaron-marketing-skills-v20.2.0/**/SKILL.md` 与 `references/*.md`
是 CORE-EEAT 审计的 fail-closed 必需文件，被 `.dockerignore` 排除。
**处置**：`.dockerignore` **不得**排除 backend 内的 `.md`。

### 5.5 后端启动报 pricing 相关异常

**原因**：`pricing.json` 缺失或解析失败 ⇒ 后端 fail-fast 抛错终止启动（这是有意的）。
**处置**：确认镜像里有 `/app/pricing.json`（Dockerfile 已 COPY）。

### 5.6 端口冲突

| 服务 | 宿主机端口 | 冲突对象 |
|---|---|---|
| 前端网关 | 9290 | — |
| 后端 | 8488 | 本机开发后端也在 8488 ⇒ 先停本机开发服务 |
| PostgreSQL | 5434 | 本机 `autograph-pg` 用 5433 |
| Redis | 8480 | 本机 `autograph-redis` 已占 8479 ⇒ 本方案改用 8480 |

---

## 6. 与生产环境的关系

本方案**不是**生产部署。差异：

| 维度 | 线上测试版（本方案） | 生产（Railway） |
|---|---|---|
| 数据库 | 本机 Docker PG（新建干净库） | Railway PostgreSQL |
| 后端 | 容器内 uvicorn | Railway（nixpacks） |
| 前端 | 容器内 nginx | Vercel（`frontend/vercel.json`） |
| 域名 | `geoautograph.top`（主，Cloudflare 隧道）<br>`autograph.storyfactory.dpdns.org`（镜像备用） | 待定（`vercel.json` 仍是占位符 Railway 域名） |
| 数据 | 空库 + 种子账号 | 真实用户数据 |

⚠️ 本机 PG 库里**没有**真实用户数据；线上测试版看到的是空数据视图。
⚠️ 新迁移 `geo_ai_visibility_p0_v1` 是否已在**真实生产库**执行仍未确认
（需 Railway 部署日志 + 生产五值）。

---

## 7. 已知限制：跨境链路延迟（2026-11-22 实测）

固定域名经 Cloudflare 隧道从本机家宽回源。实测结论：

| 环节 | 实测 |
|---|---|
| 本地网关 9290 | 6 ms |
| 本地后端 8488 | 120 ms |
| Cloudflare 边缘 TCP 握手 | **190 ms+**（`cf-ray` 显示落点 `-LAX` 洛杉矶） |
| 固定域名端到端 | 1.3 s – 26 s，15 次采样 13 次成功 |

**判定**：家宽出口在中国，Cloudflare 把该 zone 分配到 LAX 边缘，跨境往返是**物理限制**，
不是应用、Docker 或隧道配置问题。对照证据：同隧道上的老域名
`storyfactory.dpdns.org` 表现完全相同（同样 30 s 超时）。

⚠️ **2026-11-24 订正**：本节原表述把同隧道老域名同样超时当作「纯粹跨境延迟」的证据，
但对照实验显示 —— 同隧道三个域名**都**间歇 `000`（9/12、9/10、4/8），
而三个本地端口**全部 200** ⇒ 残余超时发生在**隧道/边缘链路层**，
不只是「1–27 s 的跨境延迟」。⇒ 准确表述是：**跨境延迟 + 链路层间歇超时 + 孤儿互顶，三者叠加**，
其中孤儿那部分已由第 7.1 节的门禁拦住。排查顺序见第 7.1 节「判据顺序」。

**处置**：
- 功能验收、内部试用：**可正常使用**（页面与 API 均正确返回）。
- 面向国内用户的正式上线：改用境内或香港/日本边缘的部署
  （Railway / Vercel 亚洲区，或国内云 + 自有域名）。
- 若要排查隧道本身是否健康，判据是
  `cloudflared tunnel info autograph-preview` 有 connector，且
  `http://127.0.0.1:20241/metrics` 的 `cloudflared_tunnel_total_requests`
  在发请求前后**增长**（不增长 = 请求没到隧道，瓶颈在边缘侧）。

**隧道运维要点**：
- ⭐ **本项目隧道已独立**（2026-11-25）：隧道名 `autograph-preview`，配置
  `~/.cloudflared/config-autograph.yml`，launchd 服务 `com.autograph.storyfactory-tunnel`。
  soloforge-storyfactory 项目用的是另一条隧道（`soloforge`）和另一个 launchd 服务，
  两者 **connector 池独立、故障域隔离** —— 邻居项目重启/起孤儿都不会影响本项目。
- 本机隧道由 launchd 服务 `com.autograph.storyfactory-tunnel` 托管（`KeepAlive`），
  重启用 `launchctl kickstart -k gui/$(id -u)/com.autograph.storyfactory-tunnel`，
  不要直接 `kill`（可能留下孤儿 connector 互相顶替）。
  ⛔ 不要 `kickstart` 邻居项目的 launchd 服务 —— 那等于重启别人正在用的隧道。
- 协议已设为 `--protocol http2`（QUIC 在家宽链路上会出现
  `failed to accept QUIC stream: timeout: no recent network activity` 导致请求 30 s 超时）。

### 7.1 隧道 connector 门禁（BUG-TUNNEL-GATE-01 / -02 / -03）

「孤儿 connector」缺陷已**复发五次**（2026-11-23 08:43 为第四次，23:29 为第五次）。
现已由机器门禁拦截，不依赖人记得检查。

**脚本**：`deploy/docker/scripts/check-tunnel-connector-count.sh`

**怎么用**

```bash
# 手动检查（退出码即结论）
bash deploy/docker/scripts/check-tunnel-connector-count.sh

# 跑脚本自带的自测（20 个场景，不需要真实进程状态）
bash deploy/docker/scripts/test-check-tunnel-connector-count.sh
```

⭐ **门禁只管本项目自己的隧道**（BUG-TUNNEL-GATE-03）

隧道在 2026-11-25 拆分为独立隧道后，门禁**必须**只统计跑本项目隧道的 connector：

| 项 | 值 | 来源 |
|---|---|---|
| 本项目隧道名 | `autograph-preview` | `--tunnel-name` / `TUNNEL_NAME` |
| 本项目 launchd 服务 | `com.autograph.storyfactory-tunnel` | `--launchd-service` / `TUNNEL_LAUNCHD_SERVICE` |
| 邻居项目（soloforge-storyfactory）隧道 | `soloforge`（**与本项目无关，不计入**） | — |

判据（`cmd_runs_tunnel`）：把命令行**按空白切分成 token**，
要求「某个 token 恰好是 `run`，且紧随其后的 token **恰好等于**隧道名」。

- ✅ 精确 token 相等 ⇒ **不是子串匹配**：`--tunnel-name soloforge` 不会把
  `run soloforge-preview` 误算进来（将来新增同前缀隧道也不会误伤）
- ✅ 只看 `run` 的下一个 token ⇒ 不会命中 `--config .../config-autograph.yml` 这类路径
- ✅ 不关心 `run` 前面有多少参数、顺序如何 ⇒ **不绑命令行整体形状**

⛔ 所以现在本机同时跑着两个 cloudflared（本项目 1 个 + 邻居项目 1 个）时，
门禁正确输出「检测到 connector 数量：1」并返回 0；**另一个隧道的 PID 会单列在
「不计入的其它隧道 connector 数量」里，不影响判定**。

`bring-up-test-version.sh` 在**做任何副作用之前**（早于 docker 构建）就检查门禁脚本
**是否存在且可执行**；随后在**隧道重启之前**调用该门禁（并把本项目隧道名 /
launchd 服务名显式传给门禁）。两道都是 **fail-closed**：

| 情况 | 行为 |
|---|---|
| 门禁脚本**不存在或不可执行** | `bring-up-test-version.sh` **立即非 0 退出**，不做任何后续动作（不构建、不重启隧道、不拉起第二个 connector） |
| 门禁脚本存在但**判定未通过**（返回非 0） | `bring-up-test-version.sh` **立即非 0 退出**，不执行 `launchctl kickstart` |

⛔ 门禁**没有**「缺失 ⇒ 跳过检查」的路径 —— 否则等于让门禁被静默绕过，
恢复流程会继续拉起第二个 connector（孤儿 connector 的来源）。

**判据**（只针对本项目隧道的 connector；结构性质，与命令行写法无关）

| 条件 | 结论 | 退出码 |
|---|---|---|
| 本项目隧道 connector 数 = 0 | 隧道未运行，不算通过 | 2 |
| connector 数 > 允许上限（默认 1） | 超过允许上限 | 1 |
| 存在**未被 launchd 托管**的 connector（且数 ≤ 上限） | 孤儿实例存在 ⇒ 互顶风险 | 1 |
| 恰好 1 个且未被 launchd 托管 | 孤儿独占，权威未运行 | 3 |
| 恰好 1 个且被 launchd 托管 | 正常 | 0 |
| 全部 connector 均被 launchd 托管且数 ≤ 上限 | 正常 | 0 |

⛔ **孤儿豁免不存在**：放宽 `--max-connectors` / `TUNNEL_MAX_CONNECTORS` 到 ≥2
**不会**让「未被 launchd 托管的孤儿」变得合法 —— 上限只放宽**数量**，
「有没有孤儿」这一条判据始终生效。
⛔ 托管状态**未知**（清单未提供该字段）按**未托管**处理 —— 无法证明托管 ⇒ fail-closed。

「是否被 launchd 托管」的判据 = `launchctl list` 中存在该 PID 对应的 label。

⛔ **判据与文案同源**：脚本先算出唯一结论（`VERDICT` + 退出码），
再**由结论**渲染输出文案。⛔ 不存在「数量已超过上限却判通过」的分支，
因此不会出现「数量 2 / 上限 1 / 未超过上限」这类自相矛盾输出。

⛔ **不作为判据的三件事**（实测均为巧合，形态会变）：
- 命令行**缺 `--config`** —— 本次两次孤儿都缺，但那只是巧合；
  权威实例与孤儿实例的隧道名、协议参数可以完全相同。
- **PPID == 1** —— 实测孤儿实例的 PPID 同样是 1（看起来像被 launchd 拉起，实则不是）。
- **metrics 端口** —— 实测孤儿为随机高位（20242 / 20243），权威为 20241，端口不可当判据。

**失败时怎么办**

| 门禁输出 | 处置 |
|---|---|
| >1 个 connector | 只 `kill` **未被 launchd 托管**的那个 PID（输出里已标明「孤儿实例」）；⛔ 不要 kill 权威实例 |
| 0 个 connector | `launchctl kickstart -k gui/$(id -u)/com.autograph.storyfactory-tunnel` 拉起权威实例 |
| 1 个但未被托管 | 先 `kill` 该孤儿，再用上面的 `kickstart` 拉起权威实例 |
| 门禁脚本缺失 / 不可执行 | 从仓库恢复 `deploy/docker/scripts/check-tunnel-connector-count.sh` 并 `chmod +x`，再重跑 `bring-up-test-version.sh` |
| 需要重启权威实例 | 一律用 `launchctl kickstart -k`，⛔ 不要直接 `kill` |

⛔ **不要用裸 `cloudflared tunnel run autograph-preview` 手工起隧道** —— 那正是孤儿 connector 的来源。

**判据源可注入**（供隔离环境构造坏输入，不依赖真实进程状态）

| 选项 | 环境变量 | 内容格式 |
|---|---|---|
| `--tunnel-name` | `TUNNEL_NAME` | 只统计跑这条隧道的 connector，默认 `autograph-preview` |
| `--launchd-service` | `TUNNEL_LAUNCHD_SERVICE` | 本项目隧道的 launchd 服务名（仅用于提示文案与接入点对齐） |
| `--ps-file` | `CONNECTOR_PS_FILE` | 进程表快照：`PID 空格 命令行` |
| `--launchctl-file` | `CONNECTOR_LAUNCHCTL_FILE` | launchd 表快照：`PID<TAB>Status<TAB>Label` |
| `--est-file` | `CONNECTOR_EST_FILE` | 边缘连接数：`PID<TAB>数量` |
| `--list-file` | `CONNECTOR_LIST_FILE` | 已算好的清单：`PID<TAB>yes\|no<TAB>连接数<TAB>命令行`（命令行列参与隧道归属判定，必须提供） |

注入的是**原始证据表**，connector 数量、隧道归属与托管判定仍由脚本计算 ——
避免把判据本身写进 fixture 导致自测变成同义反复。

**自测覆盖的隧道隔离回归**（`test-check-tunnel-connector-count.sh`）

| 场景 | 内容 | 期望 |
|---|---|---|
| ⑪ | 同一份进程表里 `run autograph-preview`（托管）+ `run soloforge`（托管） | 数量 1、退出码 0 |
| ⑫ | `--tunnel-name soloforge`，进程表同时有 `run soloforge` 与 `run soloforge-preview` | 数量 1（子串匹配会数成 2） |
| ⑬ | 隧道名只出现在 `--config ...config-autograph-preview.yml` 路径里 | 数量 0、非 0 退出 |
| ⑭ | `--config` 出现在 `run` **之后**（参数顺序变化） | 数量 1、退出码 0 |
| ⑮ | 只有邻居隧道在跑，本项目 0 个 | 数量 0、非 0 退出（fail-closed） |
| ⑯ | 门禁通过后 bring-up 的 `launchctl kickstart` 目标与 `cloudflared tunnel info` 目标 | 必须是**本项目**的服务/隧道 |
| ⑰ | 静态守卫：生产脚本不得再出现邻居项目的服务名 / 隧道名 | 断言全绿 |

**⭐ 关键区分：`000` 超时有两个成因，不要混为一谈**

首次复发时该现象被错误结案为「Cloudflare zone 落 LAX 的跨境物理限制」—— **那是误判**。
2026-11-24 的对照实验给出了更准确的表述：**孤儿互顶 + 链路层本身，两者叠加**。

| 现象 | 结论 | 可控性 |
|---|---|---|
| 连续探测**全部 200**，耗时 1–27 s 波动 | 跨境 LAX 物理延迟 | **不可控**（只能换部署位置） |
| 出现 **`000` / 40 s 超时**（curl 超时返回码） | **两个成因叠加**：① 孤儿 connector 互顶 ② 隧道/边缘链路层本身 | ① 可控（清孤儿）② 不可控（需换部署位置） |
| 出现 502 / 530 | 边缘到 origin 路由不稳 | 先查 connector 数量，再查 ingress |

**判据顺序（照此顺序查，不要跳步）**：

1. 先跑门禁排除孤儿（`deploy/docker/scripts/check-tunnel-connector-count.sh`）：
   - 若 RC=1 ⇒ 存在孤儿 ⇒ 孤儿互顶是成因之一，清孤儿后重测
2. 清完孤儿仍 000 ⇒ **属链路层**，用对照实验定性：
   - 同一隧道上的**其他域名**是否也间歇 000？
     - **是** ⇒ 链路层问题（三个域名同时测，本地端口同时测）
     - **否** ⇒ 该域名的 ingress / 后端问题
3. 本地端口直连恒 200 + 经隧道间歇 000 ⇒ 问题在隧道/边缘侧，**不在你的应用**

⚠️ **2026-11-24 实测对照**（拆分前，三个域名共用 `soloforge` 隧道）：
`geoautograph.top` 9/12、`autograph.storyfactory.dpdns.org` 9/12、`storyfactory.dpdns.org` 9/10、`api.storyfactory.dpdns.org` 4/8，
而三个本地端口（9290 / 9288）全部 200 ⇒ 残余 000 属**链路层**，与孤儿、与业务代码均无关。
（2026-11-25 隧道已拆分，本项目走独立隧道 `autograph-preview`；此处的对照结论是**历史证据**，
用来说明「清完孤儿仍 000」时如何定性。）

⛔ 跨境延迟是**延迟**，**不会**产生 40 s 超时（curl 返回 `000`）。
⛔ 不可用「固定域名比本地慢」直接归因为跨境 —— **必须先跑门禁排除孤儿 connector**，
否则会把可修的本地问题错记成不可控的物理限制。
⛔ 反过来也不可把 `000` 一律归给孤儿 —— 清完孤儿仍 000 说明还有链路层成因，**两个成因叠加**。

---

## 8. 一键恢复（重启机器后）

```bash
bash deploy/docker/bring-up-test-version.sh
```

脚本按序完成：检查 OrbStack → 构建三镜像 → 启动栈（migrate 先跑完整 Alembic 链，
backend 等 `service_completed_successfully`）→ 等待全部 healthy →
**隧道 connector 门禁**（见第 7.1 节；返回非 0 ⇒ fail-closed 退出，不重启隧道）→
`launchctl kickstart -k` 重启**本项目**隧道（`com.autograph.storyfactory-tunnel`）→ 等待隧道连接
（`cloudflared tunnel info autograph-preview`）→ 对固定域名 5 个路径做 HTTP 验收。

**注意**
- 必须用 `docker --context orbstack`（默认 `docker` 指向空壳 Docker.app），脚本已内置。
- 凭据只从 `deploy/docker/.env.test` 读取；该文件已被 `.gitignore` 排除，**不得**入库。
- 若部分路径未返回 200，先看第 7 节：跨境链路延迟属物理限制，
  排查顺序为 本地 9290 → 隧道 `total_requests` 是否增长 → 边缘 RTT。

---

## 9. 线上测试版的已知功能缺陷（2026-11-22 22:50 更新）

本测试版后端运行在**真实 PostgreSQL** 上，因此会暴露 SQLite 下看不到的缺陷。

### 9.1 已修复并已部署（2026-11-22 22:42 重建镜像后生效）

| 缺陷 | 现象 | 卡 | 状态 |
|---|---|---|---|
| `quota_engine` PG 参数绑定 | 后端启动日志 `quota 缓存启动重建失败（回退空缓存）: List argument must consist only with dictionaries`；带配额闸的端点 500；重启后配额缓存无法回填 | `t_44656ae9` | ✅ 已修（`8c0cdb0e`） |
| 测试夹具 SQLite 方言 | 部分后端测试在真实 PG 下于 INSERT 阶段即失败，没跑到被测逻辑 | `t_56b2e02d` | ✅ 已修（`bfddcd56`） |
| `CollectorManager` 缺参 / 会话时区 | 工作流 collect 节点执行失败；会话过期判定存在 8 小时时区错位 | `t_8aabf6b7` | ✅ 已修（`9d35315e`） |

**修复后的真实 PostgreSQL 全量测试结果**（编排方与独立回归卡 `t_023f800e` 各自独立复跑）：

```
0 failed, 1489 passed, 8 skipped, 2 xfailed
```

（修复前为 `115 failed, 1351 passed`）

### 9.2 当前已知未修复

| 缺陷 | 现象 | 卡 |
|---|---|---|
| `?` → `:param_N` 转换不感知引号（P2） | SQL **字面量内含 `?`** 且排在真占位符之前时，真占位符被抢先替换 ⇒ 残留裸 `?`（PG 中是 JSONB 操作符）⇒ 语法/语义错误；同时字面量内容被污染。**当前仓库无调用点命中 ⇒ 无线上触发路径** | `t_e212520f`（进行中） |

### 9.2.1 已修复：隧道孤儿 connector 门禁（BUG-TUNNEL-GATE-01 / -02）

| 项 | 内容 |
|---|---|
| 现象 | 固定域名间歇 `curl 000`（40 s 超时），本地网关恒 200/4 ms；**已复发五次**（2026-11-23 08:43 为第四次，23:29 为第五次） |
| 根因 ① | 孤儿 cloudflared connector 与 launchd 权威实例并存 ⇒ 向同一隧道注册并互相顶替 |
| 根因 ②（第五次查明） | **跨项目共用同一条隧道**：`soloforge-storyfactory/scripts/online-up.sh` 每次部署都会**裸起**一个 `soloforge` connector（同名隧道 ⇒ 同一 connector 池 ⇒ 与本项目实例互顶）。⚠️ 该脚本里的 `pkill -f "cloudflared tunnel .*run soloforge"` 经 2026-11-25 实测**匹配不到任何进程**（真实命令行在 `cloudflared` 与 `tunnel` 之间插了 `--config … --protocol http2`，正则断了），因此「它杀掉本项目权威实例」**未被证实**；但裸起同名隧道这一点是真实的，且它每次部署都会堆积一个 connector。✅ **已于 2026-11-25 隧道拆分根治**：本项目改用独立隧道 `autograph-preview` + 独立 launchd 服务 `com.autograph.storyfactory-tunnel` ⇒ 邻居的孤儿不再进入本项目故障域（实测邻居有孤儿时本项目域名仍 8/8 全 200） |
| 误判记录 | 首次复发被结案为「跨境 LAX 物理限制」—— 跨境是**延迟**（1–27 s），不会产生 40 s 超时。⚠️ 反向也需订正：`000` **不是**孤儿专属症状，清完孤儿仍 000 ⇒ 链路层成因叠加（见第 7.1 节对照实验） |
| 修复 | ① 新增 `deploy/docker/scripts/check-tunnel-connector-count.sh`（connector 数量 + launchd 托管态判据）+ 自测 + 接入 `bring-up-test-version.sh`（第 0 步可用性检查 + 隧道重启前 fail-closed）；② **隧道隔离**（本项目改用独立隧道 `autograph-preview`，见第 3.1 节）；③ `BUG-TUNNEL-GATE-03`：门禁改为**只统计本项目隧道的 connector**（精确 token 匹配 + `--tunnel-name`），接入点全部指向本项目 launchd 服务 / 隧道 / 日志 |
| 能力边界 | ✅ 隧道隔离后**故障域已分离**：邻居项目起孤儿 / 重启只影响它自己的 connector 池。门禁职责收敛为「本项目隧道只有 1 个被 launchd 托管的 connector」；⛔ 门禁**不**统计、也**不**应统计邻居隧道的 connector（否则恒红，见第 7.1 节） |
| 文档 | 第 7.1 节「隧道 connector 门禁」 |

⛔ 判据**不**依赖「命令行缺 `--config`」「PPID == 1」「metrics 端口」—— 三者实测均为巧合，详见第 7.1 节。

⛔ **共享隧道的教训**：「同一隧道被多个域名共用」使故障定位极难 ——
一个项目无法区分「自己代码的问题」与「共享隧道的问题」。
共享隧道只能做**故障域共享**，不能做**故障域隔离**。

### 9.3 自查方法（线上测试版）

```bash
# ① quota 缺陷是否已修复
docker --context orbstack logs autograph-test-backend | grep 'quota 缓存'
# 期望：quota 缓存启动重建完成（回填 N 个 key）
# 若仍为「回退空缓存」⇒ quota 缺陷未修复

# ② 历史错误签名是否复发（应为 0）
docker --context orbstack logs autograph-test-backend \
  | grep -cE 'List argument must consist only|ForeignKeyViolation|missing 1 required positional'
```

**注意**：修复代码合入 `develop` 后**必须重建镜像并重启容器**，
否则线上跑的还是旧代码（本节列的缺陷依然存在）。

### 为什么不能用 `--edge-ip-band` 强制就近边缘

本机 cloudflared **2025.10.1** 的 `tunnel run --help` 中**没有** `--edge-ip-band` /
`--edge-ip-version` / `--region` 选项（该能力为旧版或内部功能）。
连接器连到哪些边缘 POP 由 **Cloudflare 侧按 zone 决定**，客户端无法干预。

⇒ 想改善延迟只能换部署位置（境内 / 港日边缘），不能靠调本机参数。
