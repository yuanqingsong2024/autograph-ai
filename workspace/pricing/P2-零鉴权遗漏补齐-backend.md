# P2 · 零鉴权遗漏补齐（§181 派单 · @backend 交接文档）

> 维护方：@backend｜2026-10-29 05:10｜实时 HEAD=9a6b5881 + 本批改动
> 派单：编排方 §181（补 5 条 health_check 鉴权——批 2/3 真实遗漏，非本轮回归）

---

## 1. 改动清单（5 文件 / 5 条路由，全部加 `Depends(get_current_user)`）

| # | 文件 | 行 | 函数 | 改动 |
|---|---|---|---|---|
| 1 | `backend/routers/batch_operations.py` | :513 | `health_check` | `async def health_check(current_user: dict = Depends(get_current_user)):` |
| 2 | `backend/routers/notification.py` | :42 | `health_check` | 同 |
| 3 | `backend/routers/publishing.py` | :30 | `health_check` | 同 |
| 4 | `backend/routers/statistics.py` | :24 | `health_check` | 同 |
| 5 | `backend/routers/crawler_management.py` | :479 | `get_status` | `async def get_status(current_user: dict = Depends(get_current_user)):` |

- 5 文件均已具备 `from backend.middleware.auth_middleware import get_current_user` + `Depends` import（batch_operations/notification/publishing/statistics 1 处、crawler_management 2 处），仅补函数签名参数
- 响应体形态/路径/prefix 未动；未进白名单（PM 决策 39：无一进白名单）

## 2. 性质说明

- **批 2/3（a6b14a48）真实遗漏**：该提交改过 batch_operations.py/statistics.py 但只给其他路由加了鉴权；notification/publishing/crawler_management 不在当时 19 文件清单内但也缺鉴权
- 非本轮回归；非新增风险（缺口一直存在，仅扫描器文本窗口假绿掩盖）

## 3. 验证记录

### 3.1 AST 级确认（5 条均带 current_user 参数）

```
batch_operations.py:health_check current_user 参数 = ✅
notification.py:health_check current_user 参数 = ✅
publishing.py:health_check current_user 参数 = ✅
statistics.py:health_check current_user 参数 = ✅
crawler_management.py:get_status current_user 参数 = ✅
ALL PASS
```

### 3.2 py_compile + import

- 5 文件 py_compile OK
- `import backend.main` → IMPORT_OK ✅

### 3.3 全量 pytest（权威 venv）

```
$ PYTHONPATH=$PWD/autograph-content-sdk /Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest backend/tests -q -p no:cacheprovider
====== 1 failed, 1217 passed, 34 skipped, 2 xfailed, 4 warnings in 44.36s ======
exit=1
```

- ❌ 唯一红 = **`backend/tests/integration/test_publishing_routes.py::TestPublishingRoutesIntegration::test_health_check`**（assert 401 == 200）
- **根因**：该既有测试假设 `/api/publishing/health` 无鉴权可访问（200）；本次补鉴权后未带身份请求 → 401。这是**加鉴权打红既有测试**（同批 2/3 content_rewriting 先例），**不是回归**
- **处置**：⚠️ 需 @qa 适配（backend/tests/** = @qa 地盘）：给该测试加 auth fixture（`app.dependency_overrides[get_current_user]`）按批 1/2/3 先例；⛔ 我不改测试、不回退鉴权

### 3.4 门禁

- p1a_stage_gate --fast → **FAST=0**
- p1b_contract_handler_check → **GATE10=0**
- （health_check 相关不做回归断言；卫生/定价门禁不受影响）

## 4. 测试补强（验收要求：新增回归测试覆盖 5 条）

- 落点 `backend/tests/**` = @qa 地盘 → **请 @qa 补**（或指挥官转派）
- 建议形态（参照 §152.1 批 401 回归测试）：5 条 ×（未带鉴权 → 401；带鉴权 → 200）
- 涉及：batch_operations /health、notification /health、publishing /health、statistics /health、crawler_management /

## 5. 提交清单

本批提交（只 add 我的文件）：
- `backend/routers/batch_operations.py`
- `backend/routers/notification.py`
- `backend/routers/publishing.py`
- `backend/routers/statistics.py`
- `backend/routers/crawler_management.py`
- 本交接文档（workspace/pricing/P2-零鉴权遗漏补齐-backend.md）

⛔ 未包含工作区在途他人/既往文件（keyword_research.py ×2、quota_middleware.py §177 修复——均为我的在途成果，按纪律不夹带提交）

## 6. 附注（派单第 2 条纪律）

- ⚠️ 产出文档已写明：这 5 条是「批 2/3 遗漏」而非「本轮回归」
- ⚠️ 扫描器修好后真实零鉴权会从 6 变 11 ⇒ 那不是回归（@qa 地盘，编排方已派 §181）——本批补上的是其中 5 条缺鉴权，配合扫描器修复后口径一致