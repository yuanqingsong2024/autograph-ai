# OS-02 · OpenSEO 关键词能力 ↔ Autograph Keyword API 字段映射表

> **⚠️ 归档说明（编排方 2026-11-13 复核后补）**
>
> **本文件是 2026-10-25 的历史快照。映射表主体经复核仍准确，但「代码事实」类断言只对基准 SHA `e5676292` 成立。**
>
> 复核结论（编排方 2026-11-13 00:0x 实跑，权威解释器 `backend/venv/bin/python`）：
> - **路由清单 13/13 逐字全对**：以只读脚本导出 `keyword_research`（prefix `/api/v1/keywords`）7 端点 + `seo_keywords`（prefix `/api/v1/seo/keywords`）6 端点，与本报告 §2.0 完全一致。
> - **请求模型字段全对**：`KeywordExpandRequest(seed_keyword, max_results=50, language='zh')`、`KeywordDifficultyRequest(keyword, target_url=None)`、`KeywordGroupRequest(keywords, strategy='semantic')`、`KeywordReportRequest(seed_keyword, max_keywords=100)`、`KeywordCompareRequest(keywords)`、`FanoutRequest(seed_keyword, clusters, existing_questions, max_per_cluster=3)`、`FanoutItem(cluster, text, source='ai_inferred', verified=False)` —— 与本报告 §2.1 起各表一致。
> - **响应键全对**：`expand_keywords` 当前实际返回 `seed_keyword / timestamp / keywords / categories / intent_distribution`，与本报告 §2.1 响应表一致。
> - ⚠️ **已失效的一条**（本报告 §2.3 如实记录的「`strategy="topic"` 与 `"semantic"` 实现完全相同、主题聚类未真正实现」）**已被后续实现超越** —— 现 `keyword_research_service.py` 有 `strategy == "topic"` 独立分支（见 `t_ac33a82e` 修复）。**该条不得再作为现状缺陷引用。**
> - ⚠️ 行号已随 P1b（关键词组织归属与额度）/ P2（`services.*` 收敛）重构漂移，**行号仅对基准 SHA 有效**。
> - OpenSEO 侧 tool 名与字段名（[源码] 级，2026-10-25 拉取 MIT 仓 `main`）**上游仍在活跃推送**（最近 2026-11-11），但真值字段仍为 **[待实测]**（无 key 未取得任何真实响应体）。

- **日期**：2026-10-25
- **执行人**：backend（autograph.ai 后端角色）
- **仓库**：`/Volumes/software/new-code/autograph.ai`
- **分支**：`research/openseo-mcp-2026-10-25`（基于 `develop` tip `e5676292`；OS-01 报告 commit `6e7ab4a9` 之上）
- **关联卡**：`t_bf872192`（OS-02）；上游兄弟卡 OS-01 `t_11b787e3`；下游 OS-04 `t_18150c99`
- **探针时间**（UTC）：2026-10-25 12:30 – 12:58

---

## 0. 一句话结论

**Autograph 侧字段已 100% 代码实证**（路由清单 + Pydantic 模型字段 + service 实际返回键，全部经只读脚本导出核对）；
**OpenSEO 侧字段亦已达「源码级实证」**（直接读取 MIT 开源仓库 `every-app/open-seo` 的 MCP tool 定义源码，取得真实 tool 名与真实字段名）；
**但两者之间的「运行态字段取值」仍受阻于鉴权**：`research_keywords` 的中文/英文种子探针均返回 HTTP 401（无 `OPENSEO_API_KEY`），
因此本报告**不含任何 volume / difficulty / CPC / intent 的实际数值**，所有此类字段一律标注「**待授权后实测**」。
映射表本身（字段名、语义、转换规则、缺字段处理）**已可交付**，不因 auth blocker 降级。

---

## 1. 实证方法与证据等级（重要：请先读这一节）

本报告严格区分三种证据等级，正文每条结论都带标记：

| 标记 | 含义 | 证据来源 |
|---|---|---|
| **[代码]** | Autograph 侧**运行时可复现**的事实 | `backend/routers/*.py`、`backend/services/*.py`、`backend/models/db_models.py` 源码；并用 `backend/venv/bin/python` 只读脚本导出 Pydantic 字段与路由清单核对（脚本见 §7.1，**未修改任何业务代码**） |
| **[源码]** | OpenSEO 侧**源码级事实** | MIT 开源仓库 `github.com/every-app/open-seo` `main` 分支的真实 MCP tool 定义源码（`src/server/mcp/tools/*.ts`、`src/types/keywords.ts`），2026-10-25 拉取 |
| **[文档]** | OpenSEO 侧**公开文档**陈述 | `https://openseo.so/docs/mcp`、`https://openseo.so/features/keyword-research`、官方 tool `description` 文本 |
| **[待实测]** | 需有效 API key 才能确认真实取值 | — |

> ⚠️ 关键区分：**[源码]** 给出的是 OpenSEO tool 的**输入/输出 schema 与字段名**（可当 API 契约用），
> 与 OS-01 结论一致——**这些不等于本环境已成功调用过该 tool**。真实响应体的**数值**仍为 **[待实测]**。
> 严禁把 [源码]/[文档] 的字段名直接写成「Autograph 已实现能力」。

---

## 2. Autograph 侧真实字段表（[代码] 实证）

### 2.0 路由清单（脚本导出，非人工誊抄）

```
### ROUTES keyword_research (prefix=/api/v1/keywords)
  - POST   /api/v1/keywords/expand            response_model=dict
  - POST   /api/v1/keywords/difficulty        response_model=dict
  - POST   /api/v1/keywords/group             response_model=dict
  - POST   /api/v1/keywords/report            response_model=dict
  - GET    /api/v1/keywords/suggest           response_model=dict
  - POST   /api/v1/keywords/compare           response_model=dict
  - POST   /api/v1/keywords/questions/fanout  response_model=dict

### ROUTES seo_keywords (prefix=/api/v1/seo/keywords)
  - GET    /api/v1/seo/keywords/discover       response_model=BaseResponse
  - GET    /api/v1/seo/keywords/research       response_model=BaseResponse
  - GET    /api/v1/seo/keywords/track          response_model=BaseResponse
  - POST   /api/v1/seo/keywords/track          response_model=BaseResponse
  - DELETE /api/v1/seo/keywords/track/{keyword_id}  response_model=BaseResponse
  - GET    /api/v1/seo/keywords/suggestions    response_model=BaseResponse
```

统一响应包装（[代码]）：
- `keyword_research.py` 全部端点 → `{"success": true, "data": {...}}`（`response_model=dict`，**无强类型响应模型**）
- `seo_keywords.py` 全部端点 → `BaseResponse`（`backend/models/schemas.py`）：
  `success: bool = True`、`message: str = "操作成功"`、`data: Optional[Any] = None`

> ⚠️ **重要事实（[代码]）**：`/api/v1/keywords/*` 全部使用 `response_model=dict`，
> 即**响应无 Pydantic 契约校验**。下表的「响应字段」是 service 层**实际构造的 dict 键**，
> 但不存在模型约束，字段增删不会在 OpenAPI 里暴露——这是 Phase 2 接 provider 时的**既有技术债**。

---

### 2.1 `POST /api/v1/keywords/expand`

