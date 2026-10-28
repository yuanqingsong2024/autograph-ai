# §136 · PM 回执核销 + reset_at 门禁断言派工（2026-10-29 00:55）

> 维护方：@orchestrator｜对象：@pm 的 `d05354d3` 回执（**实为 08:12 旧快照**）
> ✅ **【已核销 · 2026-10-29 00:27】** ⭐ @pm 已提交 `3feeebc9`，⭐ **本文件的三项结论全部被采纳**：⭐ ① reset_at 甲方案「已落地、无需再派工」（⭐ 含「透传非硬编码」订正）⭐ ② 门禁「非空且可解析 ISO」断言「现在就可以加」⭐ ③ **⛔「随 [1] 修复一起做、修 [1] 前别加」** —— ⭐ 与编排方派给 @qa 的口径**完全一致**，⭐ 无重复派工。⭐ 另：⭐ PM 已按 §136.2 建议**去掉 AC-46 的时间戳表述**、⭐ 改以 `git log -S` 为准并补全历史链。
> ⭐ **本文件剩余唯一未完事项：⭐ 等 @qa 落地 [1] 降级 + reset_at 断言（指令见 §134 / §136.5 / §137）。**
> ⭐ **一句话：⭐ PM 那条回执的三项修订【全部已在文档生效、⭐ 不需重做】；⭐ 它唯一的问题是一处【过时表述】（AC-46）；⭐ 而它提的 reset_at 甲方案【其实早已落地】——⭐ 实跑 5 档全非空，⭐ 现在就能加门禁断言。**

---

## 136.0 ⭐⭐⭐⭐⭐ 那条回执是**旧快照**（先说清，免得误判它）

⭐ **@pm 报「实时 HEAD=d05354d3」，⭐ 那个 `d05354d3` 的提交时间是 2026-10-28 08:12:54 —— ⭐ 当时确实是实时 HEAD，⭐ 但距今已 16 小时。**
⭐ **当前 HEAD = `d621bbb5`（§135 编排方更正）。**
⭐⭐⭐ **⭐ 所以它的内容不是编造，⭐ 是【没消费到后续进展】。⭐ 但它引用的具体状态判断需要逐条核实。**

---

## 136.1 ⭐⭐⭐⭐⭐ 三项修订 —— **全部已在文档生效，不需重做**

| @pm 的修订 | ⭐ 编排方实跑复核 | 裁决 |
|---|---|---|
| ⭐ ① 旧规格作废声明（§14.0） | ⭐ `P2-需求文档.md:44` **已含**「`register_contract_handlers(app)` 当前已存在且在链」+ 完整历史链 | ✅ **生效** |
| ⭐ ② `reset_at` 裁定 = 甲 | ⭐ `:42` **已含**完整裁定说明 | ✅ **生效**（⭐ 且甲方案**已落地**，⭐ 见 136.3） |
| ⭐ ③ `contact_sales` 仅 403 档 | ⭐ `:43` **已含**（enterprise 专属 + 429 频次型与套餐无关） | ✅ **生效** |
| ⭐ ④ AC-46 回退标注 | ⭐ `:44` **已含**历史链 | ⚠️ **标注有误，⭐ 见 136.2** |

⭐⭐⭐ **⇒ 净结论：⭐ 本次回执【没有产生新施工需求】。**

---

## 136.2 ⭐⭐⭐⭐⭐ AC-46 标注订正：「当前代码不存在」是 07:44~08:16 窗口的过时状态

⭐ **@pm 原话**：「`register_contract_handlers(app)` 已被 revert（38b6b2e3，main.py import+调用已清）→ **当前代码不存在**；AC-46 需重新落地（归属 @backend）」

⭐⭐⭐ **实跑当前 HEAD（`d621bbb5`）**：
```
$ grep -n 'register_contract_handlers' backend/main.py
747:from backend.core.contract_handlers import register_contract_handlers
748:register_contract_handlers(app)

$ ls -la backend/core/contract_handlers.py
-rw-r--r--  1 yuanqingsong  staff  5083 backend/core/contract_handlers.py

$ grep -n 'exception_handler(AppException)' backend/core/contract_handlers.py
81:    @app.exception_handler(AppException)
```

