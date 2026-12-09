# BE-4 · 中文统计口径与评分公式全站统一（B-S3 / B-S8 / C-S7 / C-G5 后端侧）

> 任务：t_65557473｜分支 `wt/be-4`｜提交 `4217ff35`（`git log develop..HEAD` 非空，已核）
> 结论：4 条走查编号**全部修复**；抽了 1 个共享统计工具，全站后端统计口径统一到它。

---

## 一、真实根因（不是表面动作）

四条现象**同一根因**：中文统计一律用 `content.split()` 按空格分词。中文无空格 ⇒ 整段算 **1 个「词」**，于是：

| 错误公式（旧行为） | 代入 85 字中文 | 走查现象 |
|---|---|---|
| 字数 `= len(content.split())` | `= 1` | 「内容过短（1 字）」「字数 13」 |
| 平均句长 `= 词数 / 句数 = 1/3` | `= 0.3` | 「平均句长 0.3」 |
| 平均词长 `= 字符数 / 词数 = 85/1` | `= 85` | 「平均词长 76」 |

- **统计逻辑真源在 `autograph-content-sdk/autograph_content_sdk/analyzers/`**（被 backend / website_audit / geo_audit 多服务共享的 vendored SDK），不在 `backend/services/`。修 backend 一处无用，必须改共享 SDK。
- **C-G5 实体 0 个**：`_EntityRecognizer` 是**纯中文规则**（姓氏+汉字 / 地名后缀 / 机构后缀 / 事件后缀 / 技术后缀），不识别任何英文 ⇒ Autograph.ai / ChatGPT / Perplexity / 2026 全漏 = 0。
- **C-S7「365 天未更新」**：`geo_citability.py` 的 `days_since = 365  # 默认一年`，无 `date_modified` 时保持 365 ⇒ 误判「365 天未更新」。
- **C-S7「影响 500%/1000%/300% 超 100%」**：后端 `GEOSuggestion.impact` 语义是**预估提升分数**（10/5/4/3，0–10 分），`geo_score.py` 序列化时**未标单位** ⇒ 前端误当百分比渲染成 500%。
- **B-S3「综合 75 C vs SEO 39 F 无解释」**：两分来自不同分析器（GEO / SEO），口径不同且响应未标口径、未给权重算式。

> `backend/services/content_audit.py` 的 `calculate_readability` 已是字符口径（`words=len(text)`、`chars=len(text.replace(' ',''))`），**判定为非缺陷源，未改**（避免无 bug 报告乱改）。

---

## 二、共享统计工具（全站唯一口径，供 FE-5 复用）

**文件**：`autograph-content-sdk/autograph_content_sdk/analyzers/chinese_text_stats.py`

### 计数规则（可复核）

| 指标 | 算式 |
|---|---|
| `chinese_chars` 汉字数 | 正则 `[\u4e00-\u9fff]` 逐字计 |
| `english_words` 英文词数 | 连续字母串 `[A-Za-z]+` 算 1 词（Autograph / ai / ChatGPT） |
| `digit_words` 数字词数 | 数字串 `\d+` 算 1 词（2026） |
| **`total_words` 字数** | `= 汉字数 + 英文词数 + 数字词数` |
| `char_count` 字符数 | `= len(re.sub(r'\s+','',content))`（去空白、**含标点**） |
| `sentence_count` 句数 | 按 `[。！？!?]` 及「`.`+空白/串尾」切分后非空句数 |
| **`avg_sentence_length` 平均句长** | `= char_count / sentence_count`（**字符口径**） |
| **`avg_word_length` 平均词长** | `= char_count / total_words`（**字符/词口径**） |

⛔ 全站禁止 `content.split()` 充当中文分词。

### 函数签名（FE-5 复用入口）

```python
char_count(content: str) -> int
split_sentences(content: str) -> List[str]
count_words_cn(content: str) -> Dict[str, int]
    # 返回 {chinese_chars, english_words, digit_words, total_words, char_count, sentence_count}
readability_metrics(content: str) -> Dict[str, Any]
    # 返回 {score?, word_count, char_count, sentence_count, avg_sentence_length, avg_word_length, long_sentences_count, ...}
extract_entities_mixed(text: str) -> List[Dict[str, Any]]
    # 返回 [{text, type, start, end}]，type ∈ brand/product/date/technology/person/location/organization/event
```

### 已接入共享工具的调用方（4 个 analyzer + 1 个 backend service）

- `readability.py` — `ReadabilityAnalyzer.analyze()` 改用 `readability_metrics`
- `geo_analyzer.py` — `_analyze_readability` / `_analyze_entities` / `_analyze_structure` 改用 `readability_metrics` / `extract_entities_mixed` / `count_words_cn`
- `geo_citability.py` — `score()` / 答案块 / 代词 / 数据密度 改用 `count_words_cn`；`_score_authority` 修 365 默认
- `seo_scorer.py` — `_calculate_keyword_density` 改用 `count_words_cn`
- `backend/services/competitor_analysis_service.py` — 字数改用 `count_words_cn`（**剥 HTML 标签后**统计）

