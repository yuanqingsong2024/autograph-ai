# 跨月边界配额漏计 · 派单给 @backend（g201）

> ⭐⭐ 权威共享文件；⭐⭐ DM（`dm_backend_g201.md`）只是本文件的指针。
> ⭐⭐ 编排方 2026-11-01 00:40 实跑取证。

# 派单 @backend：🔴 跨月边界配额漏计（⭐⭐ 生产级缺陷，⭐⭐ 2026-11-01 00:30 实跑取证）

## 目标
修掉一个**真实的生产级缺陷**：配额月度窗口在**跨月边界**（本地时间 00:00–08:00 ＝ UTC 前一日 16:00–24:00）会**漏计前一自然月最后一天的用量**，且 `quota_usage` 的月度 key 会在同一时刻**提前跨月**。

## 上下文文件
- ⭐⭐ 编排方第三十二节（⭐⭐ 完整取证链，⭐⭐ 含逐层排除表）：`workspace/pricing/P1b-权威口径速查表.md`
- 派单 g200（P0 迁移落库，⭐⭐ **与本单无关，⭐⭐ 独立**）：`workspace/pricing/部署迁移落库修复-补充要求-给backend.md`

## ⭐⭐ 一、现象（⭐⭐ 编排方实跑，非推测）

⭐⭐ **后端全量测试出现 5 个失败**：
```
FAILED backend/tests/unit/test_p1a_resource_quota.py::TestPublishQuota::test_publish_distinct_content_dedupe
FAILED backend/tests/unit/test_p1a_resource_quota.py::TestPublishQuota::test_publish_at_limit_rejects_next
FAILED backend/tests/unit/test_p1a_resource_quota.py::TestPublishQuota::test_publish_time_preferred_over_created_at
FAILED backend/tests/unit/test_p1a_batch_operations_auth.py::test_delete_own_record_releases_monthly_quota
FAILED backend/tests/unit/test_p1a_batch_operations_auth.py::test_delete_other_record_does_not_change_quota
```
⭐⭐ **干净 HEAD worktree（全量不含任何在途改动）同样复现这 5 个** ⇒ ⭐⭐ **与 g200 的改动无关，是既有缺陷。**

## ⭐⭐ 二、根因（⭐⭐ 已逐层排除，⭐⭐ 请勿重复排查）

| 排除项 | 实跑证据 |
|---|---|
| ⭐⭐ 不是 alembic 没建表 | conftest 的 alembic 跑完 **106 表**，`publish_records` 存在 |
| ⭐⭐ 不是 INSERT 失败 | `db_manager.execute_update` 返回 **1** |
| ⭐⭐ 不是「同 SQL 结果不同」 | 直连 SQL（传 `2026-10-01T00:00:00`）⇒ **c=1**；函数（`month_start=None`）⇒ **0** |

⭐⭐⭐⭐⭐ **真正的根因（实测）**：
```
_month_start_str() = '2026-11-01T00:00:00'    ← date.today() 本地日期（本地已是 11-01）
inserted publish_time = '2026-10-31T16:27:03'  ← datetime.utcnow()（UTC 仍是 10-31）
count_published_contents(None) = 0             ← 字符串比较 '2026-10-31T16:27:03' >= '2026-11-01T00:00:00' ⇒ False
```
⭐⭐ **写入侧用 UTC、读取侧用服务器本地时区，⭐⭐ 且两者用 ISO 字符串做字典序比较** ⇒ ⭐⭐ **跨月边界时前一月的记录被判为「不在窗口内」。**

⭐⭐ **涉及的两处（⭐⭐ 同源）**：
- `backend/services/resource_quota.py:297` `_month_start_str()` ⇒ 用 `date.today()`（本地时区）
- `backend/services/resource_quota.py:430` `count_published_contents()` ⇒ 用上面那个 `month_start`
- `backend/services/quota_engine.py:308` `_monthly_key()` ⇒ 同样用 `date.today()`（⭐⭐ 注释自称「同源」）

## ⭐⭐ 三、业务影响（⭐⭐ 这是为什么要现在修）

