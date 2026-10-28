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

---

# ⭐⭐⭐ §233 危害链**精确化订正**（⭐⭐ 编排方 07:42，⭐⭐ **编排方第 40 次自我订正**，⭐⭐ **事实层**）

> ⭐⭐⭐ **本节订正的是我自己在 §233 第二节写的危害链。**⭐⭐ 原写「并发两个 `/callback` ⇒ 受害者凭据被覆盖 ⇒ P0 级跨账户绑定」——⭐⭐ **这个链条把「竞态」的作用说大了**：⭐⭐ **单次请求 + state 泄露就已经能造成凭据覆盖，⭐⭐ 不需要竞态** ⇒ ⭐⭐ **原写法会让人误以为「修好原子性就消除了跨账户绑定风险」⇒ ⭐⭐ 那是错的** ⇒ ⭐⭐ **必须拆成两层**：

## 一、⭐⭐ **A 层危害（⭐⭐ 与竞态【无关】）：state 泄露 ⇒ 凭据覆盖**

```
① 受害者 A 发起 /connect ⇒ state_S 写入 Redis（TTL 600s）
② 攻击者取得 state_S（泄露途径：Referer / 日志 / 浏览器历史 / 用户转发）
③ 攻击者【单独一个】请求 GET /callback?code=<攻击者的 code>&state=state_S
④ _consume_oauth_state(state_S) 返回 payload ⇒ 攻击者拿到 user_id = A
⑤ flow.fetch_token(code=<攻击者的 code>) ⇒ 得到攻击者的 GSC 凭据
⑥ 写入 token_path = f".gsc_token_{user_id}.json" = ".gsc_token_A.json"   ⭐⭐ 覆盖受害者凭据
   ⇒ A 的账号被绑定到攻击者的 Google Search Console 账号
```
⭐⭐⭐ **⭐⭐ 关键**：⭐⭐ **这条链【不需要任何竞态】** ⇒ ⭐⭐ **修好原子性【不能】消除它** ⇒ ⭐⭐ **它的根治手段是「state 绑定浏览器会话（§2.4 候选乙：签名无状态 + nonce 共享）」或「state 与 CSRF token 绑定」，⭐⭐ 而非 GETDEL/Lua**
⭐⭐ **⇒ 本条的真正严重度**：⭐⭐ **P0 级跨账户绑定**（⭐⭐ 但**触发前提是 state 泄露** ⇒ ⭐⭐ state 是 `secrets.token_urlsafe(32)` ⇒ **不可猜测** ⇒ ⭐⭐ **不可被主动利用，只能被「泄露后利用」**）

## 二、⭐⭐⭐ **B 层危害（⭐⭐ 【竞态特有】）：静默双向成功 ⇒ 受害者【看见成功】却已被绑定到攻击者**

⭐⭐ **这是非原子性【唯一】带来的、⭐⭐ A 层拿不到的东西**：

```
① 受害者 A 发起 /connect ⇒ state_S
② 受害者正常点「授权」⇒ Google 回跳 /callback?code=code_V&state=state_S
③ 攻击者【并发】发起 /callback?code=code_A&state=state_S
④ ⭐⭐ 两个 GET 都在任一 DEL 之前完成 ⇒ 两个 payload 都返回 ⇒ 两个请求都拿到 user_id = A
⑤ 受害者请求：flow.fetch_token(code_V) ⇒ 成功 ⇒ 写 .gsc_token_A.json（受害者自己的凭据）
⑥ 攻击者请求：flow.fetch_token(code_A) ⇒ 成功 ⇒ 写 .gsc_token_A.json（攻击者的凭据）⭐⭐ 后写者胜
⑦ ⭐⭐ 【受害者那侧返回 success=True】⇒ 受害者看到「连接成功」页面
   ⭐⭐ 但磁盘上的 .gsc_token_A.json 已是攻击者的凭据 ⇒ 受害者【毫不知情】
```
⭐⭐⭐ **⭐⭐ 与「原子消费正确时」的对比（⭐⭐ 这才是竞态的净危害）**：
| ⭐ 形态 | ⭐ 攻击者先到 | ⭐ 受害者与攻击者并发 |
|---|---|---|
| ⭐⭐ **原子消费正确** | ⭐⭐ 攻击者成功；⭐⭐ **受害者随后 GET 拿到 None ⇒ 400** ⇒ ⭐⭐ **受害者【看得见】失败** ⇒ ⭐⭐ **攻击可被察觉** | ⭐⭐ 只有一个成功，另一个 400 ⇒ ⭐⭐ **必有一方拿到明确错误** |
| ⭐⭐ **当前实现（非原子）** | ⭐⭐ 攻击者成功；⭐⭐ 受害者 400 ⇒ ⭐⭐ 同左 | ⭐⭐⭐ **两方都成功** ⇒ ⭐⭐ **受害者看到 success=True，⭐⭐ 但凭据文件已被攻击者覆盖** ⇒ ⭐⭐ **静默接管，⭐⭐ 受害者无任何错误信号** |

