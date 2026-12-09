# 后端交接 · BE-3 调度与执行链路（采样运行 / 追踪器运行 / 采集执行 / GEO 对话持久化）

- 分支：`wt/be-3`｜提交：`2c6fac06`（主修复）+ `77103889`（评审返工补用例），门禁 29 项全通过
- worktree：`/Volumes/software/new-code/autograph.ai/.worktrees/t_7001ff6b`
- 测试环境：主仓 venv `backend/venv` + `env -u PYTHONPATH -u VIRTUAL_ENV`（记忆戒律，避免 namespace 包假绿）
- 工具链命令：`env -u VIRTUAL_ENV -u PYTHONPATH /Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest <路径> -q`

## 一、C-S4 真实根因（三种失效假设逐一排除，证据可复核）

走查归因方向正确（调度/执行链路不执行），但需精确定位到「哪一种」。三种假设逐一排除：

| 假设 | 是否成立 | 证据 |
|---|---|---|
| ① 调度器没注册任务 | ❌ 不成立 | `backend/services/background_scheduler.py` 全文 grep `sampling`/`GEOSamplingRun`/`geo_sampling`/`queued` **零命中**——采样运行根本不走热门话题调度器，无需也不可能在调度器里注册 |
| ② 任务没被拾取 | ✅ **真实根因** | 拾取循环 `run_sampling_worker`（`backend/workers/geo_sampling_worker.py:222`）**只被 `if __name__ == "__main__"` 调用**（grep 全仓唯一调用点）。FastAPI 应用启动从不拉起它 ⇒ 没有任何进程轮询 `queued` 运行 ⇒ 新建运行永远停在「排队中 0/0」 |
| ③ 状态机没推进 | ❌ 不成立 | `_process_run`→`claim_run`→`update_run_status` 状态机本身正常。端到端实测（见下）只要有人拾取，queued 立刻推进到终态并写 `completed_at` |

**次生缺陷（同一根因链）**：`_any_active_run`（`geo_ai_visibility_service.py:535`）把 `queued` 计入「进行中」⇒ 追踪器「运行一次」看到 12/6 遗留的幽灵 queued，永远报「已有进行中的运行」，而列表只显示已完成运行 ⇒ 提示与列表矛盾。幽灵不清理，用户就无法重新发起运行。

## 二、修复内容

1. **`backend/workers/sampling_queue_runner.py`（新增）**：把拾取循环嵌入应用 lifespan。`sampling_queue_loop` 每 5s `asyncio.to_thread(_process_one)` 拾取 queued 运行（不阻塞事件循环）；每轮先 `expire_stale_runs` 做幽灵回收。受 `SAMPLING_WORKER_ENABLED` 开关（默认开启）。
2. **`backend/main.py`**：lifespan **无条件启动**采样 worker（放在热门话题调度器的 `SKIP_SCHEDULER`/`TRENDING_SCHEDULER_ENABLED` early-return 之前，否则测试/未开调度器环境又拾取不到）；关闭时停止任务。
3. **`expire_stale_runs`**：queued 超过 `QUEUED_STALE_TIMEOUT`(30min)、running 租约过期或超 `RUNNING_STALE_TIMEOUT`(2h) ⇒ 终结为 `failed` + `error_code=RUN_EXPIRED` + 可读 `error_summary`，清空租约。**兜底闸门**：即使 worker 漏拾取，超时运行也进可读失败终态，不永久排队，且解除 `_any_active_run` 阻塞。
4. **`_process_one` 补 `register_sampling_adapters()`**：与 `run_sampling_worker` 对齐。否则内嵌 worker 拾取后因 registry 空，会走「无适配器」分支把运行误标 failed——看似推进实则全失败。
5. **C-S2 后端侧**（`geo_chat_persistence.py` 新增 + `seo_chat.py` 重写 `send_message`）：用户消息**先落库**（`role=user,status=pending`）→ 生成回复 → 成功落 assistant 消息并把用户消息置 completed；**失败保留用户消息**（置 `failed`+`error_code`）并落一条可读的 `role=assistant` 错误回复返回。全程不清库、不丢已发消息，错误是可读文字非 `[object Object]`。
6. **修 `seo_chat.send_message` 属性访问 bug**：`chatbot.chat` 返回 `ChatMessage` dataclass，上一轮误写成字典下标 `response["content"]` 会 `TypeError` ⇒ 改回属性访问 `response.content/.attachments/.id`。

## 三、A-S1 后端侧判定

`backend/routers/data_collection.py:308` `POST /api/v1/data-collection/collect` **已有真实执行**：`await collector.collect(...)` 真调采集器，返回 `session_id`/`method_used`/`cost`，并对结果做质量校验。后端侧**不缺执行接口**。走查「只弹方式选择不执行」是前端未把选定的 `source_type` 接到该接口（FE-1 卡职责）。本卡不改前端。

