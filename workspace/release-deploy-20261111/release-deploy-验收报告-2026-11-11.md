# 部署验收报告 · RELEASE-DEPLOY-01 · 观察 Railway 生产部署 + 5 项验收 + 残留表只观察

- From: 瑾瑜（QA）
- Date: 2026-11-11 17:25 Asia/Shanghai
- Task: `t_b695d11a`（上游父任务 `t_57fc270b` RELEASE-PUSH-01）
- 环境：本机 macOS（商业网络），主仓 `/Volumes/software/new-code/autograph.ai`，当前 `develop` @ `aaeac244`
- 验收口径来源：
  - 林辰交接卡 `~/.hermes/shared/handoff/from-linchen/release-sync-aaeac244-20261111.md`
  - 父任务推送报告 `workspace/release-push-20261111/release-push-执行报告-2026-11-11.md`
  - 守卫设计说明 `docs/deploy/railway-release-guard.md`
- **总体结论：⚠️ 部分无法观察**
  （可自证项全绿；Railway 部署日志、生产库 alembic 版本、`--db`、残留表 4 项**因本机无 Railway 凭据 / 无只读生产库 URL 而无法自证**，已按「如实记录 + 间接证据 + 明确标注推断」处理，未编造结论）

---

## 一、逐项结论表

| # | 验收项 | 结论 | 依据类型 |
|---|---|---|---|
| ① | 构建结果 / 部署是否成功 | **无法观察** —— 本机无 Railway 凭据，`railway whoami/status/logs` 均 `Unauthorized`（rc=1） | 本机实测（凭据缺失为硬事实）；部署结果 = 不可得 |
| ② | `SEC-GUARD-SQLITE` 守卫 | **运行时：无法判定**；**代码级：通过** —— 守卫在 release 树在位、`exit 7` 语义正确、自测 RC=0（含变异鉴别力） | 代码级实测 + 运行时不可达 |
| ③ | alembic 版本 = `unify_generated_content_v1` | **生产库：无凭据未取到**；**仓库侧：通过** —— `--repo` RC=0，唯一 head = 期望值 | 仓库侧实测；生产库不可达 |
| ④ | 健康检查 / 首页 HTTP 200 | **通过（可达性）** —— `/`=200、`/api/health`=200（16:30:41–16:30:44 同一时刻窗口）；**但 200 不能证明新版本已上线** | 本机实测（有取数时刻） |
| ⑤ | `--db` 是否转绿 | **未执行（无只读生产库凭据）** —— 未用本地/测试库冒充 | 本地配置实测（全为占位/本机库） |
| ⑥ | 残留表 `_content_id_map_unify_v1` | **无凭据未观察** | 生产库不可达 |
| ⑦ | 失败处置 | **不适用** —— ①～⑤ 中无「明确失败/被拦截」，全部属于「无法观察/无法判定」 | — |
| ⑧ | 产出落档 | **已完成** —— 本文件 | — |

---

## 二、取数时刻总表（同一口径必须同时刻，反例已注明）