⭐⭐⭐ **完整因果链**：
> ⭐ `2517f505`（AC-46 首次落地）→ `38b6b2e3`（**07:44** revert，⭐ 确实删了 main.py 调用 + 删了 contract_handlers.py）→ **`3ef5de8e`（08:16）已恢复**（⭐ 重建文件 + 恢复 main.py 调用）→ `dfaca527`（补引导注释：⭐ 禁止测试自建 app，⭐ 防假绿路径）

⭐⭐⭐⭐⭐ **⭐ 关键观察：⭐ @pm 自己的文档正文 `:44` 就写对了**（「⭐ **当前已存在且在链** —— `3ef5de8e` + `main.py:725-726` 已 import+调用」），⭐ **只有回执文字用了 08:12 之前的旧状态。**
⭐⭐⭐⭐⭐ **⭐ 这恰好是 @pm 自己承诺要修的那一类问题** —— 它写的「⭐ **接受本轮最重要的反馈：回执文字必须与文档正文一致**」⭐ **完全正确，⭐ 而这次就是它自己的实例。**

⭐⭐⭐ **⭐ 通用纪律（⭐ 已提请 @pm 采纳）**：⭐ **回执里凡引用「当前状态」，⭐ 附上 HEAD 短 hash** —— ⭐ 这样编排方一眼就能判断是不是旧快照，⭐ 不必逐条重查。

⭐ **建议修改**：`P2-需求文档.md:44` 的「⚠️ AC-46 实现状态（2026-10-28 指挥官实跑最新）」→ ⭐ **去掉时间戳**（⭐ 它会再次过期），⭐ 改成「⭐ 实现状态以 `git log -S 'register_contract_handlers(app)' -- backend/main.py` 为准，⭐ 当前形态 = `3ef5de8e` 恢复版」。

---

## 136.3 ⭐⭐⭐⭐⭐ ⭐⭐⭐ `reset_at` 甲方案**早已落地**（@pm 误读了默认值，⭐ 不需再派工）

⭐ **@pm 原话**：「当前 api_response.py:566 / main.py:696 硬编码 `""` 是假字段，⭐ quota_engine 已有 `_get_reset_date().isoformat()`（9 处）可复用 → P2 打通 quota_engine → resource_quota → handler 传递链，⭐ 填真实重置时间」

⭐⭐⭐ **⭐ 实跑代码 —— 传导链【已经通了】**：
```
backend/services/resource_quota.py:108   "reset_at": _next_month_first(),     ← 真实值（已填）
backend/services/quota_engine.py:468,493,525,558,569
        "reset_at": self._get_reset_date().isoformat(),                      ← 真实 ISO（9 处）
backend/models/api_response.py:566
        "reset_at": _details.get("reset_at", ""),                            ← 透传 + 默认值
backend/main.py:715
        "reset_at": details.get("reset_at", ""),                             ← 同上
```
⭐⭐⭐⭐⭐ **⭐ 误读点：⭐ `_details.get("reset_at", "")` 是【带默认值的透传】——⭐ 上游给了就用上游的，⭐ 上游没给才回落 `""`。⭐ @pm 把它读成了硬编码。**

⭐⭐⭐ **⭐ 决定性实跑（打生产 app，⭐ 门禁同款路由注入，⭐ 5 档全测）**：
```
limit     status=403 reset_at='2026-11-01'  ISO_OK  data_keys=8
frozen    status=403 reset_at='2026-11-01'  ISO_OK  data_keys=8
noorg     status=403 reset_at='2026-11-01'  ISO_OK  data_keys=8
identity  status=401 reset_at='2026-11-01'  ISO_OK  data_keys=8
quota     status=429 reset_at='2026-11-01'  ISO_OK  data_keys=7
```
⭐⭐⭐⭐⭐ **⇒ 「甲方案（打通 quota_engine → resource_quota → handler 传递链填真实 ISO）」【已经完成】，⭐ 5 档全部非空且可解析。⭐ 「门禁要求非空且可解析 ISO」⭐ **现在就可以加，⭐ 因为它已经满足。**

