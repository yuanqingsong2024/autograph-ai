# 后端交接 - Gitee 端残留远端历史分支清理（fix/ui-seo-dash-cards-google）

- 任务：`t_cd6f5048`（交接卡 `old-branch-cleanup-20261109`）
- 执行人：雷霆（backend）
- 执行时间：2026-11-09 22:5x（Asia/Shanghai）
- 仓库：`/Volumes/software/new-code/autograph.ai`（HEAD 在 `develop`）
- remote：`github` → `yuanqingsong2024/autograph-ai`；`origin` → `gitee.com/moments_of_eternity/autograph.ai`
- 结论：**完成（全部验收项通过，无阻塞、无保护规则挡删、无 force 强推）**

---

## 一、改动摘要

1. **删除 1 个 Gitee 远端分支**：`fix/ui-seo-dash-cards-google`，命令 `git push origin --delete fix/ui-seo-dash-cards-google`，返回 `- [deleted] fix/ui-seo-dash-cards-google`，退出码 0。
   - 删除前实测 tip：`19e85513cee62fa817b14f7f4ffc40cc5ea15549`（与交接卡已知值一致）
   - 未使用 `--force`，未被远端拒绝（说明 Gitee 端**无保护规则挡删**）
2. **GitHub 端 0 次写操作**：7 个目标分支在 GitHub 端删除前即已全部不存在（实测），本单只做复核。
3. 全程**未**对 `develop` / `release` 做任何 rebase / merge / push；**未**改代码/CI/Railway/`.env*`；**未**执行 `git gc --prune=now`；**未**删除任何本地分支。

---

## 二、删除前后 heads 对比表（可直接引用）

### 2.1 目标分支逐条（7 条）

| # | 分支 | GitHub 删除前 | GitHub 删除后 | Gitee 删除前 | Gitee 删除后 |
|---|---|---|---|---|---|
| 1 | `feat/f14-citation-playbook-verify` | 不存在 | 不存在 | 不存在 | 不存在 |
| 2 | `feat/perf-login-icons-20261107` | 不存在 | 不存在 | 不存在 | 不存在 |
| 3 | `feat/f16-geo-audit-fixlist-ui` | 不存在 | 不存在 | 不存在 | 不存在 |
| 4 | `feat/f17-next-actions-hub` | 不存在 | 不存在 | 不存在 | 不存在 |
| 5 | `fix/qa-rework-2026-10-17` | 不存在 | 不存在 | 不存在 | 不存在 |
| 6 | `fix/ui-seo-dash-cards-google` | 不存在 | 不存在 | **存在 `19e85513cee62fa817b14f7f4ffc40cc5ea15549`** | **已删除** |
| 7 | `research/openseo-mcp-2026-10-25` | 不存在 | 不存在 | 不存在 | 不存在 |

删除后对两端实测执行 `grep -E '/(feat/f14-citation-playbook-verify|feat/perf-login-icons-20261107|feat/f16-geo-audit-fixlist-ui|feat/f17-next-actions-hub|fix/qa-rework-2026-10-17|fix/ui-seo-dash-cards-google|research/openseo-mcp-2026-10-25)$'`，命中数 **0**（两端各 0）。

### 2.2 三条受保护分支 tip 前后 SHA

| 分支 | remote | 删除前 | 删除后 | 结论 |
|---|---|---|---|---|
| `develop` | Gitee(`origin`) | `385a278b47406a3e748aa985984e0436adc61b12` | `385a278b47406a3e748aa985984e0436adc61b12` | 未变 ✅ |
| `release` | Gitee(`origin`) | `385a278b47406a3e748aa985984e0436adc61b12` | `385a278b47406a3e748aa985984e0436adc61b12` | 未变 ✅ |
| `develop` | GitHub(`github`) | `385a278b47406a3e748aa985984e0436adc61b12` | `385a278b47406a3e748aa985984e0436adc61b12` | 未变 ✅ |
| `release` | GitHub(`github`) | `385a278b47406a3e748aa985984e0436adc61b12` | `385a278b47406a3e748aa985984e0436adc61b12` | 未变 ✅ |

（`main`：两端均不存在，删除前后均无。）

### 2.3 非目标分支未被改动（整表 diff 自证）

- Gitee heads 行数：删除前 **28** → 删除后 **27**（少 1 行，正是目标分支）。
- `diff gitee-heads-before.txt gitee-heads-after.txt` 唯一差异：
  ```
  22d21
  < 19e85513cee62fa817b14f7f4ffc40cc5ea15549	refs/heads/fix/ui-seo-dash-cards-google
  ```
  ⇒ 其余 27 条分支名与 SHA **逐字相同**。
