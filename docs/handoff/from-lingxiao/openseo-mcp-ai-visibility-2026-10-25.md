# OS-03 · OpenSEO AI Visibility ↔ Autograph Citability / Citation 语义对照与中文 GEO 结论

> **⚠️ 归档说明（编排方 2026-11-13 复核后补）**
>
> **本文件是 2026-10-25 的历史快照。核心结论（各能力「是否可混用」全为「否」）经复核仍成立。**
>
> 复核结论（编排方 2026-11-13 00:0x 实跑）：
> - **语义对照表的「否」判定不受后续实现影响**：其依据是**测量对象 / 采集主体 / 分母 / 失败语义**四层结构性差异（OpenSEO AI Visibility 采集 AI 答案里的链接 vs Autograph 网页检索命中 / observe），**不是**随实现漂移的字段清单。
> - ⚠️ **ACP-02（`727d85fb`，2026-11-04）改了 citation 域的档位行为**：免费档 `/citation/check` 强制单平台（默认 perplexity），新增 `platforms` 请求字段与 `total_platforms_checked / effective_platforms / tier_applied` 响应字段，未知平台由「静默回落豆包」改为 **400 `UnknownCitationPlatformError`**。
>   ⇒ 这改变了**平台覆盖范围与错误语义**，但**未改变测量对象**（仍是「网页检索命中」），故**「不可混用」结论不受影响**；ACP-02 的平台维度收窄只会**加强**该结论。
> - 现状回归（worktree `@ develop 566e3d00`，`env -u PYTHONPATH -u VIRTUAL_ENV` + 主仓 venv）：`test_citation_verify_api.py` / `test_citation_observation.py` / `test_citation_single_platform_free.py` / `test_citation_single_platform.py` ⇒ **41 passed / 0 failed**。
> - ⚠️ 本报告提到的 `backend/tests/api/test_citation_check_api.py` **已被重命名为 `test_citation_verify_api.py`**（38 → 现文件用例数已变），复跑时勿按旧名取文件。
> - ⚠️ 行号仅对基准 SHA `6e7ab4a9` 有效。

- **日期**：2026-10-25
- **执行人**：qa（autograph.ai QA 角色）
- **关联卡**：`t_50265dd3`（OS-03）；兄弟卡 `t_11b787e3`（OS-01 鉴权）、下游 `t_18150c99`（OS-04 终态报告）
- **仓库 / 分支**：`/Volumes/software/new-code/autograph.ai` @ `research/openseo-mcp-2026-10-25`
- **起点 SHA**：`6e7ab4a9`（OS-01 报告提交点，= develop tip `e5676292` + OS-01 报告）
- **基准代码（只读）**：`backend/routers/geo_score.py`、`backend/routers/citation_tracker.py`、`backend/services/geo_metrics_service.py`
- **OpenSEO 侧依据**：官方文档 `https://openseo.so/docs/ai-visibility`（2026-10-25 实读）+ 上游开源仓库 `every-app/open-seo`（MIT，`main` 分支源码实读）
- **探针时间（UTC）**：2026-10-25 12:32

---

## 0. 一句话结论

**OpenSEO AI Visibility（`mentioned` / `cited`）、Autograph Citability（`score` / `grade` / `breakdown`）、Autograph Citation（`observe` 状态 / `verify` 状态）三者测量对象、单位、采集主体与失败语义全部不同，语义上不可混用、不可换算、不可互相冒充**；本轮因缺 `OPENSEO_API_KEY`（OS-01 已实证 401 auth blocker）**未取得任何 OpenSEO 实时实测数据、未烧任何 credits**，中文 GEO 结论基于**文档实证 + 上游源码实证**给出档位 **②「需 `market=zh-CN` 验证」**（不可断言中文可用，也不可断言中文不可用）。

> **三分声明（写给所有下游卡与 UI 文案）**
> **Citability `score` 是本地启发式内容质量分，不是 Appearance Rate。**
> **OpenSEO `mentioned` / `cited` 是外部 AI 答案里的品牌出现 / 站点被引事实，不是内容质量分。**
> **Citation `observe` 是网页检索启发式观察结果，代码里 `disclaimer` 明写「不代表任何 AI 产品已引用该内容」。**
> 三者互不代表、互不可换算。

---

## 1. 本轮证据来源与实测状态

### 1.1 三类证据的强度分级（本报告全篇按此标注）

| 级别 | 含义 | 本报告中的用法 |
|---|---|---|
| **A · 代码实证** | Autograph 仓库内可直接 `read` 的实现（本机可复现） | Autograph 侧一切结论 |
| **B · 文档实证** | OpenSEO 官方文档页面实读（`openseo.so/docs/*`、`openseo.so/pricing`、`openseo.so/llms.txt`） | OpenSEO 侧产品语义与成本口径 |
| **C · 上游源码实证** | 上游开源仓库 `every-app/open-seo`（MIT）`main` 分支源码实读 | 补足文档未展开的**参数级**细节（market 结构、language/location 白名单、tool 名、采集单价） |
| **D · 未实测** | 本轮**没有**真实数据，仅凭 A/B/C 推断 | 明确标注「待授权后实测」 |

> ⚠️ **本报告不含任何 `list_tools` 实证**：托管端点 `POST https://app.openseo.so/mcp` 在鉴权层即被拦截（§5 实测 401），**未取得任何 `tools/list` 响应体**。下文出现的 OpenSEO tool 名（`explore_prompt`、`research_ai_visibility_prompts` 等）来源为 **C 级上游源码**，**不是** `list_tools` 实测结果，不可直接当作已验证的 API 契约。
> ⚠️ **B/C 级结论均为「文档/源码实证」，不是「产品行为实测」**：未经授权的推断必须以「待授权后实测」收口。

### 1.2 环境复核（只查有无，不打印值）

```
OPENSEO_API_KEY     = missing   （进程环境；未在任何 .env* 中出现）
DATAFORSEO_API_KEY  = missing   （进程环境；未在任何 .env* 中出现）
```

> **Jina key 状态更正（重要，见 §2.6）**：**进程环境**中 `JINA_READER_API_KEY` 未导出，但仓库根 `.env` **确实配置了** `JINA_READER_API_KEY`（本轮只确认「该行存在」，**未读取值、未修改文件**）。即：**不是没配 key，而是端点取不到 key**。
>
> **✅ 后续更新（BUG-01 修复后，2026-10-26）**：该 key 链路已修复（§2.6.1）。**补充两点实测事实**：① 根 `.env` 里的值实测为**占位符** `your_jina_reader_api_key_here`（非真实 key）；② 服务进程实际读的是 `backend/.env`（CWD 相对解析），**根 `.env` 根本不被服务读到**。因此「配了 key」这一前提本身不成立——需运维把**真实** key 放到服务实际会读到的位置。

### 1.3 未涉及事项（按卡约束）

- **知乎：本轮完全不涉及**。未采集、未发布，无任何知乎写操作。
- **未修改任何 `.env*`**；**未落盘任何密钥**（探针仅用无鉴权请求与占位符）；**未修改任何业务代码**；**未 fork、未 push、未 merge**。

---

## 2. 三套评分的独立小节（禁止互相冒充或换算）

### 2.1 OpenSEO AI Visibility —— 外部 AI 答案里的「品牌出现 / 站点被引」事实

- **B · 文档实证**（`https://openseo.so/docs/ai-visibility`，2026-10-25 实读）：
  - **Prompt Research**：「analyze a keyword to find the questions people ask about it, with ChatGPT's answers and cited sources. **Research currently covers US English.** The questions come from DataForSEO's dataset, built mostly from Google "People also ask" questions; **they are not logged ChatGPT prompts, and OpenSEO does not estimate how often they are asked in AI**.」
  - **Prompt Explorer**：「try one prompt in ChatGPT, or add Claude, Gemini, and Perplexity to compare answers and available citations. These are **API model answers and can differ from consumer-site answers collected by tracking**.」
  - **Prompt Tracking**：「save exact questions under topics, **select engines and a market**, then run a check or enable daily, weekly, or monthly tracking. **Editing a question's wording starts a new question**... ChatGPT and Gemini are selected by default; Google AI Overviews, Claude, and Perplexity are also supported. **Enabling tracking starts an initial check.**」
  - **Competitors and Citations**：「review saved brand mentions, competitor appearances, and cited pages... **Your brand counts as mentioned when its name or domain appears in an answer, and as cited when the answer links to your site. A failed check is not evidence that your brand was absent.**」
- **B · 文档实证**（`/docs/skills/ai-prompt-research`）：「**Prompt data covers US English only.**」「The prompts and citations come from DataForSEO's dataset, **not from answers OpenSEO collected for you**.」「**the report shows no AI search volume**」
- **B · 文档实证**（`/docs/skills/ai-visibility-audit`）：产出含「how often you are mentioned or cited, by topic and engine」；且明写「**Findings describe the prompts, engines and run you tracked. They do not measure every AI conversation, traffic or a fixed ranking.**」「**no change guarantees a mention or citation in a future answer**」
- **C · 上游源码实证**（`src/server/features/ai-visibility/services/aiVisibilityMatching.ts` L82–96）：
  - 「A brand is **mentioned** when its name or domain appears in the answer prose, and **cited** when the answer cites a page on its domain. A generic brand name can count as a mention of something else; that is accepted for simplicity.」
  - 关键实现细节：**URL / email 出现在答案正文里不算品牌提及**（`aiMentionSpans` 显式排除）；`cited` 判定基于 citation 的 domain 是否属于自有域名（`ownedAiDomain`）。
