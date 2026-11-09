# 决策文档 · `docs/deployment/docker-deployment.md` 整份描述了不存在的部署形态

- **卡片**：`t_4dddd612`（PM 决策）
- **仓库**：`/Volumes/software/new-code/autograph.ai`
- **取数基线**：`HEAD=066a990a`（分支 `fix/sec-envdoc-04-20261109`），快照时刻 = 本次实跑时刻（编排方 12:08-12:12 复测结论已由本卡逐条独立复核）
- **裁决人**：诗韵（PM）
- **执行方**：文档实施单由编排方按本文 §6 拆分派发（PM 不直接给开发派单，见本文 §8）

---

## 1. 结论摘要（一句话）

**选 (a)：保留文件路径 `docs/deployment/docker-deployment.md`，把它从「生产 Docker 部署指南」重写为「本地依赖服务（Redis + MinIO）Docker 部署指南」**；
(b) 生产 Docker 部署形态 = **新功能**，单独排期，不并入本次修复；(c) 废弃/归档 = **否决**（会打断两个入库引用者 + 丢失仓库唯一的 Docker 入口文档）。
**优先级 P2，不阻塞当前 release 发布**（生产走 Railway，链路不读本文件）。

---

## 2. 事实基线（本卡实跑复核，非转述）

全部命令在 `/Volumes/software/new-code/autograph.ai` 实跑，输出为准。

### 2.1 文档引用的文件在仓库中零匹配

```
$ for f in docker-compose.dev.yml docker-compose.prod.yml docker/nginx/nginx.conf \
           .github/workflows/docker-build.yml .env.docker frontend/.env nginx.conf \
           backend/Dockerfile frontend/Dockerfile Dockerfile; do
    git ls-files --error-unmatch "$f" >/dev/null 2>&1 && echo "TRACKED $f" || echo "MISSING $f"; done
MISSING docker-compose.dev.yml
MISSING docker-compose.prod.yml
MISSING docker/nginx/nginx.conf
MISSING .github/workflows/docker-build.yml
MISSING .env.docker
MISSING frontend/.env
MISSING nginx.conf
MISSING backend/Dockerfile
MISSING frontend/Dockerfile
MISSING Dockerfile
```

补充（比编排方清单更严重的一点）：**仓库里连一个 Dockerfile 都没有**（`git ls-files | grep -i dockerfile` 零命中），
所以该文档第 133-215 行「Dockerfile 配置 / 后端 Dockerfile / 前端 Dockerfile」整节描述的是**从未入库过**的文件。

### 2.2 文档正文里的命令直接失败（实跑）

```
$ docker compose -f docker-compose.dev.yml config   → rc=1  (no such file or directory)
$ docker compose -f docker-compose.prod.yml config  → rc=1  (no such file or directory)
```

即：文档第 577-647 行「使用指南（开发环境 / 生产环境）」的全部命令 **100% 不可执行**。

### 2.3 仓库真实存在的 Docker 形态

```
$ MINIO_ROOT_USER=x MINIO_ROOT_PASSWORD=y MINIO_BUCKET=z docker compose -f docker-compose.yml config --services
minio
minio-init
redis

$ MINIO_ROOT_USER=x MINIO_ROOT_PASSWORD=y MINIO_BUCKET=z docker compose -f docker-compose.yml config --profiles | wc -l
0        # 无任何 profile
```

- `docker-compose.yml`（84 行）= **Redis（配额引擎）+ MinIO（对象存储）+ minio-init**，`autograph-network` 网络；
  Redis 宿主端口 `${REDIS_PORT:-8479}`，MinIO API `8400`、控制台 `8401`。
- `docker-compose.minio.yml`（50 行）= MinIO 单栈（端口 `9000:9000`）。
- `docker-compose.enterprise.md`（64 行）= 纯说明文档，**没有对应的 `docker-compose.enterprise.yml`**（实跑 `ls` 不存在）。
- 三个 compose 文件**都没有** `nginx` / `backend` / `frontend` / `postgres` / `rsshub` 服务
  （`grep -c 'rsshub:' docker-compose.yml` → `0`）。

### 2.4 生产形态

- 生产 = **Vercel（前端）+ Railway（后端 + PostgreSQL）**：`docs/DEPLOYMENT.md:3`、`:20-39` 架构图；
  仓库根 `railway.json` + `Procfile` + `backend/scripts/railway_release.sh`。
