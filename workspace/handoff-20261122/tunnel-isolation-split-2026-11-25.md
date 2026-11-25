# 隧道隔离拆分 · 2026-11-25 · 架构决策记录

## 决策

**Autograph 与 StoryFactory 从「共用一条 Cloudflare 隧道」拆分为「各自独立隧道」。**

## 为什么必须拆（根因链）

### 起因：2026-11-19 的合并是错的

| 时间 | 事件 | `config.yml` 的 ingress |
|---|---|---|
| 2026-09-04 | StoryFactory 建隧道 `soloforge`（`b87cda50…`） | 仅 storyfactory 两条 |
| 2026-10-16 | StoryFactory 改端口 | 仍 storyfactory 两条 |
| 2026-11-19 15:57 | **Autograph 部署时追加了 autograph 那条 ingress** | + `autograph.storyfactory.dpdns.org → 9290` |
| 2026-11-19 17:46 | 覆盖 `config.yml`（备份 `config.yml.bak.autograph-20261119174631` 保留着拆分前状态） | 三条并入同一隧道 |

⇒ **不是两个项目「天生共用」，是 Autograph 部署时为省事追加了一条 ingress。**
理由（同域名后缀、同一 Cloudflare zone）站得住，但**代价当时没被算进去**。

### 代价：三次复发 + 一次误判 + 排障失效

1. **孤儿 connector 互顶**：两个项目的 connector 注册到同一隧道 ⇒ 互相顶替 ⇒ 固定域名间歇 `curl 000`
   —— **已复发五次**（2026-11-22 ~ 11-23）。
2. **被别的项目杀掉**：StoryFactory 的 `online-up.sh` 用
   `pkill -f "cloudflared tunnel .*run soloforge"` ⇒ 会命中 Autograph 的 launchd 权威实例。
   ⚠️ 实测发现该模式其实**匹配不到任何进程**（命令行里 `cloudflared` 与 `tunnel` 之间插了
   `--config … --protocol http2`，正则断了）——所以它是**无效代码**，
   StoryFactory 脚本注释里「每次发布堆积一个进程」正说明它一直没生效。
   ⇒ **Autograph 的隧道实际从未被它杀掉过**；但这是**巧合**，不能依赖。
3. **故障域完全不隔离**：同隧道三个域名全间歇超时，本地端口全 200 ⇒
   一个项目无法区分「自己代码的问题」与「共享隧道的问题」
   ⇒ 这是排障效率的隐形杀手（对照域名就在同一条隧道上）。

## 拆分后的状态（2026-11-25 实测）

| 项 | Autograph | StoryFactory |
|---|---|---|
| 隧道名 | **`autograph-preview`**（`6d11e265-3eb8-4167-b10f-776ec000db68`） | `soloforge`（不变） |
| config | **`~/.cloudflared/config-autograph.yml`**（1 条 ingress → 9290） | `~/.cloudflared/config.yml`（**已恢复为原状**：仅 storyfactory 两条 → 9288） |
| launchd | **`com.autograph.storyfactory-tunnel`** | `com.soloforge.storyfactory-tunnel` |
| 日志 | `~/Library/Logs/autograph-cloudflared.log` | `~/Library/Logs/soloforge-cloudflared.log` |
| DNS CNAME | `autograph.storyfactory.dpdns.org` → **autograph-preview** | `storyfactory.dpdns.org` / `api.…` → soloforge（不变） |

### DNS 变更方式（cloudflared CLI 无删除能力）

`cloudflared tunnel route dns --overwrite-dns` **无效**（输出仍是旧隧道）。
真正生效的方式：用 `~/.cloudflared/cert.pem` 里的 ARGO TUNNEL TOKEN
（base64 JSON，含 `zoneID` / `accountID` / `apiToken`）调 Cloudflare API
`PUT /zones/{zone}/dns_records/{id}` 改 CNAME 的 `content`。
⚠️ 隧道 UUID / DNS record id 是**资源 ID 不是凭据**，可入文档；
隧道凭据 JSON 内容与 API token 一律 `[REDACTED]`。

### 实测结果

- 两个 launchd 服务各跑各的隧道，进程隔离成立：
  ```
  95015  --config /Users/.../config.yml            --protocol http2 tunnel run soloforge
  95035  --config /Users/.../config-autograph.yml  --protocol http2 tunnel run autograph-preview
  ```
- 两条隧道各 4 条边缘连接
- **autograph 固定域名 10/10 全 200**（拆分前是 9/12、9/10 ⇒ 明显改善）
- StoryFactory 侧 ingress 与隧道**完全未动** ⇒ 对它零影响

## ⭐⭐⭐ 沉淀的通用教训

### 教训 1：共享资源只能在「分配层」隔离，运行期检查只是兜底

「拉起前先检查 connector 数量」的门禁能挡住**同一项目内**重复拉起，
⛔ 挡不住**别的项目抢同一条隧道**。
⇒ 真正的隔离手段是**不同 tunnel name**（不同 connector 池 ⇒ 不同边缘连接池 ⇒ 不同故障域）。

### 教训 2：故障域共享 = 排障能力共享（此处是负向共享）

共用一条隧道时，一个项目**无法**用「另一个域名是否也坏」来做对照实验 ——
因为对照域名就在同一条隧道上 ⇒ 结论必然混淆。
⇒ **跨项目的对照实验，前提是对照组在不同故障域。**

### 教训 3：先算代价，再做「省事」的合并

追加一条 ingress 到共享 config（改 1 个文件 vs 建隧道 + 改 DNS）成本极低，
但它把两个项目的**可用性**耦合在了一起 —— 而这种耦合**在部署当天完全看不出来**。

## ⭐⭐ 后续必做（已在 BUG-TUNNEL-GATE-03 派单 `t_8e003977`）

拆分后门禁**必然误报**（它现在会把 StoryFactory 的 connector 也数进去 ⇒ 恒红），
且 `bring-up-test-version.sh` 的 kickstart **指向的是 StoryFactory 的 launchd 服务**。

⇒ 卡 `t_8e003977` 负责：门禁加隧道名过滤（只数自己的）、接入点改指
`com.autograph.storyfactory-tunnel`、自测补「两个隧道并存只数自己」的核心回归用例。
