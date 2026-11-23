# 后端交接 · BUG-TUNNEL-GATE-02 隧道 connector 门禁 fail-closed 加固（第二轮）

- **任务卡**：`t_927ec898`
- **分支 / 提交**：`wt/bug-tunnel-gate-round2-backend`
  - `01cebc0e` fix(tunnel): BUG-TUNNEL-GATE-02 门禁 fail-closed 加固（脚本缺失/孤儿豁免/判据文案同源）
  - 已 cherry-pick 进主仓 `develop`：`70e2ca82`
- **工作副本**：`/Volumes/software/new-code/autograph.ai/.worktrees/t_927ec898`
- **上游**：`t_607a04ae`（BUG-TUNNEL-GATE-01 首版，`348b7805`）—— 本轮**基于该提交继续**，未从旧 develop 起手
- **改动范围**：`deploy/docker/` 下 4 个文件；`backend/` **零改动**（AC-8 满足）

---

## 1. 三个缺口的根因与修复方式

### 缺口 1（P1）：门禁脚本缺失 ⇒ 静默跳过检查，不 fail-closed

**根因**：`bring-up-test-version.sh` 用 `if [ -x "$TUNNEL_GATE" ]; then ... else echo "⚠️ 未找到门禁脚本…跳过…"; fi`
包住门禁调用。`else` 分支把「门禁不存在」降级成一行 warning 并**继续执行**，
恢复流程会照常 `launchctl kickstart` 拉起隧道 —— 正是「文档约定被静默绕过」的同一失败模式。

**修复**：把「门禁脚本存在且可执行」的检查**上移到任何副作用之前**（第 0 步，早于 docker 构建），
不通过则**立即非 0 退出**；并**删除**原 `else` 分支（不再存在「缺失 ⇒ 跳过」的代码路径）：

```bash
# ---------- 0. 门禁可用性检查（fail-closed，必须早于任何副作用） ----------
if [ ! -f "$TUNNEL_GATE" ] || [ ! -x "$TUNNEL_GATE" ]; then
  echo "❌ 门禁脚本缺失或不可执行：$TUNNEL_GATE" >&2
  ...
  exit 1
fi
```

第 4 步的门禁调用改为无条件 `if ! "$TUNNEL_GATE"; then … exit 1; fi`。

### 缺口 2（P1）：`count` 落在 `2..MAX` 时，输出自相矛盾且 exit 0

**根因**：判据与文案**各算各的**。原脚本有两条独立的判定链：
`count > MAX` ⇒ 失败（EXIT_MULTI），而末尾的兜底分支
`echo "✅ 检测到 ${count} 个 connector，未超过允许上限 ${MAX_ALLOWED_CONNECTORS}…"; exit 0`
**没有重新检查 `count > MAX`** —— 它在未变异时是死代码（`count > MAX` 已先拦截），
却是唯一让「把 `>1` 改成 `>2`」这一变异「看起来合法」的出口。
变异后 count=2 / MAX=1 会走进兜底分支 ⇒ 输出「数量 2 / 上限 1 / 未超过上限」+ exit 0。

**修复**：**先算出唯一结论，再由结论渲染文案**（判据与文案同源）：

1. 事实采集阶段新增 `UNMANAGED_COUNT`（未被 launchd 托管的 connector 数；托管状态「未知」按未托管计）。
2. 判定阶段产出唯一 `VERDICT` + `EXIT_CODE`（`if/elif` 短路，**没有**任何
   「数量已超过上限却判通过」的分支）：
   - `no_connector`（count = 0）→ EXIT_NONE(2)
   - `exceeds_limit`（count > 上限）→ EXIT_MULTI(1)
   - `single_unmanaged`（count = 1 且未托管/未知）→ EXIT_UNMANAGED(3)
   - `orphan_present`（count ≥ 2 且存在未托管）→ EXIT_MULTI(1)
   - `ok`（全部被 launchd 托管且未超上限）→ EXIT_OK(0)
3. 文案阶段 `case "$VERDICT"` **只渲染**，不再做任何判定、也不再单独拼「未超过上限」这类字符串。