- `docker-compose.yml` 在仓库里的真实角色 = **本地依赖服务**（Redis 配额引擎 + MinIO 对象存储）。
- 与文档同目录的 `docs/使用说明.md:353-357` 已按真实现状写过一遍：
  「`docker-compose.yml` 仅包含 MinIO 对象存储（可选），**不含 Browserless / RSSHub / PostgreSQL / Redis**」。

### 2.5 env 模板与 compose 变量契约的匹配情况（决定 §5 口径）

`docker-compose.yml` 对 3 个变量是 **fail-closed 插值**（缺一即报错，实跑确认）：

```
$ docker compose -f docker-compose.yml config        # 不给变量
error while interpolating services.minio-init.environment.MINIO_BUCKET: required variable MINIO_BUCKET is missing a value
error while interpolating ... MINIO_ROOT_PASSWORD: required variable MINIO_ROOT_PASSWORD is missing a value
error while interpolating ... MINIO_ROOT_USER: required variable MINIO_ROOT_USER is missing a value
```

对照三个候选模板：

| 模板 | MINIO_ROOT_USER / MINIO_ROOT_PASSWORD / MINIO_BUCKET | REDIS_PORT | 与 compose 契约是否自洽 |
|---|---|---|---|
| `.env.example`（仓库根） | ✅ 三者齐全（第 79/80/81 行） | `8479`（第 26 行，与 compose 默认值一致） | ✅ **唯一自洽** |
| `backend/.env.example` | ❌ 无 `MINIO_ROOT_*`（`grep -c` = 0） | `6379`（与 compose 默认 8479 不一致） | ❌ 会 fail-closed |
| `backend/.env.production.example` | ❌ 无 `MINIO_ROOT_*`（`grep -c` = 0） | `6379` | ❌ 会 fail-closed |

`backend/core/settings.py:284` 的 `env_file = ".env"` + 仓库根 `.env` 被 `docker compose` 自动读取 ⇒
**根 `.env.example` → 复制为根 `.env` → compose 变量与后端变量同源**，这是唯一闭环路径。

---

## 3. 三个选项的比较与裁决

| 维度 | (a) 重写为本地依赖服务指南 | (b) 生产 Docker 部署指南（需新建真实文件） | (c) 废弃/归档 |
|---|---|---|---|
| 与仓库现状一致 | ✅ 100%（Redis+MinIO 就是全部 Docker 事实） | ⚠️ 需从零建 `docker-compose.prod.yml` + 4 份 Dockerfile + nginx conf + docker-build workflow | ✅ |
| 工程量 | 小（1 份文档重写 + 2 行引用者调整） | **大（属新功能，需架构/运维设计与实测）** | 小 |
| 是否需要新建生产级文件 | 否 | 是 | 否 |
| 外部链接连续性 | ✅ 路径不变，2 个入库引用者 + 外部书签不断 | ✅ | ❌ 引用者要改指，且外部书签全断 |
| 文档信息价值 | 高（本地开发真会用 Redis/MinIO） | 高但短期不可交付 | 负（丢唯一的 Docker 入口文档） |
| 风险 | 低 | 高（自建生产形态与已验证的 Railway 链路并行，双轨易漂移） | 中（易被后人"再写一份"复活同一问题） |

### 裁决

**采用 (a)。**

理由：

1. **(a) 是唯一"文档与代码同源"的选择**——文档描述的每一个文件（`docker-compose.yml`、`docker-compose.minio.yml`、根 `.env.example`）都是仓库里真实存在的、可实跑验证的；反过来 (b) 会让文档重新领先于代码，正是本次缺陷的成因。
2. **(b) 是新功能，不是文档修复**。生产链路已由 `railway.json` + `backend/scripts/railway_release.sh` 覆盖并经验证（编排方实测守卫 RC=1 fail-closed）；再造一套 Docker 生产形态 = 双轨并行，后续必然漂移。**本单明确标注 (b) 为新功能、单独排期、不并入本次修复**（详见 §7）。
3. **(c) 否决**：删掉它之后，仓库里关于"本地依赖服务怎么起"就只剩 `docs/使用说明.md` 的 4 行和 `docker-compose.enterprise.md` 一份同样失真的文档；同时 2 个入库引用者要改指、外链全断。**处置失真文档的正确方式是让它说真话，不是让它消失**（否则下一轮会有人重新写一份 981 行的假文档）。
4. 生产部署形态的正确归属已经是 `docs/DEPLOYMENT.md`（Railway + Vercel），无需在 Docker 文档里重复。

