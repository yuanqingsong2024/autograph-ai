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
