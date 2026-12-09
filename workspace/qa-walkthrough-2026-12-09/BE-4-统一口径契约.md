# BE-4 · 统计与评分统一口径契约（冻结版）

> 任务：t_c445fbed（BE-4 分解根卡）｜分支 `wt/t_c445fbed`｜基线 `ad84e227`
> 本文是**唯一契约**：字数 / 句长 / 词长 / 实体数的输入、算法、边界、返回结构，以及评分口径与加权算式。
> ⛔ 后续所有共享工具与调用点迁移**必须**遵守本文，禁止另行发明口径。

---

## 一、真实根因（逐现象，均已基线代码实跑确证）

四条统计现象**同一根因**：中文统计一律用 `content.split()` 按空格分词。中文无空格 ⇒ 整段算 **1 个「词」**。

| 走查编号 | 现象 | 真实根因（文件:行） | 基线实跑证据 |
|---|---|---|---|
| B-S3 | 约110字中文显示「内容过短(1字)」「平均句长0.3」「平均词长76」 | `readability.py:21` `words=content.split()`；`geo_analyzer.py:361` 同 | 输入117中文字符→旧`split()`=**1**；旧句长=词数/句数=1/2=**0.5**；旧词长=字符数/词数=117/1=**117** |
| B-S8 / C-S7 | 「字数 13」vs 约110字正文 | `seo_scorer.py:_calculate_keyword_density`、`geo_citability.py:289/425/468/506/608` 均 `len(split())` | 中英数混排旧`split()`=**7**（走查样例=13）；正确口径=**36**(汉字32+英文词4) |
| C-G5 | 实体识别 0 个（含 Autograph.ai/ChatGPT/Perplexity/2026） | `geo_analyzer.py:783 _EntityRecognizer` **纯中文规则**（姓氏+汉字/地名/机构/事件/技术后缀），不识别任何英文/数字 | 混排文本 `total_entities=1`，其中英文名词命中 **0**（唯一命中是「年接入更多语言模型」technology） |
| C-S7 | 无日期文本判「内容已365天未更新」 | `geo_citability.py:637` `days_since=365 # 默认一年`，`date_modified=None` 时保持365 | 静态确证；冻结要求无日期不得默认365 |
| B-S3 | 同页「综合评分75 C」vs「SEO 39 F」无解释 | 两分**不同分析器不同口径**：SEO=`seo_scorer`（关键词密度/标题/结构），GEO=`geo_analyzer`（实体/引用/结构/可读性）；响应未标 scope/公式 | 实跑 SEO overall=**55**=kd40*0.4+title90*0.3+struct40*0.3；GEO score=**74**=entity100*0.3+cit55*0.25+struct55*0.25+read85*0.2 |
| C-S7 | 「影响 500%/1000%/300%」超100% | 后端 `GEOSuggestion.impact` 语义是**预估提升分**（10/5/4/3，0–10分），`geo_score.py` 序列化**未标单位**⇒前端误当百分比 | 静态确证 |
| C-G5 | 「另一页 30 实体」 | 非不同算法：`geo_analyzer.py:210` `entities=entities[:20]`（**返回截断到20**），不同页调 `geo.py:/analyze`(存total) vs 优化引擎按 `entities` 列表长度计 | 截断上限20；「30」来自把 density 阈值/另一计数误当实体数，需调用点对齐 `total_entities` |

**非缺陷源（勿误改）**：`content_audit.py:146 calculate_readability` 已是字符口径（`words=len(text)`、`chars=len(text.replace(' ',''))`、`avg_sentence_length=chars/句数`）——判定为**正确**，仅 `word_count` 命名有歧义（实为字符数）。

---

## 二、冻结契约：文本统计四指标

### 2.1 输入
- 入参 `content: str`，统一为**原始文本**。
- ⛔ 若上游是 HTML，调用方必须**先剥标签**（`re.sub(r'<[^>]+>','','')`）再传入；共享工具不负责去 HTML。