- GitHub heads 行数：删除前 **35** → 删除后 **35**；`diff github-heads-before.txt github-heads-after.txt` **无差异**（退出码 0）。

Gitee 删除后 27 条 heads 全表（分支 + SHA）：

| 分支 | SHA |
|---|---|
| `dev` | `e05df2593a73ab68fd58a698ce6874e79329c023` |
| `dev-1.0` | `cff0a952fd6c97d0704aec87badcfc23c62a79f3` |
| `develop` | `385a278b47406a3e748aa985984e0436adc61b12` |
| `feat/competitor-ideas-2026-10-21` | `e567629228a2524b216c17f65f00bb5c7e8f7bb1` |
| `feat/content-sdk-decouple` | `c6b2da3b0a673fc2a72c9eaac0d588bf1b652657` |
| `feat/f8-citation-playbook` | `c45c56dc8db2608c23586fea2ae3a05e9ae7e27d` |
| `feat/merge-ci-railway-guard-20261107` | `7a8420238658ddcad644a0e98e28c1c40a43a282` |
| `feat/merge-esm-idrange-railway-20261107` | `6b4e5e6664ada5d21b3057915747a4558bab46e6` |
| `feat/merge-perf-img-icon-20261107` | `8384cca37cbd4fd561b5b401031a87eae738d249` |
| `feat/merge-perf-monitor-login-icons-20261107` | `a8cddcd590f81c5096453375357409f82c8cf95f` |
| `feat/perf-bundle-02-20261107` | `77a2c2407cfceb26f0c3d5faea13dd73773c65fb` |
| `feat/perf-ci-playwright-01-20261108` | `37b31b061e4e4f890ca8d616f3b6ab56e3ed8b36` |
| `feat/perf-purge-unused-img-20261107` | `1a5d11da97793477903804c8edd9b785b7f9040d` |
| `feat/saas-pricing-p0` | `d2da27c8ac650af7634cd4a0dc3cd947d8173f6a` |
| `fix/ci-deps-20261104` | `0f09172f2e78ecc32e05d231132c7a09a9d22e8c` |
| `fix/p0-gap-001-006` | `d7730b94c4e0a92e80e7906e7445edeb827df95f` |
| `fix/remove-dead-features` | `0b29adcf1bd5ca9c856bf562d9b81d75ae8f66bd` |
| `fix/ui-citation-track-kpis` | `bec4415cb579d54c6227faed85bee430d680989a` |
| `fix/ui-header-content-width` | `a35f684241959778cbd64ee95e7407d5cda7c37d` |
| `fix/ui-header-contrast-google` | `7e549436b62dfabb112d0197a52990759d28ead2` |
| `fix/ui-page-track-google` | `cf23da436e0a67da8afccbc36d0900a264828fe7` |
| `fix/ui-seo-dashboard-stat-cards` | `238eff8118686ac68f883410649737abe73fe33a` |
| `fix/ui-seo-dashboard-stat-cards-v2` | `8e0e0c30a71aa73f1ceec3a2b69bca0f511b79f6` |
| `fix/ui-stat-card-gap` | `77c0a97756cee4ac005d5062b4d3ceadf75fa20f` |
| `fix/ui-workspace-publish-panel` | `bed4830603839d76155a450cc64ed272284af354` |
| `master` | `03a816fdeefa6e060d103ed975da9401dfa0ae5f` |
| `release` | `385a278b47406a3e748aa985984e0436adc61b12` |

GitHub 删除后 35 条 heads 全表（分支 + SHA）：见附件快照文件 `github-heads-after.txt`（与 before 逐字一致）。

原始快照（可复核）：
- `workspace/t_cd6f5048/gitee-heads-before.txt`
- `workspace/t_cd6f5048/gitee-heads-after.txt`
- `workspace/t_cd6f5048/github-heads-before.txt`
- `workspace/t_cd6f5048/github-heads-after.txt`

---

## 三、关联 OPEN PR 处理结论