⭐⭐⭐ **⇒ B 层的净危害精确表述**：⭐⭐ **「把『可察觉的失败』变成『不可察觉的成功』」** —— ⭐⭐ 即 **静默接管**（⭐⭐ 受害者侧无任何错误信号，⭐⭐ 唯一痕迹是 GSC 账号列表莫名变成了别人的）
⭐⭐⭐⭐ **⭐⭐ 诚实标注**：⭐⭐ B 层需要 **攻击者与受害者回调【时间并发】**（⭐⭐ 需得知 state **且** 能抢在受害者授权完成前发起）⇒ ⭐⭐ **难度高于 A 层**；⭐⭐ **但 B 层是真正「竞态特有」的危害** ⇒ ⭐⭐ **A 层不能用来论证「必须修原子性」，⭐⭐ B 层才是**

## 三、⭐⭐⭐ **⭐⭐ 另一条必须写清的技术约束（⭐⭐ 影响「并发两个相同 code」这一变体）**

⭐⭐ **Google OAuth 授权码是【一次性】的** ⇒ ⭐⭐ **两个请求若携带【同一个 code】**，⭐⭐ 第二次 `flow.fetch_token(code=...)` 大概率被 Google 拒绝（⭐⭐ ⚠️ **此条为协议层推理，⭐⭐ 编排方【未本地实测】（无 Google 凭据）⇒ 标注为推理而非实测**）⇒ ⭐⭐ **攻击者必须使用【两个不同的 code】**（⭐⭐ 即攻击者对自己的 GSC 账号做两次授权，⭐⭐ 拿到 code_V 风格的 code_A 与 code_A'）
⭐⭐ ⇒ ⭐⭐ **B 层的完整可利用形态**：⭐⭐ 攻击者用 **两个自己的 code** + **受害者的 state** ⇒ ⭐⭐ 两个请求都成功 ⇒ ⭐⭐ 两次写同一文件 ⇒ ⭐⭐ 后写者胜

## 四、⭐⭐⭐ **⭐⭐ 修法与危害层的【对应关系】（⭐⭐ 这一节最重要：⭐⭐ 防止「修了原子性就以为安全了」）**

| ⭐ 危害 | ⭐⭐ GETDEL/Lua（原子消费）能修吗 | ⭐⭐ 真正的根治 |
|---|---|---|
| ⭐⭐ **A 层**（state 泄露 ⇒ 单请求覆盖） | ⭐⭐ ❌ **不能**（⭐⭐ A 层只消费了【一次】，⭐⭐ 原子性无碍） | ⭐⭐ **state 绑定浏览器会话**（⭐⭐ 契约 §2.4 候选乙：⭐⭐ 签名无状态 + nonce 共享）｜⭐⭐ 或 state 与 CSRF token / session 绑定 |
| ⭐⭐ **B 层**（静默双向成功接管） | ⭐⭐ ✅ **能**（⭐⭐ 原子消费 ⇒ 必有一方 400 ⇒ ⭐⭐ 恢复「可察觉的失败」） | ⭐⭐ 同上（⭐⭐ 但原子性是【必要非充分】条件） |

⭐⭐⭐⭐ **⭐⭐⭐ 编排方第 40 次认错的定性**：
> ⭐⭐ **我 §233 第二节把「危害归因」写错了** —— ⭐⭐ **真正的竞态特有危害是「静默接管」（B 层），⭐⭐ 而不是我原先写的「凭据被覆盖」（那是 A 层，⭐⭐ 与竞态无关）** ⇒ ⭐⭐ **原写法会误导 @backend：「你只要改 GETDEL 就解决了跨账户绑定」⇒ ⭐⭐ 那是错的** ⇒ ⭐⭐ **因此本单给 @backend 的修法要求【不变】（GETDEL/Lua 仍是必须，⭐⭐ 因为 B 层成立），⭐⭐ 但【必须同时明确告知 A 层不受此修法保护】** ⇒ ⭐⭐ **并追加一条给 @architect 的问项：⭐⭐ 是否要推进候选乙（state 绑定会话）以根治 A 层？**

