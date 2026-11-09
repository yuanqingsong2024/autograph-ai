# SEC-ENVIGNORE-01 修复报告 · `.env.production` 解除 git 跟踪并补 `.gitignore` 规则

- **任务**：SEC-ENVIGNORE-01（kanban `t_87242e91`）
- **执行人**：@backend（雷霆）
- **仓库**：`/Volumes/software/new-code/autograph.ai`
- **基线**：`develop` = `05362f5d`
- **分支**：`fix/sec-envignore-01-20261109`（基于 `develop` = `05362f5d`）→ **已由编排方合并进 develop**
  （merge commit `e42abceb`；`develop` HEAD = `3fccde99`）
- **日期**：2026-11-09

---

## 一、结论（一句话）

`backend/.env.production` 已**解除 git 跟踪**（工作区文件保留、内容零改动）、`.gitignore` 已补
`.env.production` 及同族规则且经**双向鉴别力**验证；`backend/.env.production.example` 已重写为
**全占位符去敏模板**（五道占位符门全过）。**历史上从未提交过真实凭据，无需轮换任何密钥。**

---

## 二、编排方既有事实的复核结论（逐条）

| # | 编排方结论 | 本次复核 | 证据 |
|---|---|---|---|
| 1 | 该文件当前被 git 跟踪 | ✅ 成立（改动前） | `git ls-files --error-unmatch` rc=0，输出 `backend/.env.production` |
| 2 | 未被任何 ignore 规则命中 | ✅ 成立（改动前） | `git check-ignore -v` rc=1（无输出） |
| 3 | `.gitignore` 缺 `.env.production` | ✅ 成立（改动前） | 原 env 段仅 5 行：`.env` / `.env.local` / `.env.development.local` / `.env.test.local` / `.env.production.local` |
| 4 | 内容全是模板占位符，历史无真实凭据 | ✅ 成立 | 见下方「§3.1 真实字节取证」 |
| 5 | 仅在 `818c7395` 被加入过 | ✅ 成立 | `git log --follow` 仅一条记录 |

> ⚠️ **取证补充（编排方原文用词与磁盘真实字节不同，此处按真实字节为准）**：
> 编排方描述为「host=`host`、user=`username`、口令 8 位=`password`」。
> 实测 `git show HEAD:backend/.env.production | sed -n '11p' | od -c` 的**真实字节**为
> `postgresql://username:` + 8 位口令 + `@host:5432/autograph`
> —— 口径一致（user=username、口令=password 8 位、主机=host）。
> ⚠️ 另注：工具输出层会把这类凭据样串显示为 `***`，**`od -c` 是唯一可靠的字节取证手段**。
> （本报告刻意不写出该 DSN 的完整字面量 —— 报告本身也会被仓库的凭据扫描器扫到。）

---

## 三、改动摘要

### 3.1 解除跟踪（`git rm --cached`，工作区文件保留）

```
$ git rm --cached backend/.env.production
rm 'backend/.env.production'
```

**内容零改动的硬证据**：

```
$ git show HEAD:backend/.env.production > /tmp/orig_env_prod
$ diff /tmp/orig_env_prod backend/.env.production && echo "内容完全一致"
内容完全一致（未修改）
$ md5 -q /tmp/orig_env_prod  → 1a0fe73974026a14182423148a26e294
$ md5 -q backend/.env.production → 1a0fe73974026a14182423148a26e294
```

⇒ 解除跟踪 ≠ 改内容，本项**未触碰**该文件任何字节。

### 3.2 `.gitignore` 新增规则

```diff
 # Environment Variables
 .env
 .env.local
 .env.development.local
 .env.test.local
 .env.production.local
+
+# 环境专用 env 文件（后缀规则对任意目录生效）
+# ⚠️ backend/.env.production 原先【被跟踪】且未被任何 ignore 规则命中
+#    ⇒ 未来有人往里填入真实生产凭据后 `git add .` 会直接误提交。
+#    SEC-ENVIGNORE-01 已把它解除跟踪（git rm --cached，工作区文件保留）。
+#    去敏模板请用 backend/.env.production.example（未忽略，照常入库）。
+# ⚠️ frontend/.env.production 已被跟踪（Vite 构建配置，只含公开的 VITE_* 变量，
+#    不含凭据）；.gitignore 只对【未跟踪】文件生效 ⇒ 该文件仍照常入库，构建行为不变。
+#    下方显式反向解除，避免它将来被误删后无法重新入库。
+.env.production
+.env.development
+.env.test
+.env.staging
+
+# 反向解除：frontend/.env.production 是入库的 Vite 构建配置（非凭据文件）
+!frontend/.env.production
```