| 时刻（CST, +0800） | 动作 | 结果 |
|---|---|---|
| 2026-11-11 16:26:02 | 任务启动、`railway status` | `Unauthorized. Please login with 'railway login'` |
| 16:30:41 | `curl https://autograph.ai/` | **200**，87,949 B，2.011 s，remote_ip `34.54.41.58` |
| 16:30:44 | `curl https://autograph.ai/api/health` | **200**，15 B，0.737 s，body `{"status":"ok"}` |
| 16:32:23 | 路径探测批次（openapi/docs/health 等 6 条） | `/openapi.json`、`/docs`、`/health` 均为 SPA 回退（HTML） |
| 16:49:05 | 路径探测批次（`/api/system/info`、`/api/v1/*` 等 8 条） | 仅 `/api/health` 返回 JSON；其余全部 404 + SPA HTML（21,909 B） |
| 16:51:24–16:51:26 | `robots.txt` / 静态资源 `main-D6o_kCL1.js` 头部 | 200；静态资源 `last-modified: Wed, 04 Nov 2026 02:40:39 GMT`、`x-cloud-trace-context` 存在 |
| 16:56:29 | 前端 bundle 抓取（1,049,267 B）后 grep 后端基址 | 仅命中 `https://app.autograph.ai`（301 → `https://autograph.ai/`），**未命中任何 `*.up.railway.app`** |
| 16:58:01 | `app.autograph.ai` 探测 | 全部 301 → `https://autograph.ai/...`，同 IP `34.54.41.58` |
| 17:10:40 | 反代范围判定 + IP/证书反查 | `/api/v1/*` 全为 SPA 回退；rDNS `58.41.54.34.bc.googleusercontent.com`；证书签发者 `Google Trust Services WR3` |
| **17:13:41** | 独立复核两端 release 线上 ref | Gitee / GitHub-HTTPS / GitHub-SSH **均 `aaeac2449dd21863ab6f15f3c167d40ea78fb103`**，三者 rc=0 |
| 17:13:53 / 17:13:56 / 17:13:58 | `/api/health` 连续 3 次采样 | 200 / 200 / 200（0.752 s、0.799 s、0.732 s） |
| 17:19:35 | 守卫自测 `bash backend/scripts/tests/test_railway_release.sh` | **RC=0**，全用例通过 |
| 16:26:xx | `p1a_deploy_expectation_check.py --repo`（venv 与系统 python3 各一次） | **RC=0**，5 条判据全绿 |

---

## 三、【观察到的】vs【推断的】（严格分栏）

### 3.1 观察到的（本机实测，可复现）

1. **Railway 凭据不可用**：
   ```
   $ railway whoami   → Unauthorized. Please login with `railway login`   rc=1
   $ railway status   → Unauthorized. Please login with `railway login`   rc=1
   $ railway logs     → Unauthorized. Please login with `railway login`   rc=1
   $ ls -la ~/.railway → 无 token / 无 config.json（仅 agent-state.json / 版本 / 锁文件）
   agent-state.json keys = ['setup','advisory','upgradeNudge']   ← 无任何 token 字段
   $ env | grep -i railway → 空（无 RAILWAY_TOKEN / RAILWAY_*）
   ```
2. **无生产库凭据**（本机所有 `DATABASE_URL` 均为占位或本机库，只打印 scheme/host/db，口令全部剔除）：
   | 文件 | scheme | host | db | 判定 |
   |---|---|---|---|---|
   | `backend/.env` | postgresql | `host`（占位字面量） | autograph | 非生产 |
   | `backend/.env.production` | postgresql | `host`（占位字面量） | autograph | 非生产 |
   | `backend/.env.production.example` | postgresql | `placeholder_host` | placeholder_db | 非生产 |
   | `.env` | postgresql | `localhost` | autograph | 非生产 |
3. **生产站点可达**：`/` = 200（87,949 B）、`/api/health` = 200（15 B，`{"status":"ok"}`），时刻见表二。
4. **GitHub 侧无本次部署/构建留痕**：
   ```
   $ gh api repos/yuanqingsong2024/autograph-ai/deployments → 0 条
   $ gh api …/commits/aaeac244…/status → {"state":"pending","total_count":0}
   $ gh api …/commits/aaeac244…/check-runs → 10 条，全部 success，
     但 started_at 均为 2026-11-11T05:14Z / 05:36Z（= 13:14 / 13:36 CST，develop 推送那轮）
     ≠ release 推送时刻 08:08Z（16:08 CST）
   $ .github/workflows/ci.yml → on.push.branches = [master, develop, feat/**]
   ```
   ⇒ **push release 不会触发 GitHub CI**，故 GitHub 侧不可能提供本次构建证据。