---

## 4. 重写规格（实施单的验收依据）

### 4.1 定位与标题

- 新标题建议：**《本地依赖服务部署（Redis + MinIO）》**，首段一句话声明适用边界：
  「本文档只覆盖**本地/自托管依赖服务**（Redis 配额引擎 + MinIO 对象存储）的 Docker 编排。
  **生产环境的应用服务（前端 / 后端 / 数据库）不在 Docker 中**，生产走 Railway + Vercel，见 `docs/DEPLOYMENT.md`。」
- 文件路径**保持不变**（`docs/deployment/docker-deployment.md`）。

### 4.2 必须保留的真实内容（可实跑验证）

1. `docker compose up -d` 起 Redis + MinIO + minio-init；服务名/端口以 `docker-compose.yml` 为准
   （Redis `${REDIS_PORT:-8479}`、MinIO API `8400`、控制台 `8401`；`docker-compose.minio.yml` 为 `9000/9001` 单栈）。
2. **必须写明 3 个必填变量**：`MINIO_ROOT_USER` / `MINIO_ROOT_PASSWORD` / `MINIO_BUCKET`
   （compose 是 fail-closed 插值，缺任一 → 启动即报错）。给出来源：仓库根 `.env.example`。
3. 后端侧联调口径：`REDIS_ENABLE` 开关语义（`false` = 进程内内存回退，非多实例安全）、`MINIO_ENABLED` 开关、
   `MINIO_ENDPOINT` 与 compose 端口的对应关系（compose 是 `8400`，`backend/.env.example` 是 `localhost:8400` ✅ 自洽）。
4. 常见故障：变量缺失导致插值报错、端口占用、bucket 未初始化（minio-init 依赖 minio 健康检查）。
5. 一条明确的**反指引**段：「不要用本文档部署生产应用服务」+ 指向 `docs/DEPLOYMENT.md`。

### 4.3 必须删除的内容

- 「Docker 架构」ASCII 图（第 7-29 行，Nginx+Frontend+Backend+PostgreSQL+Redis 全栈）→ 换成真实的
  「应用（本地直接跑 / Railway）+ Redis + MinIO」图。
- 「项目结构」中 `docker-compose.dev.yml` / `docker-compose.prod.yml` / `.env.docker` / `nginx.conf`（第 114-131 行）。
- 「Dockerfile 配置」全节（后端/前端 Dockerfile，第 133-215 行）——**仓库无任何 Dockerfile**。
- 「Nginx 配置」全节（第 217-265 行）——`docker/nginx/nginx.conf` 不存在。
- 「Docker Compose 配置」的开发/生产/简化三段（第 267-503 行）——两个 compose 文件均不存在；
  只保留真实存在的 `docker-compose.yml` 与 `docker-compose.minio.yml`。
- 「环境变量配置」里指向 `.env.docker` 的写法（第 505-525 行）→ 改为根 `.env.example`（§5）。
- 「.dockerignore 配置」全节（第 527-573 行）——仓库无 `.dockerignore`。
- 「数据管理」中的 PostgreSQL 备份/恢复（第 704-737 行）——生产库是 Railway 托管 PostgreSQL，本地是 SQLite。
- 「CI/CD 集成」中的 `.github/workflows/docker-build.yml` 示例（第 919-966 行）——该 workflow 不存在；
  仓库真实 workflow 只有 `ci.yml` / `deploy-crawler.yml` / `performance-monitoring.yml`。
- 「系统要求 / 安装 Docker」全节（第 30-112 行）可保留精简版（Docker Desktop 安装是通用知识），但**不得**声称是本项目必要步骤。

### 4.4 重写后的长度预期

981 行 → **120-200 行**。保留 981 行体量本身就是"这份文档在描述另一个系统"的信号。

---

## 5. env 模板口径（对应编排方问题 2）

**结论：统一改指仓库根 `.env.example`。**

- 依据：§2.5 实测——只有根 `.env.example` 含 compose 的 3 个 fail-closed 变量，且 `REDIS_PORT=8479` 与 compose 默认值一致；
  `backend/.env.example` 与 `backend/.env.production.example` 都**缺** `MINIO_ROOT_*`（照抄会直接启动失败），
  且 `REDIS_PORT=6379` 与 compose 的 8479 不一致。
