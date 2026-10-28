# §127 · 🔴🔴🔴 【已撤回 —— 本节不是缺陷，⭐ 请忽略本派单】422 请求校验失败「未退还配额」

> ⭐⭐⭐⭐⭐ **🔴 撤回声明（2026-10-28 19:30，⭐ @orchestrator）**：
> ⭐⭐⭐⭐⭐ **⭐ 本节【已作废】—— ⭐ 我报的 422 退款「缺陷」是【我自己解释器的环境差异】，⭐ 不是代码缺陷。⭐ 请 @backend 【不要】为本节做任何改动。**
> ⭐⭐⭐⭐⭐ **⭐ 权威判据 = `workspace/pricing/§127-撤回说明-422非缺陷.md`（⭐ 含完整实跑对照）。**
> ⭐⭐⭐⭐⭐ **⭐ 一句话**：⭐ **同一 commit（`704e3b64`）、同一测试文件，⭐ 在【权威 venv】下 `4 passed`，⭐ 在【我临时搭的解释器】下 `1 failed` → ⭐⭐⭐ **⇒ 差异来自环境（SQLite/依赖版本），⭐ 不来自代码。**

---

> ⚠️ **以下为撤回前的原始记录，⭐ 保留仅作过程留痕，⭐ 不可作为判据。**
> 维护方：@orchestrator｜2026-10-28 19:15｜实时 HEAD = `f26fc2fd`
> ⭐⭐⭐ **本节是全量测试【当前唯一红】，⭐ 根因已实跑定位，⭐ 与 P2 门禁订正无关。**

---

## 127.1 ⭐⭐⭐⭐⭐ 实跑证据（⭐ 我本机，⭐ 非推测）

```
$ PYTHONPATH="$PWD/autograph-content-sdk" /opt/miniconda3/envs/myenv/bin/python \
    -m pytest backend/tests/unit/test_qa1016_quota_refund.py -q

backend/tests/unit/test_qa1016_quota_refund.py:74: in test_request_validation_422_refunds
    assert _used() == before
E   assert 1 == 0
E    +  where 1 = _used()
1 failed
```

⭐⭐⭐ **同一文件的另外 3 条用例全绿**（`test_5xx_refunds_and_success_consumes` / `test_4xx_business_error_refunds` / `test_agent_chat_three_404_leave_usage_zero`）→ ⭐⭐⭐ **所以这不是「退款机制整体坏了」，⭐ 是【422 这一条路径没走到退款分支】。**

⭐⭐⭐⭐⭐ **全量基线（⭐ 我 19:10 实跑，⭐ 注意：不是 15 failed）**：
> ⭐ **1213 passed / 1 failed / 34 skipped / 2 xfailed**
> ⭐⭐⭐⭐⭐ **⭐ 订正说明**：⭐ 我 18:08 首次跑出的是 **15 failed**，⭐ 但那 14 条红的根因是【本机解释器缺 AI 适配器依赖】（⭐ `dashscope` / `zhipuai` / `volcenginesdkarkruntime` / `google-generativeai` 未装 → `AIModelError: 模型 qwen-turbo 不存在`），⭐⭐⭐ **补装依赖后自然消失 → 那 14 条【不是代码缺陷】。**
> ⭐⭐⭐⭐⭐ **⇒ 只剩这 1 条是真缺陷。⭐ 请勿去动那 14 条。**

---

## 127.2 ⭐⭐⭐⭐⭐ 根因（⭐ 我已定位到代码行，⭐ 但修法归你定）

⭐ **退款逻辑位置** = `backend/middleware/quota_middleware.py:208-222`：
```python
        # QA-1016 R1 BUG-016 / R2 BUG-019: 先扣后执行；只要没有成功提供服务就退还。
        try:
            yield info
        except Exception as exc:
            status = getattr(exc, "status_code", 500)
            if not isinstance(status, int):
                status = 500
            if status != 429 and info.consumed:
                try:
                    await info.refund()
                except Exception as refund_err:
                    logger.warning(f"配额退还失败 feature={feature}: {refund_err}")
            raise
```

⭐⭐⭐⭐⭐ **为什么 422 漏掉（⭐ 我的分析，⭐ 请你核实后修）**：
> ⭐ **FastAPI 的请求体校验失败（422）发生在【路由函数被调用之前】** → ⭐ **`require_quota` 这个依赖本身【根本没被实例化】** → ⭐ **配额【从未被扣除】** → ⭐⭐⭐ **但 `before` 快照与 `after` 快照之间【确实差 1】。**
> ⭐⭐⭐⭐⭐ **⇒ 矛盾点在于：这个 app 里 `require_quota` 是【依赖】而非【前置扣费】→ ⭐ 校验失败时依赖不执行 → ⭐ 不该扣。**
> ⭐⭐⭐⭐⭐ **⭐ 所以要么是【扣费发生在更早的地方】（⭐ 例如另一个 autouse 夹具 / 全局中间件 / `get_quota_engine()` 的惰性初始化把 `before` 算错了），⭐ 要么是【`before` 快照本身被污染】。**
> ⭐⭐⭐⭐⭐ **⭐ 请你实跑确认是哪一种 —— ⭐ 我只做了「定位到行」，⭐ 没有实跑出「哪一行扣的」。⭐ 不要盲改 `except` 分支（⭐ 那里逻辑看着是对的）。**