**请求模型**：`KeywordExpandRequest`（`backend/routers/keyword_research.py:35`）

| 字段 | 类型 | 约束 / 默认 | 语义 |
|---|---|---|---|
| `seed_keyword` | `str` | 必填，`min_length=1`, `max_length=100` | 种子关键词 |
| `max_results` | `int` | 默认 `50`，`ge=1`, `le=200` | 最大返回关键词数 |
| `language` | `str` | 默认 `"zh"`，`pattern=^(zh\|en)$` | 语言（**仅二值**） |

**响应** `data`（[代码] `services/keyword_research_service.py:37-148` + `routers/keyword_research.py:94-113`）：

| 字段 | 类型 | 语义 | 来源 |
|---|---|---|---|
| `seed_keyword` | `str` | 回显种子词 | service |
| `timestamp` | `str`(ISO) | 扩展发生时间 | service |
| `keywords` | `List[str]` | 扩展后关键词全集（去重后截断至 `max_results`） | service |
| `categories` | `Dict[str, List[str]]` | 四分类：`exact_match` / `related` / `long_tail` / `question`；每类截断至 `max_results//4` | service（**规则判定**：含 `?` 或以「如何/怎么/什么/为什么/哪个」开头 → question；词数>3 或长度>15 → long_tail；否则 related） |
| `intent_distribution` | `Dict[str, float]` | `informational` / `navigational` / `long_tail` / `related` 四个**百分比**（合计≤100%） | service。⚠️ **这是分类桶的占比，不是搜索意图**：`informational` = question 桶占比，`navigational` = exact_match 桶占比 |
| `question_clusters` | `List[Dict]` | 问题意图簇：`{cluster, label, questions: [{text, source}]}` | `services/question_clusters.py`（F10） |
| `question_stats` | `Dict` | `{total, rule_expansion_count, ai_inferred_count, cluster_rule_version:"v1"}` | router 组装 |

> ❌ **本接口不返回** `search_volume` / `cpc` / `difficulty` / `intent`（逐词标签）——**无任何一个**。

---

### 2.2 `POST /api/v1/keywords/difficulty`

**请求模型**：`KeywordDifficultyRequest`（`keyword_research.py:42`）

| 字段 | 类型 | 约束 / 默认 | 语义 |
|---|---|---|---|
| `keyword` | `str` | 必填 | 待分析关键词 |
| `target_url` | `Optional[str]` | 默认 `None` | 描述为「竞争对手 URL」 |

> ⚠️ **代码事实**：`target_url` 被 service 接收但**函数体内从未使用**（`keyword_research_service.py:273-356` 无任何引用）→ 当前**无效参数**。

**响应** `data`（[代码] `keyword_research_service.py:288-356`）：

| 字段 | 类型 | 语义 |
|---|---|---|
| `keyword` | `str` | 被分析词 |
| `difficulty_score` | `int \| None` | 0–100 综合难度；**拿不到 SERP 时为 `None`**（QA-1016 BUG-008：不得输出 0 分/极易） |
| `difficulty_level` | `str` | 五档中文分档：`极易` / `较易` / `中等` / `困难` / `极难`（阈值 20/40/60/80）；无数据时为 `"未知"` |
| `data_available` | `bool` | 是否拿到真实 SERP 数据（`False` ⇒ 上两项不可信） |
| `factors` | `Dict` | `{result_count, top_domain_authority, top_page_seo_score, ads_count, shopping_count}` |
| `recommendations` | `List[str]` | 行动建议（按分数阈值生成） |
| `analyzed_at` | `str`(ISO) | 分析时间 |
| `message` | `str` | **仅当无 SERP 数据时出现**：「未获取到搜索结果数据，无法评估难度」 |
| `error` | `str` | **仅当抛异常时出现** |

**评分公式（[代码] `:333-337`）**：`difficulty_score = min(100, result_count*0.5 + top_domain_authority*0.3 + top_page_seo_score*0.2)`

**启发式子项（[代码]）**：
- `top_domain_authority`：按域名关键词表**启发式打分**（wiki/gov/edu=90；baidu/google/amazon/microsoft=85；news/blog/forum=50；其余=40）后取均值
- `top_page_seo_score`：URL 启发式（基础 50 + len<50 加 10 + https 加 10）
- `ads_count` / `shopping_count`：**初始化为 0 且从未被赋值** → 恒为 0（占位字段）
- `result_count`：取到的 SERP 条数（上限 10）

> ⚠️ **这是启发式自研分，不是任何第三方 KD**。与 OpenSEO 的 DataForSEO Labs KD **量纲相同（0-100）但算法完全不同**，语义上**不可互换**。

---

### 2.3 `POST /api/v1/keywords/group`

**请求模型**：`KeywordGroupRequest`（`keyword_research.py:48`）

| 字段 | 类型 | 约束 / 默认 | 语义 |
|---|---|---|---|
| `keywords` | `List[str]` | 必填，`max_length=500` | 待分组关键词 |
| `strategy` | `str` | 默认 `"semantic"`，`pattern=^(semantic\|intent\|topic)$` | 分组策略 |

**响应** `data`（[代码] `keyword_research_service.py:435-507`）：

| 字段 | 类型 | 语义 |
|---|---|---|
| `groups` | `List[{name, keywords: List[str], count: int}]` | 分组结果 |
| `ungrouped` | `List[str]` | 未分组项（**实际恒为空列表**——代码从未 append） |

**分组语义（[代码]）**：
- `strategy="intent"` → 组名取自 `informational` / `navigational` / `transactional` / `commercial`，**按关键词字面模式匹配**（如「如何/教程/how to」→ informational；「购买/价格/buy」→ transactional；「对比/评测/best/vs」→ commercial）；`navigational` 模式列表**为空**（注释「通常是品牌词」），故 navigational 组永不产生
- `strategy="semantic"` **或 `"topic"`** → 走同一 else 分支，产出 `主关键词`（前 10 个）与 `长尾关键词`（长度>10）
  > ⚠️ **代码事实**：`strategy="topic"` 与 `"semantic"` **实现完全相同**，主题聚类**未真正实现**

---

### 2.4 `GET /api/v1/keywords/suggest`

**入参**（Query，非请求体）：`q: str`（必填，`min_length=2`）、`limit: int`（默认 `10`，`ge=1`, `le=20`）

**响应** `data`：[代码] `{suggestions: List[str], count: int}`

> ⚠️ 实现复用 `expand_keywords` 后按 `startswith(q)` 过滤（`keyword_research.py:229-232`），`language` 硬编码 `"zh"`。

---

### 2.5 `POST /api/v1/keywords/compare`

**请求模型**：`KeywordCompareRequest`（`keyword_research.py:60`）：`keywords: List[str]`（必填，`max_length=10`）

**响应** `data`（[代码] `keyword_research.py:266-291`）：

| 字段 | 类型 | 语义 |
|---|---|---|
| `keywords` | `List[Dict]` | 每个词的完整 difficulty 结果（同 §2.2 结构） |
| `summary.easiest` | `str \| None` | 最易词（按 `difficulty_score` 升序首项） |
| `summary.hardest` | `str \| None` | 最难词 |
| `summary.average_difficulty` | `float \| None` | 平均难度（**仅统计 `difficulty_score` 非 None 的词**，QA-1016 BUG-008） |