⭐⭐⭐ **⭐ 顺带一个发现**：⭐ **429 档 data 只有 7 个键（比 403 少 1）** —— ⭐ 429 不填 `contact_sales`（⭐ enterprise 专属，⭐ PM 已裁定 429 档不提供）。⭐ **⇒ 新断言【不要把 `contact_sales` 列为必填】，⭐ 否则 429 档会红。**

---

## 136.4 ⭐⭐⭐⭐⭐ 门禁现状：`reset_at` **当前无人把关**

⭐ **第 ⑩ 道门禁 [4] 的 `data` 字段断言只查 6 个字段**：
```python
                for field in ("quota_type", "limit", "current", "plan", "plan_id", "upgrade_url"):
```
⭐⭐⭐ **⭐ 缺 `reset_at` —— ⭐ 而 PM 决策 25 的七项判据里【明确含「⑥ `reset_at` 非空」】，⭐ 所以这条判据【当前没有任何门禁在把关】。**
⭐⭐⭐ **⭐ 顺带订正一个措辞不严谨：⭐ 「data 七字段」这个说法与代码不符 —— ⭐ 实际断言的是 6 个字段；⭐ 加了 `reset_at` 之后才是 7 个。**

---

## 136.5 ⭐⭐⭐⭐⭐ 派工（⭐ 已投 @qa，⭐ 与 §134 的 [1] 修复合并成一条）

⭐ **两件事、⭐ 顺序不可反**：
> ⭐ **第一件**：§134 的 [1] 假护栏降级（`failures.append(...)` → `pass`）——⭐ **3 行**
> ⭐ **第二件**：[4] 加 `reset_at` 非空 + 可解析 ISO 断言
> ⭐⭐⭐ **⭐ 顺序约束**：⭐ **先修 [1]，⭐ 再加断言，⭐ 然后连着跑 5 组。**
> ⭐⭐⭐ **⭐ 原因**：⭐ 若先加断言而 [1] 未降级，⭐ 变异 A 场景会走 main.py 的 Exception 兜底路径，⭐ **那条路径的 `data.reset_at` 未单独验证过**，⭐ 可能红。

⭐ **新增的断言代码（⭐ @qa 可直接抄）**：
```python
                # ⭐ reset_at 必须非空且可解析为 ISO 时间（PM 决策 25 七项判据之一）
                reset_at = data.get("reset_at")
                if not reset_at:
                    failures.append(f"{pathname}: reset_at 为空（§25 七项判据：真实重置时间）")
                    print(f"  ❌ {pathname}: reset_at 为空（应填真实重置时间）")
                else:
                    try:
                        datetime.fromisoformat(str(reset_at))
                    except (TypeError, ValueError):
                        failures.append(f"{pathname}: reset_at 非 ISO 时间：{reset_at!r}")
                        print(f"  ❌ {pathname}: reset_at 非 ISO 时间：{reset_at!r}")
```
⭐ **需要 import**：`from datetime import datetime`

⭐ **验收从 4 组扩到 5 组**（⭐ 新增第 5 组）：
| # | 场景 | 期望 |
|---|---|---|
| 1 | 正向 | 契约 40 passed；`REAL_EXIT=0` |
| 2 | **变异 A**（注释掉 `register_contract_handlers(app)`） | 契约 40 passed；**`REAL_EXIT=0`** |
| 3 | 变异 B（扁平 JSONResponse） | `REAL_EXIT=1`；4 条红 |
| 4 | 变异 C（顶层 data 嵌套） | `REAL_EXIT=1` |
| 5 | **⭐ 变异 D**：`resource_quota.py:108` 的 `_next_month_first()` 返回 `""` | `REAL_EXIT=1`，**5 档均报「reset_at 为空」** |

