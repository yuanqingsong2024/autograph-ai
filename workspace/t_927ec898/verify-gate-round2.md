# BUG-TUNNEL-GATE-02 · 编排方独立验收报告

- 验收时间：2026-11-23 12:30–12:50
- 验收对象：`wt/bug-tunnel-gate-round2-backend`（`01cebc0e` + `76c22ec5`）→ 合并为 develop `9b715004`
- 前序卡：`t_607a04ae`（BUG-TUNNEL-GATE-01 首版，已合并 `16ef0c21`）

## ✅ 三个缺口的修复确认（均实跑复现，非推理）

| 缺口 | 修复位置 | 实测结果 |
|---|---|---|
| ① 门禁脚本缺失 ⇒ 静默跳过 | `bring-up-test-version.sh` **第 0 步**（早于任何副作用） | 脚本缺失 / 不可执行 ⇒ 退出码 1，且**副作用计数 docker=0 launchctl=0**（未执行任何后续动作） |
| ② 判据与文案脱节 | `check-tunnel-connector-count.sh` 改为**先算 VERDICT + EXIT_CODE，再由结论渲染文案** | 死代码兜底分支消除；不存在「数量 2 / 上限 1 / 未超过上限」这类自相矛盾输出 |
| ③ 孤儿豁免 | 新增 R3 规则：`count >= 2 且存在未托管 connector ⇒ 失败`（**放宽上限也不豁免**） | `--max-connectors 2` + 存在孤儿 ⇒ 退出码 1；2 个全托管仍超上限 ⇒ 退出码 1 |

## ✅ 自测

主仓复跑 `deploy/docker/scripts/test-check-tunnel-connector-count.sh` ⇒ **10/10 通过**，RC=0。
退出码语义正确：0（1 个权威）/ 1（超上限）/ 2（0 个）/ 3（孤儿独占）。
新增场景：⑥脚本缺失、⑦放宽上限+孤儿、⑧2 个全托管、⑨脚本不可执行、⑩接入点中止。

## ⭐⭐⭐ 编排方独立变异鉴别力复核（3 种，全部变红）

在 `git archive HEAD` 隔离副本里变异，跑副本自测：

| 变异 | 副本自测 RC | 结论 |
|---|---|---|
| ① `[ "$count" -gt "$MAX_ALLOWED_CONNECTORS" ]` → `-gt 2` | 1 | 🔴 变红（场景⑧ 失败） |
| ② `elif [ "$UNMANAGED_COUNT" -gt 0 ]` → `elif false` | 1 | 🔴 变红（场景⑤⑦ 失败） |
| ③ 接入点 `if ! "$TUNNEL_GATE"` → `if false` | 1 | 🔴 变红（场景⑩ 失败，且 launchctl 副作用=1 被捕获） |

worktree 三个文件 md5 前后一致 ⇒ **未污染共享工作区**：
`check-tunnel-connector-count.sh` `e9b4e9571ab6`｜`test-…` `a14ea6305586`｜`bring-up-…` `137c40789d2d`

## ⭐⭐⭐⭐ 真实环境故障注入（决定性证据）

不是 fixture —— 真拉起一个孤儿 connector：

```
注入：cloudflared tunnel --protocol http2 run soloforge  ⇒ PID 59913
门禁：RC=1，正确识别
      - PID 20125 launchd 托管: 是（com.soloforge.storyfactory-tunnel），ESTABLISHED 4
      - PID 59913 launchd 托管: 否（launchd 无记录 ⇒ 孤儿实例），ESTABLISHED 4
固定域名 6 次探测：000 200 000 200 000 200   ← 交替超时【复现】
清理孤儿后：门禁 RC=0；域名 6/6 全 200
```

⇒ **实证「孤儿互顶 ⇒ curl 000」这一根因链**（不是推断），
同时实证门禁在**真实进程状态下**能正确区分权威 / 孤儿并拦下。

## 当前状态（2026-11-23 12:50）

- develop `9b7150047c76`，Gitee / GitHub / 本地三端一致
- 四容器 healthy；固定域名 6/6 全 200
- 仅 1 个 connector：PID 20125（launchd 权威）
- 改动范围：仅 `deploy/docker/` 4 个文件 + `workspace/` 交接文档；**`backend/` 零改动**