⭐⭐ **每月本地时间 00:00–08:00（＝UTC 前一日 16:00–24:00）这 8 小时内**：
- ⭐⭐ 前一自然月最后一天的发布用量**被漏计** ⇒ 用户可白嫖额度
- ⭐⭐ `quota_usage` 的月度 key **提前跨月** ⇒ 新月 key 已开、旧月记录查不到
- ⭐⭐ ⭐⭐ **这 8 小时窗口是每天都有概率被命中的**（⭐⭐ 每月的最后 8 小时），⭐⭐ **不是偶发**

## ⭐⭐ 四、修法边界（⭐⭐ 重要）

- ⭐⭐ **必须让写入与读取用同一时区基准**，⭐⭐ 全链路统一（⭐⭐ ① 全 UTC，或 ② 全本地时区且**写入侧也改本地**）
- ⭐⭐ ⭐⭐ **不能只改 `_month_start_str` 一处**：⭐⭐ `quota_engine._monthly_key` 是同源，⭐⭐ **不改它 ⇒ 新月 key 仍然提前跨月**
- ⭐⭐ ⭐⭐ **不要继续用 ISO 字符串做字典序比较**：⭐⭐ `>=` 对字符串只在**格式完全一致**时才等价于时间比较 ⇒ ⭐⭐ 建议**统一由同一个函数产出同格式的月界字符串**，⭐⭐ 或在 SQL 侧用时间函数比较
- ⭐⭐ ⛔ **禁止**：⭐⭐ 改测试断言去迁就实现（⭐⭐ 改 `assert current == 2`／加 `xfail`／`skip`／删用例）⭐⭐ ⇒ ⭐⭐ **测试是对的，实现是错的**
- ⭐⭐ ⛔ **禁止**：⭐⭐ 把 `_month_start_str` 改成 `datetime.utcnow()` 而**不同时改写入侧** ⇒ ⭐⭐ 那只是把错位换个方向

## ⭐⭐ 五、验收标准

- [ ] ⭐⭐ **修复后，后端全量 `pytest backend/tests` ⇒ 0 failed**（⭐⭐ 当前基线：**5 failed / 1344 passed / 34 skipped / 2 xfailed**）
- [ ] ⭐⭐ 那 5 个失败的用例**保持原断言不变**并转绿（⭐⭐ ⛔ 不得改断言／xfail／skip／删用例）
- [ ] ⭐⭐ **新增一条跨月边界回归用例**（⭐⭐ 建议落 `backend/tests/unit/`，⭐⭐ **⭐ id 段用 `998_400_000`**（空闲段，⭐⭐ 见 `workspace/pricing/测试id段登记表.md`））：
      - ⭐⭐ 构造「记录时间戳属于前一自然月最后一天」＋「读取时刻已是下一月 1 日凌晨」⇒ ⭐⭐ **计数必须仍归入前一自然月**
      - ⭐⭐ **不要依赖真实系统时钟**（⭐⭐ 真实时钟今天正好在窗口内，⭐⭐ 但明天就不在了 ⇒ 用例会自己变绿）⭐⭐ ⇒ ⭐⭐ **必须注入/打桩时间基准**
- [ ] ⭐⭐ **同样为 `quota_engine._monthly_key` 加边界用例**：⭐⭐ 月末最后一天产生的用量，⭐⭐ key 必须留在**原月**，⭐⭐ 不得提前跨月
- [ ] ⭐⭐ ⭐⭐ **变异自证（硬性）**：⭐⭐ 在回执里写出**变异前后数字** ——
      - 变异 ①：把读取侧改回「本地日期 + 写入侧 UTC」的错位形态 ⇒ ⭐⭐ 你新增的边界用例**必须转红**（写出 failed 数）
      - 变异 ②：只改 `_month_start_str` 而**不改** `quota_engine._monthly_key` ⇒ ⭐⭐ key 边界用例**必须转红**（写出 failed 数）
      - ⭐⭐ **变异后必须还原**（⭐⭐ 回执给出还原证据：`git diff` 为空 或 md5 一致）
