# Railway 发布分支 · 用户面板操作清单（方案 a · 发布分支名 `release`）

- 任务：Kanban `t_5e2698e8`（RDB-01 · Railway 发布分支 B 步：产出「用户面板操作清单」）
- 角色：architect（墨轩）
- 日期：2026-11-05（CST）
- 交接卡（本次唯一授权来源）：`/Users/yuanqingsong/.hermes/shared/handoff/from-linchen/railway-release-branch-20261105.md`
- A 步回执（事实底座）：`/Users/yuanqingsong/.hermes/shared/handoff/from-lingxiao/receipt-20261104-railway-deploy-guard.md`
- A 步现状与方案：`/Volumes/software/new-code/autograph.ai/docs/handoff/from-lingxiao/railway-deploy-guard-现状与方案-2026-11-04.md`
- 仓库：`/Volumes/software/new-code/autograph.ai`（remote `github` = GitHub，`origin` = Gitee）

## ⚠️ 与上游文件的差异声明（按卡规「以交接卡 + A 步回执为准」）

| 项 | 上游写法 | 本文实测/处理 | 处理方式 |
|---|---|---|---|
| 产出路径 | 交接卡 §回执 写「第一份回执：`receipt-20261105-railway-release-branch-prep.md`」；本卡 §产出路径 写 `docs/handoff/from-lingxiao/railway-release-branch-操作清单-2026-11-05.md` | 两者指同一份交付物，措辞不同 | **两份都落**：本文件为正文（本卡验收路径）；`/Users/yuanqingsong/.hermes/shared/handoff/from-lingxiao/receipt-20261105-railway-release-branch-prep.md` 为回执（指向本文件） |
| 发布分支名 | RDG-01 方案文档通篇以 `main` 举例 | 交接卡定死为 **`release`** | 本清单一律用 `release`，不出现 `main` 作为待建分支 |
| PR 现状 | 本卡「已实测事实」列 `#5`、`#6`、`#7`、`#8` OPEN | 本次复跑另见 **`#4` 也是 OPEN**（`fix/ci-sdk-20261104`） | 属**补充**非冲突：本文如实记为「#4–#8 全部 OPEN」，并重申**不得建议合并任何 PR** |
| 方案 (b) | A 步回执把它列为 P3 可选项 | 交接卡已定为**不合并 PR #5** | 本文不把合并 PR 当动作项 |

---

## §0 本清单基于的实测快照（时间戳 + commit SHA）

**快照采集时间：2026-11-05 06:34:22 +0800**（`date` 实跑），仓库 `git rev-parse --show-toplevel` = `/Volumes/software/new-code/autograph.ai`，当前本地分支 `develop`。

| # | 事实 | 值 / 证据 |
|---|---|---|
| 1 | 方案已定：**只做方案 (a)**，发布分支名固定 **`release`**；方案 (b) 即 **PR #5 保持 OPEN 不合并** | 交接卡原文：「只采用方案 (a)…分支名 `release`」「方案 (b)，也就是 PR #5，不合并，保持 OPEN」 |
| 2 | **GitHub 侧 `release` 分支当前不存在** | `git ls-remote --heads github release` → **无输出** |
| 3 | （补充）**Gitee 侧 `release` 分支也不存在** | `git ls-remote --heads origin release` → **无输出**（本次补测） |
| 4 | GitHub `develop` 当前 tip = **`91de2e44bb30c3f12f6d9c5710b72a994ec37841`**（2026-11-04 22:52:37 +0800） | `git ls-remote --heads github develop` 实跑输出一致 |
| 5 | 两次关键 push 的精确时间戳（核查部署记录按这两个时刻 **前后 10 分钟**看） | `52de98d6` **2026-11-04 18:41:35 +0800**（PR #1 合并）<br>`475d500d` **2026-11-04 22:51:51 +0800**（PR #3 合并）<br>`91de2e44` **2026-11-04 22:52:37 +0800**（PR #2 合并，develop 当前 tip） |
| 6 | 本机**无 Railway 凭据** ⇒ 面板事实一律不可自证 | `railway status` → `Unauthorized`；`RAILWAY_TOKEN` 未设（A 步回执 §1.8 实跑） |
| 7 | 仓库侧 `backend/.env.production` 存在 `DATABASE_TYPE=postgresql`（只读类型，未打印明文） | 本次复跑：`8:DATABASE_TYPE=postgresql`（行号 8），`DATABASE_URL=` 出现 1 次。**但面板 service variables 若显式设 `DATABASE_TYPE=sqlite` 会覆盖它 ⇒ 必须以面板为准** |
| 8 | PR 现状（`gh pr list` 本次复跑） | `#4`、`#5`、`#6`、`#7`、`#8` 全部 **OPEN**；`#1`、`#2`、`#3` 已 **MERGED**。**本清单不建议合并任何 PR** |
| 9 | 仓库当前 `railway.json`（`github/develop` 树内）deploy.releaseCommand | 第 12 行 `"releaseCommand": "cd backend && alembic upgrade head"`（无环境判断，与 A 步一致） |

