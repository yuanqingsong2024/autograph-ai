# 关键词域存量缺陷修复说明（t_ac33a82e）

- **日期**：2026-10-26
- **执行**：backend
- **来源**：OS-02 关键词字段映射调研（`t_bf872192`）在代码实证过程中发现的两个既有缺陷
- **参考报告**（只读引用，未修改）：`docs/handoff/from-lingxiao/openseo-mcp-keyword-mapping-2026-10-25.md`（commit `db3237bc`）§2.3 / §2.7 / §8
- **分支**：`research/openseo-mcp-2026-10-25`（不 push、不 merge）

---

## 一、缺陷 1：`/api/v1/keywords/questions/fanout` 的 AI 调用是硬编码桩

### 1.1 原状（代码事实）

`backend/routers/keyword_research.py:439-451` 的 `_call_ai_generation(prompt)`：

```python
async def _call_ai_generation(prompt: str) -> str:
    # TODO(product): 实施前确认可复用的 service 函数
    return """SEO 优化第一步做什么？
GEO 和 SEO 哪个效果好？
...
"""
```

- **完全忽略 `prompt` 参数**，返回 4 条固定中文问题，**未调用任何模型**。
- 连带后果（均为代码实证）：
  1. `items[].cluster` 恒等于 `request.clusters[0]`（`:411`）→ 簇参数只影响输出条数上限，不影响分类；
  2. `items[].verified` 恒为 `false`；
  3. 提示词中的 `cluster_list` 对输出**无任何影响**。
- **仍计费**：端点挂 `require_quota(QuotaFeature.AI_GENERATION, amount=1)`，用户为「4 条固定文本」付出 AI_GENERATION 配额。

### 1.2 修复内容

**（a）接入真实模型**

复用仓库内既有 AI 生成 service `backend/services/content_generator.py` 的
`get_content_generator().generate_text(...)`——与 `routers/ai_generation.py:114`、
`services/hot_topic_analysis_service.py:140` 同一调用链
（`content_generator` → SDK `ContentGenerator` → `services/sdk_bridge.ModelManagerAIAdapter` → `AIModelManager`）。

> 说明：卡片提示的 `backend/services/ai_generation_service.py` **在本仓库不存在**。
> 经核实，实际可复用的既有 service 是 `backend/services/content_generator.py`（薄壳），
> 调用链与 AI 生成主链路完全一致，故采用之。

- 无可用模型时前置返回 **503**（与 `routers/ai_generation.py:116-120` 契约一致），不进入扣费后的失败路径。
- 模型调用异常 → **502 `MODEL_OUTPUT_INVALID: …`**（**保留原错误契约**）。

**（b）簇归属真实化**

原实现把全部 items 塞进 `clusters[0]`。现按两级优先级判定：

1. **模型显式标注**：提示词要求模型逐行输出 `<簇ID>|<问题文本>`，解析行首簇 ID；
2. **规则回退**：模型未按格式标注时，回退到既有 F10 规则分类器
   `backend/services/question_clusters.py::classify_question`——该分类法与 fanout
   的 7 簇（howto/definition/comparison/reason/cost/level/other）**同构**，复用既有资产而非新造轮子。

只保留请求中指定的簇；每簇最多 `max_per_cluster` 条（原来是全局截断 `max_per_cluster * len(clusters)`）。

**（c）保持 `disclaimer` 与 `verified=false` 语义**

`disclaimer` 文案与 `verified=False` / `source="ai_inferred"` **均未改动**——
接了模型不等于「已验证」，不得因接了真实模型就改为「已验证」。

### 1.3 顺带修复：双重退款（计费语义缺陷）

修复过程中实测发现一个**独立于本卡两个缺陷的计费 bug**：

- `require_quota` 是 yield 依赖，端点抛异常时**依赖退出时自动退还**（`middleware/quota_middleware.py:196-210`，QA-1016 R1/R2 语义）；
- 而原端点在 `except` 分支里**又手动** `await quota.refund()`（`:429`、`:432`）；
- `QuotaInfo.refund()` 无幂等保护（退款后不复位 `consumed`）→ **净退 2 次，用户白拿 1 个单位配额**。

实测证据（内存后端，基线抬到 1 以规避下限 0 掩盖多退）：

```
[仅中间件退款]     baseline=1 status=502 after=1 => 净变化0 → 恰好退1次 (correct)
[端点手动+中间件]  baseline=1 status=502 after=0 => 净变化-1 → 双重退款 (用户白拿配额!)
```

