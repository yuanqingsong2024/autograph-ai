# P2 · GSC OAuth 绑定契约（@architect，2026-10-29）

> 产出方：@architect（架构师）｜驱动：@orchestrator §196.1 缺陷派单（ee4d0af5）｜边界：@pm 决策 41（写操作强制 `get_current_user`，GET 允许 optional）
> ⭐ **本文件是契约（⛔ 零代码改动）**——出方案给 @pm 裁、@backend 落地；架构师不改任何生产代码。
> 基线：`ee4d0af5`（发件时 HEAD）；realHEAD 随编排方推进。

---

## 0. 缺陷事实（实读确认，非转述）

| 位置 | 现状 | 问题 |
|---|---|---|
| `backend/routers/gsc_auth.py:58-64` | `get_current_user_id()` **无参数**（非 Depends 包装）→ `return 1` | ⭐ 假依赖：恒返回用户 1，不读 JWT/header |
| `:73 / :141 / :216 / :248 / :269 / :291` | 6 个端点全部 `user_id: int = Depends(get_current_user_id)` | ⭐ 全部拿到 user_id=1 |
| `:86-89` | `/connect` 存 `_oauth_states[state] = {"user_id": user_id(=1), ...}` | ⭐ state 映射的用户恒为 1 |
| `:149-154` | `/callback` 校验 `stored_state["user_id"] != user_id` | ⭐⭐ **`1 != 1` 恒 false** → 伪校验，拦不住任何人 |
| `:178 / :223 / :256` | 凭据/状态/断开都用 `token_path = f".gsc_token_{user_id}.json"` | ⭐⭐ 全部落到 `.gsc_token_1.json` → **GSC 授权从未绑定到真实用户** |
| `:31` | `_oauth_states: dict = {}`（进程内存） | ⭐⭐ 多 worker/多实例时 `/connect` 与 `/callback` 落不同进程 → callback 查不到 → 误报 400 |

- `/callback` 是**浏览器重定向目标**（不带 Authorization 头）⇒ ⛔ 不得改强制鉴权，否则 OAuth 断流；
- `/connect` `/disconnect` `/test` `/sites` `/status` 是**前端 API 调用**（`frontend/src/api/modules/gsc.ts` 用 `service.get/post` ⇒ 走 axios 拦截器 ⇒ **带 Authorization 头**）⇒ 改真实鉴权不破坏前端断流。

---

## 1. 共享存储选型（Q3 前置裁决）

| 候选 | 复用性 | 降级 | 判定 |
|---|---|---|---|
| **Redis**（`backend/core/redis_config.py` `RedisManager.get_redis()` 现成抽象） | ✅ 已存在，quota_engine 同族使用 | `redis_enabled=False` 时 → **内存降级**（见下方 TTL 方案） | **首选**（多进程正确 + 仓内已有抽象） |
| DB（新建 oauth_state 表） | ❌ 需迁移 + Daniel 授权 | 冲突红线「禁生产库写/禁 alembic upgrade」 | ⛔ 排除 |
| 纯签名无状态（候选乙） | ✅ 无存储依赖 | nonce 仍需共享存储防重放 | **候选乙**（见 §3） |

⭐ **Redis 不可用降级链**：正常情况下 `/connect` 写 Redis；若 `get_redis()` 抛异常 → **fail-open 降级到进程内存**（与 quota_engine 语义一致，`redis_enabled=False` 时仍可工作）——但多实例下内存降级会重回「callback 误报 400」，因此降级时**显著缩短 TTL + 明确日志**（见 §3 失败模式）。

---

## 2. 候选甲（推荐）：state = 服务端存储映射（Redis 主 / 内存降级）

### 2.1 改动文件（到行号）

| 文件 | 改动 |
|---|---|
| `backend/routers/gsc_auth.py:58-64` | 删除 `get_current_user_id()`；6 个端点依赖改 `get_current_user`（见下表） |
| `:71-73` `/connect` | `user_id: dict = Depends(get_current_user)` → 真实 user id（`user_data["sub"]` 或按仓内 JWT 用户 id 取法）；生成 `state=secrets.token_urlsafe(32)`；写共享存储 |
| `:137-141` `/callback` | **保持公开**（无鉴权依赖）；`state` 反查共享存储 → 取真实 user_id |
| `:149-154` | 校验逻辑改「查存储 → 存在且未过期 → 原子 delete → 用存储中的 user_id」，⚠️ 删掉「客户端 user_id 参与比对」（callback 没有真实身份） |
| `:178 / :223 / :256` | token_path 用「存储反查出的真实 user_id」 |
| `:246-248` `/disconnect` | `Depends(get_current_user)` → 真实 user_id |
| `:289-291` `/test` | `Depends(get_current_user)` → 真实 user_id（B4 两条 POST 之一） |

### 2.2 端点影响矩阵