**三点设计说明**：

1. **用后缀形式 `.env.production` 而非 `/backend/.env.production`**
   —— gitignore 无路径前缀的模式对**任意目录**同名文件生效 ⇒ `backend/.env.production`、
   `frontend/.env.production` 等**全部**被覆盖，杜绝「换个目录就绕过」的漏网。
2. **同族补齐** `.env.development` / `.env.test` / `.env.staging`
   —— 原规则集只覆盖了 `.local` 后缀，同族的环境专用文件全部漏网。
3. **显式反向解除 `!frontend/.env.production`**
   —— `frontend/.env.production` 是**入库的** Vite 构建配置（只含公开的 `VITE_*` 变量，
   实测无任何凭据），且 `frontend/playwright.config.ts:22` 的注释明确依赖它
   （「显式覆盖 `.env.production` 中的 `VITE_API_BASE_URL`」）。
   `.gitignore` 只对**未跟踪**文件生效 ⇒ 它今天仍照常入库、构建行为不变；
   但若将来有人误删该文件，没有反向解除就**再也加不回来**。故显式写一行反向规则。

### 3.3 `backend/.env.production.example` 重写为去敏模板

该文件**原已存在**（`git ls-files` 命中，引入于 `c5927185`「feat(deploy): Vercel 前端 + Railway 后端部署配置」），
且 `docs/DEPLOYMENT.md:304` 已把它登记为「后端生产环境变量模板」。
⇒ 按任务书「**或复用已有 `.example` 约定**」的口径，**复用并重写**该文件，**未新建**同名/异名副本
（避免出现两份"生产模板"造成新的口径分裂）。

**原文件的占位符不合规**（对照编排方铁律）：

| 原值 | 问题 |
|---|---|
| 原值含 `postgres` 作为用户名、`<host>` / `<your-...>` 形态的密钥位 | `postgres` 是**真实形态的用户名**；`<host>` 首字符是 `<` 不是字母 |
| `<your-32-plus-character-random-key>` / `<your-random-key>` | 首字符 `<` 不是字母 |
| `<your-dashscope-api-key>` | 同上 |

**重写后**：全部凭据位改为 `placeholder_` 前缀、首字符为字母；并把 `backend/.env.production`
的 **78 个环境变量全覆盖**（原文件只覆盖 18 个，缺 Redis/MinIO/OAuth/采集/监控/性能/备份等大段）。

---

## 四、验收标准逐条对照

| # | 验收标准 | 状态 | 验证方式与实测输出 |
|---|---|---|---|
| 1 | `.gitignore` 新增 `.env.production` 规则 | ✅ | `git check-ignore -v backend/.env.production` → `.gitignore:46:.env.production\tbackend/.env.production`（rc=0） |
| 2 | 同族 `.env.development`/`.env.test`/`.env.staging` 一并补上 | ✅ | 三个同族文件 check-ignore 退出码均 = 0（命中） |
| 3 | `git ls-files backend/.env.production` 不再输出该路径 | ✅ | 命令无输出（已从索引移除） |
| 4 | 文件仍保留在工作区（`test -f` 为真） | ✅ | `test -f backend/.env.production` → `FILE STILL EXISTS`；且 md5 与 HEAD blob 完全一致 |
| 5 | `git check-ignore -v` 有输出且指向新增规则 | ✅ | 输出指向上述 `.gitignore:46` 新增行（非任何既有行） |
| 6 | 提供去敏示例 `backend/.env.production.example` | ✅ | 复用并重写既有文件；77 个变量全覆盖（原 18 个） |
| 7 | 示例凭据位为「首字符是字母的占位符」 | ✅ | 五道门全过（详见 §5） |
| 8 | 新提交不引入任何真实形态的 host/user/口令 | ✅ | 仓库自带审计 `scripts/pricing_fact_audit.py` → 「【4】提交历史敏感串扫描 → ✅ 零命中」；本文件亦经同款正则扫描 = 0 真实命中 |
| 9 | 提交只含上述改动，禁 `git add .`/`-A`/`commit -a` | ✅ | 暂存区清单实测恰为 3 条：`.gitignore`、`backend/.env.production`（删除）、`backend/.env.production.example`（修改）。全程只用显式 `git add <具体路径>` |
| 10 | 不得修改 `backend/.env.production` 的现有内容 | ✅ | md5 双边 = `1a0fe73974026a14182423148a26e294`，diff 无输出 |
| 11 | 提交信息与产出报告写到 `workspace/<任务ID>/` | ✅ | 本文件：`workspace/t_87242e91/env-ignore-fix-修复报告.md` |

