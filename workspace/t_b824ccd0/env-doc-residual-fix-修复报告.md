# SEC-ENVDOC-03 · `.env.production` 复制指令文档残留 —— 修复报告

**结论（一句话）**：**零改动**。卡面所指的 3 处缺陷在 `develop@066a990a` 上**均已不存在**，
本卡是**合并时序造成的假阳性（false positive）**，非真实残留。

- 任务：`t_b824ccd0`（SEC-ENVDOC-03）
- 工作分支：`fix/sec-envdoc-03-20261109`（自 `develop@066a990a` 切出，**零提交**，与 develop 完全一致）
- 报告生成时间：2026-11-09

---

## 一、最关键的事实：卡面 grep 跑在了 merge 之前

卡面断言「在 `83c55b9b` 之后全仓搜索仍命中两处」。**实测不成立**。时间线如下：

| 时刻 | 事件 | 证据 |
|---|---|---|
| 11:18:15 | `83c55b9b` 提交，**已把两处 `cp` 与 powers 注释全部改指 `.example`** | `git log -1 --format=%ad 83c55b9b` |
| 11:24:59 | **本卡创建** | `date -r 1794194699` |
| 11:25:17 | 本卡开跑 | `date -r 1794194717` |
| 11:29:46 | 编排方执行 `merge 066a990a`，把 `83c55b9b` 合入 `develop` | `git log -1 --format=%ad 066a990a` |

> ⇒ 卡面 grep 是在 **`develop` 尚未包含 `83c55b9b`** 时跑的。
> 当时 `develop` 停在 `c4f4ed12`（`83c55b9b` 的**父提交**），因此命中的是**修复前**的状态，
> 却被误记为「`83c55b9b` 之后」的残留。

**修复前 vs 修复后（同一批文件，逐版本 grep -c 实证）**：

```
=== 修复前 develop@c4f4ed12（= 83c55b9b 的父提交）===
docs/deployment/production-environment-setup.md -> 1 occurrence(s)
docs/deployment/crawler-gray-release-guide.md   -> 1 occurrence(s)

=== 83c55b9b ===
docs/deployment/production-environment-setup.md -> 0 occurrence(s)
docs/deployment/crawler-gray-release-guide.md   -> 0 occurrence(s)

=== develop HEAD 066a990a ===
docs/deployment/production-environment-setup.md -> 0 occurrence(s)
docs/deployment/crawler-gray-release-guide.md   -> 0 occurrence(s)
```

⇒ `83c55b9b` 一次就把**全部**目标行修干净了，不存在「只改了其中一处」。

### 1.1 顺带纠偏：卡面「各有两处」本身也不成立

卡面称「`production-environment-setup.md` 与 `crawler-gray-release-guide.md` **各有两处**
`cp backend/.env.production␣backend/.env`（␣ = 单个空格；此处刻意不写成可被 grep 命中的连写形态），上一批只改了其中一处」。

实测（`git show c4f4ed12:<file> | grep -c`）两文件在修复前**各只有 1 处**，且均已被 `83c55b9b` 修掉。
`production-environment-setup.md` 的「两处」很可能是把 `cp .env.example .env`（第 24 行，**指向仓库根真实存在的** `.env.example`，无需改）也算进去了。

---

## 二、验收标准逐条对照