**时间换算（核查部署列表时必看）**：Railway 面板 Deployments 的时间可能按 **浏览器本地时区**（CST）或 **UTC** 显示，两者差 8 小时。

| 事件 | +0800（CST） | UTC |
|---|---|---|
| `52de98d6` 合并 push | 2026-11-04 **18:41:35** | 2026-11-04 **10:41:35** |
| `475d500d` 合并 push | 2026-11-04 **22:51:51** | 2026-11-04 **14:51:51** |
| `91de2e44` 合并 push | 2026-11-04 **22:52:37** | 2026-11-04 **14:52:37** |

> 先确认面板显示时区，再对号入座；**不要**因为「看到 10:41」就误判为「不是那次 push」。

---

> 📌 **订正（2026-11-05 指挥官复核）**：本文初版把下游卡 RDB-02 的卡号写成 `t_4c81a2e1`。该卡是 RDB-02 的**首版**（创建时误带 parent 依赖导致无法置 blocked），**已作废并归档**；**现行有效的 RDB-02 卡号为 `t_b006a66d`**（无 parent 依赖，创建即 blocked/needs_input，闸门未开不会被派发）。本文三处卡号已订正。

## §1 一页纸摘要（先看这段）

1. **本清单分两阶段**：阶段 A 是**只读取证**（不改任何东西，先做）；阶段 B 是**唯一一处有副作用的变更**——把生产服务 Trigger Branch 改成 `release`。
2. **阶段 A 必须全部做完并把结论回填 §3**，因为「Source 到底是 GitHub 还是 Gitee」会决定阶段 B 到底该不该动、以及后续卡在哪个远端建分支。
3. **顺序不可颠倒**：先改 Trigger Branch 为 `release`，**再**建 `release` 分支。反过来做（先建分支、面板还 watch 着 `develop`），建分支那一次 push 就可能直接触发一次生产部署。
4. 本清单**不建 `release` 分支**、不碰任何 PR、不碰 `.env*`、不跑生产迁移——见 §7。
5. 任一取证项结果异常（尤其「有部署但无 pre-deploy 日志」），按 §4 的判定表**立即回报**，不要自行处置。

---

## §2 用户面板操作清单（按编号执行）

> 每一步固定四要素：**在哪（面板路径）/ 做什么 / 期望看到什么 / 怎么确认成功**。
> 阶段 A（步骤 1–10）全部**只读**，无副作用；阶段 B（步骤 11）**有副作用**，需按交接卡授权后执行。

### 阶段 A · 只读取证（先做完这 10 步）

---

#### 步骤 1 — 打开项目并锁定「环境下拉」基准

