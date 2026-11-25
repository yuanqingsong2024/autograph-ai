# BUG-TUNNEL-GATE-03 · 隧道隔离后的 connector 门禁收敛

- 卡号：`t_8e003977`
- 产出路径：`workspace/t_8e003977/fix-tunnel-gate-tunnel-isolation.md`
- 取数时刻：2026-11-25 +0800
- 交付说明：worker（backend / run 166）完成实现后因模型侧 API 超时与上下文膨胀未能提交；
  **由编排方（orchestrator）接管收尾**。实现的独立验收由编排方亲自执行（见下），
  非采信 worker 自报。

---

## 1. 目标

隧道拆分后（Autograph → `autograph-preview`，StoryFactory → `soloforge`），
把 connector 门禁的判据收敛到**只统计本项目隧道**，并把接入点
`bring-up-test-version.sh` 从操作邻居项目改为只操作本项目。

拆分前门禁统计「所有 cloudflared tunnel runner」⇒ 会把邻居的 connector 一并计入
⇒ 恒红 RC=1 ⇒ 门禁失效（实测：真实环境下旧门禁 RC=1，误报「3 个 connector」，
其中 2 个属于 `soloforge`）。

---

## 2. 上下文文件

- `workspace/handoff-20261122/tunnel-isolation-split-2026-11-25.md` —— 隧道拆分决策与历史时间线
- `workspace/handoff-20261122/tunnel-isolation-verification-2026-11-25.md` —— 拆分后的隔离实测证据
- `workspace/t_927ec898/verify-gate-round2.md` —— 上一轮门禁（BUG-TUNNEL-GATE-01/02）验收报告
- `deploy/docker/scripts/check-tunnel-connector-count.sh` —— 门禁本体
- `deploy/docker/scripts/test-check-tunnel-connector-count.sh` —— 门禁自测
- `deploy/docker/bring-up-test-version.sh` —— 一键恢复脚本（门禁接入点）

---

## 3. 改动清单

| 文件 | 改动 |
|---|---|
| `deploy/docker/scripts/check-tunnel-connector-count.sh` | 新增隧道归属判据；隧道名 / launchd 服务名收敛为唯一默认变量 + 命令行 / 环境变量覆盖 |
| `deploy/docker/scripts/test-check-tunnel-connector-count.sh` | 自测重构为 20 场景（新增混合隧道、精确名、参数顺序、接入点归属 6 项） |
| `deploy/docker/bring-up-test-version.sh` | 接入点改为只操作本项目 launchd 服务 / 隧道 / 日志路径 |
| `deploy/docker/README.md` | 同步独立隧道架构、门禁能力边界、场景表；订正 `pkill` 因果表述 |

### 3.1 隧道归属判据（核心）

```
按空白切分命令行 → 某个 token 恰好是 "run" → 紧随其后的 token 恰好等于 TUNNEL_NAME
```

- ✅ **精确 token 相等** ⇒ 不是子串匹配（`soloforge` 不会命中 `soloforge-preview`）
- ✅ 只看 `run` 的下一个 token ⇒ 不会命中 `--config .../config-autograph.yml`
- ✅ 不关心 `run` 之前有几个参数、顺序如何 ⇒ 不绑命令行整体形状
- ⛔ 不用 metrics 端口当判据；⛔ 不用 `PPID == 1` 当托管证据（实测孤儿 PPID 同样是 1）

### 3.2 唯一默认值

| 项 | 值 | 覆盖方式 |
|---|---|---|
| 隧道名 | `autograph-preview` | `--tunnel-name` / `TUNNEL_NAME` |
| launchd 服务 | `com.autograph.storyfactory-tunnel` | `--launchd-service` / `TUNNEL_LAUNCHD_SERVICE` |
| 邻居项目（不计入） | `soloforge` / `com.soloforge.storyfactory-tunnel` | — |

⛔ 正文不再散落硬编码字面量，一律引用变量。

---