5. **release 树（`aaeac244`）确实带着守卫**：
   ```
   railway.json:12  "releaseCommand": "bash backend/scripts/railway_release.sh"
   backend/scripts/railway_release.sh:335  exit 7
   backend/scripts/tests/test_railway_release.sh 存在（245 行）
   ```
   守卫自测 `RC=0`，关键三例（原文摘录）：
   ```
   [railway-release][ERROR] 库目标守卫拒绝执行迁移（fail-closed，阻塞本次部署）。
   [railway-release][ERROR]   冲突项 : DATABASE_TYPE=sqlite 与 DATABASE_URL 的 postgres 前缀同时存在
   ==== mutate-postgresql-pass（exit=0，stub 调用=1）====   ← 仅改 DATABASE_TYPE ⇒ 放行并迁移
   ==== mutate-discriminating-power（exit=0）=====  通过：sqlite=7（非 0）→ postgresql=0（0），判据可失败。
   ==== sqlite-guard-redaction（exit=0）=====  通过：输出未包含 DATABASE_URL 的值/口令。
   全部用例通过；本测试从未调用真实 alembic；ALEMBIC_BIN 全程注入本地桩。
   ```
6. **`--repo` 全绿（RC=0）**：
   ```
   ✅ 迁移链唯一 head：unify_generated_content_v1
   ✅ head == 期望值 unify_generated_content_v1
   ✅ 领先链 6 个迁移齐全
   ✅ develop head（geo_mentions_sentiment_v1）在链上
   ✅ env.py 已统一到 resolve_db_url（★ P0 修复在位 · 真实 import 通过）
   ```
   （权威解释器 `backend/venv/bin/python` 与系统 `python3` 双跑，结论一致、无 ImportError 假红）
7. **两端 release 线上 = 本地上游 sha**（17:13:41 独立实测，未沿用父任务快照）：三方同点 `aaeac244`。
8. **生产前端是 GCP 承载，不是可识别的 Railway 边缘**：
   `server: Google Frontend`、`via: 1.1 google`、静态资源带 `x-cloud-trace-context`、rDNS `*.bc.googleusercontent.com`、证书 `Google Trust Services WR3`。
9. **生产域名只代理 `/api/health` 精确路径**：`/api/system/info`、`/api/v1/auth/login`、`/api/v1/openapi.json`、`/api/openapi.json`、`/api/v1/nonexistent-xyz123` **全部** 404 + SPA HTML（21,909 B）；`/api/health/`（带尾斜杠）与 `/api/health?x=1` 仍 200 JSON；`POST /api/health` 返回 200 HTML。
10. **前端两版零差异**：`git diff --name-only 5a748c3b..aaeac244 -- frontend` ⇒ **0 个文件**。
11. **残留表用途**（读迁移源码）：`MAP = "_content_id_map_unify_v1"` 是 `unify_generated_content_v1` 迁移内部建的「旧 `content_id` → 新 `generated_contents.id`」映射表；该迁移**通篇无 `drop_table`**，故它**按设计就是升级后留下的残留表**（`generated_content_legacy_20261017` 同理）。

### 3.2 推断的（明确标注：**不是实测，不得当事实引用**）

| 推断 | 依据 | 可信度 / 反例风险 |
|---|---|---|
| release 推送**理论上会触发** Railway 生产部署 | 交接卡称「Railway 生产 Trigger Branch = `release`」 | **中**。该 Trigger Branch 是**林辰转述的用户口径**，非我实测（`railway status` 不可用）。若面板实际 Trigger Branch 不是 release，则本次推送**根本没触发部署** |
| 推送后生产**未出现可用性中断** | 推送 16:08 → 我在 16:30 与 17:13 两次采样均 200 | **高**（但仅证明这两时刻可达；两次采样之间的窗口无监控覆盖） |
| 若部署已触发且守卫未拦截，则后端**可能**已换新版本 | 时间窗（推送后 ~22 min 与 ~65 min）足够完成一次 Nixpacks 构建 | **低—中**。无法排除三种状态：新版本已上线 / 旧版本仍在服务（部署失败被回滚）/ 从未触发 |
| 生产 `/api/health` 由 Railway 后端应答 | 响应 `application/json` + 精确路径特例 | **低**。该端点也可能由 GCP 网关自身应答；同域其它 `/api/*` 全为 SPA 回退，无法交叉验证 |

---

## 四、逐项详述

### ① 构建结果 / 部署是否成功 —— **无法观察**