> ⚠️ **语义边界**：Autograph 的 `compare` 是**对「自己提供的词」做难度排序**，
> **不是**竞品 SERP 对比。OpenSEO 的 `find_serp_competitors` 是**竞品域在 SERP 的可见度**——两者不可直接对齐。

---

### 2.6 `POST /api/v1/keywords/report`

**请求模型**：`KeywordReportRequest`（`keyword_research.py:54`）：`seed_keyword: str`（必填）、`max_keywords: int`（默认 `100`，`ge=10`, `le=500`）

**响应** `data`（[代码] `keyword_research_service.py:509-599`）：

| 字段 | 类型 | 语义 |
|---|---|---|
| `seed_keyword` | `str` | 种子词 |
| `generated_at` | `str`(ISO) | 生成时间 |
| `overview` | `Dict` | `{total_keywords: int, intent_distribution: Dict[str,float], categories: Dict[str,int]}`（categories 为**各类计数**） |
| `keywords` | `List[str]` | 扩展词全集（**纯字符串，无逐词指标**） |
| `difficulty_analysis` | `Dict` | `{average_difficulty: float, level: str, keywords_by_difficulty: {档位: [词]}}`；**无有效难度数据时为 `{}`** |
| `groups` | `Dict` | 同 §2.3 的 `{groups, ungrouped}`（固定用 `semantic` 策略） |

> ⚠️ 报告只对**前 20 个**扩展词做难度分析（`:554-556`）。

---

### 2.7 `POST /api/v1/keywords/questions/fanout`

**请求模型**：`FanoutRequest`（`keyword_research.py:303`）

| 字段 | 类型 | 约束 / 默认 | 语义 |
|---|---|---|---|
| `seed_keyword` | `str` | 必填 | 种子词 |
| `clusters` | `List[str]` | 必填，`min_length=1` | 意图簇；**合法值**：`howto` / `definition` / `comparison` / `reason` / `cost` / `level` / `other`（非法 → 422） |
| `existing_questions` | `List[str]` | 默认 `[]` | 已有问题，用于去重 |
| `max_per_cluster` | `int` | 默认 `3`，`ge=1`, `le=5` | 每簇上限（>5 → 422） |

**响应** `data`（[代码] `:420-426`）：`{items: [{cluster, text, source, verified}], disclaimer: "由模型推测生成，未经搜索数据验证"}`
（`FanoutItem`：`cluster: str`、`text: str`、`source: str = "ai_inferred"`、`verified: bool = False`）

> 🚨 **代码事实（必须写进交接）**：`_call_ai_generation()`（`keyword_research.py:439-451`）是**硬编码桩函数**，
> 直接 `return` 4 条固定中文问题（"SEO 优化第一步做什么？"等），**未调用任何模型**。
> 连带后果：① 所有 `items[].cluster` 都被赋成 `request.clusters[0]`（`:411`）；② `verified` 恒为 `False`；
> ③ 提示词里的 `cluster_list` 实际不影响输出。**本接口当前不具备真实 AI 推测能力**。
> 扣费按 `QuotaFeature.AI_GENERATION` 计（`amount=1`），失败时 `quota.refund()`。

---

### 2.8 `/api/v1/seo/keywords/*`（`backend/routers/seo_keywords.py`）

全部 `response_model=BaseResponse`。

| 端点 | 入参 | `data` 结构 | 状态 |
|---|---|---|---|
| `GET /discover` | Query `seed_keyword`(`min_length=1`)、`limit`(默认 20, `ge=1`,`le=200`) | `{keywords: [], groups: [], provider: None}` | 🚧 **桩**：`message="关键词发现 provider 未配置"` |
| `GET /research` | Query `keyword`(`min_length=1`) | `{keyword, basic_info: None, suggestions: [], provider: None}` | 🚧 **桩** |
| `GET /track` | — | `{keywords: [{id, keyword, target_url, search_volume, current_rank, previous_rank, change, last_updated}]}` | ⚠️ `target_url` / `current_rank` / `previous_rank` / `change` / `last_updated` **恒为 `None`**（`_get_tracked_keywords:35` 硬编码）；`search_volume` 取 DB 列但**从不写入**→ 恒 `None` |
| `POST /track` | Body(`str` \| `dict`) 或 Query `keyword` / `target_url` | `{id, keyword, target_url, added_at}` | ⚠️ `target_url` **参数被接收但未持久化**（`_add_tracked_keyword:25-29` 只写 `keyword` 与 `tags="[]"`），返回值恒 `None` |
| `DELETE /track/{keyword_id}` | Path `keyword_id: int` | — | ✅ 真实删库（跨用户校验：查不到返回 `success=False`） |
| `GET /suggestions` | Query `content`(`min_length=1`)、`limit`(默认 10, `ge=1`,`le=100`) | `{suggestions: [], provider: None}` | 🚧 **桩** |

**DB 模型 `SavedKeyword`（[代码] `backend/models/db_models.py:338-376`）** — 表 `saved_keywords`：

| 列 | 类型 | 说明 |
|---|---|---|
| `id` | `Integer` PK | |
| `user_id` | `Integer` (index) | |
| `project_id` | `Integer` (index, nullable) | |
| `keyword` | `String(255)` (index) | |
| `search_volume` | `Integer` (nullable) | **已定义，API 从不写入** |
| `difficulty` | `Float` (nullable) | **已定义，API 从不写入** |
| `cpc` | `Float` (nullable) | **已定义，API 从不写入** |
| `competition` | `Float` (nullable) | **已定义，API 从不写入** |
| `intent` | `String(50)` (nullable, index) | **已定义，API 从不写入** |
| `tags` | `Text` (nullable) | JSON 字符串；当前写入恒为 `"[]"` |
| `location_code` | `String(32)` | **已定义，API 从不写入** |
| `location_name` | `String(128)` | **已定义，API 从不写入** |
| `language_code` | `String(16)` | **已定义，API 从不写入** |
| `created_at` | `DateTime` (index) | |

> 💡 **关键判断**：`saved_keywords` 的**表结构已经能承载 OpenSEO 形状的指标**（volume/difficulty/cpc/competition/intent/location/language），
> 缺的**只是写入路径与读取路径**。这意味着 Phase 2 薄适配器**不需要改表**，只需补 provider 写入 + 字段映射。
> 但**当前对外行为上，这些字段等同于「不存在」**——本报告按「未实现」计。

---

### 2.9 相邻接口（映射时需要区分，勿混）

- **`/api/v1/keywords/quick-wins/*`**（`routers/keyword_quick_wins.py`，prefix `/api/v1/keywords/quick-wins`）：
  `GET /analyze`（GSC 属性 URL + days + limit + min_impressions）、`GET /keyword/{keyword}`、`GET /top-opportunities`、`GET /by-difficulty`。
  数据源是 **Google Search Console**（不是关键词研究），识别 4–20 位「快速见效」机会。