### 2.2 计数算法（中英数混排字符计数规则）

| 指标 | 算式 | 边界 |
|---|---|---|
| `chinese_chars` 汉字数 | 正则 `[\u4e00-\u9fff]` 逐字计 | 含扩展A区可放宽到 `[\u3400-\u9fff]` |
| `english_words` 英文词数 | 连续字母串 `[A-Za-z]+` 计 1 词 | `Autograph`/`ai`/`ChatGPT`/`Perplexity` 各 1；`Autograph.ai` 命中2词（点分） |
| `digit_words` 数字词数 | 数字串 `\d+` 计 1 词 | `2026`→1 |
| **`total_words` 字数（唯一对外口径）** | `= chinese_chars + english_words + digit_words` | 空/纯空白 → 0 |
| `char_count` 字符数 | `= len(re.sub(r'\s+','',content))` | 去空白、**含标点** |
| `sentence_count` 句数 | 按 `[。！？!?]` 及「`.`+空白/串尾」切分后非空句数 | 无终止符 → 整段算1句 |
| **`avg_sentence_length` 平均句长（字符口径）** | `= char_count / sentence_count` | 句数0 → 0（不抛错） |
| **`avg_word_length` 平均词长（字符/词口径）** | `= char_count / total_words` | 词数0 → 0 |

⛔ **全站禁止** `content.split()` 充当中文分词 / 字数 / 词长算法。

### 2.3 「输入文本 → 输出字数」预期对照（实跑数字）

| 输入文本 | 旧 `len(split())` | 新 `total_words` | 说明 |
|---|---|---|---|
| 约110字纯中文正文（117字符含标点） | **1** | **109** | 汉字109，落在合理区间 ✓ |
| 中英数混排「Autograph.ai…2026…ChatGPT…Perplexity…」 | **7** | **36** | 汉字32+英文词4 |
| 走查「约110字中文显示13」的混排样例 | 13 | ≈110 区间 | 走查现象复现同源 |

### 2.4 实体数

- 候选来源：**中文规则**（姓氏+汉字人名 / 地名后缀 / 机构后缀 / 事件后缀 / 技术后缀）**∪ 英文/数字规则**（英文品牌名、AI平台名、英文专名 `[A-Za-z][A-Za-z.]+`、年份 `\d{4}`）。
- 一致性要求：同一文本、同一工具函数 ⇒ 不同页面/入口结果**必须相等**；以 `total_entities`（**全量计数，不截断**）为唯一对外实体数。
- ⛔ `entities` 列表可截断展示（如 `[:20]`），但 **`total_entities` 必须是未截断全量**；调用点一律读 `total_entities`，禁止 `len(entities_list)`。
- 返回结构：`[{text, type, start, end}]`，`type ∈ {brand, product, date, technology, person, location, organization, event}`。

### 2.5 返回结构（共享工具统一）

```python
count_words_cn(content) -> {
  chinese_chars, english_words, digit_words, total_words, char_count, sentence_count
}
readability_metrics(content) -> {
  word_count, char_count, sentence_count,
  avg_sentence_length,        # 字符口径
  avg_word_length,            # 字符/词口径
  long_sentences_count,       # 按 avg_sentence_length>25 判（字符口径），禁 split()
  score, level, issues
}
extract_entities_mixed(text) -> [{text, type, start, end}]
```

---

## 三、冻结契约：评分口径与总分加权算式

### 3.1 各评分代表什么口径