- **在哪**：Railway 面板（<https://railway.com/dashboard>）→ 进入 `autograph.ai` 项目 → 项目页**顶部 environment 下拉框**。
- **做什么**：把下拉框展开，记下**全部 environment 名称的原文**；不要在此时切换或修改任何东西。顺手记下面板右上角/浏览器显示的时间时区（用于对照 §0 时间换算）。
- **期望看到什么**：至少有一个 environment；常见是 `production`，是否还有 `staging` / `dev` 等由你记录。
- **怎么确认成功**：§3 回填表 A1 行写上「environment 名称列表（原文，逗号分隔）」。这是后面所有取证步骤的定位基准。

---

#### 步骤 2 — 【取证 ①】Source 连的是 GitHub 还是 Gitee

- **在哪**：面板 → 项目 → 选中**生产服务**（service 卡片）→ **Settings → Source**（有的面板版本显示为 `Service → Source` 或 `Settings → GitHub`）。
- **做什么**：把 **Source Repo / Connected Repository** 字段里显示的仓库地址**原文照抄**（含 `github.com/…` 或 `gitee.com/…` 前缀与 provider 图标）。再切到该服务的 **Deployments** 页，看每条部署卡片是否带 `owner/repo@sha` 形式的 commit 信息。
- **期望看到什么**：三种之一——
  - `github.com/yuanqingsong2024/autograph-ai` ⇒ 连 **GitHub**（后续卡在 GitHub 建 `release`）；
  - `gitee.com/moments_of_eternity/autograph.ai` ⇒ 连 **Gitee**（走 §5 的分支，**不**在 GitHub 建分支）；
  - `Docker Image` / 无 repo（`railway up` 上传）⇒ **自动部署未启用**，本方案前提不成立，立即回报。
- **怎么确认成功**：§3 表 A2 行填「仓库 URL 原文 + 判定（GitHub / Gitee / 非 git）」。
- **备注**：这是**最关键**的一步，决定 §5 是否启用、以及后续卡建在哪个远端。

---

#### 步骤 3 — 【取证 ②】Trigger Branch 现值

- **在哪**：同一服务 → **Settings → Source**（GitHub/Git 区块）→ **Trigger Branch**（触发分支）。
- **做什么**：读下拉框当前选中的分支名原文；不要改动。
- **期望看到什么**：`develop`（⇒ 每次 develop push 都会 build+deploy，本方案要解决的问题成立）；或其它分支名。
- **怎么确认成功**：§3 表 A3 行记下分支名原文。若显示的是 `release`，说明已有人改过 ⇒ **停止并回报**（与 §0 事实 2 的「release 尚不存在」并存，属于需人工判断的状态）。

---

#### 步骤 4 — 【取证 ③】Watch Paths

- **在哪**：同一 **Settings → Source** 区块内的 **Watch Paths**（若面板未展示，看 `Settings → Deploy` 或该服务的 `Config` 视图）。
- **做什么**：记录是「未配置」还是「配置了哪些路径」。
- **期望看到什么**：未配置（空）⇒ 任何路径的 push 都触发；或一组路径。
- **怎么确认成功**：§3 表 A4 行填「未配置 / 路径列表原文」。
- **为什么要记**：若 Watch Paths 已限定为（例如）`backend/**`，则「仅改文档的 develop push 不触发部署」会在后续验证步骤里**表现为通过但与 Trigger Branch 无关**，会误判结论。

---

#### 步骤 5 — 【取证 ④】Wait for CI 开关

- **在哪**：同一服务 → **Settings → Deploy** 区块 → **Wait for CI** 开关。
- **做什么**：记录开 / 关状态。若为开，另去 GitHub → Actions 看最近几次 `develop` 的 CI 结论（本仓 CI 近期有 failure 记录，见 A 步回执 §1.4 Actions 输出）。
- **期望看到什么**：开或关，二者都属正常，但要记录；若为**开**且 CI 长期 failure ⇒ 部署会被置 `SKIPPED`，这可能解释「面板上部署记录很少」。
- **怎么确认成功**：§3 表 A5 行填「ON / OFF」；若 ON，补记最近一次 develop CI 结论（success/failure）。