- **C · 上游源码实证**（`src/shared/ai-visibility.ts` L256–297、trend 工具描述 L356）：趋势口径是「**A cell is one prompt, engine, collection market and own-brand identity**... change is in **percentage points**」，且「**Failed and no-answer collections are coverage, never lost visibility**」「incomplete / scope_changed / no_previous / no_data 不报告变化」「**Uses no credits**」。

**语义要点**：OpenSEO 的 mention / cited 是**外部 AI 消费端答案的事实性观测**（answered 维度），分母是「已成功采集的答案单元（prompt × engine × market × brand identity）」，**失败采集不计入缺席**。

### 2.2 Autograph Citability —— 本地启发式「内容可引用性」质量分

**A · 代码实证**（`backend/routers/geo_score.py`）：

| 模型 / 端点 | 位置 | 实证内容 |
|---|---|---|
| `GEOScoreBreakdown` | L60–66 | `answerBlock: dict`、`selfContainment: dict`、`structure: dict`、`statistics: dict`、`authority: dict` —— 五个分项，**均为 dict（分项得分 + 理由）** |
| `GEOScoreResponse` | L79–88 | `url`、`score: float`、`grade: str`、`breakdown: GEOScoreBreakdown`、`suggestions: list[GEOScoreSuggestion]`、`quotable_sentences: list[str]`、`analyzed_at`、`word_count` |
| `GEOScoreSuggestion` | L69–76 | `category`、`priority`、`impact: float`、`title`、`description`、`example` |
| `POST /api/v1/geo-score/analyze` | L170 | 入参 `url` / `include_sentences` / `force_refresh` / `label`；内部 `scorer = GEOCitabilityScorer()` → `scorer.score(content=content, url=...)` |
| `POST /api/v1/geo-score/analyze/text` | L311 | 入参 `content` / `url?` / `title?` / `author_name?` / `date_modified?` / `label?` —— **粘贴正文，不抓取网页** |
| `GET /history`、`GET /compare` | L611、L647 | 本地 `CitabilityHistoryService` 落库的评分历史，来源标记 `source="citability_page"` |

**语义要点**：
- Citability 的**测量对象是「内容本身」**，不是「AI 答案里出现了什么」。它对**同一个 URL / 同一段正文**打分，**不依赖 AI 引擎、prompt、市场，也不产生任何外部出现率**。
- 评分是**本地启发式**：`GEOCitabilityScorer` 依据 Princeton / Georgia Tech / IIT Delhi 2024 类研究特征做规则计算（`geo_score.py` L179–182 docstring 自述），**不调用任何 AI 产品、不采集任何 AI 答案**。
- `grade` 是 `score` 的**档位表述**，与 `breakdown` 是**同一份计算结果的两种呈现**，二者与 `score` 内部强绑定，**不能拆开单独引用**（如「grade=A 且 breakdown.authority 低」属于误读，须以同一次 `analyze` 返回为准）。
- **不可换算**：Citability `score`（0–1 区间的本地质量分）**没有**任何公式可映射到 OpenSEO 的 mention rate / cited 率——后者分母是外部采集单元，前者分母是「一次内容评分」。**任何「score 提升 X% ⇒ 引用率提升 Y%」的表述都是编造。**

### 2.3 Autograph Citation observe / verify —— 网页检索启发式观察 + 人工核实

**A · 代码实证**（`backend/routers/citation_tracker.py`）：

| 模型 / 端点 | 位置 | 实证内容 |
|---|---|---|
| `CitationObserveRequest` | L63–68 | `content_title`、`content_url?`、`tracking_keywords: List[str]`（`min_length=1, max_length=5`） |
| `ObservationResponse` | L84–93 | `method: str = "web_search_observation"`、`provider: str = "jina_search"`、**`status: str  # observed / not_observed / error`**、`matched_by: Optional[str]  # url / title_ngram`、`confidence: Optional[str]  # high / low`、`matched_url?`、`snippet?`、`observed_at?` |
| `VerificationResponse` | L105–111 | `status: str  # unverified / user_verified / rejected`、`platform_label?`、`evidence_url?`、`evidence_note?`、`verified_at?` |
| `CitationObserveData` | L114–119 | `track_id`、`observation`、`verification`、**`disclaimer: str = "网页检索观察结果，不代表任何 AI 产品已引用该内容"`** |
| `POST /api/v1/citation/observe` | L630–738 | ① 未配 `JINA_READER_API_KEY` → **503 `OBSERVATION_PROVIDER_UNAVAILABLE`（不扣费）**；② 只取 `tracking_keywords[0]` 做**一次** Jina 检索 `https://s.jina.ai/{keyword}`；③ 匹配逻辑：先 `content_url` 归一化**精确子串匹配**（`matched_by="url"`, `confidence="high"`），否则标题 bigram 相似度（`matched_by="title_ngram"`）；④ `observation_status = "observed" if matched else "not_observed"`；⑤ 返回 `verification.status = "unverified"` 与固定 `disclaimer`；⑥ 上游超时 → **502 `OBSERVATION_PROVIDER_ERROR`**，其他异常 → **500 `OBSERVATION_FAILED`** |
| `POST /api/v1/citation/verify/{track_id}` | L741+ | 白名单 `{"unverified","user_verified","rejected"}`，非法值 **422**；**`user_verified` 必须提供 `evidence_url` 或 `evidence_note` 之一**（缺则 422）；落库 `track.verification_status` |
| `POST /api/v1/citation/verify/{track_id}/update` | L807+ | 同白名单的 query-param 变体 |
| `POST /api/v1/citation/check` | L127 | 遗留接口；观察主路径已迁 `observe` |
| 追踪任务 | L253–555 | `citation_status` ∈ `pending` / `cited` / `not_cited` / `error`；`/tracks` 支持按 `status` 过滤；`/rescan` 复扫 |

**语义要点**：
- `observe` 的 `status=observed` 含义是「**在一次网页检索结果里匹配到了你的 URL 或标题**」，**不是**「某个 AI 产品引用了你」。`disclaimer` 在**代码常量**里逐字写死了这一点（`CitationObserveData.disclaimer` 默认值 + `observe` 端点返回体两处均有）。
- `status=not_observed` 与 `status=error` **必须区分**：`error` 是链路失败（502/500），`not_observed` 是「这次检索没看到」。**二者都不能推导「没有被 AI 引用」**——与 OpenSEO 文档「A failed check is not evidence that your brand was absent」是同类语义纪律。
- `confidence` 只有 `high`（URL 精确命中）/ `low`（标题 bigram）两档，**不是概率**。
- `verify` 是**人工核实**的仲裁层，产出 `user_verified` / `rejected`，**不产生任何自动观测数据**。
- 与 OpenSEO 的 `cited` 语义**最接近但仍不同**：OpenSEO `cited` = AI 答案链接到你的站点；Autograph `observed` = 网页检索结果里出现你的 URL/标题。**观察通道不同（AI 答案 vs 通用网页检索）、匹配规则不同（域名归属 vs URL 子串/标题 bigram）**。

### 2.4 必须额外澄清的「第四类」：Autograph 自有 sampling 指标

**A · 代码实证**（`backend/services/geo_metrics_service.py` L96–118）——Autograph **自己**已有一套基于抽样采集的比率指标：

```
mention_rate         = brand_mentioned 为真 / 有效样本数
first_recommend_rate = brand_rank == 1 / 有效样本数
average_rank         = 有 rank 样本的均值
citation_rate        = has_parseable_citation 为真 / 有效样本数
fact_accuracy        = verified_fact_correct / verified_fact_total
```

配套筛选维度含 `source_type`（测试用例出现 `model_api` / `generic_web_search` 两类来源）、`provider`、`platform`、`model`；分母为「有效样本」，无效样本计入 `excluded`；`denominator == 0` 时 `value=None, measured=False`（**不编造 0%**）。

> ⚠️ **这与 OpenSEO 的 `mentioned` / `cited` 名字高度相似，但分母、采集引擎、采集时刻、判定规则均不同，**同样**不可混用或换算。**因此本卡的「三不混」在实践上要扩成**「四套口径各自独立」**：
> ① OpenSEO AI Visibility（外部 AI 答案：mentioned / cited）
> ② Autograph Citability（本地内容质量分：score / grade / breakdown）
> ③ Autograph Citation（网页检索观察 + 人工核实：observe / verify）
> ④ Autograph 自有 sampling 指标（mention_rate / citation_rate / first_recommend_rate / average_rank / fact_accuracy）

### 2.5 Autograph 自有 MCP 面的现状（避免与 OpenSEO MCP 混淆）

`backend/mcp_integration/` 存在**对外暴露**的 MCP server，工具文件为 `keyword_research.py`、`rank_tracking.py`、`site_audit.py`、`google_search_console.py`、`competitor.py` —— **不含**任何 AI Visibility / Citation 观察工具。也就是说：**Autograph 目前没有把 AI 可见性数据通过自己的 MCP 暴露出去**，OpenSEO 是该能力域的**首个候选外部数据源**（但当前阶段是 Phase 1 调研，**不是**已对接）。

### 2.6 运行期现实约束（QA 实证，发现于本轮）：`POST /api/v1/citation/observe` 当前**必然 503**