**修复**：移除端点内的手动 `quota.refund()`，退款统一由 `require_quota` 依赖负责。
异常路径**恰好退 1 次**，已由 pytest 断言锁定。

> 影响面：同文件 `:115`（`/expand` 端点）存在同样的双重退款写法，但**超出本卡范围**（卡片明确要求「不顺带改其他关键词逻辑」），此处仅记录，不修改。

### 1.4 配额补偿路径（卡片要求复核）

- **桩实现期间的补偿**：`ai_generation` 是**按月计数**的配额键（`seo_quota` / Redis 月度 key），
  **无逐请求流水**可回溯「哪些用户被为固定文本扣过费」，因此**无法做精确的定向补偿**。
  可行的补偿只有**按 plan 批量返还**（如给受影响用户返还若干 `ai_generation` 单位），
  需产品决策受影响用户范围与额度。
- **本卡已消除持续性多扣**：修复后为真实模型调用，扣费与实际服务一致；异常路径恰好退 1 次。
- **未落盘任何密钥**，`.env*` 全程未改。

### 1.5 验收对照

| 验收项 | 结果 | 证据 |
|---|---|---|
| 返回问题随 `seed_keyword` / `clusters` 变化 | ✅ | `test_fanout_calls_real_model_not_hardcoded_stub`、`test_fanout_same_input_different_seed_yields_different_content` |
| `items[].cluster` 按实际意图分布到多个簇 | ✅ | `test_fanout_distributes_clusters_by_actual_intent`（3 簇各归其位，不再恒等 `clusters[0]`） |
| 保留 `disclaimer` 与 `verified=false` | ✅ | `test_fanout_keeps_disclaimer_and_unverified` |
| 保留 `MODEL_OUTPUT_INVALID` 502 契约 | ✅ | `test_fanout_model_failure_keeps_502_contract` |
| 补 pytest：mock 模型调用 | ✅ | 全部用例 mock `get_content_generator`，不触网 |
| 异常路径退还配额 | ✅ | `test_fanout_error_path_refunds_quota_exactly_once`（断言净变化 0，多退即失败） |
| 不改 `.env*`、不顺带改其他关键词逻辑 | ✅ | `.env*` 未动；仅改 fanout 端点及其直接依赖 |

---

## 二、缺陷 2：`/api/v1/keywords/group` 的 `strategy="topic"` 未真正实现

### 2.1 原状（代码事实）

`backend/services/keyword_research_service.py:457-507`：

```python
if strategy == "intent":
    ...
else:
    # 按语义相似度分组（简化处理）
    groups["groups"] = [
        {"name": "主关键词", "keywords": keywords[:10], ...},
        {"name": "长尾关键词", "keywords": [k for k in keywords if len(k) > 10], ...},
    ]
```

- `strategy` 的 Pydantic 约束是 `^(semantic|intent|topic)$`（`keyword_research.py:51`），
  但 service 只对 `"intent"` 特判 → **`"semantic"` 与 `"topic"` 走完全相同的 else 分支**，
  主题聚类**未实现**。
- 附带：`intent` 分支里 `navigational` 的模式列表是**空数组**（`:473`）→ `navigational` 组**永不产生**。
- 附带：`groups["ungrouped"]` 初始化为 `[]` 后**从未被 append**（全文件仅 `:454` 一处出现）
  → 该字段**恒为空数组**。

### 2.2 产品语义决策（卡片要求「明确 topic 的产品语义」）

卡片给出两个可选路径：实现独立分支，**或**让 `topic` 显式报错/降级并标注。
本卡选择**实现独立分支**——理由：`semantic` 已占据「相似度/近义词归并」语义，
`topic` 若也做近义词归并则二者无法区分。故定义为：

| strategy | 语义 | 组名形态 |
|---|---|---|
| `intent` | 搜索意图分类（四类固定意图） | `informational` / `navigational` / `transactional` / `commercial` |
| `semantic` | 语义相似度：命中语义网络（同义词/相关概念/子主题）即归为一组 | 主题名（如 `SEO`）或核心词（如 `宠物医院`） |
| `topic` | **主题聚类**：同一主题的关键词（不论意图与长度）聚为一组 | `主题·<主题名>` / `核心词·<核心词>` |

