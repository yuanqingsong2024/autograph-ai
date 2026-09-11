"""
Answer Block 检测与优化分析器

专注于检测内容中的 Answer Block 质量，并提供优化建议。

Answer Block 定义：
1. 位于标题（H2/H3）之后
2. 前 40-60 词可独立作为答案
3. 使用定义模式开头
4. 包含具体数据和来源
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from .geo_citability import (
    ContentBlock,
    ContentParser,
    DEFINITION_PATTERNS,
    QUESTION_PATTERNS,
    STAT_PATTERNS,
    OPTIMAL_PARAGRAPH_LENGTH,
)

__all__ = ["AnswerBlockAnalyzer", "AnswerBlockResult"]


# =============================================================================
# 数据模型
# =============================================================================

@dataclass
class BlockQuality:
    """单个块的评估质量"""
    word_count: int
    has_definition: bool           # 是否以定义开头
    has_statistics: bool           # 是否包含数据
    first_sentence_complete: bool # 首句是否完整
    readability_score: float       # 可读性分数 0-100
    has_list: bool               # 是否包含列表
    has_source: bool              # 是否有来源标注


@dataclass
class AnswerBlock:
    """Answer Block 详情"""
    id: str
    heading: str                           # 所属标题
    content: str                          # 答案内容（截断）

    quality: str                          # excellent/good/needs_improvement/poor

    metrics: BlockQuality

    issues: List[str]                    # 发现的问题
    suggestions: List[str]                # 改进建议


@dataclass
class AnswerBlockRecommendation:
    """优化建议"""
    type: str                           # add_block/improve_block/restructure
    target_heading: Optional[str]

    priority: str                        # high/medium/low
    effort: str                          # low/medium/high

    description: str

    example: Optional[Dict[str, str]] = None


@dataclass
class AnswerBlockResult:
    """Answer Block 分析结果"""
    url: str
    score: float                         # 0-100

    blocks: List[AnswerBlock] = field(default_factory=list)

    statistics: Dict[str, int] = field(default_factory=dict)

    recommendations: List[AnswerBlockRecommendation] = field(default_factory=list)


# =============================================================================
# Answer Block 分析器
# =============================================================================

class AnswerBlockAnalyzer:
    """
    Answer Block 分析器

    检测内容中 Answer Block 的质量，并提供优化建议。
    """

    # 最优/可接受长度范围
    OPTIMAL_LENGTH = (40, 60)         # 最优词数
    ACCEPTABLE_LENGTH = (30, 80)       # 可接受范围

    def __init__(self):
        self.parser = ContentParser()

    def analyze(
        self,
        content: str,
        url: str = "",
        title: str = ""
    ) -> AnswerBlockResult:
        """
        分析 Answer Block

        Args:
            content: 待分析内容
            url: 内容 URL（可选）
            title: 内容标题（可选）

        Returns:
            AnswerBlockResult: 分析结果
        """
        # 解析内容
        blocks = self.parser.parse(content)
        heading_pairs = self.parser.extract_heading_blocks(blocks)

        # 分析每个块
        analyzed_blocks = []
        for i, (heading, block_content) in enumerate(heading_pairs):
            block = self._analyze_single_block(
                heading_id=f"block_{i}",
                heading=heading,
                content=block_content
            )
            analyzed_blocks.append(block)

        # 统计
        stats = self._calculate_statistics(analyzed_blocks)

        # 生成建议
        recommendations = self._generate_recommendations(
            analyzed_blocks,
            heading_pairs,
            title
        )

        # 计算总分
        score = self._calculate_overall_score(analyzed_blocks)

        return AnswerBlockResult(
            url=url,
            score=score,
            blocks=analyzed_blocks,
            statistics=stats,
            recommendations=recommendations
        )

    def _analyze_single_block(
        self,
        heading_id: str,
        heading: str,
        content: str
    ) -> AnswerBlock:
        """分析单个答案块"""
        words = content.split()

        # 检测各项指标
        has_definition = self._has_definition_pattern(content)
        has_statistics = self._has_statistics(content)
        first_sentence_complete = self._is_first_sentence_complete(content)
        readability = self._calculate_readability(content)
        has_list = self._has_list(content)
        has_source = self._has_source(content)

        # 长度评估
        word_count = len(words)
        if self.OPTIMAL_LENGTH[0] <= word_count <= self.OPTIMAL_LENGTH[1]:
            length_quality = 'optimal'
        elif self.ACCEPTABLE_LENGTH[0] <= word_count <= self.ACCEPTABLE_LENGTH[1]:
            length_quality = 'acceptable'
        else:
            length_quality = 'poor'

        # 综合质量评估
        quality_score = self._calculate_block_score(
            has_definition=has_definition,
            has_statistics=has_statistics,
            first_sentence_complete=first_sentence_complete,
            has_list=has_list,
            has_source=has_source,
            length_quality=length_quality
        )

        quality = self._score_to_quality(quality_score)

        # 问题识别
        issues = []
        suggestions = []

        if not has_definition:
            issues.append('缺少定义模式开头')
            suggestions.append(
                f'使用定义模式开头，如："{heading} 是..." 或 "什么是 {heading.strip("# ").strip()}"'
            )

        if not has_statistics and word_count > 100:
            issues.append('缺少具体数据支撑')
            suggestions.append('添加相关统计数据、百分比或具体数字')

        if word_count < self.ACCEPTABLE_LENGTH[0]:
            issues.append(f'答案过短（{word_count}词），AI 难以提取')
            suggestions.append(f'扩展到 {self.OPTIMAL_LENGTH[0]}-{self.OPTIMAL_LENGTH[1]} 词，提供更完整的答案')
        elif word_count > self.ACCEPTABLE_LENGTH[1]:
            issues.append(f'答案过长（{word_count}词），可能无法完整提取')
            suggestions.append(f'精简到 {self.OPTIMAL_LENGTH[0]}-{self.OPTIMAL_LENGTH[1]} 词，突出核心信息')

        if not first_sentence_complete:
            issues.append('首句不完整，难以作为独立答案')
            suggestions.append('确保首句是完整句子，可独立理解')

        if not has_list and word_count > 80:
            suggestions.append('考虑使用列表来组织信息，便于 AI 提取')

        return AnswerBlock(
            id=heading_id,
            heading=heading,
            content=content[:200] + '...' if len(content) > 200 else content,
            quality=quality,
            metrics=BlockQuality(
                word_count=word_count,
                has_definition=has_definition,
                has_statistics=has_statistics,
                first_sentence_complete=first_sentence_complete,
                readability_score=readability,
                has_list=has_list,
                has_source=has_source
            ),
            issues=issues,
            suggestions=suggestions
        )

    def _has_definition_pattern(self, content: str) -> bool:
        """检查是否包含定义模式"""
        for pattern in DEFINITION_PATTERNS:
            if re.search(pattern, content, re.IGNORECASE):
                return True
        return False

    def _has_statistics(self, content: str) -> bool:
        """检查是否包含统计数据"""
        return any(re.search(p, content) for p in STAT_PATTERNS)

    def _is_first_sentence_complete(self, content: str) -> bool:
        """检查首句是否完整"""
        # 找第一个句子结束符
        for sep in ['。', '.', '!', '?']:
            if sep in content:
                first_sentence = content.split(sep)[0]
                return len(first_sentence) > 30 and not first_sentence.endswith(',')

        # 没有句子结束符，检查长度
        return len(content) > 30

    def _calculate_readability(self, content: str) -> float:
        """
        简单的可读性评分

        基于：
        - 句子长度
        - 段落长度
        - 标点符号密度
        """
        score = 100

        # 句子长度检查
        sentences = re.split(r'[。.!?]', content)
        avg_sentence_len = sum(len(s.split()) for s in sentences) / len(sentences) if sentences else 0

        if avg_sentence_len > 30:
            score -= 20
        elif avg_sentence_len > 20:
            score -= 10

        # 段落长度检查
        paragraphs = content.split('\n')
        if paragraphs:
            max_para_len = max(len(p) for p in paragraphs)
            if max_para_len > 300:
                score -= 15
            elif max_para_len > 200:
                score -= 10

        # 标点符号密度
        punct_count = sum(1 for c in content if c in '，。、；：""''（）')
        punct_ratio = punct_count / len(content) if content else 0
        if punct_ratio < 0.02:
            score -= 10

        return max(0, score)

    def _has_list(self, content: str) -> bool:
        """检查是否包含列表"""
        # 检查常见列表模式
        list_patterns = [
            r'^\d+\.',                   # 1. 2. 3.
            r'^-\s+',                    # - item
            r'^[*]\s+',                  # * item
            r'^\d+、',                   # 1、2、3、
            r'^[一二三四五六七八九十]+、',  # 一、二、三、
        ]

        for pattern in list_patterns:
            if re.search(pattern, content, re.MULTILINE):
                return True

        return False

    def _has_source(self, content: str) -> bool:
        """检查是否有来源标注"""
        source_keywords = [
            'according to', 'source:', 'data from', '研究表明',
            '根据', '来源', '数据显示', '据', '数据显示'
        ]
        return any(kw in content.lower() for kw in source_keywords)

    def _calculate_block_score(
        self,
        has_definition: bool,
        has_statistics: bool,
        first_sentence_complete: bool,
        has_list: bool,
        has_source: bool,
        length_quality: str
    ) -> int:
        """计算单个块的质量分数"""
        score = 0

        if has_definition:
            score += 3
        if has_statistics:
            score += 2
        if first_sentence_complete:
            score += 2
        if has_list:
            score += 1
        if has_source:
            score += 1

        if length_quality == 'optimal':
            score += 3
        elif length_quality == 'acceptable':
            score += 1

        return score

    def _score_to_quality(self, score: int) -> str:
        """将分数转换为质量等级"""
        if score >= 8:
            return 'excellent'
        elif score >= 5:
            return 'good'
        elif score >= 3:
            return 'needs_improvement'
        else:
            return 'poor'

    def _calculate_statistics(
        self,
        blocks: List[AnswerBlock]
    ) -> Dict[str, int]:
        """计算统计信息"""
        return {
            'totalBlocks': len(blocks),
            'excellentBlocks': sum(1 for b in blocks if b.quality == 'excellent'),
            'goodBlocks': sum(1 for b in blocks if b.quality == 'good'),
            'needsImprovement': sum(1 for b in blocks if b.quality == 'needs_improvement'),
            'poorBlocks': sum(1 for b in blocks if b.quality == 'poor'),
            'totalWords': sum(b.metrics.word_count for b in blocks),
            'blocksWithDefinitions': sum(1 for b in blocks if b.metrics.has_definition),
            'blocksWithStatistics': sum(1 for b in blocks if b.metrics.has_statistics),
        }

    def _calculate_overall_score(self, blocks: List[AnswerBlock]) -> float:
        """计算整体评分"""
        if not blocks:
            return 0

        # 质量等级转分数
        quality_scores = {
            'excellent': 100,
            'good': 75,
            'needs_improvement': 50,
            'poor': 25
        }

        total_score = sum(quality_scores[b.quality] for b in blocks)
        return round(total_score / len(blocks), 1)

    def _generate_recommendations(
        self,
        blocks: List[AnswerBlock],
        heading_pairs: List[tuple],
        title: str
    ) -> List[AnswerBlockRecommendation]:
        """生成优化建议"""
        recommendations = []

        # 检测缺少 Answer Block 的标题
        covered_headings = {b.heading for b in blocks}
        all_headings = [h for h, _ in heading_pairs]

        # 检查标题是否以问题开头（这些应该有 Answer Block）
        for heading in all_headings:
            if heading not in covered_headings:
                # 检查是否是问题式标题
                is_question = any(
                    re.search(p, heading, re.IGNORECASE)
                    for p in QUESTION_PATTERNS
                )

                if is_question:
                    recommendations.append(AnswerBlockRecommendation(
                        type='add_block',
                        target_heading=heading,
                        priority='high',
                        effort='medium',
                        description=f'在 "{heading}" 后添加 Answer Block',
                        example={
                            'before': heading + '\n\n[内容缺少前置答案]',
                            'after': heading + '\n\n' + self._generate_example_block(heading)
                        }
                    ))

        # 需要改进的块
        for block in blocks:
            if block.quality == 'needs_improvement':
                recommendations.append(AnswerBlockRecommendation(
                    type='improve_block',
                    target_heading=block.heading,
                    priority='medium',
                    effort='low',
                    description=f'优化 "{block.heading}" 的答案块',
                    example=self._generate_improvement_example(block)
                ))
            elif block.quality == 'poor':
                recommendations.append(AnswerBlockRecommendation(
                    type='restructure',
                    target_heading=block.heading,
                    priority='high',
                    effort='high',
                    description=f'重构 "{block.heading}" 的答案块',
                    example=self._generate_improvement_example(block)
                ))

        # 标题优化建议
        for heading in all_headings:
            if not any(re.search(p, heading, re.IGNORECASE) for p in QUESTION_PATTERNS):
                # 建议改用问题式标题
                recommendations.append(AnswerBlockRecommendation(
                    type='restructure',
                    target_heading=heading,
                    priority='low',
                    effort='low',
                    description=f'考虑将 "{heading}" 改为问题式标题以提高 AI 匹配度'
                ))

        # 按优先级和难度排序
        priority_order = {'high': 0, 'medium': 1, 'low': 2}
        effort_order = {'low': 0, 'medium': 1, 'high': 2}
        recommendations.sort(
            key=lambda x: (
                priority_order[x.priority],
                effort_order[x.effort]
            )
        )

        return recommendations

    def _generate_example_block(self, heading: str) -> str:
        """生成示例 Answer Block"""
        # 提取关键词
        topic = heading.strip('# ').strip()

        # 生成定义式开头
        return f'什么是{topic}：{topic}是指通过一系列方法和技巧来实现某个目标的过程。'

    def _generate_improvement_example(
        self,
        block: AnswerBlock
    ) -> Optional[Dict[str, str]]:
        """生成改进示例"""
        if not block.suggestions:
            return None

        first_issue = block.suggestions[0]

        if '定义模式' in first_issue:
            return {
                'before': block.content[:100] + '...' if len(block.content) > 100 else block.content,
                'after': f'什么是{block.heading.strip("# ")}：{block.content[:50]}...'
            }

        if '过短' in first_issue:
            return {
                'before': f'({block.metrics.word_count}词) {block.content[:50]}...',
                'after': f'({self.OPTIMAL_LENGTH[0]}-{self.OPTIMAL_LENGTH[1]}词) 扩展后的内容...'
            }

        if '统计数据' in first_issue:
            return {
                'before': block.content[:80] + '...',
                'after': f'{block.content[:80]}，研究显示，相关数据达到XX水平。'
            }

        return None

    def optimize_block(
        self,
        heading: str,
        current_content: str,
        target_word_count: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        生成优化后的块内容

        Args:
            heading: 标题
            current_content: 当前内容
            target_word_count: 目标词数

        Returns:
            包含 original、optimized、changes 的字典
        """
        target = target_word_count or 50

        # 分析当前块
        analysis = self._analyze_single_block('temp', heading, current_content)

        changes = []

        # 检查是否需要添加定义
        if not analysis.metrics.has_definition:
            changes.append({
                'type': 'prefix',
                'description': '添加定义式开头',
                'content': f'什么是{heading.strip("# ").strip()}：'
            })

        # 检查是否需要添加数据
        if not analysis.metrics.has_statistics:
            changes.append({
                'type': 'add_statistics',
                'description': '添加统计数据',
                'content': '研究数据显示，相关指标达到XX水平。'
            })

        # 检查长度
        if analysis.metrics.word_count < self.OPTIMAL_LENGTH[0]:
            changes.append({
                'type': 'expand',
                'description': '扩展内容',
                'target_words': target - analysis.metrics.word_count
            })
        elif analysis.metrics.word_count > self.OPTIMAL_LENGTH[1]:
            changes.append({
                'type': 'condense',
                'description': '精简内容',
                'target_words': target
            })

        return {
            'original': current_content,
            'optimized': current_content,  # 实际优化需要 AI
            'changes': changes,
            'analysis': {
                'currentWords': analysis.metrics.word_count,
                'targetWords': target,
                'hasDefinition': analysis.metrics.has_definition,
                'hasStatistics': analysis.metrics.has_statistics,
                'quality': analysis.quality
            }
        }