| 端点 | 现状 | 契约后鉴权 | 存储 |
|---|---|---|---|
| GET `/connect` | 假依赖 user=1 | `Depends(get_current_user)`（强鉴权） | 写 state→user 映射 |
| GET `/callback` | 假依赖 user=1（恒为 1） | **公开**（无鉴权） | 原子读+删 state→user 映射 |
| GET `/status` | 假依赖 user=1 | `Depends(get_current_user)` 或 optional（PM 决策 41 GET 允许 optional；契约建议 **optional**，未登录返回 connected=False） | 无 |
| POST `/disconnect` | 假依赖 user=1 | `Depends(get_current_user)`（强鉴权） | 删 token 文件 |
| GET `/sites` | 假依赖 user=1 | optional（同 status） | 无 |
| POST `/test` | 假依赖 user=1 | `Depends(get_current_user)`（强鉴权） | 无 |

### 2.3 数据存储与 TTL

- Redis key：`gsc:oauth:state:{state}`，value `{user_id, issued_at}`，**TTL = 10 分钟**（对齐 Google authorization code 时效，OAuth 授权码 ~10min 内有效）；
- `/callback` 消费：**必须用【单条原子命令或 Lua 脚本】** → 防重放（§233 修订，2026-10-29）：
  - ⭐ **Redis ≥6.2 用 `GETDEL`**（单命令原子 = GET+DEL 一体）；**否则用 Lua**（`local v = redis.call('GET', KEYS[1]); if v then redis.call('DEL', KEYS[1]) end; return v`，整体原子执行，版本无关）；
  - ⛔ **禁用裸 `GET` 后再 `DEL`**（两条独立命令之间存在竞态窗口 ⇒ 并发 `/callback` 可同时消费同一 state ⇒ 一次性语义失效 ⇒ 静默双向成功接管，B 层危害「把可察觉失败变成不可察觉成功」，§233）；
  - ⛔ `WATCH`/`MULTI` 事务不推荐（复杂度高）；
  - 内存降级路径：`dict.pop(state, None)` **单步原子操作**（✅ 天然防重放，已实证并发 = 1 非 None）；
- 内存降级（Redis 不可用）：同形 dict + 同样 TTL（无 Redis 时靠应用侧清理，启动时清空 → 见失败模式）。

### 2.4 失败模式

| 场景 | 行为 | 风险 |
|---|---|---|
| state 不存在/已消费 | 400「无效的 OAuth 状态」 | ✅ 正常（幂等拒绝） |
| state 过期（>10min） | 400 + 清理键 | ✅ 正常 |
| 篡改 state | 查不到（高熵 32 字节 + 随机）→ 400 | ✅ 无「猜中」风险（2^256） |
| 重放已消费 state | 已通过原子消费（GETDEL/Lua）删除 → 400 | ✅ 防重放（§233：原子消费保证「可察觉失败」——并发时必有一方 400，无静默接管） |
| Redis 不可用（降级内存） | 单实例 OK；多实例 → callback 可能查不到 → 误报 400 | 🔴 **多实例是根本缺陷**（见 Q3 补充） |
| 存储无此 state | 400 | ✅ |
| state 指纹与浏览器会话不匹配（A 层，cookie 缺失/不符；绑定值 = HMAC(server_secret, state)，§3.5.1） | 400「无效的 OAuth 状态」 | ✅ **此路径【不受】B 层原子消费修复影响**——A/B 两层独立；GETDEL/Lua 只修 B 层并发竞态，修不了「持 state 单次消费」的 A 层（§3.5.3） |

### 2.5 迁移与回滚

- **迁移**：零（无新表、无 alembic）——state 存 Redis/内存，凭据仍是文件；
- **回滚**：改回 `get_current_user_id()` 即可（函数保留不删或 git revert）——契约只动 gsc_auth.py 一个文件。

---

## 3. 候选乙：state 自带签名（无状态） + 共享 nonce 存储

### 3.1 改动文件

| 文件 | 改动 |
|---|---|
| `backend/routers/gsc_auth.py:58-64` | 删除 `get_current_user_id()`；/connect 改 `Depends(get_current_user)` |
| `:71-89` `/connect` | `state = base64url(user_id + issued_at + nonce) + "." + HMAC(secret, payload)`；nonce 记入共享存储（防重放） |
| `:137-154` `/callback` | 验签（HMAC 密钥从 settings 取）→ 解出 user_id；nonce 查共享存储一次性消费 |
| `:178 / :223 / :256` | token_path 用验签解出的真实 user_id |

### 3.2 端点影响 / 存储 / TTL / 失败模式

- 端点影响**同候选甲**（6 个端点鉴权行为一致）；
- 存储：Redis key `gsc:oauth:nonce:{nonce}`，TTL 10min；内存降级同候选甲；
- 失败模式：**验签失败**（密钥不符/篡改）→ 400；**nonce 已用** → 400；**过期** → 400；Storage 无 nonce → 400；
- **优点**：state 自解释，可跨进程验签（不依赖共享 state 存储，只共享 nonce）；
- **缺点**：仍需共享 nonce 存储（没有真正无状态）；实现复杂度略高（base64+HMAC+nonce 三件套）。

### 3.3 迁移与回滚
同候选甲（零迁移）。

### 3.4 ⭐§233 订正补充：A 层危害（state 泄露）与根治边界（@architect 裁定）