---

#### 步骤 6 — 【取证 ⑤】environment 划分（production / staging 是否分离）

- **在哪**：面板 → 项目页顶部 environment 下拉框（逐个切换）+ 每个 environment 下的 service 卡片 → 各自 **Settings → Source → Trigger Branch**。
- **做什么**：对**每个** environment 记录：①service 数量 ②该 environment 内每个 service 的 Trigger Branch 现值。
- **期望看到什么**：
  - 只有 `production` 一个 ⇒ 方案 (a) 走**退化形态**：生产只 watch `release`，develop **完全不自动部署**，需要时手动 `Deploy Latest Commit`；
  - 有 `production` + `staging` ⇒ 记录两者 trigger branch 差异（理想形态：staging watch `develop`、production watch `release`）。
- **怎么确认成功**：§3 表 A6 行按 environment 逐行填「environment 名 / service 数 / 各 service trigger branch」。
- **备注**：本步只读，**不要**在此新建 staging environment（属另行拍板项）。

---

#### 步骤 7 — 【取证 ⑥】`DATABASE_TYPE` / `DATABASE_URL` 的存在性与类型前缀

- **在哪**：面板 → 生产服务 → **Variables** 标签页（`DATABASE_URL` 若来自 PostgreSQL 插件，通常以引用形式 `${{Postgres.DATABASE_URL}}` 出现）；Postgres 插件 → **Connect** 页可看到连接串形态。
- **做什么**：只读**变量名**、**是否存在**、**类型前缀**（`postgresql://` / `postgres://` / `sqlite:` / 引用形式 `${{…}}`）。**不要点开「显示明文」的眼睛图标。**
- **期望看到什么**：
  - `DATABASE_URL` 以 `postgresql://` 或 `postgres://` 开头（或是 `${{Postgres.DATABASE_URL}}` 引用）⇒ 迁移落 PostgreSQL（正常）；
  - **`DATABASE_TYPE` 被显式设为 `sqlite`** ⇒ **危险**：它会覆盖 URL 判定（优先级最高），迁移会落容器内 SQLite，**必须纠正并立即回报**；
  - 两者都不存在 ⇒ 应用默认 SQLite，同样必须回报。
- **怎么确认成功**：§3 表 A7 行填「变量名 / 是否存在 / 类型前缀」。
- **⛔ 凭据安全**：**只记变量名 + 类型前缀 + 是否存在**；**不得**记录用户名、密码、host、端口、完整连接串。截图前确认值处于遮蔽（masked）状态，**不要**截到明文（详见 §6）。

---

#### 步骤 8 — 【部署记录核查 · 18:41 窗口】

- **在哪**：面板 → 生产服务 → **Deployments** 标签页（按时间倒序）；若有被跳过的记录，点 **Show Skipped** 一并显示。
- **做什么**：
  1. 定位时间落在 **2026-11-04 18:41 ±10 分钟**（即 **18:31–18:51** CST；若面板显示 UTC 则为 **10:31–10:51**）的**每一条**部署记录，逐条抄下：deployment ID / 触发时间（精确到分或秒）/ 状态（`SUCCESS` / `FAILED` / `SKIPPED` / `CRASHED` / `WAITING`）/ 卡片上的 commit SHA（若有）/
  2. 对每条记录点开 → **Build Logs**（或 **Deploy Logs**）→ 找 **pre-deploy / release 阶段**的输出，搜关键词 `Running upgrade`、`alembic`、`no changes`（等价 `(no changes)`）。
