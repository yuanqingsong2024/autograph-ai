# 复核报告 · 7 个远端历史分支清理结果（GitHub + Gitee 双端）

- 任务：`t_7089b627`（独立复核 · QA）
- 复核对象：上游执行任务 `t_cd6f5048`（backend · 雷霆）及其报告 `workspace/t_cd6f5048/branch-cleanup-report.md`
- 复核人：瑾瑜（QA）
- 复核时间：2026-11-09 23:1x（Asia/Shanghai）
- 仓库：`/Volumes/software/new-code/autograph.ai`
  - remote `github` → `https://github.com/yuanqingsong2024/autograph-ai.git`
  - remote `origin` → `https://gitee.com/moments_of_eternity/autograph.ai.git`
- 复核手段：**全部独立实测**（`git ls-remote --heads github` / `git ls-remote --heads origin` 各 1 次全新拉取，RC=0，无网络抖动；未采信上游任何结论，上游快照仅用于事后比对）

---

## 一、最终结论

**✅ 通过（与上游报告一致）**

7 个目标分支在 GitHub 与 Gitee 两端均确认**不存在**；`develop` / `release` tip 两端恒为 `385a278b47406a3e748aa985984e0436adc61b12` 未被动；无非目标分支被误删；本地同名分支全部保留。未执行任何写操作。

---

## 二、两端 heads 实测全表（QA 独立 `git ls-remote --heads` 实测）

### 2.1 GitHub（`github` remote，实测 35 条）

| 分支 | SHA |
|---|---|
| `develop` | `385a278b47406a3e748aa985984e0436adc61b12` |
| `feat/citation-check-single-platform-20261104` | `a9bf16b1da9a3161788e4d134974f726fcad26bc` |
| `feat/citation-check-single-platform-20261104-frontend` | `8b3a2ba8063cfcc3101686ae0a4a0d8aee557620` |
| `feat/merge-ci-railway-guard-20261107` | `7a8420238658ddcad644a0e98e28c1c40a43a282` |
| `feat/merge-esm-idrange-railway-20261107` | `6b4e5e6664ada5d21b3057915747a4558bab46e6` |
| `feat/merge-perf-c-20261107` | `7f410d40ac6fd335ef7f83da285621d8c4c9a3af` |
| `feat/merge-perf-img-icon-20261107` | `8384cca37cbd4fd561b5b401031a87eae738d249` |
| `feat/merge-perf-monitor-login-icons-20261107` | `a8cddcd590f81c5096453375357409f82c8cf95f` |
| `feat/perf-budget-align-20261107` | `f7f963cbec1e84e0219df24d4a5308c561aa23df` |
| `feat/perf-bundle-02-20261107` | `77a2c2407cfceb26f0c3d5faea13dd73773c65fb` |
| `feat/perf-ci-playwright-01-20261108` | `37b31b061e4e4f890ca8d616f3b6ab56e3ed8b36` |
| `feat/perf-monitor-gate-20261107` | `656f74a5bcf7077c860e5d7da837aebe759219fb` |
| `feat/perf-purge-unused-img-20261107` | `1a5d11da97793477903804c8edd9b785b7f9040d` |
| `feat/perf-signoff-20261108` | `8a360f564dde85fd9992715471eb405af2c2f421` |
| `feat/quota-free-tier-20261104` | `6df42ab0a43aae31f33afa727e6af1a8c5aab6d4` |
| `feat/railway-deploy-guard-20261104` | `b5415c4caf939838864a6bbcdc93bf47b9510df2` |
| `feat/saas-pricing-p0` | `d2da27c8ac650af7634cd4a0dc3cd947d8173f6a` |
| `fix/agent-audit-downgrade-noop` | `6575067a84ca6bd5a866672c0f8b6a94375da950` |
| `fix/ci-deps-20261104` | `0f09172f2e78ecc32e05d231132c7a09a9d22e8c` |
| `fix/ci-five-jobs-20261104` | `009970902c111ed810f58fc079285fce26a12320` |
| `fix/ci-frontend-20261104` | `1c9fe1877263fe6f78ab86cc11f99f3b9b39fc43` |
| `fix/ci-sdk-20261104` | `6de5621a08e56c412d14723c529684a95c16e221` |
| `fix/content-table-unify` | `cb1741640d8cf7f8c11834a31794e004725fe467` |
| `fix/migration-align` | `bd8b27cd555818f9ba129c9620bbdd149b56cba2` |
| `fix/p0-closure` | `ac409a7fce6b41384ea16ee6920b0f503be508b0` |
| `fix/perf-budget-single-source-20261107` | `a12e5d67d010d74e496584de404a18555fd788b6` |
| `fix/pg-verify` | `da9ecf89eb15c6f1d0cf035fcd6e69d00c900933` |
| `fix/qa-2026-10-16` | `569a4f0fe987a72bf92e4a29298b9972453691f3` |
| `fix/qa-r2` | `cf4e01360041c91f6ecaede8092115cf0f5be1eb` |
| `fix/qa-r4` | `231ac27fdaabb5766d56f667a7619f2af28bfa72` |
| `fix/qa-r5` | `d16cdc782c150c4133a5c2da2d06e06a90bdd079` |
| `fix/qa-r7` | `ea5fe4efb4cbb02f14a410c727387be93b785a19` |
| `fix/qa-r9` | `dcc9a34efdb72f7137fdaeb2d190d7e2ad680650` |
| `merge/unify-develop` | `e8312c0cd55f7e85d74d3e86c2b019892a77faf5` |
| `release` | `385a278b47406a3e748aa985984e0436adc61b12` |