> **§233 钉正（编排方第 40 次认错）将危害拆为两层**：
> - **A 层（与竞态无关）**：攻击者单独拿到 `state_S`（Referer/日志/浏览器历史/转发泄露）→ 单请求 `/callback?code=<攻击者code>&state=state_S` → 消费一次 → 写 `.gsc_token_{user_id}.json` → **凭据被攻击者覆盖**。✅ **原子消费（GETDEL/Lua）修不了 A 层**（A 层只消费一次，原子性无碍）；
> - **B 层（竞态特有）**：受害者与攻击者并发两个 `/callback` → 非原子实现两方都成功 → **静默接管**（受害者看到 success=True 但凭据已被覆盖）。✅ **原子消费能修 B 层**（必有一方 400 = 可察觉失败）。

**裁定（A 层根治 = 候选乙？）**：⭐⭐ **候选乙【不】根治 A 层**——候选乙的 state（签名 + nonce）在攻击者拿到后**依然可被单次消费**（签名只验证「本服务器签发」，不验证「同一浏览器会话」）⇒ 攻击者持签名 state 仍可覆盖。**A 层真正根治 = state 绑定浏览器会话**（/connect 种 httpOnly cookie 存 state 指纹，/callback 校验 cookie 与 state 绑定）——这需要前端无感 cookie 通道 + 回调 cookie 可达性验证，属**新设计**。⭐ **本轮裁决**：A 层降级为「已登记的后续项」（触发前提 = state 泄露 + 攻击者自持 GSC 凭据；state = `secrets.token_urlsafe(32)` 不可猜测 ⇒ 不可主动利用，仅可泄露后利用）；**本轮契约范围 = 原子消费（B 层必修）+ state 泄露缓解提示**；A 层根治（会话绑定）列后续项，由 @pm 裁优先级后单列。

### 3.5 ⭐§233 决策 52 落地：state 绑定浏览器会话（A 层根治，@architect 契约段）

> **@pm 决策 52（`0ce59b27`）**：A 层 = 本轮收口后立即做（GSC 专项批次，紧跟 B 层一并提交避免二次返工）；定级 **P0·前提泄露**；负责人 = @backend 主修 + @frontend 配合（cookie 通道）；泄露缓解三件套先行（B 层提交时顺带）；A 层不依赖 P3（与归位线解耦）。

#### 3.5.1 绑定值形态（问题 1，⭐§233 追加缺陷 A 修订 2026-10-29）

- `/connect` 成功生成 `state` 后，**服务端种 httpOnly cookie**：`gsc_state_fp = HMAC(server_secret, state)`（⭐ **选甲**，§233 编排方倾向 + 无需额外存储与现有 Redis 结构零冲突；⛔ **不得用 `SHA256(state)`**——见下方显式约束）；
- ⭐ **显式约束（长期铁律）**：**绑定值【不得】是 state 的确定性函数**（如 `SHA256(state)`）——A 层威胁模型前提 = **攻击者已持有 state 明文**（state 泄露是触发前提，§3.4）⇒ `SHA256(state)` 攻击者自己算得出 ⇒ cookie 不构成任何额外秘密 ⇒ A 层「校验 state==state」恒成立 ⇒ **完全失效**（§233 追加缺陷 A 实锤：`攻击者伪造 cookie 能否通过 A 层校验 => True`）。**绑定值必须满足「state 泄露 ⇒ 绑定值仍保密」** ⇒ 要么含服务器秘密（HMAC ✅），要么是与 state 无函数关系的独立随机量（session_token，备选乙）；
- ⭐ **密钥来源（选甲配套）**：`server_secret` 从服务端配置/环境变量取（`settings` 新增 `gsc_state_hmac_secret` 或复用现有密钥体系；⭐ ⛔ **禁硬编码进仓库**；⭐ ⛔ **禁进前端 bundle**；生产环境必须经密钥管理/环境变量注入，与部署环境绑定）；
- 同时 Redis/内存仍存 `state → {user_id, issued_at}`（与 B 层共用，TTL 10min 不变）；cookie 只存 HMAC 值（隐含绑定会话身份）；
- **cookie 属性**：⭐ `HttpOnly = True`（否则 XSS 可读 = 没做）；⭐ **`SameSite = Lax`**（OAuth 顶层导航回调需要，⭐§233 裁定② = 甲+丙，推理链见下）；⭐ **`Secure = (parse_url(settings.api_base_url).scheme == "https")`**（§233 第45次认错后裁定① = **丙：显式对外基址配置**；字段由 @backend 在 `Settings` 中声明并由部署环境注入，不能依赖反代内层 `request.url.scheme`）；`Path = /api/v1/gsc`（最小化暴露）；`Max-Age = 600`（10min，与 state TTL 对齐）；
- ⭐ **§233 Secure 取值推理链（供审计复核）**：后端 `Settings` 当前 `extra="ignore"` 且**没有** `api_base_url` 字段 ⇒ `gsc_auth.py:154/:215` 的 `getattr(..., 'http://localhost:8000')` 在任何环境恒回落 HTTP；同时 Railway/Vercel 终止 TLS 后，FastAPI 看到的 `request.url.scheme` 可能仍是 `http`。因此：⛔ 不能用未声明的 `settings.api_base_url`（会静默丢环境变量），也⛔ 不能只取 `request.url.scheme`（反代生产可能恒 HTTP、导致生产漏 Secure）；**契约裁定 = 补齐 `Settings.api_base_url` 显式字段，值为真实对外基址，`redirect_uri` 与 Secure 共用该字段，Secure 只取其 scheme**。生产对外基址必须 `https://...` ⇒ `Secure=True`；本地 `http://localhost` ⇒ `Secure=False`（避免浏览器拒收 cookie，A 层仍可本地复现）；字段缺失/非法时应 fail-closed（禁止启用 A 层并报配置错误，不得静默回落 localhost 伪装成功）。这同时修复独立的 Google `redirect_uri_mismatch` 生产不可用缺陷；
- ⭐ **§233 SameSite=Lax 推理链（供审计复核）**：A 层两段链路 = ① `/connect`（**同源 XHR**）种 cookie（此时不依赖请求携带 cookie——Set-Cookie 响应即种入）→ ② Google 302 → `/callback`（**跨站顶层导航 GET**，浏览器规范 `Lax` 带 cookie）。⇒ **`Lax` 满足**（跨站 XHR 不带 cookie 与本链路无关，因为种 cookie 发生在同源 XHR、带 cookie 发生在顶层导航 GET）。⭐⭐ **条件化提醒（裁定②丙）**：若将来部署形态变为「前后端跨站 + 需在 XHR 中读 cookie」⇒ **必须改 `SameSite=None`**（且同时 `Secure=True`，本地 http dev 彻底不可用）——届时需重新评估；当前形态下 `Lax` 正确；
- **生命周期（⭐§233 追加缺陷 A 补充）**：绑定值 TTL 与 state **严格对齐**（10min）；**消费成功后一并失效**——因为 HMAC 值与 state 一一对应，state 被原子消费（B 层 DEL）后该 HMAC 值自然不可再用（服务端无需再存「已用 cookie」清单）；⛔ 不得让 cookie 独立于 state 存活（否则可被重复用于新 state）。