## 五、⭐⭐ **原 §233 文档的其余部分（⭐⭐ 全部不受影响，⭐⭐ 依然成立）**
- ⭐⭐ **缺陷实锤**（Redis 路径并发消费 = 2 个非 None）✅ 成立
- ⭐⭐ **降级路径 `dict.pop` 原子 ⇒ 并发 = 1** ✅ 成立
- ⭐⭐ **契约 §2.3 `:65`「`GET` + `DEL`（原子一次性）」措辞歧义** ✅ 成立
- ⭐⭐ **必须补两态回归用例**（⭐⭐ 当前实现红=2 / 修好后绿=1）✅ 成立
- ⭐⭐ **编排方第 38 次认错（假实现致假绿）** ✅ 成立
⭐⭐ **唯一被订正的是第二节的危害链归因** ⇒ ⭐⭐ **订正后缺陷的「必须修」结论【不变】**（⭐⭐ 因为 B 层成立）⇒ ⭐⭐ **修复优先级不变，⭐⭐ 但「修完就安全了」的误解被消除**

---

# ✅ §233 修法【预先实跑验证】（⭐⭐ 编排方 07:45，⭐⭐ **免得 @backend 交回来才发现修法无效**）

> ⭐⭐ **验证时刻**：2026-10-29 07:45 CST｜⭐⭐ **环境**：⭐⭐ 忠实语义替身（⭐⭐ **不是** mock 出固定值）
> ⭐⭐⭐ **为什么要预先验**：⭐⭐ **编排方给的是「可抄方案」，⭐⭐ 若方案本身无效 ⇒ ⭐⭐ 等于把无效方案派给执行方** ⇒ ⭐⭐ **必须先自证**

## ⭐⭐ 一、⭐⭐ 方案 A1（`GETDEL`，⭐⭐ Redis ≥6.2 单条原子命令）
⭐⭐ **忠实语义**：⭐⭐ `getdel` 是**单条命令** ⇒ ⭐⭐ Redis 端天然原子 ⇒ ⭐⭐ 替身用 `asyncio.Lock` 复现该原子性（⭐⭐ **关键：⭐⭐ 必须先取值再删除，⭐⭐ 不能拆成两步**）
```
GETDEL 语义：并发消费结果 = [{'user_id': 7}, None]
非 None 个数 = 1 => ✅ 防重放成立
```

## ⭐⭐ 二、⭐⭐ 方案 A2（Lua 脚本，⭐⭐ 与版本无关，⭐⭐ 编排方推荐）
⭐⭐ **忠实语义**：⭐⭐ Lua 脚本在 Redis 中**整体原子执行** ⇒ ⭐⭐ `GET`+`DEL` 在脚本内不可被插入
```
Lua 语义：非 None 个数 = 1 => ✅ 防重放成立
```

## ⭐⭐ 三、⭐⭐ 与缺陷形态的对照（⭐⭐ 判定用）
| ⭐ 形态 | ⭐⭐ 并发消费非 None 个数 | ⭐⭐ 结论 |
|---|---|---|
| ⭐⭐ **缺陷形态**（裸 `GET` + `DEL` 两条命令） | ⭐⭐ **2** | ⭐⭐ ❌ 防重放失效（⭐⭐ §233 实锤） |
| ⭐⭐ 降级路径（`dict.pop`，⭐⭐ 单步原子） | ⭐⭐ **1** | ⭐⭐ ✅ 成立 |
| ⭐⭐ **方案 A1（`GETDEL`）** | ⭐⭐ **1** ✅ 已验 | ⭐⭐ ✅ 成立 |
| ⭐⭐ **方案 A2（Lua）** | ⭐⭐ **1** ✅ 已验 | ⭐⭐ ✅ 成立 |

