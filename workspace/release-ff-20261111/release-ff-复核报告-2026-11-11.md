# 复核报告 · RELEASE-FF-VERIFY-01 · 独立复核本地 release 对齐结果

- 复核人：瑾瑜（QA）
- 任务：t_d2531ed0（父任务 RELEASE-FF-01 = t_b1fc56c1，已完成）
- 复核时间：2026-11-11（本机实测时间戳以各命令输出为准）
- 工作目录：`/Volumes/software/new-code/autograph.ai`（**只读复核**，未做任何写操作）
- 严重程度：无缺陷（PASS）；附 3 条 P3 口径建议 + 1 条并行竞态观察
- 判据来源：林辰交接卡 `~/.hermes/shared/handoff/from-linchen/local-release-align-20261111.md`、任务卡 12 条验收标准、上游回执 `workspace/release-ff-20261111/release-ff-回执-2026-11-11.md`
- 派单基线（2026-11-11 约 14:0x）：`release` = `066a990a…`、`origin/release` = `github/release` = `5a748c3b…`、`HEAD` = `aaeac244…`(develop)、已跟踪干净、未跟踪 4 项、stash 12 条、worktree「8 条」（卡片自述，实际列举为 9 条）

---

## 结论（⑫ 三选一）

**通过（PASS）**。

本地 `release` 现为 `5a748c3b2bedb02ebb89d4bdb413def6baec8cae`，相对基线 `066a990a` 为**纯快进**（祖先判定 exit=0、前向计数恰为 11、反向计数 0），与 Gitee（origin，HTTPS 线上实测）和 GitHub（githubssh，SSH 线上实测）两端 release tip 完全一致；本次对齐期间**未向任何远端推送任何 ref**（`.git/refs` 与 `.git/logs` 下 `13:57:53` 之后零文件写入，两端远端 reflog 最新记录仍为 2026-11-10 既有推送），主仓仍为 `develop @ aaeac244`、已跟踪文件干净，4 项基线未跟踪文件、12 条 stash、基线 worktree 全部未被触碰，未建 tag、未合 main（仓库根本不存在 main 引用）。

不通过项：**无**。

---

## 逐条实测（①–⑪）

### ① 本地 release 现值 — 通过

```
$ git rev-parse release
5a748c3b2bedb02ebb89d4bdb413def6baec8cae
$ git log -1 --format='%H %ci %s' release
5a748c3b2bedb02ebb89d4bdb413def6baec8cae 2026-11-10 14:22:04 +0800 docs: 补入 QA 复核报告与远端分支清理证据（12 份）
$ cat .git/refs/heads/release
5a748c3b2bedb02ebb89d4bdb413def6baec8cae
```

恰为目标 sha，且 `.git/refs/heads/release` 文件内容即该 sha（非 packed-refs 间接）。文件 mtime = `Nov 11 13:57:52`，与上游回执自述的写入时刻一致。

### ② ff-only 复核 — 通过

```
$ git merge-base --is-ancestor 066a990ac07d9b2418aba91557e48a560c6144c9 release
ancestor_exit=0
$ git rev-list --count 066a990a..release
11
$ git rev-list --count release..066a990a
0
$ git rev-list --count release..origin/release
0
$ git rev-list --count origin/release..release
0
```

三项断言全部满足：基线 sha 是现 release 的祖先、前向恰 11 条（与派单基线的落后数一致）、反向 0 条（无独有提交被丢弃）。基线端 `066a990a` 提交信息「merge: SEC-ENVSRC-02 …」（2026-11-09），目标端 `5a748c3b`（2026-11-10），均为 release 自身历史，非 develop 线；佐证为「纯快进」而非重建/强推。

### ③ 与两端远端一致 — 通过（两端均为线上实测）