- **期望看到什么**：若 Trigger Branch = `develop` 且未被 Wait for CI 跳过 ⇒ 该窗口内应有 **1 条**部署；内容应为「正常部署 + `alembic upgrade head` 无新增迁移」（本次合并零迁移文件，见 A 步回执 §1.3）。
- **怎么确认成功**：§3 表 A8 行填「记录条数 + 每条的 ID/时间/状态/SHA + pre-deploy 日志是否出现 alembic 输出（有/无）」。
- **备注**：**只记录，不要**点 `Redeploy`、`Restart`、`Rollback` 等任何操作按钮。

---

#### 步骤 9 — 【部署记录核查 · 22:51 窗口】

- **在哪**：同步骤 8 的 Deployments 列表。
- **做什么**：定位 **2026-11-04 22:51 ±10 分钟**（**22:41–23:01** CST；UTC 为 **14:41–15:01**）的记录，同样逐条记录 ID / 时间 / 状态 / commit SHA，并点开 **Build Logs** 查 pre-deploy 阶段 alembic 输出。
- **期望看到什么**：`475d500d`（22:51:51）与 `91de2e44`（22:52:37）相隔不到 1 分钟，Railway **可能合并成 1 条部署，也可能产生 2 条（前一条被后一条取代/取消）**——两种都属正常，如实记录即可。
- **怎么确认成功**：§3 表 A9 行填记录条数与逐条信息（含是否有 alembic 输出）。
- **备注**：同步骤 8，全程只读。

---

#### 步骤 10 — 把取证结果归入「三种判定分支」

- **在哪**：本文 §4 判定表 + 你的 §3 回填表。
- **做什么**：按步骤 8/9 的记录，判定属于 §4 的哪一支（A / B / C），并在 §3 回填表末行写下判定结果与一句话依据。
- **期望看到什么**：明确落到某一支；若同时出现「有的窗口有部署、有的没有」，按最保守的结论（有部署且日志缺失 ⇒ 走 B 支）处理。
- **怎么确认成功**：§3 表 A10 行填「判定 = A/B/C」；若判定为 **B**，**先回报再继续**（不要在结论未澄清前进入阶段 B）。

---

### 阶段 B · 唯一有副作用的变更（需按交接卡授权后执行）

---

#### 步骤 11 — 【有副作用】把生产服务 Trigger Branch 改为 `release`

> **⛔ 顺序约束（不可颠倒）**：必须**先**完成本步（改 Trigger Branch），**之后**才创建 `release` 分支。
> 一句话口径：**顺序 = ① 面板改 Trigger Branch 为 `release` → ② 再创建 `release` 分支（不可颠倒）**。
> 原因：`release` 分支当前**不存在**（§0 事实 2），此时把 Trigger Branch 设为 `release` 只是指向一个空引用，**不会触发任何部署**；而若反过来「先建分支、面板仍 watch `develop`」，建分支那一次 push 会**直接触发一次生产部署**（内容 = 当前 develop 副本），且是在无人在意的时刻发生。
>
> **本清单只写到「改 Trigger Branch」为止**；创建 `release` 分支属于**后续卡（RDB-02）**，且必须「林辰二次通知 + 用户在场」才可执行——见 §7。

- **在哪**：面板 → 项目 → 生产服务 → **Settings → Source**（GitHub/Git 区块）→ **Trigger Branch** 下拉框。
- **做什么**：把 Trigger Branch 的值改为 **`release`** 并保存。若下拉框**只能从已存在的分支中选择、无法填不存在的分支名**，**不要**为了「让下拉框有得选」先去建分支——请**立即停止并回报**（这说明顺序约束在当前面板版本上无法满足，需重新评估落地方式）。
- **期望看到什么**：保存后该服务的 Trigger Branch 显示为 `release`；**Deployments 列表不新增任何记录**（因为 `release` 尚不存在，没有可构建的 ref）。
- **怎么确认成功**：①重新进入 `Settings → Source` 复核显示值 = `release`（刷新页面后再看一次，排除「只改了未保存」）②Deployments 列表对比操作前后的记录条数**不变** ③把这两点记入 §3 表 B1 行（含操作时间）。

---