> **✅ 状态更新（2026-10-26，BUG-01 修复后）**：本节描述的缺陷**已由 backend 卡 `t_341e0f8f` 修复并合入**，端点不再恒 503。下文保留原始缺陷记录（证据链不删改），并在末尾追加「修复结果」小节。

> **这是本轮附带查出的 Autograph 侧缺陷（不属 OpenSEO 范畴，但直接影响对照结论的可用性）：Citation 观察端点即使在 `.env` 已正确配置 `JINA_READER_API_KEY` 的情况下，也会恒定返回 503 `OBSERVATION_PROVIDER_UNAVAILABLE`。**
> 本卡**不修改业务代码**（按卡约束），仅作实证记录 + 上报。

**缺陷代码（A · 代码实证）**：`backend/routers/citation_tracker.py` L648

```python
jina_key = getattr(settings, "JINA_READER_API_KEY", None) if 'settings' in dir() else None
```

**根因链（两处独立缺陷叠加）**

| # | 缺陷 | 实证 |
|---|---|---|
| ① | **`'settings' in dir()` 守卫恒为 False**。`settings` 是**模块级全局**（`citation_tracker.py` L31–35 在模块顶层 try/except 里赋值），而 Python 的 `dir()` 无参调用在**函数体内只返回局部名**（`locals()`），不含全局名 | 实测（项目 venv `backend/venv/bin/python`，3.12.11；系统 python 3.13.5 结果一致）：函数内 `dir()` 仅为 `['v']` 之类的局部名，全局名不在其中；`f1()` 仅全局引用 → `('settings' in dir()) == False` |
| ② | **即使守卫被修好，`getattr` 仍取不到值**。`backend/core/settings.py` 的 `Settings`（L24）是 pydantic `BaseSettings`，**类定义中根本没有 `JINA_READER_API_KEY` 字段**（`grep -i jina backend/core/settings.py` → 0 命中），且 `model_config` 里 `extra = "ignore"`（L254）→ `.env` 里的 `JINA_READER_API_KEY` **不会**成为 settings 属性 | 实测：`hasattr(get_settings(), 'JINA_READER_API_KEY') == False`，`getattr(...) == None`；而仓库根 `.env` 中该变量**确实存在**（本轮只确认存在，未读取值） |

**结论**：`jina_key` 恒为 `None` → 端点必然走 `raise HTTPException(503, "OBSERVATION_PROVIDER_UNAVAILABLE: 检索服务未配置")`（L649–654）分支。

**对 OS-03 / OS-04 的直接影响（重要）**

1. Autograph 侧的 Citation 观察能力**当前无法产出任何 `observed` / `not_observed` 数据**——它不是「弱信号」，而是**恒不可用**。因此 §3 对照表中 `observe` 一列的语义对照**目前只有语义、没有可用实现**。
2. 任何 Phase 2 适配器若把 `observe` 当作「现成的、可叠加的外部观测源」，会**建在一个当前恒 503 的端点上**。OS-04 的 go/no-go 与工作量评估**必须**把「修复 observe 取 key 链路」列为**前置项**（或明确把 Citation 侧排除在 Phase 2 范围外）。
3. **不改变** §3 的语义对照结论：即使端点修好，`observe`（网页检索命中）与 OpenSEO `cited`（AI 答案链接到站点）**依然不可混用**。

**建议修复方向（本卡未实施）**：把 `settings` 改为模块级常量并在 `Settings` 中补 `JINA_READER_API_KEY: Optional[str] = None` 字段（`extra="ignore"` 下必须显式声明才可读），端点内直接 `jina_key = settings.JINA_READER_API_KEY if settings else None`。**已按卡约束保持只读，未改任何业务代码。**

**同模式排查结论**：全仓 `in dir()` 模式仅 2 处业务代码命中——`citation_tracker.py` L648（**本缺陷**）与 `backend/services/brand_profile_service.py` L294。后者的 `_fallback` 是**同函数内局部变量**（同函数 `except` 块赋值），`"_fallback" in dir()` 为 True，**行为正确**，不属同类缺陷（但风格脆弱，建议后续统一为 `locals()` 显式初始化）。

#### 2.6.1 修复结果（BUG-01 · 卡 `t_341e0f8f` · 2026-10-26）

**修复内容（backend）**

| 项 | 变更 | 文件 |
|---|---|---|
| 根因 ① | 去掉 `'settings' in dir()` 恒假守卫，改用 `get_jina_reader_api_key()` 统一取 key | `backend/routers/citation_tracker.py` |
| 根因 ② | `Settings` 显式声明 `JINA_READER_API_KEY: Optional[str] = None`（`extra="ignore"` 下必须显式声明才可读） | `backend/core/settings.py` |
| 连带缺陷 ③ | **响应解析读错键**：旧代码读 `payload["results"]`，而 Jina `s.jina.ai` 的真实 JSON 形态是 `{"code":200,"data":[{...}]}` → 结果恒为空列表 → **即使拿到 key 也永远判 `not_observed`**。新增 `extract_search_results()` 兼容 `data`(list) / `data`(dict) / `results`(list) 三形态 | `backend/services/citation_matching.py` |
| 连带缺陷 ④ | **匹配逻辑重构**：旧代码把整个检索结果拼成一个大字符串再匹配，且**从不返回 `matched_url` / `snippet`**（而前端 `CitationTracker.vue` 早已在读这两个字段）。新增 `match_observation()`：逐条结果比对 URL / 标题，并回填 `matched_url` / `snippet` | `backend/services/citation_matching.py` |
| 连带缺陷 ⑤ | 关键词未 URL 编码（中文/空格直接拼进 `s.jina.ai` 路径）→ 改用 `quote_plus` | `backend/routers/citation_tracker.py` |
| 连带缺陷 ⑥ | `brand_profile_service.py` L294 同类 `"_fallback" in dir()` 写法 → 改为显式局部变量初始化 | `backend/services/brand_profile_service.py` |
| 健壮性 | 新增 `get_jina_reader_api_key()`：进程环境变量优先（支持系统配置页运行期写入即生效）→ 回退 `Settings`；**占位符 key（`your_jina_reader_api_key_here` 等）视为「未配置」**（避免拿假 key 打上游换来误导性的 502，而非诚实的 503） | `backend/core/settings.py` |

**实测结果（真实 app + ASGI 客户端，5 用例全通过）**

| 场景 | HTTP | `observation.status` | `matched_by` | `confidence` | 上游请求数 |
|---|---|---|---|---|---|
| 未配置 key | **503** `OBSERVATION_PROVIDER_UNAVAILABLE` | — | — | — | **0**（不发上游） |
| 已配置 key · URL 命中 | 200 | **`observed`** | **`url`** | **`high`** | 1（`https://s.jina.ai/GEO+%E4%BC%98%E5%8C%96`） |
| 已配置 key · 未命中 | 200 | **`not_observed`** | `null` | `null` | 1 |
| 占位符 key | **503** | — | — | — | **0** |
| 上游 5xx | **502** `OBSERVATION_PROVIDER_ERROR` | — | — | — | 1 |

- 503 分支**不扣配额**（`quota_middleware` 的 yield 依赖对非 429 异常自动 refund）——已有回归用例断言连打 3 次后用量不变。
- 回归测试：`backend/tests/api/test_citation_observe_api.py`（**34 个用例**）——覆盖「已配置 / 未配置」两条分支、`observed`/`not_observed` 产出、`matched_by`/`confidence` 取值、占位符归一化、503 不扣费、AST 级 `dir()` 守卫防回归。

**⚠️ 遗留的运行期前置条件（不属于本卡代码修复范围，但影响「能否真的跑起来」）**

1. **仓库根 `.env` 里的 `JINA_READER_API_KEY` 是占位符**（实测值为 `your_jina_reader_api_key_here`，29 字符），**不是真实 key**。修复后该值会被归一化为「未配置」→ 端点仍返回 503（**这是诚实且预期的行为**，不再是代码缺陷）。
2. **服务进程读不到仓库根 `.env`**：`Settings.Config.env_file = ".env"` 是**相对 CWD** 解析的，而 `start.sh` 以 `cd "$BACKEND_DIR"` 启动 → 实际读的是 `backend/.env`（实测该文件**根本没有** `JINA_READER_API_KEY` 这一行；`backend/.env` 与根 `.env` 是两份不同文件）。要真正跑通，需把**真实 key** 放进服务实际会读到的位置（`backend/.env` 或进程环境变量，或系统配置页写入）。
3. 因 1+2，**本次修复未能在真实 Jina 上游上完成一次活的 `observed` 产出**——上表 `observed` / `not_observed` 两行为**注入上游响应**后的端到端实测（httpx 层打桩）。**但「能否连通上游」已实测排除**：

   | 活探针（真实服务进程 + 真实 PG 库 + 真实 `s.jina.ai`） | 结果 |
   |---|---|
   | 服务进程**无** JINA key | HTTP **503** `OBSERVATION_PROVIDER_UNAVAILABLE`，**0 次上游请求** |
   | 服务进程**有** JINA key（用假 key 探针） | HTTP **502** `OBSERVATION_PROVIDER_ERROR`，上游真实返回 `401 Unauthorized`，请求 URL = `https://s.jina.ai/GEO+%E4%BC%98%E5%8C%96`（**已正确 URL 编码**、**已带 Authorization 头**） |

   → 证明**上游 `s.jina.ai` 在本机网络可达**，整条链路（取 key → 带认证 → 编码 → 发请求 → 错误映射）**已全部打通**；剩下的**唯一**阻塞是「没有真实 key」这一凭证问题。**拿到真实 key 后只需再跑一次同样的活探针，即可验证活的 `observed` 产出。**