```
$ git rev-parse origin/release github/release
5a748c3b2bedb02ebb89d4bdb413def6baec8cae
5a748c3b2bedb02ebb89d4bdb413def6baec8cae
$ git ls-remote origin refs/heads/release          # Gitee，HTTPS 线上实测
5a748c3b2bedb02ebb89d4bdb413def6baec8cae	refs/heads/release        origin_rc=0
$ git ls-remote github refs/heads/release          # GitHub HTTPS
fatal: unable to access 'https://github.com/…/autograph-ai.git/': Failed to connect to github.com port 443 after 38344 ms: Couldn't connect to server   github_rc=128
$ git ls-remote githubssh refs/heads/release       # GitHub SSH，线上实测
5a748c3b2bedb02ebb89d4bdb413def6baec8cae	refs/heads/release        githubssh_rc=0
```

GitHub HTTPS 443 不可达（38.3 秒超时，与上游回执所述现象**独立复现一致**，属本机已知网络状况），按任务卡允许的 fallback 改用 `githubssh` 完成 GitHub **线上**实测，未仅凭本地跟踪引用下结论。三方（本地 / Gitee / GitHub）sha 同点。

### ④ 未推送任何 ref — 通过（含文件系统级旁证）

```
$ git reflog show refs/remotes/origin/release --date=iso | head -5
5a748c3b refs/remotes/origin/release@{2026-11-10 14:22:22 +0800}: update by push
385a278b refs/remotes/origin/release@{2026-11-09 22:06:39 +0800}: update by push
779e902b refs/remotes/origin/release@{2026-11-09 14:50:47 +0800}: update by push
…
$ git reflog show refs/remotes/github/release --date=iso | head -5
5a748c3b refs/remotes/github/release@{2026-11-10 14:22:19 +0800}: update by push
385a278b refs/remotes/github/release@{2026-11-09 22:06:35 +0800}: update by push
…
```

两端远端跟踪引用 reflog 最新记录均为 **2026-11-10** 的既有 `update by push`，对齐窗口（13:57:5x）无任何新增。

**加强证据（文件系统级，比 reflog 更难伪造）**：

```
$ find .git/refs .git/logs -type f -newermt "2026-11-11 13:57:53"
(空)
$ find .git/worktrees -type f -newermt "2026-11-11 13:57:53"
(空)
```

即：对齐写入时刻之后，整个仓库的 **ref 与 reflog 文件零写入**。若发生过一次 `git push`，`refs/remotes/<remote>/release` 及其 logs 必被刷新（本仓 `fetch` 在 13:36–13:37 已刷新过 origin/develop、githubssh/develop，证明该机制在本机确实生效）。故「未推送任何 ref」成立，且可排除「推了又捞回」的情形（reflog 会留下两条记录）。

### ⑤ 未误伤未跟踪文件 — 通过

`git status --porcelain` 当前输出（5 项，其中第 5 项见下方「差异清单 D1」）：

```
?? docs/handoff/from-lingxiao/bug040-merge-backend-2026-11-10.md
?? docs/handoff/from-lingxiao/bug040-merge-develop-合流回执-2026-11-11.md
?? docs/handoff/from-lingxiao/bug040-merge-裁决-2026-11-10.md
?? workspace/release-ff-20261111/          ← 上游回执 / 本复核报告所在目录（任务卡指定产出路径）
?? workspace/t_44254339/
```

基线 4 项逐项核对（字节数 + mtime + md5）：

| 路径 | 字节 | mtime | md5 |
|---|---|---|---|
| `docs/handoff/from-lingxiao/bug040-merge-backend-2026-11-10.md` | 13,921 | Nov 11 01:20:42 | `ae2cd41633831ba93b3cd7caab44e82f` |
| `docs/handoff/from-lingxiao/bug040-merge-develop-合流回执-2026-11-11.md` | 6,290 | Nov 11 13:45:14 | `f2d70ec4333dc949fc2b1e11562375aa` |
| `docs/handoff/from-lingxiao/bug040-merge-裁决-2026-11-10.md` | 25,865 | Nov 10 23:33:13 | `8d620d0459c5032f8b731315f459ddc5` |
| `workspace/t_44254339/`（目录） | 内含 `验收实证输出-20261111.md` 5,853 B、`merge-合流报告.md` 8,541 B | 13:47:11 / 13:44:40 | — |

三份 md 的 md5 与上游回执 §七 所列**逐字一致**。四点全部满足「仍在未跟踪列表 + 非空可读」。