#### 步骤 12 — （**不在本清单执行**）创建 `release` 分支

- **在哪**：取决于步骤 2 的结论 —— Source 为 GitHub ⇒ GitHub 仓库 `yuanqingsong2024/autograph-ai`；Source 为 Gitee ⇒ Gitee 远端 `gitee.com/moments_of_eternity/autograph.ai`（见 §5）。
- **做什么**：**本清单不做此步**。此步属后续卡 RDB-02（**`t_b006a66d`**，当前 blocked/needs_input），前置闸门为「林辰二次通知 + 用户在场 + 步骤 11 已完成」，且该次 push **会触发一次生产部署**（内容 = `91de2e44` 当前 develop 副本、零迁移文件）。
- **期望看到什么**：不适用（本卡不执行）。
- **怎么确认成功**：不适用。此处仅作为**顺序约束的下半段**提醒：**只有在步骤 11 已确认成功之后**，才可考虑建分支。

---

## §3 用户回填表（把取证结果填这里，回传给林辰/凌霄）

> 只填「结论」，**不要**贴变量值明文、不要贴含密钥的截图。

| 行号 | 取证项 | 填写内容（结论） |
|---|---|---|
| A1 | environment 名称列表（步骤 1） | |
| A2 | **Source 仓库 URL 原文 + 判定**（步骤 2：GitHub / Gitee / 非 git） | |
| A3 | **Trigger Branch 现值**（步骤 3） | |
| A4 | **Watch Paths**（步骤 4：未配置 / 路径列表） | |
| A5 | **Wait for CI**（步骤 5：ON / OFF；若 ON 补 CI 结论） | |
| A6 | **environment 划分**（步骤 6：每个 environment 的 service 数 + 各 service trigger branch） | |
| A7 | **`DATABASE_TYPE` / `DATABASE_URL`**（步骤 7：变量名 / 是否存在 / 类型前缀；**禁止写明文**） | |
| A8 | **18:41 窗口部署记录**（步骤 8：条数 + ID/时间/状态/SHA + 有无 alembic 输出） | |
| A9 | **22:51 窗口部署记录**（步骤 9：同上） | |
| A10 | **判定分支**（步骤 10：A / B / C + 一句话依据） | |
| B1 | **步骤 11 执行结果**（时间 + Trigger Branch 复核值 + Deployments 是否零新增） | |

---

## §4 三种判定分支结论表（步骤 8/9 的记录 → 结论 → 动作）

| 判定 | 面板现象 | 含义 | 结论影响 | 你要做什么 |
|---|---|---|---|---|
| **A · 有部署且有 alembic 输出** | 窗口内有部署记录，Build Logs 的 pre-deploy/release 阶段能看到 `Running upgrade …` 或 `(no changes)` 一类 alembic 输出 | `railway.json` 的旧字段 `deploy.releaseCommand` **确实被 Railway 识别并执行**，且 develop push 确实触发了部署 | 方案 (a) 的依据成立：改 watch 分支即可在触发层阻断；PR #5 的 (b) 补丁属冗余 | 正常回填 §3 A8/A9，按阶段 B 继续（需授权） |
| **B · 有部署但无 pre-deploy 日志** | 窗口内有部署记录（状态甚至 `SUCCESS`），但日志里**找不到任何** pre-deploy / release 阶段的输出，也没有 alembic 相关行 | 旧字段 `deploy.releaseCommand` **可能未被 Railway 识别**（官方现行字段是 `deploy.preDeployCommand`）⇒「任何 push 都会自动跑迁移」这个前提不成立，**整体结论需推翻** | 不仅 (b) 方案失去依据，**「迁移是否会自动执行」的整个判断都要重做**（生产可能从未被自动迁移过） | **立即回报**（不要自行改配置、不要自行重建字段）。暂停阶段 B 的后续动作，等指挥官裁决 |
| **C · 无部署记录** | 两个窗口内 Deployments 列表**都没有**新记录（含 Show Skipped 后仍无） | 可能原因：①Source 不是 GitHub / 未连 repo ②Trigger Branch 不是 `develop` ③Wait for CI=ON 且 CI failure 导致 `SKIPPED` ④部署记录已被清理 | (a) 可能「本就没有自动部署」⇒ 需要先判断是否还有必要改 watch | 回到步骤 2/3/5 交叉验证，把三项结论一起回填；**不要**仅凭「无记录」就下「没风险」的结论 |

