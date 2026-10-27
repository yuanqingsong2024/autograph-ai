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