**对 §3 语义对照结论的影响：无。** `observe`（网页检索命中）与 OpenSEO `cited`（AI 答案链接到站点）**依然不可混用**——修复只恢复了端点的**可用性**，没有改变它测量的东西。

#### 2.6.2 修复结果（BUG-02 · 卡 `t_a717e914` · 2026-10-26）

> **范围**：修复遗留端点 `POST /api/v1/citation/check` 恒 `was_cited=False`（**静默假阴性**，不报错）。
> **前置说明**：卡面描述「前端 CitationTracker.vue 仍在用旧 `/check`」**已过时**——前端已在提交 `5d416259` 迁移到 `/citation/observe`，`checkCitation` 仅剩遗留导出、无调用者。本卡修 `/check` 属**止血**（遗留 API 仍对外暴露，不可留下静默假阴性），**主路径迁移不在本卡范围**。

**根因（三处叠加 + 一处语义错位）**

| # | 缺陷 | 后果 |
|---|---|---|
| ① | **响应解析读错键**：`payload["results"]` —— 而 Jina `s.jina.ai` 的真实形态是 `{"code":200,"status":20000,"data":[{...}]}`（**无 `results` 键**） | `result.get("results")` 恒 None → 直接落到 `else: return {"was_cited": False}` → **恒假阴性** |
| ② | **未带 Authorization**：`/check` 路由用 `CitationTracker()` **无参构造** → `jina_api_key` 恒 None | 即使 `.env` 配了 key 也不发 `Authorization` 头 → 上游 401 → 走 `except` → 仍返回 `was_cited=False`（把上游故障伪装成「未观察到」） |
| ③ | **关键词未 URL 编码**：`f"https://s.jina.ai/{keyword}"` | 中文/空格直接拼进路径 → 语义错乱 |
| ④ | **匹配是自比较**：旧 `match_content(content=某条结果自己的 snippet, target_url=某条结果自己的 url)` —— **用户待检测的内容从未参与匹配** | 判定与用户内容无关，语义完全错位 |

**修复内容（backend）**

| 项 | 变更 | 文件 |
|---|---|---|
| 解析 | 复用 BUG-01 的 `extract_search_results()`（兼容 `data`(list) / `data`(dict) / `results`(list) 三形态） | `backend/services/citation_tracker_service.py` |
| 匹配 | 改用 `match_observation(results, target_url, title)` —— 拿**用户**的 URL / 标题逐条比对 | 同上 |
| 鉴权 | `CitationTracker.__init__(jina_api_key=None)` 省略时自动 `get_jina_reader_api_key()`；**显式传入仍可覆盖** | 同上 |
| 编码 | `quote_plus(keyword)` | 同上 |
| 错误分类 | 新增 `CitationProviderError`（上游超时/非 2xx/不可解析 → **502**）与 `CitationValidationError`（提不出关键词 → **422**），**与「检索成功但无命中」（200 + `not_observed`）严格分离** | 同上 |
| 平台维度 | 删掉「14 个平台并发同一检索」循环 → **每次只发 1 次上游请求**；`platforms_cited` 恒空（平台维度**不可验证**） | `backend/routers/citation_tracker.py` |
| 措辞 | `verification_status` 未命中时由 `"unsupported"`（语义错误，见 N7）改为 `"not_observed"`；响应带 `disclaimer` + `verification.status="unverified"` | 同上 |
| 遗留契约 | 保留 `was_cited` / `platform` / `platform_name` / `citation_*` / `results[]` / `summary` 等老客户端在读的字段 | 同上 |

**实测结果（真实 app + ASGI 客户端）**

| 场景 | HTTP | `was_cited` | `observation.status` | `matched_by` | 上游请求数 |
|---|---|---|---|---|---|
| 上游有匹配 | 200 | **`True`** | **`observed`** | `url`（`confidence=high`） | 1 |
| 检索成功但无匹配 | 200 | `False` | **`not_observed`** | `null` | 1 |
| 上游 5xx | **502** `OBSERVATION_PROVIDER_ERROR` | —（响应体**不含** `was_cited`/`not_observed`） | — | — | 1 |
| 上游 401（假 key） | **502** `OBSERVATION_PROVIDER_ERROR` | — | — | — | 1 |
| 未配置 key | **503** `OBSERVATION_PROVIDER_UNAVAILABLE` | — | — | — | **0**（不发上游、不扣配额） |

- **活探针（真实 TCP 回环；本机网络对 `s.jina.ai` 是 sinkhole，故用本地替身）**：10 项场景全通过——真实建连/发包/收包、`Authorization` 真实上线、真实 path 为 `/%E8%BF%99%E6%98%AF%E4%B8%80%E7%AF%87...`（已百分号编码）、`Accept: application/json`、状态码真实驱动 502/503 分支、每次仅 1 次上游请求。
- 回归测试：`backend/tests/api/test_citation_check_api.py`（**38 个用例**）——覆盖响应解析三形态、鉴权头、关键词编码、无匹配、上游 5xx/401/超时/不可解析、未配置 key 的 503 + 0 上游请求 + 不扣配额、F8 措辞约束、遗留契约兼容。
- **`/observe` 端点行为未被本卡改动**（BUG-01 已定稿的 34 个回归用例全通过；本卡另加 2 个用例反向断言 `/observe` 的 503/200 行为不变）。
- 全量 pytest：**1059 passed / 34 skipped / 2 xfailed**（排除既有损坏的 `tests/unit/test_qa1016_quota_refund.py`——**与本卡无关**，其 `await` 语法错误来自本卡之外的既有暂存改动）。

**对 §3 语义对照结论的影响：无。** 本卡只把 `/check` 的**可用性**与**措辞**修对，没有改变它测量的东西；`observe` / `/check`（网页检索命中）与 OpenSEO `cited`（AI 答案链接到站点）**依然不可混用**。**遗留前置条件不变**：仍需运维把**真实** Jina key 放到服务实际会读到的位置（`backend/.env` 或进程环境变量），才能在真实上游上跑出活的 `observed` 产出。

---

## 3. 语义对照表（OpenSEO 能力 ↔ Autograph 接口）

> 「是否可混用」列**必须全为「否」**——这是本卡的硬约束，不是形式条款。下表每一条「否」都给出**具体否证理由**。