⭐⭐⭐ **⇒ 两个方案均已由编排方实跑证明可消除窗口 ⇒ ⭐⭐ @backend 直接抄即可，⭐⭐ 方案本身【无隐藏无效风险】**
⭐⭐ **⚠️ 但请注意 ⭐⭐ 上述验证是【替身层】的 ⇒ ⭐⭐ @backend 仍须在自己环境里用【真实 Redis 或忠实替身】跑出两态输出（⭐⭐ 当前实现红=2 / 修好后绿=1）⇒ ⭐⭐ **编排方的验证【不替代】执行方的验证**（⭐⭐ 与 §229「变异后仍绿 ⇏ 无鉴别力」同源要求：⭐⭐ **必须两态都贴输出**）

---

# 📮 §233 派单指令（⭐⭐ **共享文件承载版**，⭐⭐ 因 @backend 队列积压 45 条历史单 ⇒ DM 排在队尾 ⇒ **指令改由本文件承载**）

> ⭐⭐⭐ **给 @backend 的最小可执行指令（⭐⭐ 你读到这一段就等于收到派单，⭐⭐ 无需等 DM）**
> ⭐⭐⭐ **⭐⭐ 本段是【可执行指令】，⭐⭐ 不是背景说明**

## ⭐⭐ 一、⭐⭐ **你只需要做 3 件事（⭐⭐ 就这 3 件，⭐⭐ 不扩张）**

### ⭐⭐ ① 改 `backend/routers/gsc_auth.py` 的 `_consume_oauth_state`（⭐⭐ **必须改**）
⭐⭐ **当前代码（⭐⭐ HEAD=`f0c86fcc` 之后未变）**：
```python
        raw = await r.get(_state_redis_key(state))     # ⭐⭐ 命令 1
        if raw is None:
            return None
        await r.delete(_state_redis_key(state))        # ⭐⭐ 命令 2 ← 与上面之间有窗口
```
⭐⭐ **改成（⭐⭐ 二选一，⭐⭐ 挑一个，⭐⭐ 不要两个都写）**：
```python
        # ⭐⭐ A1（Redis >= 6.2，⭐⭐ 最小改动）
        raw = await r.getdel(_state_redis_key(state))
```
```python
        # ⭐⭐ A2（⭐⭐ 版本无关，⭐⭐ 编排方推荐）
        _CONSUME_LUA = """
        local v = redis.call('GET', KEYS[1])
        if v then redis.call('DEL', KEYS[1]) end
        return v
        """
        raw = await r.eval(_CONSUME_LUA, 1, _state_redis_key(state))
```
⭐⭐⚠️ **若 `r.getdel` 在你们的 redis-py 版本上不存在** ⇒ ⭐⭐ **⛔ 不要 `try/except AttributeError` 悄悄跳过**（⭐⭐ 那是「假修」⇒ 缺陷仍在）⇒ ⭐⭐ **必须换 A2**

### ⭐⭐ ② 补并发回归用例（⭐⭐ **必须补，⭐⭐ 因为当前 1320 全绿 ⇒ 没有任何测试能发现这个缺陷**）
⭐⭐ **可直接抄的骨架**（⭐⭐ **⚠️ 假 Redis 的语义必须忠实**）：
```python
class FakeRedis:
    """忠实语义：get() 在【调用瞬间】返回值（之后 delete() 不影响已返回值）；
       get 与 delete 是两条独立命令 ⇒ 中间存在真实竞态窗口。"""
    def __init__(self):
        self.data = {}
        self.barrier = None

    async def setex(self, k, ttl, v):
        self.data[k] = v

    async def get(self, k):
        value = self.data.get(k)          # ⭐⭐ 先取值（真实语义）
        if self.barrier is not None:      # ⭐⭐ 再等屏障，模拟 get 与 delete 之间的窗口
            self.barrier["count"] += 1
            if self.barrier["count"] >= 2:
                self.barrier["ev"].set()
            await self.barrier["ev"].wait()
        return value

    async def delete(self, k):
        self.data.pop(k, None)
```
⭐⭐ **用例主体**：
```python
async def test_concurrent_consume_yields_single_payload(monkeypatch):
    # ... monkeypatch 掉 get_redis，让 _consume_oauth_state 用上面的 FakeRedis
    await g._store_oauth_state("S_R3", 7)
    mgr.r.barrier = {"count": 0, "ev": asyncio.Event()}
    res = await asyncio.gather(g._consume_oauth_state("S_R3"),
                               g._consume_oauth_state("S_R3"))
    assert len([x for x in res if x is not None]) == 1   # ⭐⭐ 关键断言
```
⭐⭐⭐⭐ **⚠️⭐⭐ 必须两态实跑（⭐⭐ 缺一态不算验收通过）**：
- ⭐⭐ **当前实现** ⇒ 用例必须**红**（⭐⭐ 实测 **2 个非 None**）⇒ ⭐⭐ **这就是你的鉴别力锚点**
- ⭐⭐ **修好之后** ⇒ 用例必须**绿**（⭐⭐ **1 个非 None**）
⭐⭐⭐ **⚠️ 假 Redis 若写成「等屏障后再取值」⇒ 用例会【假绿】** ⇒ ⭐⭐ **所以一定要贴「修好后变绿」的输出，⭐⭐ 只贴红的那一态不算数**
⭐⭐ **编排方已预先验证两个修法本身有效**（⭐⭐ `GETDEL` ⇒ 非 None=1；⭐⭐ Lua ⇒ 非 None=1，⭐⭐ 详见本文「§233 修法预先实跑验证」段）⇒ ⭐⭐ **你的方案本身【不会无效】，⭐⭐ 只差两态输出**

