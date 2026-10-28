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
- `/callback` 消费：`GET` + `DEL`（**原子一次性**）→ 防重放；
- 内存降级（Redis 不可用）：同形 dict + 同样 TTL（无 Redis 时靠应用侧清理，启动时清空 → 见失败模式）。

### 2.4 失败模式

| 场景 | 行为 | 风险 |
|---|---|---|
| state 不存在/已消费 | 400「无效的 OAuth 状态」 | ✅ 正常（幂等拒绝） |
| state 过期（>10min） | 400 + 清理键 | ✅ 正常 |
| 篡改 state | 查不到（高熵 32 字节 + 随机）→ 400 | ✅ 无「猜中」风险（2^256） |
| 重放已消费 state | 已被 DEL → 400 | ✅ 防重放 |
| Redis 不可用（降级内存） | 单实例 OK；多实例 → callback 可能查不到 → 误报 400 | 🔴 **多实例是根本缺陷**（见 Q3 补充） |
| 存储无此 state | 400 | ✅ |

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

## 6. ⛔ 不在本契约范围（必须后续修，防留尾巴）

1. **/sites + /status 两条 GET** 改 `get_current_user_optional`（读到真实用户凭据；清理幽灵 `.gsc_token_1.json`）——待 P5（零鉴权批次 2/3 收口后）
2. **幽灵凭据清理**：`.gsc_token_1.json` 残留发现后删除（一次性运维动作，需 Daniel 授权或应用内「断开」）
3. **`/callback` 的 state TTL 已过但未清理的内存泄漏**（候选甲/乙落地后自然消除——Redis TTL / 内存降级时启动清理）
4. **前端「已连接」状态展示**：/status 改 optional 后，未登录用户看到什么（契约建议 connected=False，前端无需改，但需 @frontend 确认无 401 处理假设）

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

*本契约由 @architect 依 §196.1 缺陷派单产出；基线 `ee4d0af5`；零代码改动；@pm 裁方案（甲/乙）后 @backend 落地。*