| OpenSEO 能力 | Autograph 对照接口 | 语义差异（测量对象 / 采集主体 / 分母 / 失败语义） | 是否可混用 |
|---|---|---|---|
| **Prompt Research**<br>（B：按 keyword 分析出「人们问的问题」+ ChatGPT 答案与被引来源；问题来自 DataForSEO 的 PAA 数据集，**非真实 ChatGPT 提问日志**，**不估算提问频率**；**仅 US English**）<br>C：源码 `aiPromptResearch.ts` 硬编码 `CHATGPT_LOCATION_CODE = 2840`（美国）、`CHATGPT_LANGUAGE_CODE = "en"`，注释原文「DataForSEO has ChatGPT prompt data only in US English」 | `POST /api/v1/keywords/questions/fanout`（`keyword_research.py` L303 `FanoutRequest`，返回体自带 `disclaimer: "由模型推测生成，未经搜索数据验证"`）<br>设计文档 §3 OS-02/03 指定对照 `/keywords/questions/fanout`、问题簇 | ① **来源不同**：OpenSEO 侧问题来自 DataForSEO PAA 数据集（真实但**非 AI 提问**）；Autograph 侧 fanout 是**模型推测**且自带「未经搜索数据验证」声明。② **语言不同**：OpenSEO Research 硬编码 US English，Autograph `language` 支持 `zh|en`。③ **OpenSEO Research 附带的 ChatGPT 答案与被引来源是「数据集答案」，其技能页明写「not from answers OpenSEO collected for you」** —— 与 Autograph 的任何字段都不同源。④ **Autograph 无任何「问题被问频率」字段**，OpenSEO 明确不提供，两者都不可造。 | **否** —— 问题来源、数据集口径、语言覆盖、是否带 AI 答案与引用来源四层全不同；且 Autograph 侧问题本身是模型推测并已自带免责声明，与 DataForSEO PAA 数据集不可互相冒充 |
| **Prompt Explorer**<br>（B：单 prompt 在 ChatGPT 试问，可加 Claude / Gemini / Perplexity 对比答案与可用引用；**是 API model answers，可能与 tracking 采集的消费端站点答案不同**）<br>C：tool `explore_prompt`（`src/server/mcp/tools/explore-prompt.ts`），入参 `prompt`(≤500 字)、`models`(`chat_gpt`/`claude`/`gemini`/`perplexity`，默认仅 ChatGPT)、`highlightBrand?`、`webSearch`(默认 true)、`webSearchCountryCode?`（**ISO 3166-1 alpha-2 两位国家码，无 market / 无 language 参数**）；描述明写「Charges actual model usage per uncached model; **Cached answers are free for seven days**」「**Requires a paid plan in hosted mode**」 | `POST /api/v1/citation/observe`（Jina 网页检索启发式，单关键词一次检索，匹配 URL 子串 / 标题 bigram）<br>+ Citability `quotable_sentences`（可引用句抽取） | ① **回答来源不同**：Explorer 是**模型 API 答案**（ChatGPT/Claude/Gemini/Perplexity 的 API 返回），Autograph `observe` 是 **Jina 网页检索结果**。② **「引用」含义不同**：Explorer 的 `citations` 是**模型答案里给出的链接**；Autograph `observed` 是**检索结果里匹配到你的 URL/标题**。③ **参数不同**：Explorer 无 market/language 参数，仅 `webSearchCountryCode`；Autograph `observe` 连国家参数都没有，只有关键词。④ **成本口径不同**：Explorer 缓存 7 天内免费、之后按实际模型用量计费；Autograph `observe` 按关键词数走自有配额（`QuotaFeature.CITATION_CHECK`）。⑤ **失败语义**：Explorer 逐模型返回 per-model errors；Autograph `observe` 整体 502/500/503 三态。 | **否** —— 观测通道、引用定义、参数面、计费面、失败态全部不同；把 Explorer 的 citations 当成 `observe` 的 `observed` 会把「模型提到的链接」与「检索到的你的页面」混为一谈 |
| **Prompt Tracking**<br>（B：topic 下保存精确问题 → 选 engines 与 market → 跑 check 或启用日/周/月追踪；**改措辞会开启新问题**；**启用追踪会先跑一次初始 check**；默认 ChatGPT + Gemini，另支持 Google AI Overviews / Claude / Perplexity）<br>C：tool 名 `get_ai_visibility_tracker` / `save_ai_visibility_tracker` / `estimate_ai_visibility_cost` / `set_ai_visibility_schedule` / `run_ai_visibility_check` / `get_ai_visibility_run` / `get_ai_visibility_results` / `get_ai_visibility_answer` / `get_ai_visibility_sources` / `get_ai_visibility_trend` / `export_ai_visibility_data` | `POST /api/v1/citation/observe`（一次性观察）<br>`POST /api/v1/citation/verify/{track_id}`（人工核实）<br>`GET /api/v1/citation/tracks`（追踪任务列表） | ① **触发模型不同**：Tracking 是**周期性重跑同一问题**（日/周/月排期 + 成本预估），`observe` 是**单次即时检索**。② **状态维度不同**：Tracking 的状态是**采集执行态** `pending/completed/partial/failed`（C：`aiObservationStatus`）+ 答案态 `answered/no_answer`；`observe` 的状态是**匹配结果态** `observed/not_observed/error`；`verify` 的状态是**人工仲裁态** `unverified/user_verified/rejected` —— **三者状态机互不相交，不能映射**。③ **失败语义**：Tracking 文档明写「**A failed check is not evidence that your brand was absent**」，C 级源码 trend 工具进一步规定「**Failed and no-answer collections are coverage, never lost visibility**」；而 `observe` 的 `not_observed` 同样不等于「未被引用」，`error` 更是纯链路失败。④ **改写问题会开启新问题**（旧答案保留原措辞）——与 Autograph「同 URL 复评打分 + 本地历史对比」的时间序列语义不同：Autograph 记的是**同一内容的评分演进**，OpenSEO 记的是**同一措辞答案的采集演进**。 | **否** —— 状态机不相交、时间序列对象不同、失败语义不同；不得把 Tracking 的 `partial/failed` 折算成 `observe` 的 `not_observed`，也不得把 Tracking 的趋势百分点写进 Citability 的 `score` 历史 |
| **Competitors and Citations**<br>（B：Prompt Tracking 标签页内查看已保存的品牌提及、竞品出现、被引页面；竞品来自共享 Project context；**mentioned = 答案出现名称/域名，cited = 答案链接到你的站点**；**A failed check is not evidence that your brand was absent**）<br>C：`aiVisibilityMatching.ts` L82–96（mention 排除 URL/email 正文出现；cited 基于 citation 域名归属自有域名） | `POST /api/v1/citation/observe`（`matched_by`、`matched_url`、`snippet`）<br>`GET /api/v1/citation/stats`（按 `citation_status == "cited"` 汇总）<br>`POST /api/v1/citation/verify/{track_id}`（人工仲裁）<br>（Autograph 侧另有自有 sampling 的 `mention_rate` / `citation_rate`，见 §2.4） | ① **"cited" 判定规则不同**：OpenSEO `cited` = 答案引用的链接**域名属于自有域名**；Autograph `observed` = 检索内容里**出现归一化后的你的 URL**（`normalize_url` 子串）或**标题 bigram 命中**。② **"mentioned" 判定规则不同**：OpenSEO 用**品牌名/域名出现在答案正文**（显式排除 URL/email）；Autograph 侧**没有** brand mention 判定，只有 URL/标题匹配。③ **竞品维度不同**：OpenSEO 竞品来自 **Project context**（用户配置），Autograph 竞品另走 `backend/services/competitor_geo_monitor.py` 与 `backend/mcp_integration/tools/competitor.py`，**与 citation 观察无数据链路**。④ **"被引页面"列表不同**：OpenSEO 有 `get_ai_visibility_sources` / `export_ai_visibility_data` 返回答案所引页面；Autograph `observe` 只回 `matched_url` + `snippet`（**被引用页，不是引用来源页**，方向相反）。 | **否** —— 「cited」在两侧是**同名反义近似词**（一方=答案链接到你，一方=检索命中你），「被引页面」方向也相反（一方=你引用的来源页，一方=命中你的页）；混用会直接产出错误结论 |

### 3.1 补充对照：Autograph 侧 4 个被点名的接口逐条落位

| Autograph 接口 | 代码实证定位 | 在对照体系中的位置 | 与 OpenSEO 的关系 |
|---|---|---|---|
| `POST /api/v1/geo-score/analyze` | `geo_score.py` L170 | ② Citability（URL 模式） | **无对应**，OpenSEO 不评估内容质量分 |
| `POST /api/v1/geo-score/analyze/text` | `geo_score.py` L311 | ② Citability（正文模式） | **无对应**；`quotable_sentences` 与 Explorer 的「模型会引用什么」无关——前者是**本地启发式抽取的可引用句**，后者是**模型实际产出的链接** |
| `POST /api/v1/citation/observe` | `citation_tracker.py` L630 | ③ Citation（观察层） | 语义**最近**但通道不同（网页检索 vs AI 答案），见 §3 表第 2、4 行；**该端点的「恒 503」缺陷已修复（§2.6.1），现在可产出 `observed`/`not_observed`**（仍需运维补真实 Jina key） |
| `POST /api/v1/citation/check`（遗留，主路径已弃用） | `citation_tracker.py` L127 | ③ Citation（观察层，遗留别名） | 语义与 `observe` **同源**（同为网页检索观察）；**其「恒 `was_cited=False`」缺陷已修复（§2.6.2）**。前端已在提交 `5d416259` 迁移到 `/observe`，`checkCitation` 无调用者 |
| `POST /api/v1/citation/verify/{track_id}` | `citation_tracker.py` L741 | ③ Citation（人工仲裁层） | **无对应**；OpenSEO 侧全部为自动观测，无人工核实态 |

---

## 4. 中文 GEO 结论

### 4.1 结论档位：**②「需 `market=zh-CN` 验证」**

> **表述**：
> **中文 GEO 目前既不能判定为「可用」，也不能判定为「不可用」；必须以 `market=zh-CN` 口径实测后方可定档。**
> 在实测完成前，**不得**在产品/文案中宣称「OpenSEO 支持中文 GEO」，**也不得**宣称「不支持中文」。

### 4.2 依据（逐条，含证据级别）

| # | 依据 | 级别 | 含义 |
|---|---|---|---|
| 1 | Prompt Research 文档原文「**Research currently covers US English**」；技能页原文「**Prompt data covers US English only.**」 | B 文档 | **中文关键词的「问题发现」环节无覆盖**——Research 这条路**不能**用于中文选题 |
| 2 | C 源码 `dataforseo/shared.ts`：`CHATGPT_LOCATION_CODE = 2840`、`CHATGPT_LANGUAGE_CODE = "en"`；`aiPromptResearch.ts` L103 注释「DataForSEO has ChatGPT prompt data only in US English」 | C 源码 | 佐证 #1：**Research 的 location/language 是硬编码常量**，不是可传参 → 中文无「换个 market 就能用」的余地 |
| 3 | Prompt Tracking 文档「**select engines and a market**」；C 源码 `aiVisibilityMarket.ts`：`market = { locationCode, languageCode }`，`locationCode` 必须来自 `LOCATION_OPTIONS`，且 `languageCode` 必须属于该 country 的语言子集 | B+C | **market 参数确实存在**，且是 **「国家 × 语言」二元组**——这是「中文可能被支持」的结构性依据，支撑档位 ② 而非 ③ |
| 4 | C 源码 `keyword-locations.ts`：`SERP_LANGUAGE_OPTIONS` **含 `zh-CN`（Chinese (Simplified)）与 `zh-TW`**；但 `LOCATION_OPTIONS` **不含中国大陆**（无 `code: 156` / 无 "China" 条目）；**language 映射表中 `zh-CN` 仅挂在 `2702`（Singapore）名下**；`zh-TW` 挂 `2344`（Hong Kong）与 `2158`（Taiwan） | C 源码 | **「简体中文」在 OpenSEO 里只以「新加坡市场 + 简体中文」组合存在**；**没有「中国大陆市场」这个采集 market**。→ 中文验证的准确口径是 **`locationCode=2702` + `languageCode=zh-CN`**（或等价的 market 预设），而**不是**字面意义的「`market=zh-CN`」 |
| 5 | C 源码 `shared/ai-visibility.ts` `AI_UNSUPPORTED_LOCATIONS.chatgpt = [2275, 2344, 2831, 2832, 2833, 2862]` → 其中 **2344 = Hong Kong**（其余为 Palestine / Guernsey / Jersey / Isle of Man / Venezuela） | C 源码 | **ChatGPT 在香港不可采集**；同理台湾/新加坡是否 ChatGPT 可采需在授权后逐 market 查证。**这直接说明「中文 = 一律可用」不成立** |
| 6 | C 源码 `prompt-search-countries.ts`：`WEB_SEARCH_COUNTRY_CODES` **含 `CN`**、`CLAUDE_COUNTRIES` **含 `CN`**、`gemini: []`（Gemini **不接受** country 参数） | C 源码 | **Prompt Explorer 侧**：可向 ChatGPT / Perplexity / Claude 请求 `webSearchCountryCode=CN`（**该工具没有 language 参数**）→ **中文 prompt 可以发出去**，但「结果是否本地化 / 是否以中文作答 / 是否以中文站点为引用源」**完全不可控**，且 Gemini 无法指定国家 → 探索性可用 ≠ 可作为中文 GEO 指标源 |
| 7 | B 文档（Prompt Research / Explorer / Tracking 三段）：Research = 数据集答案；Explorer = **API model answers**；Tracking = 消费端站点答案 —— **三段答案口径互不相同** | B 文档 | 中文实测若只做 Explorer，**不能**代表 Tracking 的中文可见度；**Research 因 US English 限制根本无法产出中文问题** → 中文验证必须落在 **Tracking + `market=zh-CN`** 上 |
| 8 | B 文档「**A failed check is not evidence that your brand was absent.**」；C 源码 trend 工具「Failed and no-answer collections are coverage, never lost visibility」 | B+C | 中文采集若出现失败/无答案，**必须**记为 coverage 缺口，**不得**记为「中文场景下品牌缺席」——这是中文探针的**记录纪律** |