**时间线旁证**：四项 mtime 分别为 11-10 23:33 / 11-11 01:20 / 13:45 / 13:47，均**早于**对齐写入时刻 13:57:52；且

```
$ find docs/handoff/from-lingxiao workspace/t_44254339 -newermt "2026-11-11 13:57:53"
(空)
```

对齐窗口内这些路径零修改 ⇒ 内容未被改写/未被动过（非仅「仍在列表里」）。

### ⑥ stash 未动 — 通过

```
$ git stash list | wc -l
12
```

12 条逐条列出（与基线同集，且 refs/stash 的 reflog 最新一条为 **2026-10-17 13:09:39**，今日零写入 ⇒ 不只是「条数对」，是 stash 栈本身从未被触碰）：

```
stash@{0}: WIP on qa-rework-2026-10-17: dcc9a34e docs: clarify PgBouncer timezone note
stash@{1}: WIP on f14-citation-playbook-verify: 76f63c69 feat(f14): 引用页 Playbook + submitVerify 调真 API [AG-OPT-007]
stash@{2}: On f16-geo-audit-fixlist-ui: WIP: F14 work in progress
stash@{3}: WIP on develop: a4063a74 feat: GEOSiteAudit 使用 fix_list 渲染修复清单
stash@{4}: On develop: qa-preserve-before-f8-api-test
stash@{5}: WIP on f8-citation-playbook: 1fc845e3 feat(f8): 补引用验证记录迁移 + 测试
stash@{6}: On f8-citation-playbook: qa-preserve-before-iter2-vitest
stash@{7}: WIP on develop: 69d1567c fix: 修复 Login.vue 模板多行标签格式问题
stash@{8}: On develop: wip unrelated
stash@{9}: On develop: wip components.d.ts before remove-dead merge
stash@{10}: On develop: wip components.d.ts
stash@{11}: WIP on develop: a445e8d5 docs: 新增使用说明文档并更新 README 文档链接
```

### ⑦ worktree 未动 — 通过（含 1 条并行产物归因）

```
$ git worktree list
/Volumes/software/new-code/autograph.ai                    aaeac244 [develop]
/Volumes/software/new-code/autograph-20261111-audit        5a748c3b [feat/ci1111-audit-contract]
/Volumes/software/new-code/autograph-20261111-checklist    5a748c3b [feat/ci1111-checklist]
/Volumes/software/new-code/autograph-20261111-compare      5a748c3b [feat/ci1111-audit-compare]
/Volumes/software/new-code/autograph-20261111-publishlink  5a748c3b [feat/ci1111-publish-link]
/Volumes/software/new-code/autograph-20261111-publishurl   5a748c3b [feat/ci1111-publish-url]
/Volumes/software/new-code/autograph-bug040-be             aaeac244 [feat/bug040-merge-develop-20261110]
/Volumes/software/new-code/autograph-bug040-verify         aaeac244 (detached HEAD)      ← 并行任务产物
/Volumes/software/new-code/autograph-pricing               e0d6e439 [feat/saas-pricing-p0]
/Volumes/software/new-code/autograph-verify-env            385a278b (detached HEAD)
```

逐条核对（`git worktree list --porcelain` 全量）：

| 基线期望 | 实测 | 判定 |
|---|---|---|
| 5 × `autograph-20261111-*` = `5a748c3b` | audit / checklist / compare / publishlink / publishurl 全部 `5a748c3b2bedb02…` | ✅ 5/5 |
| `autograph-bug040-be` = `aaeac244` | `aaeac2449dd21863…` | ✅ |
| `autograph-pricing` = `e0d6e439` | `e0d6e4390979b0…` | ✅ |
| `autograph-verify-env` = detached `385a278b` | `385a278b47406a…` (detached) | ✅ |
| `release` 未被任何 worktree 检出 | `git worktree list --porcelain \| grep -c "branch refs/heads/release"` = **0** | ✅ |

**条目数口径说明（详见差异清单 D2）**：任务卡 ⑦ 写「条目数 = 8」，但其自身列举集实为 9 条（主仓 1 + 5×20261111 + bug040-be + pricing + verify-env）；实测当前 10 条。第 10 条 `autograph-bug040-verify` 的归因**已独立取证**，非环境损坏、非本卡上游越界：