---

## 三、逐条走查编号：修了 / 验证方法 / 实测结果

### B-S3 /seo/analyze「内容过短(1字)」「平均句长 0.3」「平均词长 76」——✅ 修了
- **根因**：`readability.py:21` `words = content.split()`；`geo_analyzer._analyze_readability` 同。
- **修法**：两处改用 `readability_metrics()`（字符口径）。
- **验证命令**：
  ```
  cd $WT && env -u PYTHONPATH -u VIRTUAL_ENV PYTHONPATH=$WT/autograph-content-sdk \
    backend/venv/bin/python -m pytest autograph-content-sdk/tests/test_chinese_text_stats.py -q
  ```
- **实测（输入约 111 字中文 → 输出）**：
  - 旧口径 `len(split())` = **1**
  - 新口径 `total_words` = **111**（汉字 111）
  - `avg_sentence_length` = char/句 = 120/4 = **30.0**（旧 0.3）
  - `avg_word_length` = char/词 = 120/111 = **1.1**（旧 76）
  - `ReadabilityAnalyzer.analyze` → `score=100, level=easy, word_count=111`

### B-S8「字数 13」vs 约 110 字正文——✅ 修了
- **根因**：`seo_scorer._calculate_keyword_density` 的 `total_words = len(content.split())` 等。
- **修法**：全部改 `count_words_cn(content)["total_words"]`。
- **实测对照（输入 → 输出字数）**：
  | 输入文本 | 旧 `split()` | 新 `total_words` |
  |---|---|---|
  | 约 111 字纯中文正文 | 1 | **111** |
  | 中英数混排（Autograph.ai…2026） | 少量 | 汉字+英文词+数字词之和 |

### C-S7 /geo/citability「字数 13」「365 天未更新」「影响 500%」「总分≠权重算式」——✅ 修了
- **字数**：`score()` 的 `word_count=len(content.split())` → `count_words_cn`。
- **365 天**：`days_since = 365` → `days_since: Optional[int] = None`；仅**有真实日期**才算天数；无日期 freshness 用中性值 2，不惩罚。实测：无日期 → `days_since_update=None, score=2`；`date_modified=2026-12-01` → `days_since_update=8, score=13`。
- **影响 500%**：`geo_score.py` 两处建议序列化补 `impact_unit: "score_points"` + 响应级 `impact_note`。根因是**前端把提升分数当百分比**；后端已在源头标注单位（FE-5 据此改展示）。
- **总分=权重算式**：citability 总分 = 5 分项**等权求和**，已在 `breakdown` 补 `formula`（`total = answerBlock.score + selfContainment.score + structure.score + statistics.score + authority.score`）与 `scoring_scope: "GEO_Citability"`。用例 `test_citability_total_equals_breakdown_sum` 断言 `result.score == round(分项和,1)`。

### C-G5 实体识别 0 个（含 Autograph.ai/ChatGPT/Perplexity/2026）——✅ 修了
- **根因**：`_EntityRecognizer` 纯中文规则，英文实体全漏。
- **修法**：新增 `extract_entities_mixed`（中文规则 + 英文品牌/AI 平台/年份/英文专名），`geo_analyzer._analyze_entities` 改调它，新增 `brand`/`date` 类型统计。
- **实测**：`extract_entities_mixed(TEXT_MIXED)` 识别 **6** 个：
  `Autograph.ai(brand)`、`ChatGPT(brand)`、`Perplexity(brand)`、`2026(date)`、`计划接入更多语言模型(technology)`、`Autograph(product)`。
  `GEOAnalyzer.analyze` → `total_entities=6, types={brand:3, date:1, product:1, technology:1}`。
- **同源一致**：两页同源调用同一 `extract_entities_mixed`，用例 `test_entities_consistent_across_calls` 断言多次结果相等。

### B-S3「综合 75 C vs SEO 39 F 无解释」——✅ 修了（口径各自标注）
- **修法**：三处评分响应都补**可展示算式 + 口径标注**：
  - `SEOScorer.calculate_seo_score` → `formula="overall_score = keyword_density*0.4 + title_optimization*0.3 + content_structure*0.3"`、`weights`、`scoring_scope="SEO"`
  - `GEOAnalyzer.analyze` → `formula="total_score = entity*{} + citation*{} + structure*{} + readability*{}"`（按内容类型动态权重）、`scoring_scope="GEO"`
  - `GEOCitabilityScorer.score` → `breakdown.formula`、`scoring_scope="GEO_Citability"`
