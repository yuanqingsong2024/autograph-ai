# docker-env-source 事实报告（SEC-ENVDOC-04）

> **本报告只陈述实测事实与待决策问题，不含实施方案。**
> 按编排方 2026-11-09 12:11 的指令，本卡**零代码改动**（未提交、未 push、未新建任何 `.example` 文件）。

---

## 0. 取数时序与基准（可复核）

| 项 | 值 |
|---|---|
| 取数时刻 | 2026-11-09 12:13–12:16 CST |
| 仓库路径 | `/Volumes/software/new-code/autograph.ai` |
| `git rev-parse HEAD` | `066a990ac07d9b2418aba91557e48a560c6144c9` |
| `git rev-parse develop` | `066a990ac07d9b2418aba91557e48a560c6144c9`（与 HEAD 一致） |
| `git log --oneline -1 develop` | `066a990a merge: SEC-ENVSRC-02 生产配置向导模板来源改指 .example + 修复密钥替换静默失效` |
| 当前分支 | `fix/sec-envdoc-04-20261109`（= develop，无领先提交） |
| `git rev-list --count develop..fix/sec-envdoc-04-20261109` | `0` |

**HEAD 与 develop 一致，且取数期间未跨越任何 merge**（develop 在本卡全程停在 `066a990a`）。

---

## 1. 本卡前提的实测复核：`.env.docker` 确实不存在

| 命令 | 结果 |
|---|---|
| `git ls-files \| grep -iE '\.env'` | `.env.example`、`backend/.env.example`、`backend/.env.production.example`、`frontend/.env.example`、`frontend/.env.production` —— **无任何 `*.docker*`** |
| `git ls-files .env.docker` | 空输出（未入库） |
| `test -e .env.docker` | 不存在（`ls` → No such file or directory） |
| `git check-ignore -v .env.docker docker/.env.docker backend/.env.docker` | **无输出（rc=1）** ⇒ 未被任何 ignore 规则命中 |
| `git status --porcelain -uall \| grep -iE 'env\.docker\|docker'` | 空输出 ⇒ 工作区也没有残留未跟踪文件 |

⇒ 卡面所述「`.env.docker` 存在但未入库且被 ignore」的假设**不成立**：它是**既不在库、也不在工作区、也不被 ignore** 的纯虚构路径。

---

## 2. 仓库里实际入库的 env / Docker 相关文件（`git ls-files` 实测）

**入库的 env 文件（全部 5 个）：**
```
.env.example
backend/.env.example
backend/.env.production.example
frontend/.env.example
frontend/.env.production
```
⇒ **不存在** `.env.docker.example` / `docker/.env.docker.example` / `backend/.env.docker.example` 或任何 Docker 专用 env 模板。

**入库的 compose / docker 相关文件（全部 3 个）：**
```
docker-compose.yml              (84 行)
docker-compose.minio.yml
docker-compose.enterprise.md
```

---

## 3. 真实 `docker-compose.yml` 编排了什么 vs 文档描述了什么

### 3.1 真实 compose（`docker-compose.yml`，入库）

服务清单（`grep -nE '^  [a-z-]+:'`）：
```
13:  redis:
33:  minio:
55:  minio-init:
```
⇒ **只编排 Redis + MinIO(+minio-init)**，**没有** `backend` / `frontend` / `nginx` / `db(postgres)` 任何服务。
（`docker-compose.minio.yml` 同样只有 `minio` + `minio-init`。）

compose 实际消费的 env 变量（`grep -oE '\$\{[A-Z_]+[^}]*\}'` 去重）：
```
${REDIS_PORT:-8479}
${MINIO_ROOT_USER:?...}
${MINIO_ROOT_PASSWORD:?...}
${MINIO_BUCKET:?...}
```
⇒ 真实 compose 需要的是 `MINIO_*` / `REDIS_PORT`，**与文档 `.env.docker` 示例里的 `DB_PASSWORD / SECRET_KEY / CORS_ORIGINS / REDIS_PASSWORD / OPENAI_API_KEY / ANTHROPIC_API_KEY / APP_VERSION` 几乎零交集**。

`docker-compose.yml` 中**无 `profiles:` 段**；但 `docker-compose.enterprise.md:38` 却写着
`docker-compose --profile with-db --profile with-redis up -d`、`:63` 写着 `--profile with-nginx`
⇒ 该 enterprise 文档所依赖的 profiles 在入库的 compose 中**同样不存在**。

### 3.2 文档（`docs/deployment/docker-deployment.md`，980 行，最后一次改动 `84ece249 增加项目文档`）描述了什么