- **`/api/v1/rank-tracking/*`**（`routers/rank_tracking.py`）：与 OpenSEO rank tracker 对位的**追踪**能力。
  `POST /rank-tracking/results`（`rank_tracking.py:375`，请求体 `GetResultsRequest{config_id, device}`）返回
  `data = {success, run_id, run_status, completed_at, device, positions[], summary}`
  （[代码] `services/rank_tracking_service.py:856-865`），其中 `positions[]` 每项
  `{keyword_id, keyword, position, position_change, found_url, is_new, is_top3, is_top10, is_top20, checked_at}`（`:841-851`）。
  配置模型 `CreateConfigRequest`：`domain, name, location_code, location_name, language_code, devices, serp_depth, schedule_interval, notes`。
  > ⚠️ `position_change` 语义：经代码核实为**与上次的差值**（`services/traffic_alert_detector.py:448`：`position_change = curr['position'] - prev['position']`；
  > `services/google_search_console.py:509` 同构），即**正数代表名次下降**；OpenSEO 的 `previousPosition` 是**上次的绝对名次**。两者语义不同（详见 §4 表 T-39）。
  > ⚠️ `position` 来源为 `serp_api_client`（DataForSEO / SerpAPI），但 `serp_api_client.py:552` 存在 `random.randint(-10, 10)` 的**模拟分支**——
  > 即位次数据在特定路径下可能是**随机模拟值**，接入 OpenSEO 时需留意口径可信度。

---

## 3. OpenSEO 侧对应能力与字段（[源码] / [文档]）

### 3.1 真实 MCP tool 名（[源码]）

来源：`github.com/every-app/open-seo` `main` → `src/server/mcp/tools/*.ts`，2026-10-25 拉取。
**这些是源码中的 `name:` 字面量，是真实 tool 标识符**（区别于 OS-01 §4.2 提到的 Agent Skill 名）。

| tool 名 | 源码文件 | 关键词相关性 | credits（[文档]/tool description） |
|---|---|---|---|
| `research_keywords` | `tools/research-keywords.ts` | ★★★ 种子扩词（含 volume/KD/CPC/competition/intent） | 是：~54/种子（默认 limit），~110（limit=500），冷门种子回退再 +40；Google Ads 覆盖国 flat ~96 |
| `get_keyword_metrics` | `tools/dataforseo-research-tools.ts:1152` | ★★★ **hydrate**：给已知词批量补指标 + 月度趋势 | 是 |
| `get_serp_results` | `tools/get-serp-results.ts` | ★★★ 实时 Google 自然结果 | 是：~5/词（depth=20），每加 10 深度 +~2.5 |
| `list_saved_keywords` | `tools/list-saved-keywords.ts` | ★★ 已保存关键词 | **否**（读 OpenSEO 库，不打 DataForSEO） |
| `save_keywords` / `remove_saved_keywords` | `tools/save-keywords.ts` / `tools/remove-saved-keywords.ts` | ★★ 写回 | 否（写项目不计费） |
| `get_rank_tracker` | `tools/get-rank-tracker.ts` | ★★ 排名追踪配置 + 最新位置 | **否** |
| `create_rank_tracker` / `add_rank_tracking_keywords` / `remove_rank_tracking_keywords` / `pin_rank_tracking_keywords` / `run_rank_tracker` / `estimate_rank_tracker_cost` | `tools/*rank-tracker*.ts` | ★ 追踪管理 | 部分计费（`run_rank_tracker`） |
| `get_ranked_keywords` | `tools/dataforseo-research-tools.ts:872` | ★★ 域/页的排名关键词（rank + volume + CPC + intent + traffic） | 是 |
| `find_serp_competitors` | `tools/dataforseo-research-tools.ts:1094` | ★★ SERP 竞品对比 | 是 |
| `get_domain_keyword_suggestions` | `tools/get-domain-keyword-suggestions.ts` | ★ 域名关键词建议 | 是 |
| `get_domain_overview` | `tools/get-domain-overview.ts` | ★ 域名自然足迹汇总 | 是 |

> 其余 tool（local SEO、site audit、backlinks、AI visibility、GSC、GA、report sharing）与本卡无关。

### 3.2 关键 tool 的输入 / 输出字段（[源码]）

#### 3.2.1 `research_keywords`（扩词）

**输入**：`projectId`、`seeds: Array<{seed, locationCode?, languageCode?, locationName?}>`（1–5 个）、`resultLimit?: 150|300|500`、
`includeClickstreamData?: boolean`（拆分 Google Ads close-variant 共享量，**credits 翻倍**）、`groupKeywords?: boolean`（是否含同义变体，默认 false）

**输出** `structuredContent.results[]`：
```
{ seed: string, ok: true, locationName?: string, rowCount: number,
  source: string, usedFallback: boolean,
  rows: [{ keyword, searchVolume, keywordDifficulty, cpc, competition, intent }] }
| { seed: string, ok: false, error: string }
```
> 字段名注意：**camelCase**（`searchVolume` / `keywordDifficulty`），与 `get_keyword_metrics` 的 **snake_case** 不一致（见 3.2.2）——这是两个 tool 的实际差异，映射时需分别处理。

#### 3.2.2 `get_keyword_metrics`（hydrate / 批量补指标）

**输入**：`projectId`、`keywords: string[]`（**1–700**）、`locationCode?`、`languageCode?`、
`includeMonthlyTrends?: boolean`（默认 true）、`includeClickstreamData?`、`sortBy?`

**输出** `structuredContent.keywords[]`（[源码] `toMcpKeywordMetricRow`, `:582-599`）：
```
{ keyword, search_volume, keyword_difficulty, main_intent, cpc, competition,
  competition_level, monthly_searches: [{ year, month, search_volume }] | null }
```
> tool description 明确：hydrate **最多 700 个**已知词；**Google Ads 数据覆盖国（如冰岛）KD 与 intent 为 null**。

#### 3.2.3 `get_serp_results`（实时 SERP）

**输入**：`projectId`、`queries: Array<{keyword, locationCode?, languageCode?, locationName?, device?: desktop|mobile}>`（1–10）、
`depth?: 10..100（10 的倍数，默认 20）`

**输出** 每 query：`{keyword, ok, items: [{type, rank, organicRank, title, url, domain, description}], locationCode, languageCode, locationName, device}`
> `rank` = 全部 SERP 元素计数（含广告、PAA）；`organicRank` = 仅自然结果位次，**与 rank tracker 位次口径一致**。

#### 3.2.4 `list_saved_keywords`（已保存关键词）

**输入**：`projectId`、`search?`、`tags?: string[]`（多标签 **ANY** 匹配）、`limit?: 50|100|250`

**输出**：
```
{ rows: [{ id: string, keyword, searchVolume, keywordDifficulty, cpc, competition, intent, tags: string[] }],
  totalCount: number,
  tags: [{ name, keywordCount }] }
```

#### 3.2.5 `get_rank_tracker`（排名追踪）

**输入**：`projectId`、`trackerId?`、`offset?`、`limit?`（有 `trackerId` 返回单配置+分页结果；无则列出全部配置）

**输出**：
- `configs[]`：`domain`、`locationCode` / `locationName`、`languageCode`、`devices`、`serpDepth`、`scheduleInterval`、`lastCheckedAt`、`lastSkipReason`、`id`
- `config` + `results: { rows[], totalCount, offset, limit, nextOffset, run: {id, lastCheckedAt, completedAt, status, errorMessage} }`
- `rows[]` 列（[源码] `:20-50`）：`trackingKeywordId`、`keyword`、`desktop.position`、`desktop.previousPosition`、
  `mobile.position`、`mobile.previousPosition`、`pinned`、`desktop.rankingUrl`（或 `mobile.rankingUrl`）、`googleSerpUrl`

