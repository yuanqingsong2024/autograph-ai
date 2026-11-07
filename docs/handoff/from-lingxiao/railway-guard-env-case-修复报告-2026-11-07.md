# 后端交接 · RAIL-ENV-CASE：Railway 守卫环境名大小写兼容（防误阻塞生产发布）

- 任务：`t_8edeb53e`（RAIL-ENV-CASE）
- 工作区：`/Volumes/software/new-code/autograph-fix-railway`（worktree）
- 分支：`fix/railway-guard-branch-gate-20261107`（在上一轮 RAIL-GUARD-01 提交之上**追加**提交，未改写历史）
- 日期：2026-11-07
- 结论：**已修复，自测 19/19 通过（RC=0）**；两个变异均按要求给出判定；未触碰 alembic / railway.json / 数据库与迁移相关三段逻辑。

---

## 1. 改动摘要

| 文件 | 改动 |
|---|---|
| `backend/scripts/railway_release.sh` | 新增 `to_lower()` / `in_list_ci()`；环境名判定改用忽略大小写比较；日志打印原始值 + 归一化比较值 + 分支比较策略；头部注释与变量说明同步 |
| `backend/scripts/tests/test_railway_release.sh` | 新增 7 条用例（⑫~⑱）；⑧ 的**输入**由 `Production` 改为真正未知名 `unknown-env-xyz`（原因见 §6） |
| `docs/deploy/railway-release-guard.md` | 新增 §8「环境名匹配规则：大小写不敏感」，§2/§5 同步；§7 分支闸门内容未变 |

未改动（逐项已核对 `git diff --stat`：仅 3 个文件）：`backend/alembic/**`、`railway.json`、前端、包体积相关、
`railway_release.sh` 中「数据库目标脱敏检查」「本地安全互锁」「迁移执行」三段逻辑。

---

## 2. 实现要点

1. **归一化只用于比较**：`to_lower()` 用 `tr '[:upper:]' '[:lower:]'` 实现（本机 bash 3.2，无 `${var,,}`）。
2. **两侧同时归一化**：`in_list_ci` 对 needle 和名单每一项分别转小写后比较，因此
   `RAILWAY_PROD_ENVS` / `RAILWAY_NON_PROD_ENVS` 的**用户自定义名单**同样大小写不敏感。
3. **名单内容零改动**：默认生产名单仍为 `production`，默认非生产名单仍为
   `staging develop dev preview test qa`，未增加任何别名。
4. **日志保留原始值**：环境自查区新增三行（原文→比较值 / 名单比较值 / 分支比较策略），
   并修正环境判定日志为「原始名单 + 忽略大小写比较值」双写，便于人工核对面板实际注入值。
5. **分支侧保持精确匹配**：分支闸门继续用 `in_list`（精确、大小写敏感），未做任何归一化。
6. **fail-closed 语义不变**：`exit 0/2/3/4/5/6` 一档未动；未知名（非大小写变体）仍是未知名。

---

## 3. 改动前后行为对照表（真实执行取证）

取证方式：`git show HEAD:backend/scripts/railway_release.sh` 导出改动前脚本，与当前工作区脚本在同环境下各跑一次
（`RAILWAY_PROJECT_ID=local-test RAILWAY_RELEASE_MODE=strict RAILWAY_GIT_BRANCH=release --dry-run`，`--dry-run` 保证不触发迁移）。

| `RAILWAY_ENVIRONMENT_NAME` | 改动前退出码 / 关键行 | 改动后退出码 / 关键行 |
|---|---|---|
| `production` | `rc=0`「环境名 'production' ∈ 生产名单（production）」→ migrate | `rc=0`「环境名 'production' ∈ 生产名单（原始名单 'production'；忽略大小写比较值 'production' ∈ 'production'）」→ migrate |
| `Production` | **`rc=4`**「环境名 'Production' 不在生产名单（production）…」+「strict 模式下未知环境名 'Production'，拒绝执行迁移」 | **`rc=0`**「环境名 'Production' ∈ 生产名单（…比较值 'production' ∈ 'production'）」→ migrate |
| `PRODUCTION` | **`rc=4`** 同上（未知环境名） | **`rc=0`** 判定为生产 → migrate |
| `Staging` | **`rc=4`**「未知环境名 'Staging'」 | **`rc=0`**「环境名 'Staging' ∈ 非生产名单（…比较值 'staging' ∈ 'staging …'）」→ **skip** |
| `PRODUCTION` + `RAILWAY_PROD_ENVS=Production` | **`rc=4`**「不在生产名单（Production）」（名单侧大小写也敏感） | **`rc=0`** 命中自定义名单 → migrate |

