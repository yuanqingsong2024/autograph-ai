# 追加记录 · 2026-11-23 11:25 · 孤儿 connector **第四次**复发（门禁立项的直接依据）

## 现象

派发门禁卡 `t_607a04ae` 前的例行复核，发现固定域名 `/api/health` 连续 3 次探测：

```
200  200  000   ← 第 3 次 40 秒超时
```

同时本地网关 9290 全 200 / 4–5 ms，四容器 healthy。

## 根因（同型第四次）

| PID | STARTED | COMMAND | launchd |
|---|---|---|---|
| 20125 | Sun Nov 22 14:08:42 2026 | `/opt/homebrew/bin/cloudflared --config /Users/.../.cloudflared/config.yml --protocol http2 tunnel run soloforge` | ✅ `com.soloforge.storyfactory-tunnel` |
| **49035** | **Mon Nov 23 08:43:38 2026** | `cloudflared tunnel --protocol http2 run soloforge` | ❌ 无记录 |

- 孤儿 cwd = `/Volumes/software/new-code/soloforge-storyfactory`
- 孤儿 metrics 端口 `localhost:20242`（权威 `20241`，上一次孤儿 `20243` ⇒ **随机高位**）
- 孤儿同样有 4 条到 `198.41.x.x:7844` 的 ESTABLISHED
- 孤儿 **PPID 也是 1** ⇒ **「PPID == 1」不能证明它被 launchd 托管**

## 处置

`kill 49035`（只杀孤儿，权威实例不动）⇒ 连续 8 次探测 **8/8 全 200**
（2.1 / 2.4 / 2.3 / 10.6 / 3.3 / 4.0 / 4.2 / 3.6 秒），无 40s 超时。

## ⭐⭐ 这条记录的意义：为什么必须做成机器门禁

**同型缺陷已复发四次**（首次复发时还被误结案为「跨境 LAX 物理限制」）。
每一次的处置都是「人工记得去 `ps aux | grep cloudflared` 数一下」⇒
**第四次仍然复发，说明「写进文档 + 写进 skill」不足以阻止复发**。

⇒ 立项 `t_607a04ae`（BUG-TUNNEL-GATE-01）：交付**可证伪的门禁脚本**，
判据源可注入（可构造坏输入）⇒ 接入 `bring-up-test-version.sh` ⇒
让「拉起第二个 connector 之前先查一下」变成**机器保证**，而不是靠人记得。

## 三条已固化的判据结论（已同步给门禁 worker）

1. **判据落在「launchd 托管」这个结构性质上**，不落在「命令行形状」上
   —— 权威与孤儿实例的隧道名、协议参数完全相同，唯一稳定差异是 launchd 里有没有 label。
   ⛔ 不依赖「缺 `--config`」作主判据（本次两次都缺是巧合，形态会变）。
2. **metrics 端口不能当判据**（20241 / 20242 / 20243 ⇒ 随机高位）。
3. **PPID == 1 不能证明托管** ⇒ 必须查 `launchctl list` 有无对应 label。

⭐⭐ 建议的注入点：**「某 PID 是否被 launchd 托管」这一步做成可替换查询**
（默认真实 `launchctl list`，测试时指向 fixture 文件）——
这样一个 fixture 文件就能同时表达「几个 connector」+「谁被托管」，自测 4 场景都好构造。
