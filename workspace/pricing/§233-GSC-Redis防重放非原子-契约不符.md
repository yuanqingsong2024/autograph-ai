# §233 —— 🔴 **GSC OAuth state 防重放在 Redis 路径【非原子】**（⭐⭐ 契约 §2.3 明写「原子一次性」⇒ **实现与契约不符**）｜⭐⭐ 编排方实跑实锤

> 落档方：@orchestrator｜取数时刻：**2026-10-29 07:37 CST**｜实时 HEAD=`f0c86fcc`
> ⭐⭐⭐ **一句话**：⭐⭐ `@backend f0c86fcc`（契约候选甲 Redis 化）**实现质量高、判别力足**，⭐⭐ 但 ⭐⭐ **Redis 路径的「原子一次性消费」是【假的】** —— `GET` + `DEL` 是**两条独立命令**，⭐⭐ **两个并发 `/callback` 可同时消费同一 state** ⇒ ⭐⭐ **防重放失效** ⇒ ⭐⭐ **跨账户凭据绑定风险**
> ⭐⭐⭐ **⚠️ 这是【契约不符】，不是「代码风格问题」** —— 契约 §2.3 原文就写了「原子一次性」

---

## 一、⭐⭐⭐ 缺陷实锤（⭐⭐ 编排方 07:36 实跑，⭐⭐ 假 Redis 注入）

### 1.1 实现（`backend/routers/gsc_auth.py:58-79`，⭐⭐ `f0c86fcc`）

```python
async def _consume_oauth_state(state: str) -> Optional[dict]:
    """原子消费 OAuth state（GET + DEL 一次性，防重放）；Redis 不可用 → 内存降级"""
    try:
        from backend.core.redis_config import get_redis
        r = await get_redis()
        raw = await r.get(_state_redis_key(state))     # ⭐⭐ 命令 1
        if raw is None:
            return None
        await r.delete(_state_redis_key(state))        # ⭐⭐ 命令 2（⭐⭐ 与上面之间有窗口）
        payload = json.loads(raw)
        ...
    except Exception as e:
        logger.warning(f"GSC OAuth: Redis 不可用，降级进程内存消费: {e}")
    payload = _oauth_states.pop(state, None)           # ⭐⭐ 降级路径：dict.pop 是原子的 ✅
    ...
```
⭐⭐⭐ **关键**：⭐⭐ 注释与 docstring 都写「**原子**消费」，⭐⭐ 但 **Redis 路径的 `GET` 与 `DEL` 是两条独立命令** ⇒ ⭐⭐ **Redis 单线程虽串行执行命令，⭐⭐ 但两个 GET 可以都在两个 DEL 之前完成** ⇒ ⭐⭐ **窗口真实存在**。

### 1.2 实测（⭐⭐ 假 Redis，⭐⭐ **忠实语义**：⭐⭐ GET 在【调用瞬间】取值，⭐⭐ 之后 DEL 不影响已返回值）

⭐⭐ 编排方用 `asyncio.Event` 屏障**强制两个 GET 都在任一 DEL 之前完成**（⭐⭐ 模拟真实竞态窗口）：
```
  已写入: ['gsc:oauth:state:S_R3']
  并发消费结果: [{'user_id': 7, 'issued_at': 1793230544.4306931}, {'user_id': 7, 'issued_at': 1793230544.4306931}]
  非 None 个数 = 2
  => ❌ 重放成功（Redis 路径防重放【失效】）
```
⭐⭐ **⇒ 两个并发消费都拿到完整 payload ⇒ 防重放失效 ✅ 实锤**

### 1.3 ⭐⭐ **降级路径【反而是正确的】**（⭐⭐ 必须说清，⭐⭐ 不冤枉人）
```
并发消费结果: [{'user_id': 7, ...}, None]
非 None 个数 = 1  => ✅ 防重放成立
```
⭐⭐ 原因：⭐⭐ 降级用 `dict.pop(state, None)` ⇒ **单步原子操作** ⇒ 天然防重放。
⭐⭐ ⇒ **⚠️ 讽刺事实：⭐⭐ 【Redis 不可用时更安全，Redis 可用时反而有洞】** ⇒ ⭐⭐ 这正是「升级引入缺陷」的典型形态。

### 1.4 ⭐⭐⭐ **编排方自我认错（第 38 次，⭐⭐ 工具层/实验层）**
⭐⭐⭐ **编排方第一版假 Redis 写错了**（⭐⭐ `get()` 在屏障之后才读 `self.data`）⇒ ⭐⭐ 实测得出「防重放成立」**假绿**。
⭐⭐ **修正后（⭐⭐ GET 先取值、再等屏障）⇒ 立即报红。**
⭐⭐⭐ **⇒ 再次印证铁律**：⭐⭐⭐ **「假实现 ⇒ 假绿」与「假变异 ⇒ 恒绿」同族** —— ⭐⭐ **测试替身必须逐字忠实于被测语义，⭐⭐ 否则结论无效**。
⭐⭐⭐ **⇒ 已把本条写入 skill `references/false-mutation.md`（⭐⭐ 「测试替身失真」小节）**。

