# g203 —— SQLite 形态下月度配额漏计（分隔符字典序）修复派单

> ⭐⭐ **签发方**：编排方（orchestrator）
> ⭐⭐ **签发时刻**：2026-11-01 02:15 CST（UTC 2026-10-31 18:15）
> ⭐⭐ **接收方**：@backend
> ⭐⭐ **权威口径表**：`workspace/pricing/P1b-权威口径速查表.md` → **§32·五**（第三节）
> ⭐⭐ **优先级**：P0（配额正确性）—— ⭐⭐ 生产 Railway 是 PG 暂不受影响，⭐⭐ 但 SQLite 是本项目支持的部署形态

---

## 一、目标

⭐⭐ 修复「读取侧月度窗口参数格式（ISO `T` 分隔）与写入侧存储格式（空格分隔）不一致，⭐⭐ 在 SQLite 的 TEXT 字典序比较下导致**同一天内写入的记录被判为早于月界 ⇒ 月度配额漏计**」的缺陷。

⭐⭐ **具体落点**：`backend/services/resource_quota.py`

---

## 二、根因（编排方已在 scratch 副本实跑取证，⭐⭐ 非推算）

⭐⭐ 写入侧存的是 `'YYYY-MM-DD HH:MM:SS'`（**空格** `0x20` 分隔，来自 `datetime('now')` / `CURRENT_TIMESTAMP`）；
⭐⭐ 读取侧月界是 `'YYYY-MM-DD HH:MM:SS'` vs `'YYYY-MM-DDTHH:MM:SS'`（**`T`** `0x54` 分隔）。

⭐⭐ **关键实验（编排方实跑）**：把测试种子时间从 `datetime('now')` 固定为 `'2026-11-01 01:00:00'`（**本月内**）⇒ **仍然失败**
⇒ ⭐⭐ **证伪「跨月边界」假设**；⭐⭐ 真因是「同一天内的字典序比较」。

⭐⭐ **字典序实测**：
| 存储值 | 月界值 | 比较 |
|---|---|---|
| `'2026-11-01 01:00:00'` | `'2026-11-01T00:00:00'` | ⭐⭐ ❌ **False**（`0x20 < 0x54`） |

⭐⭐ **方言差异**：
- ⭐⭐ PostgreSQL：列是 `timestamp without time zone` ⇒ 参数被当 timestamp 解析 ⇒ ✅ **正确**
- ⭐⭐ SQLite：列是 `TEXT` ⇒ **字符串字典序** ⇒ ⭐⭐ ❌ **漏计**

⭐⭐ **精确影响面**（⭐⭐ 请勿夸大）：**与月界同一天写入的记录** ⇒ 每月 1 号当天写入的记录漏计。
⭐⭐ **不是**「所有跨月记录漏计」（日期部分不同时字典序正确）。

---

## 三、⭐⭐ 修法（编排方已验证可行，⭐⭐ 请照此实现）

⭐⭐ **根因在读取侧 ⇒ 修读取侧参数格式，⭐⭐ 不动写入侧、⭐⭐ 不动数据库 schema。**

⭐⭐ **⭐⭐ 关键约束：修法必须与项目既有统一时间层对齐** —— `backend/core/sql_time.py` 的 `utc_ago()` 返回的就是 **`'YYYY-MM-DD HH:MM:SS'`（空格分隔）**，⭐⭐ 口径已存在，⭐⭐ 只是 `resource_quota` 没用。

⭐⭐ **具体改法（`backend/services/resource_quota.py`）**：

1. ⭐⭐ 新增 `_normalize_month_start_str(s: str) -> str`：把任意时间字符串归一成 `'YYYY-MM-DD HH:MM:SS'`
   - ⭐⭐ `s[10] == "T"` ⇒ 替换成空格
   - ⭐⭐ 剥离时区后缀（`+08:00` / `Z`），与 naive 存储口径一致
2. ⭐⭐ 新增 `_normalize_month_start(dt: datetime) -> str`：datetime ⇒ 归一串（走 1）
3. ⭐⭐ `_month_start_str()`：把 `utc_month_start_str()` 的结果**过归一函数**
4. ⭐⭐ `count_published_contents()`：`month_start` 的**三个分支**（`None` / `datetime` / `str`）**全部过归一函数**

⭐⭐⭐⭐⭐ **⭐⭐ 第 3 步与第 4 步必须【一起改】** —— 编排方实测「只改其中一处」⇒ **仍然 2 failed**。
⭐⭐⭐⭐⭐ **⭐⭐ 这就是「修一半比不修更糟」的现场。**

⭐⭐ **⛔ 禁止项**：
- ⭐⭐ ⛔ **禁止只改测试断言迁就实现**（⭐⭐ 缺陷在实现侧）
- ⭐⭐ ⛔ 禁止改写入侧格式（⭐⭐ PG 侧 `CURRENT_TIMESTAMP` 无法统一成 `T`，⭐⭐ 且存量数据已写）
- ⭐⭐ ⛔ 禁止引入方言分支（⭐⭐ `db_manager.db_type` 分支是**次优解**，⭐⭐ 编排方实测「统一参数格式」更简洁且 PG 侧同样安全）

---

