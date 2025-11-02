#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
内容分析服务

提供内容统计、质量评分、SEO评分等功能
"""

import re
import jieba
from typing import Dict, List, Optional
from datetime import datetime


class ContentAnalyzer:
    """内容分析器"""
    
    def __init__(self):
        self.chinese_pattern = re.compile(r'[\u4e00-\u9fff]')
        self.english_pattern = re.compile(r'[a-zA-Z]+')
        self.punctuation_pattern = re.compile(r'[。！？；，、：""''（）【】《》]')
        
    def count_words(self, content: str) -> Dict[str, int]:
        """计算内容字数统计"""
        if not content or not content.strip():
            return {
                'total_chars': 0,
                'chinese_chars': 0,
                'english_words': 0,
                'total_words': 0,
                'sentences': 0,
                'paragraphs': 0
            }
        
        # 中文字符统计
        chinese_chars = len(self.chinese_pattern.findall(content))
        
        # 英文单词统计
        english_words = len(self.english_pattern.findall(content))
        
        # 总字符数（不包括空格和换行）
        total_chars = len(content.replace(' ', '').replace('\n', '').replace('\r', ''))
        
        # 总词数（中文字符 + 英文单词）
        total_words = chinese_chars + english_words
        
        # 句子数统计
        sentences = len([s for s in re.split(r'[。！？]', content) if s.strip()])
        
        # 段落数统计
        paragraphs = len([p for p in content.split('\n') if p.strip()])
        
        return {
            'total_chars': total_chars,
            'chinese_chars': chinese_chars,
            'english_words': english_words,
            'total_words': total_words,
            'sentences': sentences,
            'paragraphs': paragraphs
        }


class QualityScorer:
    """质量评分器"""
    
    def __init__(self):
        self.content_analyzer = ContentAnalyzer()
        
    def calculate_quality_score(self, content: str, title: str = "") -> Dict:
        """计算内容质量评分"""
        if not content or not content.strip():
            return {
                'overall_score': 0,
                'readability': 0,
                'structure': 0,
                'completeness': 0,
                'details': {
                    'avg_sentence_length': 0,
                    'paragraph_count': 0,
                    'has_title': False,
                    'content_length': 0
                }
            }
        
        word_stats = self.content_analyzer.count_words(content)
        
        # 可读性评分 (基于句子长度和段落结构)
        readability_score = self._calculate_readability(content, word_stats)
        
        # 结构评分 (基于段落分布和标题)
        structure_score = self._calculate_structure(content, title, word_stats)
        
        # 完整性评分 (基于内容长度和信息密度)
        completeness_score = self._calculate_completeness(content, word_stats)
        
        # 综合评分
        overall_score = (readability_score * 0.4 + 
                        structure_score * 0.3 + 
                        completeness_score * 0.3)
        
        return {
            'overall_score': round(overall_score, 1),
            'readability': round(readability_score, 1),
            'structure': round(structure_score, 1),
            'completeness': round(completeness_score, 1),
            'details': {
                'avg_sentence_length': round(word_stats['total_words'] / max(word_stats['sentences'], 1), 1),
                'paragraph_count': word_stats['paragraphs'],
                'has_title': bool(title and title.strip()),
                'content_length': word_stats['total_words']
            }
        }
    
    def _calculate_readability(self, content: str, word_stats: Dict) -> float:
        """计算可读性评分"""
        if word_stats['sentences'] == 0:
            return 0
            
        # 平均句子长度 (理想范围: 15-25字)
        avg_sentence_length = word_stats['total_words'] / word_stats['sentences']
        
        if 15 <= avg_sentence_length <= 25:
            length_score = 100
        elif 10 <= avg_sentence_length < 15 or 25 < avg_sentence_length <= 35:
            length_score = 80
        elif 5 <= avg_sentence_length < 10 or 35 < avg_sentence_length <= 50:
            length_score = 60
        else:
            length_score = 40
            
        # 段落分布评分
        if word_stats['paragraphs'] > 1:
            avg_paragraph_length = word_stats['total_words'] / word_stats['paragraphs']
            if 50 <= avg_paragraph_length <= 150:
                paragraph_score = 100
            elif 30 <= avg_paragraph_length < 50 or 150 < avg_paragraph_length <= 200:
                paragraph_score = 80
            else:
                paragraph_score = 60
        else:
            paragraph_score = 50
            
        return (length_score * 0.6 + paragraph_score * 0.4)
    
    def _calculate_structure(self, content: str, title: str, word_stats: Dict) -> float:
        """计算结构评分"""
        score = 0
        
        # 标题评分 (20分)
        if title and title.strip():
            title_length = len(title.strip())
            if 5 <= title_length <= 30:
                score += 20
            elif 3 <= title_length < 5 or 30 < title_length <= 50:
                score += 15
            else:
                score += 10
        
        # 段落结构评分 (40分)
        if word_stats['paragraphs'] >= 3:
            score += 40
        elif word_stats['paragraphs'] == 2:
            score += 30
        elif word_stats['paragraphs'] == 1:
            score += 20
        
        # 内容组织评分 (40分)
        # 检查是否有逻辑连接词
        logical_words = ['因此', '所以', '但是', '然而', '首先', '其次', '最后', '总之', '另外', '此外']
        logical_count = sum(1 for word in logical_words if word in content)
        
        if logical_count >= 3:
            score += 40
        elif logical_count >= 2:
            score += 30
        elif logical_count >= 1:
            score += 20
        else:
            score += 10
            
        return min(score, 100)
    
    def _calculate_completeness(self, content: str, word_stats: Dict) -> float:
        """计算完整性评分"""
        # 基于内容长度评分
        word_count = word_stats['total_words']
        
        if word_count >= 300:
            length_score = 100
        elif word_count >= 200:
            length_score = 80
        elif word_count >= 100:
            length_score = 60
        elif word_count >= 50:
            length_score = 40
        else:
            length_score = 20
            
        # 信息密度评分 (基于句子数和词汇多样性)
        if word_stats['sentences'] > 0:
            density_score = min(100, (word_stats['sentences'] / max(word_stats['paragraphs'], 1)) * 20)
        else:
            density_score = 0
            
        return (length_score * 0.7 + density_score * 0.3)


class SEOScorer:
    """SEO评分器"""
    
    def __init__(self):
        self.content_analyzer = ContentAnalyzer()
        
    def calculate_seo_score(self, content: str, title: str = "", keywords: List[str] = None) -> Dict:
        """计算SEO评分"""
        if not content or not content.strip():
            return {
                'overall_score': 0,
                'keyword_density': 0,
                'title_optimization': 0,
                'content_structure': 0,
                'details': {
                    'primary_keywords': [],
                    'keyword_count': 0,
                    'title_length': 0,
                    'meta_description': False
                }
            }
        
        keywords = keywords or []
        word_stats = self.content_analyzer.count_words(content)
        
        # 关键词密度评分
        keyword_density_score = self._calculate_keyword_density(content, keywords)
        
        # 标题优化评分
        title_score = self._calculate_title_optimization(title, keywords)
        
        # 内容结构评分
        structure_score = self._calculate_content_structure(content, word_stats)
        
        # 综合SEO评分
        overall_score = (keyword_density_score * 0.4 + 
                        title_score * 0.3 + 
                        structure_score * 0.3)
        
        # 提取主要关键词
        primary_keywords = self._extract_keywords(content, 5)
        
        return {
            'overall_score': round(overall_score, 1),
            'keyword_density': round(keyword_density_score, 1),
            'title_optimization': round(title_score, 1),
            'content_structure': round(structure_score, 1),
            'details': {
                'primary_keywords': primary_keywords,
                'keyword_count': len(keywords),
                'title_length': len(title) if title else 0,
                'meta_description': len(content) >= 150  # 简单判断是否有足够内容作为描述
            }
        }
    
    def _calculate_keyword_density(self, content: str, keywords: List[str]) -> float:
        """计算关键词密度评分"""
        if not keywords:
            return 50  # 没有关键词时给中等分数
            
        content_lower = content.lower()
        total_words = len(content.split())
        
        if total_words == 0:
            return 0
            
        keyword_counts = []
        for keyword in keywords:
            count = content_lower.count(keyword.lower())
            density = (count / total_words) * 100
            keyword_counts.append(density)
        
        if not keyword_counts:
            return 0
            
        avg_density = sum(keyword_counts) / len(keyword_counts)
        
        # 理想关键词密度: 1-3%
        if 1 <= avg_density <= 3:
            return 100
        elif 0.5 <= avg_density < 1 or 3 < avg_density <= 5:
            return 80
        elif 0.1 <= avg_density < 0.5 or 5 < avg_density <= 8:
            return 60
        else:
            return 40
    
    def _calculate_title_optimization(self, title: str, keywords: List[str]) -> float:
        """计算标题优化评分"""
        if not title or not title.strip():
            return 0
            
        score = 0
        title_length = len(title)
        
        # 标题长度评分 (30分)
        if 10 <= title_length <= 60:
            score += 30
        elif 5 <= title_length < 10 or 60 < title_length <= 80:
            score += 20
        else:
            score += 10
            
        # 关键词包含评分 (70分)
        if keywords:
            title_lower = title.lower()
            keyword_in_title = sum(1 for keyword in keywords if keyword.lower() in title_lower)
            keyword_ratio = keyword_in_title / len(keywords)
            
            if keyword_ratio >= 0.5:
                score += 70
            elif keyword_ratio >= 0.3:
                score += 50
            elif keyword_ratio > 0:
                score += 30
            else:
                score += 10
        else:
            score += 35  # 没有关键词时给中等分数
            
        return min(score, 100)
    
    def _calculate_content_structure(self, content: str, word_stats: Dict) -> float:
        """计算内容结构评分"""
        score = 0
        
        # 内容长度评分 (40分)
        word_count = word_stats['total_words']
        if word_count >= 300:
            score += 40
        elif word_count >= 200:
            score += 30
        elif word_count >= 100:
            score += 20
        else:
            score += 10
            
        # 段落结构评分 (30分)
        if word_stats['paragraphs'] >= 3:
            score += 30
        elif word_stats['paragraphs'] == 2:
            score += 20
        else:
            score += 10
            
        # 标题和子标题评分 (30分)
        heading_count = content.count('#') + content.count('##') + content.count('###')
        if heading_count >= 2:
            score += 30
        elif heading_count == 1:
            score += 20
        else:
            score += 10
            
        return min(score, 100)
    
    def _extract_keywords(self, content: str, limit: int = 5) -> List[str]:
        """提取内容中的关键词"""
        try:
            # 使用jieba分词
            words = jieba.lcut(content)
            
            # 过滤停用词和短词
            stop_words = {'的', '了', '在', '是', '我', '有', '和', '就', '不', '人', '都', '一', '一个', '上', '也', '很', '到', '说', '要', '去', '你', '会', '着', '没有', '看', '好', '自己', '这'}
            
            filtered_words = [word for word in words 
                            if len(word) >= 2 and word not in stop_words 
                            and not word.isdigit() and word.strip()]
            
            # 统计词频
            word_freq = {}
            for word in filtered_words:
                word_freq[word] = word_freq.get(word, 0) + 1
            
            # 按频率排序并返回前N个
            sorted_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
            return [word for word, freq in sorted_words[:limit]]
            
        except Exception:
            # 如果jieba不可用，使用简单的方法
            words = re.findall(r'[\u4e00-\u9fff]{2,}', content)
            return list(set(words))[:limit]


class ContentStatsCalculator:
    """内容统计计算器 - 统一接口"""
    
    def __init__(self):
        self.content_analyzer = ContentAnalyzer()
        self.quality_scorer = QualityScorer()
        self.seo_scorer = SEOScorer()
    
    def calculate_all_stats(self, content: str, title: str = "", keywords: List[str] = None) -> Dict:
        """计算所有统计数据"""
        if not content:
            content = ""
        if not title:
            title = ""
        if keywords is None:
            keywords = []
            
        # 基础统计
        word_stats = self.content_analyzer.count_words(content)
        
        # 质量评分
        quality_result = self.quality_scorer.calculate_quality_score(content, title)
        
        # SEO评分
        seo_result = self.seo_scorer.calculate_seo_score(content, title, keywords)
        
        return {
            'word_count': word_stats['total_words'],
            'char_count': word_stats['total_chars'],
            'sentence_count': word_stats['sentences'],
            'paragraph_count': word_stats['paragraphs'],
            'quality_score': quality_result['overall_score'],
            'quality_details': quality_result,
            'seo_score': seo_result['overall_score'],
            'seo_details': seo_result,
            'basic_stats': word_stats
        }