⇒ 结构上不可能再出现「数量 2 / 上限 1 / 未超过上限 / exit 0」。

### 缺口 3（P2）：`--max-connectors` 放宽后孤儿可静默共存

**根因**：兜底分支让 `count = 2`（含孤儿）在放宽上限后 exit 0 ⇒ **孤儿互顶风险没有上限豁免**。

**修复**：把「有没有未被 launchd 托管的 connector」提成**独立于数量上限**的判据
（`orphan_present` 分支）。`--max-connectors` / `TUNNEL_MAX_CONNECTORS` 现在**只放宽数量**，
**不豁免孤儿**；文档同步写明「孤儿豁免不存在」。
同时把托管状态「未知」从原来的「按通过处理」改为**按未托管处理**（无法证明托管 ⇒ fail-closed）。

---

## 2. 涉及路径

| 文件 | 变更 |
|---|---|
| `deploy/docker/scripts/check-tunnel-connector-count.sh` | 判定与文案同源（VERDICT 单点）；新增「未托管 ⇒ 拒绝」独立判据；托管状态未知按未托管 |
| `deploy/docker/scripts/test-check-tunnel-connector-count.sh` | 自测 5 → **10 场景**；新增接入点 fail-closed 断言（stub 屏蔽真实副作用） |
| `deploy/docker/bring-up-test-version.sh` | 新增第 0 步「门禁可用性 fail-closed 检查」；删除「缺失 ⇒ 跳过」分支 |
| `deploy/docker/README.md` | 7.1 节同步：fail-closed 行为表、新判据表、孤儿豁免不存在的说明 |

**未触碰**：`backend/` 任何文件、`deploy/docker/docker-compose.test.yml`、其他 `deploy/` 文件。

---

## 3. 自测输出（编排方复跑用）

```bash
bash deploy/docker/scripts/test-check-tunnel-connector-count.sh
```

```
=== 隧道 connector 门禁自测 ===
被测脚本：…/deploy/docker/scripts/check-tunnel-connector-count.sh
被测接入点：…/deploy/docker/bring-up-test-version.sh
✅ 场景① 0 个 connector（隧道未运行）：期望 nonzero，实际退出码 2
✅ 场景② 1 个权威 connector（launchd 托管）：期望 zero，实际退出码 0
✅ 场景③ 2 个 connector（权威 + 孤儿）：期望 nonzero，实际退出码 1
✅ 场景④ 3 个 connector：期望 nonzero，实际退出码 1
✅ 场景⑤ 1 个 connector 但未被 launchd 托管（孤儿独占）：期望 nonzero，实际退出码 3
✅ 场景⑥ 门禁脚本缺失 ⇒ bring-up 拒绝继续：退出码 1（副作用：docker=0 launchctl=0）
✅ 场景⑦ 放宽 --max-connectors 2 且存在孤儿 ⇒ 仍拒绝：期望 nonzero，实际退出码 1
✅ 场景⑧ 2 个 connector 全部被托管 ⇒ 仍超过上限：期望 nonzero，实际退出码 1
✅ 场景⑨ 门禁脚本不可执行 ⇒ bring-up 拒绝继续：退出码 1（副作用：docker=0 launchctl=0）
✅ 场景⑩ 门禁存在但未通过 ⇒ bring-up 中止：退出码 1（副作用：docker=1 launchctl=0）
=== 自测汇总：通过 10，失败 0 ===
✅ 自测全部通过
```

**真实退出码**（⛔ 不用管道里的 `$?`）：

```bash
bash deploy/docker/scripts/test-check-tunnel-connector-count.sh >/dev/null 2>&1; echo $?
# → 0
```

**退出码语义**（未被变异时实测）：

| 场景 | 退出码 |
|---|---|
| ① 0 个 connector | 2 |
| ② 1 个且被 launchd 托管 | 0 |
| ③ 2 个（权威 + 孤儿） | 1 |
| ④ 3 个 connector | 1 |
| ⑤ 1 个但未被托管 | 3 |
| ⑥ 门禁脚本缺失 ⇒ bring-up 拒绝 | 1 |
| ⑦ `--max-connectors 2` + 孤儿 | 1 |
| ⑧ 2 个全部被托管（超上限） | 1 |
| ⑨ 门禁脚本不可执行 ⇒ bring-up 拒绝 | 1 |
| ⑩ 门禁存在但未通过 ⇒ bring-up 中止 | 1 |

