# 后端交接 · TUNNEL-1 · 部署脚本 launchd 判断恒为假

任务卡：`t_a2ddfd6f`　分支：`fix/ag-r8-tunnel1-launchd-iff`　角色：backend

---

## 一、根因（实测复现，非猜测）

`deploy/docker/bring-up-test-version.sh` 第 16 行 `set -euo pipefail` 与隧道重启判断
`launchctl list | grep -q "$TUNNEL_LAUNCHD_SERVICE"` 相互作用：

1. `grep -q` 一旦匹配到就**立即退出**并关闭管道读端；
2. 上游 `launchctl list` 仍在写入 ⇒ 写入时收到 **SIGPIPE**，进程以 141 退出；
3. `pipefail` 下管道退出码 = **141（非 0）** ⇒ `if` 条件被判为**假** ⇒ 恒走 else 分支。

实测证据（本机）：

```
$ set -o pipefail; launchctl list | grep -q com.autograph.storyfactory-tunnel; echo $?
141                                    # 匹配成功却返回 141，印证 SIGPIPE 根因
$ set +o pipefail; launchctl list | grep -q com.autograph.storyfactory-tunnel; echo $?
0                                      # 关掉 pipefail 才返回 0
$ launchctl print gui/$(id -u)/com.autograph.storyfactory-tunnel; echo $?
0                                      # print 查真实服务 ⇒ 存在
$ launchctl print gui/$(id -u)/com.autograph.NOSUCH-XYZ; echo $?
113                                    # print 查不存在服务 ⇒ 非 0
```

而服务**确实存在且在运行**：`launchctl print` 显示 `state = running`。

---

## 二、影响

1. 「重启隧道以清理孤儿 connector」这一**已设计的兜底手段从未真正执行**——脚本里这项是死的。
2. 历史上孤儿 connector 互顶导致固定域名间歇 000 已**复发 5 次**；这条兜底失效 ⇒ 故障域收窄手段失效。
3. ⚠️ 告警文案误导：打印「未找到 launchd 服务」，但服务其实在 ⇒ 排障往错误方向查。

---

## 三、修法

只改 `deploy/docker/bring-up-test-version.sh`，**三处外科手术式改动**：

1. **新增 `launchd_service_exists()` 辅助函数**，用 `launchctl print "gui/$(id -u)/$1"` 判存在性：
   - 不经过管道 ⇒ 无 SIGPIPE；
   - 判据是 **launchd 表里服务条目的真实存在性**，不是命令行弱字符串匹配（满足验收「判据必须是真实状态」）；
   - 服务存在 ⇒ exit 0；不存在 ⇒ exit 非 0（实测 113）。
2. **隧道重启分支改用该函数**：`if launchd_service_exists "$TUNNEL_LAUNCHD_SERVICE"; then kickstart ...`
3. else 分支的告警文案补 `>&2`（本就是异常路径，应走 stderr）。

⛔ 未触碰：门禁脚本 `check-tunnel-connector-count.sh`（fail-closed 语义完整保留）、
镜像构建 / migrate / 健康等待 / 端到端验收段、邻居项目 `soloforge` 隧道。

---

## 四、自动化测试 + 变异验证

新增场景（`deploy/docker/scripts/test-check-tunnel-connector-count.sh`，套件从 22 个用例扩到 29 个）：

- **⑲ 服务存在 ⇒ 判定存在**（stub `print` exit 0）→ KICKSTART。
- **⑳ 服务不存在 ⇒ 判定不存在**（stub `print` exit 113，list 也无该项目）→ WARN。
- **㉑ 变异前提**：确认旧写法 `list|grep -q` 在 list 含该项目服务时判存在（保证变异体前提成立，
  不是靠 stub 太小侥幸通过）。
- **㉑b/㉑c 决定性分离（变异验证）**：构造「list 查不到 / print 报存在」的分歧 stub——
  旧写法看 list ⇒ WARN，新写法看 print ⇒ KICKSTART，结论相反 ⇒ 退回旧写法必然打红。
