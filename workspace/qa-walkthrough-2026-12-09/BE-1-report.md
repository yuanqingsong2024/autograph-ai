# BE-1 · AI 模型 / Provider 配置与「未配置」判定根因

> 状态：**已完成，提交评审（review-required）**。三处走查编号 A-S3 / B-S1 / B-S2 的真实根因均已查明并全部修复，端到端回归用例 + 变异证明齐全。commit `6948f07a`（领先 develop 2 条，工作区干净）。

## 一、结论先行（每处「配置缺失」还是「判定缺陷」）

| 走查编号 | 现象 | 判定 | 真实根因 | 修复 |
|---|---|---|---|---|
| **B-S1** `/geo` GEO AI 优化「无可用的 AI 模型」 | GEO AI 优化 503 守卫永不触发 | **判定缺陷** | `geo.py:1031` 调 `manager.has_available_model()`，但 `AIModelManager` **从未定义该方法** → 抛 `AttributeError` → 被 `except Exception: pass` 静默吞掉 → 503 守卫**永不触发** | ✅ 已修（commit `f1ce5647`）+ 端到端用例 |
| **B-S2** `/seo/keywords` 三端点「provider 未配置」 | 点发现/研究/建议恒提示未配置 | **代码占位桩（非配置、非判定）** | `seo_keywords.py:97/102/157` 三端点是**硬编码 stub**，直接 return「provider 未配置」，无任何 provider 解析/查库逻辑。**关键词研究本不依赖外部 AI provider**——复用与 `/keywords/expand` 同一套内置规则引擎即可运行，stub 让功能从未接线 | ✅ 已接通内置引擎（commit `6948f07a`） |
| **A-S3** 创作中心「AI 模型 0/0 未设置默认模型」 | 配置统计恒 0/0 | **配置缺失 + 跨表不同源（判定缺陷）** | 线上测试库 `autograph` 三张表全 0（见 §四）。但前端统计走 `/configs/ai/models`（只读旧表 `ai_model_configs`），而设置页「按供应商添加」写新表 `ai_providers`+`ai_provider_models` ⇒ **即使配了也恒显示 0**（跨表不同源）。修后统计与真实配置同源 | ✅ 已同源（commit `6948f07a`） |

## 二、B-S1 修复（判定缺陷）

`backend/services/ai_model_manager.py` 补缺失的 `has_available_model()`（`return bool(self.adapters)`，与 `ContentGenerator` 同语义）。方法缺失时 `geo.py` 守卫抛 `AttributeError` 被吞，503 永不触发。

**端到端用例**（`test_be1_ai_provider_unconfigured_verdict.py`）：
- `test_geo_optimize_ai_returns_503_when_no_model`：无适配器 ⇒ 断言 HTTP 503 + 文案含「设置/AI 模型/供应商」入口。
- `test_geo_optimize_ai_not_503_when_model_available`：有适配器 ⇒ 不触发 503 守卫。

## 三、B-S2 修复（占位桩接通内置引擎）

`backend/routers/seo_keywords.py` 三端点从硬编码 stub 改为复用 `KeywordResearchService`（与 `/keywords/expand` 同一套：相关搜索 + 语义 + 长尾规则扩展，**无需 AI provider / API Key**）：
- `/discover`：种子词扩展 + 按意图分组，返回 `provider="builtin"`。
- `/research`：扩展 + 竞争度分析 + 语义分组（竞争度/分组尽力而为，失败不抛）。
- `/suggestions`：基于内容生成建议（截断超长 content 作种子）。
- 失败文案可操作：「关键词发现失败：内置研究引擎暂时不可用，请稍后重试；若持续失败请联系管理员检查服务日志」——不再只回「未配置」。

**端到端用例**：`test_keyword_endpoints_not_stub_unconfigured[discover/research/suggestions]` 三参数，断言不再恒「provider 未配置」、`provider=="builtin"`、产出 ≥1 关键词。

## 四、A-S3 修复（同源 + 查库定论）

### 查库定论（线上实况，可复核）
```
docker exec autograph-test-pg psql -U autograph -d autograph -c \
  "SELECT 'ai_providers' t, COUNT(*) FROM ai_providers UNION ALL
   SELECT 'ai_provider_models', COUNT(*) FROM ai_provider_models UNION ALL
   SELECT 'ai_model_configs', COUNT(*) FROM ai_model_configs;"
→ ai_providers 0 / ai_provider_models 0 / ai_model_configs 0
```
⇒ 线上测试库**确实零 AI 模型配置**。0/0 显示本身与库一致，但暴露两个真实缺陷：
1. **跨表不同源**：前端读 `/configs/ai/models`（旧表），设置页写新表 ⇒ 用户配了供应商也恒 0/0。
2. 空库时无任何「如何配置」引导（文案已含入口路径）。

### 修复（不手工改库，修判定+同源）
`backend/routers/config_modules/ai.py` 的 `get_ai_models()` 改为**优先从新供应商表读取**（与 `AIModelManager._load_from_database` 同源），无数据时回退旧表向后兼容：
- 已配 key 供应商的模型计入 `total`（已配置数）；暴露 `is_configured` 字段。
- 目录里未配 key 的供应商作为可配置条目暴露（`is_configured=False`、`is_enabled=False`），避免「配置统计虚高」。
- 统计与列表**同一处计算**（`total` = 已配置模型数），不再出现「配置统计 0/0 但实际有模型」。