- **本机无 Railway 凭据，无法直接观察部署日志。** `railway whoami` / `status` / `logs` 三条只读命令全部 `Unauthorized`，rc=1；`~/.railway` 无 token，环境无 `RAILWAY_*` 变量。**未尝试任何绕过手段**（未登录、未用他人凭据、未调非公开 API）。
- **GitHub 侧无替代证据**：`deployments` = 0 条；`aaeac244` 的 10 条 check-runs 全部产生于 develop 推送那轮（05:14Z/05:36Z），本次 release 推送（08:08Z）**没有**任何 check-run，因为 `ci.yml` 的 `on.push.branches` 不含 `release`。
- **可观察的间接证据仅限**：① 两端 release 确实 = `aaeac244`（17:13:41 实测，说明「触发源」成立）；② 生产站点在推送后 ~22 min/~65 min 两时刻均 200（说明无可见中断）。
- **判定：无法观察。** 不给「成功/失败」结论。区分：`release 已推送` = 观察到的；`部署已触发/已成功` = **未观察到、不可推断**。

### ② `SEC-GUARD-SQLITE` 守卫 —— **运行时无法判定；代码级通过**

- **判据口径**（守卫设计文档 §6.1）：生产 + 显式 `DATABASE_TYPE=sqlite` + postgres 前缀 `DATABASE_URL` ⇒ fail-closed **exit 7**；生产 + `DATABASE_TYPE` **未设置** + postgres URL ⇒ **RC=0 放行并迁移**。
- **代码级实测（可自证）**：release 树带守卫（`railway.json` releaseCommand 指向它），脚本含 `exit 7`；自测 2026-11-11 17:19:35 **RC=0**，且**变异鉴别力成立**——同一脚本仅把 `DATABASE_TYPE` 由 `sqlite` 改为 `postgresql`，退出码由 **7 → 0**，不是恒真判据；脱敏断言通过（输出不含连接串/口令）。
- **运行时结论：无法判定。** 守卫是否在生产 pre-deploy 阶段放过（RC=0）还是 exit 7 拦截，**必须读部署日志**，本机拿不到。
- ⚠️ **信息来源标注（重要）**：交接卡「用户已在面板删除 `DATABASE_TYPE`、`DATABASE_URL` 以 `postgres` 开头」**是林辰转述的用户口径，不是我实测到的面板值**。本机无法读取面板变量（`railway variables` 同样需登录，**未执行**以免误触）。
- **可推断的部分**：若该组合仍存在 `DATABASE_TYPE=sqlite`，部署会在 release 阶段被 7 阻塞，Railway 保留上一版运行 ⇒ 生产仍 200。**这与「部署成功且新版上线」在外部表现上完全同形**，故 200 无法用于反证守卫通过。

### ③ alembic 版本 —— **生产库无凭据未取到；仓库侧通过**

- **生产库 `alembic_version` 实际值：无凭据未取到**（无只读 `DATABASE_URL`，见 3.1-2）。**未用本地/测试库替代**。
- **仓库侧唯一 head 自证（必需项，已跑）**：`--repo` RC=0，唯一 head = `unify_generated_content_v1` = 期望值；6 个领先迁移齐全；`env.py` 已统一到 `resolve_db_url`（真实 import 通过，非 grep）。
- 补充：迁移源码确认 `unify_generated_content_v1` 是**链尾单头**，无多头风险。

### ④ 健康检查 / 首页 —— **可达性通过；但不能证明新版本**

- **同一时刻窗口取数（16:30:41–16:30:44 CST）**：
  ```
  GET https://autograph.ai/            → HTTP 200  87,949 B  2.011 s
  GET https://autograph.ai/api/health  → HTTP 200  15 B      body {"status":"ok"}
  ```
  另有 17:13:53–58 连续 3 次 `/api/health` 均 200。