## 4. 验收标准与实测结果

编排方独立执行，全部在**隔离副本**中变异，worktree 字节未变（md5 前后一致）。

| # | 验收项 | 实测 |
|---|---|---|
| AC-1 | 混合隧道：进程表同时有 `run autograph-preview` + `run soloforge` ⇒ 只数前者，RC=0 | ✅ 场景⑪：数量 1、RC=0 |
| AC-2 | 隧道名精确匹配：同表有 `run soloforge` 与 `run soloforge-preview` ⇒ 只数 1 个 | ✅ 场景⑫：数量 1、RC=0 |
| AC-3 | 隧道名只出现在 `--config` 路径 ⇒ 不计入 | ✅ 场景⑬：数量 0、RC=2 |
| AC-4 | 参数顺序变化（`--config` 在 `run` 之后）⇒ 仍识别 | ✅ 场景⑭：数量 1、RC=0 |
| AC-5 | 只有邻居隧道在跑 ⇒ 本项目数量 0、fail-closed | ✅ 场景⑮：RC=2 |
| AC-6 | 门禁脚本缺失 / 不可执行 ⇒ 接入点拒绝继续 | ✅ 场景⑥⑨⑩，副作用 docker=0 launchctl=0 |
| AC-7 | 接入点不含邻居项目 launchd 服务名 / 隧道名 | ✅ 场景⑰a⑰b⑰d |
| AC-8 | 接入点日志路径为本项目日志 | ✅ 场景⑰c |
| AC-9 | 变异鉴别力：去掉过滤 / 改子串匹配 ⇒ 自测变红 | ✅ 见 §5 |
| AC-10 | 真实环境门禁 RC=0，只计本项目 connector | ✅ 见 §6 |
| AC-11 | 接入点指向本项目 launchd 服务（变异回邻居 ⇒ 变红） | ✅ 见 §5 |
| AC-12 | 真实 PG 全量基线不回退 | ✅ `1502 passed, 0 failed, 8 skipped, 2 xfailed`（本次未改 `backend/`，基线不变） |

---

## 5. 变异鉴别力证据

方法：`shutil.copytree` 复制 `deploy/` 到临时目录 → 改坏副本 → 跑副本自测 → 删副本。
⛔ 全程未修改 worktree / `backend/`；事后 md5 校验 `False`（即未变）。

| 变异 | 自测结果 | 判定 |
|---|---|---|
| 去掉隧道名过滤（`[ "$tok" = "$TUNNEL_NAME" ] && return 0` + `return 1` → `return 0`） | RC=1，通过 16 / 失败 4 | ✅ 已变红 |
| 改成子串匹配（`case "$tok" in *"$TUNNEL_NAME"*)`） | RC=1，通过 19 / 失败 1 | ✅ 已变红 |
| 接入点改回 `com.soloforge.storyfactory-tunnel` | RC=1，通过 19 / 失败 1 | ✅ 已变红 |

worktree md5 校验：3 个脚本修改前后**完全一致**（`before == after` 为 True）。

---

## 6. 真实环境实测

```
$ deploy/docker/scripts/check-tunnel-connector-count.sh
RC=0
  目标隧道：autograph-preview（只统计跑这条隧道的 connector）
  权威 launchd 服务：com.autograph.storyfactory-tunnel
  检测到 connector 数量：1
  其中未被 launchd 托管（含托管状态未知）：0
  不计入的其它隧道 connector 数量：2
    其它隧道的 PID（与本项目故障域无关，不影响判定）：3733 55877
  - PID 95035 | launchd 托管: 是（com.autograph.storyfactory-tunnel）| 边缘 ESTABLISHED 连接数: 4
```

对照：拆分前的旧门禁在同一环境下 RC=1（把邻居的 2 个也计入）⇒ 恒红误报。

---

## 7. 已知边界

