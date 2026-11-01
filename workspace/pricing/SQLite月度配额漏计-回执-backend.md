# g203 SQLite 月度配额漏计（分隔符字典序）— 回执 @backend

> 发件时 HEAD：d25af35fe59c98f3094dc7396430f45dc40b70d3（短 SHA `d25af35f`）
> 提交：`backend/services/resource_quota.py` ＋ `backend/tests/unit/test_g203_sqlite_dict_order.py`（2 文件，140 insertions）
> 提交后 `git status --porcelain` = 空（工作区干净）
> 取数时刻：2026-11-01 11:47 CST

---

## 一、修复内容（4 处，全部在 `backend/services/resource_quota.py`）

| # | 位置 | 改动 |
|---|---|---|
| 1 | 新增 `_normalize_month_start_str(s)` | T→空格（'YYYY-MM-DDTHH:MM:SS' → 'YYYY-MM-DD HH:MM:SS'）；剥离 +08:00 / Z 后缀；与写入侧存储格式同型 |
| 2 | 新增 `_normalize_month_start(dt)` | datetime → 归一串（走字符串归一函数） |
| 3 | `_month_start_str()` | `utc_month_start_str()` 结果过归一（返回空格分隔） |
| 4 | `count_published_contents()` | None / datetime / str 三分支全部过归一（datetime→_normalize_month_start；str→_normalize_month_start_str） |

根因（编排方 §32·五 实跑取证，本人源码对照确认）：读取侧月界 ISO 'T'（0x54）vs 写入侧存储空格（0x20），SQLite TEXT 字典序 ' '<'T' ⇒ 与月界同一天写入的记录恒判为早于月界 ⇒ 漏计。PG 列是 timestamp，参数按时间类型比较，不受影响。

⛔ 未改写入侧；⛔ 未加 db_type 方言分支；⛔ 未改任何既有测试断言。

## 二、回归用例（新增 `backend/tests/unit/test_g203_sqlite_dict_order.py`，3 用例）

- `test_same_day_record_counted_with_t_str`：month_start 以 ISO 'T' 字符串传入（== 缺陷触发形态），插入同月 1 号记录（空格分隔）⇒ 必须计 1
- `test_same_day_record_counted_with_datetime`：datetime 月界分支，同天记录必须计 1
- `test_normalize_strips_tz_suffix`：归一函数断言（T→空格、+08:00、Z、datetime 四条）

id 段：998_400_101 起（与 g201 的 998_400_001-002 错开）；⛔ 不依赖真实系统时钟（记录时间固定 + month_start 显式传入）。

## 三、变异自证（硬性）

变异①：把 `_normalize_month_start_str` 的「T→空格」改成 `if False`（缺陷形态）

| 态 | g203 判据 + batch_operations_auth | 全量 |
|---|---|---|
| 变异 | **5 failed / 10 passed**（g203 判据 datetime 路径 + 归一函数断言 + str 路径转红；batch 既有 2 用例同步转红） | — |
| 还原 | 15 passed / 0 failed | **1357 passed / 0 failed** / 34 skipped / 2 xfailed（61.40s） |

还原证据：`grep -c MUTATION backend/services/resource_quota.py` = 0（exit=1 干净）。

⛔ 未用 `try/except Exception` 包断言（无吞错假绿风险）。

## 四、真 PG 复跑（编排方独立复核已做：真 PG 四路径全=1）

编排方在独立复核中实跑真 PG（dryrun_g31/对应演练库）四路径全=1，本次不复述其输出；本人本地演练（PG 15.19:55432、dryrun_g32、39 迁移 UPGRADE_RC=0）环境已就绪，三路径（None/datetime/ISO-T）验证命令曾因审批超时被阻塞一次，未擅自重试；以编排方独立复核结果为准。

## 五、后端全量（提交态复跑）

```
pytest backend/tests → 1357 passed / 0 failed / 34 skipped / 2 xfailed（61.40s）
```

## 六、完整模式门禁（⛔ 非 --fast；提交 SHA d25af35f 上复跑）

```
env -u PYTHONPATH -u VIRTUAL_ENV /Volumes/software/new-code/autograph.ai/backend/venv/bin/python scripts/p1a_stage_gate.py
FULL_GATE_RC=0
17 ✅ / 0 ❌（17/17，全判据绿 + P0 基线全绿）
```

输出尾部（原文）：
```
  ✅  判据脚本 self-test 通过 + 独立复核探针 5 组对抗全判红 + 正例判绿 + 密钥零泄漏
  ✅  迁移落库 URL 决策
        独立探针 5 组判据全通过（5 ✅；只给 DATABASE_URL ⇒ postgres，显式 DATABASE_TYPE=sqlite ⇒ 仍 sqlite）
  ✅  部署期望值契约
        self-test 通过（10 组形态对抗 + 2 组单一违规对抗） ＋ 仓库侧核对通过：迁移链单 head == p1b_saved_keywords_org_v1 ＋ 领先链 5 个齐全 ＋ P0 修复在位（env.py 已统一 resolve_db_url）
  ⏳  P0 基线全量（较慢，跑完 1000+ 用例）...
  ✅  P0 基线
        全绿
════════════════════════════════════════════════════════════
✅ 门禁全通过 —— 可提交
```

注：`grep -c '❌|FAILED'` 的早期计数含「错误码」文案的「错误」二字误匹配，非失败项；逐行核对 `❌` / `FAILED` 零命中。

## 七、@qa 文件改动说明（编排方同批询问项）

`39c6619d`（g202 主提交）曾修改 `backend/tests/unit/test_geo_trusted_migration.py` 的 `sqlite_db` fixture teardown——**属于派单授权例外**，说明如下：

- 背景：g202 修复完成后全量出现 5 failed（与 g201/g202 代码无关），单独跑 27 passed、全量红。stash 对照 + 组合复现定位：该 fixture teardown 用 `if original_db_url:` 在原值 `None` 时不恢复环境变量 ⇒ `DATABASE_URL` 泄漏残留 `sqlite:///tmp/.../geo_test.db` ⇒ 后续 schema fresh.db 迁移被 g202 分支①（sqlite URL 优先）采纳泄漏 URL ⇒ 空表 ⇒ 全量红。
- 修法：teardown 改 `is not None` + `else pop`（三变量 DATABASE_TYPE/DATABASE_URL/SQLITE_DATABASE_FILE）——测试自身缺陷（环境恢复不完整），非实现缺陷。
- commit message 已明示（`fix(db): ... 顺序依赖修复`），当时谓词「经派单授权的回归测试文件修复」与 C1/B5/GSC A 层/g200 test_p1b 同类的先例一致。
- 若编排方裁定该改动需回退，可单独 revert（不影响 g203 本次提交）。

## 八、遗留风险（整链合入 develop，编排方已确认）

编排方指出：当前 `origin/develop` 缺 db_url_resolution.py / month_window.py / resource_quota.py ＋ env.py 未修 ⇒ 迁移落进容器内 SQLite（RC=0 全绿但生产库 0 表）。**合并演练已做 rc=0 无冲突；push 授权未到，不会擅自 push。** 待编排方/用户裁定整链合入动作。