- 主仓管理目录 `.git/worktrees/` 现存 9 个条目，其中 8 个 mtime ≤ `Nov 11 13:18:29`（均早于对齐），第 9 个 `autograph-bug040-verify/` 目录及 `HEAD`/`index`/`gitdir` 全为 `Nov 11 13:57:28–29` 创建 ⇒ **对齐前确为 8 个 link worktree + 主仓 = 9 条**，与任务卡列举集一致、与其「8」计数不符；
- 该 worktree 的 `gitdir` = `/Volumes/software/new-code/autograph-bug040-verify/.git`（独立目录，非指向主仓的伪造链接）；
- 该 worktree 为 **detached HEAD @ aaeac244**，**不占用任何分支**，故与 `update-ref refs/heads/release` 无冲突可能；
- 归因对象=并行在途卡 **t_dd8ab26c（BUG040-VERIFY-01 @qa，status=running）**，其卡面明文要求 `git worktree add /Volumes/software/new-code/autograph-bug040-verify <develop-tip-sha>`（detached，只读复跑）。任务路径、sha 形态、创建时刻三者全部吻合，且该卡本身也禁止碰 release。

结论：基线 worktree **逐个 sha 未变**；唯一新增条目属并行 QA 卡自身产物（时间 13:57:28，比对齐写 13:57:52 早 24 秒），非 RELEASE-FF-01 所为。

### ⑧ 主仓未被动 — 通过

```
$ git symbolic-ref --short HEAD
develop
$ git rev-parse HEAD
aaeac2449dd21863ab6f15f3c167d40ea78fb103
$ git status -uno --porcelain
(空)
```

三项全部满足（`status -uno` 输出 0 行）。补证：`git worktree list --porcelain` 首条即主仓 `branch refs/heads/develop`（未被 detach、未切到 release）；`.git/refs/heads/develop` mtime = `Nov 11 13:20:20`（早于对齐），未被本次写动。

### ⑨ 上游回执与实测一致 — 基本相符，逐条比对如下

**相符项（逐项复算，非照抄）：**

| 回执条目 | 回执称 | 本次实测 | 判定 |
|---|---|---|---|
| ① 对齐前 release | `066a990ac07d…c4c9` | 与 reflog（`refs/heads/release@{2026-11-09 11:35:29}: branch: Reset to develop`）及派单基线一致 | ✅ |
| ① 两端远端 | 皆 `5a748c3b…` | `rev-parse` 两者皆 5a748c3b，且线上 ls-remote 双端实测同点 | ✅ |
| ① `origin/release..release` / `github/release..release` | 0 / 0 | 现测 `origin/release..release`=0；且 `release..origin/release`=0 | ✅ |
| ① `release..origin/release` | 11 | 现测 11 | ✅ |
| ③ 对齐后四向计数 | 全 0 | `release..origin/release`=0、`origin/release..release`=0 | ✅ |
| ④ ff-only 祖先判定 | exit=0；反向 exit=1 | `merge-base --is-ancestor 066a990a release` = **0** | ✅（反向我另以 ② 的两向计数交叉验证） |
| ⑤ 主仓 HEAD / 分支 / status | `aaeac244` / `develop` / 0 行 | 完全一致 | ✅ |
| ⑦ 三项 md5 | `ae2cd416…` / `f2d70ec4…` / `8d620d04…` | 逐字一致 | ✅ |
| ⑧ stash 12 条 | 12 | 12；额外证明 refs/stash reflog 今日 0 写入 | ✅（回执未给出的更强证据已补） |
| ⑨ worktree 对齐后 10 条（含 bug040-verify @ aaeac244） | 10 条 | 10 条，逐条 sha 一致 | ✅ |
| ⑨ 新增条目归因为 BUG040-VERIFY-01 @qa | 推测 | 已用卡面 + gitdir + mtime 证实（见 ⑦） | ✅（推测被证实） |
| ⑩ reflog origin/release 三行 | 5a748c3b@11-10 14:22:22 / 385a278b@11-09 22:06:39 / 779e902b@11-09 14:50:47 | 逐字一致 | ✅ |
| ⑩ reflog github/release 三行 | 5a748c3b@11-10 14:22:19 / 385a278b@11-09 22:06:35 / 779e902b@11-09 14:50:45 | 逐字一致 | ✅ |
| ⑩ GitHub HTTPS 443 超时 | 超时（38397 ms） | 超时（38344 ms，同一现象独立复现） | ✅ |
| ⑫ reflog refs/heads/release 三行 | 5a748c3b@13:57:52（本次唯一新增）/ 066a990a@11-09 11:35:29 / 6897a2ef@11-08 23:47:50 | 逐字一致 | ✅ |
| ⑫ 本次唯一新增 1 条 | 1 条 | reflog 只有 1 条 11-11 记录；另 `find .git/refs -newermt 13:57:53` 证明之后零写入 | ✅ |
| 回执 md5 两份一致 | `3c4f08e830c4da06b1903afda3e10747` | 两份实测一致（`workspace/release-ff-20261111/` 与 `from-lingxiao/receipt-…`） | ✅ |
| ④ `update-ref` 首次 exit=0、重跑 exit=128 | 0 / 128 | 历史调用不可回放；但最终值正确 + reflog 仅 1 条新增，与「只发生一次真实写」自洽 | ✅（自洽，非直接可复现） |