#### 3.2.6 意图枚举（[源码] `src/types/keywords.ts:1-6`）

```ts
export type KeywordIntent =
  | "informational" | "commercial" | "transactional" | "navigational" | "unknown";
```
> 另有 `competition_level`（付费竞争档位，字符串枚举）、`MonthlySearch = {year, month, searchVolume}`。

### 3.3 OpenSEO 侧**完全没有**的（关键词域）

- 无「问题意图簇 / 意图簇聚类」概念（其 `keyword-clustering` 是 **Agent Skill**，非 MCP 数据字段）
- 无「难度分档」概念（只有 0–100 原始 KD）
- 无「难度可解释分解因子」
- 无「扩展来源分类（exact/related/long_tail/question）」
- 无「意图分布百分比聚合」

---

## 4. 逐字段对照表

**列含义**
- **语义**：`一致` = 可直接同名映射；`部分` = 语义相近但口径/来源不同，需转换规则；`无对应` = Autograph 侧**无该字段**（无论 API 还是 DB）
- **转换规则**：落到 Autograph 时的处理
- **缺字段处理**：一律 `null` + 置 `data_available=False` / `data_unavailable` 标记，**绝不回填假值**（Autograph 已有先例：`difficulty` 端点在无 SERP 时返回 `difficulty_score=None` + `data_available=False` + `message`，见 §2.2）

### 4.1 核心指标（`research_keywords` / `get_keyword_metrics` ↔ `/keywords/*`）

| # | OpenSEO 字段 | Autograph 字段 | 语义 | 转换规则 | 缺字段处理 |
|---|---|---|---|---|---|
| T-01 | `research_keywords.rows[].keyword` | `/keywords/expand` `data.keywords[]` | 一致 | 直传；去重 | n/a |
| T-02 | `research_keywords.rows[].searchVolume` | ❌ 无（`saved_keywords.search_volume` 列存在但 API 从不返回） | **无对应** | 若接入：`int` 月搜索量直接落 `saved_keywords.search_volume` | `null` + `data_unavailable` |
| T-03 | `research_keywords.rows[].keywordDifficulty` | `/keywords/difficulty` `data.difficulty_score` | **部分** | 量纲同为 0–100，**算法不同**（OpenSEO=DataForSEO Labs KD；Autograph=自研 SERP 启发式）。**必须分字段并存**，禁止互相覆盖 | `null` + `data_available=False` |
| T-04 | `research_keywords.rows[].cpc` | ❌ 无 | **无对应** | 落 `saved_keywords.cpc`（USD） | `null` + `data_unavailable` |
| T-05 | `research_keywords.rows[].competition` | ❌ 无 | **无对应** | 落 `saved_keywords.competition`（0–1） | `null` + `data_unavailable` |
| T-06 | `research_keywords.rows[].intent` | `/keywords/expand` `data.intent_distribution`（**仅比例**）；`/keywords/group` `strategy=intent` 的规则分组 | **部分** | OpenSEO 是 DataForSEO `main_intent` **逐词标签**；Autograph 是**关键词字面规则**推断。枚举名可对齐（informational/commercial/transactional/navigational），但**不得声称同源**；`unknown` 在 Autograph 无对应 | `null` + `intent=data_unavailable` |
| T-07 | `get_keyword_metrics` 的 `search_volume` | 同 T-02 | 无对应 | 同 T-02（snake_case → camelCase 归一） | `null` + `data_unavailable` |
| T-08 | `get_keyword_metrics` 的 `keyword_difficulty` | 同 T-03 | 部分 | 同 T-03 | `null` + `data_available=False` |
| T-09 | `get_keyword_metrics` 的 `main_intent` | 同 T-06 | 部分 | 同 T-06 | `null` + `intent=data_unavailable` |
| T-10 | `get_keyword_metrics` 的 `cpc` | ❌ 无 | 无对应 | 同 T-04 | `null` + `data_unavailable` |
| T-11 | `get_keyword_metrics` 的 `competition` | ❌ 无 | 无对应 | 同 T-05 | `null` + `data_unavailable` |
| T-12 | `get_keyword_metrics` 的 `competition_level` | ❌ 无 | 无对应 | 字符串档位，Autograph 无档位概念 | `null` + `data_unavailable` |
| T-13 | `get_keyword_metrics` 的 `monthly_searches[].{year,month,search_volume}` | ❌ 无 | 无对应 | 12 个月趋势数组；Autograph 无趋势字段 | `null` + `data_unavailable` |
| T-14 | `research_keywords` 的 `source` / `usedFallback` / `rowCount` / `ok` / `error` | ❌ 无（但 Autograph 有**同类语义**的 `data_available` / `message` / `error`） | **部分** | 复用 Autograph 现有 `data_available: bool` + `message: str` + `error: str` 契约承载 | — |
| T-15 | `locationCode` / `languageCode` / `locationName`（tool 入参级） | `/keywords/expand` `language`（仅 `zh\|en`）；`saved_keywords.location_code/location_name/language_code`（列存在但不用） | **部分** | Autograph **无地域维度**；`language` 是二值，OpenSEO 是 DataForSEO 语言码 + 国家码 + 城市名 | `null` + `data_unavailable` |
| T-16 | `includeClickstreamData` / `groupKeywords` / `resultLimit` | `max_results`（1–200） | 部分 | `resultLimit` 枚举(150/300/500) → 需 clamp 到 Autograph 上限或走独立 provider 路径 | 忽略/取默认 |

### 4.2 SERP（`get_serp_results` ↔ `/keywords/difficulty` 内部 SERP）

| # | OpenSEO 字段 | Autograph 字段 | 语义 | 转换规则 | 缺字段处理 |
|---|---|---|---|---|---|
| T-17 | `items[].rank`（含广告/PAA 的总位次） | ❌ 无（`_get_search_results` 只产出 `{url, domain}`） | **无对应** | 若接入，作为 `difficulty_score` 的**替代算法输入**（DataForSEO 视角） | `null` |
| T-18 | `items[].organicRank` | ❌ 无 | 无对应 | 与 OpenSEO rank tracker 位次同口径 | `null` |
| T-19 | `items[].type` | ❌ 无 | 无对应 | 枚举 `organic/paid/featured_snippet/local_pack/ai_overview_reference` | `null` |
| T-20 | `items[].title` | ❌ 无 | 无对应 | | `null` |
| T-21 | `items[].url` | `/keywords/difficulty` 内部消费（`factors.top_page_seo_score`），**对外不暴露** | 部分 | 可考虑新增 `serp_preview` 只读旁路 | `null` |
| T-22 | `items[].domain` | `factors.top_domain_authority`（**聚合估计值**，非逐条域名） | 部分 | OpenSEO 给真实域名，Autograph 给启发式加权分 | `null` |
| T-23 | `items[].description` | ❌ 无 | 无对应 | | `null` |
| T-24 | `queries[].device`（desktop/mobile） | ❌ 无（`/keywords/difficulty` 不区分设备） | 无对应 | | `null` |
| T-25 | `queries[].locationName`（本地 SERP） | ❌ 无 | 无对应 | | `null` |

### 4.3 已保存关键词（`list_saved_keywords` ↔ `/seo/keywords/track`）