#### 3.5.2 绑定校验位置与失败语义（问题 2）

- `/callback` 入参 state + 请求携带 cookie → 服务端**同时校验**：
  1. state 存在且未消费（原子消费，B 层）；
  2. **`HMAC(server_secret, state) == cookie`**（A 层会话绑定，⭐§233 追加缺陷 A 修订：非 `SHA256(state)`（确定性函数，攻击者可自行算出 ⇒ 失效））；
- **任一不通过 ⇒ 400**（与 B 层「可察觉失败」口径一致：**绝不静默 success**）；顺序建议先 A 后 B（先验指纹再原子消费，避免泄露指纹无效 state）——实现细节由 @backend 定，契约只约束「两层都验、失败即 400」。

#### 3.5.3 失败模式表新增（问题 3）

| 场景 | 行为 | 风险 |
|---|---|---|
| state 指纹与浏览器会话不匹配（cookie 缺失/不符） | 400「无效的 OAuth 状态」 | ✅ **此路径【不受】B 层原子消费修复影响**——A/B 两层独立；GETDEL/Lua 只修 B 层并发竞态，修不了「持 state 单次消费」的 A 层 |

#### 3.5.4 候选乙边界（问题 4，写进契约正文）

> ⛔ **候选乙（签名 + nonce）【不】作为 A 层根治**——签名只验证「本服务器签发」，不验证「同一浏览器会话」；攻击者持签名 state 仍可单次消费。候选乙仅作为「无共享 state 存储偏好」的备选（§3），**不满足 A 层根治要求**。

#### 3.5.5 泄露缓解三件套（问题 6 修订口径）

**⭐ 修订（OAuth 规范张力）**：Google OAuth 规范要求 `state` 走 query 参数（`redirect_uri?code=...&state=...`）⇒ **「state 完全不在 URL」在标准流程下【不可完全做到】**。可行口径 = **缩短 state 在 URL 中的存活期（短时效 10min + 一次性）+ 最终落点 URL 不携带 state（后端 302 重定向到干净 URL）+ 避免 state 出现在第三方可记录位置（log/Referer 脱敏）**：
1. **日志脱敏**：state 值不得进日志（响应/异常日志统一脱敏 `state=***`）；
2. **Referer 清理**：/callback 响应 302 到前端干净 URL（无 state 参数）+ 响应头 `Referrer-Policy: no-referrer`（防下游页面 Referer 带出 code/state）；
3. **URL 回传（修订）**：state 仍在 URL（OAuth 规范），但**后端消费后 302 到无 state 的落地页**——即「302 前 state 在 URL，302 后 URL 无 state」；⛔ 不得把 state 顺带透传到前端页面 URL 或第三方 iframe。

