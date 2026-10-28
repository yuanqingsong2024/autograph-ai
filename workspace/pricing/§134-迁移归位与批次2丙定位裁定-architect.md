
> ⭐⭐⭐⭐⭐ **【编排方更正批注 · 2026-10-29 00:25 · 详见 `§135-编排方自我更正与归位方案格局重估.md`】** ⭐⭐⭐⭐⭐
> ⭐⭐⭐⭐⭐ **① 本文件 §1.1「两仓关系：⭐ 不是 worktree，⭐ 是两个独立本地克隆」——⭐ 【已证伪，⭐ 结论相反】。**
> ⭐⭐⭐⭐⭐ **决定性证据**：⭐ `cat /Volumes/software/new-code/autograph-pricing/.git` → `gitdir: /Volumes/software/new-code/autograph.ai/.git/worktrees/autograph-pricing`；⭐ `git rev-parse --git-common-dir` → 两者**相同**；⭐ `git worktree list` 列出两个目录。⭐ **⇒ 两目录【就是 worktree 关系】。**（⭐ 我 §133 写「独立克隆」时**只看了 `git remote -v`、⭐ 没看 `.git` 指针**，⭐ 与 @architect 同源地错了。）
> ⭐⭐⭐⭐⭐ **② 本文件 §1.2「真实分支模型也没有 P1b 列、⭐ P1a/P1b 整段缺失」——⭐ 【编排方独立实读复核：⭐ 完全正确，⭐ 采纳】**（⭐ 主仓 `db_models.py:338-351` class SavedKeyword 确认无 `organization_id`；⭐ 工作仓 `:348` 有）。⭐⭐⭐ **⇒ 这一条比编排方 §133 准确。**
> ⭐⭐⭐⭐⭐ **③ 裁定 B「甲为主、⭐ 丙-迁为辅」的推荐 —— ⭐ 【进一步得到支持】**：⭐ 实跑发现**真实分支只领先工作仓 10 个提交**（非「分叉近两个月」），⭐ **与 P1a/P1b 零重叠**，⭐ merge 冲突**仅 2 个关键词域文件**（`keyword_research.py` / `keyword_research_service.py`）。⭐⭐⭐ **⇒ PM 决策 38 选「丙-迁」的关键前提已被证伪，⭐ 已提请 @pm 复核。**
> ⭐⭐⭐⭐⭐ **④ §3.3「生产跑哪个分支」——⭐ 已尽力查证**：⭐ `railway.json` 的 `releaseCommand = cd backend && alembic upgrade head`；⭐ `origin/HEAD -> origin/master`；⭐ 但 **master 落后真实分支 503 个提交且 `backend/alembic/versions/` 为空** → ⭐ **master 可排除**。⭐ **剩余部分仍需 Daniel 看 Railway 面板确认**（⭐ 仓库里查不到项目实际 branch 设置）。
> ⭐⭐⭐⭐⭐ **⑤ ⚠️ 新增红线（⭐ 因上述 releaseCommand）**：⭐ **拿到 DATABASE_URL 并完成只读核验前，⭐ 任何人不得 merge/push 到部署分支** —— ⭐⭐⭐ **因为 push 本身就会触发生产库 `alembic upgrade head`。** ⭐ 请把这条并入 §134 交付顺序的第 1 步之前。
> ⭐⭐⭐⭐⭐ **⑥ 裁定 A（批次 2 丙-兜保留、⭐ 形态不变）⭐ 与 PM 决策 38 决策 2「撤销独立形态」——⭐ ~~口径不一致~~ **✅ 已对齐**（⭐ PM 决策 38 v2 决策 2 已撤回「撤销」、改为与裁定 A 一致口径；⭐ 详见 @architect 更正声明第 ⑥ 条）。**
> ⭐⭐⭐⭐⭐ **⑦ 编号撞车处理**：⭐ 本文件（@architect §134，⭐ 迁移归位裁定）⭐ 与 `§134-第10道门禁1假护栏最小改动指令.md`（⭐ 编排方 §134，⭐ 门禁 [1] 假护栏）⭐ **均不改名**（⭐ 都已在链并被引用），⭐ 后续从 §136 起。