| 端 | 手段 | 结果 |
|---|---|---|
| GitHub | `gh pr list --repo yuanqingsong2024/autograph-ai --state open --limit 100` | `[]` —— **实测无关联 OPEN PR** |
| GitHub | `gh api 'repos/.../pulls?state=all&per_page=100'` | 9 条全部 `closed`，head 依次为 `feat/merge-perf-c-20261107`、`fix/ci-five-jobs-20261104`、`fix/ci-frontend-20261104`、`fix/ci-deps-20261104`、`feat/railway-deploy-guard-20261104`、`fix/ci-sdk-20261104`、`feat/citation-check-single-platform-20261104`、`feat/citation-check-single-platform-20261104-frontend`、`feat/quota-free-tier-20261104` —— **无一属于 7 个目标分支** |
| Gitee | API（无可用 token，前置回执已证 401）、网页匿名访问 `.../pulls` → **403 访问受限（私有仓库，需登录）** | **无法查证**；但 `git push --delete` 未被 Gitee 以「关联 PR / 保护分支」理由拒绝，删除成功 ⇒ 无阻塞 |

结论：**无关联 OPEN PR 需要关闭**（GitHub 实测确认；Gitee 侧未能查证，已如实记录手段与限制，未用网页绕过任何保护规则 —— 实际也不需要绕过，git push 一次成功）。

---

## 四、本地分支处理结论

**本地同名分支全部保留，一个未删**（交接卡说明本地清理为可选项）：

| 本地分支 | 本地 SHA | 处理 |
|---|---|---|
| `feat/f14-citation-playbook-verify` | `76f63c69` | 保留 |
| `feat/f16-geo-audit-fixlist-ui` | `48372376` | 保留 |
| `feat/f16-geo-audit-fixlist-ui-rebase` | `2b722fdc` | 保留 |
| `feat/f17-next-actions-hub` | `9c0d5092` | 保留 |
| `feat/f17-next-actions-hub-rebase` | `0a89314d` | 保留 |
| `feat/perf-login-icons-20261107` | `65de04df` | 保留（被 worktree `/Volumes/software/new-code/autograph-fix-login-icons` 占用） |
| `fix/qa-rework-2026-10-17` | `b3725103` | 保留 |
| `fix/ui-seo-dash-cards-google` | `19e85513` | 保留（删除后复查 `git rev-parse --verify refs/heads/fix/ui-seo-dash-cards-google` 仍返回 `19e85513cee62fa817b14f7f4ffc40cc5ea15549`） |
| `research/openseo-mcp-2026-10-25` | `66abd42c` | 保留 |

本地分支总数 77 个，执行前后未变。

---

## 五、未触碰范围自证

- [x] 未执行 `git gc` / `git gc --prune=now`（`.git/gc.log` 不存在）；被删分支 commit 仍可由本地分支 `fix/ui-seo-dash-cards-google@19e85513` 找回。
- [x] 未对 `develop` / `release` 执行 rebase / merge / push：本地 develop/history 未变（`git reflog show develop -n 3` 顶部仍为 `385a278b`，其下为既有条目）；远端 develop/release 前后 SHA 相同（见 2.2）。
- [x] 未改代码 / CI / Railway / `.env*`：`git status --porcelain` 输出仅 1 行 `?? workspace/t_cd6f5048/`（本单报告目录，未 commit、未 push）。
- [x] 仅 1 条远端写操作：`git push origin --delete fix/ui-seo-dash-cards-google`（RC=0）。另 1 条 `--dry-run` 预检（不产生远端变更）。
- [x] 未使用 `--force` / `+refspec` 强推；未用网页 UI 绕过任何保护规则。
- [x] 未删除 Gitee 的 `dev` / `dev-1.0` / `master` / `feat/*` / `fix/*` 等非目标分支（2.3 diff 自证）。

---

## 五之二、收尾阶段的 GitHub 网络抖动与交叉验证

- 收尾时最后一次 `git ls-remote --heads github` 遇到 `Failed to connect to github.com port 443 after 75001 ms`，按交接卡要求重试 2 次仍不通（同一报错，RC=128）。
- 改用 `gh api`（走 `api.github.com`，与 `github.com:443` 不同通道）交叉验证，**全部通过**：
  - `repos/yuanqingsong2024/autograph-ai/branches/develop` → `385a278b47406a3e748aa985984e0436adc61b12`
  - `repos/yuanqingsong2024/autograph-ai/branches/release` → `385a278b47406a3e748aa985984e0436adc61b12`
  - 7 个目标分支逐个查询 → **全部 `404 Branch not found`**
- 说明：GitHub 侧 `ls-remote` 的 before/after 快照均在网络正常时取得（RC=0，35→35 条 diff 为空），本次抖动发生在所有删除动作**完成之后**，不影响结论。