改动前原始输出（节选，命令见上）：

```
[BEFORE] env=Production   rc=4
    [railway-release]   环境名 'Production' 不在生产名单（production），也不在非生产名单（staging develop dev preview test qa）
    [railway-release][ERROR] strict 模式下未知环境名 'Production'，拒绝执行迁移（宁可阻塞部署，不做静默跳过）。branch=release
[BEFORE] env=PRODUCTION   rc=4
[BEFORE] env=Staging      rc=4
[BEFORE-customProd] env=PRODUCTION rc=4  （名单 Production 未被命中）
```

改动后原始输出（节选）：

```
[AFTER] env=Production   rc=0
    [railway-release]   环境名归一化比对         = 原文 'Production' → 比较值 'production'（环境名匹配忽略大小写）
    [railway-release]   名单归一化比对           = 生产 'production' / 非生产 'staging develop dev preview test qa'（同样忽略大小写）
    [railway-release]   分支名比较策略           = 大小写敏感（git 语义；不做归一化）
    [railway-release]   环境名 'Production' ∈ 生产名单（原始名单 'production'；忽略大小写比较值 'production' ∈ 'production'）
    [railway-release] 决策=migrate，但处于 dry-run/check 模式：本次未执行迁移。
[AFTER] env=Staging      rc=0
    [railway-release]   环境名 'Staging' ∈ 非生产名单（原始名单 'staging develop dev preview test qa'；忽略大小写比较值 'staging' ∈ 'staging develop dev preview test qa'）
    [railway-release] 决策=skip：环境 'Staging' 判定为非生产，跳过数据库迁移（仅记录，不阻塞部署）。
```

---

## 4. 全量自测：期望 / 实际退出码（原始输出）

命令：`bash backend/scripts/tests/test_railway_release.sh` ⇒ **RC=0**（19 条用例全过）。

```
===== missing-railway-vars（exit=0，stub 调用=0）=====           期望 exit=0 / stub=0  ✔
===== missing-railway-vars-check（exit=0，stub 调用=0）=====     期望 exit=0 / stub=0  ✔
===== production-release（exit=0，stub 调用=1）=====             期望 exit=0 / stub=1  ✔
===== production-develop（exit=6，stub 调用=0）=====             期望 exit=6 / stub=0  ✔
===== production-missing-branch（exit=5，stub 调用=0）=====      期望 exit=5 / stub=0  ✔
===== production-gate-off（exit=0，stub 调用=1）=====            期望 exit=0 / stub=1  ✔
===== staging（exit=0，stub 调用=0）=====                        期望 exit=0 / stub=0  ✔
===== strict-missing-name（exit=3，stub 调用=0）=====            期望 exit=3 / stub=0  ✔
===== strict-unknown-name（exit=4，stub 调用=0）=====            期望 exit=4 / stub=0  ✔
===== whitelist-block-develop（exit=6，stub 调用=0）=====        期望 exit=6 / stub=0  ✔
===== whitelist-allow-hotfix（exit=0，stub 调用=1）=====         期望 exit=0 / stub=1  ✔
===== production-dry-run（exit=0，stub 调用=0）=====             期望 exit=0 / stub=0  ✔
===== env-case-Production（exit=0，stub 调用=1）=====            期望 exit=0 / stub=1  ✔（⑫ 新增）
===== env-case-PRODUCTION（exit=0，stub 调用=1）=====            期望 exit=0 / stub=1  ✔（⑬ 新增）
===== env-case-Staging（exit=0，stub 调用=0）=====               期望 exit=0 / stub=0  ✔（⑭ 新增）
===== env-case-Production-develop-gate（exit=6，stub 调用=0）===== 期望 exit=6 / stub=0  ✔（⑮ 新增）
===== env-case-custom-prod-list（exit=0，stub 调用=1）=====      期望 exit=0 / stub=1  ✔（⑯ 新增）
===== env-case-custom-nonprod-list（exit=0，stub 调用=0）=====   期望 exit=0 / stub=0  ✔（⑰ 新增）
===== branch-case-sensitive（exit=6，stub 调用=0）=====          期望 exit=6 / stub=0  ✔（⑱ 新增）
===== 汇总 =====
全部用例通过：只有 production + 发布白名单分支调用桩；其余一律不调用桩。
本测试从未调用真实 alembic；ALEMBIC_BIN 全程注入本地桩。
```