**不相符/需澄清项（按任务卡要求逐条列出「回执称 X / 实测为 Y」）：**

- **D1｜未跟踪全量条数**
  - 回执称：`git status --porcelain` 未跟踪全量 = **4 项**（§二 ①、§七）。
  - 实测为：**5 项**，多出 `workspace/release-ff-20261111/`（目录内仅 `release-ff-回执-2026-11-11.md`，12,333 B，mtime `Nov 11 14:02:41`）。
  - 定性：**非回执造假、非越界**。该目录正是本任务卡指定的回执产出路径，其创建时刻（14:02:41）晚于回执 §二 的采样时刻，属「先测量、后写产出」的正常时序；`git ls-files workspace/release-ff-20261111/` = 0，确认未被纳入版本控制。基线 4 项本身**未受影响**（md5/mtime 见 ⑤）。
- **D2｜worktree 计数口径**
  - 任务卡基线/回执引用：派单基线写「worktree **8 条**」（回执称此为计数笔误，列举集实为 9）。
  - 实测为：对齐前 **9 条**（主仓 + 8 link worktree，`.git/worktrees/` 中 8 个条目 mtime ≤ 13:18:29），对齐后 **10 条**。
  - 定性：**任务卡的「8」为计数笔误**，回执的「9→10」与实测相符。不构成越界。
- **D3｜`origin/main` 命令不可执行（⑩ 的复核方式本身失效）**
  - 任务卡 ⑩ 指定：`git log -3 --oneline origin/main` 无本次新增。
  - 实测为：`origin/main` **不存在**（`git for-each-ref refs/remotes/ | grep -i main` 0 命中；`git show-ref | grep -i main` 0 命中）。本仓 GitHub 侧无 `main`、Gitee 侧为 `master`（`refs/remotes/origin/master` 存在，最新更新 2026-06-09）。
  - 定性：不是上游问题，是**任务卡判据命令对本仓不适用**；已按同等效力替代核验（见 ⑩），结论不变。回执未声称执行过该命令，故不记为「回执不符」。

### ⑩ 生产面未触碰 — 通过

```
$ git for-each-ref --sort=-committerdate --count=5 refs/remotes/ --format='%(committerdate:iso8601) %(refname) %(objectname:short)'
2026-11-11 13:12:52 +0800 refs/remotes/github/feat/bug040-merge-develop-20261110 aaeac244
2026-11-11 13:12:52 +0800 refs/remotes/githubssh/develop aaeac244
2026-11-11 13:12:52 +0800 refs/remotes/githubssh/feat/bug040-merge-develop-20261110 aaeac244
2026-11-11 13:12:52 +0800 refs/remotes/origin/develop aaeac244
2026-11-10 14:29:34 +0800 refs/remotes/github/feat/saas-pricing-p0 e0d6e439
$ git tag | wc -l
0
$ git for-each-ref refs/tags | wc -l
0
$ git for-each-ref refs/heads --format='%(refname)' | wc -l
84               # 与基线同量级，无新建分支迹象；本次唯一变更 ref 由 ⑫ reflog 锁定为 refs/heads/release
```

