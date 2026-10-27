# 🔴 @backend 紧急单：请先分 2 批 commit 把成果入库

> 指挥官 11:30 实测确认：你的工作区代码**可安全入库**（P1a 65 passed / 契约 15/16），
> 入库零风险，不会把坏代码写进仓库。

## 为什么急

**17 个文件、369 行代码在磁盘上躺了一天，一行都没进 git。**
- 一次 `git checkout -- .` / `git reset --hard` / `git clean -fd` → **全部蒸发**
- 那 3 个 `??` 新文件**连 `git checkout` 都救不回来**
- @qa 刚提交的测试（`b7d04a55`，**已入库**）**引用的正是你还没入库的实现**
  → 仓库此刻**自相矛盾**：测试在仓库里，被测代码不在

## 第 1 批 —— P1a 新增能力
```bash
cd /Volumes/software/new-code/autograph-pricing
git add backend/services/resource_quota.py \
        backend/services/resource_quota_service.py \
        backend/alembic/versions/2026_10_27_p1a_publish_org_id.py \
        backend/models/db_models.py
git diff --cached --stat
git commit -m "feat(p1a): 新增资源总量型额度服务 + publish_records 加 organization_id 迁移"
```

## 第 2 批 —— 接入与错误契约
```bash
git add backend/main.py \
        backend/models/api_response.py \
        backend/routers/batch_publish.py \
        backend/routers/brand.py \
        backend/routers/brand_profiles.py \
        backend/routers/organizations.py \
        backend/routers/publishing.py \
        backend/services/batch_publish_service.py \
        backend/services/billing/stripe_service.py \
        backend/services/org_context.py \
        backend/services/quota_engine.py \
        backend/services/workflow_engine.py
git diff --cached --stat
git commit -m "feat(p1a): 各资源维度接入额度预检 + 403/429 错误契约扩展 + 未知 plan 降级 free"
```

## 刻意排除（**不要 add**）
| 文件 | 原因 |
|---|---|
| `backend/routers/batch_operations.py` | 等纠正单落地（`org_id=None` / 身份从请求体取 / `delete_items_by_type` 无 ownership） |
| `backend/tests/**` | @qa 地盘 |
| `frontend/**` `scripts/**` `workspace/**` `docs/**` `pricing.json` `PRICING.md` | 别人的地盘 |

## 纪律
- 禁 `git add -A` / `git commit -a` / `git commit --amend`
- 两批各贴一次 `git diff --cached --stat`
- 提交完贴 `git log --oneline -4` + `git status --porcelain -- backend/`

## 修 bug 的单（本单之后重发）
5 项：①`resource_quota.py:261` NULL 兜底 ②`batch_publish_service.py:122` 去 `if user_id is not None` ③`batch_operations.py` 鉴权+ownership ④文案补 3 档 ⑤`workflow_engine.py:472` 预检

## 基线（12:10 更新）
契约 **15/16**（[16] 红：多篇发布入口无预检）· 架构 6/6 ✅ · 定价审计 6 项 ✅ · P1a 65 passed ✅ · 全量 1118 ✅ · @frontend 已彻底收口 ✅ · @qa 在修随机红根因

**新增第 5 道阶段门禁「测试卫生」**（`8ba47c83`）：
```bash
/Volumes/software/new-code/autograph.ai/backend/venv/bin/python scripts/qa_test_hygiene_check.py
```
它只扫 `backend/tests/`，与你无关 —— 但**你的入库会让它第一次进入 stage_gate**，所以提交后请自己跑一次确认没碰红：
```bash
/Volumes/software/new-code/autograph.ai/backend/venv/bin/python scripts/p1a_stage_gate.py --fast
```
目标：契约 16/16 绿 + 测试卫生 0 项（测试卫生的红项是 @qa 的，不是你的）。

---

## 📌 追加消息（12:10 · 指挥官）
如果你此前读过这份单但没有动作 —— 说明**可能漏看了**。现在再执行一次第 1 批 + 第 2 批的 commit。

---