### 4.3 中文探针执行方案（**待授权后**执行，本轮未执行）

**前置条件**：用户提供 `OPENSEO_API_KEY`（`oseo_...`），以**环境变量**注入；不改 `.env*`、不落盘。

**必做（中文侧）**
1. `save_ai_visibility_tracker` 保存 ≥1 个**简体中文**问题（精确措辞，后续不可改写——改写即新问题）。
2. market 设为 **`locationCode=2702`（Singapore）+ `languageCode=zh-CN`**；**并额外**试 `locationCode=2344`/`2158`（zh-TW）作对照。
3. 先调 `estimate_ai_visibility_cost` 取成本预估，再 `run_ai_visibility_check`。
4. 逐 engine 记录：`answered` / `no_answer` / `failed` —— **三者分开记**，失败**不计入缺席**。
5. 记录 `mentioned` / `cited` 的**原始布尔与证据**（命中的品牌名、引用 URL），**不折算成任何百分比结论**。
6. `explore_prompt` 用**同一中文问题** + `webSearchCountryCode=CN` 试一次，与 Tracking 结果**分栏记录**（口径不同，不可合并统计）。

**必做（英文侧）**：同题英文版本 1 次，作为**对照基线**（判别「中文差是因为语言不支持」还是「因为市场不在中国」）。

**必须同时记录的成本前置**：`research_ai_visibility_prompts`（Research）在托管版**需要付费套餐**；`explore_prompt` **也需要付费套餐**；**只有 Prompt Tracking 只需 credits**（C 源码 `ai-search/services/access.ts` L5 注释原文：「Prompt tracking only needs credits; the costlier AI searches need the plan.」）。→ **中文探针只能建在 Tracking 上，Research/Explorer 属附加项。**

### 4.4 明确「未实测」声明

> 本轮**未获授权，未实测**。
> 上表所有中文相关判断均为 **B/C 级（文档 / 上游源码）推断**，其中「**是否存在可用且可采集的简体中文 market 组合**」「**各 engine 在该 market 下能否采集**」「**中文答案是否以中文站点为引用源**」三项**均未经实测**，必须在 §4.3 方案执行后回填。
> **禁止**在 OS-04 报告里把本节结论写成「已验证中文不可用」或「已验证中文可用」。

---

## 5. 探针记录（本轮真实请求 / 真实响应）

**前置事实**：`OPENSEO_API_KEY` = missing、`DATAFORSEO_API_KEY` = missing（§1.2）。本轮**未使用任何真实密钥**，仅发起**无鉴权**只读探测，用于确认「种子能否穿过鉴权层」。

| 编号 | 时间(UTC) | 请求 | 种子 / 目的 | 实测结果 | 结论 |
|---|---|---|---|---|---|
| **P1** | 12:32 | `POST https://app.openseo.so/mcp`，`method=initialize`，`protocolVersion=2025-06-18`，**无 Authorization** | 协议基线探测 | `HTTP/2 401`，`content-length: 0`，`www-authenticate: Bearer realm="OAuth", resource_metadata="https://app.openseo.so/.well-known/oauth-protected-resource/mcp", scope="mcp"`，`server: cloudflare` | 与 OS-01 §2.1 完全一致；端点可达，鉴权层先于协议执行 |
| **P2** | 12:32 | `POST /mcp`，`method=tools/call`，`params.name=ai_prompt_research`，`arguments={"keyword":"GEO 内容优化","market":"zh-CN"}`，**无 Authorization** | **中文种子第 1 次尝试** | `http=401`，响应体 **0 字节** | **跳过，原因 = auth blocker（见 OS-01）**。请求**从未进入 tool 逻辑**，未产生任何答案、未烧 credits |
| **P3** | 12:32 | `POST /mcp`，`method=tools/call`，`params.name=ai_prompt_research`，`arguments={"keyword":"GEO content optimization","market":"en-US"}`，**无 Authorization** | **英文种子第 1 次尝试** | `http=401`，响应体 **0 字节** | **跳过，原因 = auth blocker（见 OS-01）**。同上 |

**探针说明（诚实标注）**
- P2/P3 的 `params.name=ai_prompt_research` 是**按上游源码推断的能力组名**（C 级），**不是** `list_tools` 实测产物；由于鉴权在协议前被拦截，**该 tool 名是否与线上 `tools/list` 一致，本轮无法验证**。本轮探针的目的是**验证「中文种子 / 英文种子能否穿过鉴权层」**，这一点已由 401 明确回答：**不能**。
- 因此本轮**没有**任何 Appearance Rate、引用率、mention/cited 数值的实测结果；**报告全文不出现任何此类数字**，也不做趋势推断。
- 401 响应体为空 ⇒ 鉴权失败发生在计费逻辑之前 ⇒ **credits 未被消耗**（§6）。

**复现命令（只读，可安全重跑）**

```bash
# 中文种子（预期 401 + 0 字节）
curl -sS -o /dev/null -w 'http=%{http_code} bytes=%{size_download}\n' \
  -X POST https://app.openseo.so/mcp \
  -H 'Content-Type: application/json' -H 'Accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"ai_prompt_research","arguments":{"keyword":"GEO 内容优化","market":"zh-CN"}}}'

# 英文种子（预期 401 + 0 字节）
curl -sS -o /dev/null -w 'http=%{http_code} bytes=%{size_download}\n' \
  -X POST https://app.openseo.so/mcp \
  -H 'Content-Type: application/json' -H 'Accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"ai_prompt_research","arguments":{"keyword":"GEO content optimization","market":"en-US"}}}'

# 拿到真 key 后（勿写入仓库或 .env*）
export OPENSEO_API_KEY='<oseo_...>'
curl -sS -X POST https://app.openseo.so/mcp \
  -H 'Content-Type: application/json' -H 'Accept: application/json, text/event-stream' \
  -H "Authorization: Bearer $OPENSEO_API_KEY" \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"os03-probe","version":"0.0.1"}}}'
```

---

## 6. credits / 成本笔记

### 6.1 本轮结论：**未烧任何 credits**

理由（可核验）：本轮对 `app.openseo.so/mcp` 的**全部**请求（P1/P2/P3）均在 **HTTP 401 鉴权层**被拒，响应体 0 字节或仅鉴权错误体，**从未进入任何 tool 的计费分支**；无有效 key ⇒ 无计费主体。**同时**未调用任何自托管路径（未部署实例、未用 `DATAFORSEO_API_KEY` / `OPENROUTER_API_KEY`），故 **DataForSEO / OpenRouter 侧亦无消耗**。

### 6.2 单价与计费模型（供 OS-04 预算用）