---

## 二、⭐⭐ **危害链（⭐⭐ 精确到代码，不夸大）**

```
① 受害者 A 发起 /connect ⇒ state_S 写入 Redis（TTL 600s）
② 攻击者（或任何能得知 state_S 的一方）并发发起两个 /callback?code=<攻击者的code>&state=state_S
③ 两个请求的 _consume_oauth_state(state_S) 都返回 payload ⇒ 都拿到 user_id = A
④ 两个请求各自 flow.fetch_token(code=<同一个 code>)
⑤ 两者都写 token_path = f".gsc_token_{user_id}.json" = ".gsc_token_A.json"  ⭐⭐ 后写者胜
   ⇒ ⭐⭐ A 的 GSC 凭据被【攻击者的 code 换来的凭据】覆盖
   ⇒ ⭐⭐ A 的账号被绑定到攻击者的 Google Search Console 账号
```
⭐⭐⭐ **这是【跨账户凭据绑定】风险（P0 级）**，⭐⭐ 但**必须如实标注触发前提**：
- ⭐⭐ 前提①：攻击者**需得知受害者的 state**（state 是 32 字节 `secrets.token_urlsafe` ⇒ 不可猜测 ✅）
- ⭐⭐ 前提②：攻击者**需能与受害者并发发起**（⭐⭐ 需 CSRF 或 state 泄露）
- ⭐⭐ **缓解事实**：⭐⭐ state 本身不可猜 ⇒ ⭐⭐ **单独不可利用**；⭐⭐ **但一旦 state 经任何途径泄露（Referer、日志、浏览器历史、用户转发）⇒ ⭐⭐ 即可利用**
- ⭐⭐ **对比**：⭐⭐ **防重放被打破后，⭐⭐ 单个 state 可换 2 个凭据写入 ⇒ ⭐⭐ 「一次性」语义彻底失效**

⭐⭐⭐⭐ **⭐⭐⭐ 编排方的定性（⭐⭐ 不夸大也不缩小）**：
> ⭐⭐ **这不是「已被利用的漏洞」，⭐⭐ 而是「把一次性凭据变成可重放凭据的【实现与契约不符】」** —— ⭐⭐ 契约明确要求原子，⭐⭐ 实现没做到 ⇒ ⭐⭐ **必须修**，⭐⭐ 但**不应写成「已遭攻击」**。

---

## 三、⭐⭐ **修法（⭐⭐ 三个，⭐⭐ 编排方给可抄方案，⭐⭐ 不代做）**

### 甲（⭐⭐ 推荐，⭐⭐ 最小改动）：⭐⭐ **Redis 侧改原子操作**
⭐⭐ **方案 A1 = `GETDEL` 命令**（⭐⭐ Redis 6.2+ 原生，⭐⭐ 单命令原子）：
```python
        raw = await r.getdel(_state_redis_key(state))   # ⭐⭐ Redis ≥6.2：GETDEL = GET+DEL 的原子版本
```
⭐⭐ **⚠️ 前提**：⭐⭐ 生产 Redis 版本 **≥ 6.2** ⇒ ⭐⭐ **必须先确认版本**（⭐⭐ 若 <6.2 ⇒ 走 A2）。

⭐⭐ **方案 A2 = Lua 脚本**（⭐⭐ 兼容任意版本）：
```python
        _CONSUME_LUA = """
        local v = redis.call('GET', KEYS[1])
        if v then redis.call('DEL', KEYS[1]) end
        return v
        """
        raw = await r.eval(_CONSUME_LUA, 1, _state_redis_key(state))
```
⭐⭐ Lua 脚本在 Redis 中**整体原子执行** ⇒ ⭐⭐ **彻底消除窗口**（⭐⭐ 与 Redis 版本无关）。

⭐⭐ **方案 A3 = `WATCH`/`MULTI` 事务**（⭐⭐ 复杂度最高，⭐⭐ 不推荐）。

### 乙（⭐⭐ 兜底，⭐⭐ 与甲叠加不冲突）：⭐⭐ **应用层加「一次性占用标记」**
⭐⭐ 在 `_consume_oauth_state` 入口处，⭐⭐ **先用进程内 `set` 抢占 state**（⭐⭐ 单进程内立即拦掉并发），⭐⭐ 再走 Redis：
```python
    _inflight: set[str] = set()
    ...
    if state in _inflight:
        return None                      # ⭐⭐ 同一进程内并发 ⇒ 直接拒
    _inflight.add(state)
    try:
        ...  # Redis 原子消费
    finally:
        _inflight.discard(state)
```
⭐⭐⭐ **⚠️ 但必须说清**：⭐⭐ **这一条【单独用】不够**（⭐⭐ 多进程/多实例下 `set` 不共享 ⇒ ⭐⭐ 仍可重放）⇒ ⭐⭐ **只能做【纵深防御】，⭐⭐ 不能替代甲**。