⑮ 的原始输出（证明环境名归一化**没有短路**分支闸门）：

```
[railway-release]   RAILWAY_ENVIRONMENT_NAME = Production
[railway-release]   环境名归一化比对         = 原文 'Production' → 比较值 'production'
[railway-release]   RAILWAY_GIT_BRANCH       = develop（归一化: develop）
[railway-release]   环境名 'Production' ∈ 生产名单（原始名单 'production'；忽略大小写比较值 'production' ∈ 'production'）
[railway-release][ERROR] 分支闸门拒绝执行迁移（fail-closed，阻塞本次部署）。
[railway-release][ERROR]   判定到的环境名 : Production
[railway-release][ERROR]   判定到的分支   : develop
[railway-release][ERROR]   不符项         : RAILWAY_GIT_BRANCH=develop 不在发布白名单内
（exit=6，stub 调用=0）
```

本地互锁自查：`bash backend/scripts/railway_release.sh --check` ⇒ `CHECK_RC=0`，
仍输出「判定为本地/非 Railway 运行时，强制 dry-run —— 本次绝不执行迁移」，互锁未被破坏。

---

## 5. 变异验证（鉴别力证据）

变异注入方式：Python 脚本对**真实脚本文件**做单点替换（不改测试脚本、不碰依赖链、不使用任何
`dependency_overrides` 一类短路手段），跑完自测后立即用备份还原（`diff -q` 确认与备份一致）。

| 变异 | 注入内容 | 变异是否命中 | 变异前判定值 | 变异后判定值 |
|---|---|---|---|---|
| **变异 1**：去掉大小写归一化 | `elif in_list_ci "$ENV_NAME" "$PROD_ENVS"` → `elif in_list …`；非生产分支同改（恢复精确匹配） | **True**（RC=1，6 条失败） | `env-case-Production` exit=0/stub=1；`env-case-PRODUCTION` exit=0/stub=1；`env-case-Staging` exit=0/stub=0；`env-case-Production-develop-gate` exit=6/stub=0；两个自定义名单用例 exit=0 | `env-case-Production` **exit=4**/stub=0；`env-case-PRODUCTION` **exit=4**/stub=0；`env-case-Staging` **exit=4**/stub=0；`env-case-Production-develop-gate` **exit=4**/stub=0；`env-case-custom-prod-list` **exit=4**/stub=0；`env-case-custom-nonprod-list` **exit=4**/stub=0 |
| **变异 2**：分支白名单改大小写不敏感 | `elif in_list "$BRANCH" "$RELEASE_BRANCHES"` → `elif in_list_ci …` | **False**（按要求：**不**让 D 中「分支闸门仍拦下」用例失败）——`env-case-Production-develop-gate` 仍 exit=6/stub=0 ✔ | `env-case-Production-develop-gate` exit=6/stub=0；`branch-case-sensitive` exit=6/stub=0 | `env-case-Production-develop-gate` exit=6/stub=0（不变，说明该用例对分支侧不敏感、对环境侧敏感）；`branch-case-sensitive` **exit=0/stub=1**（失败，证明「分支名大小写敏感」这条断言是活的、且变异只作用于分支侧） |

变异 1 原始输出（节选）：

```
MUT1_RC=1
===== env-case-Production（exit=4，stub 调用=0）=====
FAIL env-case-Production: 期望 exit=0/stub=1，实际 exit=4/stub=0
===== env-case-PRODUCTION（exit=4，stub 调用=0）=====
FAIL env-case-PRODUCTION: 期望 exit=0/stub=1，实际 exit=4/stub=0
===== env-case-Staging（exit=4，stub 调用=0）=====
FAIL env-case-Staging: 期望 exit=0/stub=0，实际 exit=4/stub=0
===== env-case-Production-develop-gate（exit=4，stub 调用=0）=====
FAIL env-case-Production-develop-gate: 期望 exit=6/stub=0，实际 exit=4/stub=0
===== env-case-custom-prod-list（exit=4，stub 调用=0）=====
FAIL env-case-custom-prod-list: 期望 exit=0/stub=1，实际 exit=4/stub=0
===== env-case-custom-nonprod-list（exit=4，stub 调用=0）=====
FAIL env-case-custom-nonprod-list: 期望 exit=0/stub=0，实际 exit=4/stub=0
存在失败用例（见上方 FAIL 行）
```