| # | 验收标准 | 结论 | 证据 |
|---|---|---|---|
| 1 | `production-environment-setup.md` 第 20 行那处改为 `cp backend/.env.production.example backend/.env` | ✅ 已满足 | 当前该 `cp` 在**第 21 行**（`83c55b9b` 插入了解释注释，行号由 20 顺延到 21）：`cp backend/.env.production.example backend/.env`。<br>第 20 行现为注释 `# backend/.env.production 已解除 git 跟踪，仓库里不存在该文件）`，属说明文字、非可执行指令 |
| 2 | `crawler-gray-release-guide.md` 第 255 行那处改为 `.example` | ✅ 已满足 | `sed -n '255p'` → `cp backend/.env.production.example backend/.env`（行号与卡面完全一致） |
| 3 | 复跑 grep ⇒ 零命中（`.md/.sh/.bat/.py/.yml`） | ⚠️ **见第四节**：可执行文件**零命中**，但全仓仍有 **3 行**命中，全部落在历史报告的非可执行表格中 | 见第四节 |
| 4 | `powers/.../deployment.md:409` 注释改为 `# backend/.env.production.example` | ✅ 已满足 | `sed -n '409p'` 逐字节 `od -c` 确认 = `# backend/.env.production.example（入库的去敏模板来源）` |
| 5 | 提交只含上述 3 个 md 文件 | ✅ 满足（**空提交面**） | 3 个文件 `git diff develop` **零差异** ⇒ 无任何内容需要提交；未执行 `git add .` / `-A` / `commit -a` |
| 6 | 交接文档落盘 | ✅ | 本文件 |

### 2.1 补充审计：全仓「可执行指令」层面确认干净

```bash
# 在 develop@066a990a 上，排除 workspace/ 与历史 handoff/design/qa 文档：
git grep -n -E '(cp|copy /Y)[[:space:]]+[^[:space:]]*\.env\.production([[:space:]]|$)' 066a990a \
  -- . ':(exclude)workspace' ':(exclude)docs/design' ':(exclude)docs/handoff' ':(exclude)docs/qa'
# → rc=1（无匹配）
```

对所有 `docs/` + `powers/` 下的 `.env` 复制指令做全量源文件存在性核验：

| 指令 | 源文件是否存在 |
|---|---|
| `cp backend/.env.production.example backend/.env`（production-environment-setup.md:21） | ✅ `git ls-files` 命中 |
| `cp backend/.env.production.example backend/.env`（crawler-gray-release-guide.md:255） | ✅ 同上 |
| `cp .env.example .env`（production-environment-setup.md:24 / development-setup.md:98,252 / 使用说明.md:132） | ✅ 仓库根 `.env.example` 存在 |
| `cp .env.example .env`（powers/.../POWER.md:81,96） | ✅ 同上 |
| `cp .env.docker .env`（docs/deployment/docker-deployment.md:612） | ❌ **不存在** —— 见第五节附带发现 |

`backend/.env.production` 状态复核（确认本卡未破坏上游成果）：`git ls-files backend/.env.production` → 空（未跟踪）；
`git ls-files backend/.env.production.example` → 命中（模板入库）。

---

## 三、本次改动

**无。** 三个目标文件与 `develop@066a990a` **零差异**：

```bash
git diff develop -- docs/deployment/production-environment-setup.md \
                    docs/deployment/crawler-gray-release-guide.md \
                    powers/autograph-ai-dev-guide/steering/deployment.md
# → 无输出（rc=0）

git log --oneline develop..HEAD
# → 无输出（零提交）
```

分支 `fix/sec-envdoc-03-20261109` 保留（= `develop@066a990a`），**无需合并**；如需清理可直接 `git branch -D`。

> 为什么不做「为了有提交而提交」的空 commit：本卡目标是让文档不再误导读者，该状态已达成；
> 空提交只会给合并带来噪声。若编排方要求留痕，可在该分支上 cherry-pick 本报告，但不建议。

---

## 四、⚠️ 待决策项：验收第 3 条「grep 零命中」的唯一例外

在 `develop@066a990a` 工作区复跑**卡面 body 里那条 grep**（为避免本报告自身制造新的命中，此处不复制其字面模式）：
扫描面 `--include='*.md' --include='*.sh' --include='*.bat' --include='*.py' --include='*.yml' .`，
模式 = 「`cp backend/.env.production` + **单个空格** + `backend/.env`」。

**命中 3 行，全部在同一文件**：