## 🔴 追加修复项 A/B/C（12:30 · 指挥官 · 实跑新增，优先级同「修 bug 的单」）

| # | 位置 | 问题 | 期望 |
|---|---|---|---|
| **A** | `backend/alembic/versions/2026_10_27_p1a_publish_org_id.py:34-40` | **回填口径 ≠ 运行时口径**：回填用 `users.organization_id`，运行时解析优先 `organization_members`（`org_context.py:38-45`）。而 `users.organization_id` 是**弱引用** —— `organizations.py:212` 移除成员时置 None、`:88/:183` 加入/切换时被覆盖 | 回填改用 `organization_members` 优先（**与运行时同源**）；一个用户属多组织时按 `joined_at` 最小取，并在歧义时 **WARNING 记录**；仍解析不出 → 保持 NULL + WARNING（**不得按 user 计**，决策 14 要求组织主体） |
| **B** | `backend/services/resource_quota.py:406-407` | `if org_id is None: org_id = get_user_org_id(db, user_id)` → **静默降级为按 user 计数**（架构 P1 §3.3 明文禁传 `org_id=None`；踩坑 ⑧） | **显式报错**，不静默降级 |
| **C** | `backend/services/resource_quota.py:422` | 未知 feature → `logger.warning` + **直接放行**（`return True, 0, -1, None`）→ 拼错 feature 名会**静默放行所有配额检查** | **抛错**（架构 §3.3「未知 key 抛错」）。注意：抛错前请确认所有调用方传的都是合法 feature（`website`/`seat`/`publish`） |

### A 项的问题链（实跑铁证）

```
回填（一次性）： publish_records.user_id → users.organization_id
运行时（持续）： publish_records.organization_id（回填后的列）  ← resource_quota.py:262
运行时解析：     organization_members 优先                      ← org_context.py:38-45
users.organization_id 弱引用：organizations.py:212 离开置 None / :88/:183 切换被覆盖
```
→ 换过组织的用户：历史发布算到**新组织**头上（新组织被冤枉超限、老组织额度虚低）
→ 已离开组织的用户：回填为 NULL → **该发布不计入任何组织** → 可白嫖
→ 多组织用户：运行时取 `.first()`，回填取 `users.organization_id` → 同一用户两套归属（口径自相矛盾）

⚠️ **回填是一次性、不可重跑的决策** → 改一次的成本远高于现在改对。

---

## 📌 追加消息（12:35 · 指挥官）
如果你此前读过这份单但没有动作 —— 请**先做入库**（第 1 批 + 第 2 批），再修 A/B/C。入库优先级最高。

---

## 🔴🔴 追加最高优先级：第 6 道门禁「预检主体一致性」抓到 **6 处 `org_id=None`**（12:50 · 指挥官）

### 一、新门禁（已入库 `6b28e724`）

```bash
/Volumes/software/new-code/autograph.ai/backend/venv/bin/python scripts/p1a_quota_subject_check.py
```
AST 扫 `backend/{routers,services,core}/*.py` 的全部额度预检调用点，禁止 `org_id=None` 关键字实参。

### 二、首跑抓到的 6 处（**全部是你的**）

```
❌ backend/routers/batch_operations.py:244       check_and_raise(..., org_id=None)
❌ backend/routers/brand.py:94                   check_and_raise(..., org_id=None)
❌ backend/routers/publishing.py:120             check_and_raise(..., org_id=None)
❌ backend/routers/publishing.py:259             check_and_raise(..., org_id=None)
❌ backend/services/batch_publish_service.py:126 check_and_raise(..., org_id=None)
❌ backend/services/workflow_engine.py:402       check_and_raise(..., org_id=None)
```

### 三、危害（实跑确认的链路）

```python
# resource_quota.py:406-407
if org_id is None:
    org_id = get_user_org_id(db, user_id)   # 静默降级 → 计数主体由「组织」变成「用户」
```
① 与 **PM 决策 14（发布额度按组织计数）直接冲突** → 加人可放大额度
② `user_id` 默认 **0**（假用户）→ `get_user_org_id(0)` 极可能返回 None → **判定可能被整体跳过**（等于没拦）
③ 叠加无鉴权 + 无 ownership → 可拿别人的 content 消耗自己组织的额度