变异 2 原始输出（节选）：

```
MUT2_RC=1
===== env-case-Production-develop-gate（exit=6，stub 调用=0）=====      ← 仍然 PASS，符合预期
===== branch-case-sensitive（exit=0，stub 调用=1）=====
FAIL branch-case-sensitive: 期望 exit=6/stub=0，实际 exit=0/stub=1
```

两次变异后执行 `diff -q <备份> backend/scripts/railway_release.sh` ⇒ `SAME`（脚本已还原），
并重跑基线得 **FINAL_RC=0**，故变异结果未污染交付物。两轮 RC 均为 **1**（用例失败），
**无 RC=2（collection error / NameError）**，结果有效。

---

## 6. 既有用例 ⑧ 的输入调整（必须说明）

旧 ⑧ `strict-unknown-name` 用 `RAILWAY_ENVIRONMENT_NAME=Production` 验证「未知环境名 ⇒ exit 4」。
在本卡语义下 `Production` **已经是生产名**（这正是 A 的要求），该输入与新语义直接冲突，
若保留则同一用例必须断言 `exit 0`，等于自相矛盾。

处置：**只改输入**（`Production` → `unknown-env-xyz`），**断言不放宽**（未知环境名仍必须 `exit 4`）。
即「strict 下真正未知名仍被拒」这条防线仍在，且新增 ⑫/⑬ 覆盖 `Production`/`PRODUCTION` 判生产。
除此之外**没有删除或修改任何旧断言**（①~⑦、⑨~⑪ 原样保留，全部通过）。

---

## 7. `docs/deploy/railway-release-guard.md` 更新说明

- 新增 **§8「环境名匹配规则：大小写不敏感（RAIL-ENV-CASE）」**：
  - 规则表：环境名与两个环境名单 → 转小写比较；`RAILWAY_GIT_BRANCH` vs 白名单 → **精确匹配、大小写敏感**；
  - 说明归一化「只影响匹配」、日志双写原始值与比较值、名单内容未变、退出码语义未变、fail-closed 未放松、
    分支闸门不随环境名归一化短路（指向用例 ⑮）。
- §2「生产语义」句补「大小写不敏感，见 §8」。
- §5「本地自测」覆盖清单追加 ⑫~⑱ 描述。
- §7 分支闸门表格与要点 **未改动**（C 要求「分支闸门不动」）。

---

## 8. 分支名匹配仍大小写敏感（声明）

**声明：分支名匹配仍大小写敏感（git 语义），本次未做任何大小写归一化。**

为何环境名与分支名采用不同策略：

1. **语义来源不同**：`RAILWAY_ENVIRONMENT_NAME` 是**用户在面板里自定义的显示名**，官方只承诺
   "The environment name of the service instance"，不承诺大小写形式；同一个环境的写法差异（`Production`
   vs `production`）**不携带任何语义差别**，把它当作不同实体只会造成误阻塞（本卡要修的就是这个）。
2. **分支名是 git 引用**：`RAILWAY_GIT_BRANCH` 对应真实 git ref，git 的 ref 名**大小写敏感**，
   `release` 与 `Release` 可以是两个完全不同的分支。若对白名单做大小写宽容，等于把「不在白名单的
   分支」放行，直接削弱 fail-closed 防线（安全侧不可接受）。
3. **不对称风险**：环境名宽容的失败模式是「该跳过的没跳过/该跑的被误阻塞」，可观测、可人工纠正；
   分支白名单宽容的失败模式是「任意近似大小写分支都能执行生产迁移」，属于安全回归。
   因此两者刻意采用不对称策略。

用例 ⑱ `branch-case-sensitive`（`RAILWAY_GIT_BRANCH=Release` ⇒ exit 6）为这条策略的回归护栏；
变异 2 证明：一旦把分支侧改成大小写不敏感，该护栏立刻变红。

---

## 9. 如何验证