---

## 五、去敏示例的占位符口径验证（五道门 + 2 项附加）

用**仓库自带**的 `scripts/pricing_fact_audit.py` 的 `SECRET_PATTERNS` / `PLACEHOLDER_PATTERNS`
（不自造正则 ⇒ 与仓库既有凭据审计同一口径）跑探针，实测输出：

```
Gate A 真实密钥命中数 = 0
共解析 KV 变量 77 条，其中凭据位 19 条
Gate B 非 placeholder 前缀取值 = 无
Gate C 首字符非字母取值 = 无
Gate D 未命中占位符正则取值 = 无
Gate E 裸形态禁用词取值 = 无
DSN 解析 = user=placeholder_user pass=placeholder_password host=placeholder_host port=5432 db=placeholder_db
URL 主机位非 placeholder 且非公开厂商端点 = 无

RESULT=PASS (A/B/C/D/E 五道门 + DSN 逐位 + URL 主机位 全过)
```

| 门 | 判据 | 说明 |
|---|---|---|
| A | **不命中密钥正则** | `SECRET_PATTERNS` 逐条扫描 + `_classify_hit()` 结构化判定 ⇒ 真实命中 0 |
| B | **placeholder 前缀** | 每个凭据位取值以 `placeholder` 开头（DSN 形态逐位检查，见下） |
| C | **首字符为字母** | 凭据位取值首字符均为字母（`placeholder_*`），杜绝被误当真实值 |
| D | **自身命中占位符正则** | `_is_placeholder()` 对每个凭据位返回 True（`placeholder` 命中 `PLACEHOLDER_PATTERNS[3]`） |
| E | **不得是裸形态禁用词** | 不得等于裸的 `host` / `username` / `password` / `yourusername`（带 `placeholder_` 前缀者合规） |
| 附加 1 | DSN 逐位 | 用户位 / 口令位 / 主机位 / 库名位**逐位**独立校验（不能只看整串） |
| 附加 2 | URL 主机位 | 所有 URL 取值主机名必须是 `placeholder` 域或已知公开厂商端点（`api.openai.com` / `api.dify.ai`） |

### 5.1 探针抓到并修掉的两个真实缺陷（非"写完即过"）

1. **注释行里的 DSN 形态被审计判为真密码位** —— 原注释写成了带 DSN 字面量的形式
   （`postgresql://` + 尖括号占位 + `@` + 尖括号主机），
   该行**命中** `SECRET_PATTERNS` 的 `url` 规则（`[^\\s@]+` 贪婪匹配到尖括号里的那一位）⇒ Gate A 报红。
   已改为 `# PostgreSQL 连接字符串（格式见仓库既有 .env.example 注释；此处用占位符）`。
2. **注释行里的裸 `host` / `password` 字面量** —— 自写的 Gate E 全文扫描命中
   `#   - 不命中密钥正则（无 sk- / 无真实 host+user+password 形态）` ⇒ 已改写为
   `#   - 不命中密钥正则（无 sk- 前缀、无真实凭据组合形态）`。

> ⇒ **两处缺陷都是探针抓出来的**，若只做"肉眼检查"会漏掉。
> 另注：**注释行同样会被凭据扫描器扫到** —— 脱敏不只是「值」的事，注释里的形态字面量也会被判红。

---

## 六、`.gitignore` 规则的鉴别力验证（双向 + 变异）

隔离副本里做（不污染真实仓库）：`git archive HEAD | tar -x` → `git init` → 换 `.gitignore` → 实跑。

```
=== 反向（基线）：用 HEAD 版 .gitignore（本次改动前的规则集） ===
HEAD 版对 backend/.env.production 的 check-ignore 退出码 = 1 (期望 1 = 未命中)

=== 正向：本次新增规则必须命中 ===
check-ignore 输出 = .gitignore:46:.env.production	backend/.env.production
退出码 = 0 (期望 0 = 命中)

=== 反向（变异）：把 .env.production 规则注释掉 → 必须不命中 ===
注释规则后退出码 = 1 (期望 1 = 不命中)

=== 同族规则核对（应全部命中）===
  backend/.env.development → check-ignore 退出码 0
  backend/.env.test        → check-ignore 退出码 0
  backend/.env.staging     → check-ignore 退出码 0

=== .example 文件必须【不被忽略】===
  backend/.env.production.example → 退出码 1 (未忽略) ✅
  backend/.env.example            → 退出码 1 (未忽略) ✅
  .env.example                    → 退出码 1 (未忽略) ✅

=== 权威判据（git add 是否成功）===
  git add backend/.env.production   → 失败（被忽略，符合预期）✅
  git add frontend/.env.production → 成功（反向解除生效，可重新入库）✅
  注释掉反向解除后 git add frontend/.env.production → 失败（变异有效）✅

RESULT=PASS
```

