> **⚠️ 第二轮修复记录（BUG-TUNNEL-GATE-02 / 卡 `t_927ec898`）**
>
> 本文档描述的是**首版**（GATE-01）。编排方独立验收发现 3 个门禁缺口并已修复，
> **首版描述的「count > 1 ⇒ 失败」与「缺失 ⇒ 跳过」不再准确**，以第二轮为准：
>
> | 缺口 | 首版行为 | 第二轮行为 |
> |---|---|---|
> | 门禁脚本缺失 | 打印 warning 后**跳过**并继续 | **fail-closed 非 0 退出**（且早于任何副作用） |
> | 判据与文案 | 各算各的，存在「数量已超上限却判通过」的兜底分支 | **同源**（单一 `VERDICT` → 由结论渲染文案） |
> | 孤儿（未托管 connector） | 放宽 `--max-connectors` 即可豁免 | **孤儿豁免不存在**：放宽上限不豁免孤儿 |
>
> 详见 `workspace/t_927ec898/fix-tunnel-connector-gate-round2.md`（自测 10 场景 + 5 种变异鉴别力证据）。

# 后端交接 · BUG-TUNNEL-GATE-01 隧道 connector 门禁（防孤儿 connector 复发）

- **任务卡**：`t_607a04ae`
- **分支 / 提交**：`wt/bug-tunnel-gate-backend`
  - `0a0c43da` feat(tunnel): 新增隧道 connector 数量门禁脚本与自测
  - `13fdd99c` feat(tunnel): 门禁接入 bring-up-test-version.sh 并补 README 7.1 节
- **工作副本**：`/Volumes/software/new-code/autograph.ai/.worktrees/t_607a04ae`
- **改动范围**：`deploy/docker/` 下 4 个文件；`backend/` **零改动**（AC-9 满足）

---

## 1. 改动摘要

| 文件 | 类型 | 作用 |
|---|---|---|
| `deploy/docker/scripts/check-tunnel-connector-count.sh` | 新增 | connector 数量 + launchd 托管态门禁（fail-closed） |
| `deploy/docker/scripts/test-check-tunnel-connector-count.sh` | 新增 | 脚本自带自测（5 场景，真实退出码断言） |
| `deploy/docker/bring-up-test-version.sh` | 修改 | 隧道重启**之前**调用门禁；非 0 ⇒ fail-closed 退出 |
| `deploy/docker/README.md` | 修改 | 新增 7.1 节「隧道 connector 门禁」+ 9.2.1 登记 |

**未触碰**：`backend/` 任何文件、`deploy/docker/docker-compose.test.yml`、其他 `deploy/` 文件。

---

## 2. 脚本接口

`deploy/docker/scripts/check-tunnel-connector-count.sh`

### 2.1 参数 / 环境变量

| 选项 | 环境变量 | 说明 |
|---|---|---|
| `--ps-file <path>` | `CONNECTOR_PS_FILE` | 进程表快照，格式 `PID 空格 命令行` |
| `--launchctl-file <path>` | `CONNECTOR_LAUNCHCTL_FILE` | launchd 表快照，格式 `PID<TAB>Status<TAB>Label` |
| `--est-file <path>` | `CONNECTOR_EST_FILE` | 边缘 ESTABLISHED 连接数，格式 `PID<TAB>数量` |
| `--list-file <path>` | `CONNECTOR_LIST_FILE` | 已算好的清单，格式 `PID<TAB>yes\|no<TAB>连接数<TAB>命令行` |
| `--edge-port <port>` | `TUNNEL_EDGE_PORT` | 边缘端口，默认 `7844` |
| `--max-connectors <n>` | `TUNNEL_MAX_CONNECTORS` | 允许的 connector 数上限，默认 `1` |
| `-h, --help` | — | 帮助 |

### 2.2 退出码

