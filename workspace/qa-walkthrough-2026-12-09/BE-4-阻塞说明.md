# BE-4 阻塞说明（t_65557473）

> 状态：本轮上下文预算内完成了**全部根因定位**，尚未实施代码改动。为不硬猜硬做，先 block，下一轮基于本文根因表直接实施。

## 一、唯一事实源：统计逻辑在 SDK，不在 backend/services/

真正的字数/句长/词长/实体/评分实现都在 `autograph-content-sdk/autograph_content_sdk/analyzers/`：
- `readability.py` — `ReadabilityAnalyzer.analyze()`
- `content.py` — `ContentAnalyzer.count_words()`（**口径正确，勿动**）
- `geo_analyzer.py` — `GEOAnalyzer._analyze_readability()` / `_EntityRecognizer`
- `geo_citability.py` — `GEOCitabilityScorer.score()` / `_score_authority()`
- `seo_scorer.py` — `SEOScorer`（B-S3 的 SEO 分来源，待进一步确认）
- `stats.py` — `ContentStatsCalculator`（聚合入口）

`backend/services/content_audit.py` 的 `calculate_readability` 已是字符口径（`chars = len(text.replace(' ',''))`），**不是缺陷源**。

## 二、逐条根因（已读代码确证）

### B-S3 /seo/analyze「内容过短(1字)」「平均句长 0.3」「平均词长 76」
- 根因：`readability.py:21` `words = content.split()` 按空格分词。中文无空格 → 整段算 1 个"词"。
- `avg_sentence_length = len(words)/len(sentences)` = 1/3 ≈ 0.3
- `avg_word_length = chars/len(words)` = 85/1 ≈ 76
- `long_sentences = [s for s in sentences if len(s.split()) > 25]` 同样按空格，中文永不触发。
- 同源问题：`geo_analyzer.py:361` `_analyze_readability` 也用 `content.split()` → C-G5「13 字」「平均句子长度 3.2」「内容过短（1 词）」。

### C-S7 citability「字数 13」「内容已 365 天未更新」「影响 500%」
- 根因1（字数）：`geo_citability.py:289` `word_count = len(content.split())` 按空格 → 英文词数 13，非中文字数。
- 根因2（365天）：`geo_citability.py:637` `days_since = 365  # 默认一年`；无 `date_modified` 时保持 365 → 判「内容已 365 天未更新」。验收要求：无日期不得默认判 365。
- 根因3（影响%）：后端 `GEOSuggestion.impact` 是整数（10/5/4/3，语义是「预估提升分」），需确认前端 GEOCitability.vue 是否把它当百分比渲染（×/显示 %）。属 FE-5 展示层，后端需确认 impact 语义并注明。

### C-G5 实体识别 0 个（含 Autograph.ai/ChatGPT/Perplexity/2026）vs 另一页 30
- 根因：`geo_analyzer.py` `_EntityRecognizer` 是**纯中文规则**（姓氏+汉字、地名后缀、机构后缀、事件后缀、技术后缀），**不识别任何英文实体** → Autograph.ai/ChatGPT/Perplexity/2026 全漏 → 0 个。
- 「另一页 30」需确认：GEOAnalyze.vue 与 GEOOptimize.vue 是否调用了不同后端路径/不同实体统计（待下一轮核对两页的实际 API 与数据）。

### B-S3「综合评分 75 C」vs「SEO 39 F」
- 两个分来自不同分析器（综合=GEO/quality，SEO=`seo_scorer.py`），口径不同且页面未标注。验收要求：把权重算式写进 API 响应 + 各自标注口径。`seo_scorer.py` 具体算式待下一轮读取确认。

## 三、下一步实施清单（下一轮直接照此做）
1. 抽共享中文统计工具（建议落 `backend/services/chinese_text_stats.py` 或改 SDK 内统一 `tokenize_for_stats()`）：字数=汉字数+英文单词数（复用 `ContentAnalyzer.count_words` 口径）；句长/词长一律**字符口径**，给出算式；⛔ 全站禁止 `content.split()` 作中文分词。
2. 改 `readability.py` / `geo_analyzer._analyze_readability` / `geo_citability.score` 三处，改用共享工具。
3. `geo_citability._score_authority`：无 `date_modified` → 不判 365，freshness 用「未知」中性处理，`days_since_update` 返回 null/None 并注明。
4. 实体识别补英文实体（品牌名/产品名/AI平台名/年份），保证「含 Autograph.ai/ChatGPT/Perplexity/2026 的文本识别不为 0」，且各页同源。
5. 评分：GEOAnalyzer.analyze 已返回 `weights`；确认响应里含可展示算式（总分=Σ 维度分×权重），各页不同口径评分各自标注。
6. 用例：覆盖「110 字中文」「中英数混排」「含英文品牌/AI平台名」样例；变异（改回 `content.split()`）→ 打红；还原 → 转绿。
7. 报告写 `BE-4-report.md`：逐条走查编号（B-S3/B-S8/C-S7/C-G5）给「修了/未修/误报 → 验证方法 → 命令+关键数字」；写出共享工具入口与函数签名供 FE-5 复用。

## 四、环境/红线备忘
- worktree `t_65557473`，分支 `wt/be-4`，基线 `ad84e227`，当前工作区干净（无残留改动）。
- ⛔ 不改 frontend/（FE-5 负责）；⛔ 不自行部署；⛔ git 只 add 单路径；⛔ 报告不含口令。
- 后端测试：仓库根 `pytest`（testpaths=backend/tests），venv `backend/venv`；SDK 在 `autograph-content-sdk`。