> ⚠️ **判据环境的关键**：副本里**只 `git init` 不 `git add -A`**。
> git 对**已跟踪**文件**不做 ignore 评估** ⇒ 一旦 `git add -A` 把文件变成已跟踪，
> `check-ignore` 恒返回「未忽略」，判据就全假绿了。（首轮实测踩到，已修正。）
> ⚠️ 同理，`frontend/.env.production` 的权威判据用 **`git add` 是否成功**（而非 check-ignore 退出码）。

---

## 七、回归验证

| 检查 | 命令 | 结果 |
|---|---|---|
| 仓库自带凭据审计 | `backend/venv/bin/python scripts/pricing_fact_audit.py` | ✅ **审计全部通过**（含「【4】提交历史敏感串扫描 → ✅ 零命中」「【4b】工作区凭据类落盘文件 → ✅ 零命中」） |
| 后端全量测试 | `backend/venv/bin/python -m pytest backend/tests -q` | ⚠️ **未能在主仓跑**（见 §8 说明） |
| 前端构建 | 未跑 | 不适用（本次零前端改动；`frontend/.env.production` 仍入库，行为不变） |

### ⚠️ §8 为什么主仓跑不了 pytest（**不是本次改动引入**）

```
backend/tests/conftest.py:65: in <module>
    _assert_no_main_repo_in_syspath()
RuntimeError: sys.path 含主仓绝对路径（'/Volumes/software/new-code/autograph.ai/backend'）
——在 worktree 中会把 backend 包解析到主仓……
```

`backend/tests/conftest.py:50-65` 的 `_assert_no_main_repo_in_syspath()` 是 @orchestrator
（`f4770d1a`）**故意加的 fail-fast 守卫**：禁止在**主仓**跑全量（会把 `backend.*` 解析到主仓，
造成 flaky）。⇒ 全量必须在**worktree** 里跑，主仓跑必然报红，**与本次改动无关**
（本次改动零 `.py` 代码）。

> ⛔ 该守卫的注释同时说明：**主仓 venv 的 `site-packages` 路径含主仓前缀是合法的**（放行），
> 所以「用主仓 venv 跑」与「在主仓跑」是两件事 —— 后者被禁，前者允许。

---

## 九、涉及路径

| 路径 | 动作 | 说明 |
|---|---|---|
| `.gitignore` | 修改（+16 行） | 新增 4 条 ignore 规则 + 1 条反向解除 + 说明注释 |
| `backend/.env.production` | **解除跟踪**（`git rm --cached`） | 工作区文件保留、内容 md5 不变 |
| `backend/.env.production.example` | 重写（+193/−?） | 全占位符去敏模板，变量覆盖 18 → 77 |
| `workspace/t_87242e91/env-ignore-fix-修复报告.md` | 新增 | 本报告 |

**未改动**：`backend/.env.production` 的任何字节；任何 `.py` / `.ts` / `.vue` / `.yml` 源码；
`frontend/.env.production`；`pricing.json`；任何 migration。

---

## 十、API / 行为变化

**无。** 本次是纯仓库卫生（VCS 层面）改动：

- 运行时行为**零变化** —— `backend/main.py:30` 的 `load_dotenv()` 读的是 `backend/.env`，
  与 `.env.production` 无关（编排方速查表已记：`env.py:22` 只 `load_dotenv(REPO_DIR / ".env")`）。
- 无接口、无 schema、无迁移、无配置项变更。
- **唯一的外部可见变化**：`git ls-files` 不再列出 `backend/.env.production`。
  ⇒ 任何依赖「该文件在仓库里」的流程会受影响（见 §11）。

---

## 十一、风险 / 未做项 / 需上游注意

### 11.1 需编排方/文档 owner 注意（**本单不越界改**）

以下位置引用了 `backend/.env.production`（**仓库里从此不再有该文件**），本次**未改**
（属文档/脚本 owner 范围，且任务书限定改动面为 `.gitignore` + `.example`）：

