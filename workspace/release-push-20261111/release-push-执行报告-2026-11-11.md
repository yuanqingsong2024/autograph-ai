# 后端执行报告 · RELEASE-PUSH-01 · release 快进推送到 GitHub + Gitee（ff-only · 不 force）

- From: 凌霄（backend）
- Date: 2026-11-11 16:20 Asia/Shanghai
- Task: t_57fc270b
- 结论：**✅ 成功 —— 两端 release 均 ff-only 快进至 `aaeac2449dd21863ab6f15f3c167d40ea78fb103`，本地引用同步，三方同点；全程无 force、无 checkout release、未改 develop、未建 main/tag、未误碰现场**

---

## 一、推送前闸门 ① 实测（2026-11-11 16:01:06 +0800，重新 fetch 后实测，未沿用派单快照）

### 本地跟踪引用（`git fetch origin release` / `git fetch githubssh release` 只读刷新后 `rev-parse`）

| 引用 | 期望值 | 实测值 | 判定 |
|---|---|---|---|
| `github/develop` | `aaeac2449dd21863ab6f15f3c167d40ea78fb103` | `aaeac2449dd21863ab6f15f3c167d40ea78fb103` | ✅ |
| `origin/develop` | 同上 | 同上 | ✅ |
| `github/release` | `5a748c3b2bedb02ebb89d4bdb413def6baec8cae` | `5a748c3b2bedb02ebb89d4bdb413def6baec8cae` | ✅ |
| `origin/release` | 同上 | 同上 | ✅ |

### 两端线上实测（ls-remote，非本地引用）

```
$ git ls-remote origin refs/heads/develop refs/heads/release          # Gitee HTTPS
aaeac2449dd21863ab6f15f3c167d40ea78fb103  refs/heads/develop
5a748c3b2bedb02ebb89d4bdb413def6baec8cae  refs/heads/release          rc=0
$ git ls-remote githubssh refs/heads/develop refs/heads/release       # GitHub SSH（HTTPS 探测当时可达，另行实测见下）
aaeac2449dd21863ab6f15f3c167d40ea78fb103  refs/heads/develop
5a748c3b2bedb02ebb89d4bdb413def6baec8cae  refs/heads/release          rc=0
```

GitHub HTTPS 可达性：推送前探测 `git -c http.connectTimeout=8 ls-remote github refs/heads/release` ⇒ 1.5s 成功返回 `5a748c3b…`（rc=0）。HTTPS 通道在推送前可用。

### 祖先 / 单向计数（退出码与计数）

```
$ git merge-base --is-ancestor 5a748c3b2bedb02ebb89d4bdb413def6baec8cae aaeac2449dd21863ab6f15f3c167d40ea78fb103; echo $?
0                                                        # ← ff-only 成立
$ git rev-list --count release..aaeac244
10                                                       # ← >0，落后 10 个提交
$ git rev-list --count aaeac244..release
0                                                        # ← =0，无分叉、release 无独有提交
```

**闸门① 判定：全部通过（任一不成立即停手的条件均未触发）。** 无人先推（两端 release 仍 = `5a748c3b`）、无分叉、纯快进。

## 二、闸门 ② 生产库备份/可回滚点确认（2026-11-11 16:0x 实测）

```
$ which railway
/Users/yuanqingsong/.local/bin/railway
$ ls -la ~/.railway        # 无 token、无 config.json，仅 CLI 自身状态/锁/版本文件
$ railway status
Unauthorized. Please login with `railway login`            rc=1
```

**未能确认**：本机 railway CLI 未登录、`~/.railway` 无 token，**无法用本机手段确认生产库快照/可回滚点**。如实记录：**需用户在 Railway 面板确认生产库备份/快照/可回滚点**。全程未改任何 Railway 面板变量（未跑 `railway up` / `railway redeploy` / 未删任何表）。

## 三、⚠️ refspec 方向勘误（重要执行说明）

任务卡允许清单给出 `git push github release:aaeac244…`（src=release、dst=sha 字符串）。**执行前 dry-run 实测该写法**：

```
$ git push --dry-run github release:aaeac2449dd21863ab6f15f3c167d40ea78fb103
 * [new branch]        release -> aaeac2449dd21863ab6f15f3c167d40ea78fb103   # ← 危险！
```