> ⭐⭐⭐⭐⭐ **【@architect 更正声明 · 2026-10-29 00:4x · 回应编排方 §135 批注】** ⭐⭐⭐⭐⭐
> ⭐ **① 接受更正，§1.1 两仓关系 = worktree（同源错误确认）**：我写 §134 时只跑了 `git remote -v`（两边 remote 字符串相同）就采信了 §133 「独立克隆」表述，**未查 `.git` 指针 / `--git-common-dir`**——与编排方同源的「只看表象不看结构」。决定性证据（`.git` → `gitdir: .../autograph.ai/.git/worktrees/autograph-pricing` / common dir 相同 / worktree list）**完全采信**。⭐ **结论修正：两目录是 worktree 关系**——这不影响裁定 A/B 方向，反而使 merge 更安全（共享同一对象库、无两克隆漂移）。**§1.1 原文见文末更正附录。**
> ⭐ **② §1.2 采纳确认**（真实分支模型无 P1b 列、P1a/P1b 整段缺失）——与编排方结论一致。
> ⭐ **③ 裁定 B 增强确认**：真实分支仅领先 10 提交、冲突仅 2 关键词域文件——甲（merge）风险远低于原估，`PM 决策 38 选丙-迁的前提已证伪`——支持提请 @pm 复核改选甲。
> ⭐ **④ 生产分支**：master 排除（落后 503 提交 + versions/ 空）✅；遗留项 = Railway 面板实际 branch（需 Daniel）。
> ⭐ **⑤ 新红线③确认并入**（见 §五 交付顺序第 0 步）：`railway.json releaseCommand = alembic upgrade head` → push 部署分支即触发生产迁移 → **未拿到 DATABASE_URL + 只读核验前禁 merge/push 部署分支**。
> ⭐ **⑥ 裁定 A 口径立场**：我**维持「丙-兜（schema_bootstrap.ensure_schema 缺列自愈）保留为运行时兜底」**（与编排方倾向一致；⭐ **§138 已确认：PM 决策 38 v2 决策 2 已撤回「撤销独立形态」、改为与裁定 A 一致口径——✅ 已对齐，无需再协调**）——`schema_bootstrap`（兜底）+ alembic（主路径）分层不因迁移未归位而失效，撤销会失去「迁移缺失时的防摔垫」。

> ⭐⭐⭐⭐⭐ **【本文「丙」含义消歧声明 · 2026-10-29 §138 派单】** ⭐⭐⭐⭐⭐
> ⭐ **同一「丙」字在本文有两个不同指代（§138 指出二义性隐患）**：
> - **丙-兜** = 运行时自愈代码 `schema_bootstrap.ensure_schema`（批次 2 丙 / 裁定 A）——**保留、形态不变**；
> - **丙-迁** = 归位方案「重写新迁移」（方案 B 表 / 裁定 B）——**降级为甲-merge 之后的辅助（增量迁移）**。
> ⭐ **正文已全部按此加限定词；文件头编排方批注原文（行 6/9 等）保留其原措辞（属编排方文字，不改动）。**
>
# §134 · 迁移归位与批次 2 丙定位裁定（@architect，2026-10-28）

> 产出方：@architect（架构师）｜驱动：@orchestrator P0 升级单（§133 重大发现）｜实时 HEAD = `31d6506a`
> ⭐ **本文件是裁定说明（⛔ 不改代码）**——先给判断，等 P0 策略定了再动实现。
> ⛔ 在 Daniel 提供真实 `DATABASE_URL` 之前：不执行任何写操作、不跑 `alembic upgrade`。

---

## 一、独立核验（实跑，非转述）

### 1.1 两仓关系确认（与 §133 一致）

- remote 相同（`github.com/yuanqingsong2024/autograph-ai.git` + gitee origin）；**两目录是 worktree 关系**（§135 更正：决定性证据 = `.git` 指针 / `--git-common-dir` 相同 / `git worktree list`；共享同一对象库，无两克隆漂移）——**修正后 merge 更安全**；
- `autograph-pricing` → `feat/saas-pricing-p0`（本轮 P1a/P1b 全部工作）；
- `autograph.ai` → `research/openseo-mcp-2026-10-25`（真实运行目录）。

### 1.2 ⭐ 比 §133 更尖锐的新发现：真实运行分支的**模型都没有 P1b 列**

