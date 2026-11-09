# DOC-X 修复报告（DOC-X1 ~ DOC-X4）

- **任务 ID**: `t_bb8351e4`
- **执行人**: @backend
- **基线**: `develop`@`dbde2fcb`（含 DOC-DOCKER-01/02）
- **特性分支**: `fix/doc-x-t_bb8351e4`
- **工作区（worktree）**: `/Volumes/software/new-code/autograph-docx`
- **提交**: `b2e98d01` — `docs(deployment): 收口 DOC-X1~X4 —— 文档改为描述仓库真实形态`
- **未 push**（按任务书要求，推送由编排方统一执行）
- **未在主仓 develop 上提交**（前序 DOC-DOCKER-01 worker 的踩坑点，本次严格规避）

---

## 1. 改动摘要

共修改 **6 个文件**（任务书点名的 4 组 + 1 个同族附带），**零新建文件**：

| 文件 | 对应缺陷 | 改动性质 |
|---|---|---|
| `docker-compose.enterprise.md` | DOC-X1 | 整篇重写（64 → 176 行） |
| `docs/deployment/rsshub-deployment.md` | DOC-X2 | 整篇重写（504 → 336 行） |
| `backend/START_COMMANDS.md` | DOC-X3 | Docker 段替换（Dockerfile + compose 片段 + `up --build` → 依赖服务 + 真实启动命令） |
| `frontend/START_COMMANDS.md` | DOC-X3 | 同上 |
| `docs/deployment/MINIO_DOCUMENTATION_INDEX.md` | DOC-X4 | 整篇重写（314 → 274 行），3 个失效链接 + 其余 33 个失效链接全部改指 |
| `docs/deployment/minio-production-deployment.md` | DOC-X4 同族 | 仅「相关文档」段 3 行：3 个 `minio-*-guide.md` 改指真实文件 |

### DOC-X1 · `docker-compose.enterprise.md`

原文（64 行）教 `docker-compose --profile with-db --profile with-redis up -d` 与
`docker-compose --profile with-nginx up -d`，并把本文当作 `docker-compose.enterprise.yml` 的说明。

**实测事实**（本 worktree 实跑）：

```
$ docker compose --env-file .env.example -f docker-compose.yml config --profiles
(输出为空 —— 0 个 profile)

$ docker compose --env-file .env.example -f docker-compose.yml config --services
minio
minio-init
redis

$ git ls-files | grep -i dockerfile
(零命中)
```

改写后本文为「**企业私有化部署说明**」，如实描述：
- 仓库真实存在的 2 个 compose（`docker-compose.yml` / `docker-compose.minio.yml`）；
- **0 个 profile**（含实测证据与「未知 profile 会被静默忽略」的行为说明）；
- 应用服务（前端 / 后端 / 数据库）**不在 Docker 中**，自托管时应用进程在宿主机直接跑；
- 3 个 fail-closed 必填变量（`MINIO_ROOT_USER` / `MINIO_ROOT_PASSWORD` / `MINIO_BUCKET`）及取值来源；
- 端口表（`redis` 8479 / `minio` 8400+8401）与 `docker-compose.minio.yml` 的 `9000/9001` 差异提示；
- 故障排查表 + 安全加固（**不含** Nginx/TLS 配置文件，因为仓库确实没有）。

⛔ **未新建** `docker-compose.enterprise.yml`，⛔ **未加任何 profile**，⛔ **未新建任何 compose 文件**。

### DOC-X2 · `docs/deployment/rsshub-deployment.md`

原文（504 行）整篇按「仓库自带 RSSHub 服务」描述，含 `docker-compose up -d rsshub`、
`docker-compose.yml` 中的 `rsshub:` 服务段、`autograph-rsshub` 容器名、
`backend/services/collectors/rsshub_adapter.py` 的 `PLATFORM_ROUTES` 修改指引、
`/api/data-collection/status` 返回 `rsshub` 字段等——**这些形态在仓库里全部不存在**。

**实测事实**：

```
$ docker compose --env-file .env.example -f docker-compose.yml up -d rsshub --dry-run
no such service: rsshub                       (RC=1)

$ git ls-files | grep rsshub_adapter
(零命中 —— backend/services/collectors/rsshub_adapter.py 不存在)

$ git ls-files '*.py' | xargs grep -ln 'RSSHUB'
(零命中 —— 后端代码没有任何 RSSHUB_* 环境变量读取点)

$ grep -rn 'RSSHUB' .env.example backend/.env.example frontend/.env.example
(零命中)
```