| 评分 | 来源 | 口径含义 | 权重算式 |
|---|---|---|---|
| **SEO 分** | `seo_scorer.SEOScorer.calculate_seo_score` | 搜索引擎优化度（关键词密度/标题优化/内容结构） | `overall = keyword_density*0.4 + title_optimization*0.3 + content_structure*0.3` |
| **GEO 分** | `geo_analyzer.GEOAnalyzer.analyze` | AI 引用/生成优化度（实体/引用友好/结构/可读性），**权重按内容类型动态** | `total = int(entity*W_e + citation*W_c + structure*W_s + readability*W_r)`；`W_*` 取自 `ContentTypeConfig.get_weights()`（见 §3.3） |
| **Citability 分** | `geo_citability.GEOCitabilityScorer.score` | 可引用性（答案块/自包含/结构/数据/权威），**5项等权** | `total = answerBlock + selfContainment + structure + statistics + authority` |

### 3.2 「同页75 vs 39」的裁决
- 两分**合法共存但口径不同**：GEO 74(C) 与 SEO 55 是两套分析器。页面必须**各自标注 scope**（`scoring_scope: "GEO" / "SEO" / "GEO_Citability"`）并展示上表算式。
- **GEO 74 自洽性依据**：分项 entity=100/citation=55/structure=55/readability=85，用 §3.3 权威 `article` 权重 → `int(100*.3 + 55*.25 + 55*.25 + 85*.2) = int(74.5) = 74` ✅。（若误用 doubao 平台适配权重会得 `int(75.25)=75`，与示例不符——反向证明权重表必须用 `get_weights()` 那套。）
- ⛔ 不得用一个分数掩盖另一个；不得让总分脱离页面列出的权重算式。

### 3.3 GEO 动态权重（内容类型 → 权重）
**权威来源 = `autograph-content-sdk/autograph_content_sdk/analyzers/geo_config.py` 的 `ContentTypeConfig.get_weights(content_type)`**（`geo_analyzer.py:63,103` 实际调用它取权重，`:118-124` 做加权和）。以下为该函数实跑值：

| content_type | entity | citation | structure | readability | 合计 |
|---|---|---|---|---|---|
| `article`（= `DEFAULT_WEIGHTS`） | 0.30 | 0.25 | 0.25 | 0.20 | 1.00 |
| `post` | 0.35 | 0.20 | 0.20 | 0.25 | 1.00 |
| `ad` | 0.35 | 0.30 | 0.15 | 0.20 | 1.00 |
| `email` | 0.25 | 0.20 | 0.30 | 0.25 | 1.00 |
| `script` | 0.30 | 0.20 | 0.30 | 0.20 | 1.00 |
| `summary` | 0.25 | 0.35 | 0.20 | 0.20 | 1.00 |
| 未识别类型（fallback） | 0.30 | 0.25 | 0.25 | 0.20 | 1.00 |

> ⚠️ **两套权重勿混**：`geo_analyzer.py` 里另有**平台适配权重**（`_analyze_platform_fit`，`doubao`/`wenxin`/`kimi`…共 14 个 AI 平台，见 `geo_analyzer.py:455+`）。那套是「某 AI 平台偏好」口径，**不是** GEO 总分的加权依据。契约原稿误把 `doubao` 的 `entity.35/structure.30/citation.20/readability.15` 当成 `article` 内容类型权重，已订正。下游 FE-5 / t_65557473 回传 `weights` 时**只能用 `ContentTypeConfig.get_weights()` 这套**。
>
> ⛔ 响应必须回传**实际用于加权的 `weights`**（即 `get_weights()` 返回值），不得硬编码、不得用平台适配权重冒充。

### 3.4 影响度（impact）单位
- `impact` = **预估提升分**（0–10），**不是百分比**。
- 序列化必须带 `impact_unit: "score_points"` + 响应级 `impact_note`；前端按「+N 分」展示。
- ⛔ 展示层禁止对 `impact` 拼 `%`；任何百分比字段必须 `[0,100]` 夹紧。

---

## 四、受影响入口 / 函数 / 现有测试清单（迁移指导）

