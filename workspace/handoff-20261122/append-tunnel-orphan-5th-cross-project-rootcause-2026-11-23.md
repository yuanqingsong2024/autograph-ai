# 追加记录 · 2026-11-23 23:40 · 孤儿 connector **第五次**复发 —— **根因查明：另一个项目主动抢同一条隧道**

## 结论（与前四次不同）

前四次复发我一直归因为「有人/某个 worker 不小心起了裸 cloudflared」。
**第五次复发彻底推翻了那个归因**：孤儿是**另一个仓库的部署脚本主动创建的**，
而且那个脚本还会 **`pkill` 掉我的 launchd 权威实例**。

## 现场证据（2026-11-23 23:29 起）

孤儿 PID 75231：
```
PID   PPID  STARTED                     COMMAND
75231 1     Mon Nov 23 23:29:49 2026     cloudflared tunnel --protocol http2 run soloforge
cwd  = /Volumes/software/new-code/soloforge-storyfactory
launchctl 无记录
```
⚠️ 注意启动时间 23:29 与权威实例（11-22 14:08）**无关**，
且 cwd 落在**另一个仓库** `soloforge-storyfactory`。

## 元凶（另一个项目的脚本）

`/Volumes/software/new-code/soloforge-storyfactory/scripts/online-up.sh` 第 105–110 行：

```bash
if [ "${START_TUNNEL:-1}" = "1" ]; then
  echo "[6/6] 启动 Cloudflare Tunnel soloforge（http2）..."
  # 匹配实际命令行（含 --protocol http2），否则旧隧道回收不掉、每次发布堆积一个进程
  pkill -f "cloudflared tunnel .*run soloforge" 2>/dev/null || true
  nohup cloudflared tunnel --protocol http2 run soloforge > /tmp/storyfactory-online-tunnel.log 2>&1 &
```

`scripts/online-down.sh` 第 7 行同样：
```bash
pkill -f "cloudflared tunnel run soloforge" 2>/dev/null || true
```

### 三条影响

1. **`pkill -f "cloudflared tunnel .*run soloforge"` 会连我的 launchd 权威实例一起杀**
   —— 因为权威实例命令行同样是 `... tunnel run soloforge`。
   ⇒ 我的权威实例被杀后，StoryFactory 的裸实例顶上，**隧道仍指向 9288（StoryFactory 的端口）**，
   而 `autograph.storyfactory.dpdns.org` 的 ingress 指向 9290 ⇒ **域名打到我项目的隧道，却路由到另一个项目**
   ⇒ 这就是为什么清理孤儿后仍出现 `000`（我实测 6/10、4/10），**不是孤儿残留**。
2. **两个项目共用同一个 Cloudflare 隧道名 `soloforge`** ⇒ 注册/注销互相干扰。
3. StoryFactory 的 `start-cloudflare-tunnel.sh` 用的是 `TUNNEL_NAME="soloforge-tunnel"`（另一个隧道），
   但 `online-up.sh` / `online-down.sh` 用的是 `soloforge` —— **该仓库自身隧道口径就不统一**。

## ⭐⭐⭐ 实测：门禁在真实复发场景下正确工作

门禁对真实进程状态输出 RC=1，并准确区分：
```
- PID 20125 | launchd 托管: 是（com.soloforge.storyfactory-tunnel） | ESTABLISHED 4
- PID 75231 | launchd 托管: 否（launchd 无记录 ⇒ 孤儿实例）          | ESTABLISHED 4
```
⇒ 门禁**本身没问题**；它拦不住的是「**别的项目主动抢同一条隧道**」这一类问题。

## ⛔ 处置与边界

- 已 `kill 75231`（只杀未托管的孤儿），权威实例 20125 保留
- ⛔ **未改动 `soloforge-storyfactory` 仓库的任何文件** —— 那是另一个项目，不在本项目授权范围内
- ⛔ **未改动其 launchd 配置** —— 同上
- ⭐⭐⭐ **这需要用户拍板**，属跨项目决策：
  ① 给 StoryFactory 换一个独立隧道名（推荐，最小侵入）
  ② 把 StoryFactory 的隧道也纳入 launchd 托管 + 指向独立隧道名
  ③ 让 StoryFactory 完全不注册隧道，只在本地跑

## ⭐⭐ 由此得到的一条通用教训

**「拉起前先检查」的门禁，只能挡住「同一项目内重复拉起」，挡不住「别的项目抢同一条隧道」。**
⇒ 共享资源的**唯一性**必须在**资源分配层**保证（不同隧道名），
而不是靠**运行期检查**。运行期检查只能作为兜底。