### 新增场景的实现要点

- **场景⑥/⑨/⑩（接入点）**：自测在临时目录构造**假仓库**（只含 `bring-up-test-version.sh`
  + 空的 `.env.test`），用 `PATH` 前置 **stub 化的 `docker` / `launchctl` / `cloudflared` / `curl`**
  屏蔽一切真实副作用，并让每个 stub 把调用写进日志。
  断言：⑥⑨ ⇒ 退出码非 0 **且 `docker` / `launchctl` 从未被调用**（证明 fail-closed 中止在副作用之前）；
  ⑩ ⇒ 退出码非 0、`docker` 已调用（门禁之前的步骤跑完了）但 `launchctl` **未被调用**
  （证明隧道重启确实被门禁拦住）。
- **场景⑦**：直接调用被测门禁并传 `--max-connectors 2`，fixture 为「1 权威 + 1 孤儿」
  ⇒ 期望非 0（孤儿豁免不存在）。
- **场景⑧**：2 个 connector **全部**被 launchd 托管（构造 launchd 表里两条 label）
  ⇒ 期望非 0（数量超上限）。这条场景正是**堵死缺口 2 的死代码兜底分支**的关键。
- **额外防护**：所有 `nonzero` 场景都断言输出**不含 `✅`**，
  防止再次出现「退出码非 0 但文案说通过」或反之的脱节。

---

## 4. ⭐⭐⭐ 变异鉴别力证据（AC-5 / AC-6）

变异**全部在 `git archive HEAD` 隔离副本**里进行，⛔ **未改动共享 worktree 的生产文件**。

工作副本 `worktree` 的三个生产文件 md5（**变异前 = 变异后**）：

```
e9b4e9571ab6f7ad7d4247dbb30326b2  deploy/docker/scripts/check-tunnel-connector-count.sh
a14ea63055861bffc247accdbf2473e4  deploy/docker/scripts/test-check-tunnel-connector-count.sh
137c40789d2d26bf7feb60933418f49d  deploy/docker/bring-up-test-version.sh
```

（变异前后两次 `md5 -q` 输出完全一致 —— 见下方命令记录）

| # | 变异 | 副本自测退出码 | 变红场景（实测） |
|---|---|---|---|
| ① | 比较式 `count > $MAX_ALLOWED_CONNECTORS` ⇒ `count > $((MAX_ALLOWED_CONNECTORS + 1))`（即「>1 判定」改成「>2 判定」） | **1（红）** | 场景⑧ 2 个 connector 全部被托管 ⇒ 仍超过上限：期望 nonzero，实际退出码 **0** |
| ①b | 默认上限 `TUNNEL_MAX_CONNECTORS:-1` ⇒ `:-2`（等价于「>1 判定」改成「>2 判定」） | **1（红）** | 场景⑧ 同上 |
| ② | 「存在未托管 connector ⇒ 拒绝」判定放宽：`UNMANAGED_COUNT -gt 0` ⇒ `-gt 999` | **1（红）** | 场景⑤ 期望 nonzero 实际 **0**；场景⑦ 期望 nonzero 实际 **0** |
| ③ | **接入点**：门禁脚本缺失的 fail-closed 分支改成「warning + 继续」（去掉 `exit 1`） | **1（红）** | 场景⑥ 与 场景⑨ 变红（`docker` 被调用了 ⇒ 未 fail-closed） |
| ④ | **接入点**：门禁未通过的 fail-closed 分支改成「warning + 继续」（去掉 `exit 1`） | **1（红）** | 场景⑩ 变红（`launchctl` 被调用了 ⇒ 隧道重启未被拦住） |

**结论**：**5 种变异全部让自测变红**，其中 ③④ 直接证明**接入点本身被测到**（不是只有脚本被测）。

**复现命令**（不改动生产文件）：