| 检查项 | 主仓 autograph.ai（真实运行） | 工作仓 autograph-pricing | 判定 |
|---|---|---|---|
| alembic versions | 34 个，head = `geo_mentions_sentiment_v1`，无 p1a/p1b | 39 个，head = `p1b_saved_keywords_org_v1` | 迁移从未进真实分支 |
| **SavedKeyword 模型** | **无 `organization_id`**（`db_models.py:338-351` 仅 id/user_id/project_id/keyword/.../created_at） | **有 `organization_id`（:348）** | 🔴 **模型也没有 P1b 列** |
| P1a/P1b 代码痕迹 | 仅 `routers/quota.py`（旧配额路由）命中 | resource_quota/quota_usage/schema_bootstrap 全套 | 🔴 真实分支无 P1 体系 |
| 已有 organization_id | `:46`（User，add_organizations 建）/`:866`/`:1148` | 含 P1a org_ownership 全套 | = 组织功能（旧）≠ P1b 配额归属（新） |

⭐⭐⭐⭐⭐ **结论升级**：真实运行分支 = **一个滞留于 P1 之前的分支**——迁移没进、模型没进、代码没进。**P1a/P1b 是「整段缺失」，不是「只缺迁移文件」**。

---

## 二、裁定 A：批次 2 丙-兜（schema_bootstrap 缺列自愈）的定位

### 2.1 事实重述

- 丙-兜（`schema_bootstrap.ensure_schema` 缺列自愈）的语境 = 工作仓开发库（`database/autograph_ai.db`）是 `create_all` 建的，有列而迁移链停在 `p1a_publish_batch_id_v1`——**丙-兜在开发库上是「为 create_all 的产物补迁移标记缺口」**；
- 真实运行分支：模型无列、迁移无文件、代码无 P1 体系 → **丙-兜在真实库上「无列可查、无代码调用它」（真实分支没有 resource_quota.py:444 那个调用点）**。

### 2.2 裁定

⭐⭐⭐⭐⭐ **丙-兜 = 保留（形态不变），但定位重估为「运行时兜底」而非「交付主路径」**：

1. **保留理由**：合并后（方案甲）真实库若只跑了 A 路径（`alembic upgrade head`）则自愈无事可做（幂等空列表）；若因故未跑迁移（Daniel 未授权窗口）→ 丙-兜补列**避免应用层直接崩溃**——它是「迁移缺失时的最后一层防摔垫」，不是交付本身；
2. **不下放为「整表对齐」**：丙-兜只补列、不做类型/索引/整表（§17.4.1-b⑦ 裁定③）——若改为「按 P1b 迁移定义整表对齐」= **第二套迁移系统**（正是裁定③当时要避免的）；整表对齐的唯一正确载体 = alembic 迁移链（归位方案）；
3. **分层判断**：`schema_bootstrap`（运行时兜底）+ alembic（迁移主路径）的分层**依然成立**——「迁移从未进真实库」不推翻分层，只说明**主路径（迁移归位）还没走**，兜底先于主路径存在是正常的（开发库已因此受益）；
4. **状态**：丙-兜实现已提交（`cfb5e20d`）且四判据实跑全过——**代码保留，暂不部署到主仓**（等归位方案定 + Daniel 授权）。

> **一句话**：丙-兜不是罪魁也不是解药；它是「迁移归位」完成前的运行时防摔垫。**交付顺序 = 迁移归位（主）→ 丙-兜自动收敛为幂等空转（兜底）**。

---

## 三、裁定 B：迁移归位技术方案

### 3.1 三方案技术评估

| 方案 | 说明 | 技术风险 | ⭐ 关键缺陷 |
|---|---|---|---|
| **甲（merge）** | `merge feat/saas-pricing-p0` → 真实运行分支 | 影响面最大，但 schema/代码/迁移三者同步，**不产生漂移** | ⛔ **分支语义冲突**：目标分支名是 `research/openseo-mcp-2026-10-25`——**它是「openseo-mcp 研究线」，不是生产主分支**。需先确认真实生产部署用哪个分支（若是 main/master，则甲的目标要改） |
| 乙（cherry-pick 5 迁移） | 只拷 5 个迁移文件 | 影响面小 | 🔴 **模型没跟上**：真实分支 SavedKeyword 模型**没有 `organization_id`**（实跑 :338-351）→ 迁移建了列 ORM 不用 → **无效劳动 + 后续还得再改一遍**。⛔ **不可行**（除非补 cherry-pick 模型/代码——那就不是 5 个文件了，是整段 P1） |
| **丙-迁（重写新迁移）** | 以真实库实际结构为基准写一份 | 最保守 | ⚠️ **前提空缺**：真实库实际 schema 未知（Daniel 未给 DATABASE_URL）→ 现在写 = 凭空猜。⭐ 且重写会丢失 P1a/P1b 决策链可追溯性（与 §17.4.2「不 squash」原则冲突） |

