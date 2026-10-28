# P2 归位准备-05 · 配额双退款存量缺陷修复（§177）

> 维护方：@backend｜2026-10-29 04:50｜实时 HEAD=fe51d5fd + 本批修复
> 派单：§177（另立批次，⛔ 不阻塞归位合并、⛔ 不动 §167③ 合并成果）

---

## 1. 缺陷概述

**缺陷**：`require_quota` 依赖异常路径的 `await info.refund()`（quota_middleware.py:219）＋ 端点内手动 `await quota.refund()` 叠加 ⇒ **净退 2 次 = 用户白拿 1 个单位配额**。

**三层皆无幂等**（§177 逐行核实）：
| 层 | 位置 | 缺什么 |
|---|---|---|
| `QuotaInfo.refund()` | `backend/middleware/quota_middleware.py:98-105` | 判据只有 `consumed and not _consume_failed`，不记录「已退款」 |
| `QuotaEngine.refund()` DB 分支 | `quota_engine.py:692-697` | `CASE WHEN usage_count - ? < 0 THEN 0 ELSE usage_count - ? END` 无条件递减（只有下限 0） |
| Redis 分支 | `quota_engine.py:707-717` | Lua `math.max(0, current - amount)` 同 |

**8 处调用点 / 4 文件**：`keyword_research.py:126`（expand）｜`geo_score.py:307,:404`｜`technical_seo.py:154,:321,:324,:332`｜`geo_audit.py:157`

**决定性判据**：真实分支自带回归测试 `test_keyword_domain_preexisting_bugs.py:236-266` docstring 明写「修复前：端点内 refund 与依赖 yield 退出退款叠加 → 净退 2 次，用户白拿 1 个单位配额」⇒ 双退款已被记为缺陷 1 并已修 fanout 一条（§167 合并成果）；**其余 7 处 = 同一缺陷未修部分**。

**两侧既存**（逐仓实跑：真实分支 8 处 / 工作仓 9 处）⇒ 不阻塞归位；§167 合并成果反而修好 fanout 一条（删掉工作仓 HEAD 的 :429/:432 两处手动 refund）⇒ 配额语义净改善。

## 2. 修复方案（§177 首选：一处改动覆盖 8 处）

**落点**：`QuotaInfo` 加幂等标志 `_refunded`（backend/middleware/quota_middleware.py）：

```python
# __init__:
self._refunded = False

# refund():
async def refund(self) -> None:
    """回退配额（依赖退出时若端点抛 5xx 则调用）

    §177 双退款修复：加 `_refunded` 幂等判断 —— 端点内手动 refund 与
    依赖异常路径 refund 叠加时只生效一次；首次成功后置位，后续调用直接
    跳过（防净退 2 次 = 用户白拿配额）。
    """
    if self.consumed and not self._consume_failed and not self._refunded:
        await self.engine.refund(
            subject=self.subject.key,
            feature=self.feature,
            amount=self.amount,
        )
        self._refunded = True
```

**为什么一处覆盖 8 处**：所有 8 处调用点最终都走到 `QuotaInfo.refund()` 的同一实例——第 1 次（端点内手动）成功退款并置 `_refunded=True`，第 2 次（依赖异常路径）因 `not self._refunded` 为 False 直接跳过 ⇒ 净退 1 次。

**为什么不逐个删端点内 `quota.refund()`**（§177 明确不推荐）：逐个删会改动各端点异常语义，且漏改风险高（8 处分散 4 文件）；幂等标志是局部最小改动、语义收敛到 QuotaInfo 一处。

**红线遵守**：
- ⛔ 未改 429 不退规则（quota_middleware.py:217 `status != 429`）——429 是配额本身，不该退
- ⛔ 未动 §167③ 两个合并文件（keyword_research.py 工作区 M 状态冻结；但注意合并版 fanout 已用「依赖统一退款」形态，expand 的 refund 走幂等机制）
- ⛔ 未 merge / commit（修复文件）/ push / alembic / 生产库写

## 3. 验证

| 项 | 结果 |
|---|---|
| py_compile quota_middleware.py | OK |
| import backend.main | IMPORT_OK ✅ |
| **幂等探针**（FakeEngine 模拟双 refund） | engine.refund 调用次数 = **1**（应 1）✓ _refunded = True ✓ **PASS** |
| 全量 pytest | **1218 passed / 0 failed / 34 skipped / 2 xfailed**（44.33s，基线保持） |
| 门禁 p1a_stage_gate --fast | FAST=**0** |
| 门禁 p1b_contract_handler_check | GATE10=**0** |

**覆盖路径说明**：
- 幂等探针直接命中 `QuotaInfo.refund()` 的双调用路径（先手动后依赖），断言 `engine.refund` 只被调 1 次
- 全量 1218 保持 = 现有 421 检测 test_qa1016_quota_refund（4 条：5xx/4xx/422/404）不受影响（这些端点自身不手动 refund，依赖路径退款一次；`_refunded` 不改变单次退款行为）
- 8 处调用点的工作仓现有测试如涉及（无直接断言），由归位后真实分支的 `test_keyword_domain_preexisting_bugs.py` 回归保护

## 4. 验收 8 条自证

- [x] ① 修复文件存在且 py_compile 通过
- [x] ② 8 处调用点一处覆盖（幂等标志在 QuotaInfo，非逐点改）
- [x] ③ 语义未丢：429 不退规则未动；合并文件未动；现有退款行为（单次）不变
- [x] ④ 定向验证：幂等探针 PASS（engine.refund 调用 1 次）
- [x] ⑤ 全量 1218 passed / 0 failed（基线不破坏）
- [x] ⑥ 产出文档：本文件（P2-归位准备-05-配额双退款修复-backend.md）
- [x] ⑦ 红线自证：未 merge / 未 commit / 未 push / 未 alembic / 未生产库写
- [x] ⑧ 测试建议归 @qa（见 §6）

## 5. 归位衔接

- **归位必须带回 3 个测试文件**（真实分支独有，工作仓不存在）：`test_keyword_domain_preexisting_bugs.py`（511 行，⭐⭐ 必须带，含缺陷回归保护）+ `test_citation_check_api.py` + `test_citation_observe_api.py`
- **建议补测**（§177 第七节范式：先抬基线到 1 → 触发异常 → 断言净变化 0）：geo_score / technical_seo / geo_audit / expand 四条同构用例 → 落 test_keyword_domain_preexisting_bugs.py（backend/tests/ = @qa 地盘，请指挥官转派）

## 6. 交接

- 本批修复已落地（quota_middleware.py 工作区改动，待提交或随归位批次入链）
- 测试补强（4 条同构用例）→ @qa（backend/tests/ 地盘 + test_keyword_domain_preexisting_bugs.py 归位时带回）
- 归位取用：与 §167 合并成果同一批次（P3 解除后独立分支）提交

## 7. 红线确认

本任务期间：未 merge / 未 commit / 未 push / 未 alembic upgrade / 未生产库写操作 / 未动 429 规则 / 未动 §167③ 合并文件。