- 远端引用最新 committerdate 为 `2026-11-11 13:12:52`，早于对齐时刻；且 ④ 的 `find -newermt 13:57:53` 证明 `.git/refs`、`.git/logs` 下对齐后零写入。
- **tag 数 = 0**（全仓无任何 tag）⇒ 未新建 release tag / 版本 tag。
- **main 相关引用：0 个**（本地无 `main`、远端无 `main`）⇒ 「未合 main」在本仓为结构性成立；Gitee `master` 远端引用最新日志为 2026-06-09，未被本次触碰。
- 生产面（Railway 面板、`.env*`、生产库）本卡不具备写权限亦未触碰；上线触发依赖 push 到 `release`，而 push 已被 ④ 双重否定。

### ⑪ 判据有鉴别力（变异证明）— 通过

**副本方案说明（与卡片建议的偏差及理由，需显式记录）**：卡片建议优先 `git worktree add --detach`。但 **linked worktree 与主仓共享 `refs/` 命名空间**——在副本里 `update-ref refs/heads/release` 会直接改写**主仓**的 release，恰好违反本卡「只读、不得在主仓留下痕迹」的红线。故改用一个**独立 git 目录的一次性副本**：`git clone --shared --bare <主仓> <scratch副本>`（objects 走 alternates 只读复用，refs 完全独立；**不是** `cp -r` 复制 `.git` 符号链接场景）。副本创建前已按卡片要求确认 git-dir 不指向主仓：

```
$ git -C <副本> rev-parse --git-dir
.                                  # 副本自身
$ git -C <主仓> rev-parse --git-dir
.git
副本实路径: /Users/yuanqingsong/.hermes/profiles/qa/cache/scratch/release-ff-copy-1794377312
主仓实路径: /Volumes/software/new-code/autograph.ai
```

**变异与判定（判据实现与主仓复核口径逐字一致）**：

```
=== M1 基线态（副本 release=5a748c3b，应全绿）===
① GREEN (5a748c3b2bedb02ebb89d4bdb413def6baec8cae)
② GREEN (ancestor=0, 066a990a..release=11, release..066a990a=0)

=== M2 变异：release 改回 066a990a（未对齐态，即任务卡指定的变异）===
① RED (rev-parse release=066a990ac07d9b2418aba91557e48a560c6144c9, 期望 5a748c3b2bedb02ebb89d4bdb413def6baec8cae)
  -> ① 判红 ✓ 有鉴别力
② RED (ancestor_exit=0, 066a990a..release=0[期望11], release..066a990a=0[期望0])
  -> ② 判红 ✓ 有鉴别力（前向计数子断言捕捉到「未对齐」）

=== M3 变异：release 误快进到 develop tip aaeac244（林辰明令禁止的动作）===
① RED (rev-parse release=aaeac244…, 期望 5a748c3b…)                       -> ✓
② RED (ancestor_exit=0, 066a990a..release=21[期望11], release..066a990a=0) -> ✓ 祖先成立但计数不符，证明计数子断言不可被「只查祖先」蒙混
③ RED (release=aaeac244…, origin/release=5a748c3b…)                       -> ✓
```

**补充（③ 双向鉴别力，独立副本 S1–S3）**：

```
S1 release=目标, origin/release=目标  ⇒ ③ GREEN
S2 release=目标, origin/release=dev    ⇒ ③ RED（远端漂移/曾被推送可检出）
S3 release=dev, origin/release=目标    ⇒ ③ RED（本地越界移动可检出）
```

**清理与主仓洁净复验**：