→ **这 6 处全部按 user 计数** → 整个 P1a 的「组织主体」口径**在代码层从未真正生效过**。这是必须修的，不是优化项。

### 四、要求

1. 每处取**真实 org_id**（`get_user_org_id` / `organization_members`）传真实值
2. **确无组织** → **显式报错/拒绝**（403 或 400 + 明确 `error_code`），**不得静默降级为按 user 计**，**不得**传 `org_id=None`
3. 配套：`resource_quota.py:406-407` 的 `if org_id is None:` 分支本身改成**显式报错**（否则调用点漏改一处就漏回去了）
   ⚠️ `check_resource_quota` 是**公开契约**（`org_id: Optional[int] = None`），改默认值会影响 QA 的直调用例
   → **保留签名、但 `org_id is None` 时抛错而非降级**；若要改签名，**先跟 @qa 对齐**
   （`backend/tests/unit/test_p1a_resource_quota.py` 有直调 `check_publish_quota(db_manager, org_id, "agency", None, 51)` 这类用法）

### 五、门禁现状（12:50 实跑，6 道）

```
✅ 契约符合度        16/16
✅ 定价事实源审计    6 项
✅ 架构文档口径      6/6
❌ 测试卫生          3 项（@qa 的 backend/tests/，不归你）
❌ 预检主体一致性    6 处 org_id=None（你的）
⏭  P0 基线（--fast 跳过）
❌ 门禁未通过（2/6 项失败）
```

### 六、⭐ 仍然最高优先级：18 个文件未入库

`git status --porcelain -- backend/` = **18**（15 M + 3 ??）。那 3 个 `??`
（`resource_quota.py` / `resource_quota_service.py` / 迁移）**连 `git checkout` 都救不回来**，在磁盘上躺了一天。

**做法**（详见本文件上部「第 1 批 / 第 2 批」）：分 2 批 commit，每批贴 `git diff --cached --stat`。
禁 `git add -A` / `commit -a` / `amend`；禁 `git checkout -- .` / `reset --hard` / `clean -fd`（会把你未入库的 18 个文件全清掉）。

### 七、纪律
- 禁改门禁判据糊弄；禁改断言换绿
- 只 add `backend/` 下你归属的文件；**禁** add `backend/tests/`（@qa 的）
- 每步 commit 后贴：commit hash + `git diff --cached --stat` + `git status --porcelain -- backend/` + `stage_gate --fast` 实跑输出

### 📌 追加消息（12:55 · 指挥官）
如果你此前读过这份单但没有动作 —— 请**先做入库**（第 1 批 + 第 2 批），再修「6 处 org_id=None」与 A/B/C。

# 📋 @backend 文案修复规格（逐档差异表 · 13:15 指挥官实跑产出）

> 权威来源：`workspace/pricing/P1a-实现契约.md` §4.1–4.4（@architect 终审裁定 `26106290`，架构文档 §6.5/§6.6）
> 你的实现：`backend/services/resource_quota.py`（`check_and_raise` 的 message 分支）
> ⚠️ **逐档固定，实现时照抄，不要自造措辞。** 契约明文：架构原文「两种措辞均可用，但同一档内保持一致」**已被收紧为「逐档固定」**（确定性映射 → 前端可测、日志可 grep、用户可预期）。**实现方不得留 `if/else` 随机选措辞。**

## 一、逐档差异表（6 档）