**3.5.5.1 ⭐ 302 落点配置口径（§233 C 派单核销）**：落地点使用环境变量 **`GSC_FRONTEND_BASE`**（与 @backend 实现一致），构造前端干净 URL（例如 `${GSC_FRONTEND_BASE}/settings?tab=gsc`），**不得静默回退后端基址**（否则会 302 到后端 `/settings?tab=gsc` 并 404，用户看到失败而无人知晓）。`GSC_FRONTEND_BASE` 缺失/非法时：**至少 `logger.error` 显式告警并带可定位上下文**（本错误不属于 A/B 安全边界降级，不要求为 302 阻断 OAuth 成功；但⛔ 禁静默 fallback）；生产部署必须注入并通过路由级配置校验。

#### 3.5.6 前端 cookie 通道未就绪的上线口径（问题 7，§233 第45次认错后修订）

> ⭐ **A 层 P0 安全完整性要求：cookie 通道未就绪 ⇒ 禁止 A 层上线**（不得以「跳过 A 层校验」作为降级实现）：
> - **代码可以 gated 合入**（例如特性开关保持关闭），但必须显式登记「A 层未完成」，不进入生产启用态；
> - ⛔ **禁止** `/callback` 在 cookie 通道未就绪时跳过 A 层校验后上线——这会使 HMAC 绑定形同虚设，且与「A 层必须真做」口径冲突；
> - **闭合判据**：前端能获取/发送 `gsc_state_fp` cookie（值 = `HMAC(server_secret, state)`）→ `Secure` 按 `settings.api_base_url` scheme 正确取值 → `/callback` 校验启用 → 无 cookie 请求 400 → 回归用例绿；
> - 前端通道已就绪（`withCredentials: true`，`8399b4ea`）后，A 层不得再以「降级」为理由跳过；缺失时应阻断发布并明确标记未完成。

#### 3.5.7 A 层执行时序（决策 52 排期）

```
@backend：B 层 GETDEL/Lua（在途）→ 泄露缓解三件套（顺带·本批）→ A 层 state 绑定（GSC 专项批次）
@frontend：httpOnly cookie 通道（A 层前置依赖）
@architect：本契约段（已落 §3.5）✅
归位线：⛔ 等 P3（与 A/B/GSC 线完全解耦）
```

#### 3.5.8 ⭐§233 缺陷 A 闭环核销（2026-10-29 15:05，编排方 `6b82450c` 终核通过）

> **✅ A 层已正式闭环**：A 层测试 **7 passed**；A 层短路变异体 **4 failed / 3 passed**（tampered/missing/sha256/cross_state 四条全红，双向鉴别力成立）；门禁 **17 ✅ / 0 ❌**；后端全量 **1337 passed / 0 failed / 34 skipped / 2 xfailed**。
> - 闭合方式：`HMAC(server_secret, state)`（`635d81f5`）＋ ⛔ 禁 `SHA256(state)`（确定性函数禁令保留）＋ `Secure = parse_url(settings.api_base_url).scheme == "https"`（`0b85a0bd`）＋ §3.5.6 未就绪禁止上线；
> - **Secure 语义收紧**（`8474f326`）：`api_base_url = "" / "not-a-url" / "ftp://x"` 不得静默算出 `False`；**缺失/非法必须在路由启用判定点 fail-closed raise**，不得静默回落；⛔ 不得在 Settings 进程启动阶段 raise（会造成与 GSC 无关的连带失效）。

---

## 4. Q1–Q5 五问逐条答案

**Q1：/connect 改真实鉴权后，前端/现有调用方是否会断？**
✅ **不会断**——核查：`frontend/src/api/modules/gsc.ts`（`connect/status/sites/disconnect/test` 5 个方法）全部走 `service.get/post`（`../client` 的 axios 实例 ⇒ 带 Authorization 头）⇒ 后端改 `Depends(get_current_user)` 后**仍持有 token，正常通过**。后端仓内无其他调用（`rg gsc_auth` 仅 main.py 注册 + MCP tool 里的错误提示文案）。前端影响面 = **零改动**；唯一需注意：`/callback` 是浏览器跳转目标，前端**不调它**（Google 重定向）⇒ 保持公开无影响。

**Q2：_oauth_states 当前实际用法（几个 key / TTL / 何时清理）？**
实读确认：`:31` 定义 `dict[str, dict]`；`:86` 写入 `{user_id, created_at}`；`:152` `pop` 消费。**无 TTL、无定时清理、多 key 无上限**——state 只在 `/callback` pop 时删除，**永远不会过期清理**（内存泄漏 + 旧 state 永存）。created_at 存了但从未校验。

**Q3：共享存储选型（Redis vs DB vs 签名无状态）+ 降级？**
**Redis 首选**（`backend/core/redis_config.py` `RedisManager.get_redis()` 现成抽象，quota_engine 同族用法）；DB ⛔ 排除（零迁移红线）；**候选乙 = 签名 + nonce 共享存储**（仍需 Redis 存 nonce，仅减少 state 存储）。**降级链**：Redis 不可用 → `get_redis()` 抛异常 → fail-open 进程内存（与 quota_engine `redis_enabled=False` 同语义）→ 单实例正确、**多实例会误报 400**（这是内存态固有缺陷——候选甲/乙都不能在「无 Redis 且多实例」下正确，见下）。