```bash
REPO=/Volumes/software/new-code/autograph.ai/.worktrees/t_927ec898
COPY=$(mktemp -d); ( cd "$REPO" && git archive HEAD ) | tar -x -C "$COPY"
# 在 $COPY 内改判定 → 跑自测 → 删副本
bash "$COPY/deploy/docker/scripts/test-check-tunnel-connector-count.sh"; echo $?
rm -rf "$COPY"
```

**md5 前后对比**（worktree 生产文件字节未变）：

```
变异前：
e9b4e9571ab6f7ad7d4247dbb30326b2  check-tunnel-connector-count.sh
a14ea63055861bffc247accdbf2473e4  test-check-tunnel-connector-count.sh
137c40789d2d26bf7feb60933418f49d  bring-up-test-version.sh
变异后（跑完 5 种变异）：
e9b4e9571ab6f7ad7d4247dbb30326b2  check-tunnel-connector-count.sh
a14ea63055861bffc247accdbf2473e4  test-check-tunnel-connector-count.sh
137c40789d2d26bf7feb60933418f49d  bring-up-test-version.sh
```

---

## 5. 如何验证

- [x] `bash deploy/docker/scripts/test-check-tunnel-connector-count.sh` ⇒ 10/10 通过，真实退出码 0
- [x] AC-1：`bring-up-test-version.sh` 门禁脚本**缺失**（场景⑥）/ **不可执行**（场景⑨）⇒ 非 0 退出，
      且 `docker` / `launchctl` **零调用**（断言在自测里）
- [x] AC-2：判定段只有一处 `VERDICT`/`EXIT_CODE` 赋值，文案段 `case "$VERDICT"` 只渲染；
      `grep "未超过允许上限"` 在脚本中只剩**通过分支**的一处（通过时 count ≤ 上限，语义自洽）
- [x] AC-3：`count=2 / MAX=1` ⇒ 退出码 1（场景③）；`count=2 / MAX=2` ⇒ **仍为 1**（场景⑦）
- [x] AC-4：场景⑥ / 场景⑦ 已加入自测
- [x] AC-5：5 种变异全部让自测变红（见第 4 节）
- [x] AC-6：变异③④ 证明接入点被测到
- [x] AC-7：真实退出码语义正确（`cmd >/dev/null 2>&1; echo $?`，不用管道 `$?`）
- [x] AC-8：`backend/` 零改动；仅改 `deploy/docker/` 下 4 个文件 + 本交接文档
- [x] AC-10：README 7.1 节已补 fail-closed 行为表与「孤儿豁免不存在」说明

---

## 6. 风险 / 未做项

- **未做**：门禁脚本自身被**篡改**（判据被改写成永远通过）无法被本门禁自证。
      变异鉴别力只能证明「自测能抓住判据退化」，不能证明「判据本身正确」。
      真实权威性依赖代码评审 + 本交接文档的 md5 记录。
- **未做**：`bring-up-test-version.sh` 的真实环境（OrbStack / 真实 launchd）端到端跑通未在本轮执行 ——
      接入点改动只做了**隔离副本 + stub 副作用屏蔽**级别的验证（环境不允许在 CI 里起 OrbStack）。
      需要在有 OrbStack 的机器上手工跑一次 `bring-up-test-version.sh` 确认。
- **行为变更（对运维可见）**：
  1. 门禁脚本缺失 ⇒ 恢复流程**从「跳过并继续」变为「直接失败」**。这是刻意的 fail-closed，
     但意味着**任何删除/改名该脚本的旧操作手册都会开始报错** —— 需同步更新操作文档。
  2. 托管状态「未知」⇒ 原来按通过处理，现在按**未托管（失败）**处理。
     若某环境无法提供 launchd 快照，门禁会持续失败 —— 这是有意的 fail-closed 取舍。
  3. `--max-connectors` / `TUNNEL_MAX_CONNECTORS` 放宽到 ≥2 **不再**能让孤儿合法；
     若确有并行隧道需求，需另设计「多隧道按隧道名分组」的判据，而不是复用数量上限。
- **未触碰**：`deploy/docker/docker-compose.test.yml`、`backend/` 全部内容。