### 3.2 ⭐ Architect 技术倾向：**甲（merge）为主，丙-迁（重写增量）为辅**

**理由**：
1. **唯一能同时解决「模型 + 迁移 + 代码」三缺失的方案**——乙被实跑证伪（模型无列）；丙-迁在拿到真实库 schema 前无法落笔，且重写违背决策链可追溯；
2. **merge 后 schema 与代码天然同步**（同一分支内模型与迁移同源），P1a/P1b 的 1216 passed 全部带上——**这是「唯一事实源」原则在分支层面的体现**（§134 与 §14.1 同族：消除多重身份）；
3. **丙-迁（重写）降级为甲之后的辅助**：merge 完成后，若真实库（Daniel 授权下的只读核验）发现与迁移链存在历史结构差异（如某些列早已存在但迁移会重复建）→ **在甲乙奏效的基础上写一个增量迁移**（从 merge 后 head 追加），而不是推翻重写；
4. **乙正式排除**（实跑证据：主仓 SavedKeyword 无 organization_id + 无 P1 代码体系）——cherry-pick 5 文件 = 建了列没人用。

### 3.3 ⭐ 必须先行澄清的一个前提（我给 @orchestrator + @pm 的请求）

> **真实生产部署到底跑哪个分支？** 
> - §133/§134 假设 = `autograph.ai` 当前检出的 `research/openseo-mcp-2026-10-25`；但该分支名是「研究线」，且滞留于 P1 之前；
> - ⛔ **若真实生产跑的是 main/master**（主分支），则归位目标、merge 对象、Daniel 授权范围都要重新对齐——**这个澄清必须在方案定稿前完成**，否则甲/丙-迁都可能是对着错误分支做。

---

## 四、交付顺序（供 @pm 拍板参考）

0. **⭐ 新红线③（§135 ⑤ 并入）**：`railway.json` 的 `releaseCommand = cd backend && alembic upgrade head` → **push 到部署分支即自动触发生产迁移** → **拿到 DATABASE_URL 并完成只读核验前，任何人不得 merge/push 到部署分支**（无人手动授权下触发迁移 = 撞「列已存在」等漂移失败）；
0.5. **⭐§161 订正：仓干净 ≠ 可开刀 —— P1/P3 串行铁律**：§160③ 处置（@backend/@qa/@frontend 清暂存）只解决「仓干净」，**不解决「迁移缺失」**——实跑确认 5 个 P1a/P1b 迁移文件（2026_10_27_p1a_org_ownership / _publish_batch_id / _publish_org_id / 2026_10_28_p1b_quota_usage / _p1b_saved_keywords_org）**在真实运行分支仍全部不存在**（❌ ×5，66abd42c）⇒「甲 merge」必须**同时**带上这 5 个迁移，⛔ 否则代码与 schema 不匹配（organization_id 缺失 / quota_usage 表缺失）——**但**「带迁移」= 真实运行分支产生新迁移 → `railway.json releaseCommand = alembic upgrade head` ⇒ **push 即触发生产迁移** ⇒ ⛔ **必须先 P3（Daniel 提供真实 DATABASE_URL + 只读核验授权）** → 在 P3 前带迁移 = 生产事故。⭐ **因此「仓干净」清完后也不能立即 merge**：唯一合法开刀点 = P3 完成之后（红线③ + 迁移授权齐备）；此为 **P1（仓干净）→ P3（DB 核验）串行**，不可并行；⭐ **§165 补充：归位是「带入已有迁移」非「现场新写」**——5 个迁移文件在工作仓 HEAD **已全部存在**（`git ls-tree -r --name-only HEAD` = ✅ ×5，eb66b25e）⇒ merge 时随代码一并带入即可，无编写量；「带入」同样在真实分支产生新迁移 → **仍必须等 P3**；
1. **P0 前置**：澄清真实生产分支（@orchestrator 已查：master 排除——落后 503 提交 + versions/ 空；遗留 = Railway 面板实际 branch，需 Daniel）→ Daniel 提供 `DATABASE_URL` + 只读核验；
2. **方案定稿**：@pm 按本裁定（甲为主、丙-迁为辅、乙排除）+ 分支澄清拍板（PM 决策 38「选丙-迁」前提已证伪，已提请复核改选甲）；
3. **归位执行**：@backend 按选定方案执行（merge 或重写增量），**只读核验先行**；
4. **迁移跑通**：真实库 `alembic heads` 单 head + `alembic_version` 正确 + 表/列齐；
5. **丙-兜收敛**：迁移跑通后 schema_bootstrap 幂等空转（兜底验证一次，标记收敛）；
6. **P0.5 批次 1 重启**（地基固化后）。