- 第 7–29 行「Docker 架构」图：Nginx + Frontend + Backend + PostgreSQL + Redis 五件套。
- 第 114–131 行「项目结构」：列出 `docker/{backend,frontend,nginx}/Dockerfile`、`docker-compose.dev.yml`、`docker-compose.prod.yml`、`.dockerignore`、`.env.docker`。
- 第 267–466 行：给出 `docker-compose.dev.yml` / `docker-compose.prod.yml` 两份**完整可复制**的 compose 文本（内含 `db` postgres、`nginx`、`backend`、`frontend`）。
- 第 472–503 行：给出「简化配置 docker-compose.yml」（backend + frontend），**与仓库真实 `docker-compose.yml` 冲突**（同名不同内容）。
- 第 771–780 行：健康检查示例写在 `docker-compose.yml` 中，但 `services.backend` 在真实 compose 里不存在。
- 第 923–961 行：给出 `.github/workflows/docker-build.yml` 示例。

---

## 4. 文档引用文件的**存在性实测汇总**（`git ls-files --error-unmatch` / `test -e`）

| 文档引用路径 | 文档行号 | 仓库状态 |
|---|---|---|
| `.env.docker` | 130、507、612 | **ABSENT**（不在库 / 不在工作区 / 未被 ignore） |
| `docker-compose.dev.yml` | 127、271、582、585、588、593、596、601、604 | **ABSENT**（`grep -c` = 9 处） |
| `docker-compose.prod.yml` | 128、369、616、619、622、625、634、637、646 | **ABSENT**（`grep -c` = 9 处） |
| `docker-compose.yml` | 126、472、771 | TRACKED —— 但**内容与文档描述不一致**（真实只有 Redis+MinIO） |
| `docker/backend/Dockerfile` | 118、137、280、397、480、951 | **ABSENT** |
| `docker/frontend/Dockerfile` | 120、178、304、494、961 | **ABSENT** |
| `docker/nginx/Dockerfile` | 123、378 | **ABSENT** |
| `docker/nginx/nginx.conf` | 125、204、219、384 | **ABSENT**（`grep -c` = 4 处） |
| `.dockerignore` | 129、530 | **ABSENT** |
| `.github/workflows/docker-build.yml` | 923 | **ABSENT**（`.github/workflows/` 实际入库：`ci.yml`、`deploy-crawler.yml`、`performance-monitoring.yml`） |
| `frontend/.env` | 555（`.dockerignore` 内容里的 `frontend/.env*`） | **ABSENT**（入库的是 `frontend/.env.production`） |
| `docker/` 目录整体 | 118–125 | **目录本身不存在**（`ls: docker: No such file or directory`） |
| `backend/.env.production.example` | —— | **TRACKED**（唯一入库的生产 env 模板，含 `placeholder_*` / `your_production_*_here` 占位符） |

### 4.1 同一文件内同类残留的**当前值**（`grep -c`，取数于 2026-11-09 12:14，HEAD=`066a990a`）

```
grep -c 'env\.docker'            docs/deployment/docker-deployment.md  → 3   (行 130, 507, 612)
grep -c 'docker-compose\.dev\.yml'                                  → 9
grep -c 'docker-compose\.prod\.yml'                                 → 9
grep -c 'nginx\.conf'                                               → 4
grep -c 'docker-build\.yml'                                         → 1
grep -c '8888'                                                       → 11
```
⚠️ 卡面只提到第 612 行 1 处 `.env.docker`；**实测同文件内 `.env.docker` 共 3 处**（130、507、612）。

### 4.2 全仓 `env.docker` 命中（排除 `workspace/`）

```
docs/deployment/docker-deployment.md:130
docs/deployment/docker-deployment.md:507
docs/deployment/docker-deployment.md:612
```
（`workspace/t_b824ccd0/env-doc-residual-fix-修复报告.md` 中的 4 处命中为历史留痕，**不在改动面**，本卡未触碰。）

---

## 5. 真实生产形态 vs 文档形态

| 维度 | 仓库现状（实测） | 文档声称 |
|---|---|---|
| 后端部署 | **Railway**：`railway.json`（NIXPACKS builder、`releaseCommand: bash backend/scripts/railway_release.sh`）+ `backend/scripts/railway_release.sh` | Docker Compose `backend` 服务 + `docker/backend/Dockerfile` |
| 前端部署 | **Vercel**：`frontend/vercel.json`、`frontend/.vercelignore` | Docker Compose `frontend` 服务 + `docker/frontend/Dockerfile` + nginx 静态托管 |
| 本地开发 | `./start.sh backend` / `./start.sh frontend`（`BACKEND_PORT=8488`、`FRONTEND_PORT=8455`、宿主 PostgreSQL 5433） | `docker compose -f docker-compose.dev.yml up -d`（容器内 `8888`） |
| Docker 的真实用途 | 只跑**基础设施**：Redis（配额引擎）+ MinIO（对象存储）；`.env.example` 注释亦写明「可用 `docker compose up -d redis`」 | 整套应用编排（含 Postgres/Backend/Frontend/Nginx） |