## 四、⭐⭐ 编排方已完成的验证（⭐⭐ 可直接对照）

⭐⭐ **全部在 scratch 副本（`/Users/yuanqingsong/.hermes/profiles/orchestrator/cache/scratch/probe_fix3`）上完成，⭐⭐ 主仓未被改动：**

| 验证项 | 结果 |
|---|---|
| ⭐⭐ 5 个相关测试文件（batch_operations_auth / resource_quota / month_window_boundary / p1b_quota_usage / qa_r4_sql_portability） | ✅ **48 passed / 0 failed** |
| ⭐⭐ **⭐⭐ 后端全量**（`backend/tests/`） | ✅ **1354 passed / 34 skipped / 2 xfailed，RC=0**（⭐⭐ 主仓基线为 **2 failed**） |
| ⭐⭐ **⭐⭐ 变异鉴别力**（去掉 `.replace("T", " ")`） | ✅ **2 failed** ⇒ 判据有鉴别力 |
| ⭐⭐ **⭐⭐ 真 PG 15.19 三路径**（`None` / `datetime` / ISO `T` 字符串） | ✅ **各 = 1**（期望 1）⇒ **不破坏 PG** |

⭐⭐ **⭐⭐ 派单纪律提醒**：⭐⭐ `--fast` **不构成收口证据**（⭐⭐ 会跳过 P0 基线段）⇒ ⭐⭐ **回执必须附【完整模式】门禁结果**。

---

## 五、验收标准

- [ ] `backend/services/resource_quota.py` 按第三节 4 步实现（⭐⭐ 第 3、4 步必须一起改）
- [ ] ⭐⭐ `backend/tests/unit/test_p1a_batch_operations_auth.py` 两个用例转绿（⭐⭐ **不得改断言迁就实现**）
- [ ] ⭐⭐ 新增**针对本缺陷**的回归用例：⭐⭐ 断言「与月界同一天写入的记录必须被计入月度计数」⇒ ⭐⭐ **必须能证明对缺陷有鉴别力**（⭐⭐ 变异掉修复后必须转红，⭐⭐ 否则该用例是假绿）
- [ ] ⭐⭐ **后端全量** `pytest backend/tests/` ⇒ **0 failed**，RC=0（⭐⭐ 取数时刻需标注）
- [ ] ⭐⭐ **完整模式门禁**（⭐⭐ 非 `--fast`）⇒ ✅ 全绿，RC=0
- [ ] ⭐⭐ **真 PG 复跑**（编排方给的 PG 环境仍可用）：`DATABASE_TYPE=postgresql` ＋ `DATABASE_URL=postgresql://postgres@localhost:55432/dryrun_g32` ⇒ ⭐⭐ `count_published_contents(None / datetime / ISO-T 字符串)` **三者各 = 1**
- [ ] ⭐⭐ 回执写入 `workspace/pricing/SQLite月度配额漏计-回执-backend.md`，⭐⭐ 含上述每项的**实跑输出原文**（⭐⭐ 不得只写「已修复」）

---

## 六、产出路径

- ⭐⭐ 代码：`backend/services/resource_quota.py`
- ⭐⭐ 测试：`backend/tests/unit/`（⭐⭐ ⛔ 不得改 @qa 地盘文件，⭐⭐ 例如 `backend/tests/unit/test_geo_trusted_migration.py`）
- ⭐⭐ 回执：`workspace/pricing/SQLite月度配额漏计-回执-backend.md`

---

## 七、⭐⭐ 同批待办（⭐⭐ 与本单一起处理，⭐⭐ 勿遗漏）

### 7.1 g202-add1（⭐⭐ 上一单追加项，⭐⭐ 仍未回执）

⭐⭐ `backend/tests/unit/test_p1b_quota_usage.py` 的 2 个既有用例：
- ⭐⭐ `_current_month()` 用**本地** `date.today()` 算期望值 ⇒ ⭐⭐ **须改为与实现同基准（UTC）**
- ⭐⭐ 补**跨月回归用例**，⭐⭐ **不依赖真实系统时钟**（⭐⭐ `now` 可注入 ⇒ ⭐⭐ 真实时钟今天在窗口内、明天就不在 ⇒ ⭐⭐ 用例会自己变绿）

### 7.2 ⭐⭐ 越界事项（⭐⭐ 需你说明，⭐⭐ 不是必须改代码）

⭐⭐ 你的提交 `39c6619d` 修改了 @qa 地盘文件 `backend/tests/unit/test_geo_trusted_migration.py`，
⭐⭐ **编排方未授权改 @qa 文件** ⇒ ⭐⭐ 请说明改动理由；⭐⭐ 若无必要请回退该文件改动（⭐⭐ 编排方会另行裁定）。

---

## 八、阻塞上报

⭐⭐ 遇到信息不足／依赖未就绪时：
1. ⭐⭐ **停止猜测**，⭐⭐ 不要硬做
2. ⭐⭐ 把阻塞说明写到 `workspace/pricing/SQLite月度配额漏计-阻塞说明.md`
3. ⭐⭐ 在看板状态标注 `blocked`
4. ⭐⭐ ⛔ **不要伪造回执**（⭐⭐ 编排方会逐字节实跑复核，⭐⭐ 声称与实跑不符会被退回）