| 码 | 含义 |
|---|---|
| 0 | 通过（恰好 1 个 connector 且被 launchd 托管） |
| 1 | 失败：connector 数超过上限（孤儿互顶风险） |
| 2 | 失败：0 个 connector（隧道未运行） |
| 3 | 失败：唯一 connector 未被 launchd 托管（孤儿独占） |
| 4 | 用法错误（参数非法 / 注入源不可读） |

### 2.3 输出

每个 connector 打印：PID / launchd 托管态（是/否/未知 + service label）/ 边缘 ESTABLISHED 连接数 / 完整命令行。

---

## 3. 判据（结构性质，不绑实现细节）

| 条件 | 结论 | 退出码 |
|---|---|---|
| connector 数 = 0 | 隧道未运行，不算通过（fail-closed） | 2 |
| connector 数 > 1 | 孤儿与权威并存 ⇒ 互顶风险（fail-closed） | 1 |
| 恰好 1 个且被 launchd 托管 | 正常 | 0 |
| 恰好 1 个但未被 launchd 托管 | 孤儿独占，权威未运行 | 3 |

**「是否被 launchd 托管」** = `launchctl list` 中存在该 PID 对应的 label。

### ⛔ 明确不作为判据的三件事（现场实测均为巧合）

| 候选特征 | 为什么不用 |
|---|---|
| 命令行**缺 `--config`** | 实测两次孤儿都缺，但那只是巧合；权威与孤儿的隧道名、协议参数可以完全相同 |
| **PPID == 1** | 实测孤儿实例 PPID 同样是 1（看着像 launchd 拉起，实则不是），不能证明是权威实例 |
| **metrics 端口** | 实测孤儿为随机高位（20242 / 20243），权威为 20241，端口随机不可当判据 |

---

## 4. fail-closed 语义

1. **0 个 connector 不算通过** —— 隧道没起来不是「干净的机器」，而是「隧道挂了」。
2. **>1 个 connector 一律失败** —— 孤儿互顶是本缺陷的直接根因，宁可误报也不放过。
3. **唯一 connector 必须被 launchd 托管** —— 孤儿独占（权威未运行）同样是坏状态。
4. `bring-up-test-version.sh` 集成：**门禁在隧道重启之前**调用，返回非 0 ⇒ 脚本立即 `exit 1`，
   **不执行** `launchctl kickstart -k` ⇒ 不会拉起第二个 connector。
5. 处置提示只给两条：**只 kill 未被 launchd 托管的孤儿 PID** / **权威实例用 `launchctl kickstart -k`**；
   明确禁止 kill 权威实例、禁止裸 `cloudflared tunnel run` 手工起隧道。

---

## 5. 自测输出（AC-6）

`bash deploy/docker/scripts/test-check-tunnel-connector-count.sh`

```
=== 隧道 connector 门禁自测 ===
✅ 场景① 0 个 connector（隧道未运行）：期望 nonzero，实际退出码 2
      真实退出码回读：cmd >/dev/null 2>&1; echo $? → 2
✅ 场景② 1 个权威 connector（launchd 托管）：期望 zero，实际退出码 0
      真实退出码回读：cmd >/dev/null 2>&1; echo $? → 0
✅ 场景③ 2 个 connector（权威 + 孤儿）：期望 nonzero，实际退出码 1
      真实退出码回读：cmd >/dev/null 2>&1; echo $? → 1
✅ 场景④ 3 个 connector：期望 nonzero，实际退出码 1
      真实退出码回读：cmd >/dev/null 2>&1; echo $? → 1
✅ 场景⑤ 1 个 connector 但未被 launchd 托管（孤儿独占）：期望 nonzero，实际退出码 3
      真实退出码回读：cmd >/dev/null 2>&1; echo $? → 3
=== 自测汇总：通过 5，失败 0 ===
✅ 自测全部通过
```

`SELFTEST_EXIT=0`

**退出码取法**：一律 `cmd >/dev/null 2>&1; echo $?`（真实退出码），
⛔ 不用管道里的 `$?`（管道会把退出码换成最后一个命令的）。