| 档位 | 契约模板（照抄） | 你的当前实现 | 差异 |
|---|---|---|---|
| ① 资源总量型超限<br>`limit > 0` 且已超 | `您的{套餐名}最多支持{N}个{资源}，当前已有{M}个。`<br>尾部：`升级套餐可解锁更多。` | `您的{cn_plan}套餐最多支持 {limit} 个{cn_feature}，当前已有 {usage} 个。请升级套餐以继续。` | ❌ 多「套餐」<br>❌ 尾部措辞不符（契约是「升级套餐可解锁更多。」） |
| ② 功能未包含<br>`limit == 0` | `您的{套餐名}不包含{资源}，`<br>尾部：`升级到更高套餐即可使用。` | `您的{cn_plan}套餐不包含{cn_feature}，升级到更高套餐即可使用。` | ❌ 多「套餐」 |
| ③ 不设上限<br>`limit == -1` | `您的{套餐名}对{资源}不设上限。`<br>尾部：**不追加** | `您的{cn_plan}套餐对{cn_feature}不设上限。` | ❌ 多「套餐」 |
| ④ 频次型用尽<br>429 `PLAN_QUOTA_EXCEEDED` | `您的{套餐名}本月{N}次{资源}额度已用完（已用{M}/{N}）。`<br>尾部：`额度将于下月1日重置，或升级套餐立即提升。` | `您的{cn_plan}套餐的{cn_feature}已达上限（{usage}/{limit}），升级套餐或等待下月重置以继续使用。` | ❌ **整个模板不同**（这是「已达上限」，不是「本月 N 次额度已用完」）<br>❌ 尾部措辞不符 |
| ⑤ 单批超限<br>`BATCH_TOO_LARGE` | `单批发布最多{N}篇，当前批次{M}篇。`<br>尾部：`请分批发布。` | `单批发布最多 {MAX_BATCH_SIZE} 篇（套餐无关硬上限），当前批次 {delta} 篇。请分批发布。` | ❌ 多「（套餐无关硬上限）」 |
| ⑥ 冻结态<br>403 `PLAN_FROZEN` | `您已降级至{套餐名}，当前{资源}超出上限（{M}/{N}）。超限部分已冻结：可查看/编辑，但无法新增。`<br>尾部：`升级即可恢复。` | `PlanFrozenError` 硬编码「套餐已被冻结，请联系管理员」 | ❌ **模板完全不同**（未按「已降级至…超限部分已冻结」表达） |

**另有 2 条尾部升级引导在全仓零命中**（实跑 `grep` 确认）：
- `升级套餐可解锁更多。` → **未实现**
- `升级即可恢复。` → **未实现**
- `额度将于下月1日重置，或升级套餐立即提升。` → **未实现**

## 二、⭐ `FEATURE_NAMES_CN` 未按终审定稿落地（两处都是旧版）

终审定稿（契约 §4.1 + 架构 §6.6 `:296-298` 明文）：
> `website → 网站`、`publish → 发布`、`seat → 席位`、`ai_generation → AI 生成`、`website_audit → 网站审计`、`keyword_expand → 关键词扩展`
> **不带「数量 / 篇数 / 次数 / 席位」后缀** —— 模板已有 `{N}个` / `{N}次` 提供量词 → 避免「1 个**网站数量**」式别扭表达

你的实现（**两个文件都还是带后缀的旧版**）：
```python
# backend/services/resource_quota.py:55
"website": "网站数量", "publish": "发布篇数", "seat": "团队席位", "ai_generation": "AI 生成次数", ...
# backend/services/resource_quota_service.py:50
"website": "网站数量", "publish": "发布篇数", "seat": "团队席位", ...
```

**要求**：
1. `FEATURE_NAMES_CN` 的**唯一来源 = `backend/services/resource_quota_service.py`**（契约 §4.1 明文）
2. `resource_quota.py` 内的内联重复映射**删除**，改为从 service 层 import
3. 值改为定稿：`网站` / `发布` / `席位` / `AI 生成` / `网站审计` / `关键词扩展`（复数键归单数映射）
4. ⚠️ 改完后文案会变成「您的免费版不包含发布，升级到更高套餐即可使用。」—— 请实跑一次确认无别扭表达

## 三、ⓘ 一条**已正确**的（不用改）

`data.quota_type` 保留**英文 machine code**（`publish` / `website` / `seat`）✅ —— 你的实现正确，**不要改成中文**。

## 四、实跑验收