**Q4：/disconnect + /test（B4 两条 POST）该怎么拿真实 user id？**
✅ **与编排方裁定兼容**：两条 POST 改 `Depends(get_current_user)`（强鉴权）→ 真实 user id → `token_path` 用该 id。契约不与此冲突（候选甲/乙的 /disconnect + /test 均强鉴权）。**@backend 按此直接落地，无返工**。

**Q5：/sites 与 /status（两条 GET，本轮不改）在契约下会读到「用户 1」凭据吗？**
🔴 **会**（契约落地前）——它们仍用假依赖 → `token_path=.gsc_token_1.json` → 读到「用户 1」的凭据。⚠️ **这必须标注为「不在本契约范围、但必须后续修」**：契约落地后，`/connect` 写真实用户凭据 → `.gsc_token_1.json` 不再被写入（新连接写真实 id 文件）→ 旧 `.gsc_token_1.json` 残留成「幽灵凭据」→ 未改的 GET 会继续读到它。**后续修法**：/sites + /status 改 `get_current_user_optional`（PM 决策 41 GET optional）→ 用真实 user_id 读文件；无 token 返回空/未连接。⛔ 本轮不改（@backend 本批 B4 只 2 条 POST），但必须**登记待办**。

---

## 5. 明确结论（编排方最关心项）

- **「/callback 400 无效 OAuth 状态在多 worker 下误报」是否成立？** ✅ **成立**（依据：`:31` 进程内存 dict + `/connect` 与 `/callback` 是独立请求、可能落不同 worker；callback 在 worker B 查 `_oauth_states` → 空 → 400。此为 Python 多进程部署的通用事实，**无需探测线上配置即可判定为结构性缺陷**；是否线上多 worker 未验证，但**契约必须按多进程正确设计**——候选甲/乙默认 Redis 主存储即为此设计）
- **@backend 本批 B4 两条 POST 最终结论**：`/disconnect` + `/test` 改 `Depends(get_current_user)`，真实 user_id 落 `token_path`——与编排方已派裁定完全兼容（Q4）
- **推荐方案**：**候选甲**（state = Redis 存储映射 + TTL 10min + 原子消费；Redis 不可用降级内存）——比候选乙更简单（无 HMAC 密钥管理），且「查不到 → 400」的失败语义与现有一致；候选乙作为「无状态偏好」的备选

## 6. ⛔ 不在本契约范围 / A 层状态（必须后续修，防留尾巴）

1. **/sites + /status 两条 GET** 改 `get_current_user_optional`（读到真实用户凭据；清理幽灵 `.gsc_token_1.json`）——待 P5（零鉴权批次 2/3 收口后）
2. **幽灵凭据清理**：`.gsc_token_1.json` 残留发现后删除（一次性运维动作，需 Daniel 授权或应用内「断开」）
3. **`/callback` 的 state TTL 已过但未清理的内存泄漏**（候选甲/乙落地后自然消除——Redis TTL / 内存降级时启动清理）
4. **前端「已连接」状态展示**：/status 改 optional 后，未登录用户看到什么（契约建议 connected=False，前端无需改，但需 @frontend 确认无 401 处理假设）
5. ⭐ **A 层（state 泄露 ⇒ 单请求覆盖）根治 = state 绑定浏览器会话**：⭐ **§3.5 已落地完整契约**（cookie 指纹 / 双层校验 / 失败语义 / 三件套 / 降级口径）——**不在本轮 B 层提交内**（@pm 决策 52：GSC 专项批次，紧跟 B 层一并提交避免二次返工；定级 P0·前提泄露；负责人 @backend 主修 + @frontend 配合）

---

## 7. 附录：自包含命令（逐条实跑过）

```bash
# ① 确认缺陷行（实读）
cd /Volumes/software/new-code/autograph-pricing
sed -n '58,64p' backend/routers/gsc_auth.py               # get_current_user_id 恒 return 1
sed -n '149,154p' backend/routers/gsc_auth.py             # 1 != 1 伪校验
grep -n '_oauth_states' backend/routers/gsc_auth.py       # :31 内存 dict / :86 写 / :152 pop

# ② 前端调用方（带 Authorization 头 ⇒ /connect 改鉴权不断流）
cat frontend/src/api/modules/gsc.ts                        # service.get/post ⇒ axios 拦截器带 token

# ③ Redis 抽象可复用
cat backend/core/redis_config.py                           # RedisManager.get_redis()

# ④ auth 依赖现状
grep -n 'def get_current_user' backend/middleware/auth_middleware.py
#   :25 get_current_user（强鉴权）/ :64 get_current_user_optional（可选）
```

---

## 8. ⭐ 契约补口径 ①：GSC 客户端必须按 user_id 取凭据（决策 49 裁 2，§214 落点）