| # | OpenSEO 字段 | Autograph 字段 | 语义 | 转换规则 | 缺字段处理 |
|---|---|---|---|---|---|
| T-26 | `rows[].id`（**string**，OpenSEO 项目内记录 id） | `/seo/keywords/track` `data.keywords[].id`（**int**，本地 `saved_keywords` 主键） | **部分** | **不可直接互换**。业务主键用 `(projectId, keyword)`；本地 id 保持自增整数 | n/a |
| T-27 | `rows[].keyword` | `data.keywords[].keyword` | 一致 | 直传 | n/a |
| T-28 | `rows[].searchVolume` | `data.keywords[].search_volume`（列存在，**恒 None**） | 部分（当前等同无对应） | 写入路径补齐后即可直传 | `null` + `data_unavailable` |
| T-29 | `rows[].keywordDifficulty` | ❌ 无对外字段（DB 有 `difficulty` 列但未用） | 无对应（当前） | 落 `saved_keywords.difficulty` | `null` + `data_unavailable` |
| T-30 | `rows[].cpc` | ❌ 无（DB `cpc` 列未用） | 无对应（当前） | 落 `saved_keywords.cpc` | `null` + `data_unavailable` |
| T-31 | `rows[].competition` | ❌ 无（DB `competition` 列未用） | 无对应（当前） | 落 `saved_keywords.competition` | `null` + `data_unavailable` |
| T-32 | `rows[].intent` | ❌ 无（DB `intent` 列未用） | 无对应（当前） | 落 `saved_keywords.intent` | `null` + `data_unavailable` |
| T-33 | `rows[].tags: string[]` | `data.keywords[].tags`（DB JSON 列，**列表接口不返回**） | 部分 | OpenSEO 是 tag **名数组**；Autograph 是 JSON 字符串。转换：`json.loads` → `List[str]` | `[]` |
| T-34 | `totalCount` | ❌ 无（Autograph 返回 `keywords` 数组长度） | 部分 | 可由 `len(keywords)` 推出；若需总数需新增字段 | — |
| T-35 | `tags[].{name, keywordCount}` | ❌ 无 | 无对应 | 分组计数，Autograph 无 | `null` |
| T-36 | `rows[].locationCode` / `languageCode` / `monthlySearches` / `createdAt` | DB 有 `location_code` / `language_code` / `created_at`（`monthlySearches` 无列） | 部分 | MCP 输出 schema 明确**省略了 timestamps 与月度趋势数组**（`list-saved-keywords.ts:10-12` 注释）→ MCP 侧本身也拿不到 | `null` |

### 4.4 排名追踪（`get_rank_tracker` ↔ `/api/v1/rank-tracking/*`）

| # | OpenSEO 字段 | Autograph 字段 | 语义 | 转换规则 | 缺字段处理 |
|---|---|---|---|---|---|
| T-37 | `rows[].keyword` | `/rank-tracking/results` `data.positions[].keyword` | 一致 | | n/a |
| T-38 | `rows[].desktop.position` / `mobile.position` | `data.positions[].position`（按 `device` 参数取） | 一致 | | n/a |
| T-39 | `rows[].desktop.previousPosition` / `mobile.previousPosition`（**上次绝对名次**） | `data.positions[].position_change`（**与上次的差值**，正数=名次下降） | **部分** | ⚠️ 口径相反：OpenSEO 给绝对名次，Autograph 给增减量。转换需历史快照做差，**禁止直接赋值** | `null` |
| T-40 | `rows[].desktop.rankingUrl` / `mobile.rankingUrl` | `data.positions[].found_url` | 一致 | | `null` |
| T-41 | `rows[].trackingKeywordId` | `data.positions[].keyword_id` | 部分 | 语义相近（都是「追踪记录 id」），但分属不同系统 | n/a |
| T-42 | `rows[].pinned` | ❌ 无 | 无对应 | Autograph 无置顶概念 | `null` |
| T-43 | `rows[].googleSerpUrl` | ❌ 无 | 无对应 | | `null` |
| T-44 | `config.domain` | `/rank-tracking/configs[].domain` | 一致 | | n/a |
| T-45 | `config.locationCode` / `locationName` | `configs[].location_code` / `location_name` | 一致 | OpenSEO locationCode 为数值码，Autograph 为字符串 | — |
| T-46 | `config.languageCode` | `configs[].language_code` | 一致 | | — |
| T-47 | `config.devices` | `configs[].devices` | 一致 | | — |
| T-48 | `config.serpDepth` | `configs[].serp_depth` | 一致 | | — |
| T-49 | `config.scheduleInterval` | `configs[].schedule_interval` | 一致 | | — |
| T-50 | `config.lastCheckedAt` / `lastSkipReason` | `positions[].checked_at`（**层级不同**） | 部分 | OpenSEO 在 config 级，Autograph 在 position 级 | `null` |
| T-51 | `run.{status, completedAt, errorMessage, id}` | `/rank-tracking/results` 的 `data.run_status` / `data.completed_at` / `data.run_id`（+ `success`/`error`） | 部分 | 语义骨架相似，粒度不同（Autograph 是扁平字段，非嵌套 `run` 对象） | `null` |

### 4.5 竞品 / 域级关键词

| # | OpenSEO 字段 | Autograph 字段 | 语义 | 转换规则 | 缺字段处理 |
|---|---|---|---|---|---|
| T-52 | `get_ranked_keywords.keywords[]`（域/页的排名词 + rank + volume + CPC + intent + traffic） | ❌ 无（Autograph 只能追踪**自己指定**的词） | 无对应 | 需新增能力，非映射 | `null` + `data_unavailable` |
| T-53 | `get_ranked_keywords.totalCount` / `target` / `scope` | ❌ 无 | 无对应 | | `null` |
| T-54 | `find_serp_competitors.competitors[]`（竞品域在 SERP 的可见度） | `/keywords/compare` `data.keywords[]` + `summary` | **部分** | ⚠️ 语义不同：Autograph compare = **自词难度排序**；OpenSEO = **竞品域可见度**。**不可互填** | `null` + `data_unavailable` |
| T-55 | `get_domain_overview` / `get_domain_keyword_suggestions` | ❌ 无 | 无对应 | 本轮不接（设计文档明确「本轮只映射，不接竞品大盘」） | `null` |

---

## 5. 明确结论：Autograph 独有 vs OpenSEO 可补强

### 5.1 Autograph **已有**、OpenSEO 关键词侧**尚无**的独有数据