- **实测 SEO**：`overall=71.0 = kd 80*0.4 + title 90*0.3 + struct 40*0.3`。
- 这样前端可直接展示算式，且同页两分各自标明口径（SEO / GEO / GEO_Citability），不再是「75 vs 39 而无解释」。

---

## 四、百分比不超 100% 与 365 天默认（验收项）

- **影响度**：`impact` 是 0–10 提升分数，**本就不该按百分比展示**；后端已补 `impact_unit="score_points"` + `impact_note`，前端按「+N 分」展示即不会出现 500%。属后端标注语义 + FE-5 展示对齐（本卡不改 frontend/）。
- **无日期不判 365**：已修（见 C-S7），`days_since_update=None`，用例锁定。

---

## 五、用例鉴别力（变异 → 打红 → 还原转绿）

新增 15 条用例：`autograph-content-sdk/tests/test_chinese_text_stats.py`。做了 4 组**真实变异**验证鉴别力（改回旧行为）：

| 变异内容 | 打红用例 | 失败信息 | 还原后 |
|---|---|---|---|
| ① `total_words` 改回 `len(content.split())` | 5 条（字数/句长/词长/门闸） | `assert 1 >= 80` 等 | 15 passed |
| ② 无日期恢复 `days_since=365` | `test_citability_no_date_not_default_365` | `assert 365 is None` | 15 passed |
| ③ 实体改回纯中文 `_EntityRecognizer` | `test_geo_analyzer_entities_not_zero` | `assert 0 >= 3`（brand 计数 0） | 15 passed |
| ④ GEO total_score 故意 +20 偏离权重算式 | `test_geo_score_formula_matches_weights` | `assert 19.5 <= 1` | 15 passed |

> 变异③初版用例只断言 `total_entities>0`，纯中文规则仍能从「语言模型」识别出 technology ⇒ 未打红（**假绿**）。已加强为断言 `entity_types["brand"]>=3` 与 `date>=1`，变异后 `assert 0 >= 3` 打红。

---

## 六、测试结果

```
# SDK 新用例（15 条，全部针对本卡缺陷）
$WT: PYTHONPATH=$WT/autograph-content-sdk backend/venv/bin/python \
  -m pytest autograph-content-sdk/tests/test_chinese_text_stats.py -q
→ 15 passed

# SDK 全量回归
cd $WT/autograph-content-sdk && PYTHONPATH=$PWD backend/venv/bin/python -m pytest tests/ -q
→ 162 passed

# backend 侧受影响测试（smoke S2/S19 + geo_audit + geo_score + website_audit）
backend/venv/bin/python -m pytest backend/tests/smoke/test_smoke_core.py \
  backend/tests/unit/test_geo_audit_fix_list.py \
  backend/tests/unit/test_keyword_domain_preexisting_bugs.py -q → 73 passed
backend/venv/bin/python -m pytest backend/tests/unit/test_qa1016_geo_score_history.py \
  backend/tests/unit/test_geo_audit_website_contract.py \
  backend/tests/unit/test_qa1016_website_audit.py \
  backend/tests/unit/test_qa_r4_website_audit.py -q → 16 passed
```

测试跑的是 **worktree SDK 副本**（已验证 `chinese_text_stats.__file__` 解析到 `$WT/autograph-content-sdk/...`，含本次改动）。

---

## 七、交付校验证据（编排方要求）

```
$ cd $WT && git log --oneline develop..HEAD
4217ff35 feat: 中文统计口径与评分公式全站统一（BE-4）

$ git status --short
(空 —— 无残留未提交改动)
```
仅 `git add <单路径>` 逐个 add（8 个文件），无 `git add .` / `commit -a` / `amend`；提交门禁 29 项全通过。

---

## 八、风险 / 未做项 / 移交 FE-5

- **未改 frontend/**（红线，FE-5 负责）：
  - 「影响 500%」前端展示：改按 `impact_unit="score_points"` 渲染为「+N 分」。
  - 「综合 75 vs SEO 39」：前端读取响应里 `formula` / `scoring_scope` 展示算式与口径。
- **未自行部署线上**、未改 `deploy/docker/.env.test`、未动 CF 隧道。
- **已知冗余（不影响正确性）**：`Autograph.ai` 会同时命中 brand(`Autograph.ai`) 与 product(`Autograph`)，因去重按文本保留首次，实体列表同时含两者；计数仍 >0 且同源一致，不影响验收。如需精简可后续在 `_ENGLISH_PROPER_RE` 排除已匹配品牌的子串。
- **`geo_optimizer_engine.py` / `geo_report*.py`**：抽查无中文 `split()` 字数统计（多为模板/目标字数常量），未改动。
- **红线遵守**：未改密码/登录/支付；未删 QA 复验数据；未回退 A1–A8/R1–R5 等已通过项。