### 4.1 必改的统计缺陷源（共享 SDK，多服务共用）
| 文件:行 | 函数 | 缺陷 | 改用 |
|---|---|---|---|
| `analyzers/readability.py:21,27,28,29` | `ReadabilityAnalyzer.analyze` | `split()` 算词数/句长/词长/长句 | `readability_metrics()` |
| `analyzers/geo_analyzer.py:361,367` | `GEOAnalyzer._analyze_readability` | `split()` | `readability_metrics()` |
| `analyzers/geo_analyzer.py:188` | `_analyze_entities`（density） | `len(split())` 当词数 | `count_words_cn()['total_words']` |
| `analyzers/geo_analyzer.py:783-944` | `_EntityRecognizer.extract_entities` | 纯中文规则漏英文 | `extract_entities_mixed()` |
| `analyzers/geo_analyzer.py:210` | `_analyze_entities` 返回 | `entities[:20]` 截断 | `total_entities` 保持全量 |
| `analyzers/geo_citability.py:289,425,468,506,608` | `score`/答案块/代词/数据密度 | `split()` | `count_words_cn()` |
| `analyzers/geo_citability.py:637,660` | `_score_authority` | `days_since=365` 默认 | 无日期→`days_since_update=None`+中性freshness |
| `analyzers/seo_scorer.py:_calculate_keyword_density` | 密度分母 | `split()` | `count_words_cn()` |

### 4.2 backend/services / routers 调用点
| 文件:行 | 说明 |
|---|---|
| `backend/services/competitor_analysis_service.py:253` | `word_count=len(content.split())` → 剥HTML后 `count_words_cn()` |
| `backend/services/website_audit_service.py:222` | `word_count=len(content.split())` → 同上 |
| `backend/services/content_audit.py:146` | **已正确**（字符口径），仅建议 `word_count` 改名 `char_count` 消歧义，非必须 |
| `backend/services/website_geo_audit_service.py` | 读 `entity_score.entities` → 改读 `total_entities` |
| `backend/routers/geo.py:148` | 已存 `total_entities`，前端对齐 |
| `backend/routers/geo_score.py:235,342` | `impact` 序列化补 `impact_unit` |
| `backend/services/geo_optimizer_engine.py` | 抽查无中文 split 字数统计（模板/常量），读 `total_entities` 对齐 |
| `backend/services/geo_report*.py` | 抽查无 split 字数统计，未改 |

### 4.3 现有测试 / 新增用例
- 新增：`autograph-content-sdk/tests/test_chinese_text_stats.py`（覆盖110字中文、中英数混排、英文实体、无日期不365、总分=权重算式）。
- 受影响回归：`backend/tests/unit/test_geo_audit_fix_list.py`、`test_keyword_domain_preexisting_bugs.py`、`test_geo_audit_website_contract.py`、`test_qa1016_geo_score_history.py`、`test_qa1016_website_audit.py`、`test_qa_r4_website_audit.py`、`backend/tests/smoke/test_smoke_core.py`。
- **鉴别力**（变异→打红→还原转绿）：①`total_words` 改回 `split()`→字数/可读性用例打红；②无日期恢复365→`test_citability_no_date_not_default_365` 打红；③实体改回纯中文→断言 brand≥3/date≥1 打红（仅断言>0会假绿，纯中文仍能识别technology）；④GEO总分偏离权重+20→`test_geo_score_formula_matches_weights` 打红。

---

## 五、调用点迁移三原则
1. **单点**：字数/句长/词长/实体一律经共享工具，禁止各处自写 `split()`。
2. **剥HTML再统计**：HTML 来源由调用方剥标签后传入。
3. **读 total 不读 len(list)**：实体数一律 `total_entities`；评分一律回传 `weights`+`formula`+`scoring_scope`；`impact` 一律带 `impact_unit`。

---
*实跑环境：主仓 `backend/venv` + `PYTHONPATH=$WT/autograph-content-sdk`，`env -u PYTHONPATH -u VIRTUAL_ENV`。所有数字为基线代码真实输出，非估算。*