# ⚠️ 已废弃（P0 时期产物，数据已过期）

> 本文档为 2026-10-27 01:54（HEAD `1131cb49`）P0 修复单的现场取证记录。
> 该环境问题后来已查明并修复（`f4770d1a`：test_agent*.py 硬编码主仓路径 + alembic/env.py fileConfig 禁用 logger）。
> ⚠️ 内容引用已不存在的 HEAD、且 limits 键数为旧值 5（现为 6 个 `max_*` 维度），**请勿再以其为核验依据**。
> 当前 HEAD 请见 `git log --oneline -1`。

# 后端 P0 修复单核验证据（2026-10-27 01:54 现场取证）

> 本文件由 @backend 生成，用于消除核验环境差异。全部数据为当前 worktree 现场实测。

## 0. worktree / 版本定位

- 仓库源：/Volumes/software/new-code/autograph-pricing（git worktree list 中唯一该仓库实例）
- 分支：feat/saas-pricing-p0
- HEAD：1131cb49（含此前 9070e1cc / 150a1ba9 / 3a075017 / 2adca9b2 / 5b5220e7）
- worktree list 输出：
  - /Volumes/software/new-code/autograph.ai （research/openseo-mcp-2026-10-25，不同分支）
  - /Volumes/software/new-code/autograph-pricing （feat/saas-pricing-p0，当前）
  - /private/tmp/ag-f16-base、/private/tmp/ag-i3-rework2（prunable，无关）

## 1. pricing_service.py 关键 grep（指挥官报告与之不符）

```
excluded 命中: 13 处
sites 短名命中: 0 处（"sites" / ai_generations_per_month / articles_per_month 全 0）
LIMIT_ALIASES: 0 处
第 55-60 行实际内容：
    # 固定的四档套餐（顺序即展示顺序）
    EXPECTED_PLAN_IDS = ("free", "pro", "agency", "enterprise")
    # Daniel 定稿价格（元/月）；enterprise 为 None 表示定制价
    CANONICAL_PRICES: Dict[str, Optional[int]] = {
```

指挥官报告的「sites 短名映射仍在 :58、excluded 0 命中」与此文件现状完全不符（:58 是 EXPECTED_PLAN_IDS 所在行，无短名）。

## 2. pytest 实测（命令 = 验收标准同款）

```
/Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest \
  backend/tests/test_pricing_service.py backend/tests/test_pricing_consistency.py -q
→ 71 passed, 1 skipped, 1 warning
```

指挥官报告的 5 failed / 36 passed / 3 skipped 与此不符（测试总数也不同：本仓 72 项，指挥官环境 44 项 → 他核验的不是当前工作区文件）。

## 3. GET /api/v1/billing/plans 实测输出

```
F1 enterprise.price = None        | price_display = '定制'
F2 limits 键数 = 5                → ['max_websites','max_ai_generation_per_month','max_keywords','max_publish_per_month','max_seats']
F3 free.price_display = '¥0'
F5 excluded_features:
   free       4 项 → answer_block_optimization / batch_generation / multi_platform_publish / api_access
   pro        0 项 []
   agency     0 项 []
   enterprise 0 项 []
```

## 4. 指挥官要求的 5 项对应状态

| # | 要求 | 状态 | 证据 |
|---|------|------|------|
| F5 | excluded_features 透出 + 未丢弃 included=false | ✅ | 见 §3；合并进 feature_items（included=false）也已实现（architect 建议），_extract_features 不丢弃 |
| F1 | enterprise.price null（frontend 已兼容） | ✅ | price=None，测试 test_enterprise_price_expression 通过 |
| F2 | limits 只 5 个 max_* | ✅ | 键集精确相等断言通过（test_api_plans_limits_keyset_exact） |
| F3 | free.price_display '¥0' | ✅ | pricing.json 源与期望表同步为 ¥0（architect 工作区待合并）；响应已输出 ¥0 |
| F4 | 三源 limits 一致 | ✅ | test_three_sources_cross_consistent_limits 通过，无差异清单 |

skip 收口：test_pricing_service.py 无「文件不存在就 skip」逻辑，缺失即抛 PricingConfigError（fail-fast）。当前唯一 skip 在 test_pricing_consistency.py:1369（Pricing.vue 纯 API 派生无静态数组，设计性跳过）。

## 5. 给核验者的操作建议

若仍复现 5 failed，请按以下顺序排查：
1. `git -C /Volumes/software/new-code/autograph-pricing rev-parse HEAD` 是否 = 1131cb49
2. 确认 pytest 运行目录 = /Volumes/software/new-code/autograph-pricing（不是 autograph.ai）
3. 确认没有 PYTHONPATH 指向旧副本 / __pycache__ 残留（必要时 `find . -name __pycache__ -type d` 检查）

## 6. 追加取证：测试夹具核查（2026-10-27 01:57，针对催办单关于「团队版」夹具）

指挥官报告「test_pricing_service.py 有 3 处团队版：:68 / :170 / :351」。当前文件实测：

```
grep -n 团队版  → 0 命中
grep -n 个人版  → 0 命中
grep -n personal/team 旧 id → 0 命中
夹具 name/price/price_display（全部符合 Daniel 定稿）：
  free=免费版  price=0     price_display=¥0
  pro=专业版   price=99    price_display=¥99
  agency=代理版 price=299   price_display=¥299
  enterprise=企业版 price=None price_display=定制
指挥官所报行号当前内容：
  sed -n '68p'  → "],"
  sed -n '170p' → ""（空行）
  sed -n '351p' → 'plan = self.svc.get_plan("free")'
```

→ 指挥官核验的文件与当前 worktree 不是同一份（行号内容完全不同）。他的环境存在旧副本/旧快照。