> 若三个窗口的结论互相矛盾（例如 18:41 有部署、22:51 无部署），**按最保守分支（B）上报**，并在回填表写明两个窗口的原始记录。

---

## §5 若 Source 是 Gitee（必须走这条分支）

- **判定依据**：步骤 2 的 Source URL 原文是 `gitee.com/moments_of_eternity/autograph.ai`。
- **发布分支建在哪**：**Gitee 远端（remote `origin`）**，**不在 GitHub 建**。理由：Railway 只 watch 它所连接的那个仓库的 push 事件；在 GitHub 建 `release` 对连 Gitee 的服务**毫无作用**，反而制造「看起来做了隔离、其实没做」的假安全。
- **风险面变化**：
  1. Gitee 侧 `develop` 停在 `59439a24`（落后 GitHub 的 `91de2e44`，见 A 步回执 §1.2）⇒ 「从 develop tip 建 release」在 Gitee 上会建出**更旧的代码**，需先确定 Gitee 侧的分支同步策略。
  2. 需要额外确认 Gitee 侧是否也有「谁都能 push 到 develop」的权限面（Gitee 的 push 直接等于生产触发）。
  3. 后续卡 RDB-02 的「从 `github/develop` 当前 tip 建分支」需改为「从 Gitee 对应分支建」并在报告里显式写明。
- **本清单在这条分支下的执行差异**：步骤 11 照做（面板 Trigger Branch 同样改为 `release`，指向 Gitee 上的同名分支），步骤 12 的远端改为 `origin`；§3 回填表照填，并在 A2 行显著标注「**Gitee**」。

---

## §6 凭据安全（面板取证硬约束）

1. **只记三样**：变量**名**、**是否存在**、**类型前缀**（如 `postgresql://`、`sqlite:`、`${{Postgres.DATABASE_URL}}`）。
2. **禁止记录**：用户名、密码、host、端口、完整连接串、任何 token / secret / API key 的值。
3. **截图纪律**：Railway Variables 默认遮蔽值；**不要**点「显示明文」的眼睛图标再截图。若某张截图意外带出明文，**不要**上传/回传。
4. **本文档内不含任何密钥**：本文所有数据库引用一律只用变量名与类型前缀描述，未出现任何连接串明文。
5. 若你使用 CLI 取证（可选）：`railway login` / `RAILWAY_TOKEN` **不要**写进任何文件、不要贴进聊天；账户 token 用后即删。

> 可选（只读）CLI 佐证，与面板记录互为交叉验证：
> `railway status`（确认已 link）、`railway environment list`、`railway variables --service <svc> --environment <env>`（**输出不要整段贴出**，只摘变量名与类型前缀）、`railway deployment list --service <svc> --environment <env> --json`（只摘 ID / 时间 / 状态 / commit SHA）。
> ⚠️ **不要**执行 `railway up` / `railway redeploy` / `railway run`——这三个都会产生副作用。

---

## §7 本卡不做什么（边界，逐条明确）