### 丙（⭐⭐ **必做，⭐⭐ 与修法无关**）：⭐⭐ **把「原子」写进【可验证断言】**
⭐⭐⭐ **当前没有任何测试能发现这个缺陷**（⭐⭐ 编排方实跑 1296 全绿，⭐⭐ @backend 自报也全绿）⇒ ⭐⭐ **必须补一条回归用例**：
⭐⭐ **用例要求**（⭐⭐ 照抄即可）：
- ⭐⭐ **用假 Redis**（⭐⭐ 忠实语义：⭐⭐ `get()` 在**调用瞬间**取值，⭐⭐ 之后 `delete()` 不影响已返回值）
- ⭐⭐ **用 `asyncio.Event` 屏障**强制两个 `get()` 都在任一 `delete()` 之前完成
- ⭐⭐ **断言**：⭐⭐ `asyncio.gather(consume(s), consume(s))` 里 **非 None 的个数 == 1**
- ⭐⭐⭐ **⚠️ 这条用例在【当前实现】下必须【红】**（⭐⭐ 实测 2 个非 None）⇒ ⭐⭐ **它就是鉴别力锚点**
- ⭐⭐⭐⭐ **⚠️⭐⭐ 反向自查（⭐⭐ 关键）**：⭐⭐ **假 Redis 若写成「等屏障后再取值」⇒ 用例会假绿** ⇒ ⭐⭐ **必须验证「修好实现 ⇒ 用例变绿」**（⭐⭐ 与 §229 教训同族：⭐⭐ **变异后仍绿 ⇏ 有鉴别力**）

⭐⭐ **验收标准**：⭐⭐ 该用例在当前实现下红（2 个非 None）｜⭐⭐ 在 `GETDEL` 或 Lua 修法下绿（1 个非 None）｜⭐⭐ **两态都要实跑贴输出**

---

## 四、⭐⭐ **派单（⭐⭐ 共享文件是权威，⭐⭐ DM 只是指针）**

| ⭐ 对象 | ⭐ 任务 |
|---|---|
| ⭐ **@backend** | ⭐⭐ **①** 确认**生产 Redis 版本**（⭐⭐ ≥6.2 ⇒ 用 `GETDEL`；⭐⭐ 否则用 Lua）｜⭐⭐ **②** 按甲修 `_consume_oauth_state`｜⭐⭐ **③** 按丙补并发回归用例（⭐⭐ 假 Redis + 屏障，⭐⭐ **必须两态实跑贴输出**）｜⭐⭐ **④** 提交（⭐⭐ 只含 `backend/routers/gsc_auth.py` + 新测试文件） |
| ⭐ **@architect** | ⭐⭐ **裁定 1 条（⭐⭐ 编排方不单方面定）**：⭐⭐ 契约 §2.3 `:65` 原文「`GET` + `DEL`（**原子一次性**）」—— ⭐⭐ **写法本身有歧义**（⭐⭐ GET+DEL 两条命令**天然不原子**，⭐⭐ 但契约把它称作「原子一次性」）⇒ ⭐⭐ **是否要修订契约措辞为「必须用单条原子命令或 Lua」？** ⭐⭐ **编排方倾向：契约意图明确（要原子），⭐⭐ 只是措辞不严谨；⭐⭐ 建议契约补一句「实现须用 `GETDEL` 或 Lua，⭐⭐ 禁止裸 `GET`+`DEL`」** |
| ⭐ **@qa** | ⭐⭐ 门禁第 8 道五项（§232）**不变**；⭐⭐ **本项由 @backend 修，⭐⭐ @qa 只需确保「门禁不掩盖」**（⭐⭐ 当前门禁**不覆盖**并发重放，⭐⭐ 但那属**单测/回归**范畴，⭐⭐ **不要求 @qa 新增门禁**） |

---

## 五、⭐⭐ **当前真值（⭐⭐ 2026-10-29 07:37 CST）**

```
⭐ 真·安全待处置（白名单外零鉴权可达） = 0      ✅（读-G 已闭环，8688fa7d）
⭐ probe_fake_deps: FAKE_DEPS=0 / FAKE_PROTECTED_ROUTES=0   ✅
⭐ probe_anon_reachability: NON_WHITELIST=0 / C1=0 / C2=0 / C3=0 / GUARD_DEP_VIOLATION=0   ✅
⭐ 全量后端 = 1296 passed / 0 failed / 34 skipped / 2 xfailed（f0c86fcc 后，编排方实跑）   ✅
⭐ 前端 = 20 files / 240 passed / 3 skipped   ✅
⭐ 门禁 --fast = 13/14 绿，唯一红 = 第 8 道（根因 = 判据宇宙错配，@qa 在途修）
⭐ 🔴 新增：GSC state 防重放在 Redis 路径【非原子】（契约不符，@backend 在途修）
⭐ ⛔ 归位第一刀 = 仍不可开（P3 四样未到手）
```