| # | 独有能力 | 实证位置 | 为什么 OpenSEO 没有 |
|---|---|---|---|
| A-1 | **`difficulty_level` 五档中文启发式分档**（极易/较易/中等/困难/极难，阈值 20/40/60/80） | `keyword_research_service.py:423-433` | OpenSEO 只有 0–100 原始 KD，**无分档** |
| A-2 | **难度可解释分解** `factors{result_count, top_domain_authority, top_page_seo_score, ads_count, shopping_count}` | `:303-309` | OpenSEO 只给单一 KD 数值，**无因子分解** |
| A-3 | **问题意图簇（7 簇 + 中文 label + 规则版本号）** `question_clusters[{cluster,label,questions[{text,source}]}]`，簇 = howto/definition/comparison/reason/cost/level/other | `services/question_clusters.py:19-58` | OpenSEO 无问题聚簇数据字段（其 keyword-clustering 是 Agent Skill，非 MCP 字段） |
| A-4 | **问题来源可信度统计** `question_stats{rule_expansion_count, ai_inferred_count, cluster_rule_version:"v1"}` | `routers/keyword_research.py:103-108` | OpenSEO 无「规则 vs 推测」来源标注概念 |
| A-5 | **扩展来源四分类** `categories{exact_match, related, long_tail, question}` | `keyword_research_service.py:82-110` | OpenSEO 只有 `groupKeywords` 布尔开关（是否含同义变体），**无分类输出** |
| A-6 | **意图分布百分比** `intent_distribution`（4 类占比，合计≤100%，BUG-007 修复后口径自洽） | `:112-127` | OpenSEO 是逐词标签，**无分布聚合** |
| A-7 | **可执行行动建议** `recommendations[]`（按难度阈值生成） | `:344-350` | OpenSEO 无建议生成 |
| A-8 | **本地离线追踪库** `/seo/keywords/track` 读写本地 `saved_keywords` 表，**零 credits、零外部依赖** | `routers/seo_keywords.py:23-46` | OpenSEO 的 saved keywords 存在 OpenSEO 项目里，**依赖订阅与托管端** |
| A-9 | **GSC 场景化 Quick-Win 机会识别**（4–20 位 + 展示量门槛 + 点击增量估算） | `routers/keyword_quick_wins.py` | OpenSEO 的 GSC 工具是**免费但只给原始数据**（clicks/impressions/CTR/position），无「机会分」 |
| A-10 | **中文优先的簇标签与提示词体系**（簇 label 全中文、fanout 提示词中文） | `question_clusters.py:30-57`、`keyword_research.py:357-366` | OpenSEO 关键词侧为英文语义体系 |

### 5.2 OpenSEO 可补强、Autograph **目前完全没有**的

| # | 可补强项 | OpenSEO 来源 | 对应 Autograph 缺口 |
|---|---|---|---|
| B-1 | **真实月搜索量** `searchVolume` / `search_volume` | `research_keywords` / `get_keyword_metrics` | Autograph 全链路**无任何真实 volume** |
| B-2 | **真实 CPC（USD）与付费竞争** `cpc` / `competition` / `competition_level` | 同上 | Autograph 无 |
| B-3 | **第三方 KD** `keywordDifficulty` / `keyword_difficulty`（DataForSEO Labs） | 同上 | Autograph 只有自研启发式分 |
| B-4 | **逐词搜索意图标签**（5 枚举） | `intent` / `main_intent` | Autograph 只有字面规则推断 + 4 桶占比 |
| B-5 | **12 个月搜索量趋势** `monthly_searches[{year,month,search_volume}]` | `get_keyword_metrics` | Autograph 无趋势字段 |
| B-6 | **地域维度**（国家码 / 城市名 / 本地 SERP / 本地 volume） | tool 入参 `locationCode` / `locationName` | Autograph `language` 仅 `zh\|en`，**无地域** |
| B-7 | **语言维度**（DataForSEO 语言码） | `languageCode` | Autograph 二值语言 |
| B-8 | **clickstream 精修 volume**（拆分 Google Ads close-variant 共享量） | `includeClickstreamData` | Autograph 无 |
| B-9 | **SERP 全明细**（rank / organicRank / type / title / description / 完整 url 列表） | `get_serp_results` | Autograph 只用脆弱正则解析出 `url`+`domain`，且**不暴露明细** |
| B-10 | **竞品 SERP 可见度** | `find_serp_competitors` | Autograph 无竞品视角 |
| B-11 | **域/页排名关键词大盘**（rank + traffic_estimate + url） | `get_ranked_keywords` | Autograph 无 |
| B-12 | **保存关键词的标签分组**（tag 名 + 分组计数） | `list_saved_keywords` | Autograph DB 有 `tags` 列但 API 不读写 |
| B-13 | **成本可估算**（`estimate_rank_tracker_cost`、各 tool description 内嵌 credits 单价） | — | Autograph 无 credits 成本视图 |

### 5.3 双方都有但**语义不可混用**的高危项（写给 Phase 2 的红线）

1. **`difficulty_score` vs `keywordDifficulty`**：同名不同源。**禁止**用一个覆盖另一个。
2. **`intent` vs `intent_distribution`**：一为逐词模型标签，一为分类桶占比。**禁止**把 `intent_distribution.informational` 当作某词的 intent。
   （附带坑：Autograph 的 `navigational` = `exact_match` 桶占比，而 `exact_match` 只是「与种子词完全相等」，**与搜索意图无关**。）
3. **`position_change` vs `previousPosition`**：差值 vs 绝对名次。
4. **Autograph `difficulty_level`（启发式分档）vs OpenSEO `competition_level`（付费竞争档位）**：名字相近、含义无关。
5. **OpenSEO `main_intent` 覆盖 `unknown`**（Google Ads 覆盖国 KD/intent 为 null），Autograph 无对应 null 语义 → 必须走 `null + data_unavailable`。
6. **OpenSEO `rank` vs `organicRank`**：前者含广告/PAA，后者仅自然位次；Autograph 的 `position` 是自然位次口径 → **对 `organicRank`，不是 `rank`**。
7. **OpenSEO `list_saved_keywords` 明确省略时间戳与月度趋势**（源码注释），不可假设 MCP 侧能拿到 `createdAt`。

---

## 6. 探针记录

### 6.1 环境（只查有无，不打印值）

```
OPENSEO_API_KEY    = missing
DATAFORSEO_API_KEY = missing
```
（`.env*` 未读取内容、未修改；与 OS-01 结论一致。）

### 6.2 中文种子探针 — **跳过，原因 = auth blocker（见 OS-01）**

```http
POST https://app.openseo.so/mcp
Content-Type: application/json
Accept: application/json, text/event-stream

{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"research_keywords","arguments":{"projectId":"probe","seeds":[{"seed":"GEO 内容优化"}]}}}
```
实测响应（2026-10-25 12:57:25 UTC）：
```
HTTP/2 401
content-length: 0
www-authenticate: Bearer realm="OAuth", resource_metadata="https://app.openseo.so/.well-known/oauth-protected-resource/mcp", scope="mcp"
server: cloudflare
```
→ 请求在**鉴权网关层**被拦截，`tools/call` **从未进入 tool 逻辑**，更未消耗 credits。
**结果：无任何 volume / difficulty / CPC / intent 数值。**

### 6.3 英文种子探针 — **跳过，原因 = auth blocker（见 OS-01）**

同一请求体，种子改为 `"seo content optimization"`（2026-10-25 12:57:25 UTC）：
```
HTTP/2 401
content-length: 0
www-authenticate: Bearer realm="OAuth", ... scope="mcp"
```
→ 同上，被鉴权层拦截，**无任何数值**。

### 6.4 协议层复核（与 OS-01 §2 一致，本轮独立复现）

| 探针 | 结果 |
|---|---|
| `initialize`（无鉴权） | `HTTP/2 401`，`content-length: 0`，`www-authenticate: Bearer realm="OAuth" ... scope="mcp"` |
| `tools/list`（无鉴权） | `HTTP/2 401`，同上 |
| `tools/call research_keywords`（中文种子） | `HTTP/2 401`，同上 |
| `tools/call research_keywords`（英文种子） | `HTTP/2 401`，同上 |