| 不做 | 原因 |
|---|---|
| **不碰 Railway 面板**（不改任何设置、不点任何部署按钮） | 本机无凭据（`railway status` → `Unauthorized`、`RAILWAY_TOKEN` 未设），物理不可达；面板变更属用户操作 |
| **不合并 PR #5 / #8**（也不合并 #4/#6/#7） | 交接卡已定：方案 (b) 的 PR #5 保持 OPEN 不合并；本清单不建议合并任何 PR |
| **不碰 `.env*`** | 未修改、未写入任何 `.env` / `.env.production`；仅只读取了 `DATABASE_TYPE` 的键值类型（`postgresql`），未打印其它值 |
| **不跑生产迁移** | 未执行 `alembic upgrade` / `railway run`；本卡任何环节都不应触碰生产数据库 |
| **不创建 `release` 分支** | 属后续卡 RDB-02（**`t_b006a66d`**，当前 blocked/needs_input），且需「林辰二次通知 + 用户在场」，因为该次 push 会触发一次生产部署 |
| 不改 `railway.json` | 方案 (a) 对 `railway.json` 改动量为 **0 行** |
| 不建 staging environment | 属另行拍板项（环境划分在步骤 6 只做取证） |
| 不 push 任何分支到任何远端 | 本卡只产出一份文档 |

---

## §8 边界自证（实跑命令 + 原始输出）

```
$ git rev-parse --show-toplevel
/Volumes/software/new-code/autograph.ai

$ git branch --show-current
develop

$ git ls-remote --heads github release
(无输出)                     # GitHub 侧 release 不存在 —— 与 §0 事实 2 一致

$ git ls-remote --heads origin release
(无输出)                     # Gitee 侧 release 亦不存在（本次补测）

$ git ls-remote --heads github develop
91de2e44bb30c3f12f6d9c5710b72a994ec37841	refs/heads/develop
                             # 与 §0 事实 4 一致，develop tip 未变化

$ git ls-remote --heads github | grep -E 'refs/heads/(main|master)$' ; echo "grep_rc=$?"
grep_rc=1                    # GitHub 侧仍无 main/master

$ git show github/develop:railway.json | grep -n releaseCommand
12:    "releaseCommand": "cd backend && alembic upgrade head",

$ grep -n -o '^DATABASE_TYPE=[a-z]*' backend/.env.production
8:DATABASE_TYPE=postgresql   # 只取类型，未打印任何其它值
$ grep -c -E '^DATABASE_URL=' backend/.env.production
1

$ gh pr view 5 --json number,state,mergedAt --jq '"#5 \(.state) mergedAt=\(.mergedAt)"'
#5 OPEN mergedAt=null
$ gh pr view 8 --json number,state,mergedAt --jq '"#8 \(.state) mergedAt=\(.mergedAt)"'
#8 OPEN mergedAt=null

$ git status --short
(仅 untracked 文档，无 modified tracked 文件，无 .env* 变更)

$ date '+%Y-%m-%d %H:%M:%S %z'
2026-11-05 06:34:22 +0800
```

**未执行**：`railway login` / `railway up` / `railway redeploy` / `railway run` / `alembic upgrade` / `git push` / `gh pr merge` / 任何 `.env*` 写入。

---

## §9 交接给下游

1. **下游卡**：RDB-02（**`t_b006a66d`**，assignee `backend`，当前 blocked/needs_input）——其前置闸门为「林辰二次通知 + 用户在场 + 面板 Trigger Branch 已改为 `release`」。本清单的 **§3 B1 行**即为其闸门 3 的判据。
2. **用户回填后**：把 §3 表整表回传给林辰（或直接贴给凌霄），尤其 **A2（Source）**、**A3（Trigger Branch）**、**A10（判定分支）**、**B1（改 watch 结果）** 四项。
3. **若 A10 判定为 B**：**不要**继续推进，先由指挥官裁决（可能推翻「迁移自动执行」的整个结论）。
4. **若 A2 判定为 Gitee**：RDB-02 的建分支远端改为 `origin`，并需先解决 Gitee `develop` 落后 GitHub 的同步问题（见 §5）。

---

**文档状态**：清单完成，等用户按 §2 执行、按 §3 回填。本卡未做任何面板变更、未创建任何分支、未合并任何 PR、未触碰 `.env*`、未跑迁移。