### 5.1 附带的端口/配置不一致（同一份文档内）
- 文档全篇用容器内后端端口 **8888**（11 处）；`backend/core/settings.py:41` 默认 `port: int = 8888`，但 `start.sh:29` 为 `BACKEND_PORT=8488` ⇒ 文档与本仓库实际启动端口口径不一。
- 文档 compose 内写 `DATABASE_URL=postgresql://autograph_user:***@db:5432/autograph`；真实 compose **没有 db 服务**。

---

## 6. 上一 attempt 的残留状态（供复核，已自行清理）

- 本分支 reflog：`066a990a@{0}: reset: moving to HEAD~1` ⇒ 前一 attempt 的提交 **`bd16c7ad "probe: env.docker.example audit gate test"`（12:10:52）已被 reset 掉**。
- 该提交曾新增 2 个文件：`.env.docker.example`、`docker/.env.docker.example`（各 3 行）。
- **当前状态已核实为干净**：
  - `git rev-list --count develop..fix/sec-envdoc-04-20261109` → `0`
  - `git diff develop..fix/sec-envdoc-04-20261109 --stat` → 空
  - `git ls-files | grep -iE 'env\.docker'` → 无
  - `ls .env.docker.example docker` → 均 No such file
  - `git status --porcelain | grep -iE 'env\.docker|docker'` → 无
- **未 push**：`git ls-remote origin | grep bd16c7ad` 无命中；origin 的 `refs/heads/develop` = `066a990a`（与本地一致）。
  （远端 `github` 在本机不可达 —— `Failed to connect to github.com port 443` —— 但 `origin`(gitee) 可达且无该 SHA；`bd16c7ad` 也未被任何本地分支/标签包含。）
- ⇒ **无遗留需回退的推送产物**；`bd16c7ad` 仅作为本地 dangling object 存在，不影响任何分支。

---

## 7. 待决策问题清单（**不含方案**）

> 编排方需 PM/架构裁定；下列均为需要人拍板的问题，本报告不预设答案。

1. **`docs/deployment/docker-deployment.md` 的去留**：整份文档描述的是「backend/frontend 也在 Docker 里」的一套部署形态，而仓库**没有**对应资产（Dockerfile / dev / prod compose / nginx conf / CI workflow 全缺），生产形态是 Railway + Vercel。
   - 选项空间至少包括：整体标注为「历史/参考方案，当前仓库未维护」、重写为「基础设施 Docker（Redis+MinIO）+ 应用 Railway/Vercel」、或直接废弃。
   - ⚠️ 这属于产品/文档口径决策，超出后端「改一行路径」的范围。

2. **若保留文档，应以哪一套 compose 为准**：入库的 `docker-compose.yml`（Redis+MinIO）与文档 472–503 行给出的「简化配置 docker-compose.yml」（backend+frontend）**同名不同内容**。
   - 改文档还是改 compose？改 compose 会动到本地开发/配额引擎口径（`REDIS_ENABLE`、8479 端口），影响面超出本卡。

3. **`.env.docker` 这一步怎么处理**：
   - 若文档整体改写 → 该步骤自然消失；
   - 若保留 Docker 化 backend/frontend 形态 → 需要一份**入库的去敏模板**（`.env.docker.example`）+ 明确的 `cp` 指令；
   - 若判为「需用户自备」→ 需文档明说原因（当前仓库不存在该形态）。
   - ⚠️ 注意：在决策前凭空新增 `.env.docker.example` 会为**不存在的部署形态**再制造一个模板（编排方 12:11 已明确否决本卡自行新增）。

4. **是否要同步清理 `docker-compose.enterprise.md`**：它引用了入库 compose 里**并不存在**的 `profiles: with-db / with-redis / with-nginx`，属于同类缺陷（另一文件、未被本卡点名）。

5. **`.dockerignore` / `.github/workflows/docker-build.yml` 等同类缺失**是否一并纳入同一批处理。

6. **端口口径**：文档统一用 8888，而 `start.sh` 用 8488（`settings.py` 默认仍是 8888）—— 以哪个为对外文档口径。

7. **是否需要向前端/部署侧确认**：前端是否确实走 Vercel（`frontend/vercel.json` 在库，但无对应 CI 文档佐证），以及 Railway 是否为唯一生产后端。

---

## 8. 本卡**未做**的事（合规声明）

- ❌ 未修改 `docs/deployment/docker-deployment.md`（**零改动**，等待 PM 决策口径）
- ❌ 未新增 `.env.docker.example` / `docker/.env.docker.example` 或任何文件
- ❌ 未 commit / 未 push（`rev-list develop..HEAD = 0`，远端无该 SHA）
- ❌ 未修改 `backend/.env.production`、未回退 `.gitignore` 规则、未触碰 `frontend/.env.production`
- ❌ 未修改 `workspace/` 下任何**已有**文件（本文件为新建的本卡产出目录）
- ❌ 未改动 `docker-compose.yml` / `docker-compose.minio.yml` / `docker-compose.enterprise.md`