| 位置 | 引用形态 | 影响 |
|---|---|---|
| `scripts/setup_production.sh:32` | `cp backend/.env.production backend/.env` | **该脚本在新克隆的仓库里会失败**（源文件不存在）⇒ 建议改为 `cp backend/.env.production.example backend/.env`。⛔ 本次未改（脚本不在本单改动面） |
| `scripts/setup_production.bat:24` | `copy /Y backend\.env.production backend\.env` | 同上 |
| `docs/deployment/production-environment-setup.md:20` | `cp backend/.env.production backend/.env` | 文档步骤在新克隆上会失败 ⇒ 建议改指 `.example` |
| `docs/deployment/crawler-gray-release-guide.md:255` | `cp backend/.env.production backend/.env` | 同上 |
| `docs/DEPLOYMENT.md:304` | 表格指向 `backend/.env.production.example` | ✅ 无需改（已指向 .example） |

> ⇒ **建议派单**：`setup_production.sh` / `.bat` 的模板来源改指 `.example`（1 行 × 2 处），
> 属"解除跟踪后的必要配套"，不在 SEC-ENVIGNORE-01 的改动面内。

### 11.2 历史遗留（**无法用本单消除**）

- `backend/.env.production` 的**历史 blob 仍在 git 历史里**（`818c7395` 起）⇒
  `git log -p --follow` 仍可见那 209 行占位符内容。
  因内容**全是占位符**（编排方已核实：全历史仅 `('username','host')` 一种形态）
  ⇒ **不是泄露事件，无需 `filter-repo` 重写历史，也无需轮换任何密钥**。
  若仅"心里过不去"，重写历史会改写所有下游 commit SHA，代价与风险远大于收益 ⇒ **不建议**。
- 已核实的**真实凭据泄露风险点**不在本文件：编排方 §233 派单 C（`.gsc_token_*.json` 落盘）
  已由 `b9824c54` 单独闭环，不在本单范围。

### 11.3 本单未做的事

- ❌ 未改 `scripts/setup_production.sh` / `.bat`（见 11.1，超出改动面）
- ❌ 未改任何 `docs/*.md`（同上）
- ❌ 未重写 git 历史（无泄露，不必要，见 11.2）
- ❌ 未轮换任何密钥（无需轮换，见 §2 第 4 条）
- ❌ 未在主仓跑全量 pytest（被 §8 的 fail-fast 守卫按设计拦下；零 `.py` 改动）

---

## 十二、落点与后续

### 12.1 落点（**已由编排方完成**）

| commit | 内容 |
|---|---|
| `6d51a05b` | `fix(security): .env.production 解除 git 跟踪并补 .gitignore 规则 + 去敏示例（SEC-ENVIGNORE-01）` |
| `e42abceb` | `merge: SEC-ENVIGNORE-01 .env.production 解除 git 跟踪并补 .gitignore 规则`（编排方 凌霄 合并进 develop） |
| `3fccde99` | `docs(security): 修复报告内的 DSN 字面量（凭据扫描器判红·SEC-ENVIGNORE-01）` |

- 分支：`fix/sec-envignore-01-20261109`（基于 `develop` = `05362f5d`）
- `develop` HEAD = `3fccde99`；两个 commit 均已是 `develop` 的祖先（`git merge-base --is-ancestor` 实测 ✅）
- ⛔ **未 push 到远端**（`origin/develop...develop` = `0 3`，本地领先 3 个 commit）⇒ **待编排方 push**

### 12.2 ⚠️ 合并过程带出的一个副作用（**已修复，请复核**）

编排方执行 merge 时，**git 把工作区的 `backend/.env.production` 一并删掉了**
（合并一个「从索引移除该路径」的分支 ⇒ git 视之为「该文件在本分支被删除」⇒ 工作区文件被清除）。

**实测取证**：
```
$ ls -la backend/.env.production
ls: backend/.env.production: No such file or directory
$ git reflog -8
e42abceb HEAD@{1}: merge fix/sec-envignore-01-20261109: Merge made by the 'recursive' strategy.
```

⇒ 这**直接违反**验收标准「文件仍保留在工作区（`test -f` 为真）」，
且会让本地开发失去生产配置（`scripts/setup_production.sh` 的 `cp` 源）。