- `semantic` 匹配不到语义网络时**退化**到核心词归并；`topic` 以**主题聚类为主轴**，
  组名带 `主题·` / `核心词·` 前缀 → 两者产出**结构上即可区分**。
- **核心词** = 剥离修饰词（怎么/如何/价格/推荐/哪家好/教程…）后的主体，
  按长度降序剥离以免短词吃掉长词的一部分。

### 2.3 修复内容

**（a）`topic` 真正实现**（`_group_by_topic`）

主题识别复用**本仓库 SDK**（`autograph_content_sdk`）内置的静态语义网络
`TopicClusterAnalyzer.SEMANTIC_NETWORK`（AI / SEO / GEO / 内容营销 / 数据分析 五个主题，
含 synonyms / related / subtopics）。

> **无外部依赖**：该词表是**仓库内静态数据**，纯本地计算，
> **不依赖任何外部 provider / 向量服务**。SDK 不可用时**优雅降级**为纯核心词聚类
> （不抛错、仍可用），已由 `test_group_topic_does_not_require_external_provider` 覆盖。
> 即：卡片「若引入关键词/向量等外部依赖，必须是可选增强」的约束**天然满足**——本实现未引入任何外部依赖。

**（b）`navigational` 补齐关键词模式**

补入品牌/站点导航类特征：`官网`、`官方网站`、`登录`、`注册`、`下载`、`客户端`、
`客服`、`电话`、`地址`、`app下载`、`入口`、`official site`、`login`、`sign in`、
`download`、`customer service`、`contact`。

**同时修正匹配优先级**：导航类特征最具体（明确指向某品牌/站点/页面），
故**先于**通用信息类特征判定——否则「怎么登录后台」会被「怎么」误判为 `informational`。
**输出组序不变**（`informational` → `navigational` → `transactional` → `commercial`），
保持响应契约稳定。

**（c）`ungrouped` 真正填充**

未命中任何意图/主题规则的词**不再被硬塞进 `informational`**（那会让 informational 变成垃圾桶），
而是进入 `ungrouped`。三种策略下 `ungrouped` 均可承载真实内容。

**（d）响应契约保持稳定**

`{"groups": [{"name", "keywords", "count"}], "ungrouped": [...]}` 结构不变；
`generate_keyword_report`（用 `groups.get("groups", [])` 计数）不受影响。

### 2.4 顺带修复：MCP `total_groups` 恒为 2

`backend/mcp_integration/tools/keyword_research.py:143` 既有 bug：

```python
"total_groups": len(groups),   # groups 是 dict → 恒为 2（键数），非实际分组数
```

改为 `len(groups.get("groups", []))`。属缺陷 2 的 group 结果契约范围内。

### 2.5 验收对照

| 验收项 | 结果 | 证据 |
|---|---|---|
| `topic` 与 `semantic` 产出可区分 | ✅ | `test_topic_strategy_differs_from_semantic` |
| `topic` 有明确、可测试的分组规则 | ✅ | `test_topic_strategy_groups_same_theme_together`（SEO/GEO 同主题聚一起）、`test_topic_strategy_is_deterministic` |
| `ungrouped` 有真实内容 | ✅ | `test_intent_strategy_ungrouped_has_real_content`、`test_ungrouped_populated_for_all_three_strategies` |
| 补 pytest 覆盖三种 strategy | ✅ | `test_group_response_contract_shape` 等覆盖 semantic/intent/topic 三者 |
| 外部依赖为可选增强，默认路径不依赖外部服务 | ✅ | 未引入任何外部依赖；`test_group_topic_does_not_require_external_provider` 验证 SDK 缺失时优雅降级 |
| `navigational` 可产出 | ✅ | `test_intent_strategy_produces_navigational_group` |

---

## 三、变更文件与提交

| 文件 | 变更 |
|---|---|
| `backend/routers/keyword_research.py` | 缺陷 1 修复：真实模型调用、真实簇分配、移除双重退款；新增 `_build_fanout_prompt` / `_parse_fanout_items` / `_looks_like_question` |
| `backend/services/keyword_research_service.py` | 缺陷 2 修复：`_group_by_intent` / `_group_by_semantic` / `_group_by_topic` 三分支 + 语义网络加载 + 核心词提取 |
| `backend/mcp_integration/tools/keyword_research.py` | 附带修复：`total_groups` 取实际组数 |
| `backend/tests/unit/test_keyword_domain_preexisting_bugs.py` | 新增 21 条 pytest（覆盖两个缺陷全部验收项） |