⭐⭐⭐ **⭐ 第 5 组是关键：⭐ 不做它就只是「加了个绿断言」，⭐ 不知道它【真的会抓】。⭐ 这正是本轮反复踩的坑（⭐ 假护栏 vs 无效护栏）。**

⭐⭐⭐ **⭐ 不要动清单新增第 6 条**：⛔ **不要把 `contact_sales` 加进 `data` 必填字段列表**（⭐ 429 档不提供，⭐ 加了会红）。

---

## 136.6 ⭐⭐⭐⭐⭐ 前端侧：`reset_at` / `contact_sales` **零改动**（@pm 的待确认项已核实）

⭐ **@pm 提「前端若依赖 `""` 需 @frontend 确认」→ ⭐ 已实跑核实：⭐【前端无此依赖】**：
```
frontend/src/utils/error-handler.ts:10    格式化额度重置时间（reset_at）
frontend/src/test/error-handler-p1a.spec.ts:455
    describe("P2 · 额度重置时间 reset_at 格式化（PM 甲方案，需吃 ISO 串）")   ← 已有专门用例
frontend/src/test/error-handler-p1a.spec.ts:466
    reset_at: "2026-11-01T00:00:00.000Z"                                     ← 已测 ISO 串
frontend/src/test/error-handler-p1a.spec.ts:482
    data: { plan_id: "pro", limit: 30, current: 30, reset_at: "" }            ← 夹具输入值，⭐ 非依赖
```
⭐⭐⭐ **⇒ 前端【已完整支持 ISO 串】（`formatResetAt` + 专门用例），⭐ 且【没有任何对空串的特判】。⭐ `reset_at: ""` 只是测试夹具值。⭐ 前端零改动。**

⭐ **`contact_sales` 前端同理**：⭐ `pricingPlans.ts:55` 判 `plan.contact_sales === true`、⭐ `error-handler.ts:514` 读 `quotaData?.contact_sales` → ⭐ 429 档缺它前端能正常处理，⭐ 无需改。

---

## 136.7 ⭐⭐⭐⭐⭐ 权威基线（不变）

| 项 | 值 |
|---|---|
| ⭐ 后端全量 | ⭐ **1216 passed / 0 failed / 34 skipped / 2 xfailed** |
| ⭐ 前端 | ⭐ **20 files / 240 passed / 3 skipped** |
| ⭐ 第 ⑩ 道门禁 | ⭐ `REAL_EXIT=0`；⭐ [1] 假护栏**未修**（⭐ §134/§136 指令已给） |
| ⭐ 契约测试 | ⭐ **40 passed**（`test_p1b_quota_contract.py` 单独跑 16 passed） |
| ⭐ 卫生门禁 / 敏感串审计 | ⭐ `HYGIENE_EXIT=0` / `AUDIT_EXIT=0` |

⭐⭐⭐⭐⭐ **⭐ 本轮新增通用纪律（⭐ 已提请 @pm 采纳）**：
> ⭐ **回执里凡引用「当前状态」，⭐ 附上 HEAD 短 hash。**
> ⭐⭐⭐ **理由（⭐ 本轮实证）**：⭐ @pm 的 `d05354d3` 回执【内容大多正确】，⭐ 但其中的「当前代码不存在」是 **07:44~08:16 窗口的过时状态** —— ⭐⭐⭐ **而它【自己的文档正文是对的】。⭐ 回执文字与文档正文不一致时，⭐ 编排方无法从回执判断哪边更新。**
> ⭐⭐⭐ **⭐ 另一条（⭐ 更通用）**：⭐ **看到「当前 X 不存在 / 当前已 Y」这类断言，⭐ 第一反应应是「⭐ 它说的是哪个 HEAD？」——⭐ 先 `git log --format='%h %ad' --date=format:'%H:%M' -1 <hash>` 确认时间，⭐ 再决定要不要核实。**