**修复（已执行并复验）**：
```bash
git checkout 05362f5d -- backend/.env.production   # 从基线 commit 取回原始字节
git rm --cached backend/.env.production             # 再解除索引跟踪（checkout 会把它加回索引）
```
**修复后实测**：
```
md5 = 1a0fe73974026a14182423148a26e294   （与改动前 blob 逐字节一致 ✅）
test -f backend/.env.production → EXISTS ✅
git ls-files backend/.env.production → （空 = 未跟踪 ✅）
git check-ignore -v → .gitignore:46:.env.production ✅
git status --short -- backend/.env.production → （空 = 工作区干净 ✅）
```

> ⚠️ **给编排方的操作提醒**：今后若再对「解除跟踪」类分支做 merge，
> **merge 后必须复查工作区该文件是否还在** —— git 的 merge 语义会把它当删除。
> 补救命令就是上面那两行（`git checkout <基线> -- <path>` + `git rm --cached <path>`）。

### 12.3 仍需编排方处理的两件事

1. **§11.1 的配套改动**（`scripts/setup_production.sh` / `.bat` / 2 份 md 的模板来源改指 `.example`）
   —— 解除跟踪已进 develop，但这些脚本仍指向已不在仓库里的 `backend/.env.production`
   ⇒ **新克隆的仓库上 `setup_production.sh` 会失败**。建议尽快派单（工作量：2 个脚本各 1 行 + 2 份 md 各 1 行）。
2. **push 到远端** —— 本地 `develop` 领先 `origin/develop` 3 个 commit。

**仓库既有惯例参考**（同为我 @backend 执行的同类任务）：
`TEST-IDRANGE-01` → 分支 `fix/test-idrange-cleanup-20261107` → 合并 commit `e3c113d5`
（`merge: fix/test-idrange-cleanup-20261107`）→ 进 develop；
`RAIL-GUARD-01` → 分支 `fix/railway-guard-branch-gate-20261107` → 合并 commit `6b4e5e66`。

**⇒ 建议编排方裁定**：
1. §11.1 的 `setup_production.sh` / `.bat` / 2 份 md 模板来源改指 `.example` —— 是否作为后续子单派给我；
2. push 时机（本地 `develop` 领先 `origin/develop` 3 个 commit）。

---

## 十三、验收自查（编排方复核指引）

```bash
cd /Volumes/software/new-code/autograph.ai
git checkout develop        # 已合并进 develop，HEAD = 3fccde99

# ① 已解除跟踪
git ls-files backend/.env.production          # 期望：无输出
# ② 文件仍在工作区且内容未改
test -f backend/.env.production && echo EXISTS
git show 05362f5d:backend/.env.production | diff - backend/.env.production && echo "内容未改"

# ③ 新规则命中
git check-ignore -v backend/.env.production   # 期望：.gitignore:46:.env.production

# ④ 示例文件未被误伤（仍可入库）
git check-ignore -v backend/.env.production.example   # 期望：无输出（rc=1）

# ⑤ 提交内容核对（4 条：.gitignore / .env.production 删除 / .example / 本报告）
git show --stat --name-only 6d51a05b

# ⑥ 凭据审计
backend/venv/bin/python scripts/pricing_fact_audit.py   # 期望：审计全部通过

# ⑦ 去敏口径五道门
backend/venv/bin/python <探针脚本>   # 期望：RESULT=PASS
```

### 13.1 探针脚本位置

本次使用的两个探针（**在仓库外的 scratch 目录，未入库**，避免给仓库树留临时文件）：

| 探针 | 路径 | 用途 |
|---|---|---|
| 占位符五道门 | `~/.hermes/profiles/backend/cache/scratch/check_env_example.py` | Gate A–E + DSN 逐位 + URL 主机位 |
| `.gitignore` 鉴别力 | `~/.hermes/profiles/backend/cache/scratch/check_gitignore_discriminator.sh` | 双向鉴别力 + 同族规则 + `.example` 未误伤 |
| 反向解除专项 | `~/.hermes/profiles/backend/cache/scratch/check_frontend_negation.sh` | `frontend/.env.production` 反向解除的变异验证 |

> 需要入库为长期回归测试时，请派单给 @qa（探针归测试 owner）。

---

## 十四、给各角色的接口

- **@orchestrator**：请裁定 §12 的落点（先合 develop 还是等配套改动），并转派 §11.1 的
  `setup_production.sh` / `.bat` / 2 份 md 改模板来源。
- **@qa**：本单零运行时行为变化，**无需回归**；若要把 §13.1 的三个探针固化为长期回归用例，
  请派单给 @qa（探针文件归测试 owner，本次未入库）。
- **@architect / @pm**：无需动作。**未做产品决策、未改架构契约。**