> 四次探针**全部在鉴权层被拒**，未触发任何计费逻辑、未产生任何数据副作用。

### 6.5 无需鉴权即可确证的部分（**已保留**）

以下内容**不依赖授权**，本卡已全部完成并可直接用于 Phase 2：
1. **Autograph 侧全部字段**（§2）——代码实证，且经只读脚本导出核对；
2. **OpenSEO 侧 tool 名与字段名**（§3）——**源码级实证**（MIT 开源仓库 `main` 分支真实 tool 定义），非营销页反推；
3. **逐字段对照表与转换规则**（§4）——纯映射设计，无需凭据；
4. **中英种子差异结论**：**当前无法给出**（无任何一侧的真实数据可比）。设计文档 §3 提出的「中英差异 / 空值策略」验证点，仍属 **[待实测]**，须待 key 到位后补做。

---

## 7. 复现材料

### 7.1 Autograph 侧只读导出脚本

`/Users/yuanqingsong/.hermes/profiles/backend/cache/scratch/os02_dump_models.py`（**仓库外**，不落业务代码）：
导入 `keyword_research` / `seo_keywords` 路由模块，遍历 `model_fields` 与 `router.routes` 打印请求模型字段、约束与路由清单。执行方式：

```bash
cd /Volumes/software/new-code/autograph.ai
backend/venv/bin/python /Users/yuanqingsong/.hermes/profiles/backend/cache/scratch/os02_dump_models.py
```
输出即 §2.0 / §2.1–2.8 的字段表（本文档表格为该输出的整理，未增删字段）。

### 7.2 OpenSEO 侧源码取证

```bash
# 工具清单
curl -sS 'https://api.github.com/repos/every-app/open-seo/git/trees/main?recursive=1' | jq -r '.tree[].path' | grep '^src/server/mcp/tools/'
# 单个 tool 定义
curl -sS https://raw.githubusercontent.com/every-app/open-seo/main/src/server/mcp/tools/research-keywords.ts
curl -sS https://raw.githubusercontent.com/every-app/open-seo/main/src/server/mcp/tools/dataforseo-research-tools.ts
curl -sS https://raw.githubusercontent.com/every-app/open-seo/main/src/server/mcp/tools/list-saved-keywords.ts
curl -sS https://raw.githubusercontent.com/every-app/open-seo/main/src/server/mcp/tools/get-serp-results.ts
curl -sS https://raw.githubusercontent.com/every-app/open-seo/main/src/server/mcp/tools/get-rank-tracker.ts
# 意图枚举与类型
curl -sS https://raw.githubusercontent.com/every-app/open-seo/main/src/types/keywords.ts
```

### 7.3 拿到 key 后的续跑（**不要写入仓库或 `.env*`**）

```bash
export OPENSEO_API_KEY='<oseo_...>'    # 仅本地 shell，勿提交
# 先 list_tools 拿到真实 tool 清单与 schema，再对中英种子各跑一轮：
#   research_keywords（中文种子）/ research_keywords（英文种子）
#   get_keyword_metrics（对上一轮 rows 的 keyword 回灌）
#   get_serp_results（中文种子）
#   list_saved_keywords（空项目即可，验证 rows 形状）
#   get_rank_tracker（无 trackerId 时验证 configs 形状）
```

---

## 8. 结论与对 OS-04 的交接

1. **字段映射表已交付**（§4，55 条逐字段对照），Autograph 侧 100% 代码实证，OpenSEO 侧源码级实证。
2. **中英种子实时对比**：`[待实测]`，原因是 auth blocker（见 OS-01 `t_11b787e3`），非本卡可解。**本卡未因鉴权而 block**。
3. **对 OS-04 go/no-go 的输入**：
   - 关键词侧**字段层面**已无「无法映射」的障碍——**缺口全部是「Autograph 还没有这些字段」，不是「字段对不上」**；
   - 但**产品形态缺口是硬的**：Autograph 现有关键词响应**完全没有指标通道**（volume/CPC/KD/intent/trends 一个都没有），
     Phase 2 至少要新增「逐词指标对象」+ provider 开关，工作量**大于**设计文档 §4「薄适配器」的乐观估计；
   - **现有 `difficulty_score`（启发式）与 OpenSEO KD 是两套东西**，接入时**必须并列而非替换**——替换会改变现有前端语义与用户已依赖的 `difficulty_level` 分档；
   - **`/api/v1/seo/keywords/*` 四个端点是 provider 未配置的桩**（`message="… provider 未配置"`），Phase 2 正是它们的**天然挂载点**；
   - `saved_keywords` **表结构已具备** OpenSEO 形状的指标列，**不需要改表**，但需要补写入/读取路径与 `tags` 暴露；
   - **`/api/v1/keywords/questions/fanout` 当前是硬编码桩**（`_call_ai_generation` 返回 4 条固定中文问题），
     任何关于「AI 推测追问」的产品叙述在修好它之前都不成立——**这是本卡发现的、与 OpenSEO 无关但同属关键词域的既有缺陷**，建议单开修复卡；
   - **`strategy="topic"` 与 `"semantic"` 实现等价**（主题聚类未实现），同样是既有缺陷；
   - credits 成本：关键词类探针**必然计费**（`research_keywords` ~54 credits/种子、`get_serp_results` ~5 credits/词、
     `get_keyword_metrics` 计费），而 `list_saved_keywords` / `get_rank_tracker` **免费**——**Phase 2 建议把「读已保存数据 + 读追踪」作为零成本切入点**。

---

## 9. 声明

- ✅ **未修改任何 `.env*`**；未打印、未落盘任何密钥；本轮全部探针**未使用任何真实凭据**（`OPENSEO_API_KEY` 环境变量为 missing）。
- ✅ **未编造任何 volume / difficulty / CPC / intent 数值**：所有此类字段在文中一律标注 **[待实测]**，并给出 `null + data_unavailable` 缺字段处理规则。
- ✅ **未把 OpenSEO 字段写成 Autograph 已实现能力**：每个「Autograph 侧字段」均标注代码位置，桩端点与恒 `None` 字段已逐条点名。
- ✅ **只读分析，未改业务代码**：唯一新增文件是本报告（`docs/handoff/from-lingxiao/`）；验证脚本写在仓库外的 scratch 目录。
- ✅ 未 fork、未整仓合并、未 push、未 merge；仅在 `research/openseo-mcp-2026-10-25` 分支新增本报告并 commit。
- ✅ **未因鉴权而 block 整卡**；MCP 侧数值部分已如实标为待授权后实测。
- ✅ 未混淆三种评分：关键词难度（Autograph 启发式）≠ OpenSEO KD ≠ AI Visibility 分数（本卡未涉及 AI Visibility，见 OS-03）。

---

> **归档说明（2026-11-09 编排方补注）**
> 本文档为 2026-10-25 的实证记录，**描述的是当时的状态**。
> 相关代码在 develop 上已被后续实现超越（例如 `backend/routers/citation_tracker.py` 的
> Jina key 读取已改为 `getattr(settings, "JINA_READER_API_KEY", None)`，
> 旧的 `get_jina_reader_api_key` helper 已不存在）。
> ⛔ 文中出现的函数名/接口形状/行号**不得作为现状依据**，仅作历史决策依据。