- [ ] ⭐⭐ **时区基准的选择要写明理由**（⭐⭐ 全 UTC 还是全本地），⭐⭐ 并说明对**已落库历史数据**的兼容性（⭐⭐ 存量 `quota_usage` 的 `month` 字段是哪个口径生成的，⭐⭐ 换口径会不会让存量数据错月）
- [ ] ⭐⭐ 提交**只含你的文件**（⭐⭐ ⛔ 禁 `git add .`／`git commit -a`）；⭐⭐ 提交后 `git status --porcelain` **为空**（⭐⭐ 编排方已提交 `scripts/p1a_stage_gate.py` / `scripts/p1a_migration_target_probe.py` / 速查表，⭐⭐ **不要碰**）

## ⭐⭐ 六、⭐⭐ 编排方已就绪的配套（⭐⭐ 不用你做）

⭐⭐ **门禁会补一道【跨月边界判据】**（⭐⭐ 编排方自家文件 `scripts/p1a_stage_gate.py`）：
- ⭐⭐ 判据 = 编排方自建独立探针（⭐⭐ 不读你的 self_test ⇒ 自证假绿不可能）
- ⭐⭐ 判据内容：⭐⭐ 构造「月末最后一天 23:xx 的记录」在「下月 1 日 00:xx」读取时**必须仍计入原月**；⭐⭐ 且 `quota_usage` 月度 key **不得提前跨月**
- ⭐⭐ ⭐⭐ **接入时机 = 你的修复落地之后**（⭐⭐ 现在接会恒红 ⇒ fail-closed 在错误层级）
- ⭐⭐ ⭐⭐ **门禁鉴别力会用变异法证明**：⭐⭐ 把读取侧改回错位形态 ⇒ 门禁**必须转红并精确指出哪条判据失败**

⭐⭐ ⭐⭐ **顺带一个门禁缺口（⭐⭐ 编排方自己改，⭐⭐ 不用你做，⭐⭐ 但你知道背景）**：
⭐⭐ 门禁的 P0 基线用 `--ignore` 排除了 5 个 P1a 文件 ⇒ ⭐⭐ **这 5 个失败正是被排除掉才没被门禁看见** ⇒ ⭐⭐ 编排方会补独立边界判据覆盖该区域。

## ⭐⭐ 七、⛔ 全局仍然卡着的外部依赖（⭐⭐ 不用你做）

- ⛔ 部署分支名（候选已收敛到 `develop`）＋ 生产库 `alembic_version` 现值 ⇒ 待用户/Daniel
- ⛔ push 授权 ⇒ ⭐⭐ **本 P0 与本单都闭环前，禁止 merge/push 部署分支**
- ⛔ `backend/.env.production` 被 git 跟踪且含真实密钥键名（⭐⭐ 值未读取未外传）⇒ 待轮换

## 产出路径
- 回执：`workspace/pricing/跨月边界配额漏计-回执-backend.md`
- ⭐⭐ 落档口径统一到 `workspace/pricing/P1b-权威口径速查表.md`（⭐⭐ 编排方维护，⭐⭐ 你只需在回执里写清）

## 阻塞上报
- ⭐⭐ 若「全 UTC」与「全本地」二选一时**存量数据兼容性**存在无法自解的歧义 ⇒ 写阻塞说明到 `workspace/pricing/阻塞说明.md`，⭐⭐ 在看板标注 blocked，⭐⭐ **并给出两种口径各自的存量影响面**，⭐⭐ **不得硬猜硬做**
- ⭐⭐ 若你发现**还有第三处**地方用 `date.today()` / `utcnow()` 决定时间窗口 ⇒ ⭐⭐ 一并列出并说明影响，⭐⭐ （⭐⭐ 本单只要求修配额月度窗口这条链，⭐⭐ 但我要知道全貌）
- ⭐⭐ 回执落盘后请同步，⭐⭐ 编排方会以「独立实跑复核」验收，⭐⭐ **不接受仅凭回执自述**