真实热点数据源在 `backend/services/collectors/unified_trending_adapter.py`：
`DataSource` 枚举 = `google_trends` / `reddit` / `weibo` / `zhihu` / `mixed`，
其中实际注册适配器的是前 3 个（`zhihu` 仅存枚举、无适配器实现）。

改写后本文为「**RSSHub 部署指南（自托管 RSSHub，可选）**」：
- 开篇「事实校正」段明确三条：RSSHub 不在 compose 中 / 后端无 RSSHub 适配器 / 后端不读 `RSSHUB_*`；
- 保留**自建** RSSHub 的 `docker run` 方式（标注容器名 `rsshub`，与仓库 compose 无关联）；
- 保留自写 Compose 的参考 YAML，但明确标注「**这份 YAML 不是仓库的一部分**」；
- 平台路由表保留但标注「供你自行调用，本项目适配器不会去请求」；
- 故障排除新增「4. 本项目热点话题为空」——指向真实的 `google_trends`/`reddit`/`weibo` 排查；
- 健康检查改指真实接口：`/api/v1/trending/sources`、`/api/v1/trending/health`、
  `/api/v1/data-collection/services/status`（均已核对 `backend/main.py` 的 `API_PREFIX="/api/v1"` 与路由前缀）。

⛔ **未新增 rsshub 服务**，⛔ **未在 compose 中加 rsshub**。

### DOC-X3 · `backend/START_COMMANDS.md` + `frontend/START_COMMANDS.md`

两份文件原本各含一整段「Docker 启动」：Dockerfile 片段、`build: .` / `build: ../backend` 的 compose 片段、
`docker-compose up --build` / `docker-compose up -d` / `docker-compose logs -f backend|frontend`。
仓库无任何 Dockerfile ⇒ 这些命令**不可能构建出后端/前端镜像**。

改写为「**🐳 Docker（仅依赖服务）**」：
- 明确「应用本身不在 Docker 中运行」「仓库中没有任何 Dockerfile」「compose 里没有 backend/frontend 服务、
  也没有任何 `build:` 段」；
- 给出**真实可执行**的依赖服务启动序列（`cp .env.example .env` → `docker compose -f docker-compose.yml up -d`
  → `ps` / `config --services` → `logs` / `down`）+ 端口说明；
- 给出**真实的应用进程启动命令**（后端 `uvicorn main:app --reload --port 8000` + `alembic upgrade head`；
  前端 `npm install --legacy-peer-deps` + `npm run dev`）+ 地址表；
- 指向 `docs/deployment/docker-deployment.md` / `docs/使用说明.md` / `docs/DEPLOYMENT.md`（均实测存在）。

### DOC-X4 · `docs/deployment/MINIO_DOCUMENTATION_INDEX.md`

索引原指向 3 份**从未入库**的文档（`minio-startup-guide.md` / `minio-configuration-guide.md` /
`minio-troubleshooting-guide.md`），共 **36 处失效链接**。已全部改指到 `git ls-files` 实测存在的文件：

| 原失效目标（36 处） | 改指到 |
|---|---|
| `./minio-startup-guide.md` | `./docker-deployment.md` |
| `./minio-configuration-guide.md` | `./minio-production-deployment.md` / `../使用说明.md` |
| `./minio-troubleshooting-guide.md` | `./docker-deployment.md`（故障排查章节）/ `../使用说明.md` |
| `../../start-minio.{sh,bat}`、`../../stop-minio.{sh,bat}` | 删除（仓库无此脚本），改说明「统一用 Docker Compose」 |
| `../../.env.template`、`../../.env` | 删除（不入库），改指 `.env.example` / `backend/.env.example` |
| `../../backend/test_minio_storage.py` 等 5 个测试 | `backend/tests/unit/test_minio.py`、`backend/tests/integration/test_file_storage_routes.py` |
| `../../.kiro/specs/minio-storage-integration/*`（3 个） | 删除（`.kiro/` 目录不存在），改指 `backend/core/minio_client.py` + `docs/modules/backend-modules.md` |

索引中还含「场景 1/3 关键步骤」里的 `python verify_minio_config.py` / `diagnose_minio.py` /
`test_minio_storage.py`——这三个脚本仓库里也不存在，已改为真实的 `docker compose` 验证命令。

### 附带 · `docs/deployment/minio-production-deployment.md`

「相关文档」段同样有 3 个 `minio-*-guide.md` 失效链接。**任务书 AC 的全仓复扫要求零命中**，
不改这里无法归零，故一并改指（仅 3 行，未动正文 900 行）。

---

## 2. 涉及路径

**修改**（6 个，均为已入库文件）：
```
docker-compose.enterprise.md
docs/deployment/rsshub-deployment.md
docs/deployment/MINIO_DOCUMENTATION_INDEX.md
docs/deployment/minio-production-deployment.md
backend/START_COMMANDS.md
frontend/START_COMMANDS.md
```