（原始实测文件：`workspace/t_7089b627/github-heads-qa.txt`）

### 2.2 Gitee（`origin` remote，实测 27 条）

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

（原始实测文件：`workspace/t_7089b627/gitee-heads-qa.txt`）

---

## 三、7 个目标分支逐条「已消失」判定（QA 独立实测）

对两次 `ls-remote` 全量输出逐条比对 + 报告第八节准绳 grep 双重验证（grep 两端均 0 命中）：

| # | 分支 | GitHub 实测 | Gitee 实测 | 判定 |
|---|---|---|---|---|
| 1 | `feat/f14-citation-playbook-verify` | 不存在 | 不存在 | ✅ 已消失 |
| 2 | `feat/perf-login-icons-20261107` | 不存在 | 不存在 | ✅ 已消失 |
| 3 | `feat/f16-geo-audit-fixlist-ui` | 不存在 | 不存在 | ✅ 已消失 |
| 4 | `feat/f17-next-actions-hub` | 不存在 | 不存在 | ✅ 已消失 |
| 5 | `fix/qa-rework-2026-10-17` | 不存在 | 不存在 | ✅ 已消失 |
| 6 | `fix/ui-seo-dash-cards-google` | 不存在 | 不存在 | ✅ 已消失 |
| 7 | `research/openseo-mcp-2026-10-25` | 不存在 | 不存在 | ✅ 已消失 |

附加防御性检查：对两端全表做目标分支名尾段子串扫描（含 `-rebase` 等近似变体），**0 命中**，不存在同名/近似分支残留。

---

## 四、受保护 tip 前后 SHA 比对结论

验收基准：`develop` / `release` 两端均须 == `385a278b47406a3e748aa985984e0436adc61b12`。

| 分支 | GitHub（QA 实测） | Gitee（QA 实测） | 上游 after 快照 | 结论 |
|---|---|---|---|---|
| `develop` | `385a278b47406a3e748aa985984e0436adc61b12` | `385a278b47406a3e748aa985984e0436adc61b12` | 同值 | ✅ 未变 |
| `release` | `385a278b47406a3e748aa985984e0436adc61b12` | `385a278b47406a3e748aa985984e0436adc61b12` | 同值 | ✅ 未变 |

- `develop` / `release` 两端均**仍存在**，且 tip 与验收基准完全一致；与上游 before/after 快照逐字一致。
- `main`：**两端均不存在** —— 该状态与上游 before 快照完全一致（删除前即无 `main`），非本次清理造成；验收项「main 未被删除」成立（本就无 main 可删，亦未新增）。详见差异项清单第 1 条。

---

## 五、非目标分支误删检查（全量逐条对照基线）

### 5.1 与上游 before 快照对比（baseline = 清理前状态）

| 端 | before 条数 | QA 实测条数 | 消失的分支 | 新增的分支 | SHA 变更的分支 |
|---|---|---|---|---|---|
| GitHub | 35 | 35 | **无** | 无 | 无 |
| Gitee | 28 | 27 | **仅 `fix/ui-seo-dash-cards-google`**（目标分支） | 无 | 无 |

### 5.2 QA 实测与上游 after 快照逐字比对

| 端 | 比对结果 |
|---|---|
| GitHub | ✅ 完全一致（35 条分支名 + SHA 全部相同） |
| Gitee | ✅ 完全一致（27 条全部相同） |