- 复制命令统一为：`cp .env.example .env`（与 `docs/使用说明.md:132` 现有口径一致）。
- **⛔ 本单不改任何 env 文件**（`backend/.env.production` 已解除跟踪、`frontend/.env.production` 为入库 Vite 配置，均不碰）。
- 顺带在实施单里记一条**次要文档缺陷**（不在本卡边界内，另派小卡）：根 `.env.example` 里 `MINIO_BUCKET` 出现两次
  （第 75 行 `autograph-ai`、第 81 行 `autograph`），同文件重复键后者生效（= `autograph`），易让人误读；
  重写 docker 文档时**按 compose 实际生效值 `autograph` 书写**，不要照抄第 75 行。

---

## 6. 两个引用者的具体处置（对应编排方问题 3）

| 引用点 | 现文 | 处置 | 具体目标 |
|---|---|---|---|
| `docs/deployment/electron-packaging.md:885` | `- 学习 [Docker 部署](./docker-deployment.md)` | **路径不变，改链接文字** | 仍指向 `./docker-deployment.md`（重写后即本地依赖服务指南）；文字改为「- 本地依赖服务 Docker 部署（Redis / MinIO）：[Docker 部署](./docker-deployment.md)」；并在其后补一行「- 生产部署（Railway + Vercel）：[部署指南](../DEPLOYMENT.md)」 |
| `docs/deployment/rsshub-deployment.md:501` | `- [Docker 部署指南](./docker-deployment.md)` | **路径不变，改链接文字 + 加事实校正** | 仍指向 `./docker-deployment.md`，文字改为「- 本地依赖服务（Redis / MinIO）Docker 部署：[Docker 部署](./docker-deployment.md)」；并**必须**追加一句事实校正：「RSSHub 当前**不在** `docker-compose.yml` 中（本地 Compose 不再启动 RSSHub，见 `docs/使用说明.md`）」 |

补充说明：因 (a) 保留原路径，**两个引用者不发生"改指"**（链接目标继续有效），只是链接文字从"整站 Docker 部署"纠正为
"本地依赖服务部署"。若编排方出于语义洁癖仍希望把两个引用者彻底解耦到别的文档，可用的真实目标为：
`docs/使用说明.md`（第 353-357 行「Docker（精简版）」节）与 `docs/DEPLOYMENT.md`（生产架构）——
但本卡**不推荐**（会让"本地依赖服务怎么起"在两个引用点失去落点）。

---

## 7. (b) 生产 Docker 部署 = 新功能（明确单独排期，不并入本次修复）

若未来确有"客户现场无法用 Railway，必须整套 Docker 化交付"的诉求，则它是一个**新功能**，至少包含：

- `docker-compose.prod.yml`（backend / frontend / nginx / postgres / redis 五服务）
- `backend/Dockerfile`、`frontend/Dockerfile`（前端需 nginx 静态托管）
- `docker/nginx/nginx.conf`
- `.github/workflows/docker-build.yml`（镜像构建 + 推送）
- 与 `railway.json` 的**双轨共存策略**（谁是权威生产链路？切换/回滚方案？）

本卡**不**创建上述任何文件（本卡边界明确禁止），仅登记为**新功能 backlog 项**，由编排方决定是否立项、何时立项。
在它立项之前，生产形态的**唯一权威文档 = `docs/DEPLOYMENT.md`（Railway + Vercel）**。

---

## 8. 实施任务拆分建议（交编排方派发；PM 不直接给开发派单）

> 角色边界依据：本卡边界写明「本卡只出决策」，且 PM 规范要求开发落地由编排方拆单派发、技术裁决归架构师。
> 以下 2 张单已写到可直接粘贴执行的粒度，**由编排方建卡并指派 `backend`（仓库内文档 + 可实跑验证）**。
> 若编排方要求 PM 直接建卡，PM 建卡时按下列标题/正文原文填入。

### 实施单 1 · DOC-DOCKER-01（主单，P2，不阻塞 release）