**新建**：无。

---

## 3. API / 行为变化

- **无任何代码变更**（`git show --stat` 确认：6 个文件全部是 `.md`）。
- **无 API 契约变化**。本次只在文档中**引用**既有接口，未新增/修改/废弃任何接口。
- 后端行为零影响；`docker-compose.yml` / `docker-compose.minio.yml` **逐字节未改**
  （`git diff --stat -- docker-compose.yml docker-compose.minio.yml` 输出为空）。

---

## 4. 如何验证

### 4.1 提交范围

```bash
cd /Volumes/software/new-code/autograph-docx
git show --stat --oneline b2e98d01     # 6 files, 442 insertions(+), 566 deletions(-)
git status --short                       # 空（worktree 干净）
```

### 4.2 全仓复扫（AC 要求零命中）

```bash
grep -rn -- '--profile with-\|docker-compose up -d rsshub\|minio-startup-guide.md\|minio-configuration-guide.md\|minio-troubleshooting-guide.md' . \
  | grep -v '^./workspace/' | grep -v '^./.git/'
# 实测：零命中（RC=1）
```

### 4.3 相对链接逐条实测（40 条目标，全部 OK）

```bash
bash /Users/yuanqingsong/.hermes/profiles/backend/cache/scratch/verify_links.sh
# OVERALL_FAIL=0
```

清单（`git ls-files --error-unmatch` 逐条 OK）：
`docs/DEPLOYMENT.md`、`docs/使用说明.md`、`docs/deployment/docker-deployment.md`、
`docs/deployment/minio-production-deployment.md`、`docs/deployment/MINIO_DOCUMENTATION_INDEX.md`、
`docs/guides/crawler-configuration.md`、`docs/guides/crawler-user-guide.md`、
`backend/services/collectors/unified_trending_adapter.py`、
`backend/services/storage/{base_storage,minio_storage,local_storage,health_monitor,storage_manager}.py`、
`backend/core/minio_client.py`、`backend/tests/unit/test_minio.py`、
`backend/tests/integration/test_file_storage_routes.py`、
`.env.example`、`backend/.env.example`、`docker-compose.yml`、`docker-compose.minio.yml`、
`docker-compose.enterprise.md`。

### 4.4 文档内锚点实测

```bash
python3 /Users/yuanqingsong/.hermes/profiles/backend/cache/scratch/checkanchors.py "docs/使用说明.md" \
  "api-接口说明" "常见问题排查" "环境变量配置"     # 全部 OK
python3 /Users/yuanqingsong/.hermes/profiles/backend/cache/scratch/checkanchors.py docs/deployment/rsshub-deployment.md \
  "概述" "自托管-rsshub" "与本项目的真实关系" "健康检查" "支持的平台" "故障排除" "性能优化" "安全配置"  # 全部 OK
```

### 4.5 文档中命令的实跑验证

```bash
cd /Volumes/software/new-code/autograph-docx

# ① 服务列表（文档声称 minio / minio-init / redis）
docker compose --env-file .env.example -f docker-compose.yml config --services
# → minio / minio-init / redis                          ✔

# ② profile 为空（文档声称 0 个 profile）
docker compose --env-file .env.example -f docker-compose.yml config --profiles
# → （空）                                              ✔

# ③ 缺 env 时 fail-closed（文档声称 RC=1）
docker compose -f docker-compose.yml config --services
# → required variable MINIO_ROOT_PASSWORD is missing a value   RC=1   ✔

# ④ rsshub 服务不存在（DOC-X2 的依据）
docker compose --env-file .env.example -f docker-compose.yml up -d rsshub --dry-run
# → no such service: rsshub    RC=1                     ✔

# ⑤ 未知 profile 被静默忽略（DOC-X1 文档中的行为说明）
docker compose --env-file .env.example -f docker-compose.yml \
  --profile with-db --profile with-nginx --profile with-redis config --services | sort
# → minio / minio-init / redis   （与不传 profile 完全一致）  ✔
```

### 4.6 边界遵守自检

```bash
git diff --name-only b2e98d01~1 b2e98d01
# 恰 6 个 .md；不含 docker-deployment.md / .env.production / .gitignore / railway.json

git status --porcelain --untracked-files=all | grep -iE 'dockerfile|compose'
# 仅 "M docker-compose.enterprise.md"（说明文档），无新 Dockerfile / 新 compose 文件

find . -path ./.git -prune -o \( -iname 'Dockerfile*' -o -name 'docker-compose.enterprise.yml' \) -print
# （无输出）
```