| 项 | 单价 / 口径 | 级别 | 出处 |
|---|---|---|---|
| Prompt Research | **≈ $0.25 / keyword** | B 文档 | `openseo.so/docs/ai-visibility`（指挥实读转述，本报告采信并标注为文档口径） |
| Prompt Explorer | **按实际模型用量计费**（每个未缓存模型各计一次；**缓存答案 7 天内免费**） | B+C 文档 + 源码 | 文档原文「Review and export saved results without using credits.」；C 级 `explore-prompt.ts` 描述「Charges actual model usage per uncached model; **Cached answers are free for seven days**」 |
| Prompt Tracking | **先出成本预估再执行**（`estimate_ai_visibility_cost` / `set_ai_visibility_schedule` / `run_ai_visibility_check` 三段式）；跟踪结果读取与导出**不烧 credits** | B+C | 文档「Tracking 在启动 check/排期前显示成本预估」；C 级 `get_ai_visibility_trend` 描述末句「**Uses no credits**」 |
| 单条答案 provider 成本 | 排队采集 **$0.0012 / 答案**；实时采集 **$0.004 / 答案**（Claude / Perplexity 走模型 API，单价另计、更贵） | C 源码 | `src/shared/ai-visibility.ts` `AI_RECORD_COST_USD = 0.0012`、`AI_LIVE_RECORD_COST_USD = 0.004`；`aiVisibilityCost.ts` `aiAnswerUsd()` |
| 成本估算器口径 | 「One prompt on one AI platform. **About $0.002 per check.**」 | B 文档 | `openseo.so/pricing` |
| credits 换算 | 「**1,000 credits = $1**」；托管 $10/月含 $10 usage，top-up credits 永久不过期 | B 文档 | `openseo.so/llms.txt`、`openseo.so/pricing` |
| **套餐门槛（成本判定关键）** | 托管版：**Prompt Research 与 Prompt Explorer 需要付费套餐（paid plan）**；**Prompt Tracking 只需 credits** | B+C | 文档（指挥实读转述）+ C 源码 `src/server/features/ai-search/services/access.ts` L5 注释原文「Prompt tracking only needs credits; the costlier AI searches need the plan.」、`assertPaidAiSearchPlan()` |
| 自托管替代 | 自托管无订阅，但用户自付 DataForSEO / OpenRouter；**`DATAFORSEO_API_KEY` 仍是硬依赖**（`DATAFORSEO_API_KEY` / `OPENROUTER_API_KEY`），**不解除凭据依赖** | B 文档 | `openseo.so/docs/ai-visibility` Credits 段 + `openseo.so/llms.txt` |

### 6.3 给 OS-04 的成本要点

1. **中文 GEO 的主路径只能是 Prompt Tracking**（Research 硬编码 US English、Explorer 无 market 参数、且二者都需付费套餐）→ **中文主路径 credits 门槛最低**。
2. 成本上限由 `estimate_ai_visibility_cost` 的**月度预估**（`monthlyCostUsd = 单次成本 × 每月检查次数`）决定，排期频率是成本放大器——**周频月检 = 4×**。
3. **导出与复盘免费**（「Review and export saved results without using credits」+ trend 工具「Uses no credits」）→ 已采集结果可反复分析，**无需重复付费采集**。
4. **风险阈值建议**（供 OS-04 定 no-go）：托管端 $10/月含 $10 usage；若中文 + 英文双侧、多种 market、多引擎、多种子词 × 周频的预估月度消耗**超过套餐内含额度**且**无 top-up 预算**，则应判 **no-go（成本不可控）**。

---

## 7. 对下游 OS-04（`t_18150c99`）的输入摘要

1. **语义对照表已就绪**（§3），**全部 4 行结论为「否」**，可直接引用于终态报告的「三种评分不混用」章节。
2. **中文 GEO 档位 = ②「需 `market=zh-CN` 验证」**（§4.1），依据含 8 条（B/C 级）证据；**未实测**部分已逐条标注。**准确口径提示**：OpenSEO 的 market = `locationCode × languageCode`；**简体中文仅与 `locationCode=2702`（新加坡）组合存在，无中国大陆 location 条目**——请勿在终态报告写成「支持 `market=zh-CN`」这种会误导的字样。
3. **AI Visibility 侧 tool 清单仍未获授权实测**（未 `list_tools`）。§2/§3 中的 OpenSEO tool 名来源为**上游开源源码（C 级）**，终态报告须保留「**非 `list_tools` 实证**」标注（与 OS-01 §4.1 口径一致）。
4. **go / no-go 建议**：按设计文档 §3.4，**「无密钥且无法 OAuth」本身即 no-go 判定条件**（OS-01 已实证）；若指挥官口径认为需区分，则建议写为 **go-with-conditions**，条件 = 用户提供 `OPENSEO_API_KEY` 后按 §4.3 重跑中文/英文探针。无论哪种口径，**中文 GEO 档位必须写 ② 且标「待授权后实测」**。
5. **Phase 2（薄适配器）若启动**，硬约束（源自本卡结论）：
   - OpenSEO 数据**只能**作为**旁路面板**呈现，**不得**写入 `GEOScoreResponse.score/grade/breakdown`；
   - 映射到 Autograph 时**必须**保留来源标记（provider / engines / market / 采集时间 / 答案态），**不得**与 §2.4 的自有 `mention_rate` / `citation_rate` 合并统计；
   - 缺失字段一律 `null` + `data_unavailable`，**绝不**回填假值；
   - **不得**新增任何「score ↔ Appearance Rate」换算字段。
6. **✅ 前置缺陷项（原「新增，影响工作量与口径」→ 已解除）**：`POST /api/v1/citation/observe` 原**恒 503**（§2.6，两处根因：L648 的 `'settings' in dir()` 守卫恒假 + `Settings` 缺 `JINA_READER_API_KEY` 字段）——**已由 backend 卡 `t_341e0f8f` 修复**（§2.6.1），端点现在能产出 `observed`/`not_observed`。**同源的遗留端点 `POST /api/v1/citation/check`（原恒 `was_cited=False`）亦已由 backend 卡 `t_a717e914` 修复**（§2.6.2）。**残留的是运维前置条件而非代码缺陷**：需补一个**真实**的 Jina key（当前根 `.env` 里是占位符，且服务实际读 `backend/.env`）。OS-04 的 go/no-go 判定据此更新为：**(a)** Citation 侧不再因「端点不可用」被排除，但**仍应**因「§3 语义不可混用」而排除在 Phase 2 的自动观测旁路之外；**(b)** 不得把「端点已修好」误当作「observe 可作为现成外部观测源」——它的口径与 OpenSEO `cited` 依然不同。
7. **本卡附带缺陷已建卡上报**（见 §9），修复归属 backend 角色，**不在本卡范围内实施**。

---

## 8. 声明

- ✅ **未修改任何 `.env*` 文件**；**未落盘任何密钥**；本报告引用的所有 key/secret 均为占位符或环境变量名。
- ✅ **未修改任何业务代码**（`backend/routers/geo_score.py`、`backend/routers/citation_tracker.py`、`backend/services/geo_metrics_service.py` 均为**只读**查阅）。
- ✅ **未 fork、未 push、未 merge**；仅在 `research/openseo-mcp-2026-10-25` 分支新增本报告一个文件。
- ✅ **知乎本轮完全不涉及**（未采集、未发布）。
- ✅ **未编造**任何 OpenSEO 实测数据：Appearance Rate、引用率、mention/cited 数值、tool 清单**均无实测来源**，因此报告中**不含任何此类数字**；tool 名单独标注为 C 级上游源码。
- ✅ **未烧任何 credits**（§6.1，理由可核验）。
- ✅ **三种评分（并扩为四套口径，§2.5）严格分节，未混用、未换算、未互相冒充**。
- ✅ 中文 GEO 结论明确标为 **② 档位 + 待授权后实测**，**未**写成「已验证中文可用 / 不可用」。
- ✅ 本轮**未调用 `kanban_block`**（基准代码文件均可读，鉴权缺失按卡要求不作为整卡 blocker）。

---

## 9. QA 附带缺陷登记（本卡发现，不在本卡修复范围）

| 项 | 内容 |
|---|---|
| 缺陷 ID（本地编号） | `OS-03-QA-01` |
| **状态** | **✅ 已修复**（2026-10-26，backend 卡 `t_341e0f8f`）—— 修复详情与实测结果见 **§2.6.1** |
| 严重度 | **中高**（功能完全不可用，但非数据损坏；无安全影响） |
| 位置 | `backend/routers/citation_tracker.py` **L648**（+ `backend/core/settings.py` L24 `Settings` 缺字段） |
| 现象 | `POST /api/v1/citation/observe` 恒返回 **503 `OBSERVATION_PROVIDER_UNAVAILABLE`**，即使 `.env` 已配置 `JINA_READER_API_KEY` |
| 根因 | ① `'settings' in dir()` 在函数体内恒为 False（`settings` 是模块级全局，`dir()` 无参调用在函数内只返回局部名）；② `Settings`（`extra="ignore"`）未声明 `JINA_READER_API_KEY` 字段，`getattr` 取不到值 |
| 影响面 | Citation 观察能力整体不可用；影响 OS-04 的 Phase 2 范围与工作量评估（§7 第 6 条） |
| 测试缺口 | `backend/tests/` 下**无**覆盖 `POST /observe` 端点的用例（仅有 `test_citation_verify_api.py` 覆盖 verify 侧），故该缺陷未被回归网拦住 |
| 建议修复 | `Settings` 显式补 `JINA_READER_API_KEY: Optional[str] = None`；端点改为 `jina_key = getattr(settings, "JINA_READER_API_KEY", None) if settings else None`（或直接用模块级 `settings` 常量） |
| 归属 | **backend**（本卡按约束未改任何业务代码）；已建卡跟踪 → 跟踪卡 `t_341e0f8f` **已修复** |
| 复现 | 静态：`grep -n "in dir()" backend/routers/citation_tracker.py` → L648；动态：`backend/venv/bin/python` 载入 `get_settings()` 后 `hasattr(settings,'JINA_READER_API_KEY') == False` |
| **修复补充** | 修复过程中**额外发现并修掉 4 处连带缺陷**：③ 响应解析读 `payload["results"]`（Jina 真实形态是 `data` 列表）→ 即使有 key 也永远 `not_observed`；④ 匹配逻辑从不返回 `matched_url`/`snippet`（前端早已在读）；⑤ 关键词未 URL 编码；⑥ `brand_profile_service.py` 同类 `dir()` 写法。**另新增 34 个回归用例**（`backend/tests/api/test_citation_observe_api.py`）补上「无覆盖 `POST /observe`」的测试缺口。 |
| **遗留前置条件** | ① 根 `.env` 里的 key 仍是**占位符** `your_jina_reader_api_key_here`（非真实 key）；② 服务进程实际读 `backend/.env`（CWD 相对解析），该文件**无** JINA key。→ 需运维补真实 key 后再做一次**活的上游**验证（详见 §2.6.1 末尾）。 |

