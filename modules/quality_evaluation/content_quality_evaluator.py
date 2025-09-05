#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
内容质量评估系统

实现多维度内容质量评估，包括：
- 可读性评估
- 原创性检测
- 相关性分析
- 参与度预测
- SEO优化评估
- 综合质量评分
- 内容排序和推荐
"""

import re
import math
import hashlib
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple, Set
from enum import Enum

class QualityDimension(Enum):
    """质量维度"""
    READABILITY = "readability"  # 可读性
    ORIGINALITY = "originality"  # 原创性
    RELEVANCE = "relevance"      # 相关性
    ENGAGEMENT = "engagement"    # 参与度
    SEO = "seo"                  # SEO优化
    STRUCTURE = "structure"      # 结构性
    SENTIMENT = "sentiment"      # 情感倾向
    COMPLETENESS = "completeness"  # 完整性

class ContentType(Enum):
    """内容类型"""
    ARTICLE = "article"          # 文章
    SOCIAL_POST = "social_post"  # 社交媒体帖子
    NEWS = "news"                # 新闻
    BLOG = "blog"                # 博客
    PRODUCT_DESC = "product_desc"  # 产品描述
    EMAIL = "email"              # 邮件
    CREATIVE = "creative"        # 创意内容

@dataclass
class QualityScore:
    """质量评分"""
    dimension: QualityDimension
    score: float  # 0-1之间
    details: Dict[str, Any] = field(default_factory=dict)
    suggestions: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'dimension': self.dimension.value,
            'score': self.score,
            'details': self.details,
            'suggestions': self.suggestions
        }

@dataclass
class ContentEvaluation:
    """内容评估结果"""
    content_id: str
    content_type: ContentType
    overall_score: float
    dimension_scores: Dict[QualityDimension, QualityScore]
    ranking_score: float
    evaluation_time: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def get_score(self, dimension: QualityDimension) -> float:
        """获取指定维度分数"""
        return self.dimension_scores.get(dimension, QualityScore(dimension, 0.0)).score
    
    def get_suggestions(self) -> List[str]:
        """获取所有改进建议"""
        suggestions = []
        for score in self.dimension_scores.values():
            suggestions.extend(score.suggestions)
        return suggestions
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'content_id': self.content_id,
            'content_type': self.content_type.value,
            'overall_score': self.overall_score,
            'ranking_score': self.ranking_score,
            'dimension_scores': {
                dim.value: score.to_dict() 
                for dim, score in self.dimension_scores.items()
            },
            'evaluation_time': self.evaluation_time.isoformat(),
            'metadata': self.metadata,
            'suggestions': self.get_suggestions()
        }

class BaseEvaluator(ABC):
    """评估器基类"""
    
    def __init__(self, weight: float = 1.0):
        self.weight = weight
    
    @abstractmethod
    def evaluate(self, content: str, title: str = "", 
                metadata: Dict[str, Any] = None) -> QualityScore:
        """评估内容"""
        pass
    
    def _clean_text(self, text: str) -> str:
        """清理文本"""
        if not text:
            return ""
        
        # 移除HTML标签
        text = re.sub(r'<[^>]+>', '', text)
        # 移除多余空白
        text = re.sub(r'\s+', ' ', text)
        # 移除特殊字符
        text = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', text)
        
        return text.strip()
    
    def _count_sentences(self, text: str) -> int:
        """统计句子数量"""
        # 中文句子分隔符
        sentences = re.split(r'[。！？；.!?;]', text)
        return len([s for s in sentences if s.strip()])
    
    def _count_words(self, text: str) -> int:
        """统计词数"""
        # 中文字符数 + 英文单词数
        chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', text))
        english_words = len(re.findall(r'\b[a-zA-Z]+\b', text))
        return chinese_chars + english_words
    
    def _extract_keywords(self, text: str) -> List[str]:
        """提取关键词"""
        # 简单的关键词提取
        keywords = re.findall(r'[\u4e00-\u9fff]{2,}', text)
        return list(set(keywords))[:20]

class ReadabilityEvaluator(BaseEvaluator):
    """可读性评估器"""
    
    def evaluate(self, content: str, title: str = "", 
                metadata: Dict[str, Any] = None) -> QualityScore:
        """评估可读性"""
        content = self._clean_text(content)
        
        if not content:
            return QualityScore(
                QualityDimension.READABILITY, 
                0.0, 
                suggestions=["内容为空，无法评估可读性"]
            )
        
        # 计算各项指标
        word_count = self._count_words(content)
        sentence_count = self._count_sentences(content)
        paragraph_count = len([p for p in content.split('\n') if p.strip()])
        
        # 平均句长
        avg_sentence_length = word_count / max(sentence_count, 1)
        
        # 段落长度
        avg_paragraph_length = sentence_count / max(paragraph_count, 1)
        
        # 复杂词汇比例（长词比例）
        long_words = len(re.findall(r'[\u4e00-\u9fff]{4,}', content))
        complex_word_ratio = long_words / max(word_count, 1)
        
        # 标点符号使用
        punctuation_count = len(re.findall(r'[，。！？；：、]', content))
        punctuation_ratio = punctuation_count / max(word_count, 1)
        
        # 计算可读性分数
        scores = []
        suggestions = []
        
        # 1. 句长评估 (理想范围: 10-25字)
        if 10 <= avg_sentence_length <= 25:
            sentence_score = 1.0
        elif avg_sentence_length < 10:
            sentence_score = 0.7
            suggestions.append("句子偏短，可以适当增加句子长度")
        else:
            sentence_score = max(0.3, 25 / avg_sentence_length)
            suggestions.append("句子过长，建议拆分为更短的句子")
        scores.append(sentence_score)
        
        # 2. 段落长度评估 (理想范围: 3-8句)
        if 3 <= avg_paragraph_length <= 8:
            paragraph_score = 1.0
        elif avg_paragraph_length < 3:
            paragraph_score = 0.8
            suggestions.append("段落偏短，可以适当增加段落内容")
        else:
            paragraph_score = max(0.4, 8 / avg_paragraph_length)
            suggestions.append("段落过长，建议分割为更短的段落")
        scores.append(paragraph_score)
        
        # 3. 复杂词汇评估 (理想比例: <0.3)
        if complex_word_ratio <= 0.3:
            complexity_score = 1.0
        else:
            complexity_score = max(0.3, 0.3 / complex_word_ratio)
            suggestions.append("复杂词汇较多，建议使用更简单的表达")
        scores.append(complexity_score)
        
        # 4. 标点符号评估 (理想比例: 0.1-0.3)
        if 0.1 <= punctuation_ratio <= 0.3:
            punctuation_score = 1.0
        elif punctuation_ratio < 0.1:
            punctuation_score = 0.6
            suggestions.append("标点符号使用较少，建议增加适当的标点")
        else:
            punctuation_score = 0.7
            suggestions.append("标点符号使用过多，建议适当减少")
        scores.append(punctuation_score)
        
        # 综合分数
        overall_score = sum(scores) / len(scores)
        
        details = {
            'word_count': word_count,
            'sentence_count': sentence_count,
            'paragraph_count': paragraph_count,
            'avg_sentence_length': round(avg_sentence_length, 2),
            'avg_paragraph_length': round(avg_paragraph_length, 2),
            'complex_word_ratio': round(complex_word_ratio, 3),
            'punctuation_ratio': round(punctuation_ratio, 3),
            'component_scores': {
                'sentence_length': sentence_score,
                'paragraph_length': paragraph_score,
                'complexity': complexity_score,
                'punctuation': punctuation_score
            }
        }
        
        return QualityScore(
            QualityDimension.READABILITY,
            overall_score,
            details,
            suggestions
        )

class OriginalityEvaluator(BaseEvaluator):
    """原创性评估器"""
    
    def __init__(self, weight: float = 1.0):
        super().__init__(weight)
        self.known_content_hashes: Set[str] = set()
        self.common_phrases: Set[str] = {
            "众所周知", "据了解", "有专家表示", "业内人士认为",
            "根据相关报道", "据悉", "值得注意的是", "需要指出的是"
        }
    
    def evaluate(self, content: str, title: str = "", 
                metadata: Dict[str, Any] = None) -> QualityScore:
        """评估原创性"""
        content = self._clean_text(content)
        
        if not content:
            return QualityScore(
                QualityDimension.ORIGINALITY,
                0.0,
                suggestions=["内容为空，无法评估原创性"]
            )
        
        # 计算内容哈希
        content_hash = hashlib.md5(content.encode('utf-8')).hexdigest()
        
        # 检查是否重复
        is_duplicate = content_hash in self.known_content_hashes
        
        # 计算常见短语比例
        common_phrase_count = sum(1 for phrase in self.common_phrases if phrase in content)
        common_phrase_ratio = common_phrase_count / max(len(content.split()), 1)
        
        # 计算重复句子比例
        sentences = [s.strip() for s in re.split(r'[。！？]', content) if s.strip()]
        unique_sentences = set(sentences)
        repetition_ratio = 1 - (len(unique_sentences) / max(len(sentences), 1))
        
        # 计算词汇多样性
        words = self._extract_keywords(content)
        unique_words = set(words)
        vocabulary_diversity = len(unique_words) / max(len(words), 1)
        
        # 计算原创性分数
        scores = []
        suggestions = []
        
        # 1. 重复检测
        if is_duplicate:
            duplicate_score = 0.0
            suggestions.append("检测到重复内容，建议重新创作")
        else:
            duplicate_score = 1.0
        scores.append(duplicate_score)
        
        # 2. 常见短语评估
        if common_phrase_ratio <= 0.1:
            phrase_score = 1.0
        elif common_phrase_ratio <= 0.2:
            phrase_score = 0.7
            suggestions.append("使用了较多常见短语，建议使用更独特的表达")
        else:
            phrase_score = 0.4
            suggestions.append("使用了过多常见短语，严重影响原创性")
        scores.append(phrase_score)
        
        # 3. 重复句子评估
        if repetition_ratio <= 0.1:
            repetition_score = 1.0
        elif repetition_ratio <= 0.2:
            repetition_score = 0.8
            suggestions.append("存在少量重复句子，建议增加表达多样性")
        else:
            repetition_score = 0.5
            suggestions.append("存在较多重复句子，建议重新组织语言")
        scores.append(repetition_score)
        
        # 4. 词汇多样性评估
        if vocabulary_diversity >= 0.7:
            diversity_score = 1.0
        elif vocabulary_diversity >= 0.5:
            diversity_score = 0.8
            suggestions.append("词汇多样性一般，建议使用更丰富的词汇")
        else:
            diversity_score = 0.6
            suggestions.append("词汇多样性较低，建议增加词汇使用的丰富性")
        scores.append(diversity_score)
        
        # 综合分数
        overall_score = sum(scores) / len(scores)
        
        # 添加到已知内容
        self.known_content_hashes.add(content_hash)
        
        details = {
            'content_hash': content_hash,
            'is_duplicate': is_duplicate,
            'common_phrase_ratio': round(common_phrase_ratio, 3),
            'repetition_ratio': round(repetition_ratio, 3),
            'vocabulary_diversity': round(vocabulary_diversity, 3),
            'unique_sentences': len(unique_sentences),
            'total_sentences': len(sentences),
            'component_scores': {
                'duplicate_check': duplicate_score,
                'phrase_originality': phrase_score,
                'repetition_check': repetition_score,
                'vocabulary_diversity': diversity_score
            }
        }
        
        return QualityScore(
            QualityDimension.ORIGINALITY,
            overall_score,
            details,
            suggestions
        )

class RelevanceEvaluator(BaseEvaluator):
    """相关性评估器"""
    
    def evaluate(self, content: str, title: str = "", 
                metadata: Dict[str, Any] = None) -> QualityScore:
        """评估相关性"""
        content = self._clean_text(content)
        title = self._clean_text(title)
        
        if not content:
            return QualityScore(
                QualityDimension.RELEVANCE,
                0.0,
                suggestions=["内容为空，无法评估相关性"]
            )
        
        # 获取目标关键词
        target_keywords = metadata.get('keywords', []) if metadata else []
        target_topic = metadata.get('topic', '') if metadata else ''
        
        if not target_keywords and not target_topic:
            # 如果没有目标关键词，使用标题作为参考
            if title:
                target_keywords = self._extract_keywords(title)
            else:
                return QualityScore(
                    QualityDimension.RELEVANCE,
                    0.5,
                    suggestions=["缺少目标关键词或主题，无法准确评估相关性"]
                )
        
        # 提取内容关键词
        content_keywords = self._extract_keywords(content)
        title_keywords = self._extract_keywords(title) if title else []
        
        # 计算关键词匹配度
        if target_keywords:
            keyword_matches = len(set(target_keywords) & set(content_keywords))
            keyword_coverage = keyword_matches / len(target_keywords)
        else:
            keyword_coverage = 0.5
        
        # 计算标题与内容的一致性
        if title_keywords and content_keywords:
            title_content_overlap = len(set(title_keywords) & set(content_keywords))
            title_consistency = title_content_overlap / max(len(title_keywords), 1)
        else:
            title_consistency = 0.5
        
        # 计算主题相关性
        if target_topic:
            topic_mentions = content.lower().count(target_topic.lower())
            topic_density = topic_mentions / max(len(content.split()), 1)
        else:
            topic_density = 0.5
        
        # 计算语义相关性（简化版）
        semantic_score = self._calculate_semantic_relevance(content, target_keywords + [target_topic])
        
        # 计算相关性分数
        scores = []
        suggestions = []
        
        # 1. 关键词覆盖度
        if keyword_coverage >= 0.8:
            coverage_score = 1.0
        elif keyword_coverage >= 0.5:
            coverage_score = 0.8
            suggestions.append("关键词覆盖度一般，建议增加更多相关关键词")
        else:
            coverage_score = 0.5
            suggestions.append("关键词覆盖度较低，建议增强内容与目标关键词的相关性")
        scores.append(coverage_score)
        
        # 2. 标题一致性
        if title_consistency >= 0.7:
            consistency_score = 1.0
        elif title_consistency >= 0.4:
            consistency_score = 0.7
            suggestions.append("标题与内容一致性一般，建议增强关联性")
        else:
            consistency_score = 0.4
            suggestions.append("标题与内容一致性较低，建议调整标题或内容")
        scores.append(consistency_score)
        
        # 3. 主题密度
        if 0.01 <= topic_density <= 0.05:
            density_score = 1.0
        elif topic_density < 0.01:
            density_score = 0.6
            suggestions.append("主题提及较少，建议增加主题相关内容")
        else:
            density_score = 0.7
            suggestions.append("主题提及过多，建议适当减少重复")
        scores.append(density_score)
        
        # 4. 语义相关性
        scores.append(semantic_score)
        if semantic_score < 0.6:
            suggestions.append("语义相关性较低，建议增强内容的主题聚焦度")
        
        # 综合分数
        overall_score = sum(scores) / len(scores)
        
        details = {
            'target_keywords': target_keywords,
            'content_keywords': content_keywords[:10],  # 只显示前10个
            'keyword_coverage': round(keyword_coverage, 3),
            'title_consistency': round(title_consistency, 3),
            'topic_density': round(topic_density, 4),
            'semantic_score': round(semantic_score, 3),
            'component_scores': {
                'keyword_coverage': coverage_score,
                'title_consistency': consistency_score,
                'topic_density': density_score,
                'semantic_relevance': semantic_score
            }
        }
        
        return QualityScore(
            QualityDimension.RELEVANCE,
            overall_score,
            details,
            suggestions
        )
    
    def _calculate_semantic_relevance(self, content: str, target_terms: List[str]) -> float:
        """计算语义相关性（简化版）"""
        if not target_terms:
            return 0.5
        
        content_lower = content.lower()
        relevance_score = 0.0
        
        for term in target_terms:
            if not term:
                continue
            
            term_lower = term.lower()
            
            # 直接匹配
            if term_lower in content_lower:
                relevance_score += 0.3
            
            # 部分匹配
            for word in term_lower.split():
                if word in content_lower:
                    relevance_score += 0.1
        
        return min(relevance_score / len(target_terms), 1.0)

class EngagementEvaluator(BaseEvaluator):
    """参与度评估器"""
    
    def evaluate(self, content: str, title: str = "", 
                metadata: Dict[str, Any] = None) -> QualityScore:
        """评估参与度潜力"""
        content = self._clean_text(content)
        title = self._clean_text(title)
        
        if not content:
            return QualityScore(
                QualityDimension.ENGAGEMENT,
                0.0,
                suggestions=["内容为空，无法评估参与度"]
            )
        
        # 情感词汇分析
        emotional_words = self._count_emotional_words(content + " " + title)
        
        # 问句分析
        question_count = len(re.findall(r'[？?]', content + " " + title))
        
        # 行动号召分析
        cta_words = ['点赞', '分享', '评论', '关注', '订阅', '转发', '收藏', '参与']
        cta_count = sum(1 for word in cta_words if word in content)
        
        # 数字和统计数据
        number_count = len(re.findall(r'\d+', content))
        
        # 标题吸引力
        title_appeal = self._evaluate_title_appeal(title) if title else 0.5
        
        # 内容长度适宜性
        content_length = len(content)
        length_score = self._evaluate_content_length(content_length, metadata)
        
        # 计算参与度分数
        scores = []
        suggestions = []
        
        # 1. 情感吸引力
        if emotional_words >= 5:
            emotion_score = 1.0
        elif emotional_words >= 2:
            emotion_score = 0.7
            suggestions.append("可以增加更多情感词汇来提升吸引力")
        else:
            emotion_score = 0.4
            suggestions.append("缺少情感词汇，建议增加能引起共鸣的表达")
        scores.append(emotion_score)
        
        # 2. 互动性
        if question_count >= 2:
            interaction_score = 1.0
        elif question_count >= 1:
            interaction_score = 0.8
            suggestions.append("可以增加更多问句来促进互动")
        else:
            interaction_score = 0.5
            suggestions.append("建议增加问句来引导读者思考和互动")
        scores.append(interaction_score)
        
        # 3. 行动号召
        if cta_count >= 2:
            cta_score = 1.0
        elif cta_count >= 1:
            cta_score = 0.8
            suggestions.append("可以增加更多行动号召来提升参与度")
        else:
            cta_score = 0.6
            suggestions.append("建议添加明确的行动号召")
        scores.append(cta_score)
        
        # 4. 数据支撑
        if number_count >= 3:
            data_score = 1.0
        elif number_count >= 1:
            data_score = 0.8
            suggestions.append("可以增加更多具体数据来增强说服力")
        else:
            data_score = 0.6
            suggestions.append("建议添加具体数据和统计信息")
        scores.append(data_score)
        
        # 5. 标题吸引力
        scores.append(title_appeal)
        if title_appeal < 0.7:
            suggestions.append("标题吸引力有待提升，建议使用更有吸引力的表达")
        
        # 6. 内容长度
        scores.append(length_score)
        
        # 综合分数
        overall_score = sum(scores) / len(scores)
        
        details = {
            'emotional_words_count': emotional_words,
            'question_count': question_count,
            'cta_count': cta_count,
            'number_count': number_count,
            'title_appeal': round(title_appeal, 3),
            'content_length': content_length,
            'length_score': round(length_score, 3),
            'component_scores': {
                'emotional_appeal': emotion_score,
                'interactivity': interaction_score,
                'call_to_action': cta_score,
                'data_support': data_score,
                'title_appeal': title_appeal,
                'content_length': length_score
            }
        }
        
        return QualityScore(
            QualityDimension.ENGAGEMENT,
            overall_score,
            details,
            suggestions
        )
    
    def _count_emotional_words(self, text: str) -> int:
        """统计情感词汇"""
        emotional_words = [
            '惊人', '震撼', '令人', '感动', '激动', '兴奋', '担心', '焦虑',
            '愤怒', '开心', '快乐', '悲伤', '恐惧', '希望', '梦想', '成功',
            '失败', '胜利', '挫折', '机会', '挑战', '突破', '创新', '革命'
        ]
        
        return sum(1 for word in emotional_words if word in text)
    
    def _evaluate_title_appeal(self, title: str) -> float:
        """评估标题吸引力"""
        if not title:
            return 0.0
        
        score = 0.5  # 基础分
        
        # 长度适宜性 (10-30字符)
        if 10 <= len(title) <= 30:
            score += 0.2
        
        # 包含数字
        if re.search(r'\d+', title):
            score += 0.1
        
        # 包含问号
        if '？' in title or '?' in title:
            score += 0.1
        
        # 包含感叹号
        if '！' in title or '!' in title:
            score += 0.1
        
        # 包含吸引词汇
        appeal_words = ['秘密', '揭秘', '独家', '首次', '最新', '重磅', '深度']
        if any(word in title for word in appeal_words):
            score += 0.1
        
        return min(score, 1.0)
    
    def _evaluate_content_length(self, length: int, metadata: Dict[str, Any] = None) -> float:
        """评估内容长度适宜性"""
        content_type = ContentType.ARTICLE
        if metadata and 'content_type' in metadata:
            content_type = ContentType(metadata['content_type'])
        
        # 不同内容类型的理想长度范围
        ideal_ranges = {
            ContentType.ARTICLE: (800, 2000),
            ContentType.SOCIAL_POST: (50, 300),
            ContentType.NEWS: (300, 800),
            ContentType.BLOG: (500, 1500),
            ContentType.PRODUCT_DESC: (100, 500),
            ContentType.EMAIL: (200, 600),
            ContentType.CREATIVE: (200, 1000)
        }
        
        min_length, max_length = ideal_ranges.get(content_type, (200, 1000))
        
        if min_length <= length <= max_length:
            return 1.0
        elif length < min_length:
            return max(0.3, length / min_length)
        else:
            return max(0.5, max_length / length)

class SEOEvaluator(BaseEvaluator):
    """SEO评估器"""
    
    def evaluate(self, content: str, title: str = "", 
                metadata: Dict[str, Any] = None) -> QualityScore:
        """评估SEO优化程度"""
        content = self._clean_text(content)
        title = self._clean_text(title)
        
        if not content:
            return QualityScore(
                QualityDimension.SEO,
                0.0,
                suggestions=["内容为空，无法评估SEO"]
            )
        
        # 获取目标关键词
        target_keywords = metadata.get('keywords', []) if metadata else []
        
        # 标题SEO分析
        title_seo_score = self._evaluate_title_seo(title, target_keywords)
        
        # 关键词密度分析
        keyword_density_score = self._evaluate_keyword_density(content, target_keywords)
        
        # 内容结构分析
        structure_score = self._evaluate_content_structure(content)
        
        # 内部链接分析
        link_score = self._evaluate_links(content)
        
        # 元数据分析
        meta_score = self._evaluate_metadata(metadata)
        
        # 计算SEO分数
        scores = [title_seo_score, keyword_density_score, structure_score, link_score, meta_score]
        suggestions = []
        
        # 生成建议
        if title_seo_score < 0.7:
            suggestions.append("标题SEO优化不足，建议在标题中包含主要关键词")
        
        if keyword_density_score < 0.6:
            suggestions.append("关键词密度偏低，建议适当增加关键词使用")
        elif keyword_density_score > 0.9:
            suggestions.append("关键词密度过高，可能被视为关键词堆砌")
        
        if structure_score < 0.7:
            suggestions.append("内容结构有待改善，建议使用更清晰的段落和层次")
        
        if link_score < 0.5:
            suggestions.append("缺少内部链接，建议添加相关链接")
        
        if meta_score < 0.6:
            suggestions.append("元数据信息不完整，建议补充描述和标签")
        
        # 综合分数
        overall_score = sum(scores) / len(scores)
        
        details = {
            'title_seo_score': round(title_seo_score, 3),
            'keyword_density_score': round(keyword_density_score, 3),
            'structure_score': round(structure_score, 3),
            'link_score': round(link_score, 3),
            'meta_score': round(meta_score, 3),
            'target_keywords': target_keywords,
            'content_length': len(content),
            'title_length': len(title)
        }
        
        return QualityScore(
            QualityDimension.SEO,
            overall_score,
            details,
            suggestions
        )
    
    def _evaluate_title_seo(self, title: str, keywords: List[str]) -> float:
        """评估标题SEO"""
        if not title:
            return 0.0
        
        score = 0.0
        
        # 长度检查 (10-60字符)
        if 10 <= len(title) <= 60:
            score += 0.3
        elif len(title) < 10:
            score += 0.1
        else:
            score += 0.2
        
        # 关键词包含
        if keywords:
            keyword_in_title = sum(1 for kw in keywords if kw.lower() in title.lower())
            score += min(0.4, keyword_in_title / len(keywords) * 0.4)
        else:
            score += 0.2
        
        # 位置优化（关键词在前面）
        if keywords and any(title.lower().startswith(kw.lower()) for kw in keywords):
            score += 0.2
        
        # 可读性
        if not re.search(r'[^\w\s\u4e00-\u9fff]', title):  # 没有特殊字符
            score += 0.1
        
        return min(score, 1.0)
    
    def _evaluate_keyword_density(self, content: str, keywords: List[str]) -> float:
        """评估关键词密度"""
        if not keywords:
            return 0.5
        
        word_count = self._count_words(content)
        if word_count == 0:
            return 0.0
        
        total_density = 0.0
        for keyword in keywords:
            keyword_count = content.lower().count(keyword.lower())
            density = keyword_count / word_count
            
            # 理想密度 1-3%
            if 0.01 <= density <= 0.03:
                keyword_score = 1.0
            elif density < 0.01:
                keyword_score = density / 0.01
            else:
                keyword_score = max(0.3, 0.03 / density)
            
            total_density += keyword_score
        
        return min(total_density / len(keywords), 1.0)
    
    def _evaluate_content_structure(self, content: str) -> float:
        """评估内容结构"""
        score = 0.0
        
        # 段落数量
        paragraphs = [p.strip() for p in content.split('\n') if p.strip()]
        if 3 <= len(paragraphs) <= 10:
            score += 0.3
        elif len(paragraphs) > 0:
            score += 0.2
        
        # 列表使用
        if re.search(r'[\d+\.]\s|[•·]\s', content):
            score += 0.2
        
        # 标题层次（简化检测）
        if re.search(r'^.{1,50}$', content, re.MULTILINE):
            score += 0.2
        
        # 内容分布均匀性
        if paragraphs:
            avg_length = sum(len(p) for p in paragraphs) / len(paragraphs)
            if 50 <= avg_length <= 200:
                score += 0.3
            else:
                score += 0.1
        
        return min(score, 1.0)
    
    def _evaluate_links(self, content: str) -> float:
        """评估链接使用"""
        # 检测URL模式
        urls = re.findall(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\(\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', content)
        
        word_count = self._count_words(content)
        if word_count == 0:
            return 0.5
        
        link_ratio = len(urls) / (word_count / 100)  # 每100字的链接数
        
        # 理想比例：每100字0.5-2个链接
        if 0.5 <= link_ratio <= 2.0:
            return 1.0
        elif link_ratio < 0.5:
            return max(0.3, link_ratio / 0.5)
        else:
            return max(0.3, 2.0 / link_ratio)
    
    def _evaluate_metadata(self, metadata: Dict[str, Any] = None) -> float:
        """评估元数据"""
        if not metadata:
            return 0.3
        
        score = 0.0
        
        # 描述
        if metadata.get('description'):
            desc = metadata['description']
            if 120 <= len(desc) <= 160:
                score += 0.3
            elif len(desc) > 0:
                score += 0.2
        
        # 标签
        if metadata.get('tags'):
            tags = metadata['tags']
            if 3 <= len(tags) <= 10:
                score += 0.3
            elif len(tags) > 0:
                score += 0.2
        
        # 分类
        if metadata.get('category'):
            score += 0.2
        
        # 发布时间
        if metadata.get('publish_time'):
            score += 0.1
        
        # 作者信息
        if metadata.get('author'):
            score += 0.1
        
        return min(score, 1.0)

class ContentQualityEvaluator:
    """内容质量评估器主类"""
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        
        # 初始化各维度评估器
        self.evaluators = {
            QualityDimension.READABILITY: ReadabilityEvaluator(),
            QualityDimension.ORIGINALITY: OriginalityEvaluator(),
            QualityDimension.RELEVANCE: RelevanceEvaluator(),
            QualityDimension.ENGAGEMENT: EngagementEvaluator(),
            QualityDimension.SEO: SEOEvaluator()
        }
        
        # 维度权重配置
        self.dimension_weights = self.config.get('dimension_weights', {
            QualityDimension.READABILITY: 0.2,
            QualityDimension.ORIGINALITY: 0.25,
            QualityDimension.RELEVANCE: 0.25,
            QualityDimension.ENGAGEMENT: 0.2,
            QualityDimension.SEO: 0.1
        })
        
        # 评估历史
        self.evaluation_history: List[ContentEvaluation] = []
    
    def evaluate_content(self, content_id: str, content: str, title: str = "",
                        content_type: ContentType = ContentType.ARTICLE,
                        metadata: Dict[str, Any] = None) -> ContentEvaluation:
        """评估内容质量"""
        
        # 执行各维度评估
        dimension_scores = {}
        
        for dimension, evaluator in self.evaluators.items():
            try:
                score = evaluator.evaluate(content, title, metadata)
                dimension_scores[dimension] = score
            except Exception as e:
                print(f"评估维度 {dimension.value} 时出错: {e}")
                dimension_scores[dimension] = QualityScore(dimension, 0.0, suggestions=[f"评估失败: {e}"])
        
        # 计算综合分数
        overall_score = self._calculate_overall_score(dimension_scores)
        
        # 计算排序分数
        ranking_score = self._calculate_ranking_score(dimension_scores, metadata)
        
        # 创建评估结果
        evaluation = ContentEvaluation(
            content_id=content_id,
            content_type=content_type,
            overall_score=overall_score,
            dimension_scores=dimension_scores,
            ranking_score=ranking_score,
            metadata=metadata or {}
        )
        
        # 保存到历史
        self.evaluation_history.append(evaluation)
        
        return evaluation
    
    def _calculate_overall_score(self, dimension_scores: Dict[QualityDimension, QualityScore]) -> float:
        """计算综合分数"""
        weighted_sum = 0.0
        total_weight = 0.0
        
        for dimension, score in dimension_scores.items():
            weight = self.dimension_weights.get(dimension, 0.2)
            weighted_sum += score.score * weight
            total_weight += weight
        
        return weighted_sum / total_weight if total_weight > 0 else 0.0
    
    def _calculate_ranking_score(self, dimension_scores: Dict[QualityDimension, QualityScore],
                                metadata: Dict[str, Any] = None) -> float:
        """计算排序分数（用于内容排序）"""
        base_score = self._calculate_overall_score(dimension_scores)
        
        # 时效性加权
        time_weight = 1.0
        if metadata and 'publish_time' in metadata:
            publish_time = metadata['publish_time']
            if isinstance(publish_time, str):
                try:
                    publish_time = datetime.fromisoformat(publish_time)
                except:
                    publish_time = datetime.now()
            
            # 计算时间衰减（24小时内权重最高）
            hours_ago = (datetime.now() - publish_time).total_seconds() / 3600
            time_weight = max(0.5, math.exp(-hours_ago / 24))
        
        # 参与度加权
        engagement_weight = 1.0
        if metadata and 'metrics' in metadata:
            metrics = metadata['metrics']
            total_engagement = sum(metrics.values()) if metrics else 0
            # 对数缩放
            engagement_weight = 1.0 + math.log10(max(1, total_engagement)) * 0.1
        
        return base_score * time_weight * engagement_weight
    
    def rank_content(self, evaluations: List[ContentEvaluation], 
                    sort_by: str = 'ranking_score') -> List[ContentEvaluation]:
        """对内容进行排序"""
        if sort_by == 'ranking_score':
            return sorted(evaluations, key=lambda x: x.ranking_score, reverse=True)
        elif sort_by == 'overall_score':
            return sorted(evaluations, key=lambda x: x.overall_score, reverse=True)
        elif sort_by in [dim.value for dim in QualityDimension]:
            dimension = QualityDimension(sort_by)
            return sorted(evaluations, key=lambda x: x.get_score(dimension), reverse=True)
        else:
            return evaluations
    
    def get_quality_report(self, evaluations: List[ContentEvaluation] = None) -> Dict[str, Any]:
        """生成质量报告"""
        if evaluations is None:
            evaluations = self.evaluation_history
        
        if not evaluations:
            return {'message': '没有评估数据'}
        
        # 统计信息
        total_count = len(evaluations)
        avg_overall_score = sum(e.overall_score for e in evaluations) / total_count
        
        # 各维度平均分
        dimension_averages = {}
        for dimension in QualityDimension:
            scores = [e.get_score(dimension) for e in evaluations]
            dimension_averages[dimension.value] = sum(scores) / len(scores) if scores else 0.0
        
        # 质量分布
        quality_distribution = {
            'excellent': len([e for e in evaluations if e.overall_score >= 0.8]),
            'good': len([e for e in evaluations if 0.6 <= e.overall_score < 0.8]),
            'average': len([e for e in evaluations if 0.4 <= e.overall_score < 0.6]),
            'poor': len([e for e in evaluations if e.overall_score < 0.4])
        }
        
        # 内容类型分布
        type_distribution = {}
        for evaluation in evaluations:
            content_type = evaluation.content_type.value
            type_distribution[content_type] = type_distribution.get(content_type, 0) + 1
        
        # 最佳和最差内容
        best_content = max(evaluations, key=lambda x: x.overall_score)
        worst_content = min(evaluations, key=lambda x: x.overall_score)
        
        return {
            'summary': {
                'total_evaluations': total_count,
                'average_overall_score': round(avg_overall_score, 3),
                'dimension_averages': {k: round(v, 3) for k, v in dimension_averages.items()}
            },
            'quality_distribution': quality_distribution,
            'content_type_distribution': type_distribution,
            'best_content': {
                'id': best_content.content_id,
                'score': round(best_content.overall_score, 3),
                'type': best_content.content_type.value
            },
            'worst_content': {
                'id': worst_content.content_id,
                'score': round(worst_content.overall_score, 3),
                'type': worst_content.content_type.value
            },
            'improvement_suggestions': self._generate_improvement_suggestions(evaluations)
        }
    
    def _generate_improvement_suggestions(self, evaluations: List[ContentEvaluation]) -> List[str]:
        """生成改进建议"""
        suggestions = []
        
        # 分析各维度平均分，找出薄弱环节
        dimension_scores = {}
        for dimension in QualityDimension:
            scores = [e.get_score(dimension) for e in evaluations]
            dimension_scores[dimension] = sum(scores) / len(scores) if scores else 0.0
        
        # 找出最低的维度
        lowest_dimension = min(dimension_scores.items(), key=lambda x: x[1])
        
        if lowest_dimension[1] < 0.6:
            if lowest_dimension[0] == QualityDimension.READABILITY:
                suggestions.append("整体可读性有待提升，建议优化句子长度和段落结构")
            elif lowest_dimension[0] == QualityDimension.ORIGINALITY:
                suggestions.append("原创性不足，建议减少常见表达，增加独特观点")
            elif lowest_dimension[0] == QualityDimension.RELEVANCE:
                suggestions.append("内容相关性较低，建议加强主题聚焦和关键词使用")
            elif lowest_dimension[0] == QualityDimension.ENGAGEMENT:
                suggestions.append("参与度潜力不足，建议增加互动元素和情感表达")
            elif lowest_dimension[0] == QualityDimension.SEO:
                suggestions.append("SEO优化不足，建议改善标题和关键词策略")
        
        # 分析质量分布
        poor_content_ratio = len([e for e in evaluations if e.overall_score < 0.4]) / len(evaluations)
        if poor_content_ratio > 0.3:
            suggestions.append("低质量内容比例较高，建议加强内容审核和优化流程")
        
        return suggestions
    
    def clear_history(self, older_than_days: Optional[int] = None):
        """清理评估历史"""
        if older_than_days:
            cutoff_time = datetime.now() - timedelta(days=older_than_days)
            self.evaluation_history = [
                e for e in self.evaluation_history
                if e.evaluation_time > cutoff_time
            ]
        else:
            self.evaluation_history.clear()
        
        print(f"评估历史清理完成，当前记录数: {len(self.evaluation_history)}")

# 工厂函数
def create_quality_evaluator(config: Dict[str, Any] = None) -> ContentQualityEvaluator:
    """创建质量评估器"""
    return ContentQualityEvaluator(config)

# 测试函数
def test_content_quality_evaluator():
    """测试内容质量评估器"""
    print("=== 内容质量评估器测试 ===")
    
    # 创建评估器
    evaluator = create_quality_evaluator()
    
    # 测试内容
    test_contents = [
        {
            'id': 'test_1',
            'title': '人工智能技术的最新发展趋势分析',
            'content': '''人工智能技术正在快速发展，深度学习、机器学习等技术不断突破。
            
            根据最新研究数据显示，AI市场规模预计将在2025年达到1900亿美元。这一增长主要得益于以下几个方面：
            
            1. 算法优化：新的神经网络架构不断涌现
            2. 计算能力提升：GPU和专用芯片性能大幅改善
            3. 数据质量改善：高质量训练数据集不断丰富
            
            你认为AI技术的下一个突破点会在哪里？欢迎在评论区分享你的观点！
            
            想了解更多AI资讯，请关注我们的账号。''',
            'type': ContentType.ARTICLE,
            'metadata': {
                'keywords': ['人工智能', 'AI', '深度学习', '机器学习'],
                'topic': '人工智能发展',
                'description': '分析人工智能技术的最新发展趋势和市场前景',
                'tags': ['AI', '技术', '趋势', '分析'],
                'category': '科技'
            }
        },
        {
            'id': 'test_2',
            'title': '今天天气不错',
            'content': '今天天气很好，阳光明媚。',
            'type': ContentType.SOCIAL_POST,
            'metadata': {
                'keywords': ['天气'],
                'topic': '日常生活'
            }
        }
    ]
    
    # 执行评估
    evaluations = []
    for content_data in test_contents:
        evaluation = evaluator.evaluate_content(
            content_id=content_data['id'],
            content=content_data['content'],
            title=content_data['title'],
            content_type=content_data['type'],
            metadata=content_data['metadata']
        )
        evaluations.append(evaluation)
        
        print(f"\n=== 内容评估结果: {content_data['id']} ===")
        print(f"标题: {content_data['title']}")
        print(f"综合分数: {evaluation.overall_score:.3f}")
        print(f"排序分数: {evaluation.ranking_score:.3f}")
        
        print("\n各维度分数:")
        for dimension, score in evaluation.dimension_scores.items():
            print(f"  {dimension.value}: {score.score:.3f}")
        
        suggestions = evaluation.get_suggestions()
        if suggestions:
            print("\n改进建议:")
            for i, suggestion in enumerate(suggestions[:3], 1):
                print(f"  {i}. {suggestion}")
    
    # 内容排序
    ranked_evaluations = evaluator.rank_content(evaluations)
    print("\n=== 内容排序结果 ===")
    for i, evaluation in enumerate(ranked_evaluations, 1):
        print(f"{i}. {evaluation.content_id} (分数: {evaluation.ranking_score:.3f})")
    
    # 生成质量报告
    report = evaluator.get_quality_report()
    print("\n=== 质量报告 ===")
    print(f"总评估数: {report['summary']['total_evaluations']}")
    print(f"平均分数: {report['summary']['average_overall_score']}")
    
    print("\n各维度平均分:")
    for dimension, score in report['summary']['dimension_averages'].items():
        print(f"  {dimension}: {score}")
    
    print("\n质量分布:")
    for level, count in report['quality_distribution'].items():
        print(f"  {level}: {count}")
    
    if report['improvement_suggestions']:
        print("\n改进建议:")
        for suggestion in report['improvement_suggestions']:
            print(f"  • {suggestion}")

if __name__ == "__main__":
    test_content_quality_evaluator()