**两个缺陷分两个 commit**，各自带 pytest。

---

## 四、测试执行记录

```
$ backend/venv/bin/python -m pytest tests/unit/test_keyword_domain_preexisting_bugs.py -q
21 passed, 1 warning in 2.19s

$ backend/venv/bin/python -m pytest tests/unit tests/api -q --ignore=tests/unit/test_qa1016_quota_refund.py
612 passed, 32 skipped, 3 warnings in 26.09s
```

**回归有效性自检**（把被测模块临时还原为修复前实现，确认测试确实失败）：

| 还原的缺陷 | 结果 |
|---|---|
| fanout 硬编码桩 + 恒等 `clusters[0]` | `test_fanout_calls_real_model_not_hardcoded_stub` **FAILED** ✅ 成功捕获 |
| fanout 端点内手动 `quota.refund()`（双重退款） | `test_fanout_error_path_refunds_quota_exactly_once` **FAILED** ✅ 成功捕获 |
| `topic` 与 `semantic` 走同一 else 分支 | `test_topic_strategy_differs_from_semantic` **FAILED** ✅ 成功捕获 |

### 已知环境噪音（非本卡引入，未处理）

1. `tests/unit/test_qa1016_quota_refund.py` **收集期 SyntaxError**（`await` 在非 async 函数内）
   —— 该文件当前处于**暂存区**（`git diff --cached` 可见），是**并发 worker 正在进行的 R1 配额修复**的未完成改动，
   与本卡无关，故上表回归运行以 `--ignore` 排除该文件。
2. 本机 Redis 未启动 → 配额引擎降级内存；本分支的 `quota_engine.refund()` 仍按 `self.redis_enabled` 走 Redis 路径
   → 退款丢失。**这是 R1 修复（commit `59ffa3d9`，位于另一分支 `fix/qa-rework-2026-10-17`）未合入本分支所致**，
   同样非本卡引入。本卡测试用 `memory_quota_backend` fixture 显式固定内存后端，
   使断言只针对「退款次数」语义，不受该噪音影响。
3. `mcp_integration/__init__.py` 连带导入 mcp server 时报 `'Server' object has no attribute 'list_tools'`
   （当前 mcp SDK 版本问题）→ 本卡 MCP 测试改用 `importlib` 按文件路径加载目标模块，绕开包初始化。

---

## 五、遗留与建议（不在本卡范围）

1. **fanout 前端尚未接线**：`frontend/src/views/SEO/Keywords.vue:692` 仍是
   `// TODO(product): 调用 fanout API`；本卡修复的是后端真实能力，前端接入需另开卡片。
2. **`/expand` 端点同样的双重退款**：`backend/routers/keyword_research.py:115`
   （本卡按「不顺带改其他关键词逻辑」未动，建议单独修复）。
3. **桩实现期间的配额补偿**：见 §1.4，需产品决策补偿范围与额度。
4. **`group` 结果 `ungrouped` 与前端类型不一致**：前端 `KeywordGroupResult` 声明的是
   `uncategorized: string[]`，后端返回 `ungrouped`（前端目前无消费点，属既存偏差）。
5. **模型管理器启动期未初始化**：`initialize_model_manager()` 在 `backend/` 内**无调用点**
   （仅 `routers/ai_models.py` 的 `get_initialized_manager` 依赖里惰性 `manager.initialize()`）。
   即：若用户未先访问过 `/api/v1/ai/models` 相关端点，模型适配器可能尚未加载，
   此时 fanout 会返回 503「暂无可用的AI模型」。此为**全仓 AI 链路的既存行为**
   （`routers/ai_generation.py` 同此），非本卡引入；如需在应用启动时统一初始化，
   建议另开卡片处理。


---

> **归档说明（2026-11-09 编排方补注）**
> 本文档为 2026-10-25 的实证记录，**描述的是当时的状态**。
> 相关代码在 develop 上已被后续实现超越（例如 `backend/routers/citation_tracker.py` 的
> Jina key 读取已改为 `getattr(settings, "JINA_READER_API_KEY", None)`，
> 旧的 `get_jina_reader_api_key` helper 已不存在）。
> ⛔ 文中出现的函数名/接口形状/行号**不得作为现状依据**，仅作历史决策依据。