### 9.1 附带缺陷登记（BUG-02 · 卡 `t_a717e914` · 2026-10-26）

| 项 | 内容 |
|---|---|
| 缺陷 ID（本地编号） | `OS-03-QA-02` |
| **状态** | **✅ 已修复**（2026-10-26，backend 卡 `t_a717e914`）—— 修复详情与实测结果见 **§2.6.2** |
| 严重度 | **中高**（功能完全不可用，但非数据损坏；无安全影响） |
| 位置 | `backend/services/citation_tracker_service.py` `_search_with_jina`（+ `backend/routers/citation_tracker.py` `POST /check`） |
| 现象 | `POST /api/v1/citation/check` **恒返回 `was_cited=False`**（**静默假阴性**，不报错、不告警） |
| 根因 | ① 响应解析读 `payload["results"]`（Jina 真实形态是 `data` 列表）；② `CitationTracker()` 无参构造 → `jina_api_key` 恒 None → **不带 Authorization**；③ 关键词未 URL 编码；④ 匹配是**自比较**（用户内容从未参与匹配） |
| 影响面 | 遗留 `/check` 端点（对外仍暴露）完全不可用；`/track` 与 `/tracks/{id}/rescan` 共用同一 `_search_with_jina` 路径，同样受影响 |
| 测试缺口 | `backend/tests/` 下**无**覆盖 `POST /check` 的用例，故该缺陷未被回归网拦住 |
| 归属 | **backend**；跟踪卡 `t_a717e914` **已修复** |
| 复现 | 静态：`grep -n 'result.get("results")' backend/services/citation_tracker_service.py`；动态：`POST /citation/check` 恒 `was_cited=False` |
| **修复补充** | 复用 BUG-01 的 `extract_search_results()` / `match_observation()`（**不重复实现**）；新增 `CitationProviderError`（上游故障 → 502）与 `CitationValidationError`（→ 422），**与「无命中」(200 + `not_observed`) 严格分离**；删掉 14 平台并发循环 → 每次仅 1 次上游请求；`verification_status` 未命中时由 `"unsupported"` 改为 `"not_observed"`。**新增 38 个回归用例**（`backend/tests/api/test_citation_check_api.py`）补上「无覆盖 `POST /check`」的测试缺口。**`/observe` 端点行为未被改动**（BUG-01 的 34 个用例全通过）。 |
| **遗留前置条件** | 与 BUG-01 相同：仍需运维把**真实** Jina key 放到服务实际会读到的位置（`backend/.env` 或进程环境变量），才能在真实上游上验证活的 `observed` 产出。 |

---

### 附：引用清单

**Autograph 代码实证（A 级，本机可复现）**
- `backend/routers/geo_score.py`：L43（前缀 `/api/v1/geo-score`）、L51–57 `GEOScoreRequest`、L60–66 `GEOScoreBreakdown`、L69–76 `GEOScoreSuggestion`、L79–88 `GEOScoreResponse`、L91–99 `ContentAnalyzeRequest`、L170 `POST /analyze`、L311 `POST /analyze/text`、L611 `GET /history`、L647 `GET /compare`
- `backend/routers/citation_tracker.py`：L63–68 `CitationObserveRequest`、L70–81 `CitationTrackResponse`、L84–93 `ObservationResponse`、L97–102 `CitationVerifyRequest`、L105–111 `VerificationResponse`、L114–119 `CitationObserveData`（含 `disclaimer`）、L127 `POST /check`（遗留）、L253 `POST /track`、L348 `GET /tracks`、L560 `GET /stats`、L630–738 `POST /observe`、L741+ `POST /verify/{track_id}`、L807+ `POST /verify/{track_id}/update`
- `backend/services/geo_metrics_service.py`：L85–118（`_value` / `_calculate`，五个比率指标口径）
- `backend/routers/keyword_research.py`：L303 `FanoutRequest`、L424（`disclaimer: "由模型推测生成，未经搜索数据验证"`）
- `backend/mcp_integration/tools/`：`keyword_research.py`、`rank_tracking.py`、`site_audit.py`、`google_search_console.py`、`competitor.py`（**无 AI Visibility / Citation 工具**）

**OpenSEO 官方文档（B 级）**
- `https://openseo.so/docs/ai-visibility`（Research / Explorer / Tracking / Competitors and Citations / Credits and cost）
- `https://openseo.so/docs/skills/ai-prompt-research`（"Prompt data covers US English only"；"not from answers OpenSEO collected for you"；"no AI search volume"；"Each research call uses usage credits. Results are cached for 24 hours."）
- `https://openseo.so/docs/skills/ai-visibility-audit`（"how often you are mentioned or cited"；"do not measure every AI conversation"；"no change guarantees a mention or citation"）
- `https://openseo.so/pricing`（$10/mo 含 $10 usage；"About $0.002 per check"；top-up credits 不过期）
- `https://openseo.so/llms.txt`（"Research tools spend credits (1,000 credits = $1)"；搜索/分析类免 credits 清单；自托管需自备 `DATAFORSEO_API_KEY` / `OPENROUTER_API_KEY`）
- `https://openseo.so/docs/mcp`（托管端点 `https://app.openseo.so/mcp`；首次连接走登录授权，headless/CI 用 API key）

**上游开源源码（C 级，`every-app/open-seo`，MIT，`main` 分支，2026-10-25 实读）**
- `src/shared/ai-visibility.ts`：`AI_RECORD_COST_USD = 0.0012`、`AI_LIVE_RECORD_COST_USD = 0.004`、`AI_UNSUPPORTED_LOCATIONS`（chatgpt: `2275,2344,2831,2832,2833,2862`）、`aiMarketLabel()`（market = `locationCode · languageCode`）
- `src/shared/keyword-locations.ts`：`SERP_LANGUAGE_OPTIONS` 含 `zh-CN` / `zh-TW`；`LOCATION_OPTIONS` **无中国大陆条目**；location→language 映射中 `zh-CN` 仅 `2702`（Singapore），`zh-TW` 为 `2344`（Hong Kong）/ `2158`（Taiwan）
- `src/shared/prompt-search-countries.ts`：`WEB_SEARCH_COUNTRY_CODES` 含 `CN`；`CLAUDE_COUNTRIES` 含 `CN`；`gemini: []`（不支持 country）
- `src/server/lib/dataforseo/shared.ts`：`CHATGPT_LOCATION_CODE = 2840`、`CHATGPT_LANGUAGE_CODE = "en"`
- `src/server/features/ai-visibility/services/aiPromptResearch.ts`：L103 注释「DataForSEO has ChatGPT prompt data only in US English」；调用 `assertPaidAiSearchPlan`
- `src/server/features/ai-search/services/access.ts`：L5「Prompt tracking only needs credits; the costlier AI searches need the plan.」
- `src/server/features/ai-visibility/services/aiVisibilityMatching.ts`：L82–96（mentioned / cited 判定；正文中的 URL/email 不算提及）
- `src/server/features/ai-visibility/services/aiVisibilityMarket.ts`：`applyMarket` / `marketError`（locationCode 必须来自 `LOCATION_OPTIONS`；languageCode 必须属于该 country 的语言子集）
- `src/server/features/ai-visibility/services/aiVisibilityCost.ts`：`estimateCost`（queued vs live、`monthlyCostUsd`、DataForSEO 未配置告警）
- `src/server/mcp/tools/ai-visibility-tools.ts`：tool 名 13 个（`generate_ai_visibility_prompts` / `complete_ai_research_setup` / `research_ai_visibility_prompts` / `get_ai_visibility_tracker` / `save_ai_visibility_tracker` / `estimate_ai_visibility_cost` / `set_ai_visibility_schedule` / `run_ai_visibility_check` / `get_ai_visibility_run` / `get_ai_visibility_results` / `get_ai_visibility_answer` / `get_ai_visibility_sources` / `get_ai_visibility_trend` / `export_ai_visibility_data`）；L356 趋势口径与「Uses no credits」
- `src/server/mcp/tools/explore-prompt.ts`：`explore_prompt` 入参与「Requires a paid plan in hosted mode」「Cached answers are free for seven days」

---

> **归档说明（2026-11-09 编排方补注）**
> 本文档为 2026-10-25 的实证记录，**描述的是当时的状态**。
> 相关代码在 develop 上已被后续实现超越（例如 `backend/routers/citation_tracker.py` 的
> Jina key 读取已改为 `getattr(settings, "JINA_READER_API_KEY", None)`，
> 旧的 `get_jina_reader_api_key` helper 已不存在）。
> ⛔ 文中出现的函数名/接口形状/行号**不得作为现状依据**，仅作历史决策依据。