---

## 六、观察项（不影响验收，仅上报）

1. 本地 `release` ref = `066a990ac07d9b2418aba91557e48a560c6144c9`，与远端 release `385a278b...` **不同**。本单未触碰该本地分支（所有命令清单见第五节），仅如实记录；是否需要对齐由编排方另行裁定，本单**未做任何动作**。
2. 交接卡正文一处自相矛盾（「把结论追加到 `receipt-20261109-old-branch-cleanup.md`」与「由编排方最终落笔，执行方只写自己的报告」）。按后者执行：**未改动编排方回执文件**，本第二节表格可直接整段引用。

---

## 七、可直接引用的回执行（供编排方粘贴到 `receipt-20261109-old-branch-cleanup.md`）

```markdown
## 远端旧分支清理执行回执（backend · t_cd6f5048 · 2026-11-09）

状态：完成

| 分支 | GitHub | Gitee | 删除前 tip SHA |
|---|---|---|---|
| feat/f14-citation-playbook-verify | 已不存在（本单实测） | 已不存在（本单实测） | — |
| feat/perf-login-icons-20261107 | 已不存在 | 已不存在 | — |
| feat/f16-geo-audit-fixlist-ui | 已不存在 | 已不存在 | — |
| feat/f17-next-actions-hub | 已不存在 | 已不存在 | — |
| fix/qa-rework-2026-10-17 | 已不存在 | 已不存在 | — |
| fix/ui-seo-dash-cards-google | 已不存在 | 已删除（git push origin --delete，RC=0） | 19e85513cee62fa817b14f7f4ffc40cc5ea15549 |
| research/openseo-mcp-2026-10-25 | 已不存在 | 已不存在 | — |

- 关联 OPEN PR：GitHub `gh pr list --state open` = 空（9 条 PR 全 closed，head 均非目标分支）；Gitee 无法查证（API 无 token、匿名网页 403），但删除未被远端拒绝。
- develop/release tip 删除前后：
  - Gitee develop 385a278b47406a3e748aa985984e0436adc61b12 → 385a278b47406a3e748aa985984e0436adc61b12（未变）
  - Gitee release 385a278b47406a3e748aa985984e0436adc61b12 → 385a278b47406a3e748aa985984e0436adc61b12（未变）
  - GitHub develop/release 385a278b47406a3e748aa985984e0436adc61b12 → 同值（未变）
- 非目标分支：Gitee 28→27 条，diff 唯一差异为目标分支；GitHub 35→35 条，diff 无差异。
- 本地同名分支全部保留（未删）；未 gc --prune=now；未 rebase/merge/push develop|release；未改代码/CI/Railway/.env*。
- 报告：workspace/t_cd6f5048/branch-cleanup-report.md
```

---

## 八、如何验证（QA 复核用）

- [ ] `cd /Volumes/software/new-code/autograph.ai && git ls-remote --heads origin | grep -F 'fix/ui-seo-dash-cards-google'` → 无输出
- [ ] `git ls-remote --heads github | grep -E 'f14-citation-playbook-verify|perf-login-icons-20261107|f16-geo-audit-fixlist-ui|f17-next-actions-hub|qa-rework-2026-10-17|ui-seo-dash-cards-google|openseo-mcp-2026-10-25'` → 无输出
- [ ] `git ls-remote --heads origin develop release` → 均为 `385a278b47406a3e748aa985984e0436adc61b12`
- [ ] `git ls-remote --heads github develop release` → 均为 `385a278b47406a3e748aa985984e0436adc61b12`
- [ ] `diff workspace/t_cd6f5048/gitee-heads-before.txt workspace/t_cd6f5048/gitee-heads-after.txt` → 仅 1 行删除项
- [ ] `git branch --list fix/ui-seo-dash-cards-google` → 仍存在，SHA `19e85513`

## 九、风险 / 未做项

- 被删远端分支的唯一"备份"是本地分支 `fix/ui-seo-dash-cards-google@19e85513`；本单按要求未做 gc/prune，因此该 commit 仍可找回。若将来有人删除本地分支并 gc，则该 SHA 将不可恢复 —— 已按交接卡要求保留，未额外创建 tag 备份（属交接卡未授权范围）。
- Gitee 关联 PR 未能查证（凭据/API 限制），未做任何猜测性关闭动作。
- 本地 `release` ref 与远端不一致（见第六节观察项 1），本单未处理。