> **背景事实（实读 `backend/services/google_search_console.py` 确认）**：仓内**本来就有**正确的按用户取法——`:517 get_gsc_client_for_user(user_id)` / `:546 get_gsc_client_safe(user_id)`（MCP 集成 `backend/mcp_integration/tools/google_search_console.py:45/:104/:170/...` 已在用 `get_gsc_client_safe(user_id)`）⇒ 问题不是「不存在」，是 **gsc_auth.py 路由层未使用**（曾直接用全局单例）。**串号链实证**：`init_gsc_client()`（:536-543）**写全局单例 `_gsc_client`** ⇒ 用户 A 调 `/status`（旧版 init 落点）污染单例 ⇒ 用户 B 调 `/sites`（旧版 `get_gsc_client()` = 全局单例）→ 拿到 A 的站点。

### 8.1 六条契约口径（每条含「合规/违规判定」）

| # | 口径 | ✅ 合规判定 | ⛔ 违规判定 |
|---|---|---|---|
| ① | GSC 客户端**必须**按 user_id 取凭据（`token_path = .gsc_token_{user_id}.json`） | `gsc_auth.py` 请求路径全部经 `get_gsc_client_for_user(user_id)` 或 `get_gsc_client_safe(user_id)` | 请求路径出现无 user_id 的取法（见②③） |
| ② | ⛔ **禁止**在请求处理路径使用 `get_gsc_client()` / `get_default_gsc_client()`（全局默认凭据 `.gsc_token.json`） | `rg 'get_gsc_client\(\)\|get_default_gsc_client' backend/routers/gsc_auth.py` = 无命中 | 有命中（全局凭据 = 串号） |
| ③ | ⛔ **禁止** `init_gsc_client()` 出现在请求处理路径（写全局单例 → 污染其他用户） | `rg 'init_gsc_client' backend/routers/` = 无命中（← 当前 `:198/:199` 仍是遗留，@backend 收敛中） | 有命中（单例被污染） |
| ④ | 「未连接 GSC」是**正常业务状态**非异常 ⇒ 返回干净结果（connected=false / []），**不得 500** | `/status` 无 token → `GSCConnectionStatus(connected=False)`；`/sites` 无 token → `[]` | 无 token 时抛异常/500 |
| ⑤ | 工厂选择规则：请求路径**首选** `get_gsc_client_safe(user_id)`（检查存在 + try/except → None）；`get_gsc_client_for_user` **不**检查存在（未连接会抛）⇒ ⛔ 请求路径禁直接用 `for_user` 变体 | `/status` `/sites` `/test` `/disconnect` 走 `*_safe`（或等价存在检查） | 直接 `get_gsc_client_for_user` 且无存在检查（未连接即 500） |
| ⑥ | GSC 客户端**不得**是进程级共享单例（`_gsc_client` global）；每请求按 user_id 构造 | 路由层不引用 `_gsc_client` / `get_default_gsc_client` | 路由层引用全局单例状态 |

> ⭐ **配套事实（编排方 §214 + 实跑确认）**：`get_gsc_client_for_user`（:517-520）**不检查文件存在、永不返回 None** ⇒ 若误用，其调用方的 `if client is None` 分支是**死代码** ⇒ **「未连接 ⇒ 干净结果」靠【工厂选择】保证（必选 `*_safe`），不靠调用方判 None**。已确认 @backend 在途已按此改（`gsc_auth.py:227-230` 改 `get_gsc_client_safe` / `:285-289`、`:320-324` 改 `get_gsc_client_for_user` + 注释「决策 49 串号 P0 修复」）。

### 8.2 验证命令（逐字实跑过）

```bash
# ① 按用户取法使用清单（应 ≥3 处：status/sites/test 均按用户）
rg -n 'get_gsc_client_for_user|get_gsc_client_safe' backend/routers/gsc_auth.py
#   实跑当前（@backend 在途）：9 行命中（:228/:230/:287/:289/:322/:324 等），✅ 已按用户

# ② 全局违约残留（目标 = 无命中；当前 :198/:199 init_gsc_client 遗留待收敛）
rg -n 'get_gsc_client\(\)|get_default_gsc_client\(\)|init_gsc_client' backend/routers/gsc_auth.py
#   实跑当前：:198/:199 init_gsc_client 仍在（/callback 旧路径）→ 归 @backend 收敛为 *_safe

# ③ 全仓按用户取法范式（MCP 集成已在用 *_safe，作为参考实现）
rg -n 'get_gsc_client_safe' backend/mcp_integration/tools/google_search_console.py | head -4
```

---

## 9. ⭐ 契约补口径 ②：鉴权依赖【不得写在 class body 内】（架构约束，§214）

> **背景事实（实读 + 独立脚本复现）**：`backend/middleware/auth_middleware.py:75` `require_admin(current_user: dict = Depends(get_current_user))` 写在 `class AuthMiddleware` 内。**根因 = 求值时机，非风格**：`class body` 是独立作用域 ⇒ `Depends(get_current_user)` 在**类定义执行时**求值 ⇒ 此时类命名空间里 `get_current_user` 是 **staticmethod 描述符对象**（非函数）⇒ FastAPI 视为同步 callable ⇒ 调用得到 coroutine ⇒ 未 await ⇒ `.get()` ⇒ `AttributeError: 'coroutine' object has no attribute 'get'` ⇒ **500**。而模块顶层 `get_current_user = AuthMiddleware.get_current_user`（:86）在导入时求值 ⇒ **真函数** ⇒ 匿名 ⇒ 401 ✅。