- **⛔ 必须写清的一点：HTTP 200 不能证明新版本已上线。** 旧版本同样会 200；且部署失败时 Railway 保留上一版运行，外部表现与成功部署**一致**。
- **推送前基线：无。** 本机与历史报告（`workspace/**` 全量 grep）中**没有**推送前（16:08 之前）对 `/api/health` 或 `/` 的时间戳实测，故**无法做出「推送前后差异」对比**——不生造基线。
- **版本指纹尝试（穷尽后仍失败，逐条记录）**：
  1. `/api/health` 响应体 = `{"status":"ok"}`，**无 version/commit/build 字段**。
  2. `OpenAPI`：`/openapi.json`、`/api/openapi.json`、`/api/v1/openapi.json`、`/docs`、`/api/v1/docs` **全部为 SPA 回退**（HTML，21,909 B），**取不到任何 OpenAPI 版本号或路由清单**。
  3. 静态资源 hash：`main-D6o_kCL1.js` / `motion-BCivUG58.js` / `observability-BKSdqxbK.js` / `main-DChpmzk3.css` —— **不可用作鉴别力**，因为 `5a748c3b..aaeac244` **前端改动 0 个文件**，两版静态产物必然同 hash。
  4. 静态资源 `last-modified: Wed, 04 Nov 2026 02:40:39 GMT` = **2026-11-04**，早于本次两版，说明**承载首页的静态层本轮未被更新**（该层在 GCP，与 Railway 后端部署无因果关系）。
  5. 后端基址：前端 bundle grep 无 `*.up.railway.app`；`app.autograph.ai` 301 → `autograph.ai` 同 IP；`api./backend.autograph.ai` **无 DNS 解析** ⇒ **无直连后端的公开入口**，`/api/system/info` 亦不可达（404 SPA）。
  ⇒ **结论：外部可观察面不存在任何版本指纹，无法据此判定新版本是否上线。**
- ⚠️ **额外发现（P3，建议林辰/用户确认，非本卡结论）**：生产域名呈现 **GCP 特征**（`server: Google Frontend`、`via: 1.1 google`、静态资源带 `x-cloud-trace-context`、rDNS `*.bc.googleusercontent.com`、证书 `Google Trust Services`），且**只有 `/api/health` 精确路径被代理**，其余 `/api/*` 全部 SPA 回退。这意味着「`autograph.ai` 首页 200」**不能作为 Railway 后端部署生效的证据**；「推 release = 生产生效」这条链路在本机**无法闭合验证**。需由用户在面板侧确认：生产流量到底由哪个平台承载、Railway 服务是否就是对外服务。

### ⑤ `--db` 是否转绿 —— **未执行（无只读生产库凭据）**

- **未执行**，`--db` 需要只读生产 `DATABASE_URL`；本机四处 `DATABASE_URL` 全为占位（`host` / `placeholder_host`）或 `localhost`，**不是生产库**。
- **严禁**用本地/测试库替代后写「已转绿」——本报告不给任何「转绿」结论。
- 若后续由用户提供**只读**生产 URL，复跑命令为（只 SELECT，不写）：
  ```
  DATABASE_URL='postgresql://<只读账号>@<生产host>/<db>' python3 scripts/p1a_deploy_expectation_check.py --db
  ```
  预期输出应含 `✅ 生产库 alembic_version = unify_generated_content_v1`、`✅ 生产库 public schema 有 N 张表`，且该版本值须与 ③ 一致。

### ⑥ 残留表 `_content_id_map_unify_v1` —— **无凭据未观察**

- **无凭据未观察**（连不上生产库）。**未执行** `SELECT to_regclass(...)`，因为无可用连接。
- 未 drop、未改名、**未执行任何写库语句**（本卡全程零 SQL 写操作）。
- 观察方式（待有只读凭据时，只读）：
  ```sql
  SELECT to_regclass('_content_id_map_unify_v1');          -- 存在性
  SELECT count(*) FROM _content_id_map_unify_v1;           -- 行数
  ```
- 语义提示（读源码）：该表由 `unify_generated_content_v1` 迁移建立，**迁移内无 drop** ⇒ **「存在」是升级完成后的正常态**，「不存在」则意味着迁移未落到该库或有人删除过。故此表**存在/不存在本身可作为 ③ 的旁证**，但本机无凭据无法读取。

### ⑦ 失败处置 —— **不适用**