- **㉒/㉒b 静态守卫**：接入点不得出现 `launchctl list | grep`；必须用 `launchctl print "gui/$(id -u)/$1"`。

### 端到端变异测试（mutation testing，证明测试非空洞）

`deploy/docker/scripts/mutate-verify-tunnel-launchd-iff.sh`：在**临时仓库树**里把生产函数
注入变异（退回 `list|grep -q`），再把整套件指向变异树跑：

```
场景㉑b ⛔ 期望 KICKSTART，实际 WARN（rc=0）      # 变异体被判错
场景㉒  ⛔ 接入点出现了 list|grep（不该出现）
场景㉒b ⛔ 接入点缺少 launchctl print（必需）
=== 自测汇总：通过 26，失败 3 ===
=== 变异树套件退出码：1 ===  ✅ 变异被杀死 ⇒ 测试有效
```

变异后打红（exit 1），还原后套件 29/29 全绿（exit 0）——**测试确实能抓到本缺陷**。

> 备注：曾尝试用 SIGPIPE 时序做变异，但纯 bash stub 无论输出多大都在 grep 退出前写完
> ⇒ rc=0（不可靠，只有真实 launchctl 启动慢才稳定触发 141）。故改用上述**确定性**的
> 「list/print 分离」变异，避免 flaky 测试。

---

## 五、PID 对照（验收：不误伤邻居项目隧道）

本卡按验收标准**未执行 `kickstart`**（线上隧道由 orchestrator 部署时统一操作），因此
PID 无「流程前/后」变化可言。此处贴出**全程真实快照**作为不误伤证据：

| 隧道 | launchd 服务 | 任务卡记录 PID | 本次会话实测 PID | 变化 |
|------|--------------|----------------|------------------|------|
| **autograph-preview**（本项目） | com.autograph.storyfactory-tunnel | 94706 | 43176 | 变了（orchestrator 期间重启过，非本卡所为） |
| **soloforge**（邻居项目 ⛔） | com.soloforge.storyfactory-tunnel | 13280 | **13280（全程不变）** | 无 |

`git status` 全程仅 `deploy/docker/bring-up-test-version.sh`、
`deploy/docker/scripts/test-check-tunnel-connector-count.sh`、
`deploy/docker/scripts/mutate-verify-tunnel-launchd-iff.sh` 三个文件，未动任何隧道进程。

---

## 六、如何验证

```bash
# 1) 全量自测（29 用例，含 TUNNEL-1 的 ⑲⑳㉑㉑b㉑c㉒㉒b）
bash deploy/docker/scripts/test-check-tunnel-connector-count.sh
#    期望：通过 29，失败 0，exit 0

# 2) 端到端变异验证（临时树，无真实副作用）
bash deploy/docker/scripts/mutate-verify-tunnel-launchd-iff.sh "$(pwd)"
#    期望：变异被杀死，套件打红 exit 1

# 3) 真实存在性判断（只读，无副作用）
launchctl print "gui/$(id -u)/com.autograph.storyfactory-tunnel" >/dev/null 2>&1 && echo EXISTS || echo MISSING
#    本机期望 EXISTS
```

真正执行 kickstart（重启隧道）由 orchestrator 在部署时跑 `bash deploy/docker/bring-up-test-version.sh`；
修完后该步会打印 `==> 重启 launchd 托管的权威实例：com.autograph.storyfactory-tunnel` 并真正 kickstart。

---

## 七、风险 / 未做项

- 本卡**未执行** kickstart / 未重启任何隧道（遵守验收约束）。
- 门禁 `check-tunnel-connector-count.sh` 的 fail-closed 语义**零改动**（git diff 确认）。
- 孤儿 connector 的「kill 孤儿 PID」处置仍依赖门禁输出人工执行；本卡只让「kickstart 权威实例」
  这一兜底真正生效，未引入自动 kill（属架构决策范围，不在本卡）。
- SIGPIPE 根因写法在本仓库其它脚本是否存在未逐一排查（超出本卡范围，仅修被点名的接入点）。