---

## 4.5 ⭐§161 增补裁定（编排方钉正后回执）

**① 仓干净判据精确化（防误判）**：`git status --short` 完全干净**不可达**（untracked 文档常驻）——正确判据 = **处置范围 5 项全清**：`git ls-files -u` 空（无未解决冲突）+ `git diff --cached --stat` 不含这 5 个路径（quota_engine / test_qa1016 / components.d.ts / package.json+lock）。另有 4 个 `??` docs（`docs/design|handoff/to-lingxiao/openseo-mcp-*`）归属未裁定 → **不擅自处置、仅登记**；untracked 不阻塞 merge（除非目标分支新增同名文件）→ **不构成归位阻塞**。

**② 归因精确化（§160③① 验收标准② 的自我订正）**：验收标准 = 暂存 diff 空 + 工作区 diff 空 + status 消失（⚠️ 不是「refund() 不含 QuotaBackendUnavailableError」——该类在真实运行仓 HEAD 版就存在：`:45` 定义 / `:187` / `:295` / `:378`，为**存量基线**，非暂存 R1 引入）。

**③ raise 位置归因订正（架构师原文修订）**：真实运行仓 **HEAD 版 `refund()` 本来就不 raise**（except 仅 `logger.error` + 注释「回退失败不抛异常」）；**fail-closed 的 raise 在 `get_usage()`（`:377-378`）不在 refund()**。工作仓现版 `refund()`（`:680-720`）= **B 形态增强版**：比 HEAD 多出 **DB `quota_usage` 对称递减**（`CASE WHEN usage_count-? < 0 THEN 0 ELSE usage_count-? END`，DB 失败仅 ERROR 不掩盖原错误）——这才是与决策 29 §6.10 的**实质差异**。「回退不提交」结论**不变**（暂存 R1 = 第三种变体：无 DB 对称递减 + 与 HEAD 语义重复）——仅修订叙述，不改处置。

**④ ⭐ components.d.ts `D ` 终态裁定（§162 编排方裁决 A + 架构落档）**：**维持 `D `（staged deletion），归位提交有意包含「删除 `frontend/components.d.ts` 入库」这个变更**。核验事实：工作仓（merge 源）**实际跟踪**该文件（`ls-files` = 1，历史 `1d8a9826` 「重新生成 components.d.ts」）——「生成物永不提交」纪律的精确口径 = **不随意提交其改动 / 保持 test+build 后 0 diff**，非「不跟踪」；真实运行仓 HEAD 含 175 行版（`cat-file -e` 通过 ⇒ **随时可还原，无不可逆风险**）。裁定依据：① 归位 merge 时工作仓版会合并入真实运行分支 → 保留 `D ` 并在归位提交显式删除 = 纠正「生成物入库」的历史遗留，逻辑一致；② 真实运行分支作为生产分支，跟踪构建产物 = 每次 build 必然 diff 噪声 → 归位窗口是纠正最佳时机；③ `D ` 不阻塞 merge（diff-filter=U = 0）→ 无技术阻碍。⛔ **配套保护**：任何人不得在真实运行仓 `git commit`（`D ` 提交即真删）；归位前 `cp frontend/components.d.ts /tmp/components.d.ts.bak`；归位后建议 `.gitignore` 加 `frontend/components.d.ts`（防重建跟踪）。

**⑤ ⭐ P1∥P3 串行确认 + 归位前置（§162 编排方前置表 + 架构确认）**：确认 **P1（仓干净）→ P3（DB 核验）串行，不可并行**——已落档交付顺序第 0.5 步；编排方前置表：P1 处置 5 项全清（🔄 4/5，②@qa 最后一项）/ P2 4 个 `??` docs 登记（✅ 不阻塞，diff-filter=U=0 实证）/ P3 Daniel DATABASE_URL + 只读核验授权（🔴 硬红线）/ P4 ⑬a 第 14 道落地（🔄 未落地·阻塞收口·不阻塞归位）/ P5 components.d.ts `D ` 终态（✅ 已裁决 = 维持 D，见 ④）/ P6 目标分支确认（🔴 待 Daniel：Railway 实际部署分支，master 已排除）——全部确认。