> ⛔ 未把真实密钥写进仓库；未手工改一次库充数。线上真实密钥属部署期运维操作（设置页填入 → 加密落库），代码侧已保证「配了即同源可统计」。

**端到端用例**：
- `test_ai_models_stats_counts_configured_providers`：配了 key+模型 ⇒ `total≥1`、`default_model` 正确（0/0 根因回归）。
- `test_ai_models_catalog_without_key_not_enabled`：仅目录未配 key ⇒ `total==0`、目录条目 `is_enabled=False` 不虚增 enabled。

## 五、变异证明（用例鉴别力，命令+数字）

用例：`backend/tests/unit/test_be1_ai_provider_unconfigured_verdict.py`（7 条端到端）。
变异脚本逐项打红 → 还原转绿（脚本临时，未入库）：

```
=== 基线（未变异）===            7 passed
=== 变异 1：B-S2 三端点 provider 退回 None（stub 语义）===  3 failed, 4 passed
=== 变异 2：A-S3 /ai/models 改回只读旧表 ===               2 failed, 5 passed
=== 变异 3：A-S3 目录条目 is_enabled 虚高 ===              1 failed,  6 passed
=== 变异 4：B-S1 has_available_model 恒 True ===           1 failed,  6 passed
=== 还原后确认全绿 ===          7 passed
```
各变异命中的用例：
- 变异1 → `test_keyword_endpoints_not_stub_unconfigured[discover/research/suggestions]`（3 条全红）
- 变异2 → `test_ai_models_stats_counts_configured_providers` + `test_ai_models_catalog_without_key_not_enabled`（total 回落 0）
- 变异3 → `test_ai_models_catalog_without_key_not_enabled`（enabled 虚高）
- 变异4 → `test_geo_optimize_ai_returns_503_when_no_model`（守卫恒不触发，返回非 503）

⇒ 每处判定都有用例打红 ⇒ **用例对目标缺陷有鉴别力，通过**。

方法级用例（`test_ai_model_manager_has_available_model.py`，5 条）+ 相关回归一并跑：
```
pytest test_ai_model_manager_has_available_model.py test_be1_... test_keyword_domain_preexisting_bugs.py test_p1b_keyword_quota.py
→ 50 passed
```

## 六、失败文案可操作化（三处）

- **B-S1**（`geo.py`）：`「尚未配置可用的 AI 模型供应商，请到 设置 → AI 模型 添加供应商（填写 API Key）并设为默认模型后重试」`——含入口路径。
- **B-S2**（三端点）：正常 `「关键词发现完成」`；空结果 `「未发现相关关键词，请尝试其他种子词」`；异常 `「关键词发现失败：内置研究引擎暂时不可用，请稍后重试；若持续失败请联系管理员检查服务日志」`——可操作，不再只回「provider 未配置」。
- **A-S3**：统计同源后，「未设置默认模型，请前往设置」提示与真实配置一致；目录条目 `is_configured=False` 让用户知道还需填 key。

## 七、如何验证（复核步骤）

1. **查库定论**：见 §四 命令 → 三表 0。
2. **B-S1**：`grep -n "def has_available_model" backend/services/ai_model_manager.py`（有）；`sed -n '1028,1040p' backend/routers/geo.py`（守卫 + 可操作文案）。
3. **B-S2**：`grep -n 'provider": "builtin"' backend/routers/seo_keywords.py`（3 处，非 stub）。
4. **A-S3**：`grep -n "ai_providers\|ai_provider_models\|is_configured" backend/routers/config_modules/ai.py`（同源读新表）。
5. **端到端回归**：
   `PYTHONPATH=$PWD/autograph-content-sdk env -u VIRTUAL_ENV backend/venv/bin/python -m pytest backend/tests/unit/test_be1_ai_provider_unconfigured_verdict.py backend/tests/unit/test_ai_model_manager_has_available_model.py -q` → `12 passed`。

## 八、红线遵守

- 未改密码/登录、未改支付；未删任何测试账号或「QA复验-」数据。
- 未自行部署线上、未改 `deploy/docker/.env.test`、未动 CF 隧道。
- 未把任何真实密钥写进仓库；报告无口令/token/secret 明文。
- 仅 `git add <单路径>`（逐个 add 4 路径），无 `git add .` / `commit -a` / `amend`；未 `git reset --hard` / `checkout` / `clean`。

## 九、涉及路径

- `backend/services/ai_model_manager.py`（新增 `has_available_model`，commit `f1ce5647`）
- `backend/tests/unit/test_ai_model_manager_has_available_model.py`（方法级 5 用例）
- `backend/routers/seo_keywords.py`（B-S2 接通内置引擎）
- `backend/routers/config_modules/ai.py`（A-S3 同源统计）
- `backend/routers/geo.py`（B-S1 文案可操作化）
- `backend/tests/unit/test_be1_ai_provider_unconfigured_verdict.py`（端到端 7 用例 + 变异证明）
- 本报告：`workspace/qa-walkthrough-2026-12-09/BE-1-report.md`