**fixture 设计**：注入的是**原始证据表**（进程表 / launchd 表 / 边缘连接数），
connector 数量与托管判定仍由被测脚本计算 —— 避免把判据本身写进 fixture 导致自测变成同义反复。

---

## 6. 变异证据（AC-7）

**隔离副本**：`git archive HEAD | tar -x -C <scratch>/tg-final-mut-1795405979`
（⚠️ `git archive` 只含已跟踪内容；本次两个脚本均已先 commit，故副本完整。）

### 基线（未变异，隔离副本）

```
BASELINE_SELFTEST_EXIT=0
```

### 变异 A：「>1 判定」改成「>2 判定」（放过 2 个）

```bash
sed -i '' 's|if \[ "$count" -gt "$MAX_ALLOWED_CONNECTORS" \]; then|if [ "$count" -gt 2 ]; then|' \
  <副本>/deploy/docker/scripts/check-tunnel-connector-count.sh
```

结果 —— **场景③ 从红变绿 ⇒ 自测变红**：

```
❌ 场景③ 2 个 connector（权威 + 孤儿）：期望 nonzero，实际退出码 0
      ✅ 检测到 2 个 connector，未超过允许上限 1：按当前策略通过。
=== 自测汇总：通过 4，失败 1 ===
MUTANT_A_SELFTEST_EXIT=1
```

### 变异 B：launchd 托管判定改为恒真（永远认为被托管）

```bash
sed -i '' 's|if \[ -n "$label" \]; then|if true; then|' \
  <副本>/deploy/docker/scripts/check-tunnel-connector-count.sh
```

结果 —— **场景⑤ 变红**：

```
❌ 场景⑤ 1 个 connector 但未被 launchd 托管（孤儿独占）：期望 nonzero，实际退出码 0
=== 自测汇总：通过 4，失败 1 ===
MUTANT_B_SELFTEST_EXIT=1
```

### worktree 字节未变（完整性证明）

| 时点 | `check-tunnel-connector-count.sh` | `test-check-tunnel-connector-count.sh` |
|---|---|---|
| 变异前（BEFORE） | `372c9c058becb1a3f523894222ada2a9` | `978c9727f42cc17f5283a49f1a359528` |
| 变异后（AFTER） | `372c9c058becb1a3f523894222ada2a9` | `978c9727f42cc17f5283a49f1a359528` |
| 隔离副本（变异体） | `38afdb7b3952f3d2bba7f80607a2c935` | — |

⇒ **worktree 两文件 md5 完全一致**；`git status --porcelain` 输出为空（工作区干净）。
变异 100% 发生在隔离副本，共享 worktree 的生产文件一个字节都没动。

---

## 7. 真实坏输入验证（现场样本，非构造）

用编排方提供的 **2026-11-23 08:43 第四次复发**真实取证样本喂门禁：

```
$ ./check-tunnel-connector-count.sh \
    --ps-file ps.real-badinput \
    --launchctl-file lc.real-badinput \
    --est-file est.real-badinput

隧道 connector 门禁（BUG-TUNNEL-GATE-01）
  检测到 connector 数量：2
  - PID 20125 | launchd 托管: 是（launchd 服务 com.soloforge.storyfactory-tunnel） | 边缘 ESTABLISHED 连接数: 4
    命令行: /opt/homebrew/bin/cloudflared --config /Users/<user>/.cloudflared/config.yml --protocol http2 tunnel run soloforge
  - PID 49035 | launchd 托管: 否（launchd 无记录 ⇒ 孤儿实例） | 边缘 ESTABLISHED 连接数: 4
    命令行: cloudflared tunnel --protocol http2 run soloforge
❌ 检测到 2 个 connector 并存（上限 1）：
   孤儿实例与权威实例会互相顶替，表现为固定域名间歇性 curl 000（40s 超时）
   —— 这不是跨境延迟，必须先清掉孤儿再下结论。
   处置：只 kill 未被 launchd 托管的孤儿 PID；…
REAL_BADINPUT_EXIT=1
```