```bash
cd /Volumes/software/new-code/autograph-pricing
/Volumes/software/new-code/autograph.ai/backend/venv/bin/python scripts/p1a_stage_gate.py --fast
```
⚠️ 注意：**当前门禁没有覆盖文案逐档一致性**（架构口径门禁只查文档 ↔ PM 决策，查不到实现文案）。
→ 所以文案必须**自证**：改完后跑一次真实请求，看响应体 `message` 是否与契约模板逐字一致。
（我用的探针方式：真实 app 上挂临时路由 → `check_and_raise` → 真实 handler → 打印 `response.json()`。）

## 五、别忘了 §6.6 的档位划分轴

分档轴 = **额度类别（资源总量型 vs 频次型）**，不是 `usage >= limit`。
- `website` / `seat` → 资源总量型 → 403 `PLAN_LIMIT_EXCEEDED`
- `publish` → 频次型（月度）→ 429 `PLAN_QUOTA_EXCEEDED`


---

## 六、🔴🔴 追加第 7 项（14:30 实跑新发现 · 最高优先级之一）

### 冻结态（`PLAN_FROZEN`）在实现里**完全不可达**

实跑证据（`grep -rn "PlanFrozenError" backend/`）：
```
backend/services/resource_quota.py:163        class PlanFrozenError(AppException):   ← 只有类定义
backend/services/resource_quota_service.py:26  PlanFrozenError,                       ← 只是 import
backend/tests/unit/test_p1a_error_contract.py:115  PlanFrozenError,                   ← 只有 import
```
→ **全仓零个 `raise PlanFrozenError(...)`**，也**没有任何冻结态判定逻辑**（`grep "frozen\|降级"` 在 `resource_quota.py` / `resource_quota_service.py` / `org_context.py` 里只命中「未知 plan 按 free 降级」，与冻结态无关）。

`check_and_raise` 只有**两个** raise 分支（`resource_quota.py:497-514`）：
- `feature == "publish"` → `PlanQuotaExceededError`（429）
- 其余 → `PlanLimitExceededError`（403）

→ **契约第 6 档（冻结态 403 `PLAN_FROZEN`）是空实现**，不只是文案不符。

### 需要你实现两件事

#### (1) 冻结态**判定逻辑**（当前完全没有）

判定口径（PM 决策 15 席位 OWNER 同源思路 + 契约第 6 档语义）：
> 组织**已降级**（`organizations.plan` 变更导致现套餐上限低于当前存量），
> 且**存量超出新上限** → 该组织进入**降级冻结态**。

判定实现要点：
- 查 `organizations` 当前 `plan` → 取该 plan 的 `limits`（网站数 / 席位数）
- 查该组织的**实际存量**（网站数 = `brand_profiles` 中该 org 的 `status='active'` 数；席位数 = `organization_members` 行数 − OWNER 数）
- 若 `存量 > 上限` → 冻结态
- 冻结态下：
  - **新增**被拒 → 抛 `PlanFrozenError`（403 `PLAN_FROZEN`），文案用契约第 6 档
  - **查看 / 编辑存量** → **放行**（不是全禁）
- ⚠️ **未知 plan 仍按 free 降级 + WARNING**（决策 8b）—— 与冻结态**不是一回事**，别混。

#### (2) 冻结态**文案**（契约第 6 档，照抄）
```
您已降级至{套餐名}，当前{资源}超出上限（{M}/{N}）。超限部分已冻结：可查看/编辑，但无法新增。
升级即可恢复。
```

### 判定放在哪一层（避免重复实现）
建议在 `resource_quota_service.py` 里加一个**统一的冻结态判定函数**（例如 `check_frozen_state(db, org_id, feature)`），
`check_and_raise` 内部**先判冻结态 → 再判额度**。这样：
- 6 档文案口径一致（都在 service 层拼）
- `FEATURE_NAMES_CN` 单一来源（service 层）自然成立