- 门禁**不**统计、也**不**应统计邻居隧道的 connector（否则恒红）。
- 门禁判据是「本项目隧道只有 1 个被 launchd 托管的 connector」；
  隧道/边缘链路的**链路层**波动不在门禁职责内。
- 邻居项目（`soloforge-storyfactory`）每次部署仍会裸起一个 `soloforge` connector，
  属于邻居项目自己的故障域，本项目不代为处置。

---

## 8. 阻塞上报

无阻塞。实现与验收均已完成。

如需复核：临时副本变异步骤见 §5；真实环境验证见 §6。


---

## 9. 收尾阶段（编排方接管）新发现的缺陷：BUG-TUNNEL-GATE-04

worker 交付的实现**在真实执行中会崩**。编排方接管后跑真实
`bring-up-test-version.sh` 才发现（worker 的自测是 mock 注入，不真跑 bash 解析）。

### 现象

```
deploy/docker/bring-up-test-version.sh: line 116: TUNNEL_LAUNCHD_SERVICE?: unbound variable
RC=1
```

### 根因

bash 变量名解析： `$VAR` 紧跟**多字节 UTF-8 字符**时，bash 把该字符的首字节
当成变量名的组成部分 ⇒ 变量名被读成 `TUNNEL_LAUNCHD_SERVICE<0xEF>` ⇒ 未绑定报错。

实测（`LC_CTYPE=C.UTF-8`）：

| 写法 | 结果 |
|---|---|
| `echo "值 $V，后面"` | ❌ `V?: unbound variable`（RC=1） |
| `echo "值 ${V}，后面"` | ✅ 正常（RC=0） |
| `echo "值 $V, 后面"`（半角逗号） | ✅ 正常（RC=0） |

⇒ 修法：变量后紧跟非 ASCII 字符时一律用 `${VAR}` 花括号形式。

### 命中两处

| 位置 | 引入时间 | 说明 |
|---|---|---|
| `bring-up-test-version.sh:116` | 本次 worker 改动 | 新引入 |
| `bring-up-test-version.sh:60` | `283fc196`（一键恢复脚本首版） | **既有缺陷**，因 `.env.test` 一直在，该分支从未被执行 ⇒ 一直没暴露 |

### 修复与防护

1. 两处改为 `${VAR}`。
2. 新增**场景⑱**静态守卫：扫描生产脚本中「`$VAR` + 非 ASCII 字符」⇒ 判失败。
3. ⛔ 场景⑱ 用 `python3` 实现，**不用 `grep -P`**：macOS 自带 BSD grep 不支持 `-P`
   （实测 `grep: invalid option -- P`），而 `|| true` 会把该错误吞掉
   ⇒ 场景恒绿 = **假阳性**。这个假阳性是编排方**靠注入缺陷验证「仍绿」才发现的**，
   再次印证「变异后仍绿 ⇏ 用例有鉴别力」。改用 python3 后，
   python3 不可用 / 扫描异常 ⇒ 一律 fail-closed。

### 场景⑱ 鉴别力证据

| 变异 | 自测结果 |
|---|---|
| 基线（已修复） | RC=0，通过 22 / 失败 0 |
| 把 `${ENV_FILE}` 改回 `$ENV_FILE`（副本） | **RC=1**，通过 21 / 失败 1（场景⑱ 接入点项变红）✅ |

worktree md5 前后一致（`before == after` 为 True）。

### 真实端到端验收（修复后）

```
$ bash deploy/docker/bring-up-test-version.sh
RC=0
  /                      HTTP 200
  /login                 HTTP 200
  /dashboard             HTTP 200
  /geo/ai-visibility     HTTP 200
  /api/health            HTTP 200
```

- 跑前 / 跑后 `autograph-preview` PID 均为 95035、soloforge 的 3733 / 55877 均不变
  ⇒ 接入点确实只操作本项目隧道，未触碰邻居。
- 门禁复跑 RC=0，只计本项目 1 个 connector，另 2 个标注「与本项目故障域无关」。
- 固定域名 6/6 全 200。
