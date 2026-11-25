# 隧道隔离验证 · 2026-11-25 · 故障注入实测

## 验证目标

证明拆分后 **StoryFactory 的隧道故障不会影响 Autograph**（拆分前两者必然互相干扰）。

## ⭐⭐⭐ 故障注入（决定性证据）

注入：`launchctl kickstart -k gui/$(id -u)/com.soloforge.storyfactory-tunnel`
（模拟 StoryFactory 部署时重启自己的隧道）

结果：

```
StoryFactory 隧道：PID 95015 → 3733（重启，连接数掉到 1xlax13）
Autograph 隧道  ：PID 95035 【完全没动】，4 条连接稳定（1xlax07/10, 2xlax13）

autograph 域名 8 次探测：200 200 200 200 200 200 200 200  ⇒ 8/8
storyfactory 域名 4 次  ：200 200 200 200                   ⇒ 4/4（KeepAlive 生效，已自愈）
```

⇒ **Autograph 在对端隧道被重启期间完全无感**（进程未受影响、可用性 8/8）。
拆分前此场景必然互相干扰（共用同一隧道 ⇒ 同一 connector 池 ⇒ 互相顶替）。

## ⭐ 附带验证：StoryFactory 的 `pkill` 命中不到任何进程

用 Python 正则精确模拟其模式 `cloudflared tunnel .*run soloforge`：

```
PID 95015 (soloforge)        命中=False
PID 95035 (autograph-preview) 命中=False
```

⇒ 原因是命令行里 `cloudflared` 与 `tunnel` 之间插了 `--config … --protocol http2`，正则断了。
⇒ 该 `pkill` 是**无效代码**（StoryFactory 自己的注释「每次发布堆积一个进程」正说明它一直没生效）。
⇒ 所以「Autograph 隧道被 StoryFactory 杀掉」**从未真正发生过**；
   但隔离仍必须做对 —— 不能依赖「参数顺序恰好没匹配上」这种巧合。

## ⭐⭐ 隧道 ID 隔离确认

```
autograph-preview : 6d11e265-3eb8-4167-b10f-776ec000db68
soloforge        : b87cda50-f8cc-45af-8b38-49745d14956c
```

不同 tunnel ID ⇒ 不同 connector 池 ⇒ 不同边缘连接 ⇒ **故障域独立**。

## 拆分后各隧道连接状态

```
soloforge         : 1xlax13            （刚重启，连接数尚未恢复满）
autograph-preview : 1xlax07, 1xlax10, 2xlax13
```

## 结论

隔离在**进程层、connector 层、边缘连接层、可用性层**四个维度均已验证成立。