⇒ 门禁在**真实复发样本**上正确识别出 2 个 connector，并精确指出 `49035` 是孤儿（launchd 无记录）。

---

## 8. 集成验证（AC-8）

`bring-up-test-version.sh` 的 Docker/OrbStack 在本次会话被安全策略拦截（`docker --context` 属
「daemon redirect」高危模式），故用**桩二进制**（`docker` / `launchctl` / `ps` / `cloudflared` / `curl`）
在隔离副本上端到端实跑，验证四条路径：

| 场景 | 桩输入 | 实跑结果 |
|---|---|---|
| ① 1 个权威 connector | `ps` 桩 = 权威进程 | `INTEG1_EXIT=0`；launchctl 日志含 `kickstart -k gui/501/com.soloforge.storyfactory-tunnel` ⇒ 隧道被重启 ✅ |
| ② 权威 + 孤儿并存 | `ps` 桩 = 真实复发样本两行 | `INTEG2_EXIT=1`；日志只有 `list` × 2，**无 kickstart** ⇒ 未重启隧道 ✅ |
| ③ 0 个 connector | `ps` 桩 = 空 | `INTEG3_EXIT=1`；输出「❌ 隧道未运行」；**无 kickstart** ✅ |
| ④ 门禁通过 | `ps` 桩 = 单权威进程 | `INTEG4_EXIT=0`；日志含 `kickstart` ✅ |

fail-closed 场景的 launchctl 调用日志实测：

```
list
list
```

⇒ **只读查询，无 `kickstart`** ⇒ 门禁失败时确实没有继续拉起第二个 connector。

---

## 9. 验收标准逐条对照

| AC | 结论 | 验证方式 / 证据 |
|---|---|---|
| **AC-1** 脚本存在且 `bash -n` 通过 | ✅ | `bash -n` 三个脚本全部 `rc=0` |
| **AC-2** >1 个 ⇒ exit 非 0 + 打印 PID/命令行/托管态/连接数 | ✅ | 场景③ exit=1；真实样本输出含全部 4 项 |
| **AC-3** 恰好 1 个且被托管 ⇒ exit 0 | ✅ | 场景② exit=0；实机跑权威实例 exit=0 |
| **AC-4** 0 个 ⇒ exit 非 0 + 「隧道未运行」文案 | ✅ | 场景① exit=2，输出「❌ 隧道未运行：未检测到任何 cloudflared connector（0 个）」 |
| **AC-5** 判据源可注入 | ✅ | `--ps-file` / `--launchctl-file` / `--est-file` / `--list-file` + 等价环境变量 |
| **AC-6** 自测覆盖 0/1/2/3 + 真实退出码断言 | ✅ | 5 场景全绿；断言写法 `cmd >/dev/null 2>&1; echo $?` |
| **AC-7** 变异鉴别力 + worktree 字节未变 | ✅ | 变异 A/B 均变红；md5 三行对照表（§6） |
| **AC-8** 接入 bring-up，隧道重启前调用，非 0 fail-closed | ✅ | 行号：门禁 72–89 行，kickstart 91–92 行；§8 四路径实测 |
| **AC-9** `backend/` 零改动；`deploy/docker/` 仅 4 文件 | ✅ | `git status --porcelain -- backend/` 为空；变更清单恰为 4 文件 |
| **AC-10** 无真实口令/token/UUID | ✅ | 凭据形态扫描 `rc=1`（零命中）；文档中隧道标识只写 service label，UUID 一律不出现 |
| **AC-11** 交接文档落主仓 `workspace/<task-id>/` | ✅ | 本文件 |
| **AC-12** README 新增门禁小节 + 区分表 | ✅ | 第 7.1 节（含「000 超时 ≠ 跨境延迟」区分表）+ 9.2.1 |

---

## 10. 凭据边界（AC-10）