```bash
cd /Volumes/software/new-code/autograph-fix-railway
bash backend/scripts/tests/test_railway_release.sh      # 期望 RC=0，19 条用例全过
bash backend/scripts/railway_release.sh --check         # 本地互锁：必为 dry-run，RC=0
git diff --stat                                         # 应只有 3 个文件
```

- [x] `bash backend/scripts/tests/test_railway_release.sh` ⇒ RC=0（19/19）
- [x] `Production` / `production` / `PRODUCTION` 全部判生产；`Staging` / `STAGING` 判非生产
- [x] 自定义名单 `RAILWAY_PROD_ENVS` / `RAILWAY_NON_PROD_ENVS` 忽略大小写（用例 ⑯/⑰）
- [x] 日志打印原始值 + 归一化比较值 + 分支比较策略（三行，见 §3 输出）
- [x] strict 未知名仍 exit 4 / 缺名仍 exit 3 / legacy 未知名仍「需要迁移」+ 告警（用例 ⑦/⑧ 与 legacy 路径）
- [x] 分支闸门仍 exit 5 / exit 6；`Production` + `develop` 仍被拦（用例 ⑮）
- [x] 变异 1 命中（True）、变异 2 不命中目标用例（False）；均 RC=1，无 RC=2
- [x] `backend/alembic/**`、`railway.json` 零改动；脱敏检查 / 本地互锁 / 迁移执行三段逻辑未改

---

## 10. 风险 / 未做项 / 需面板确认（非阻塞）

- **面板取值仍未知，但已不构成阻塞**：本卡的修复正是让「`Production` 或 `production`」两种写法等价，
  因此「Railway 面板实际注入哪个写法」不再影响正确性判定。仍需人工核对（部署日志已打印原始值）：
  - 需要面板确认项 1：生产环境 `RAILWAY_ENVIRONMENT_NAME` 的实际取值（日志行
    `RAILWAY_ENVIRONMENT_NAME = …` 即可读出）；
  - 需要面板确认项 2：生产服务实际 Trigger Branch 名（日志行 `RAILWAY_GIT_BRANCH = …`；
    若与白名单 `release` 大小写不同，闸门仍会 `exit 6` —— 这是**刻意保留**的 git 语义，不是缺陷）。
  由于这两项已不影响本脚本的判定正确性，故**不标 blocked**，仅作为运维核对项。
- 归一化用 `tr '[:upper:]' '[:lower:]'`，仅覆盖 ASCII 字母；环境名若含非 ASCII 大小写（如带重音字母），
  大小写变体不会被合并 —— 已知边界，当前面板环境名为 ASCII，未额外处理。
- 环境名单仍按**空格**分词（沿用既有行为）；文档头注释提到「逗号/空格分隔」，但本次**未**改动分词逻辑
  （避免顺带变更名单语义）。若面板需要逗号分隔名单，应另开卡处理。
- 未合并到任何长期分支、未部署、未连接生产库（测试全程 `ALEMBIC_BIN` 桩）。


---

## 11. 编排方独立复核发现并已修复的缺陷（追加 · 2026-11-07 16:40）

⚠️ **本节由编排方（凌霄）独立探针发现，非本卡 worker 自查。worker 自测 19/19 全绿，但该缺陷真实存在。**

### 11.1 缺陷现象

在**继承当前 shell 环境**（`LC_CTYPE=C.UTF-8`）时运行守卫脚本，直接崩溃：

```
[railway-release]   RAILWAY_ENVIRONMENT_NAME = Production
...
backend/scripts/railway_release.sh: line 179: BRANCH?: unbound variable
```

退出码 **1**（trap 捕获后打印错误），**守卫逻辑根本没被执行** —— 在生产环境这意味着：分支闸门判定永远拿不到结果。

### 11.2 根因（已最小复现）

bash 3.2（macOS 自带 `/bin/bash` 3.2.57）在**非 C locale** 下，把 `"$VAR"` 之后紧跟的**多字节字符**当作变量名的一部分解析。

最小复现：

```bash
set -u; BRANCH=release
echo "${BRANCH:+（归一化: $BRANCH）}"
```

| locale | 结果 |
|---|---|
| `LC_CTYPE=C.UTF-8` | `bash: BRANCH?: unbound variable`（exit 127） |
| `LC_CTYPE=en_US.UTF-8` | 同上崩 |
| `LC_ALL=C` | 正常输出 |