### 9.1 六条架构口径（每条含判定）

| # | 口径 | ✅ 合规判定 | ⛔ 违规判定 |
|---|---|---|---|
| ① | 鉴权守卫**不得**在 class body 内引用鉴权依赖（`Depends(...)` 默认值位置） | AST 判据命中 0 | AST 判据命中 ≥1（当前 `require_admin:75` 即违规） |
| ② | 鉴权守卫应为**模块级函数**；若必须留 class 内 ⇒ 显式 `await AuthMiddleware.get_current_user(credentials)` | 模块级定义 / 显式 await | class 内 `Depends(get_current_user)` 默认值 |
| ③ | ⛔ 不可写 `Depends(AuthMiddleware.get_current_user)`（class body 内类尚未定义 ⇒ NameError） | 无此形态 | 出现即违规 |
| ④ | 架构层判据：核依赖对象的**真实身份**（是否真 async 函数）＋**被引用作用域**，不能只核依赖名 | 判据检查描述符 vs 函数 + 作用域 | 只按依赖名匹配（会误判 `Depends(security)` 合法形态） |
| ⑤ | 失效守卫**定性**：fail-closed 到 500（匿名拿不到数据）⇒ **不是可用鉴权**（合法用户同样被挡）⇒ **单列独立缺陷类，不得计为「已修复」** | 缺陷清单单列 | 混入「已修复」计数 |
| ⑥ | ⛔ `get_current_user_optional`（返回 None 的弱依赖）**禁止**用于读侧鉴权（弱依赖 ⇒ 匿名读他人数据） | 读侧用强鉴权 / 显式判 None | 读侧直接 Depends(optional) 当鉴权 |

### 9.2 验证命令（逐字实跑过 ✅——含「先静音后验证」教训）

```bash
# ⭐ 命中 1 处真违规（require_admin:75），不误报合法的 Depends(security)（:25/:64）
cd /Volumes/software/new-code/autograph-pricing
/Volumes/software/new-code/autograph.ai/backend/venv/bin/python - <<'PY'
import ast
tree = ast.parse(open("backend/middleware/auth_middleware.py").read())
hits = []
FUNC_TYPES = (ast.FunctionDef, ast.AsyncFunctionDef)   # ⭐ 必须含 AsyncFunctionDef！async def 是它
for node in ast.walk(tree):
    if isinstance(node, ast.ClassDef):
        class_funcs = {i.name for i in node.body if isinstance(i, FUNC_TYPES)}
        for item in node.body:
            if isinstance(item, FUNC_TYPES):
                args, defaults = item.args.args, item.args.defaults
                off = len(args) - len(defaults)
                for i, d in enumerate(defaults):
                    if isinstance(d, ast.Call) and isinstance(d.func, ast.Name) and d.func.id == "Depends":
                        dep = d.args[0] if d.args else None
                        dn = dep.id if dep and isinstance(dep, ast.Name) else None
                        if dn in class_funcs:   # 引用类内函数 = 描述符陷阱
                            hits.append(f"违规: {item.name}({args[off+i].arg}=Depends({dn})) @ line {item.lineno}")
                for arg, d in zip(item.args.kwonlyargs, item.args.kw_defaults):
                    if d and isinstance(d, ast.Call) and isinstance(d.func, ast.Name) and d.func.id == "Depends":
                        dep = d.args[0] if d.args else None
                        dn = dep.id if dep and isinstance(dep, ast.Name) else None
                        if dn in class_funcs:
                            hits.append(f"违规: {item.name}({arg.arg}=Depends({dn})) @ line {item.lineno}")
print("真违规:", hits if hits else "无 — 全仓合规")
PY
# 实跑输出: ['违规: require_admin(current_user=Depends(get_current_user)) @ line 75']（唯一真违规）
```

> ⭐ **踩坑记录（本契约命令开发过程，教训已吸收）**：① 第一版判据查 `arg.annotation`（注释位置）→ 漏掉默认值位置 ⇒ 假阴性 0；② 第二版查 `arg.default` → `ast.arg` 无该属性 ⇒ 假阴性 0；③ 第三版只匹配 `ast.FunctionDef` 漏 `AsyncFunctionDef` ⇒ 假阴性 0；④ **最终版** = `args.defaults`（位置默认值列表，与 args 尾部对齐）+ `kw_defaults` + `FUNC_TYPES` 含 async + 类内函数名集合过滤 ⇒ 精确命中 1 真违规、0 误报。**判据必须「先静音验证（故意放违规副本应红、合法副本应绿）再上纲」**。

---

*本契约由 @architect 依 §196.1 缺陷派单产出；基线 `ee4d0af5`；§214 补口径追加于 `a48906d4` 后；零代码改动；@pm 裁方案（甲/乙）后 @backend 落地。*