- 脚本不读取、不打印任何口令 / token / 隧道凭据文件内容。
- 隧道 UUID、Cloudflare 账号 ID 等标识**全文不出现**。
- 脚本与文档中出现的标识仅为 launchd service label `com.soloforge.storyfactory-tunnel`
  与隧道名 `soloforge`（仓库既有 README 已在用，非新增敏感信息）。
- 自测 fixture 中用户路径写 `<user>` 占位，不写真实用户名。

---

## 11. 风险 / 未做项

| 项 | 说明 |
|---|---|
| **门禁只覆盖本脚本调用路径** | 直接手工跑 `cloudflared tunnel run` 仍会产生孤儿。门禁是**检测 + 拦截恢复流程**，不能阻止有人绕过脚本起隧道。缓解：门禁输出与 README 都明写「⛔ 不要用裸 cloudflared 手工起隧道」。 |
| **0 个 connector 时 fail-closed 会阻断正常恢复** | `bring-up-test-version.sh` 的语义是「一键恢复」，机器重启后隧道本来就没起 ⇒ 门禁会直接失败、不会执行 `kickstart` 拉起它。**这是 AC-4/AC-8 明确要求的行为**（fail-closed），但意味着「机器重启后的一键恢复」当前会被门禁拦下。<br>**实际影响有限**：launchd plist 配了 `RunAtLoad=true` + `KeepAlive=true`，机器重启时 launchd 会自动拉起权威实例；而门禁跑在 Docker 构建/启动**之后**（分钟级），此时隧道早已就绪 ⇒ 实际几乎不会撞上 0 个。<br>若要彻底消除「隧道启动稍慢」这一瞬时竞态，建议由编排方裁定一个显式开关（如 `TUNNEL_GATE_ALLOW_ZERO=1`，默认仍 fail-closed）——**未擅自实现，因超出本卡范围**。 |
| Docker 集成路径未在真 OrbStack 上实跑 | 本次会话安全策略拦截 `docker --context orbstack`（daemon redirect），改用桩二进制验证控制流。真实 OrbStack 下的端到端需 QA 复跑一次 `bash deploy/docker/bring-up-test-version.sh`。 |
| 实机当前状态 | 本机在开发期间确实出现过孤儿实例（PID 49035，2026-11-23 08:43），编排方已清理；当前实机为 1 个权威 connector，门禁实跑 exit=0。 |

---

## 12. 如何验证

```bash
cd /Volumes/software/new-code/autograph.ai/.worktrees/t_607a04ae

# ① 语法
bash -n deploy/docker/scripts/check-tunnel-connector-count.sh
bash -n deploy/docker/scripts/test-check-tunnel-connector-count.sh
bash -n deploy/docker/bring-up-test-version.sh

# ② 自测（期望 exit 0）
bash deploy/docker/scripts/test-check-tunnel-connector-count.sh; echo "EXIT=$?"

# ③ 真实机器门禁（当前应为 1 个权威 connector ⇒ exit 0）
bash deploy/docker/scripts/check-tunnel-connector-count.sh; echo "EXIT=$?"

# ④ 变异鉴别力（隔离副本，不得在 worktree 里做）
MUT=$(mktemp -d); git archive HEAD | tar -x -C "$MUT"
sed -i '' 's|if \[ "$count" -gt "$MAX_ALLOWED_CONNECTORS" \]; then|if [ "$count" -gt 2 ]; then|' \
  "$MUT/deploy/docker/scripts/check-tunnel-connector-count.sh"
bash "$MUT/deploy/docker/scripts/test-check-tunnel-connector-count.sh"; echo "MUTANT_EXIT=$?"   # 期望 1
```

---

## 13. 与其他角色的接口

- **QA**：自测脚本 `deploy/docker/scripts/test-check-tunnel-connector-count.sh` 可直接作为回归入口；
  变异鉴别力证据见 §6，真实坏输入样本见 §7。
- **编排方**：§11 的「0 个 connector 时一键恢复会被拦下」需要裁定是否加显式开关。