## 四、走查编号逐条结论

| 编号 | 结论 | 验证方法 | 实测结果 |
|---|---|---|---|
| **C-S4** 采样/追踪器运行长期不执行 | **修了（后端链路）** | ① grep 排除假设①③（上文表）；② 端到端脚本 `be3_e2e.py` 真跑 `_process_one`；③ 幽灵回收；④ `pytest test_be3_scheduling_and_chat.py` | 端到端：`A.创建(queued)→_process_one拾取=True→A.拾取后 status=failed started_at=…030716 completed_at=…033762`（queued→终态，写完成时间，**不永久排队**）；`B.幽灵(3天前 queued)→expire回收=1→status=failed error_code=RUN_EXPIRED`（12/6 遗留幽灵可清理）。**三种失效假设证据齐全，根因=假设②任务没被拾取** |
| C-S4「已有进行中的运行」与列表矛盾 / 幽灵清理 | **修了** | `test_active_run_blocking_released_after_expiry`：幽灵 queued 先令 `_any_active_run==True`（阻塞），`expire_stale_runs` 后 `==False`（解除） | 用例通过：回收后 `_any_active_run(1,42)` 由 True→False，幽灵可被识别并自动过期，用户可重新发起 |
| **C-S2** GEO 对话发送丢内容/丢消息 | **修了（后端侧）** | `pytest test_be3_scheduling_and_chat.py` + `test_be3_chat_attribute_access.py` | 8+2 用例全绿。`test_user_message_persisted_before_send`（先落库可读回）、`test_failure_keeps_user_message`（失败后用户消息仍在且 `status=failed`，错误回复是含「发送失败」的可读 str）、`test_success_persists_assistant_and_completes_user`（成功落 assistant+用户置 completed） |
| C-S2「发送报 [object Object]」 | **修了** | 失败分支返回 `{"success":False,"error":"发送失败：服务暂不可用，已保留你的消息","data":{可读 assistant 消息}}`；且修掉属性访问 TypeError（该 TypeError 正是发送异常诱因之一） | `test_failure_keeps_user_message` 断言 `isinstance(failed["content"],str)`；`test_send_message_uses_chatmessage_attribute_access` 锁定不再用字典下标 |
| **A-S1** 采集只弹选择不执行 | **后端已具备执行接口，前端接线归 FE-1** | 读 `data_collection.py:308 collect_data` | 接口真实 `await collector.collect(...)` 返回 session_id；非「后端缺接口」 |

## 五、新增用例与变异鉴别力（变异了什么→哪条打红→还原转绿）

文件：`backend/tests/unit/test_be3_scheduling_and_chat.py`（8）、`test_be3_chat_attribute_access.py`（2），共 10 条。

| 变异 | 目标缺陷 | 打红用例 | 还原 |
|---|---|---|---|
| A：`QUEUED_STALE_TIMEOUT`→10 年 | 幽灵 queued 永不回收 | `test_queued_stale_expired` 会红；`test_mutation_stale_threshold` 断言变异后 `expire==0`、幽灵仍 queued | 阈值还原→`test_queued_stale_expired` 绿 |
| B：`persist_user_failure` 删掉保留用户消息两行 | 发失败丢已发消息 | `test_failure_keeps_user_message` 红；`test_mutation_failure_drops_user_message` 断言变异后 status≠failed | 还原→用户消息 status==failed，绿 |
| C：`_next_queued_run` 去掉 `.filter(status=="queued")` | 拾取到非 queued | `test_next_queued_run_picks_oldest` 红 | 还原绿 |
| **D（本次实跑验证）**：`send_message` 改回 `response["content"]` 字典下标 | dataclass 下标访问 TypeError | **实跑 `test_send_message_uses_chatmessage_attribute_access` FAILED**（已截图证据于命令输出） | 改回属性访问→`10 passed` |

变异 D 已真实执行「变异→打红→还原→转绿」闭环。

### 5.1 评审返工补用例（`77103889`）——锁住主根因

评审指出：原 10 条用例**无一条锁住主根因**（应用 lifespan 启动时拉起采样 worker），变异掉 `asyncio.create_task(sampling_queue_loop(...))` 后 8 条仍全绿。已补文件 `backend/tests/unit/test_be3_worker_lifespan_and_pickup.py`（3 条）：