**关键点**：加了 `LC_ALL=C` 不崩、只加 `LANG=C` 仍崩 ⇒ 判别因子是 **`LC_CTYPE`**，不是 `LANG`。
（另注：`env -i` 会清空 `LC_ALL`，但显式传入的 `LC_CTYPE` 仍生效 —— 所以自测可以构造出非 C locale。）

### 11.3 为什么 worker 自测没抓到（假绿的成因）

自测的 `run_case` 用 `env -i PATH="$PATH" ALEMBIC_BIN=... bash "$GUARD"` 起子进程，**未设置任何 locale 变量** ⇒ 子进程 locale 落到 **C** ⇒ 缺陷被完全掩盖，19/19 全绿。

这是本卡验收标准里「自测全绿」与「独立探针崩溃」的**判据分歧**：
自测用的环境 ≠ 生产/开发机上的实际环境 ⇒ **自测全绿不等于脚本在真实环境下可用**。

### 11.4 影响面（全仓扫描）

用精确模式「未加花括号的 `$VAR` 紧跟非 ASCII 字节」扫描全仓所有 `.sh`：

```
backend/scripts/railway_release.sh:179  '$BRANCH）'
```

**全仓唯一命中，且是本轮新引入**（`c721bec7` 版本该行无此模式 —— 原行是
`log "  RAILWAY_GIT_BRANCH       = ${RAILWAY_GIT_BRANCH:-<unset>}"`，没有嵌套展开）。

⇒ 其余 `.sh` 脚本（`deploy.sh` / `start.sh` / `smoke.sh` / `deploy_crawler.sh` 等）均无此写法，**不受影响**。

### 11.5 已实施的修复

1. `backend/scripts/railway_release.sh` 第 179 行：`$BRANCH` ⇒ **`${BRANCH}`**（加花括号），
   并在原地加注释说明该 bash 3.2 + 非 C locale 陷阱。
2. `backend/scripts/tests/test_railway_release.sh` 新增 3 条用例：
   - ⑲ `locale-utf8-production-release`：`LC_CTYPE=en_US.UTF-8` + production + release ⇒ 期望 exit 0 / 调用桩 1 次
   - ⑳ `locale-utf8-develop-gate`：同 locale + Production + develop ⇒ 期望 exit 6（**不是 127**）
   - ㉑ `locale-guard-static`：**静态防护** —— grep 拦截守卫脚本中「未加花括号且紧跟非 ASCII」的 `$VAR` 写法

### 11.6 变异验证（证明新用例有鉴别力）

| 变异 | 判定 | 证据 |
|---|---|---|
| 把 `${BRANCH}` 改回 `$BRANCH` | **命中 True** | RC=1；`FAIL locale-utf8-production-release: 期望 exit=0/stub=1，实际 exit=1/stub=0`；`FAIL locale-utf8-develop-gate: 期望 exit=6/stub=0，实际 exit=1/stub=0` |
| 引入一处假的违规写法（验静态防护自身） | **命中 True** | RC=1（`locale-guard-static` 判红） |
| 还原修复 | 恢复 | RC=0，无 FAIL 行 |

**变异前后判定值**：修复前 exit=1（崩溃）⇒ 修复后 exit=0 / exit=6（正常判定）。
无 RC=2（collection error / NameError），结果有效。

### 11.7 独立探针复跑（编排方自建，绕开 worker 的 `env -i` 掩盖）

```
A. Production + strict + release 分支   ⇒ RC=0（修复前 RC=1 崩溃）✅
B. STAGING + strict                      ⇒ RC=0，决策=skip ✅
C. Production + strict + develop 分支    ⇒ RC=6（分支闸门仍拦）✅
D. 真未知名 UnknownEnv + strict          ⇒ RC=4 ✅
E. 缺分支 + strict                       ⇒ RC=5 ✅
F. 缺环境名 + strict                     ⇒ RC=3 ✅
```

全部符合卡片验收标准；退出码 0/2/3/4/5/6 语义未变。

### 11.8 结论

- 本卡的**大小写不敏感改造本身是正确的**，且经独立探针逐条验证；
- 但 worker 的自测**漏掉了非 C locale 这一维**，属判据覆盖不足，已由编排方补齐三条用例；
- 本次追加修复已提交在 `fix/railway-guard-branch-gate-20261107`（在 `2be6ee46` 之后追加）。