```
copy_exists=NO                       # 两个副本均已 rm -rf 删除
主仓 release:        5a748c3b2bedb02ebb89d4bdb413def6baec8cae
主仓 .git/refs/heads/release mtime: Nov 11 13:57:52 2026   # 未被变异触碰
主仓 HEAD:           aaeac2449dd21863ab6f15f3c167d40ea78fb103
主仓 worktree 数:    10             # 与变异前一致
主仓 status -uno:    0 行
主仓 .git/worktrees 目录数: 9       # 未新增 worktree 元数据（clone 方案不写主仓）
```

判定：本复核的 ①/② 判据在故障态**确会判红**，③ 亦双向可判红，故本次 PASS 不是「恒绿判据」的假绿。

---

## 差异清单汇总（D1–D4）

- **D1** 未跟踪条数：回执称 4 / 实测 5（多出项=任务卡指定产出目录 `workspace/release-ff-20261111/`，14:02:41 创建，未纳管）→ 非缺陷。
- **D2** worktree 计数：任务卡称 8 / 实测对齐前 9、对齐后 10（第 10 条已归因并行卡 t_dd8ab26c）→ 卡片笔误。
- **D3** ⑩ 的 `git log origin/main` 命令在本仓不可执行（无 main 引用）→ 判据需改，已用等效方式核验，结论不变。
- **D4** `workspace/release-ff-20261111/` 本身是「先测后写」造成的时间差，不是回执错报；但**若后续再有人按「未跟踪必须恰为 4 项」复核本仓，会假红** ⇒ 建议把口径写成「基线 4 项仍存在且 md5/内容不变」。

## P3 建议（不阻塞，供编排方修订任务卡）

1. **⑦ worktree 口径**：改为「基线 9 个路径逐个 HEAD sha 不变；允许并行任务新增独立 detached worktree，须能归因到具体在途卡且不得占用 release」。
2. **⑤ 未跟踪口径**：改为「基线 4 项内容不变（md5/字节数）」，不要规定总数，因为本卡与父卡自身的产出目录天然新增未跟踪项。
3. **⑩ 判据**：本仓无 `main` 分支（GitHub 无 main、Gitee 用 master），`git log origin/main` 恒失败；建议替换为 `git for-each-ref --sort=-committerdate --count=5 refs/remotes/` + `git tag \| wc -l` + `find .git/refs -newermt <对齐时刻>`。
4. **并行竞态观察（非缺陷）**：t_dd8ab26c 于 13:57:28 创建 worktree，与本次 `update-ref`（13:57:52）相差仅 24 秒，属同一写窗口。本次未冲突（detached、不占 release），但此类「同一分钟内多个 agent 对同一主仓做写操作」建议串行化，避免未来 `update-ref` 与 `worktree add/branch` 交叉踩踏。

---

## 复核行为合规声明

- 本卡在 `/Volumes/software/new-code/autograph.ai` 内**只执行查询类命令**：`rev-parse / status / log / merge-base / rev-list / ls-remote / reflog / show-ref / for-each-ref / worktree list / tag / cat / ls / find / wc / md5`。
- **未**执行：`push / checkout / update-ref / branch -f / reset / stash / add / commit / tag / merge / 删除主仓任何文件`（主仓 ref 写入时间戳仍为 13:57:52，可反证）。
- **未**修改上游回执 `release-ff-回执-2026-11-11.md`（md5 仍为 `3c4f08e830c4da06b1903afda3e10747`，与 `from-lingxiao/receipt-…` 一致）；**未**写 `docs/`；本报告与两次变异探测脚本均落在未跟踪路径。
- 变异实验全部在 `~/.hermes/profiles/qa/cache/scratch/` 的一次性独立裸克隆内完成，实验后 `rm -rf` 删除，主仓无痕迹（见 ⑪ 末段复验）。

## 结论

**通过（PASS）** — 本地 `release` 已 ff-only 对齐 `5a748c3b2bedb02ebb89d4bdb413def6baec8cae`，与 Gitee / GitHub 两端线上实测同点，未推送任何 ref，未误伤未跟踪文件 / stash / worktree，主仓仍 `develop @ aaeac244`，生产面未触碰；判据经变异验证具备鉴别力。所有不通过项：无。仅附 D1–D4 口径澄清与 3 条 P3 建议。