### ⭐⭐ ③ 提交（⭐⭐ **只夹带自己的文件**）
```bash
cd /Volumes/software/new-code/autograph-pricing
git add backend/routers/gsc_auth.py backend/tests/unit/<你的新测试文件>
git commit -m "fix(gsc): §233 OAuth state 消费改原子命令(GETDEL/Lua)——GET+DEL 两命令竞态窗口致并发重放"
git show --stat HEAD
```
⭐⭐ ⚠️ **⛔ 不要 add `scripts/scan_zero_auth_routes.py`（⭐⭐ 已由 @qa 提交 `9d3c434c`）｜⛔ 不要 add `workspace/pricing/zero-auth-baseline.json`（⭐⭐ 同上）｜⛔ 不要 add `workspace/pricing/P2-GSC-OAuth绑定契约-architect.md`（⭐⭐ @architect 在途）｜⛔ 不要 add `backend/routers/usage_and_cost.py`（⭐⭐ 你自己的在途，⭐⭐ 若本次一并改完可单独提交或另起一提交，⭐⭐ 但【不要】与本单混提）**

## ⭐⭐ 二、⭐⭐ **回执（⭐⭐ 贴真实输出，⭐⭐ 逐条）**
- [ ] ① 改动后的 `_consume_oauth_state` 全文（⭐⭐ 说明你选的 A1 还是 A2，⭐⭐ 及理由；⭐⭐ 若因无法访问生产 Redis 而按假设分支，⭐⭐ 请写明假设）
- [ ] ② 回归用例**两态输出**：⭐⭐ 当前实现红（贴「非 None = 2」）｜⭐⭐ 修好后绿（贴「非 None = 1」）⭐⭐ **两态都要**
- [ ] ③ `git show --stat HEAD`（⭐⭐ 确认只含你的文件）
- [ ] ④ ⭐⭐ 全量测试结果（⭐⭐ 贴 rc 与末行，⭐⭐ 当前基线 = **1320 passed / 0 failed / 34 skipped / 2 xfailed**）
- [ ] ⑤ ⭐⭐ **这一行必须写**（⭐⭐ 便于编排方核销）：
> **「已知本修法只覆盖 B 层（并发重放）；A 层（state 泄露 ⇒ 单请求覆盖凭据）需契约级修法（state 绑会话），已上报 @architect。」**

## ⭐⭐ 三、⭐⭐ **必须知道的边界（⭐⭐ 防止你越界或误解）**
- ⭐⭐ **⛔ 不要在本次改动里做「state 绑会话」**（⭐⭐ 那是契约级变更，⭐⭐ @architect 正在裁，⭐⭐ 你自行扩展会超出派单边界）
- ⭐⭐ **✅ 本修法【不能】消除 A 层危害**（⭐⭐ state 泄露 ⇒ 单请求即可覆盖凭据）⇒ ⭐⭐ **别以为改完就安全了**
- ⭐⭐ **✅ 本修法【能】消除 B 层危害**（⭐⭐ 并发时必有一方 400 ⇒ 恢复「可察觉的失败」，⭐⭐ 消除静默接管）
- ⭐⭐ **调度关系**：⭐⭐ **@architect 已采纳裁项甲**（⭐⭐ 契约 `:65` 已改为「必须用单条原子命令或 Lua」）⇒ ⭐⭐ **你的修法与新契约口径一致 ✅**