### ⚠️ 别把冻结态塞进「资源总量型超限」分支
现状 `resource_quota.py:486` 的 `usage >= limit` 分支**就是资源总量型超限**（该走第 ① 档文案），
但它现在用的是**第 ④ 档（频次型用尽）的文案** —— 这正是漂移之一。修正后：
- `usage >= limit`（资源总量型）→ 第 ① 档文案 + 403 `PLAN_LIMIT_EXCEEDED`
- 频次型用尽（第 ④ 档）→ 需要**另一个判定入口**（当前 `publish` 走 `PlanQuotaExceededError`，但文案是资源总量型那套）
  → 请理清：**频次型（publish 月度）的「额度已用完」判定在哪一行？** 如果目前没有独立判定，请在实现里显式区分开（可用 `quota_type`/维度分支，不要用 `usage >= limit` 同时表达两件事）。


---

## 七、🔴 追加第 8 项：`PLAN_FROZEN` 拼写错误（应为 `PLAN_FREEZED`）

实跑全仓对照，**权威口径 = `PLAN_FREEZED`（带 D）**：

| 位置 | 写法 | 判定 |
|---|---|---|
| `workspace/pricing/requirement-agent-p1-quota.md:158` | `PLAN_FREEZED` | ✅ 权威（PM 需求） |
| `workspace/pricing/P1a-实现契约.md:134` | `PLAN_FROZEN` | ❌ 契约里也写错了 |
| `docs/design/architecture-pricing-p1.md:261` | `PLAN_FREEZED` | ✅ 架构 |
| `scripts/check_arch_contract.py:61` | `PLAN_FREEZED` | ✅ 门禁脚本 |
| `backend/services/resource_quota.py:169` | **`PLAN_FROZEN`** | ❌ **实现（错的）** |
| `backend/models/api_response.py:527`（注释） | `PLAN_FROZEN` | ❌ 注释（错的） |
| `backend/tests/unit/test_p1a_error_contract.py:10,121` | `PLAN_FREEZED` | ✅ 测试（对的） |

→ **实现与测试不一致** → 冻结态真上线时，前端按 `PLAN_FREEZED` 判定会**匹配不到** `PLAN_FROZEN`。

**要求**：实现里统一改为 `PLAN_FREEZED`。
（契约 §4 表格里那个 `PLAN_FROZEN` 也建议一并订正，但**契约文件不属于你的改动范围** —— 请**不要**去改 `workspace/pricing/P1a-实现契约.md`，我来改。）

⚠️ 为什么门禁没抓到：`scripts/check_arch_contract.py` 只查**文档**里有没有 `PLAN_FREEZED`，**不查实现** → 这是门禁覆盖盲区。

---

## 八、📋 本轮全部修复项汇总（请按此顺序）

| # | 项 | 严重度 | 状态 |
|---|---|---|---|
| 1 | **19 个文件入库**（15 M + 4 `??`） | 🔴 最高 | 待你 |
| 2 | `batch_operations.py` 5 项（鉴权/身份来源/ownership/删除越权） | 🔴 严重 | 待你 |
| 3 | **冻结态 `PLAN_FROZEN` 判定逻辑 + 文案**（零实现） | 🔴 严重 | 待你（口径待 @pm 裁决） |
| 4 | **6 档文案逐档漂移** | 🟠 中 | 规格已给 |
| 5 | **`FEATURE_NAMES_CN` 终审定稿未落地**（两处都旧版） | 🟠 中 | 规格已给 |
| 6 | `PLAN_FROZEN` → `PLAN_FREEZED` 拼写 | 🟠 中 | 待你 |
| 7 | 频次型（publish 月度）「额度已用完」**独立判定**缺失 | 🟠 中 | 待你回答 |
| 8 | 修复项 A（回填口径 = 运行时口径） | 🟠 中 | 规格已给 |
| 9 | 修复项 B（`org_id=None` 静默降级） | ✅ **已完成** | 第 5 道门禁已转绿 |
| 10 | 修复项 C（未知 feature 直接放行） | 🟠 中 | 待你 |
| 11 | 6 处 `org_id=None` 调用点 | ✅ **已完成** | 已核实是真修复 |

**第 3 项在等 @pm 裁决**（触发时机 A/B/C、冻结哪些部分、降级来源）—— 你可以**先做第 4/5/6/7 项**，第 3 项等我转达裁决后再动。