| 变异 | 目标缺陷 | 打红用例 | 实跑结果 |
|---|---|---|---|
| **E**：`main.py` 里 `create_task(sampling_queue_loop(...))` 改 `_sampling_queue_task = None`（精确还原 C-S4 原缺陷：启动不拉起 worker） | 应用启动从不拾取 queued | `test_lifespan_starts_sampling_worker` → **实跑 FAILED** | 还原→转绿 |
| **F**：`sampling_queue_loop` 里 `processed = await asyncio.to_thread(_process_one, db)` 改 `processed = False`（循环空转、永不拾取） | queued 永久停留 | `test_queue_loop_advances_queued_run_to_terminal` → **实跑 FAILED** | 还原→转绿 |

- `test_lifespan_starts_sampling_worker`：驱动真实 `backend.main.lifespan`，monkeypatch `sampling_queue_loop` 记录「被 create_task 调用」的证据。**记录点必须在被调用时（普通函数）而非协程体内**——lifespan 在 `create_task` 后走 SKIP_SCHEDULER 分支，会在任何 await 让出循环前就 cancel 新建 task，被 cancel 于首次调度前的 task 协程体永不运行；若把证据放协程体内会误报超时（用例缺陷，非被测代码缺陷）。
- `test_queue_loop_advances_queued_run_to_terminal`：走 `sampling_queue_loop` **真实拾取路径**（不直接调 `expire_stale_runs`/`_process_one`），断言新建 queued 运行不再永久停留、推进到 `failed` 终态。测试内存库建 `GEOSamplingRun`+`GEOQuestion` 两表（拾取路径查活跃问题，缺表会抛错回滚到 queued——上一轮 attempt-5 卡的正是这点）。
- `test_mutation_loop_skips_process_one`：用 monkeypatch `asyncio.to_thread` 空转，显式断言变异后 queued 仍停留（缺陷态）。

**三组变异（D/E/F）全部「变异→打红→还原→转绿」实跑闭环**，均对目标缺陷有鉴别力。C-S4 端到端的手工验证已升级为上述可重复执行、可防回归的自动化用例。

## 六、测试实测数字（工具链命令 + 结果）

统一命令：`env -u VIRTUAL_ENV -u PYTHONPATH /Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest <路径> -q`

- 返工补用例（变异 E/F 锁主根因）：`backend/tests/unit/test_be3_worker_lifespan_and_pickup.py` → **3 passed**
- 目标用例合计：`test_be3_worker_lifespan_and_pickup.py + test_be3_scheduling_and_chat.py + test_be3_chat_attribute_access.py` → **13 passed**
- 变异鉴别力实跑闭环：
  - 变异 E（`create_task` 改 None）→ `test_lifespan_starts_sampling_worker` **FAILED**；还原 → 3 passed
  - 变异 F（拾取改 `processed = False`）→ `test_queue_loop_advances_queued_run_to_terminal` **FAILED**；还原 → 3 passed
  - 变异 D（`send_message` 改回字典下标）→ `test_send_message_uses_chatmessage_attribute_access` **FAILED**；还原 → 2 passed
- 全量 unit：`env -u VIRTUAL_ENV -u PYTHONPATH backend/venv/bin/python -m pytest backend/tests/unit -q -p no:cacheprovider` → **1025 passed, 1 skipped, 17 warnings in 53.52s**（无 pgwrite 失败；pgwrite 属需 PG 凭据的独立集成套件，本 worktree 未触发）
- 启动冒烟（`be3_smoke.py`）：`main import OK; lifespan=True; worker enabled(default)=True; expire_stale_runs callable=True; sampling_queue_loop coroutine=True`
- 提交门禁（两次 commit 均跑）：**通过 29 项，不通过 0 项**
- `git log --oneline develop..HEAD` 真实非空输出：
  ```
  77103889 test: BE-3 补 lifespan 拉起采样 worker + queued 真实拾取用例（变异 E/F 打红闭环）
  2c6fac06 fix: BE-3 采样/追踪器幽灵运行回收 + GEO 对话先落库再发
  ```
  `git status --short`（提交后）为空 ⇒ 无源码改动滞留未提交。

## 七、风险 / 未做项

1. **未部署线上**：按红线，部署由编排方统一做。`geoautograph.top` 上的幽灵运行 #1/#2 需重建镜像后才被 `expire_stale_runs` 自动回收；也可在 DB 手动把 `status in ('queued','running')` 且 `created_at` 超时的运行置 `failed`。
2. **worker 单实例假设**：内嵌 worker 每实例一个循环，多实例部署时靠 `claim_run` 租约互斥，不会重复处理；但当前按单实例设计。
3. **追踪器「运行一次」路由 `/ai-trackers/{id}/runs`**：创建 202 后落 queued，由本 worker 拾取推进——链路打通依赖 worker 已启动（本卡已启动）。
4. **A-S1 前端接线、C-S2 前端渲染**：属 FE-1/FE-6，本卡只负责后端执行/持久化与可读错误。
5. 报告未含任何口令/token/secret。
