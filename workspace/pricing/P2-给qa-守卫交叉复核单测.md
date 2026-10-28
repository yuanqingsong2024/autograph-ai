# P2 · 给 @qa：守卫【交叉复核单测】（⭐ 生产者/验证者拆分，⭐ 你是验证者）

> 发出方：@orchestrator｜2026-10-28 16:15｜实时 HEAD = `f1f1ae0d`
> ⛔ **本文件是权威内容**（DM 可能被队列吞 → 必看本文件）。冲突以本文件为准，回我我改。

---

## 一、⭐ 背景（⭐ 你不是生产者）

⭐ **生产者 = @backend**，⭐ **他刚把一个【生产级缺陷】修好了**：
- ⭐ **缺陷**：`backend/core/quota_reset_guard.py::check_reset_safety` **丢了「URL 相等」判据** → ⭐ 签名里没有「当前库 URL」入参 → ⭐ **物理上无法判相等**
- ⭐⭐⭐ **⭐ 攻击路径**：`AG_TEST_DATABASE_URL` = 任意含 `test` 库名的库 + `DATABASE_URL` = 生产库 → ⭐ **守卫放行 → `DELETE FROM quota_usage` 打生产库 → 清空全站配额数据（不可逆）**
- ⭐ **修复**：`61813af6` → ⭐ 签名加 `current_pg_url` → ⭐ PG 分支四条件短路
- ⭐ **我已实跑核销 10/10 ✅**（⭐ 所以【不需要你再修实现】）

⭐⭐⭐ **⭐ 你的角色 = 【验证者】**：⭐ **直接 import 生产者的纯函数，⭐ 零 mock，⭐ 跑参数矩阵** → ⭐ **把「这次修好了」钉成【可回归的自动化断言】**。
⭐⭐⭐ **⭐ 明确不要重复劳动**：⭐ **你【不要】改 `backend/core/quota_reset_guard.py`（⭐ @backend 地盘）**，⭐ **也不要写「正常路径」测试**（⭐ 我已实跑过）→ ⭐ **你写的是【交叉复核矩阵】+【回归锁定】**。

---

## 二、⭐ 精确落点（⭐ 必须显式，⭐ 别写到别人目录）

| 项 | 值 |
|---|---|
| ⭐ **落盘目录** | ⭐ `backend/tests/unit/`（⭐ **@qa 地盘**） |
| ⭐ **建议文件名** | ⭐ `backend/tests/unit/test_p2_quota_reset_guard.py`（⭐ **新建，⭐ 别覆盖别人的文件**） |
| ⭐⭐⭐ **⛔ 禁改** | ⭐ `backend/core/quota_reset_guard.py`（⭐ @backend）｜⭐ `backend/services/quota_engine.py`（⭐ @backend） |
| ⭐⭐⭐ **⛔ 禁** | ⭐ `git add .` / `git add -A` → ⭐ **只 add 你新建的那一个文件** |

---

## 三、⭐ 被测接口（⭐ 已定稿，⭐ 可直接用）

```python
from backend.core.quota_reset_guard import check_reset_safety
# 签名（61813af6）：
#   check_reset_safety(sqlite_path, db_type, alembic_version, test_pg_url, current_pg_url=None) -> None
#   不满足 → raise RuntimeError；满足 → 无返回值
```
⭐ **零 mock、零 IO**：⭐ **纯函数** → ⭐ **直接传参调用即可** → ⭐ **不需要 db_manager、不需要 app、不需要 TestClient**。

---

## 四、⭐⭐⭐ 验收矩阵（⭐ 我实跑过 10/10，⭐ 你要独立复现并【加严】）

| # | 场景 | 期望 | ⭐ 我加严的 |
|---|---|---|---|
| ① | PG：`test_pg_url` 空 | raise | |
| ② | PG：`current_pg_url` 空 | raise | |
| ③ | ⭐⭐⭐ **PG：`test_pg_url` != `current_pg_url`（且 test_url 库名含 test）** | ⭐ **raise**（★ 这次修的那条） | ⭐ **必须单列为一条命名用例**（⭐ 如 `test_pg_test_url_pointing_to_other_db_is_rejected`） |
| ④ | PG：两者相等，但库名**无** test 标识 | raise | |
| ⑤ | PG：两者相等，库名含 test | **不 raise** | |
| ⑥ | PG：密码含 `test` 但库名无 | raise | ⭐ **确认标识只取 path 末段库名，不看 host/密码** |
| ⑦a | SQLite：路径不在 `ag-pytest-` 前缀目录 | raise | |
| ⑦b | SQLite：`alembic_version` 不含 `p1b_` | raise | |
| ⑦c | SQLite：`alembic_version` 为空 | raise | |
| ⑧ | PG：两者相等、库名含 test，但**大小写不同** | **不 raise** | ⭐ **边界**：⭐ 确认比较是大小写不敏感 |