| 文件 | 行 | 内容性质 |
|---|---|---|
| `workspace/t_87242e91/env-ignore-fix-修复报告.md` | 286 | markdown 表格行，记录「`setup_production.sh:32` 当时**未改**，建议改指 `.example`」 |
| 同上 | 288 | 表格行，记录 `production-environment-setup.md:20` 当时**未改** |
| 同上 | 289 | 表格行，记录 `crawler-gray-release-guide.md:255` 当时**未改** |

**这 3 行的性质**：
- 它们是**上一张卡（SEC-ENVIGNORE-01）的历史留痕**，位于 markdown **表格**中，**不是可执行代码块**；
- 其语义是「该处本次未改 ⇒ 建议派单」，恰恰是**指向本卡的上游线索**，而非让读者去执行的指令；
- 三条建议**现已全部兑现**（由 `83c55b9b` 完成）。

**为什么没动它**：
1. 它是**另一个已完成任务的交付物**，改写他人历史记录需授权；
2. 卡面明确「提交只含**上述 3 个** md 文件」⇒ 该文件是**第 4 个文件**，改动即越界。

**⇒ 两个验收条款在此处冲突**（「grep 零命中」 vs 「提交只含 3 个文件」），我按边界优先处理，不动第 4 个文件。

**若需字面零命中，两条路（请编排方择一授意）**：
- **A（推荐，零风险）**：认定第 3 条判据的**意图**为「无可执行指令指向不存在文件」，已达成，本条按通过处理；
- **B**：授权我在 `workspace/t_87242e91/env-ignore-fix-修复报告.md` 的 3 行表格末尾追加状态后缀
  （如 `；✅ 已由 83c55b9b 修复`），保留原文不删除——但这将使提交面变成 4 个文件。

---

## 五、附带发现（未改，供派单参考）

**同类缺陷但不同主题**：`docs/deployment/docker-deployment.md:612`

```bash
cp .env.docker .env
```

实测 `.env.docker` **在仓库中不存在**（`ls` → No such file；`git ls-files .env.docker` → 空），
读者照做会失败——与卡面所修的缺陷**同一病理**，但属 **Docker 部署链路**，不在本卡（`.env.production`）范围内，
且卡面边界要求改动面仅 3 个 md，故**未改**，仅登记。

建议：单独派一张小卡（`SEC-ENVDOC-04`）处理 `docs/deployment/docker-deployment.md:612`，
需先裁定「补一个入库的 `.env.docker.example`」还是「改指已有模板」。

---

## 六、边界遵守自检

| 边界要求 | 状态 |
|---|---|
| 未改 `scripts/setup_production.sh` / `.bat` / `backend/.env.production.example` | ✅ 零改动（`git status` 无相关条目） |
| 未回退 `.gitignore` 改动 | ✅ 未触碰 |
| 未把 `backend/.env.production` 加回 git | ✅ `git ls-files` 仍为空 |
| 未改 `frontend/.env.production` | ✅ 未触碰 |
| 未改 `scripts/setup_production.sh` 的 `sed -i` 写法 | ✅ 未触碰 |
| 未执行 `git add .` / `git add -A` / `git commit -a` | ✅ 一次都没执行 |
| 未动其他 worktree（autograph-pricing 等） | ✅ 仅在主仓 `/Volumes/software/new-code/autograph.ai` 操作 |

## 七、风险 / 未做项

1. **本卡零改动**：若编排方期望「有 diff 才叫完成」，请以本报告第一、二节作为「已达成」的替代证据；
   核心风险是**重复派单**——该缺陷已被 `83c55b9b` 关闭，再派人做同一件事会得到同样的空结果。
2. **第 3 条验收的字面例外**：见第四节，需编排方择 A/B。
3. **`docs/deployment/docker-deployment.md:612`**：见第五节，同类缺陷未修。
4. `crawler-gray-release-guide.md` 的 §4.1 三个代码块之间存在**目录上下文不一致**（第 2 块 `cd backend`，
   第 3 块又用 `backend/...` 相对路径）。按 **markdown 代码块各自独立执行**的惯例不构成缺陷，
   属**既有风格问题**，非本卡引入，未改。
