# GEO SEO 智能增长功能设计方案

> 本文档基于 Sorank 功能研究，为项目制定可落地的功能实现方案。
> 版本：v1.0 | 日期：2026-09-04

---

## 目录

1. [GEO Citability Score](#1-geo-citability-score)
2. [Quick-Win 关键词检测](#2-quick-win-关键词检测)
3. [流量波动预警](#3-流量波动预警)
4. [Answer Block 检测/建议](#4-answer-block-检测建议)
5. [历史数据存储](#5-历史数据存储)
6. [AI 对话式分析](#6-ai-对话式分析)
7. [MCP 服务](#7-mcp-服务)

---

## 1. GEO Citability Score

### 1.1 功能概述

**功能描述**：评估内容被 AI 搜索引擎（ChatGPT、Perplexity、Claude、Gemini）引用的可能性，返回 0-100 的可引用性评分。

**核心价值**：
- 预发布内容质量把控
- 存量内容优化优先级排序
- 直观量化 GEO 优化效果

### 1.2 评分算法

基于 Princeton/Georgia Tech/IIT Delhi 2024 研究，采用 100 分制评分：

| 维度 | 权重 | 评估要点 |
|------|------|----------|
| Answer Block Quality | 30% | 定义模式、前置答案块 |
| Passage Self-Containment | 25% | 段落独立性、代词依赖度 |
| Structural Extractability | 20% | Schema 完整性、标题层级 |
| Statistical Density | 15% | 数据点密度、来源标注 |
| Authority & Freshness | 10% | 作者信息、更新时间 |

### 1.3 数据模型

```typescript
// GEO 评分结果
interface GEOCitabilityResult {
  url: string;
  score: number;                    // 0-100 总分

  // 分项得分
  breakdown: {
    answerBlock: {
      score: number;                // 0-30
      definitionsFound: number;     // 找到的定义模式数
      answerBlocksFound: number;     // 找到的答案块数
      totalHeadings: number;        // 总标题数
      coverage: number;              // 答案块覆盖率 0-1
    };
    selfContainment: {
      score: number;                // 0-25
      pronounRatio: number;          // 代词依赖比例 0-1
      standalonePassages: number;    // 独立段落数
      totalPassages: number;         // 总段落数
    };
    structure: {
      score: number;                // 0-20
      schemaTypes: string[];        // 检测到的 Schema 类型
      missingSchemas: string[];     // 缺失的 Schema
      headingHierarchy: 'valid' | 'broken' | 'missing';
    };
    statistics: {
      score: number;                // 0-15
      statsPer500Words: number;      // 每500词数据点数
      sourcedClaims: number;         // 有来源的声明数
      totalClaims: number;           // 总声明数
    };
    authority: {
      score: number;                // 0-10
      hasNamedAuthor: boolean;
      authorSchema: boolean;
      sameAsLinks: number;
      dateModified: string | null;  // ISO 日期
      daysSinceUpdate: number;
    };
  };

  // 优化建议
  suggestions: GEOSuggestion[];

  // AI 最可能引用的句子
  quotableSentences: string[];

  // 元数据
  analyzedAt: string;
  wordCount: number;
  language: string;
}

// 优化建议
interface GEOSuggestion {
  category: 'answer_block' | 'structure' | 'statistics' | 'authority' | 'freshness';
  priority: 'high' | 'medium' | 'low';
  impact: number;                   // 预估提升分数
  title: string;
  description: string;
  example?: {
    before: string;
    after: string;
  };
}
```

### 1.4 评分算法实现

```python
class GEOCitabilityScorer:
    """
    GEO 可引用性评分器
    """

    # 评分阈值
    PUBLISH_CUTOFF = 75
    RELIABLE_CITATION_THRESHOLD = 85

    def score(self, content: Content) -> GEOCitabilityResult:
        breakdown = {
            'answerBlock': self._score_answer_block(content),
            'selfContainment': self._score_self_containment(content),
            'structure': self._score_structure(content),
            'statistics': self._score_statistics(content),
            'authority': self._score_authority(content),
        }

        total = sum(b['score'] for b in breakdown.values())

        return GEOCitabilityResult(
            url=content.url,
            score=round(total, 1),
            breakdown=breakdown,
            suggestions=self._generate_suggestions(breakdown),
            quotable_sentences=self._extract_quotable(content),
            analyzed_at=datetime.utcnow().isoformat(),
            word_count=content.word_count,
            language=content.language,
        )

    def _score_answer_block(self, content: Content) -> dict:
        """
        评分维度 1: Answer Block Quality (30分)
        """
        # 定义模式正则
        definition_patterns = [
            r'^([A-Z][^:]+)\s+is\s+',           # "X is..."
            r'^([A-Z][^:]+)\s+refers\s+to\s+',  # "X refers to..."
            r'^([A-Z][^:]+)\s+means\s+',        # "X means..."
            r'^([A-Z][^:]+)\s+describes\s+',   # "X describes..."
        ]

        definitions_found = 0
        for para in content.paragraphs[:5]:  # 前5段
            for pattern in definition_patterns:
                if re.match(pattern, para.text, re.IGNORECASE):
                    definitions_found += 1
                    break

        # 答案块检测：heading 后紧跟独立答案段落
        answer_blocks = 0
        for i, block in enumerate(content.blocks):
            if block.type == 'heading':
                # 检查下一个 block 是否是独立答案
                if i + 1 < len(content.blocks):
                    next_block = content.blocks[i + 1]
                    if next_block.type == 'paragraph':
                        if self._is_independent_answer(next_block):
                            answer_blocks += 1

        total_headings = len([b for b in content.blocks if b.type == 'heading'])
        coverage = answer_blocks / total_headings if total_headings > 0 else 0

        # 分数计算
        def_score = min(definitions_found / 3, 1) * 15  # 最多15分
        coverage_score = coverage * 15  # 最多15分

        return {
            'score': round(def_score + coverage_score, 1),
            'definitionsFound': definitions_found,
            'answerBlocksFound': answer_blocks,
            'totalHeadings': total_headings,
            'coverage': round(coverage, 2),
        }

    def _is_independent_answer(self, block: Block) -> bool:
        """
        判断段落是否是独立答案（前40-60词可独立理解）
        """
        first_60_words = ' '.join(block.text.split()[:60])
        # 简单检测：是否有完整句子开头
        return len(first_60_words) > 50 and not first_60_words.endswith(',')

    def _score_self_containment(self, content: Content) -> dict:
        """
        评分维度 2: Passage Self-Containment (25分)
        """
        standalone = 0
        total = len(content.paragraphs)

        for para in content.paragraphs:
            # 检测代词依赖（简化版）
            pronoun_ratio = self._pronoun_density(para.text)
            # 如果前几句不需要上下文也能理解
            if self._is_self_contained(para.text):
                standalone += 1

        coverage = standalone / total if total > 0 else 0

        # 分数 = 独立率 * 25
        return {
            'score': round(coverage * 25, 1),
            'pronounRatio': round(1 - coverage, 2),
            'standalonePassages': standalone,
            'totalPassages': total,
        }

    def _pronoun_density(self, text: str) -> float:
        """计算代词密度"""
        pronouns = ['he', 'she', 'it', 'they', 'this', 'that', 'these', 'those', 'we', 'you']
        words = text.lower().split()
        pronoun_count = sum(1 for w in words if w in pronouns)
        return pronoun_count / len(words) if words else 0

    def _is_self_contained(self, text: str) -> bool:
        """判断段落是否自包含"""
        first_sentence = text.split('.')[0] if '.' in text else text
        # 检查首句是否包含主语（名词短语开头）
        return len(first_sentence) > 20 and first_sentence[0].isupper()

    def _score_structure(self, content: Content) -> dict:
        """
        评分维度 3: Structural Extractability (20分)
        """
        # Schema 检测
        schema_types = self._detect_schema_types(content)
        required_schemas = ['Article', 'Organization']
        optional_schemas = ['FAQPage', 'Speakable']

        schema_score = 0
        if 'Article' in schema_types:
            schema_score += 8
        if 'Organization' in schema_types:
            schema_score += 7
        if 'FAQPage' in schema_types:
            schema_score += 3
        if 'Speakable' in schema_types:
            schema_score += 2

        # 标题层级检测
        heading_hierarchy = self._check_heading_hierarchy(content)

        hierarchy_score = 10 if heading_hierarchy == 'valid' else 5

        return {
            'score': round(schema_score + hierarchy_score, 1),
            'schemaTypes': schema_types,
            'missingSchemas': [s for s in required_schemas if s not in schema_types],
            'headingHierarchy': heading_hierarchy,
        }

    def _detect_schema_types(self, content: Content) -> list[str]:
        """检测页面包含的 Schema 类型"""
        detected = []
        for schema in content.schema_markup:
            if schema['@type']:
                detected.append(schema['@type'])
        return list(set(detected))

    def _check_heading_hierarchy(self, content: Content) -> str:
        """检查标题层级是否正确"""
        levels = []
        for block in content.blocks:
            if block.type.startswith('heading'):
                levels.append(int(block.type[-1]))

        if not levels:
            return 'missing'

        # 检查是否递增（可以有跳跃但不能递减）
        for i in range(len(levels) - 1):
            if levels[i+1] < levels[i] - 1:  # h1 -> h3 OK, h1 -> h4 不可
                return 'broken'
            if levels[i+1] < levels[i]:  # h2 -> h1 不可
                return 'broken'

        return 'valid'

    def _score_statistics(self, content: Content) -> dict:
        """
        评分维度 4: Statistical Density (15分)
        """
        # 统计数字、正则表达式
        stat_patterns = [
            r'\d+%',           # 百分比
            r'\$\d+',          # 金钱
            r'\d+k',           # 数千
            r'\d+m',           # 数百万
            r'\b\d{4}\b',      # 年份
            r'\d+\s*(people|users|customers|companies)',  # 数量
        ]

        stats_found = 0
        sourced_claims = 0
        total_claims = 0

        for para in content.paragraphs:
            has_stat = any(re.search(p, para.text) for p in stat_patterns)
            if has_stat:
                stats_found += 1

            # 检测来源标注
            has_source = any(kw in para.text.lower() for kw in ['according to', 'source:', 'data from', 'study'])
            if has_stat:
                total_claims += 1
                if has_source:
                    sourced_claims += 1

        # 每500词的数据点数
        words = content.word_count
        stats_per_500 = (stats_found / words * 500) if words > 0 else 0

        # 分数 = min(达标率, 1) * 15，5个/500词为满分
        density_score = min(stats_per_500 / 5, 1) * 10
        source_score = (sourced_claims / total_claims * 5) if total_claims > 0 else 0

        return {
            'score': round(density_score + source_score, 1),
            'statsPer500Words': round(stats_per_500, 1),
            'sourcedClaims': sourced_claims,
            'totalClaims': total_claims,
        }

    def _score_authority(self, content: Content) -> dict:
        """
        评分维度 5: Authority & Freshness (10分)
        """
        author_score = 0
        if content.author_name:
            author_score += 4
        if content.author_schema:
            author_score += 3
        if content.same_as_links >= 3:
            author_score += 3
        elif content.same_as_links > 0:
            author_score += 1

        freshness_score = 0
        days_since = content.days_since_modified
        if days_since <= 30:
            freshness_score = 5
        elif days_since <= 90:
            freshness_score = 4
        elif days_since <= 180:
            freshness_score = 3
        elif days_since <= 365:
            freshness_score = 2
        else:
            freshness_score = 1

        return {
            'score': author_score + freshness_score,
            'hasNamedAuthor': bool(content.author_name),
            'authorSchema': content.author_schema,
            'sameAsLinks': content.same_as_links,
            'dateModified': content.date_modified,
            'daysSinceUpdate': days_since,
        }

    def _generate_suggestions(self, breakdown: dict) -> list[dict]:
        """根据评分结果生成优化建议"""
        suggestions = []

        # Answer Block 建议
        if breakdown['answerBlock']['score'] < 20:
            suggestions.append({
                'category': 'answer_block',
                'priority': 'high',
                'impact': 10,
                'title': '添加 Answer Block',
                'description': '在每个 H2 标题后添加 40-60 词的独立答案段落，使用定义模式开头',
                'example': {
                    'before': 'SEO is important for...',
                    'after': 'SEO (Search Engine Optimization) is the practice of optimizing website content to rank higher in search engine results and increase organic traffic.',
                }
            })

        # Schema 建议
        missing = breakdown['structure']['missingSchemas']
        if missing:
            suggestions.append({
                'category': 'structure',
                'priority': 'medium',
                'impact': 5,
                'title': f'添加缺失的 Schema: {", ".join(missing)}',
                'description': '在页面中添加 JSON-LD Schema 标记，帮助 AI 理解内容结构',
            })

        # 统计密度建议
        if breakdown['statistics']['statsPer500Words'] < 3:
            suggestions.append({
                'category': 'statistics',
                'priority': 'medium',
                'impact': 5,
                'title': '增加统计数据和来源',
                'description': '每 500 词添加至少 3 个具体数据点，并标注来源',
            })

        # 新鲜度建议
        if breakdown['authority']['daysSinceUpdate'] > 90:
            suggestions.append({
                'category': 'freshness',
                'priority': 'low',
                'impact': 3,
                'title': '更新内容新鲜度',
                'description': f'内容已 {breakdown["authority"]["daysSinceUpdate"]} 天未更新，建议更新以提高 AI 引用率',
            })

        return sorted(suggestions, key=lambda x: x['impact'], reverse=True)

    def _extract_quotable(self, content: Content) -> list[str]:
        """提取 AI 最可能引用的句子"""
        quotable = []

        for para in content.paragraphs:
            # 优先提取：包含数据、定义、具体声明的段落
            if self._has_quotable_content(para.text):
                # 取前两句
                sentences = para.text.split('.')
                if sentences:
                    quotable.append(sentences[0].strip() + '.')

        return quotable[:2]  # 返回最多2个
```

### 1.5 API 设计

```yaml
# GET /api/v1/geo-score
# 分析 URL 的 GEO 可引用性评分

Request:
  query_params:
    url: string (required)      # 要分析的内容 URL
    include_sentences: boolean  # 是否包含可引用句子 (default: true)

Response:
  200:
    {
      "success": true,
      "data": {
        "url": "https://example.com/article",
        "score": 78.5,
        "grade": "good",        # poor < 50, fair 50-74, good 75-84, excellent >= 85
        "breakdown": {...},
        "suggestions": [...],
        "quotableSentences": [...],
        "analyzedAt": "2026-09-04T10:00:00Z"
      }
    }

  400:
    {
      "success": false,
      "error": {
        "code": "INVALID_URL",
        "message": "提供的 URL 格式无效"
      }
    }

  422:
    {
      "success": false,
      "error": {
        "code": "FETCH_FAILED",
        "message": "无法获取页面内容，请确认 URL 可访问"
      }
    }

# POST /api/v1/geo-score/batch
# 批量分析多个 URL

Request:
  body:
    {
      "urls": ["url1", "url2", ...],  # 最多 50 个
      "include_sentences": false
    }

Response:
  200:
    {
      "success": true,
      "data": {
        "results": [
          { "url": "url1", "score": 78.5, "error": null },
          { "url": "url2", "score": null, "error": "FETCH_FAILED" }
        ],
        "summary": {
          "total": 50,
          "analyzed": 48,
          "failed": 2,
          "averageScore": 72.3
        }
      }
    }
```

### 1.6 前端展示建议

```
┌────────────────────────────────────────────────────────────────┐
│                      GEO Citability Score                      │
├────────────────────────────────────────────────────────────────┤
│                                                                │
│                        ┌─────────┐                            │
│                        │   78    │  Good                     │
│                        │   /100  │                            │
│                        └─────────┘                            │
│                                                                │
│  ┌──────────────────────────────────────────────────────────┐ │
│  │ Answer Block    ████████████████░░░░░░░░░░░  22/30    │ │
│  │ Self-Contain    ██████████████░░░░░░░░░░░░░  18/25    │ │
│  │ Structure       ████████████░░░░░░░░░░░░░░  16/20    │ │
│  │ Statistics      ████████░░░░░░░░░░░░░░░░░  10/15    │ │
│  │ Authority       ██████░░░░░░░░░░░░░░░░░░░░   6/10    │ │
│  └──────────────────────────────────────────────────────────┘ │
│                                                                │
│  📊 AI 引用预测                                                │
│  ┌────────────────────────────────────────────────────────┐   │
│  │ "SEO (Search Engine Optimization) is the practice of   │   │
│  │  optimizing website content to rank higher..."         │   │
│  └────────────────────────────────────────────────────────┘   │
│                                                                │
│  💡 优化建议                                                   │
│  ┌────────────────────────────────────────────────────────┐   │
│  │ 🔴 HIGH  添加 Answer Block                              │   │
│  │    在每个 H2 后添加独立答案段落，预估 +10 分           │   │
│  ├────────────────────────────────────────────────────────┤   │
│  │ 🟡 MED  增加统计数据密度                               │   │
│  │    当前每500词2.3个数据点，建议增加到5个，预估 +5 分   │   │
│  └────────────────────────────────────────────────────────┘   │
└────────────────────────────────────────────────────────────────┘
```

### 1.7 缓存策略

```
评分结果缓存: 24 小时
背景重新分析: 每周一次
内容更新触发: 检测到 dateModified 变化时
```

---

## 2. Quick-Win 关键词检测

### 2.1 功能概述

**功能描述**：识别排名在 4-20 位、有展示量但未进入首页的关键词，这些是"快速见效"的机会——只需小幅优化即可获得显著点击增长。

**核心价值**：
- 低投入高回报的内容优化方向
- 可量化的潜在流量增长
- 明确的优化优先级

### 2.2 数据模型

```typescript
interface QuickWinAnalysis {
  property: string;                    // GSC 属性 URL

  summary: {
    totalKeywords: number;
    quickWinCount: number;             // 符合条件的关键词数
    totalPotentialClicks: number;      // 总潜在点击增量
    averagePosition: number;           // 平均排名位置
  };

  opportunities: QuickWinOpportunity[];

  generatedAt: string;
}

interface QuickWinOpportunity {
  keyword: string;
  currentPosition: number;            // 当前位置
  impressions: number;                 // 月展示量
  ctr: number;                         // 当前 CTR
  potentialClicks: number;            // 预估增量
  difficulty: 'easy' | 'medium' | 'hard';
  suggestedAction: string;
  relatedContent?: {
    url: string;
    title: string;
    optimizationScore: number;
  };
}

interface KeywordDifficulty {
  keyword: string;
  difficulty: 'easy' | 'medium' | 'hard';
  factors: {
    competition: number;               // 0-100
    searchVolume: number;
    currentBacklinks: number;
    contentLength: number;             // vs top 10 平均
  };
}
```

### 2.3 算法实现

```python
class QuickWinDetector:
    """
    Quick-Win 关键词检测器

    定义：排名 4-20 位 + 月展示量 > 阈值 + 有优化空间
    """

    # 阈值配置
    MIN_POSITION = 4
    MAX_POSITION = 20
    MIN_IMPRESSIONS = 100          # 最低月展示量
    TOP_POSITION_THRESHOLD = 10    # 进入首页需要的位置

    def analyze(
        self,
        gsc_data: GSCPerformanceData,
        content_analysis: Optional[ContentAnalysis] = None
    ) -> QuickWinAnalysis:
        opportunities = []

        for keyword_data in gsc_data.keywords:
            # 过滤条件
            if not self._is_quick_win(keyword_data):
                continue

            # 计算潜在点击
            potential = self._calculate_potential_clicks(keyword_data)

            # 评估难度
            difficulty = self._estimate_difficulty(
                keyword_data,
                content_analysis
            )

            # 生成优化建议
            action = self._suggest_action(keyword_data, content_analysis)

            opportunities.append({
                'keyword': keyword_data.query,
                'currentPosition': keyword_data.position,
                'impressions': keyword_data.impressions,
                'ctr': keyword_data.ctr,
                'potentialClicks': potential,
                'difficulty': difficulty,
                'suggestedAction': action,
                'relatedContent': self._find_related_content(
                    keyword_data.query,
                    content_analysis
                ) if content_analysis else None
            })

        # 按潜在价值排序
        opportunities.sort(key=lambda x: x['potentialClicks'], reverse=True)

        return QuickWinAnalysis(
            property=gsc_data.property,
            summary={
                'totalKeywords': len(gsc_data.keywords),
                'quickWinCount': len(opportunities),
                'totalPotentialClicks': sum(o['potentialClicks'] for o in opportunities),
                'averagePosition': sum(o['currentPosition'] for o in opportunities) / len(opportunities) if opportunities else 0
            },
            opportunities=opportunities,
            generatedAt=datetime.utcnow().isoformat()
        )

    def _is_quick_win(self, keyword_data: KeywordData) -> bool:
        """判断是否是 Quick-Win 机会"""
        # 位置在 4-20
        if not (self.MIN_POSITION <= keyword_data.position <= self.MAX_POSITION):
            return False

        # 展示量足够
        if keyword_data.impressions < self.MIN_IMPRESSIONS:
            return False

        # 有增长趋势（最近比之前好）
        if keyword_data.position_trend and keyword_data.position_trend > 0:
            return True  # 排名在上升，是好信号

        # 或者展示量在增长
        if keyword_data.impressions_trend and keyword_data.impressions_trend > 0.1:
            return True

        return True  # 默认只要满足基本条件就算

    def _calculate_potential_clicks(self, keyword_data: KeywordData) -> float:
        """
        计算潜在点击增量

        逻辑：
        1. 如果进入首页（1-3名），CTR 会显著提升
        2. 4-10 名 CTR 约 2-5%
        3. 1-3 名 CTR 约 15-25%
        """
        current_ctr = keyword_data.ctr
        current_position = keyword_data.position
        impressions = keyword_data.impressions

        # 估算首页 CTR（基于位置）
        if current_position <= 3:
            target_ctr = current_ctr  # 已经很好
        elif current_position <= 10:
            target_ctr = 0.05  # 首页底部
        else:
            target_ctr = 0.03  # 首页边缘

        # 计算增量
        current_clicks = impressions * current_ctr
        target_clicks = impressions * target_ctr

        return max(0, target_clicks - current_clicks)

    def _estimate_difficulty(
        self,
        keyword_data: KeywordData,
        content_analysis: Optional[ContentAnalysis]
    ) -> str:
        """
        评估优化难度

        考虑因素：
        - 当前位置（越接近首页越容易）
        - 竞争对手内容质量
        - 反链差距
        """
        position = keyword_data.position
        score = 0

        # 位置因素 (占主导)
        if position <= 6:
            score += 40  # 非常容易
        elif position <= 10:
            score += 25  # 较容易
        elif position <= 15:
            score += 10  # 中等
        else:
            score += 0   # 较难

        # 内容对比因素（如果有内容分析）
        if content_analysis:
            related = content_analysis.get_related_content(keyword_data.query)
            if related:
                # 你的内容 vs Top 10 平均
                word_diff = related.word_count - keyword_data.avg_top10_word_count
                if word_diff > 500:
                    score += 20  # 内容更长，更容易

        if score >= 50:
            return 'easy'
        elif score >= 25:
            return 'medium'
        else:
            return 'hard'

    def _suggest_action(
        self,
        keyword_data: KeywordData,
        content_analysis: Optional[ContentAnalysis]
    ) -> str:
        """生成优化建议"""
        position = keyword_data.position

        if position >= 15:
            return '需要大幅内容升级：扩展主题深度，添加更多数据支撑'
        elif position >= 10:
            return '优化 meta 描述和标题以提高 CTR'
        elif position >= 7:
            return '添加相关长尾关键词，覆盖更多搜索意图'
        else:
            return '小幅优化：改善内容结构，更新统计数据'
```

### 2.4 API 设计

```yaml
# GET /api/v1/keywords/quick-wins
# 获取 Quick-Win 关键词分析

Request:
  query_params:
    property: string (required)        # GSC 属性 URL
    days: number (optional)              # 分析天数 (default: 90)
    limit: number (optional)            # 返回数量 (default: 50, max: 200)
    min_impressions: number (optional)   # 最低月展示量 (default: 100)

Response:
  200:
    {
      "success": true,
      "data": {
        "summary": {
          "totalKeywords": 1250,
          "quickWinCount": 87,
          "totalPotentialClicks": 15420,
          "averagePosition": 8.3
        },
        "opportunities": [
          {
            "keyword": "best seo tools 2026",
            "currentPosition": 11,
            "impressions": 3200,
            "ctr": 0.024,
            "potentialClicks": 832,
            "difficulty": "medium",
            "suggestedAction": "优化 meta 描述和标题以提高 CTR",
            "relatedContent": {
              "url": "https://example.com/seo-tools",
              "title": "Top SEO Tools for 2026",
              "optimizationScore": 72
            }
          }
        ]
      }
    }

# GET /api/v1/keywords/quick-wins/:keyword
# 获取单个关键词的详细分析

Request:
  path_params:
    keyword: string (URL encoded)
  query_params:
    property: string (required)

Response:
  200:
    {
      "success": true,
      "data": {
        "keyword": "best seo tools 2026",
        "positionHistory": [
          { "date": "2026-06", "position": 15 },
          { "date": "2026-07", "position": 13 },
          { "date": "2026-08", "position": 11 }
        ],
        "competitors": [
          { "domain": "competitor1.com", "position": 3, "title": "..." },
          ...
        ],
        "optimizationTips": [...]
      }
    }
```

### 2.5 前端展示建议

```
┌────────────────────────────────────────────────────────────────┐
│                      Quick Win Keywords                        │
├────────────────────────────────────────────────────────────────┤
│                                                                │
│  📊 总览                                                        │
│  ┌────────────┐ ┌────────────┐ ┌────────────────────┐       │
│  │    87      │ │   15,420   │ │     8.3            │       │
│  │ 机会关键词  │ │ 潜在增量点击 │ │  平均排名           │       │
│  └────────────┘ └────────────┘ └────────────────────┘       │
│                                                                │
│  🎯 Top Opportunities                                          │
│  ┌──────────────────────────────────────────────────────────┐ │
│  │ ⭐ "best seo tools 2026"                    Position: 11 │ │
│  │    📊 3,200 impressions/mo  |  CTR: 2.4%               │ │
│  │    🎯 Potential: +832 clicks/mo        |  🟡 Medium      │ │
│  │    💡 优化 meta 描述和标题以提高 CTR                     │ │
│  │    📄 关联: Top SEO Tools for 2026                       │ │
│  │    [优化内容] [查看详情]                                  │ │
│  ├──────────────────────────────────────────────────────────┤ │
│  │ ⭐ "local seo strategy"                     Position: 8 │ │
│  │    ...                                                    │ │
│  └──────────────────────────────────────────────────────────┘ │
│                                                                │
│  📈 位置趋势 (selected keyword)                                │
│  ┌────────────────────────────────────────────────────────┐   │
│  │         ___                                                │   │
│  │    ___/     \___                                          │   │
│  │   /             \___                                      │   │
│  │  /                  \___                                  │   │
│  │ 1   3   5   7   9   11  (月份)                           │   │
│  └────────────────────────────────────────────────────────┘   │
└────────────────────────────────────────────────────────────────┘
```

---

## 3. 流量波动预警

### 3.1 功能概述

**功能描述**：自动检测网站流量异常波动（环比/同比），识别潜在问题或机会，并及时预警。

**核心价值**：
- 早发现早处理
- 区分正常波动和异常信号
- 可配置的告警阈值

### 3.2 数据模型

```typescript
interface TrafficAlert {
  id: string;
  type: 'surge' | 'drop' | 'trend_change';

  severity: 'info' | 'warning' | 'critical';

  property: string;

  metric: {
    name: 'clicks' | 'impressions' | 'ctr' | 'position';
    current: number;
    previous: number;
    change: number;               // 百分比变化
    changeAbsolute: number;
  };

  context: {
    period: string;              // "2026-W36" 或 "2026-08"
    comparedPeriod: string;      // 对比周期
    dimension?: 'query' | 'page' | 'country' | 'device';
    dimensionValue?: string;     // 具体查询/页面名称
  };

  possibleCauses: string[];     // 可能原因分析

  recommendedActions: AlertAction[];

  status: 'active' | 'acknowledged' | 'resolved';
  createdAt: string;
  resolvedAt?: string;
}

interface AlertAction {
  type: 'investigate' | 'optimize' | 'wait';
  description: string;
  priority: 'low' | 'medium' | 'high';
}

interface TrafficTrendAnalysis {
  property: string;

  currentPeriod: {
    clicks: number;
    impressions: number;
    ctr: number;
  };

  previousPeriod: {
    clicks: number;
    impressions: number;
    ctr: number;
  };

  changes: {
    clicks: ChangeAnalysis;
    impressions: ChangeAnalysis;
    ctr: ChangeAnalysis;
  };

  topMovers: {
    gaining: TopMover[];
    losing: TopMover[];
  };

  alert?: TrafficAlert;
}

interface TopMover {
  type: 'query' | 'page';
  name: string;
  url?: string;
  currentClicks: number;
  previousClicks: number;
  changePercent: number;
  changeAbsolute: number;
}
```

### 3.3 算法实现

```python
class TrafficAnomalyDetector:
    """
    流量异常检测器

    检测逻辑：
    1. 环比检测：本周 vs 上周
    2. 同比检测：本月 vs 去年同月
    3. 趋势检测：连续多周同向变化
    4. 异常阈值：变化超过阈值触发告警
    """

    # 告警阈值
    THRESHOLDS = {
        'critical': -20,   # 下降超过 20%
        'warning': -10,    # 下降超过 10%
        'info': 10,        # 上升超过 10%
        'surge': 50,       # 上升超过 50%
    }

    # 最小样本量（避免小数据误导）
    MIN_IMPRESSIONS = 100

    def detect_anomalies(
        self,
        current_data: GSCPerformanceData,
        historical_data: List[GSCPerformanceData]
    ) -> List[TrafficAlert]:
        alerts = []

        # 1. 整体流量检测
        overall_alert = self._check_overall_traffic(current_data, historical_data)
        if overall_alert:
            alerts.append(overall_alert)

        # 2. 关键词级别检测
        for keyword in current_data.keywords:
            if keyword.impressions < self.MIN_IMPRESSIONS:
                continue

            keyword_alert = self._check_keyword_anomaly(
                keyword,
                historical_data
            )
            if keyword_alert:
                alerts.append(keyword_alert)

        # 3. 页面级别检测
        for page in current_data.pages:
            if page.impressions < self.MIN_IMPRESSIONS:
                continue

            page_alert = self._check_page_anomaly(page, historical_data)
            if page_alert:
                alerts.append(page_alert)

        # 4. 趋势检测
        trend_alert = self._detect_trend(historical_data)
        if trend_alert:
            alerts.append(trend_alert)

        return alerts

    def _check_overall_traffic(
        self,
        current: GSCPerformanceData,
        historical: List[GSCPerformanceData]
    ) -> Optional[TrafficAlert]:
        """检测整体流量异常"""
        previous = self._get_previous_period(historical, current)

        if not previous:
            return None

        change = self._calculate_change(current.clicks, previous.clicks)

        # 超过阈值
        if change <= self.THRESHOLDS['critical']:
            return self._create_alert(
                alert_type='drop',
                severity='critical',
                current=current,
                previous=previous,
                change=change,
                metric_name='clicks'
            )
        elif change <= self.THRESHOLDS['warning']:
            return self._create_alert(
                alert_type='drop',
                severity='warning',
                current=current,
                previous=previous,
                change=change,
                metric_name='clicks'
            )
        elif change >= self.THRESHOLDS['surge']:
            return self._create_alert(
                alert_type='surge',
                severity='info',
                current=current,
                previous=previous,
                change=change,
                metric_name='clicks'
            )

        return None

    def _check_keyword_anomaly(
        self,
        keyword: KeywordData,
        historical: List[GSCPerformanceData]
    ) -> Optional[TrafficAlert]:
        """检测关键词级别异常"""
        previous_keyword = self._find_matching_keyword(historical, keyword.query)

        if not previous_keyword:
            return None

        position_change = keyword.position - previous_keyword.position

        # 位置骤降超过 5 位
        if position_change <= -5:
            return TrafficAlert(
                type='drop',
                severity='warning',
                metric={
                    'name': 'position',
                    'current': keyword.position,
                    'previous': previous_keyword.position,
                    'change': position_change * 100 / previous_keyword.position
                },
                possibleCauses=[
                    '竞争对手内容升级',
                    '网站技术问题导致爬虫访问受限',
                    '内容质量下降',
                    '算法更新影响'
                ],
                recommendedActions=[
                    AlertAction(
                        type='investigate',
                        description=f'检查 "{keyword.query}" 排名前 3 的竞争对手是否有新动作',
                        priority='high'
                    ),
                    AlertAction(
                        type='optimize',
                        description='审查该页面的内容质量，更新数据和统计',
                        priority='medium'
                    )
                ]
            )

        return None

    def _detect_trend(
        self,
        historical: List[GSCPerformanceData]
    ) -> Optional[TrafficAlert]:
        """
        检测趋势变化

        逻辑：连续 4 周同向变化（下降或上升）
        """
        if len(historical) < 5:
            return None

        # 计算每周变化
        changes = []
        for i in range(len(historical) - 1):
            change = self._calculate_change(
                historical[i].clicks,
                historical[i + 1].clicks
            )
            changes.append(change)

        # 检测连续下降
        consecutive_declines = 0
        for change in changes[-4:]:  # 最近 4 周
            if change < 0:
                consecutive_declines += 1
            else:
                break

        if consecutive_declines >= 4:
            total_change = sum(changes[-4:])
            return TrafficAlert(
                type='trend_change',
                severity='warning',
                metric={
                    'name': 'clicks',
                    'current': historical[-1].clicks,
                    'previous': historical[-4].clicks,
                    'change': total_change
                },
                possibleCauses=[
                    '季节性因素',
                    '内容老化需要更新',
                    '行业趋势变化',
                    '竞品活动增强'
                ],
                recommendedActions=[
                    AlertAction(
                        type='investigate',
                        description='分析是否季节性因素，查看去年同期数据',
                        priority='medium'
                    ),
                    AlertAction(
                        type='optimize',
                        description='启动内容更新计划，刷新关键页面',
                        priority='high'
                    )
                ]
            )

        return None

    def _calculate_change(self, current: float, previous: float) -> float:
        """计算变化百分比"""
        if previous == 0:
            return 100 if current > 0 else 0
        return ((current - previous) / previous) * 100

    def _get_previous_period(
        self,
        historical: List[GSCPerformanceData],
        current: GSCPerformanceData
    ) -> Optional[GSCPerformanceData]:
        """获取上一个周期的数据"""
        for data in historical:
            if data.period != current.period:
                return data
        return historical[-1] if historical else None
```

### 3.4 API 设计

```yaml
# GET /api/v1/alerts
# 获取流量告警列表

Request:
  query_params:
    property: string (required)
    status: 'active' | 'acknowledged' | 'resolved' | 'all' (default: 'active')
    severity: 'critical' | 'warning' | 'info' | 'all' (default: 'all')
    limit: number (optional, default: 50)

Response:
  200:
    {
      "success": true,
      "data": {
        "alerts": [
          {
            "id": "alert_xxx",
            "type": "drop",
            "severity": "critical",
            "property": "sc-domain:example.com",
            "metric": {
              "name": "clicks",
              "current": 12500,
              "previous": 16800,
              "change": -25.6,
              "changeAbsolute": -4300
            },
            "possibleCauses": [
              "8月算法更新影响",
              "竞争对手内容升级"
            ],
            "recommendedActions": [...],
            "status": "active",
            "createdAt": "2026-09-01T10:00:00Z"
          }
        ],
        "summary": {
          "critical": 1,
          "warning": 3,
          "info": 5
        }
      }
    }

# GET /api/v1/alerts/:id
# 获取告警详情

# PATCH /api/v1/alerts/:id
# 更新告警状态

Request:
  body:
    {
      "status": "acknowledged" | "resolved",
      "notes": "已联系客户确认是正常季节性下降"
    }

# GET /api/v1/trends
# 获取流量趋势分析

Request:
  query_params:
    property: string (required)
    period: 'week' | 'month' | 'quarter' (default: 'week')
    compare: 'previous' | 'year_ago' (default: 'previous')

Response:
  200:
    {
      "success": true,
      "data": {
        "currentPeriod": {...},
        "previousPeriod": {...},
        "changes": {...},
        "topMovers": {
          "gaining": [...],
          "losing": [...]
        }
      }
    }
```

### 3.5 通知配置

```typescript
interface AlertNotificationConfig {
  userId: string;
  property: string;

  channels: {
    email: boolean;
    slack?: {
      webhookUrl: string;
      channel: string;
    };
    webhook?: {
      url: string;
      events: string[];
    };
  };

  filters: {
    severity: ('critical' | 'warning' | 'info')[];
    type: ('surge' | 'drop' | 'trend_change')[];
    minChangePercent: number;
  };

  schedule: {
    enabled: boolean;
    quietHours: {
      start: string;  // "22:00"
      end: string;    // "08:00"
      timezone: string;
    };
  };
}
```

### 3.6 前端展示建议

```
┌────────────────────────────────────────────────────────────────┐
│                      🔔 Traffic Alerts                         │
├────────────────────────────────────────────────────────────────┤
│                                                                │
│  ⚠️ Active Alerts (4)                                          │
│  ┌──────────────────────────────────────────────────────────┐ │
│  │ 🔴 CRITICAL  |  整体流量下降                              │ │
│  │    Clicks: 12,500 (↓ 25.6%)                              │ │
│  │    上周期: 16,800                                         │ │
│  │    可能原因: 8月算法更新影响                               │ │
│  │    建议: 检查核心页面排名变化                              │ │
│  │    [标记已读] [查看详情]                                  │ │
│  ├──────────────────────────────────────────────────────────┤ │
│  │ 🟡 WARNING   |  "seo tools" 排名下降                     │ │
│  │    Position: 8 → 14 (↓ 6 位)                             │ │
│  │    [标记已读] [优化内容]                                  │ │
│  └──────────────────────────────────────────────────────────┘ │
│                                                                │
│  📈 Trend Analysis                                            │
│  ┌────────────────────────────────────────────────────────┐   │
│  │  点击量趋势                                              │   │
│  │     ╭─╮                                                │   │
│  │    ╱   ╲    ╱╲                                         │   │
│  │   ╱     ╲──╯  ╲                                       │   │
│  │  ─────────────────────                                 │   │
│  │  W32  W33  W34  W35  W36                               │   │
│  │                                                    │   │
│  │  ⚠️ 连续 3 周下降，建议启动内容更新计划               │   │
│  └────────────────────────────────────────────────────────┘   │
└────────────────────────────────────────────────────────────────┘
```

---

## 4. Answer Block 检测/建议

### 4.1 功能概述

**功能描述**：检测内容中是否包含 AI 友好的 Answer Block，并提供具体的优化建议，帮助内容被 LLM 引用。

**核心价值**：
- 针对性的内容结构优化
- 可操作的修改建议
- 提升 GEO 可见性

### 4.2 数据模型

```typescript
interface AnswerBlockAnalysis {
  url: string;

  score: number;                      // 0-100

  blocks: AnswerBlock[];

  statistics: {
    totalBlocks: number;
    goodBlocks: number;
    needsImprovement: number;
    poorBlocks: number;
  };

  recommendations: AnswerBlockRecommendation[];
}

interface AnswerBlock {
  id: string;
  heading: string;                    // 所属标题
  content: string;                    // 答案内容

  quality: 'excellent' | 'good' | 'needs_improvement' | 'poor';

  metrics: {
    wordCount: number;
    hasDefinition: boolean;           // 是否以定义开头
    hasStatistics: boolean;           // 是否包含数据
    firstSentenceComplete: boolean;    // 首句是否完整
    readability: number;              // 可读性分数
  };

  issues: string[];                   // 发现的问题
  suggestions: string[];              // 改进建议
}

interface AnswerBlockRecommendation {
  type: 'add_block' | 'improve_block' | 'restructure';

  targetHeading?: string;

  priority: 'high' | 'medium' | 'low';

  effort: 'low' | 'medium' | 'high';

  description: string;

  example?: {
    before: string;
    after: string;
  };
}
```

### 4.3 算法实现

```python
class AnswerBlockAnalyzer:
    """
    Answer Block 分析器

    Answer Block 定义：
    1. 位于标题（H2/H3）之后
    2. 前 40-60 词可独立作为答案
    3. 使用定义模式开头
    4. 包含具体数据和来源
    """

    OPTIMAL_LENGTH = (40, 60)         # 最优词数范围
    ACCEPTABLE_LENGTH = (30, 80)      # 可接受范围

    # 定义模式
    DEFINITION_PATTERNS = [
        r'^([A-Z][a-zA-Z\s]+)\s+is\s+(?:the|a|an)\s+',  # "X is the/a..."
        r'^([A-Z][a-zA-Z\s]+)\s+refers\s+to\s+',         # "X refers to..."
        r'^([A-Z][a-zA-Z\s]+)\s+(?:means|represents)\s+', # "X means..."
        r'^To\s+',                                           # "To [verb]..."
        r'^How\s+(?:to|do|does|did|can|should)',           # "How to/do/..."
        r'^What\s+(?:is|are|does|do|did)',                  # "What is/are..."
        r'^Why\s+',                                          # "Why..."
        r'^When\s+(?:is|are|do|does|did|to)',               # "When is/to..."
    ]

    def analyze(self, content: Content) -> AnswerBlockAnalysis:
        blocks = []

        # 提取所有标题-内容块
        heading_pairs = self._extract_heading_blocks(content)

        for heading, block_content in heading_pairs:
            block_analysis = self._analyze_single_block(
                heading,
                block_content
            )
            blocks.append(block_analysis)

        # 统计
        stats = {
            'totalBlocks': len(blocks),
            'goodBlocks': sum(1 for b in blocks if b.quality in ['excellent', 'good']),
            'needsImprovement': sum(1 for b in blocks if b.quality == 'needs_improvement'),
            'poorBlocks': sum(1 for b in blocks if b.quality == 'poor'),
        }

        # 生成建议
        recommendations = self._generate_recommendations(
            blocks,
            heading_pairs
        )

        # 计算总分
        score = self._calculate_score(blocks)

        return AnswerBlockAnalysis(
            url=content.url,
            score=score,
            blocks=blocks,
            statistics=stats,
            recommendations=recommendations
        )

    def _extract_heading_blocks(
        self,
        content: Content
    ) -> List[Tuple[str, str]]:
        """提取标题-内容块"""
        pairs = []
        current_heading = None
        current_content = []

        for block in content.blocks:
            if block.type.startswith('heading'):
                if current_heading:
                    pairs.append((
                        current_heading,
                        ' '.join(current_content)
                    ))
                current_heading = block.text
                current_content = []
            elif block.type == 'paragraph' and current_heading:
                current_content.append(block.text)

        # 最后一个块
        if current_heading and current_content:
            pairs.append((current_heading, ' '.join(current_content)))

        return pairs

    def _analyze_single_block(
        self,
        heading: str,
        content: str
    ) -> AnswerBlock:
        """分析单个答案块"""
        words = content.split()

        # 检查定义模式
        has_definition = any(
            re.match(p, content, re.IGNORECASE)
            for p in self.DEFINITION_PATTERNS
        )

        # 检查数据
        has_statistics = bool(re.search(r'\d+%|\$\d+|\d+k|\d+m', content))

        # 检查首句完整性
        first_sentence = content.split('.')[0] if '.' in content else content
        first_sentence_complete = (
            len(first_sentence) > 30 and
            not first_sentence.endswith(',')
        )

        # 词数评估
        word_count = len(words)
        if self.OPTIMAL_LENGTH[0] <= word_count <= self.OPTIMAL_LENGTH[1]:
            length_quality = 'optimal'
        elif self.ACCEPTABLE_LENGTH[0] <= word_count <= self.ACCEPTABLE_LENGTH[1]:
            length_quality = 'acceptable'
        else:
            length_quality = 'poor'

        # 综合质量评估
        quality_score = 0
        if has_definition:
            quality_score += 3
        if has_statistics:
            quality_score += 2
        if first_sentence_complete:
            quality_score += 2
        if length_quality == 'optimal':
            quality_score += 3
        elif length_quality == 'acceptable':
            quality_score += 1

        quality = self._score_to_quality(quality_score)

        # 问题识别
        issues = []
        suggestions = []

        if not has_definition:
            issues.append('缺少定义模式开头')
            suggestions.append(
                f'使用定义模式开头，如："{heading} 是..." 或 "什么是 {heading}"'
            )

        if not has_statistics and word_count > 100:
            issues.append('缺少具体数据支撑')
            suggestions.append('添加相关统计数据、百分比或具体数字')

        if word_count < 30:
            issues.append(f'答案过短（{word_count}词），AI 难以提取')
            suggestions.append(f'扩展到 40-60 词，提供更完整的答案')
        elif word_count > 80:
            issues.append(f'答案过长（{word_count}词），可能无法完整提取')
            suggestions.append(f'精简到 40-60 词，突出核心信息')

        if not first_sentence_complete:
            issues.append('首句不完整，难以作为独立答案')
            suggestions.append('确保首句是完整句子，可独立理解')

        return AnswerBlock(
            id=self._generate_id(),
            heading=heading,
            content=content[:200] + '...' if len(content) > 200 else content,
            quality=quality,
            metrics={
                'wordCount': word_count,
                'hasDefinition': has_definition,
                'hasStatistics': has_statistics,
                'firstSentenceComplete': first_sentence_complete,
                'readability': self._calculate_readability(content)
            },
            issues=issues,
            suggestions=suggestions
        )

    def _score_to_quality(self, score: int) -> str:
        if score >= 8:
            return 'excellent'
        elif score >= 5:
            return 'good'
        elif score >= 3:
            return 'needs_improvement'
        else:
            return 'poor'

    def _generate_recommendations(
        self,
        blocks: List[AnswerBlock],
        heading_pairs: List[Tuple[str, str]]
    ) -> List[AnswerBlockRecommendation]:
        """生成优化建议"""
        recommendations = []

        # 缺少 Answer Block 的标题
        covered_headings = {b.heading for b in blocks}
        all_headings = [h for h, _ in heading_pairs]
        missing_headings = [h for h in all_headings if h not in covered_headings]

        for heading in missing_headings:
            recommendations.append({
                'type': 'add_block',
                'targetHeading': heading,
                'priority': 'high',
                'effort': 'medium',
                'description': f'在 "{heading}" 后添加 Answer Block',
                'example': {
                    'before': heading + '\n\n[当前内容可能缺少前置答案]',
                    'after': heading + '\n\n什么是' + heading.strip('# ') + '：'
                            + heading.strip('# ') + '是指通过...（40-60词完整答案）'
                }
            })

        # 需要改进的块
        for block in blocks:
            if block.quality == 'needs_improvement':
                recommendations.append({
                    'type': 'improve_block',
                    'targetHeading': block.heading,
                    'priority': 'medium',
                    'effort': 'low',
                    'description': f'优化 "{block.heading}" 的答案块',
                    'suggestions': block.suggestions
                })

        # 按优先级排序
        priority_order = {'high': 0, 'medium': 1, 'low': 2}
        recommendations.sort(
            key=lambda x: (priority_order[x['priority']], x['effort'])
        )

        return recommendations
```

### 4.4 API 设计

```yaml
# GET /api/v1/answer-blocks
# 分析 Answer Block

Request:
  query_params:
    url: string (required)

Response:
  200:
    {
      "success": true,
      "data": {
        "url": "https://example.com/article",
        "score": 68,
        "statistics": {
          "totalBlocks": 8,
          "goodBlocks": 4,
          "needsImprovement": 3,
          "poorBlocks": 1
        },
        "blocks": [
          {
            "id": "block_xxx",
            "heading": "什么是 SEO",
            "quality": "good",
            "metrics": {
              "wordCount": 52,
              "hasDefinition": true,
              "hasStatistics": false,
              "firstSentenceComplete": true
            },
            "issues": ["缺少统计数据"],
            "suggestions": ["添加行业数据支撑"]
          }
        ],
        "recommendations": [
          {
            "type": "improve_block",
            "targetHeading": "什么是 SEO",
            "priority": "medium",
            "effort": "low",
            "description": "优化答案块，添加统计数据"
          }
        ]
      }
    }

# POST /api/v1/answer-blocks/optimize
# 生成优化后的内容片段

Request:
  body:
    {
      "url": "https://example.com/article",
      "targetBlock": "什么是 SEO"
    }

Response:
  200:
    {
      "success": true,
      "data": {
        "original": "...",
        "optimized": "...",
        "changes": [
          {
            "type": "prefix",
            "content": "什么是 SEO：SEO (Search Engine Optimization) 是..."
          },
          {
            "type": "add_statistics",
            "content": "研究表明，..."
          }
        ]
      }
    }
```

### 4.5 前端展示建议

```
┌────────────────────────────────────────────────────────────────┐
│                    Answer Block Analyzer                      │
├────────────────────────────────────────────────────────────────┤
│                                                                │
│  📊 Score: 68/100  |  🟡 Good                                  │
│                                                                │
│  ┌──────────────────────────────────────────────────────────┐ │
│  │ 块状态统计                                               │ │
│  │ ████████████████░░░░░░░░░░░░░░  4 Good (50%)          │ │
│  │ ████████████░░░░░░░░░░░░░░░░░░░  3 Needs Improvement   │ │
│  │ █████░░░░░░░░░░░░░░░░░░░░░░░░░░░  1 Poor              │ │
│  └──────────────────────────────────────────────────────────┘ │
│                                                                │
│  🔍 Block Analysis                                            │
│  ┌──────────────────────────────────────────────────────────┐ │
│  │ ✅ "什么是 SEO" - Excellent                               │ │
│  │    52 词 | ✓ 定义 | ✓ 首句完整                          │ │
│  ├──────────────────────────────────────────────────────────┤ │
│  │ ✅ "SEO 最佳实践" - Good                                  │ │
│  │    48 词 | ✓ 定义 | ⚠ 缺少数据                          │ │
│  │    💡 建议: 添加行业统计数据                             │ │
│  ├──────────────────────────────────────────────────────────┤ │
│  │ ❌ "本地 SEO" - Needs Improvement                        │ │
│  │    28 词 | ❌ 定义缺失 | ❌ 过短                         │ │
│  │    💡 建议: 扩展至 40-60 词，使用定义模式                │ │
│  │    [查看优化建议]                                        │ │
│  └──────────────────────────────────────────────────────────┘ │
│                                                                │
│  💡 Recommendations                                           │
│  ┌────────────────────────────────────────────────────────┐   │
│  │ 🔴 HIGH  为 "本地 SEO" 添加 Answer Block                 │   │
│  │ 🟡 MED   在 "SEO 最佳实践" 添加统计数据                  │   │
│  └────────────────────────────────────────────────────────┘   │
│                                                                │
│  [一键优化所有块] [导出报告]                                    │
└────────────────────────────────────────────────────────────────┘
```

---

## 5. 历史数据存储

### 5.1 功能概述

**功能描述**：建立自有的 GSC 数据存储，突破 Google 官方 16 个月的数据限制，实现长期趋势分析。

**核心价值**：
- 历史趋势对比（年度同比）
- 算法更新影响分析
- 长期投资回报追踪

### 5.2 数据模型

```typescript
// 原始数据快照
interface GSCSnapshot {
  id: string;
  property: string;
  date: string;                    // 日期 (YYYY-MM-DD)

  // 汇总数据
  summary: {
    clicks: number;
    impressions: number;
    ctr: number;
    position: number;
  };

  // 维度数据
  keywords: KeywordSnapshot[];
  pages: PageSnapshot[];
  countries: CountrySnapshot[];

  // 原始响应（用于重建）
  rawResponse: object;

  createdAt: string;
}

interface KeywordSnapshot {
  query: string;
  clicks: number;
  impressions: number;
  ctr: number;
  position: number;
}

interface PageSnapshot {
  page: string;
  clicks: number;
  impressions: number;
  ctr: number;
  position: number;
}

interface CountrySnapshot {
  country: string;
  clicks: number;
  impressions: number;
  ctr: number;
}

// 对比分析结果
interface TrendComparison {
  property: string;

  currentPeriod: {
    start: string;
    end: string;
    summary: GSCSnapshotSummary;
  };

  comparisonPeriod: {
    start: string;
    end: string;
    type: 'week_over_week' | 'month_over_month' | 'year_over_year';
    summary: GSCSnapshotSummary;
  };

  changes: {
    clicks: ChangeDetails;
    impressions: ChangeDetails;
    ctr: ChangeDetails;
    position: ChangeDetails;
  };

  insights: TrendInsight[];
}

interface ChangeDetails {
  current: number;
  previous: number;
  absoluteChange: number;
  percentChange: number;
  trend: 'up' | 'down' | 'stable';
}

interface TrendInsight {
  type: 'positive' | 'negative' | 'neutral';
  title: string;
  description: string;
  affectedKeywords: string[];
  confidence: number;              // 置信度 0-1
}
```

### 5.3 数据采集实现

```python
class GSCDataCollector:
    """
    Google Search Console 数据采集器

    功能：
    1. 定期从 GSC API 拉取数据
    2. 存储到自有数据库
    3. 支持增量更新
    """

    BATCH_SIZE = 25000            # API 单次最大返回

    def __init__(self, gsc_client, storage: DataStorage):
        self.gsc = gsc_client
        self.storage = storage

    async def collect_daily_snapshot(
        self,
        property_url: str,
        date: Optional[date] = None
    ) -> GSCSnapshot:
        """
        采集每日快照

        存储到数据库前进行去重检查
        """
        target_date = date or date.today()

        # 检查是否已存在
        existing = await self.storage.get_snapshot(property_url, target_date)
        if existing:
            return existing

        # 采集数据
        snapshot = await self._fetch_full_snapshot(property_url, target_date)

        # 存储
        await self.storage.save_snapshot(snapshot)

        return snapshot

    async def _fetch_full_snapshot(
        self,
        property_url: str,
        target_date: date
    ) -> GSCSnapshot:
        """获取完整快照"""
        # 日期范围：当天
        start_date = target_date.isoformat()
        end_date = target_date.isoformat()

        # 并行请求各维度数据
        keywords_task = self._fetch_keywords(property_url, start_date, end_date)
        pages_task = self._fetch_pages(property_url, start_date, end_date)
        countries_task = self._fetch_countries(property_url, start_date, end_date)

        keywords, pages, countries = await asyncio.gather(
            keywords_task, pages_task, countries_task
        )

        # 计算汇总
        summary = self._calculate_summary(keywords, pages, countries)

        return GSCSnapshot(
            id=self._generate_id(),
            property=property_url,
            date=start_date,
            summary=summary,
            keywords=keywords,
            pages=pages,
            countries=countries,
            createdAt=datetime.utcnow().isoformat()
        )

    async def _fetch_keywords(
        self,
        property_url: str,
        start_date: str,
        end_date: str,
        row_limit: int = 25000
    ) -> List[KeywordSnapshot]:
        """获取关键词数据"""
        response = await self.gsc.searchanalytics.query({
            'siteUrl': property_url,
            'startDate': start_date,
            'endDate': end_date,
            'dimensions': ['query'],
            'rowLimit': row_limit,
            'aggregationType': 'byPage'  # 按页面聚合避免重复
        })

        rows = response.get('rows', [])

        return [
            KeywordSnapshot(
                query=row['keys'][0],
                clicks=row.get('clicks', 0),
                impressions=row.get('impressions', 0),
                ctr=row.get('ctr', 0),
                position=row.get('position', 0)
            )
            for row in rows
        ]

    async def _fetch_pages(
        self,
        property_url: str,
        start_date: str,
        end_date: str
    ) -> List[PageSnapshot]:
        """获取页面数据"""
        response = await self.gsc.searchanalytics.query({
            'siteUrl': property_url,
            'startDate': start_date,
            'endDate': end_date,
            'dimensions': ['page'],
            'rowLimit': self.BATCH_SIZE
        })

        rows = response.get('rows', [])

        return [
            PageSnapshot(
                page=row['keys'][0],
                clicks=row.get('clicks', 0),
                impressions=row.get('impressions', 0),
                ctr=row.get('ctr', 0),
                position=row.get('position', 0)
            )
            for row in rows
        ]

    async def _calculate_summary(
        self,
        keywords: List[KeywordSnapshot],
        pages: List[PageSnapshot],
        countries: List[CountrySnapshot]
    ) -> dict:
        """计算汇总数据"""
        total_clicks = sum(k.clicks for k in keywords)
        total_impressions = sum(k.impressions for k in keywords)

        return {
            'clicks': total_clicks,
            'impressions': total_impressions,
            'ctr': total_clicks / total_impressions if total_impressions > 0 else 0,
            'position': sum(k.position for k in keywords) / len(keywords) if keywords else 0
        }


class TrendAnalyzer:
    """
    趋势分析器

    利用历史数据进行深度分析
    """

    def __init__(self, storage: DataStorage):
        self.storage = storage

    async def compare_periods(
        self,
        property_url: str,
        current_start: date,
        current_end: date,
        comparison_type: str = 'year_over_year'
    ) -> TrendComparison:
        """
        周期对比分析
        """
        # 获取当前周期数据
        current_data = await self._get_period_aggregate(
            property_url, current_start, current_end
        )

        # 计算对比周期
        comparison_start, comparison_end = self._get_comparison_period(
            current_start, current_end, comparison_type
        )

        previous_data = await self._get_period_aggregate(
            property_url, comparison_start, comparison_end
        )

        # 计算变化
        changes = self._calculate_changes(current_data, previous_data)

        # 生成洞察
        insights = await self._generate_insights(
            property_url,
            current_start, current_end,
            comparison_start, comparison_end
        )

        return TrendComparison(
            property=property_url,
            currentPeriod={
                'start': current_start.isoformat(),
                'end': current_end.isoformat(),
                'summary': current_data
            },
            comparisonPeriod={
                'start': comparison_start.isoformat(),
                'end': comparison_end.isoformat(),
                'type': comparison_type,
                'summary': previous_data
            },
            changes=changes,
            insights=insights
        )

    def _get_comparison_period(
        self,
        start: date,
        end: date,
        comparison_type: str
    ) -> Tuple[date, date]:
        """计算对比周期"""
        period_length = (end - start).days + 1

        if comparison_type == 'year_over_year':
            return (start - timedelta(days=365), end - timedelta(days=365))
        elif comparison_type == 'month_over_month':
            return (start - timedelta(days=30), end - timedelta(days=30))
        else:  # week_over_week
            return (start - timedelta(days=7), end - timedelta(days=7))

    async def _generate_insights(
        self,
        property_url: str,
        current_start: date,
        current_end: date,
        comp_start: date,
        comp_end: date
    ) -> List[TrendInsight]:
        """生成趋势洞察"""
        insights = []

        # 获取关键词变化
        current_keywords = await self.storage.get_keywords(
            property_url, current_start, current_end
        )
        previous_keywords = await self.storage.get_keywords(
            property_url, comp_start, comp_end
        )

        # 找出显著变化的关键词
        keyword_changes = self._calculate_keyword_changes(
            previous_keywords, current_keywords
        )

        # 正向变化洞察
        top_gainers = sorted(
            keyword_changes,
            key=lambda x: x['percent_change'],
            reverse=True
        )[:5]

        if top_gainers:
            insights.append(TrendInsight(
                type='positive',
                title='表现最佳的关键词',
                description='这些关键词带来了显著增长',
                affectedKeywords=[k['query'] for k in top_gainers],
                confidence=0.85
            ))

        # 负向变化洞察
        top_losers = sorted(
            keyword_changes,
            key=lambda x: x['percent_change']
        )[:5]

        if top_losers:
            # 检测是否算法更新影响
            is_algorithm_impact = self._detect_algorithm_impact(top_losers)

            insights.append(TrendInsight(
                type='negative',
                title='需要关注的下降' + ('（疑似算法更新影响）' if is_algorithm_impact else ''),
                description='这些关键词需要审查和优化',
                affectedKeywords=[k['query'] for k in top_losers],
                confidence=0.75 if is_algorithm_impact else 0.65
            ))

        return insights
```

### 5.4 数据库设计

```sql
-- 每日快照表
CREATE TABLE gsc_snapshots (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    property VARCHAR(500) NOT NULL,
    date DATE NOT NULL,

    -- 汇总数据
    clicks INTEGER NOT NULL DEFAULT 0,
    impressions INTEGER NOT NULL DEFAULT 0,
    ctr DECIMAL(10, 6) NOT NULL DEFAULT 0,
    avg_position DECIMAL(10, 4) NOT NULL DEFAULT 0,

    -- 元数据
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    -- 去重约束
    UNIQUE (property, date)
);

-- 关键词快照表
CREATE TABLE gsc_keyword_snapshots (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    snapshot_id UUID REFERENCES gsc_snapshots(id),
    property VARCHAR(500) NOT NULL,
    date DATE NOT NULL,

    query VARCHAR(500) NOT NULL,
    clicks INTEGER NOT NULL DEFAULT 0,
    impressions INTEGER NOT NULL DEFAULT 0,
    ctr DECIMAL(10, 6) NOT NULL DEFAULT 0,
    position DECIMAL(10, 4) NOT NULL DEFAULT 0,

    UNIQUE (snapshot_id, query)
);

-- 页面快照表
CREATE TABLE gsc_page_snapshots (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    snapshot_id UUID REFERENCES gsc_snapshots(id),
    property VARCHAR(500) NOT NULL,
    date DATE NOT NULL,

    page_url TEXT NOT NULL,
    clicks INTEGER NOT NULL DEFAULT 0,
    impressions INTEGER NOT NULL DEFAULT 0,
    ctr DECIMAL(10, 6) NOT NULL DEFAULT 0,
    position DECIMAL(10, 4) NOT NULL DEFAULT 0,

    UNIQUE (snapshot_id, page_url)
);

-- 索引
CREATE INDEX idx_snapshots_property_date ON gsc_snapshots(property, date);
CREATE INDEX idx_keywords_property_date ON gsc_keyword_snapshots(property, date);
CREATE INDEX idx_keywords_query ON gsc_keyword_snapshots(query);
CREATE INDEX idx_pages_property_date ON gsc_page_snapshots(property, date);

-- 分区（按月，提高查询性能）
CREATE TABLE gsc_snapshots_2026_01 PARTITION OF gsc_snapshots
    FOR VALUES FROM ('2026-01-01') TO ('2026-02-01');
-- ... 其他月份
```

### 5.5 API 设计

```yaml
# GET /api/v1/history/:property
# 获取历史趋势数据

Request:
  path_params:
    property: string (GSC 属性 URL)
  query_params:
    start_date: string (YYYY-MM-DD)
    end_date: string (YYYY-MM-DD)
    dimension: 'keywords' | 'pages' | 'countries' | 'summary' (default: 'summary')
    limit: number (optional, default: 1000)

Response:
  200:
    {
      "success": true,
      "data": {
        "property": "sc-domain:example.com",
        "dateRange": {
          "start": "2024-01-01",
          "end": "2026-09-01"
        },
        "hasFullHistory": true,      # 是否已有完整历史
        "missingDays": [],           # 缺失数据的日期
        "data": [...]
      }
    }

# GET /api/v1/trends/:property
# 获取趋势分析

Request:
  path_params:
    property: string
  query_params:
    current_start: string
    current_end: string
    compare_type: 'week_over_week' | 'month_over_month' | 'year_over_year'

Response:
  200:
    {
      "success": true,
      "data": {
        ... # TrendComparison 对象
      }
    }

# POST /api/v1/history/collect
# 触发数据采集

Request:
  body:
    {
      "properties": ["sc-domain:example.com"],
      "date": "2026-09-04"  // 可选，默认今天
    }

Response:
  200:
    {
      "success": true,
      "data": {
        "collected": 1,
        "skipped": 0,
        "failed": 0
      }
    }
```

---

## 6. AI 对话式分析

### 6.1 功能概述

**功能描述**：在产品中集成 AI 对话能力，用户可以用自然语言查询 SEO 数据，获取智能分析和可视化。

**核心价值**：
- 降低数据分析门槛
- 即时响应探索性分析需求
- 智能解读复杂数据

### 6.2 功能范围

| 功能 | 描述 | 技术方案 |
|------|------|----------|
| 数据查询 | "上周流量最高的内容是什么？" | RAG + 结构化查询 |
| 趋势解读 | "为什么这个月流量下降了？" | 分析 + 生成 |
| 优化建议 | "如何提升这个关键词的排名？" | 知识库 + 推理 |
| 报告生成 | "生成上月的 SEO 周报" | 模板 + 填充 |

### 6.3 数据模型

```typescript
interface ChatMessage {
  id: string;
  role: 'user' | 'assistant' | 'system';

  content: string;

  attachments?: {
    type: 'chart' | 'table' | 'metric';
    data: any;
  }[];

  createdAt: string;
}

interface ChatSession {
  id: string;
  userId: string;
  property: string;

  messages: ChatMessage[];

  context: {
    currentDataRange: { start: string; end: string };
    recentAnalyses: string[];
  };

  createdAt: string;
  updatedAt: string;
}

interface AIAnalysisResult {
  type: 'metric' | 'chart' | 'table' | 'text' | 'suggestion';

  content: any;                     // 根据 type 不同

  sources: string[];                // 引用的数据源

  confidence: number;               // 置信度 0-1

  followUpSuggestions?: string[];   // 建议的后续问题
}
```

### 6.4 技术架构

```
┌─────────────────────────────────────────────────────────────────┐
│                        AI Chat 架构                             │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│   ┌──────────┐                                                 │
│   │  User    │                                                 │
│   │ Input    │                                                 │
│   └────┬─────┘                                                 │
│        │                                                        │
│        ▼                                                        │
│   ┌─────────────────────────────────────────────────────────┐  │
│   │                  Intent Classifier                       │  │
│   │  ┌─────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐  │  │
│   │  │ Query   │  │ Analyze  │  │ Suggest  │  │ Generate │  │  │
│   │  │ Data    │  │ Trend    │  │ Optimize │  │ Report   │  │  │
│   │  └─────────┘  └──────────┘  └──────────┘  └──────────┘  │  │
│   └─────────────────────────────────────────────────────────┘  │
│        │                                                        │
│        ▼                                                        │
│   ┌─────────┐  ┌─────────┐  ┌─────────┐                        │
│   │  RAG    │  │  SQL    │  │ Knowledge│                        │
│   │ Engine  │  │ Builder │  │ Base     │                        │
│   └────┬────┘  └────┬────┘  └────┬────┘                        │
│        │            │            │                             │
│        └────────────┼────────────┘                             │
│                     ▼                                          │
│   ┌─────────────────────────────────────────────────────────┐   │
│   │                    LLM Response                          │   │
│   │  + Structured Data (charts, tables, metrics)             │   │
│   └─────────────────────────────────────────────────────────┘   │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 6.5 实现方案

```python
class SEOChatbot:
    """
    SEO 聊天机器人

    核心能力：
    1. 理解自然语言查询意图
    2. 构建数据查询
    3. 生成分析响应
    """

    def __init__(
        self,
        llm: LLMClient,
        rag_engine: RAGEngine,
        query_builder: SQLQueryBuilder,
        knowledge_base: SEOKnowledgeBase
    ):
        self.llm = llm
        self.rag = rag_engine
        self.query_builder = query_builder
        self.knowledge = knowledge_base

    async def chat(
        self,
        session: ChatSession,
        user_message: str
    ) -> ChatMessage:
        """处理用户消息"""

        # 1. 意图识别
        intent = await self._classify_intent(user_message)

        # 2. 构建响应
        if intent.type == 'query_data':
            result = await self._handle_data_query(intent, session)
        elif intent.type == 'analyze_trend':
            result = await self._handle_trend_analysis(intent, session)
        elif intent.type == 'suggest_optimization':
            result = await self._handle_optimization_suggestion(intent, session)
        elif intent.type == 'generate_report':
            result = await self._handle_report_generation(intent, session)
        else:
            result = await self._handle_general_question(user_message, session)

        # 3. 构建响应消息
        return ChatMessage(
            id=self._generate_id(),
            role='assistant',
            content=result.text,
            attachments=result.attachments,
            createdAt=datetime.utcnow().isoformat()
        )

    async def _classify_intent(self, message: str) -> Intent:
        """
        意图分类

        使用 LLM 或规则进行意图识别
        """
        prompt = f"""
        分类用户查询为以下意图之一：
        - query_data: 查询具体数据（"上周点击量是多少"）
        - analyze_trend: 分析趋势原因（"为什么流量下降了"）
        - suggest_optimization: 获取优化建议（"如何提升排名"）
        - generate_report: 生成报告（"生成周报"）
        - general: 一般问题

        用户查询: {message}

        返回 JSON: {{"type": "意图", "entities": {{}}}}
        """

        response = await self.llm.complete(prompt)
        return Intent.parse_json(response)

    async def _handle_data_query(
        self,
        intent: Intent,
        session: ChatSession
    ) -> AIAnalysisResult:
        """
        处理数据查询

        流程：
        1. 提取查询参数（时间、维度、过滤器）
        2. 构建 SQL 或 API 查询
        3. 执行查询
        4. 格式化结果
        """
        # 从意图中提取参数
        time_range = self._extract_time_range(intent, session)
        dimensions = self._extract_dimensions(intent)
        filters = self._extract_filters(intent)

        # 构建查询
        query = self.query_builder.build(
            property=session.property,
            start_date=time_range.start,
            end_date=time_range.end,
            dimensions=dimensions,
            filters=filters
        )

        # 执行查询
        results = await self.storage.execute(query)

        # 格式化响应
        return self._format_query_result(
            results,
            dimensions,
            intent.original_message
        )

    async def _handle_trend_analysis(
        self,
        intent: Intent,
        session: ChatSession
    ) -> AIAnalysisResult:
        """
        处理趋势分析

        流程：
        1. 获取相关时间段数据
        2. 计算变化和统计
        3. 分析可能原因
        4. 生成自然语言解释
        """
        # 获取数据
        current_data = await self._get_period_data(
            session.property,
            intent.time_range.current
        )
        comparison_data = await self._get_period_data(
            session.property,
            intent.time_range.comparison
        )

        # 计算变化
        changes = self._calculate_changes(current_data, comparison_data)

        # 分析原因
        analysis = await self._analyze_causes(
            changes,
            current_data,
            comparison_data,
            session.property
        )

        # 构建响应
        text = self._generate_trend_explanation(changes, analysis)
        attachments = [
            {
                'type': 'chart',
                'data': {
                    'type': 'line',
                    'series': [
                        {'name': '当前周期', 'data': current_data.time_series},
                        {'name': '对比周期', 'data': comparison_data.time_series}
                    ]
                }
            },
            {
                'type': 'table',
                'data': {
                    'headers': ['指标', '当前', '对比', '变化'],
                    'rows': [
                        ['点击', changes.clicks.current, changes.clicks.previous, changes.clicks.percent],
                        ['展示', changes.impressions.current, changes.impressions.previous, changes.impressions.percent],
                        ['CTR', changes.ctr.current, changes.ctr.previous, changes.ctr.percent]
                    ]
                }
            }
        ]

        return AIAnalysisResult(
            type='text',
            content=text,
            sources=['GSC', '历史数据'],
            confidence=analysis.confidence,
            followUpSuggestions=[
                '查看表现最好的关键词',
                '查看需要优化的内容',
                '获取具体优化建议'
            ]
        )

    async def _analyze_causes(
        self,
        changes: Changes,
        current: PeriodData,
        comparison: PeriodData,
        property_url: str
    ) -> AnalysisResult:
        """
        分析变化原因

        使用知识库和 RAG 增强分析
        """
        # 查询知识库中的相关案例
        similar_cases = await self.rag.search(
            query=f"流量下降 {changes.clicks.percent}% 原因分析",
            limit=3
        )

        # 检查关键词变化
        keyword_changes = await self._analyze_keyword_changes(
            current.keywords,
            comparison.keywords
        )

        # 检查页面变化
        page_changes = await self._analyze_page_changes(
            current.pages,
            comparison.pages
        )

        # 综合分析
        causes = []

        if keyword_changes.top_loser_share > 0.5:
            causes.append({
                'type': 'keyword_shift',
                'description': '关键词排名整体下滑，可能受算法更新影响',
                'confidence': 0.8
            })

        if page_changes.content_decay_indicators:
            causes.append({
                'type': 'content_staleness',
                'description': '部分内容可能过时，需要更新',
                'confidence': 0.7
            })

        # ... 更多原因分析

        return AnalysisResult(
            causes=causes,
            confidence=min(0.9, len(causes) * 0.3 + 0.3)
        )
```

### 6.6 RAG 增强实现

```python
class SEORAGEngine:
    """
    SEO 领域 RAG 引擎

    检索增强生成，提升回答准确性
    """

    def __init__(self, vector_store: VectorStore):
        self.store = vector_store
        self._init_knowledge()

    def _init_knowledge(self):
        """初始化知识库"""
        knowledge_chunks = [
            # SEO 最佳实践
            {
                'id': 'seo_basics',
                'content': '''
                搜索引擎优化的基础包括：
                1. 关键词研究：识别目标受众搜索的词汇
                2. 内容优化：创建高质量、相关性强的内容
                3. 技术 SEO：确保网站可被抓取和索引
                4. 链接建设：获取高质量外部链接
                ''',
                'category': 'foundation'
            },
            # GEO (Generative Engine Optimization)
            {
                'id': 'geo_guide',
                'content': '''
                GEO (生成引擎优化) 关键策略：
                1. Answer Block 优化：确保内容有清晰定义和前置答案
                2. 统计数据密度：每500词包含5+个数据点
                3. Schema 标记：添加 Article、FAQPage 等结构化数据
                4. 引用和来源：标注数据来源和参考资料
                ''',
                'category': 'geo'
            },
            # ... 更多知识
        ]

        # 向量化存储
        for chunk in knowledge_chunks:
            embedding = self._get_embedding(chunk['content'])
            self.store.insert(chunk['id'], embedding, chunk)

    async def search(
        self,
        query: str,
        limit: int = 5,
        category: Optional[str] = None
    ) -> List[KnowledgeChunk]:
        """检索相关知识"""

        # 向量化查询
        query_embedding = self._get_embedding(query)

        # 相似度搜索
        results = await self.store.search(
            query_embedding,
            limit=limit,
            filter={'category': category} if category else None
        )

        return results

    async def augment_prompt(
        self,
        user_query: str,
        context_data: dict
    ) -> str:
        """
        增强提示词

        将相关知识注入到 prompt 中
        """
        # 检索相关知识
        knowledge = await self.search(
            query=user_query,
            limit=3
        )

        # 构建增强 prompt
        prompt = f"""
        用户问题: {user_query}

        相关知识:
        {'=' * 50}
        {chr(10).join(k['content'] for k in knowledge)}
        {'=' * 50}

        当前数据分析上下文:
        {json.dumps(context_data, indent=2)}

        请基于上述知识和数据回答用户问题。
        """

        return prompt
```

### 6.7 API 设计

```yaml
# POST /api/v1/chat/sessions
# 创建聊天会话

Request:
  body:
    {
      "property": "sc-domain:example.com",
      "initialContext": {
        "dateRange": {
          "start": "2026-08-01",
          "end": "2026-08-31"
        }
      }
    }

Response:
  200:
    {
      "success": true,
      "data": {
        "sessionId": "session_xxx",
        "welcomeMessage": "您好！我是您的 SEO 助手。我可以帮您分析流量数据、识别机会、生成报告。有什么可以帮您的？"
      }
    }

# POST /api/v1/chat/sessions/:sessionId/messages
# 发送消息

Request:
  body:
    {
      "content": "为什么这个月流量下降了？"
    }

Response:
  200:
    {
      "success": true,
      "data": {
        "message": {
          "id": "msg_xxx",
          "role": "assistant",
          "content": "根据分析，您的网站流量相比上月下降了 15%。主要原因是...",
          "attachments": [
            {
              "type": "chart",
              "data": {...}
            }
          ],
          "createdAt": "2026-09-04T10:00:00Z"
        },
        "followUpSuggestions": [
          "查看具体哪些关键词在下降",
          "获取提升流量的建议"
        ]
      }
    }

# GET /api/v1/chat/sessions/:sessionId
# 获取会话历史
```

### 6.8 前端实现建议

```
┌────────────────────────────────────────────────────────────────┐
│  🔍 SEO Assistant                              [Clear] [Export]│
├────────────────────────────────────────────────────────────────┤
│                                                                │
│  ┌──────────────────────────────────────────────────────────┐ │
│  │ 👤 上周哪些页面获得了最多流量？                            │ │
│  └──────────────────────────────────────────────────────────┘ │
│                                                                │
│  ┌──────────────────────────────────────────────────────────┐ │
│  │ 🤖 根据 Google Search Console 数据，上周流量最高的 3 个   │ │
│  │    页面是：                                               │ │
│  │                                                           │ │
│  │    1. /blog/seo-guide-2026    1,250 点击                  │ │
│  │    2. /pricing                 890 点击                    │ │
│  │    3. /features               756 点击                    │ │
│  │                                                           │ │
│  │    [📊 查看详细图表]                                      │ │
│  └──────────────────────────────────────────────────────────┘ │
│                                                                │
│  ┌──────────────────────────────────────────────────────────┐ │
│  │ 💬 输入您的问题...                                       │ │
│  └──────────────────────────────────────────────────────────┘ │
│                                                                │
│  💡 建议问题：                                                  │
│  • 为什么这个月流量下降了？                                      │
│  • 生成上月的 SEO 周报                                         │
│  • 如何提升 "best seo tools" 的排名？                          │
└────────────────────────────────────────────────────────────────┘
```

---

## 7. MCP 服务

### 7.1 功能概述

**功能描述**：提供 MCP (Model Context Protocol) 服务器，让用户可以在 Claude、Cursor 等 AI 工具中直接访问 SEO 数据。

**核心价值**：
- 零配置集成
- AI 原生工作流
- 自然语言数据查询

### 7.2 MCP 协议概述

```
MCP (Model Context Protocol) 是 Anthropic 推出的标准化协议，
用于连接 AI 助手与外部数据源/工具。

核心组件：
1. Host - AI 客户端（Claude Desktop, Cursor 等）
2. Client - 连接到服务器的客户端库
3. Server - 提供工具和资源的服务端
4. Protocol - JSON-RPC 2.0 通信协议
```

### 7.3 工具设计

```typescript
// MCP 服务器工具定义
const tools = [
  {
    name: 'seo_list_properties',
    description: '列出用户有权访问的所有 GSC 属性',
    inputSchema: {
      type: 'object',
      properties: {}
    }
  },

  {
    name: 'seo_performance',
    description: '获取搜索性能数据（点击、展示、CTR、排名）',
    inputSchema: {
      type: 'object',
      properties: {
        site_url: {
          type: 'string',
          description: 'GSC 属性 URL'
        },
        start_date: {
          type: 'string',
          description: '开始日期 (YYYY-MM-DD)'
        },
        end_date: {
          type: 'string',
          description: '结束日期 (YYYY-MM-DD)'
        },
        dimensions: {
          type: 'array',
          items: { type: 'string', enum: ['query', 'page', 'country', 'device', 'date'] },
          description: '分组维度'
        },
        row_limit: {
          type: 'number',
          default: 1000
        },
        compare: {
          type: 'boolean',
          default: false,
          description: '是否返回与上一周期的对比'
        }
      },
      required: ['site_url', 'start_date', 'end_date']
    }
  },

  {
    name: 'seo_opportunities',
    description: '获取 Quick-Win SEO 机会（4-20名关键词）',
    inputSchema: {
      type: 'object',
      properties: {
        site_url: { type: 'string' },
        days: {
          type: 'number',
          default: 90,
          description: '分析天数'
        },
        limit: {
          type: 'number',
          default: 50,
          description: '返回数量'
        }
      },
      required: ['site_url']
    }
  },

  {
    name: 'seo_movers',
    description: '获取流量变化最大的查询或页面',
    inputSchema: {
      type: 'object',
      properties: {
        site_url: { type: 'string' },
        dimension: {
          type: 'string',
          enum: ['query', 'page'],
          default: 'query'
        },
        months_back: {
          type: 'number',
          default: 1,
          description: '对比几个月前'
        },
        limit: {
          type: 'number',
          default: 20
        }
      },
      required: ['site_url']
    }
  },

  {
    name: 'seo_geo_score',
    description: '分析 URL 的 GEO 可引用性评分',
    inputSchema: {
      type: 'object',
      properties: {
        url: {
          type: 'string',
          description: '要分析的 URL'
        }
      },
      required: ['url']
    }
  },

  {
    name: 'seo_audit_url',
    description: '审计单个 URL 的索引状态',
    inputSchema: {
      type: 'object',
      properties: {
        site_url: { type: 'string' },
        url: {
          type: 'string',
          description: '要检查的 URL'
        }
      },
      required: ['site_url', 'url']
    }
  },

  {
    name: 'seo_sitemaps',
    description: '获取站点的 sitemap 列表和状态',
    inputSchema: {
      type: 'object',
      properties: {
        site_url: { type: 'string' }
      },
      required: ['site_url']
    }
  }
];
```

### 7.4 服务器实现

```python
# mcp_server/server.py
"""
Sorank SEO MCP 服务器

基于 FastMCP 框架实现
"""

from fastmcp import FastMCP
from pydantic import BaseModel

mcp = FastMCP("Sorank SEO")

# ============ 工具实现 ============

@mcp.tool()
async def list_properties() -> list[dict]:
    """
    列出用户有权访问的所有 GSC 属性
    """
    # 获取当前用户认证
    user = await get_current_user()

    # 从数据库获取属性列表
    properties = await db.property_access.list_for_user(user.id)

    return [
        {
            'siteUrl': p.url,
            'permissionLevel': p.permission,
            'name': p.name or p.url
        }
        for p in properties
    ]


@mcp.tool()
async def get_performance(
    site_url: str,
    start_date: str,
    end_date: str,
    dimensions: list[str] = ['query'],
    row_limit: int = 1000,
    compare: bool = False
) -> dict:
    """
    获取搜索性能数据
    """
    # 验证访问权限
    await verify_property_access(site_url)

    # 构建查询
    query = GSCQuery(
        property=site_url,
        start_date=start_date,
        end_date=end_date,
        dimensions=dimensions,
        row_limit=row_limit
    )

    # 执行查询
    data = await gsc_service.query(query)

    result = {
        'property': site_url,
        'dateRange': {'start': start_date, 'end': end_date},
        'summary': data.summary,
        'rows': data.rows
    }

    # 如果需要对比
    if compare:
        period_days = (parse_date(end_date) - parse_date(start_date)).days
        comp_start = (parse_date(start_date) - timedelta(days=period_days)).isoformat()
        comp_end = (parse_date(end_date) - timedelta(days=period_days)).isoformat()

        comp_query = GSCQuery(
            property=site_url,
            start_date=comp_start,
            end_date=comp_end,
            dimensions=dimensions,
            row_limit=row_limit
        )
        comp_data = await gsc_service.query(comp_query)

        result['comparison'] = {
            'dateRange': {'start': comp_start, 'end': comp_end},
            'summary': comp_data.summary,
            'changes': calculate_changes(data.summary, comp_data.summary)
        }

    return result


@mcp.tool()
async def get_opportunities(
    site_url: str,
    days: int = 90,
    limit: int = 50
) -> dict:
    """
    获取 Quick-Win SEO 机会
    """
    await verify_property_access(site_url)

    # 使用 Quick-Win 检测器
    detector = QuickWinDetector(gsc_service)

    opportunities = await detector.find_opportunities(
        property_url=site_url,
        lookback_days=days,
        limit=limit
    )

    return {
        'property': site_url,
        'period': f'last_{days}_days',
        'totalOpportunities': len(opportunities),
        'potentialClicks': sum(o.potential_clicks for o in opportunities),
        'opportunities': [
            {
                'keyword': o.keyword,
                'position': o.current_position,
                'impressions': o.impressions,
                'potentialClicks': o.potential_clicks,
                'difficulty': o.difficulty,
                'suggestedAction': o.suggested_action
            }
            for o in opportunities
        ]
    }


@mcp.tool()
async def get_geo_score(url: str) -> dict:
    """
    分析 URL 的 GEO 可引用性评分
    """
    # 使用 GEO 评分器
    scorer = GEOCitabilityScorer()

    # 获取页面内容
    content = await fetch_page(url)

    # 评分
    result = scorer.score(content)

    return {
        'url': url,
        'score': result.score,
        'grade': get_grade(result.score),
        'breakdown': result.breakdown,
        'suggestions': result.suggestions,
        'quotableSentences': result.quotable_sentences,
        'analyzedAt': result.analyzed_at
    }


@mcp.tool()
async def inspect_url(site_url: str, url: str) -> dict:
    """
    检查 URL 的 Google 索引状态
    """
    await verify_property_access(site_url)

    # 调用 GSC URL Inspection API
    result = await gsc_service.inspect_url(site_url, url)

    return {
        'url': url,
        'indexStatus': {
            'indexed': result.index_status == 'INDEXED',
            'coverage': result.coverage_state,
            'lastCrawled': result.last_crawl_time,
            'canonical': result.canonical_url,
            'richResults': result.rich_results_types
        },
        'mobile': {
            'usable': result.mobile_usability == 'PASSING',
            'issues': result.mobile_issues
        },
        'crawl': {
            'robots': result.robots_blocked,
            'fetch': result.fetch_state
        }
    }


@mcp.tool()
async def get_sitemaps(site_url: str) -> dict:
    """
    获取站点的 sitemap 信息
    """
    await verify_property_access(site_url)

    sitemaps = await gsc_service.get_sitemaps(site_url)

    return {
        'property': site_url,
        'sitemaps': [
            {
                'path': s.path,
                'lastSubmitted': s.last_submitted,
                'lastDownloaded': s.last_downloaded,
                'warnings': s.warning_count,
                'errors': s.error_count,
                'submittedUrls': s.submitted_urls,
                'indexedUrls': s.indexed_urls
            }
            for s in sitemaps
        ]
    }


# ============ 资源定义 ============

@mcp.resource('seo://{property}/summary')
async def get_property_summary(property: str) -> dict:
    """
    获取属性的简要摘要
    """
    # 获取最近 28 天数据
    data = await get_performance(
        site_url=property,
        start_date=(date.today() - timedelta(days=28)).isoformat(),
        end_date=date.today().isoformat()
    )

    return {
        'property': property,
        'period': '28_days',
        'clicks': data['summary']['clicks'],
        'impressions': data['summary']['impressions'],
        'ctr': data['summary']['ctr'],
        'avgPosition': data['summary']['position']
    }


# ============ 启动服务器 ============

if __name__ == '__main__':
    mcp.run(transport='streamable-http')
```

### 7.5 OAuth 认证实现

```python
# auth/oauth.py
"""
OAuth 2.1 动态客户端注册实现

Sorank 的简化认证流程：
1. MCP 服务器自动处理 OAuth 客户端注册
2. 用户只需一次点击授权
3. 无需手动配置 API Key
"""

from authlib.integrations.starlette_client import OAuth
from starlette.config import Config

class SEOMCP OAuth:
    """
    SEO MCP OAuth 认证管理器
    """

    def __init__(self):
        self.oauth = OAuth()
        self._register_google()

    def _register_google(self):
        """
        注册 Google OAuth

        使用动态客户端注册，无需预配置 client_id/secret
        """
        self.oauth.register(
            name='google',
            client_kwargs={'scope': 'openid email profile'},

            # 动态客户端注册端点
            server_metadata_url='https://accounts.google.com/.well-known/openid-configuration',

            # 客户端凭据（由服务器自动注册）
            client_id=None,  # 动态分配
            client_secret=None,

            # GSC 特定 scope
            scopes_to_grant=['https://www.googleapis.com/auth/webmasters.readonly']
        )

    async def authorize(self, redirect_uri: str) -> str:
        """
        获取授权 URL

        用户访问此 URL 进行授权
        """
        return await self.oauth.google.authorize_redirect(redirect_uri)

    async def get_token(self, code: str, redirect_uri: str) -> dict:
        """
        交换授权码获取 token
        """
        token = await self.oauth.google.fetch_token(
            authorization_response=code,
            redirect_uri=redirect_uri
        )

        # 存储 token（加密）
        await self._store_token(token)

        return token

    async def get_gsc_client(self, user_id: str) -> GSCClient:
        """
        获取 GSC 客户端
        """
        token = await self._get_token(user_id)

        return GSCClient(access_token=token['access_token'])
```

### 7.6 部署架构

```
┌─────────────────────────────────────────────────────────────────┐
│                      MCP 服务部署架构                            │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌─────────────┐     ┌─────────────┐     ┌─────────────┐       │
│  │  Claude     │     │   Cursor    │     │   其他      │       │
│  │  Desktop    │     │   Agent     │     │   MCP 客户端 │       │
│  └──────┬──────┘     └──────┬──────┘     └──────┬──────┘       │
│         │                   │                   │              │
│         └───────────────────┼───────────────────┘              │
│                             │                                  │
│                             ▼                                  │
│  ┌───────────────────────────────────────────────────────────┐ │
│  │                  MCP Gateway                               │ │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐        │ │
│  │  │ Rate Limit  │  │   Auth      │  │   Logging   │        │ │
│  │  └─────────────┘  └─────────────┘  └─────────────┘        │ │
│  └───────────────────────────────────────────────────────────┘ │
│                             │                                  │
│         ┌───────────────────┼───────────────────┐               │
│         ▼                   ▼                   ▼               │
│  ┌─────────────┐     ┌─────────────┐     ┌─────────────┐      │
│  │   SEO      │     │   GSC       │     │   AI       │      │
│  │   Core     │     │   Adapter   │     │   Services │      │
│  └─────────────┘     └─────────────┘     └─────────────┘      │
│                                                                 │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │                    数据存储层                             │  │
│  │  ┌─────────┐  ┌─────────┐  ┌─────────┐                 │  │
│  │  │   GSC   │  │  缓存   │  │  用户   │                 │  │
│  │  │  历史   │  │  Redis  │  │   DB    │                 │  │
│  │  └─────────┘  └─────────┘  └─────────┘                 │  │
│  └───────────────────────────────────────────────────────────┘  │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 7.7 配置示例

```yaml
# mcp_config.yaml
server:
  name: "SEO MCP Server"
  version: "1.0.0"
  transport: "streamable-http"

oauth:
  provider: "google"
  scopes:
    - "https://www.googleapis.com/auth/webmasters.readonly"

security:
  rate_limit:
    requests_per_minute: 60
    burst: 10

  allowed_origins:
    - "https://claude.ai"
    - "https://cursor.sh"

storage:
  token_encryption: true
  token_expiry_hours: 8760  # 1 year

features:
  enable_history_beyond_gsc: true  # 使用自有存储超越16个月限制
  enable_geo_scoring: true
  enable_opportunities: true
```

---

## 附录：技术栈建议

| 组件 | 推荐技术 | 备选 |
|------|----------|------|
| 后端框架 | FastAPI | NestJS |
| MCP SDK | @modelcontextprotocol/sdk | FastMCP |
| 数据库 | PostgreSQL + TimescaleDB | ClickHouse |
| 缓存 | Redis | Memcached |
| 向量存储 | pgvector | Pinecone |
| LLM | Claude API | GPT-4 |
| 前端 | React + Tailwind | Vue |

---

## 实施优先级建议

| 阶段 | 功能 | 预计工时 | 优先级 |
|------|------|----------|--------|
| MVP | GEO Citability Score | 2-3 周 | 🔴 |
| MVP | Quick-Win 检测 | 1-2 周 | 🔴 |
| V1 | 流量波动预警 | 2 周 | 🟡 |
| V1 | Answer Block 检测 | 2 周 | 🟡 |
| V2 | 历史数据存储 | 3-4 周 | 🟢 |
| V2 | AI 对话分析 | 4-6 周 | 🟢 |
| V3 | MCP 服务 | 3-4 周 | 🔵 |

---

*文档版本：v1.0 | 生成日期：2026-09-04*