---

## 5. 风险 / 未做项

### 5.1 未做项（明确不在本卡范围）

| 项 | 原因 |
|---|---|
| 新建 `docker-compose.enterprise.yml` | 属**新功能**，须另派单并单独决策（任务书 ⛔ 明令） |
| 在 compose 中加 `rsshub` 服务 | 同上 |
| 新建任何 Dockerfile / 补 `backend`/`frontend` 镜像构建 | 同上 |
| 补 RSSHub 后端适配器（`rsshub_adapter.py`） | 属**新功能**；本卡只做文档事实校正 |
| 修 `powers/autograph-ai-dev-guide/` 下的 RSSHub 旧描述 | 不在 AC 复扫路径，且属另一文档族（建议另派单） |
| 修 `docs/deployment/MINIO_DOCUMENTATION_INDEX.md` 之外的 `.kiro` / 脚本类失效链接 | 已在本卡内文件内一并清理；仓库其它文件未系统扫描 |

### 5.2 观察到的既存不一致（**未改**，仅记录）

1. **端口三套口径并存**：
   - `docs/使用说明.md` / `deploy.sh`：后端 `8888`、前端 `5173`
   - `backend/START_COMMANDS.md` / `frontend/START_COMMANDS.md`：后端 `8000`、前端 `5173`
   - `frontend/vite.config.mjs:121,127`：前端 `8455`、代理目标 `8488`
   本次**沿用了所在文件原有的口径**（START_COMMANDS 用 8000/5173），未擅自统一——
   统一端口是产品/架构级决策，超出本卡边界。建议另派单由 @architect 裁定。

2. **`docs/使用说明.md:203`** 称微博热搜「当前实现仍请求外部 RSS 镜像（`rsshub.rssforever.com`）」，
   但 `backend/services/collectors/unified_trending_adapter.py` 的 `WeiboAdapter` 实为
   第三方聚合 API（`WEIBO_HOT_API_KEY`/`TIANAPI_KEY`）或微博网页接口（`WEIBO_COOKIE`），
   **代码中搜不到 `rssforever`**（仅 `docs/使用说明.md` 自身提到）。
   本卡未改 `docs/使用说明.md`（任务书 ⛔ 未列入产出路径，且属 DOC-DOCKER-02 邻居文件），
   仅在 `rsshub-deployment.md` 中按**代码实测**口径描述（`WEIBO_HOT_API_KEY` / `TIANAPI_KEY` / `WEIBO_COOKIE`）。
   **建议另派单修正 `docs/使用说明.md:203`。**

3. **`docs/使用说明.md:355`** 说 compose「不含 Browserless / RSSHub / PostgreSQL / backend / frontend / nginx」，
   与实测一致；但它**未提 Redis** 的 fail-closed 变量，与 `docs/deployment/docker-deployment.md` 的口径略有出入。
   本卡未改此文件。

### 5.3 风险

- 本卡为**纯文档变更**，零代码改动 ⇒ 对线上行为**零风险**；测试套件未受影响（无 `.py` 变更）。
- 文档中的 `docker compose up -d` 等命令本次**仅做 `--dry-run` / `config` 级验证**，
  未真实拉起容器（沙箱网络无法访问 Docker Hub，镜像拉取超时）——
  但 compose 文件**逐字节未改**，其行为与 DOC-DOCKER-01 已验证过的基线一致。
- `docs/deployment/minio-production-deployment.md` 属**任务书产出路径之外**的附带改动。
  理由：AC 的全仓复扫要求零命中，该文件有 3 处同族失效链接，不改则 AC 不可能通过。
  改动范围仅「相关文档」段 3 行，正文 900 行未动。**请编排方知悉此超出点名的附带改动。**

---

## 6. 给下游的信息

- **@qa**：回归可聚焦 4 组文档的可执行性——① `docker-compose.enterprise.md` 里每条 `docker compose` 命令；②
  `rsshub-deployment.md` 里 RSSHub 自建步骤；③ 两份 `START_COMMANDS.md` 的启动命令；④
  `MINIO_DOCUMENTATION_INDEX.md` 的场景化步骤。链接存在性已由本卡全部实测通过。
- **@orchestrator**：本卡 commit 在特性分支 `fix/doc-x-t_bb8351e4`（worktree
  `/Volumes/software/new-code/autograph-docx`），**未 push、未合并到 develop**，请统一处理。
- **建议另派单**：① 统一前后端端口口径；② 修正 `docs/使用说明.md:203` 的微博源描述；
  ③ 清理 `powers/autograph-ai-dev-guide/` 下的 RSSHub 旧描述。