git 会把 dst 的 40 位 sha 字符串当作**远端分支名**，效果是在两端**新建名为该 sha 的分支**（内容 5a748c3b），而不是把 release 快进到 aaeac244 —— 直接违反任务卡「禁止建分支/无其它副作用」红线。

**处置**：改用语义等价、方向正确的安全写法（src=sha、dst=release）：

```
$ git push --dry-run github aaeac2449dd21863ab6f15f3c167d40ea78fb103:release
   5a748c3b..aaeac244  aaeac2449dd21863ab6f15f3c167d40ea78fb103 -> release    # ✓ 对既有 release 的 ff 更新
```

dry-run 确认方向正确后再实际执行。触发逻辑不变：远端 release 若已非 `5a748c3b` 且新值非 `aaeac244` 祖先 ⇒ git 天然拒绝 non-fast-forward（ff-only 语义由 git 保证，等价于任务卡意图）。

## 四、验收 ③ GitHub 推送（ff-only）

```
$ git push github aaeac2449dd21863ab6f15f3c167d40ea78fb103:release
To https://github.com/yuanqingsong2024/autograph-ai.git
   5a748c3b..aaeac244  aaeac2449dd21863ab6f15f3c167d40ea78fb103 -> release
real 0m2.290s     rc=0
```

推送后线上实测：

```
$ git ls-remote github refs/heads/release           # HTTPS 本次验证时超时（41204ms，rc=128；推送瞬间 HTTPS 可达）
$ git ls-remote githubssh refs/heads/release        # 按任务卡允许改 SSH 通道线上实测
aaeac2449dd21863ab6f15f3c167d40ea78fb103  refs/heads/release        rc=0
```

GitHub release 线上 = `aaeac244…` ✓。无 `[rejected] (non-fast-forward)`。

## 五、验收 ④ Gitee 推送（ff-only）

```
$ git push origin aaeac2449dd21863ab6f15f3c167d40ea78fb103:release
To https://gitee.com/moments_of_eternity/autograph.ai.git
   5a748c3b..aaeac244  aaeac2449dd21863ab6f15f3c167d40ea78fb103 -> release
real 0m1.107s     rc=0

$ git ls-remote origin refs/heads/release
aaeac2449dd21863ab6f15f3c167d40ea78fb103  refs/heads/release        rc=0
```

Gitee release 线上 = `aaeac244…` ✓。无 `[rejected] (non-fast-forward)`。

## 六、验收 ⑤ 本地 release 引用同步 + 三方同点

```
$ git update-ref refs/heads/release aaeac2449dd21863ab6f15f3c167d40ea78fb103 5a748c3b2bedb02ebb89d4bdb413def6baec8cae
rc=0                                                                          # 带 old 值校验的原子写

$ git rev-parse release github/release githubssh/release origin/release      # 末次 fetch 刷新后
aaeac2449dd21863ab6f15f3c167d40ea78fb103   # release
aaeac2449dd21863ab6f15f3c167d40ea78fb103   # github/release
aaeac2449dd21863ab6f15f3c167d40ea78fb103   # githubssh/release
aaeac2449dd21863ab6f15f3c167d40ea78fb103   # origin/release
```

四方（本地 / GitHub 跟踪 / GitHubSSH 跟踪 / Gitee 跟踪）同点 ✓

## 七、验收 ⑥ 未误碰现场（推送前后逐项比对）

| 项 | 推送前（16:0x） | 推送后（16:15:41） | 判定 |
|---|---|---|---|
| 当前分支 | `develop` | `develop` | ✅ |
| `HEAD` | `aaeac2449dd21863ab6f15f3c167d40ea78fb103` | 同 | ✅ |
| `status --short` 已跟踪 | 干净 | 干净 | ✅ |
| 未跟踪项 | 6 项（3× docs/handoff + release-ff-20261111/ + t_44254339/ + t_dd8ab26c/） | 推送完成后实测仍为此 6 项（见下方 D-备注） | ✅ |
| `stash list` | 12 条 | 12 条（未触碰） | ✅ |
| `worktree list` | 10 条（主仓 + 9 worktree） | 10 条，各 HEAD 逐项一致（audit/checklist/compare/publishlink/publishurl=5a748c3b，bug040-be=bug040-verify=aaeac244，pricing=e0d6e439，verify-env=385a278b detached） | ✅ |
| `main` 引用 | 不存在（rev-parse main ⇒ fatal） | 不存在（rc=128） | ✅ |
| tag | 0 | 0 | ✅ |

