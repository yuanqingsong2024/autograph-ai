# 追加记录 · 2026-11-23 00:45 – 01:05 · 孤儿 connector 导致域名间歇超时（第三次复发）

## 现象

固定域名 `https://autograph.storyfactory.dpdns.org/api/health` 连续 8 次探测：

```
200 20.4s | 000 40.1s(超时) | 200 5.5s | 200 1.3s | 200 2.9s | 200 10.3s | 200 1.5s | 200 3.4s
```

同时本地网关 `9290/api/health` 连续 5 次全部 **200 / 4–5 ms**，
四容器全部 healthy，后端历史错误签名计数 0。

⇒ 初次假设「仍是跨境 LAX 物理延迟」⇒ **假设错误**（40 秒超时不是延迟，是失败）。

## 根因

**两个 cloudflared connector 并存**：

| PID | 启动命令 | launchd | metrics 端口 | 边缘连接 |
|---|---|---|---|---|
| 20125 | `cloudflared --config ~/.cloudflared/config.yml --protocol http2 tunnel run soloforge` | ✅ 命中 `com.soloforge.storyfactory-tunnel` | 20241 | 4 条 ESTABLISHED |
| **74148** | `cloudflared tunnel --protocol http2 run soloforge`（**缺 `--config`**） | ❌ 无记录 | 20243 | 4 条 ESTABLISHED |

孤儿实例 74148 启动于 `2026-11-22 23:13:53`，cwd 为 `/Volumes/software/new-code/soloforge-storyfactory`
⇒ 某个 worker / agent 在自己 cwd 里直接跑了 `cloudflared tunnel run soloforge`，未走 launchd。

两个 connector 向同一条隧道注册，Cloudflare 侧在它们之间**互顶** ⇒ 请求随机落到
已无有效边缘连接的实例 ⇒ 502/530/超时。

## 处置

```bash
kill 74148        # 只杀孤儿；权威实例 20125 保留
```

保留 launchd 权威实例（20125），未对其做任何操作（⛔ 不用 kill 权威实例）。

## 验证（判据：连续 10 次，不能只看 1 次）

```
200 4.3s | 200 6.1s | 200 26.6s | 200 10.4s | 200 2.4s |
200 6.5s | 200 6.3s | 200 1.6s | 200 1.8s | 200 27.6s
⇒ 10/10 全部 200，无 40s 超时值
```

清理前为 7/8（含 1 次 40s 超时）⇒ 孤儿 connector 是间歇超时的**直接原因**。

清理后完整线上验收（00:55）：
- 本地：`/api/health` 200、`/api/v1/quota/usage` 200、`/api/v1/citation/tracks` 200、`/api/v1/citation/track` 405（预期）
- 域名：`/api/health` 200、`/api/v1/citation/tracks` 200
- 后端近 20 分钟历史错误签名 **0**
- 数据库：110 表 / `alembic_version = geo_ai_visibility_p0_v1`

## 关键区分（必须记住）

| 现象 | 结论 | 可控性 |
|---|---|---|
| 10/10 全 200，耗时 1–27 s 波动 | 跨境 LAX 物理延迟 | **不可控**（只能换部署位置） |
| 出现 `000` / 40 s 超时 | **孤儿 connector 互顶** | **可控**（清孤儿） |
| 出现 502 / 530 | 边缘到 origin 路由不稳 | 先查 connector 数量，再查 ingress |

⛔ 不可用「固定域名比本地慢」直接归因为跨境 —— **必须先排除孤儿 connector**，
否则会把可修的本地问题错记成不可控的物理限制。

## 已固化

新增 skill 参考文件 `references/tunnel-connector-and-health.md`：
connector 计数判据、孤儿识别特征表、处置流程（只 kill 孤儿 / 权威用 `launchctl kickstart -k`）、
10 次连续验证要求、与跨境延迟的区分表。

本项目该问题**已复发三次**（本次为第三次），首次复发时仅按「跨境物理限制」结案，
属**误判**：当时只看了「本机健康检查毫秒级」就归因跨境，未数 connector 数量。