### 5.3 Gitee 非目标基线分支 SHA 核对（编排方 2026-11-09 基线）

| 分支 | 基线前缀 | QA 实测完整 SHA | 结论 |
|---|---|---|---|
| `dev` | `e05df259` | `e05df2593a73ab68fd58a698ce6874e79329c023` | ✅ 未变 |
| `dev-1.0` | `cff0a952` | `cff0a952fd6c97d0704aec87badcfc23c62a79f3` | ✅ 未变 |
| `master` | `03a816fd` | `03a816fdeefa6e060d103ed975da9401dfa0ae5f` | ✅ 未变 |

**结论：无非目标远端分支被误删、误改或新增。**

---

## 六、本地同名分支保活抽查（本单只删远端，本地应保留）

| 本地分支 | QA 实测 SHA（前 12 位） | 判定 |
|---|---|---|
| `feat/f14-citation-playbook-verify` | `76f63c69a2a3` | ✅ 存在 |
| `feat/perf-login-icons-20261107` | `65de04df21d0` | ✅ 存在 |
| `feat/f16-geo-audit-fixlist-ui` | `483723761926` | ✅ 存在 |
| `feat/f17-next-actions-hub` | `9c0d50921c05` | ✅ 存在 |
| `fix/qa-rework-2026-10-17` | `b3725103ffe7` | ✅ 存在 |
| `fix/ui-seo-dash-cards-google` | `19e85513cee6` | ✅ 存在（删除前实测 tip 同值，可找回） |
| `research/openseo-mcp-2026-10-25` | `66abd42caf94` | ✅ 存在 |

本地分支总数 **77**（与上游报告一致），7 个同名分支全部保留。

---

## 七、差异项清单

1. **[观察项 · 非失败] `main` 分支两端均不存在**：验收项原文为「确认 develop / release / main 三个分支仍存在，未被删除」。实测 `main` 在 GitHub 与 Gitee 两端均不存在，但该状态与上游 **before** 快照完全一致（清理前即无 `main`，两端均无），即 `main` 并非本次清理被删，亦未被动到。判定为「未删除」成立；建议编排方知悉「远端本来就没有 main」这一既有事实。
2. **[网络情况] 本次复核未复现上游报告的 GitHub 443 超时**：QA 两次 `git ls-remote --heads github` 均一次成功（RC=0），无需重试或走 `gh api` 交叉验证；上游报告的抖动发生在删除动作完成后，与结论无碍。
3. **[已知既有状态 · 非本次引入] 本地 `release` ref（`066a990a`）与远端 release（`385a278b`）不一致**：上游报告观察项 1 已如实记录，QA 复核同样未触碰，与本次清理无关，待编排方另行裁定。
4. 其余全部验收项（目标分支消失 ×7、双端受保护 tip ×4、Gitee 基线分支 ×3、非目标分支零误删、本地保留 ×7）**QA 独立实测均与上游报告一致，无不一致差异项**。

---

## 八、复核过程自证（QA 未做任何写操作）

- 本单所有命令均为只读：`git ls-remote`（2 次，RC=0）、`git status --short`、`git branch --list`、`git rev-parse --verify`、grep 过滤。
- **未**执行任何 `git push`（含 --delete / --force / +refspec）、`git merge` / `git rebase`、`git gc` / `--prune`。
- **未**修改任何代码、CI、Railway 配置、`.env*`；工作区仅新增本单报告目录（`?? workspace/t_7089b627/`），未 commit、未 push。
- 上游报告目录 `workspace/t_cd6f5048/` 为上游产物，未改动。

---

## 九、结论

| 项 | 结果 |
|---|---|
| 7 个目标分支双端消失 | ✅ 通过 |
| GitHub develop/release tip == `385a278b…` | ✅ 通过 |
| Gitee develop/release tip == `385a278b…` | ✅ 通过 |
| Gitee dev/dev-1.0/master 未变 | ✅ 通过 |
| 无非目标分支误删 | ✅ 通过 |
| develop/release/main 未被删除 | ✅ 通过（main 两端口本不存在，见差异项 1） |
| 本地 7 个同名分支保留 | ✅ 通过 |
| 与上游报告一致性 | ✅ 完全一致（差异项仅记录性观察，无实质分歧） |
| 未执行写入/改码 | ✅ 通过 |

**最终结论：通过（PASS）**，与上游执行报告一致。建议编排方关闭本单，并可将差异项清单中的观察项（main 本就缺失、本地 release ref 漂移）一并纳入台账。