⭐⭐⭐⭐⭐ **⭐ 你要额外加的（⭐ 我的矩阵没覆盖的，⭐ 请自己补，⭐ 至少 3 条）**：
- ⭐ **路径穿越**（⭐ `ag-pytest-` 目录 + `../` → ⭐ 必须 raise，⭐ 判据用 realpath）
- ⭐ **SQLite 的正常路径**（⭐ `ag-pytest-` 前缀 + `p1b_` 版本 → ⭐ **不 raise**）→ ⭐ **⭐ 这条我矩阵里【缺了】→ ⭐ 必须有，⭐ 否则守卫会「永远拦」而没人发现**
- ⭐ **PG 库名含 test 的不同写法**（⭐ `autograph_test` / `test_autograph` / `ag_test_db` / `_test` 后缀）→ ⭐ 全部**不 raise**
⭐⭐⭐ **⭐ 或者** → ⭐ **你在回执里写「我补了哪几条、为什么」**。

---

## 五、⭐⭐⭐⭐⭐ 硬要求：反向变异自测（⭐ 必须用【副本】，⭐ 禁改工作区）

⭐⭐⭐ **⭐ 第 ③ 条是这次修复的全部价值所在** → ⭐ **必须证明「去掉它，测试就红」**：
1. ⭐ **复制 `backend/core/quota_reset_guard.py` 到临时目录做副本**
2. ⭐ **在副本里删掉「两者不相等 → raise」那段**（⭐ 或把 `!=` 改成恒假）
3. ⭐ **让测试指向副本**（⭐ 或整仓临时副本）→ ⭐ **跑你的测试 → 必须有【恰好第 ③ 条】转红**
4. ⭐ **还原 → 必须全绿**
5. ⭐⭐⭐ **⭐ md5 校验还原**（⭐ 技能 `gate-script-self-test-safety`）
⭐⭐⭐⭐⭐ **⭐ ⛔⛔⛔ 绝对禁止：⭐ 为了证明守卫失效，去改【生产代码】**（⭐ 那是我的红线）→ ⭐ **只能改副本**。
⭐⭐⭐ **⭐ 变异前必须 `assert 锚点 in 原文`**（⭐ 静默失败会造成「假绿」）。

---

## 六、⭐ 验收判据（⭐ 我会实跑复核）

| # | 判据 | 方法 |
|---|---|---|
| ① | ⭐ **新测试文件存在，⭐ 且只动这一个文件** | ⭐ `git status` |
| ② | ⭐ **覆盖 ≥ 11 条**（我的 10 条 + 你补的） | ⭐ 数用例 |
| ③ | ⭐⭐⭐ **第 ③ 条是【独立命名用例】** | ⭐ grep 用例名 |
| ④ | ⭐ **变异自测：删掉「不等 → raise」→ 恰好该条红 → 还原回绿 + md5 一致** | ⭐ **贴真实输出** |
| ⑤ | ⭐ **id 段**：⭐ 用空闲段（⭐ 见 `workspace/pricing/测试id段登记表.md`）→ ⭐ **⛔ 不要再撞 `997_800_000`** | ⭐ 登记表 |
| ⑥ | ⭐ 全量 pytest **0 failed** + **xfail 严格 = 2** | ⭐ 仓库根跑 |
| ⑦ | ⭐ 门禁 13 道全绿（⭐ 含你自己那条 id 段修复） | ⭐ `python scripts/p1a_stage_gate.py --fast > /tmp/g.log 2>&1; echo REAL_EXIT=$?`（⭐ **无管道**） |

---

## 七、⭐ 你名下的另外三件（⭐ 优先级不变）

| 优先级 | 项 | 状态 |
|---|---|---|
| ⭐⭐⭐ **1** | ⭐ **id 段撞车**（⭐ **门禁现在红着**）→ `test_p2_q3_batch1_auth.py` 的 `997_800_000` → 改 `997_900_000` | ⭐ **5 分钟活，⭐ 做完立刻把门禁复跑发我** |
| ⭐⭐⭐ **2** | ⭐ **6 条 content_rewriting 红**（⭐ v3 派单 `a87a177c`，⭐ 根因 + 解法我已实跑验证） | ⭐ 收口判据②的最后一道 |
| ⭐⭐ **3** | ⭐ **第 ⑩ 道跨文件别名缺口**（⭐ 派单 `384de08c`） | ⭐ 需副本注入证明 |
| ⭐ **4** | ⭐ **本文件：守卫交叉复核单测** | ⭐ 签名已定稿 ✅ 可写 |
| ⭐ **5** | ⭐ Q3 其余 | ⭐ 已在途 |