- ①～⑤ 中**没有任何一项是「明确失败或被拦截」**：①是「无法观察」、②是「无法判定」、⑤是「未执行」，③④⑥ 的生产侧同属「无凭据」；④的可达性部分为通过。
- 因此**未触发** `阻塞说明.md` 与 `kanban_block`（依任务卡「阻塞上报」段：Railway 凭据缺失 / 部署日志取不到 / 生产库 URL 取不到 **三项均属本机不可自证**，按如实记录处理）。
- **若后续用户/林辰确认部署失败或被 exit 7 拦截，建议回滚方式（建议，非已执行）**：
  1. 首选：用户在 Railway 面板对生产服务 **redeploy 上一版 release（`5a748c3b`）**，或回滚到「上一个成功部署」——**由用户/林辰在面板执行，本卡不执行**。
  2. 若失败原因是 `DATABASE_TYPE` 残留：**在面板删除 `DATABASE_TYPE`**（保持 `DATABASE_URL` 指向 postgres），**不要**用改代码方式绕过 exit 7（守卫无 off 开关，设计如此）。
  3. 若确需临时放行分支闸门：面板设 `RAILWAY_BRANCH_GATE=off`（仅分支闸门，**对 exit 7 无效**）。
  4. ⛔ **不要** `git push --force` 回退 release；⛔ **不要**删残留表。

---

## 五、三确认（本卡安全红线，逐条确认）

- ✅ **未改 Railway 面板变量**：全程未执行 `railway variables --set`、`railway up`、`railway redeploy`、`railway login`；`DATABASE_TYPE` / `DATABASE_URL` / `RAILWAY_*` 一律未动（本机无凭据，物理上也无法改）。
- ✅ **未 force 回退 release**：未执行任何 `git push --force`；仅做 `git ls-remote` / `git rev-parse` / `git diff` / `git show` / `git ls-tree` 只读操作；工作树仍 `develop` @ `aaeac244`，未 checkout。
- ✅ **未删残留表 / 未写库**：零 SQL 执行；`_content_id_map_unify_v1` 未被 drop / 改名。
- ✅ 另：未本地跑 `alembic upgrade`（未污染本地/测试库口径）；守卫自测全程注入 `ALEMBIC_BIN` 本地桩，**从未调用真实 alembic**。

---

## 六、需要用户 / 林辰拍板或补充的事项

| # | 事项 | 为什么本机解决不了 |
|---|---|---|
| 1 | **贴出本次部署日志**（`[railway-release]` 的 `DECISION` / `RAILWAY_ENVIRONMENT_NAME` / `RAILWAY_GIT_BRANCH` / `RAILWAY_GIT_COMMIT_SHA` / `DATABASE_URL 前缀` 脱敏行） | 本机 railway CLI 未登录、`~/.railway` 无 token |
| 2 | 确认**生产服务 Trigger Branch 是否 = `release`** | 交接卡为林辰转述，本机不可读面板 |
| 3 | 确认面板 `DATABASE_TYPE` 是否已删除、`DATABASE_URL` 是否 postgres 前缀 | 同上；直接决定 ② 的运行时结论 |
| 4 | 提供**只读**生产 `DATABASE_URL`（或代跑 `--db`）以闭合 ③⑤⑥ | 本机四处 URL 全为占位/本机库 |
| 5 | 确认**生产流量由哪个平台承载**（GCP / Railway 关系） | 观察到 `autograph.ai` = GCP 前端且仅代理 `/api/health`；无法确认 Railway 服务是否即对外服务，这决定「推 release = 生产生效」是否成立 |

---

## 七、结论

- **⚠️ 部分无法观察**：可自证项（release 线上 sha、仓库迁移链、守卫代码与鉴别力、站点可达性）**全绿**；与「生产是否真的换成新版本」直接相关的 4 项（部署日志 / 守卫运行时判定 / 生产库 alembic 版本 / `--db` / 残留表）**因本机无 Railway 凭据与无只读生产库 URL，一律无法自证**。
- 本报告**未把任何推断写成事实**：`release 已推送 = 观察到的`；`部署成功/上线 = 未观察到`。
- 红线三项（未改面板 / 未 force / 未删表）**全部确认**。