- **标题**：重写 `docs/deployment/docker-deployment.md` 为本地依赖服务（Redis + MinIO）部署指南
- **建议 assignee**：`backend`（文档在 `docs/`，且需要跑 `docker compose config` 实跑验证）
- **前置**：无（不依赖其他卡）
- **正文（可直接粘贴）**：
  ```
  ## 目标
  把 docs/deployment/docker-deployment.md（981 行）从「生产 Docker 部署指南」重写为
  「本地依赖服务（Redis + MinIO）Docker 部署指南」，路径不变。
  决策依据见 workspace/t_4dddd612/docker-deployment-doc-决策.md（§4 重写规格 / §5 env 口径）。

  ## 范围（依据决策文档 §4.3 必须删除清单）
  - 删：Docker 架构图(7-29) / 项目结构里的 dev·prod compose 与 .env.docker(114-131) /
        Dockerfile 配置(133-215) / Nginx 配置(217-265) / dev·prod·简化 compose(267-503) /
        .dockerignore(527-573) / PostgreSQL 备份恢复(704-737) / CI-CD docker-build(919-966)
  - 改：环境变量段(505-525) 的 `.env.docker` → 仓库根 `.env.example`
  - 保留并精简：Docker 安装(30-112) / 常用命令 / 故障排查 / 安全加固
  - 新增：真实架构图（应用本地直连或 Railway + Redis + MinIO）/ 3 个必填变量说明 /
          「生产应用服务不在 Docker 中」反指引段 + 指向 docs/DEPLOYMENT.md

  ## 验收标准
  - AC-D1 文档中不再出现以下字符串（逐个 grep 零命中）：
        docker-compose.dev.yml / docker-compose.prod.yml / .env.docker / docker/nginx/nginx.conf
        / .github/workflows/docker-build.yml / backend/Dockerfile / frontend/Dockerfile
  - AC-D2 文中所有相对链接指向的文件均 `git ls-files` 命中（逐条实测）
  - AC-D3 文中出现的所有命令逐条实跑：
        `cp .env.example .env` 后 `docker compose -f docker-compose.yml config --services`
        输出 minio / minio-init / redis；`config --profiles` 为空（文档不得声称有 profile）
  - AC-D4 文档说明 MINIO_ROOT_USER / MINIO_ROOT_PASSWORD / MINIO_BUCKET 三者缺一即启动失败，
        且值来源为仓库根 .env.example
  - AC-D5 文档内不含任何真实凭据（不得出现真实密码/密钥/token）
  - AC-D6 文档行数 ≤ 200（对照：现状 981 行）

  ## 边界
  - ⛔ 不新建 docker-compose.prod.yml / Dockerfile / nginx conf / workflow（本单只改文档）
  - ⛔ 不改 backend/.env.production / frontend/.env.production / .gitignore / railway.json
  - ⛔ 不改 docs/DEPLOYMENT.md、docs/使用说明.md（由实施单 2 处理）
  ```

### 实施单 2 · DOC-DOCKER-02（引用者 + 邻近失真文档，小单，可与 1 并行）

- **标题**：修正 2 个引用者文案，并清理邻近 Docker 失真文档
- **建议 assignee**：`backend`
- **正文（可直接粘贴）**：
  ```
  ## 目标
  1) docs/deployment/electron-packaging.md:885 → 链接文字改为
     「本地依赖服务 Docker 部署（Redis / MinIO）：[Docker 部署](./docker-deployment.md)」，
     并补一行生产部署链接 ../DEPLOYMENT.md
  2) docs/deployment/rsshub-deployment.md:501 → 链接文字改为
     「本地依赖服务（Redis / MinIO）Docker 部署：[Docker 部署](./docker-deployment.md)」，
     并追加事实校正句「RSSHub 当前不在 docker-compose.yml 中（见 docs/使用说明.md）」
  3) docs/使用说明.md:353-357 → 现文写「不含 ... Redis」与实际不符（compose 已含 Redis，
     见 4108c37c AG-GAP-010），改为「包含 Redis（配额引擎）+ MinIO（对象存储），不含 backend/frontend/nginx/postgres/rsshub」

  ## 验收标准
  - AC-R1 三处改动落地，git diff 可见
  - AC-R2 docs/使用说明.md 中不再出现「不含 ... Redis」的错误表述，
        且新表述与 `docker compose config --services` 实跑输出一致（minio/minio-init/redis）
  - AC-R3 所有新增相对链接经 `git ls-files --error-unmatch` 逐条验证存在
  ```

### 建议**另派**（不在本卡范围，本卡仅登记 findings）

