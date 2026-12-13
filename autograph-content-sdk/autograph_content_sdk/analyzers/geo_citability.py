"""
GEO Citability Score 分析器

基于 Princeton/Georgia Tech/IIT Delhi 2024 研究实现的 AI 可引用性评分器。

评分维度：
1. Answer Block Quality (30%): 定义模式、前置答案块
2. Passage Self-Containment (25%): 段落独立性、代词依赖度
3. Structural Extractability (20%): Schema 完整性、标题层级
4. Statistical Density (15%): 数据点密度、来源标注
5. Authority & Freshness (10%): 作者信息、更新时间

论文引用：
- "GEO: Generative Engine Optimization" (KDD 2024)
- 引用提升: 添加统计数据 +40%, 引用 +41%, 权威来源 +115%
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from autograph_content_sdk.analyzers.chinese_text_stats import count_words_cn, char_count

__all__ = ["GEOCitabilityScorer", "GEOCitabilityResult"]


# =============================================================================
# 数据模型
# =============================================================================

@dataclass
class AnswerBlockMetrics:
    """Answer Block 评分详情"""
    score: float                           # 0-30
    definitions_found: int                 # 找到的定义模式数
    answer_blocks_found: int                # 找到的答案块数
    total_headings: int                    # 总标题数
    coverage: float                        # 答案块覆盖率 0-1


@dataclass
class SelfContainmentMetrics:
    """段落自包含性评分详情"""
    score: float                          # 0-25
    pronoun_ratio: float                  # 代词依赖比例 0-1
    standalone_passages: int               # 独立段落数
    total_passages: int                   # 总段落数


@dataclass
class StructureMetrics:
    """结构化评分详情"""
    score: float                          # 0-20
    schema_types: List[str]              # 检测到的 Schema 类型
    missing_schemas: List[str]           # 缺失的 Schema
    heading_hierarchy: str               # valid/broken/missing


@dataclass
class StatisticsMetrics:
    """统计密度评分详情"""
    score: float                          # 0-15
    stats_per_500_words: float            # 每500词数据点数
    sourced_claims: int                  # 有来源的声明数
    total_claims: int                     # 总声明数
    # C-S7：建议文案必须能按**实际字数**给出口径，否则只会输出
    # 「每 500 词 0.0 个数据点」这种无法行动的空话。
    total_words: int = 0                  # 实际字数（中英数混排字符口径）
    stats_found: int = 0                  # 实际检测到的数据点段落数


@dataclass
class AuthorityMetrics:
    """权威性评分详情"""
    score: float                          # 0-10
    has_named_author: bool
    author_schema: bool
    same_as_links: int
    date_modified: Optional[str]         # ISO 日期
    days_since_update: Optional[int]     # 天数；无日期时为 None（不默认 365）


@dataclass
class GEOSuggestion:
    """优化建议"""
    category: str                        # answer_block/structure/statistics/authority/freshness
    priority: str                        # high/medium/low
    impact: float                        # 预估提升分数
    title: str
    description: str
    example: Optional[Dict[str, str]] = None


@dataclass
class GEOCitabilityResult:
    """GEO 可引用性评分结果"""
    url: str
    score: float                         # 0-100 总分
    grade: str                           # poor < 50, fair 50-74, good 75-84, excellent >= 85

    # 分项得分
    breakdown: Dict[str, Any] = field(default_factory=dict)

    # 优化建议
    suggestions: List[GEOSuggestion] = field(default_factory=list)

    # AI 最可能引用的句子
    quotable_sentences: List[str] = field(default_factory=list)

    # 元数据
    analyzed_at: str = ""
    word_count: int = 0
    language: str = "zh"


# =============================================================================
# 常量定义
# =============================================================================

# 发布阈值
PUBLISH_CUTOFF = 75
RELIABLE_CITATION_THRESHOLD = 85

# 定义模式正则
DEFINITION_PATTERNS = [
    r'^([A-Z][\u4e00-\u9fa5A-Za-z\s]+)\s+是\s+',           # 中文 "X 是..."
    r'^([A-Z][\u4e00-\u9fa5A-Za-z\s]+)\s+is\s+',           # 英文 "X is..."
    r'^([A-Z][\u4e00-\u9fa5A-Za-z\s]+)\s+指\s+',           # "X 指..."
    r'^([A-Z][\u4e00-\u9fa5A-Za-z\s]+)\s+表示\s+',         # "X 表示..."
    r'^([A-Z][\u4e00-\u9fa5A-Za-z\s]+)\s+代表\s+',         # "X 代表..."
    r'^([A-Z][\u4e00-\u9fa5A-Za-z\s]+)\s+meaning\s+',     # "X meaning..."
    r'^([A-Z][\u4e00-\u9fa5A-Za-z\s]+)\s+refers\s+to\s+', # "X refers to..."
    r'^([A-Z][\u4e00-\u9fa5A-Za-z\s]+)\s+can\s+be\s+defined\s+',
]

# 问题式标题模式
QUESTION_PATTERNS = [
    r'^(什么是|什么\s*是|什么叫|何为)',
    r'^(如何|怎样|怎么)\s*(做|进行|实现|使用|创建|设置)',
    r'^(为什么|为何)',
    r'^(何时|什么时候|在何时)',
    r'^(哪里|在何处|在哪儿)',
    r'^what\s+is',
    r'^how\s+to',
    r'^why\s+',
]

# 统计数字正则
STAT_PATTERNS = [
    r'\d+%',                              # 百分比
    r'\$\d+',                             # 金钱
    r'\d+k',                              # 数千
    r'\d+m',                              # 数百万
    r'\b\d{4}\b',                        # 年份
    r'\d+\s*(人|个|次|条|家|%)',         # 中文数量
    r'\d+\s*(people|users|customers|companies)',
]

# 代词列表
PRONOUNS = {
    'zh': ['他', '她', '它', '他们', '她们', '它们', '我们', '你', '这个', '那个', '这些', '那些', '其', '此'],
    'en': ['he', 'she', 'it', 'they', 'we', 'you', 'this', 'that', 'these', 'those', 'its', 'his', 'her', 'their']
}

# 必需 Schema
REQUIRED_SCHEMAS = ['Article', 'Organization']
OPTIONAL_SCHEMAS = ['FAQPage', 'Speakable', 'Person']

# 最优段落长度范围
OPTIMAL_PARAGRAPH_LENGTH = (40, 60)  # 词数


# =============================================================================
# 内容块解析
# =============================================================================

@dataclass
class ContentBlock:
    """内容块"""
    type: str          # heading/h1/h2/h3/paragraph/list/table
    text: str
    level: int = 0     # 标题层级


class ContentParser:
    """内容解析器"""

    def __init__(self):
        self.heading_pattern = re.compile(r'^(#{1,6})\s+(.+)$')
        self.list_pattern = re.compile(r'^[\-\*\d]+\s+')

    def parse(self, content: str) -> List[ContentBlock]:
        """解析内容为块列表"""
        blocks = []
        lines = content.split('\n')

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # 检测标题
            heading_match = self.heading_pattern.match(line)
            if heading_match:
                level = len(heading_match.group(1))
                blocks.append(ContentBlock(
                    type=f'h{level}',
                    text=heading_match.group(2),
                    level=level
                ))
                continue

            # 检测列表
            if self.list_pattern.match(line):
                blocks.append(ContentBlock(type='list', text=line))
                continue

            # 段落
            blocks.append(ContentBlock(type='paragraph', text=line))

        return blocks

    def extract_heading_blocks(self, blocks: List[ContentBlock]) -> List[tuple[str, str]]:
        """提取标题-内容块对"""
        pairs = []
        current_heading = None
        current_content = []

        for block in blocks:
            if block.type.startswith('h'):
                if current_heading:
                    pairs.append((
                        current_heading,
                        ' '.join(current_content)
                    ))
                current_heading = block.text
                current_content = []
            elif block.type == 'paragraph' and current_heading:
                current_content.append(block.text)

        if current_heading and current_content:
            pairs.append((current_heading, ' '.join(current_content)))

        return pairs


# =============================================================================
# GEO Citability Score 分析器
# =============================================================================

class GEOCitabilityScorer:
    """
    GEO 可引用性评分器

    基于学术研究实现的 AI 搜索引擎可引用性评分算法。
    """

    def __init__(self):
        self.parser = ContentParser()

    def score(
        self,
        content: str,
        url: str = "",
        title: str = "",
        author_name: Optional[str] = None,
        date_modified: Optional[str] = None,
        schema_markup: Optional[List[Dict]] = None,
        same_as_links: int = 0,
    ) -> GEOCitabilityResult:
        """
        计算 GEO 可引用性评分

        Args:
            content: 待分析内容
            url: 内容 URL（可选）
            title: 内容标题（可选）
            author_name: 作者名（可选）
            date_modified: 最后修改日期 ISO 字符串（可选）
            schema_markup: Schema 标记列表（可选）
            same_as_links: sameAs 链接数（可选）

        Returns:
            GEOCitabilityResult: 评分结果
        """
        from datetime import datetime

        # 解析内容
        blocks = self.parser.parse(content)
        heading_pairs = self.parser.extract_heading_blocks(blocks)

        # 获取段落文本
        paragraphs = [b.text for b in blocks if b.type == 'paragraph']
        word_count = count_words_cn(content)["total_words"]

        # 分项评分
        answer_block = self._score_answer_block(heading_pairs, blocks)
        self_containment = self._score_self_containment(paragraphs)
        structure = self._score_structure(
            blocks,
            schema_markup or [],
            title
        )
        statistics = self._score_statistics(paragraphs)
        authority = self._score_authority(
            author_name,
            date_modified,
            same_as_links
        )

        # 计算总分
        total = (
            answer_block.score +
            self_containment.score +
            structure.score +
            statistics.score +
            authority.score
        )

        # 生成建议
        suggestions = self._generate_suggestions({
            'answer_block': answer_block,
            'self_containment': self_containment,
            'structure': structure,
            'statistics': statistics,
            'authority': authority,
        }, heading_pairs)

        # 提取可引用句子
        quotable = self._extract_quotable(paragraphs)

        # 确定等级
        grade = self._get_grade(total)

        return GEOCitabilityResult(
            url=url,
            score=round(total, 1),
            grade=grade,
            breakdown={
                'answerBlock': {
                    'score': round(answer_block.score, 1),
                    'definitionsFound': answer_block.definitions_found,
                    'answerBlocksFound': answer_block.answer_blocks_found,
                    'totalHeadings': answer_block.total_headings,
                    'coverage': round(answer_block.coverage, 2),
                },
                'selfContainment': {
                    'score': round(self_containment.score, 1),
                    'pronounRatio': round(self_containment.pronoun_ratio, 2),
                    'standalonePassages': self_containment.standalone_passages,
                    'totalPassages': self_containment.total_passages,
                },
                'structure': {
                    'score': round(structure.score, 1),
                    'schemaTypes': structure.schema_types,
                    'missingSchemas': structure.missing_schemas,
                    'headingHierarchy': structure.heading_hierarchy,
                },
                'statistics': {
                    'score': round(statistics.score, 1),
                    'statsPer500Words': round(statistics.stats_per_500_words, 1),
                    'sourcedClaims': statistics.sourced_claims,
                    'totalClaims': statistics.total_claims,
                    # C-S7：回传实际字数与实测数据点数，供页面按真实字数解释建议
                    'totalWords': statistics.total_words,
                    'statsFound': statistics.stats_found,
                },
                'authority': {
                    'score': round(authority.score, 1),
                    'hasNamedAuthor': authority.has_named_author,
                    'authorSchema': authority.author_schema,
                    'sameAsLinks': authority.same_as_links,
                    'dateModified': authority.date_modified,
                    'daysSinceUpdate': authority.days_since_update,
                },
                # C-S7：总分必须等于分项求和算式，且随响应返回可展示（等权 5 分项求和，满分 50→映射 100）
                'formula': (
                    'total = answerBlock.score + selfContainment.score + structure.score'
                    ' + statistics.score + authority.score'
                ),
                'scoring_scope': 'GEO_Citability',
            },
            suggestions=suggestions,
            quotable_sentences=quotable,
            analyzed_at=datetime.utcnow().isoformat(),
            word_count=word_count,
            language=self._detect_language(content),
        )

    def _score_answer_block(
        self,
        heading_pairs: List[tuple],
        blocks: List[ContentBlock]
    ) -> AnswerBlockMetrics:
        """
        评分维度 1: Answer Block Quality (30分)

        检查：
        1. 是否使用定义模式开头
        2. 标题后是否有前置答案块
        """
        definitions_found = 0
        answer_blocks = 0

        # 检测前几段的定义模式
        all_text = ' '.join(b.text for b in blocks if b.type == 'paragraph')
        for pattern in DEFINITION_PATTERNS:
            if re.search(pattern, all_text, re.IGNORECASE):
                definitions_found += 1
                break  # 找到一个即可

        # 检测答案块
        total_headings = len([b for b in blocks if b.type.startswith('h')])

        for heading, block_content in heading_pairs:
            if self._is_answer_block(heading, block_content):
                answer_blocks += 1

        # 计算覆盖率
        coverage = answer_blocks / total_headings if total_headings > 0 else 0

        # 分数计算
        def_score = 15 if definitions_found > 0 else 0
        coverage_score = coverage * 15

        return AnswerBlockMetrics(
            score=def_score + coverage_score,
            definitions_found=definitions_found,
            answer_blocks_found=answer_blocks,
            total_headings=total_headings,
            coverage=coverage,
        )

    def _is_answer_block(self, heading: str, content: str) -> bool:
        """判断是否是合格的 Answer Block"""
        if not content or len(content) < 30:
            return False

        # 中文字符口径：中文 1 字≈1 词，用字符数判断长度（取消英文空格分词依赖）
        effective_len = count_words_cn(content)["total_words"]
        if effective_len < OPTIMAL_PARAGRAPH_LENGTH[0]:
            return False

        # 检查是否以定义模式开头
        first_sentence = content.split('。')[0] if '。' in content else content.split('.')[0]
        first_sentence = first_sentence.strip()

        for pattern in DEFINITION_PATTERNS:
            if re.search(pattern, first_sentence, re.IGNORECASE):
                return True

        # 检查问题式标题 + 答案
        for pattern in QUESTION_PATTERNS:
            if re.search(pattern, heading, re.IGNORECASE):
                # 问题式标题后的内容更可能是答案
                if effective_len >= 20:
                    return True

        return False

    def _score_self_containment(
        self,
        paragraphs: List[str]
    ) -> SelfContainmentMetrics:
        """
        评分维度 2: Passage Self-Containment (25分)

        评估段落是否可独立理解，减少代词依赖。
        """
        if not paragraphs:
            return SelfContainmentMetrics(
                score=0,
                pronoun_ratio=1.0,
                standalone_passages=0,
                total_passages=0
            )

        standalone = 0
        total_pronouns = 0
        total_words = 0

        for para in paragraphs:
            # 词数按字符口径（中文按字计）
            para_words = count_words_cn(para)["total_words"]
            total_words += para_words

            # 计算代词密度
            para_lower = para.lower()
            pronoun_count = sum(
                1 for p in PRONOUNS['zh'] + PRONOUNS['en']
                if p in para_lower
            )
            total_pronouns += pronoun_count

            # 判断是否独立
            if self._is_self_contained(para):
                standalone += 1

        pronoun_ratio = total_pronouns / total_words if total_words > 0 else 1.0
        coverage = standalone / len(paragraphs) if paragraphs else 0

        # 分数 = 独立率 * 25
        return SelfContainmentMetrics(
            score=coverage * 25,
            pronoun_ratio=pronoun_ratio,
            standalone_passages=standalone,
            total_passages=len(paragraphs),
        )

    def _is_self_contained(self, text: str) -> bool:
        """判断段落是否自包含"""
        first_sentence = text.split('。')[0] if '。' in text else text.split('.')[0]
        first_sentence = first_sentence.strip()

        # 首句应该完整且不太短
        if len(first_sentence) < 20:
            return False

        # 检查首词是否代词（中英混排，用 tokenize 而非空格 split）
        if first_sentence and (first_sentence[0].isupper() or '\u4e00' <= first_sentence[0] <= '\u9fff'):
            tokens = re.findall(r'[A-Za-z]+|[\u4e00-\u9fff]', first_sentence)
            first_word = tokens[0] if tokens else ''
            if first_word.lower() not in ['this', 'that', 'these', 'those', 'it', 'he', 'she', 'they']:
                return True

        return False

    def _score_structure(
        self,
        blocks: List[ContentBlock],
        schema_markup: List[Dict],
        title: str
    ) -> StructureMetrics:
        """
        评分维度 3: Structural Extractability (20分)

        检查：
        1. Schema 完整性
        2. 标题层级
        """
        # Schema 检测
        schema_types = set()
        for schema in schema_markup:
            schema_type = schema.get('@type', '')
            if schema_type:
                schema_types.add(schema_type)

        # 检查必需 Schema
        missing = [s for s in REQUIRED_SCHEMAS if s not in schema_types]
        for s in OPTIONAL_SCHEMAS:
            if s not in schema_types:
                missing.append(s)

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
        heading_hierarchy = self._check_heading_hierarchy(blocks)
        hierarchy_score = 10 if heading_hierarchy == 'valid' else 5

        return StructureMetrics(
            score=schema_score + hierarchy_score,
            schema_types=list(schema_types),
            missing_schemas=missing,
            heading_hierarchy=heading_hierarchy,
        )

    def _check_heading_hierarchy(self, blocks: List[ContentBlock]) -> str:
        """检查标题层级是否正确"""
        levels = []
        for block in blocks:
            if block.type.startswith('h'):
                levels.append(block.level)

        if not levels:
            return 'missing'

        # 检查层级顺序（H1 -> H2 -> H3，不能跳级太多）
        for i in range(len(levels) - 1):
            if levels[i + 1] < levels[i]:  # H2 -> H1 不可
                return 'broken'
            if levels[i + 1] - levels[i] > 1:  # H1 -> H3 跳级
                return 'broken'

        return 'valid'

    def _score_statistics(
        self,
        paragraphs: List[str]
    ) -> StatisticsMetrics:
        """
        评分维度 4: Statistical Density (15分)

        评估统计数据和来源标注的密度。
        """
        stats_found = 0
        sourced_claims = 0
        total_claims = 0

        for para in paragraphs:
            # 检测统计数据
            has_stat = any(re.search(p, para) for p in STAT_PATTERNS)
            if has_stat:
                stats_found += 1

            # 检测来源标注
            has_source = any(
                kw in para.lower()
                for kw in ['according to', 'source:', 'data from', '研究表明', '根据', '来源']
            )
            if has_stat:
                total_claims += 1
                if has_source:
                    sourced_claims += 1

        # 计算每500词的数据点数（字符口径词数）
        total_words = sum(count_words_cn(p)["total_words"] for p in paragraphs)
        stats_per_500 = (stats_found / total_words * 500) if total_words > 0 else 0

        # 分数计算（5个/500词为满分）
        density_score = min(stats_per_500 / 5, 1) * 10
        source_score = (sourced_claims / total_claims * 5) if total_claims > 0 else 0

        return StatisticsMetrics(
            score=density_score + source_score,
            stats_per_500_words=stats_per_500,
            sourced_claims=sourced_claims,
            total_claims=total_claims,
            total_words=total_words,
            stats_found=stats_found,
        )

    def _score_authority(
        self,
        author_name: Optional[str],
        date_modified: Optional[str],
        same_as_links: int
    ) -> AuthorityMetrics:
        """
        评分维度 5: Authority & Freshness (10分)

        检查作者信息和内容新鲜度。
        """
        from datetime import datetime, timezone

        author_score = 0
        freshness_score = 2  # 无日期时中性值，不惩罚也不默认「365天未更新」
        days_since: Optional[int] = None  # 无 date_modified 时保持 None

        # 作者评分
        if author_name and author_name not in ['admin', 'editor', '匿名']:
            author_score += 4  # 有命名作者
            # 假设有 author_schema（需要从 schema 中检测，这里简化处理）
            author_score += 3

        # sameAs 链接
        if same_as_links >= 3:
            author_score += 3
        elif same_as_links > 0:
            author_score += 1

        # 新鲜度评分（仅有日期时才计算，无日期不判「365天未更新」）
        if date_modified:
            try:
                # 统一为 UTC aware，避免 naive/aware 相减抛 TypeError 被吞成 None
                if 'T' in date_modified:
                    modified = datetime.fromisoformat(date_modified.replace('Z', '+00:00'))
                    if modified.tzinfo is None:
                        modified = modified.replace(tzinfo=timezone.utc)
                else:
                    modified = datetime.strptime(date_modified, '%Y-%m-%d').replace(tzinfo=timezone.utc)
                days_since = (datetime.now(timezone.utc) - modified).days
            except Exception:
                days_since = None

            if days_since is not None:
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

        return AuthorityMetrics(
            score=author_score + freshness_score,
            has_named_author=bool(author_name and author_name not in ['admin', 'editor']),
            author_schema=False,  # 简化处理
            same_as_links=same_as_links,
            date_modified=date_modified,
            days_since_update=days_since,
        )

    def _generate_suggestions(
        self,
        breakdown: Dict[str, Any],
        heading_pairs: List[tuple]
    ) -> List[GEOSuggestion]:
        """根据评分结果生成优化建议"""
        suggestions = []

        # Answer Block 建议
        ab = breakdown['answer_block']
        if ab.score < 20:
            suggestions.append(GEOSuggestion(
                category='answer_block',
                priority='high',
                impact=10,
                title='添加 Answer Block',
                description='在每个 H2/H3 标题后添加 40-60 词的独立答案段落，使用定义模式开头',
                example={
                    'before': 'SEO 优化是...',
                    'after': '什么是 SEO：SEO（搜索引擎优化）是一种通过优化网站内容和结构来提高在搜索引擎结果中排名的技术和实践。'
                }
            ))

        # Schema 建议
        structure = breakdown['structure']
        if structure.missing_schemas:
            missing = ', '.join(structure.missing_schemas[:3])
            suggestions.append(GEOSuggestion(
                category='structure',
                priority='medium',
                impact=5,
                title=f'添加缺失的 Schema: {missing}',
                description='在页面中添加 JSON-LD Schema 标记，帮助 AI 理解内容结构',
            ))

        # 统计密度建议
        stats = breakdown['statistics']
        if stats.stats_per_500_words < 3:
            # C-S7：建议必须按**实际字数**给出可执行目标，而不是复述
            # 「每 500 词 0.0 个数据点」。目标 = 实际字数按每 500 字 5 个
            # 折算（至少 1 个），并说明当前实测数据点个数。
            target_points = max(1, math.ceil(stats.total_words / 500 * 5)) if stats.total_words else 1
            if stats.total_words:
                basis = f"当前正文 {stats.total_words} 字，实测 {stats.stats_found} 个数据点"
            else:
                basis = f"当前正文无有效字数统计，实测 {stats.stats_found} 个数据点"
            suggestions.append(GEOSuggestion(
                category='statistics',
                priority='medium',
                impact=5,
                title='增加统计数据和来源',
                description=f'{basis}；建议按每 500 字 5 个数据点的密度补充到 {target_points} 个，并标注来源',
            ))

        # 自包含性建议
        sc = breakdown['self_containment']
        if sc.pronoun_ratio > 0.15:
            suggestions.append(GEOSuggestion(
                category='answer_block',
                priority='medium',
                impact=4,
                title='减少代词依赖',
                description=f'代词密度 {sc.pronoun_ratio*100:.0f}% 略高，建议每个段落开头使用完整主语',
            ))

        # 新鲜度建议（仅有真实日期才提示；无日期 days_since_update=None 不提示）
        auth = breakdown['authority']
        if auth.days_since_update is not None and auth.days_since_update > 90:
            suggestions.append(GEOSuggestion(
                category='freshness',
                priority='low',
                impact=3,
                title='更新内容新鲜度',
                description=f'内容已 {auth.days_since_update} 天未更新，建议更新以提高 AI 引用率',
            ))

        # 按优先级排序
        priority_order = {'high': 0, 'medium': 1, 'low': 2}
        suggestions.sort(key=lambda x: priority_order[x.priority])

        return suggestions

    def _extract_quotable(self, paragraphs: List[str]) -> List[str]:
        """提取 AI 最可能引用的句子"""
        quotable = []

        for para in paragraphs:
            # 优先提取：包含数据、定义、具体声明的段落
            has_stats = any(re.search(p, para) for p in STAT_PATTERNS)
            has_def = any(re.search(p, para, re.IGNORECASE) for p in DEFINITION_PATTERNS[:4])

            if has_stats or has_def:
                # 取前两句
                sentences = para.replace('。', '.').split('.')
                if sentences:
                    quotable.append(sentences[0].strip())

        return quotable[:2]

    def _get_grade(self, score: float) -> str:
        """根据分数返回等级"""
        if score >= 85:
            return 'excellent'
        elif score >= 75:
            return 'good'
        elif score >= 50:
            return 'fair'
        else:
            return 'poor'

    def _detect_language(self, content: str) -> str:
        """检测内容语言"""
        chinese_chars = len(re.findall(r'[\u4e00-\u9fa5]', content))
        english_words = len(re.findall(r'[a-zA-Z]+', content))

        if chinese_chars > english_words:
            return 'zh'
        else:
            return 'en'