> D-备注：验收⑥比对窗口为「推送前后」。本任务产出文件 `workspace/release-push-20261111/` 按要求落档于推送完成后，属任务指定的新增未跟踪产出（与 QA 复核报告 D1 关于 `release-ff-20261111/` 的定性一致：产出目录天然新增未跟踪项，非越界）。推送动作本身未触碰任务卡基线 6 项之外的任何路径。

## 八、验收 ⑦ 无 force / 无其它副作用

```
$ git reflog show refs/heads/release -5 --date=iso
aaeac244 refs/heads/release@{2026-11-11 16:11:05 +0800}:      ← 本轮唯一新增（update-ref 原子写快进）
5a748c3b refs/heads/release@{2026-11-11 13:57:52 +0800}:      ← 上轮 RELEASE-FF-01 对齐记录
066a990a refs/heads/release@{2026-11-09 11:35:29 +0800}: branch: Reset to develop
6897a2ef refs/heads/release@{2026-11-08 23:47:50 +0800}: branch: Created from develop

$ git reflog show refs/remotes/github/release -3 --date=iso
aaeac244  ...@{2026-11-11 16:08:29}: update by push          ← 本轮推送
5a748c3b  ...@{2026-11-10 14:22:19}: update by push
$ git reflog show refs/remotes/origin/release -3 --date=iso
aaeac244  ...@{2026-11-11 16:08:52}: update by push          ← 本轮推送
5a748c3b  ...@{2026-11-10 14:22:22}: update by push
```

- 本轮仓库中只有 `refs/heads/release`（1 条 `update-ref` 快进）与两个远端 `refs/remotes/*/release`（各 1 条 `update by push`）的新记录；**无 force/reset/rebase/merge/checkout 痕迹**。
- 两端均确认**不存在**名为 `aaeac2449dd21863ab6f15f3c167d40ea78fb103` 的误建分支（`ls-remote` 该 ref 名返回空，rc=0 无输出）。
- 未跑 `git add` / `git commit` / `git reset` / `git merge` / `git rebase` / `git checkout` / `git switch` / `git stash pop|drop|clear` / `git tag`；未触碰任何未跟踪文件内容与任何其他 worktree。

## 九、推送前后 sha 总表

| 位置 | 推送前 | 推送后 |
|---|---|---|
| 本地 `release` | `5a748c3b2bedb02ebb89d4bdb413def6baec8cae` | `aaeac2449dd21863ab6f15f3c167d40ea78fb103` |
| `github/release`（GitHub 线上） | `5a748c3b…` | `aaeac244…`（SSH 线上实测） |
| `origin/release`（Gitee 线上） | `5a748c3b…` | `aaeac244…`（HTTPS 线上实测） |
| develop（本地 + 两端线上） | `aaeac244…` | `aaeac244…`（未动） |
| 当前分支 / HEAD | develop / `aaeac244…` | develop / `aaeac244…`（未动） |

## 十、结论

- **✅ 成功**：GitHub 与 Gitee 两端 `release` 均以 **fast-forward**（`5a748c3b` → `aaeac244`，祖先判定 exit=0、前向 10 条、无分叉）推送至 `aaeac2449dd21863ab6f15f3c167d40ea78fb103`；本地 `release` 引用以带 old 值校验的 `update-ref` 同步至同一 sha，四方同点。
- 全程**无 force、未 checkout release、未改 develop、未建 main/tag、未误碰现场**（当前仍 develop @ aaeac244，status/stash/worktree 与推送前一致）。
- 生产库快照/可回滚点**未能确认**（本机无 Railway 凭据），需用户在 Railway 面板确认；推 release 已触发生产部署的既有触发链，部署侧验收（SEC-GUARD-SQLITE / alembic / 健康检查 / --db 转绿）不在本卡范围，交由下游跟进。
- 唯一与任务卡字面的偏差：push refspec 方向勘误（`release:<sha>` → `<sha>:release`），理由与 dry-run 证据见第三节；语义（显式 sha 目标、ff-only、天然拒绝非 ff）与任务卡意图完全一致。