| 编号 | 现象（已实跑） | 建议 |
|---|---|---|
| DOC-X1 | `docker-compose.enterprise.md` 教用户 `--profile with-db/with-redis/with-nginx` 启动，但 `docker-compose.yml` 无任何 profile（`config --profiles` = 0 行）、无 `docker-compose.enterprise.yml`（`ls` 不存在） | 单独小卡：要么补 enterprise compose（= 新功能）、要么改写 enterprise 文档指向真实形态 |
| DOC-X2 | `docs/deployment/rsshub-deployment.md` 正文教 `docker-compose up -d rsshub`，但 compose 无 rsshub 服务（`grep -c 'rsshub:' docker-compose.yml` = 0），且 `docs/使用说明.md:197,203` 已声明本地不再启动 RSSHub | 单独卡：RSSHub 部署文档形态整体重写（超本卡边界） |
| DOC-X3 | `backend/START_COMMANDS.md:250-253`、`frontend/START_COMMANDS.md:323-326` 教 `docker-compose up --build`（含 `build: ../backend` 片段），但仓库无任何 Dockerfile | 单独小卡：删掉 Docker 启动段或改为真实命令 |
| DOC-X4 | `docs/deployment/MINIO_DOCUMENTATION_INDEX.md:19,34,49` 指向 3 个不存在的文件（`minio-startup-guide.md` / `minio-configuration-guide.md` / `minio-troubleshooting-guide.md`，实跑确认 MISSING） | 单独小卡：修索引指向真实存在的 `minio-production-deployment.md` 等 |

---

## 9. 优先级与是否阻塞发布（对应编排方问题 4）

**P2 · 不阻塞当前 release 发布。** 与编排方判断一致，理由：

1. **生产链路不读这份文档**：生产 = Railway（`railway.json` + `backend/scripts/railway_release.sh`）+ Vercel，
   部署入口是 `docs/DEPLOYMENT.md`；本次 release 的发布脚本与守卫均不解析 `docs/deployment/docker-deployment.md`。
2. **危害是"误导本地/自托管使用者"，不是"打断线上服务"**：按本文操作的人会在第一步 `docker compose -f docker-compose.dev.yml` 就失败，
   不会造成数据损坏或生产事故；最坏情况是浪费对方时间 + 信任损耗。
3. **不上 P0/P1 的理由**：无安全影响（不含凭据、无鉴权绕过）、无线上影响面、且已有正确文档（`docs/DEPLOYMENT.md` / `docs/使用说明.md`）兜底。
4. **不上 P3 的理由**：它会让任何按文档操作 Docker 部署的人直接失败，属于"文档承诺 vs 交付物"不一致，
   与前序 SEC-ENVDOC 系列同族（`docs/deployment/docker-deployment.md:612` 的 `cp .env.docker .env` 即同一缺陷的另一处表现），
   应在同一批次内收口，而不是长期挂账。

**建议节奏**：与本卡的 SEC-ENVDOC 同批（一个 release 周期内完成），但**不得**因此推迟或改动 release 门禁。

---

## 10. 本卡的边界遵守声明

- ✅ 未修改 `docs/deployment/docker-deployment.md`（本卡只出决策）。
- ✅ 未新建 `docker-compose.prod.yml` / `.env.docker.example` / `docker/nginx/nginx.conf` / 任何 Dockerfile / workflow。
- ✅ 未修改 `backend/.env.production`（已解除跟踪）、未回退 `.gitignore`、未修改 `frontend/.env.production`。
- ✅ 未触碰 `railway.json` / `backend/scripts/railway_release.sh`。
- ✅ 决策文档不含任何真实凭据；文中出现的 `.env` 相关值均来自**入库的 `.example` 模板**或已 `[REDACTED]` 处理。
- ✅ 所有路径与文件名均取自 `git ls-files` / 实跑输出，未凭记忆书写。

---

## 11. 决策记录

- **决策 1（本次）**：`docs/deployment/docker-deployment.md` = 保留路径 + 重写为「本地依赖服务（Redis + MinIO）Docker 部署指南」；
  (b) 生产 Docker 部署 = 新功能单独排期；(c) 废弃/归档 = 否决。
- **决策 2**：env 模板统一改指**仓库根 `.env.example`**（唯一与 compose fail-closed 变量契约自洽的模板）。
- **决策 3**：两个引用者**路径不变、只改链接文字**（electron-packaging 补生产部署链接；rsshub 补「RSSHub 不在 compose」事实校正）。
- **决策 4**：优先级 P2，**不阻塞 release**；与 SEC-ENVDOC 同批收口。
- **决策 5**：邻近失真文档（enterprise / rsshub / START_COMMANDS / MINIO 索引）登记为 DOC-X1~X4，**另派小卡**，不并入本次重写。