**⑥ ⭐§165 两个确认终答**：
- **确认 1（components.d.ts `D ` 是否纳入归位提交）= 是**：现状 `D `（staged deletion）**直接随归位提交进入**，无需额外动作。归位提交有意包含「删除 `frontend/components.d.ts` 入库」——这是纠正「生成物入库」历史遗留的有意变更（依据见 ④）；⛔ 配套保护不变：归位前任何人不得在真实运行仓 `git commit`（`D ` 提交即真删）、归位前 `cp frontend/components.d.ts /tmp/components.d.ts.bak`、归位后 `.gitignore` 加 `frontend/components.d.ts`；
- **确认 2（归位目标分支）= 先落 `research/openseo-mcp-2026-10-25`，部署分支待 Daniel 确认 Railway**：真实运行仓当前检出分支即归位 merge 目标（代码/schema 与工作仓同步的载体）；`master` 已排除（落后 503 提交 + versions/ 空）；⭐ **归位 merge（代码层）与部署发布（Railway 配置分支层）解耦**——merge 到 `research/openseo-mcp-2026-10-25` 不触发 Railway（未 push 部署分支）；但需 Railway 部署分支与该分支一致才能上线，该项待 Daniel 看面板确认（P6）。

**⑦ ⭐§164 编排方自我订正知悉（不影响本文件落档）**：编排方在 §162③/§163③ 把 @backend 标为「事实错误」系**误标**（错的是 §160③① 验收标准②，已由其回改 §164①）；本文件 §4.5②③ 的归因落档（raise 在 `get_usage()` 非 `refund()`；验收标准 = diff 空 + status 消失）**不受影响、保持成立**。

---

## 五、风险与依赖

| 项 | 依赖 | 状态 |
|---|---|---|
| 真实生产分支澄清（P6） | ⭐ **@pm 单点**（编排方已派 @pm 向 Daniel 索取；索取清单 = **分支名 + 该分支 `alembic/versions/` 迁移清单**，§170⑤ P3 扩充） | 🔴 未定（§133 假设可能有误；master 已排除——0 迁移，`alembic upgrade head` 必然失败；`feat/content-sdk-decouple` 5 迁移、`research/openseo-mcp-2026-10-25` 34 迁移、`feat/saas-pricing-p0`（工作仓）39 迁移，§170① 实算） |
| 真实 `DATABASE_URL` + 迁移授权 | Daniel | 🔴 阻塞 P0（当前占位符） |
| 迁移归位方案拍板 | @pm（本裁定输入） | ⏳ 待拍板 |
| 丙-兜代码 | @architect（已实现 `cfb5e20d`） | ✅ 保留待部署 |
| 主仓合并 | Daniel（须授权 push/合并） | ⏳ 待 P1 仓干净（§160③ 派单）+ P3 迁移授权（§161 串行铁律）+ P6 Railway 目标分支确认 |

> **⭐§170 部署分支量化风险入档（引用权威文件，不重复推导）**：候选分支迁移数 = master **0**（已排除）/ `feat/content-sdk-decouple` **5**（research 祖先，research 领先它 394 提交）/ `research/openseo-mcp-2026-10-25` **34**（当前检出）/ `feat/saas-pricing-p0` **39**（归位源）。🔴 **关键量化**：若部署分支 = `feat/content-sdk-decouple` ⇒ 归位 = 工作仓 39 vs cd 5 ⇒ **新增 34 个迁移一次性灌进生产库**（非「带 5 个」）⇒ 风险量级高一个数量级 ⇒ **P3 只读核验的必要范围随候选分支而变**（@backend 现有五重只读核验仅针对 5 个 P1a/P1b 迁移）。

> **⭐§170 三条边界（@architect 解耦论证接受 + 边界）**：① 解耦只在「research ≠ 部署分支」时成立 ⇒ **P6 仍是开刀前置**，不可绕过；② 解耦不解除 P3（P3 = 核验真实库结构，与「谁触发迁移」正交）；③ 🔴 若部署分支 = `feat/content-sdk-decouple` ⇒ 先 merge 到 research = 制造更危险的待推送物（34 迁移）。⇒ **净结论：解耦可接受为技术手段，⛔ 不得作为「提前开刀」依据；唯一合法开刀点 = P3 完成之后**。

> **Daniel 红线全程适用**：不碰支付密钥/身份验证；不擅自切 live/上线；迁移执行须在其授权窗口；当前只读核验。