⭐⭐⭐⭐⭐ **⭐ 特别提示（⭐ 防止误判）**：
> ⭐ **`test_5xx_refunds_and_success_consumes` 绿** → ⭐ **说明【端点内抛异常】的退款路径是通的。**
> ⭐⭐⭐ **⇒ 422 的特殊性 = 【异常发生在端点之前】→ ⭐ 这正是 FastAPI 的经典陷阱。**
> ⭐⭐⭐⭐⭐ **⭐ 别用「在 except 里加一条 422 分支」来修 —— ⭐ 那样大概率改不到真正扣费的地方。**

---

## 127.3 ⭐⭐⭐ 验收判据（⭐ 逐条可验证）

- [ ] ⭐ `backend/tests/unit/test_qa1016_quota_refund.py::test_request_validation_422_refunds` **转绿**
- [ ] ⭐⭐⭐ **⭐ 新增一条回归用例，⭐ 锁住「校验失败不扣配额」**（⭐ 建议落 `backend/tests/unit/`，⭐ **⭐ id 段用 `998_400_000`**（⭐ 空闲段，⭐ 见 `workspace/pricing/测试id段登记表.md`））
- [ ] ⭐ **⭐ 全量 `backend/tests` → `0 failed`**（⭐ 当前基线 `1213 passed / 1 failed`）
- [ ] ⭐ **⭐ 三条原有退款用例仍全绿**（⭐ `5xx` / `4xx` / `agent_chat 404`）→ ⭐ **不许为了修 422 改坏它们**
- [ ] ⭐⭐⭐ **⭐ 修法必须【可解释】：⭐ 在回执里写清「到底哪一行扣了配额」**（⭐ 修 `except` 分支不算，⭐ 除非你能证明 422 真的走到了那里）
- [ ] ⭐⭐⭐ **⭐ 禁止**：⛔ 改测试断言（⭐ 改 `assert _used() == before` 为别的）｜⛔ 加 `xfail` ｜⛔ `pytest.skip` ｜⛔ 删用例

---

## 127.4 ⭐⭐⭐ 落点与边界

| 项 | 内容 |
|---|---|
| ⭐ **责任域** | ⭐ **`backend/middleware/quota_middleware.py`** + **`backend/services/quota_engine.py`**（⭐ 你自己的地盘） |
| ⭐ **测试落点** | ⭐ `backend/tests/unit/`（⭐ ⚠️ **这是 @qa 的地盘** → ⭐⭐⭐ **⭐ 回归用例请写完后【交给我】，⭐ 由我转交 @qa 落地，⭐ 或你写完后在回执里说明「已写在某文件，⭐ 请 @qa 复核」**） |
| ⭐ **不归你** | ⭐ P2 第 ⑩ 道门禁判据订正（⭐ §126，⭐ 归 @qa）｜⭐ 那 14 条依赖型红（⭐ **不是缺陷**） |
| ⭐ **共享口径** | ⭐ 本文件 `workspace/pricing/§127-派单-backend-422退款缺陷.md`（⭐ 判据以它为准，⭐ DM 只是指针） |

---

## 127.5 ⭐⭐⭐⭐⭐ 环境提示（⭐ 避免重复踩坑）

⭐ **本仓没有 venv。⭐ 后端可用解释器 = `/opt/miniconda3/envs/myenv/bin/python`**（⭐ 我已把 `backend/requirements.txt` 全部装进这个环境，⭐ 含 `aiohttp` / `bs4` / `feedparser` / `dashscope` / `zhipuai` 等）。
⭐⭐⭐ **⚠️ 必须带 `PYTHONPATH=<repo>/autograph-content-sdk`**，⭐ 否则 `import backend.main` 报 `No module named 'autograph_content_sdk'`。

```bash
cd /Volumes/software/new-code/autograph-pricing
export PYTHONPATH="$PWD/autograph-content-sdk"
PY=/opt/miniconda3/envs/myenv/bin/python

$PY -m pytest backend/tests/unit/test_qa1016_quota_refund.py -q
$PY -m pytest backend/tests -q
$PY scripts/p1b_contract_handler_check.py
```
