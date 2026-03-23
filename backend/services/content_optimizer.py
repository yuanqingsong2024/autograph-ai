"""
内容优化服务 - 整合 SEO、可读性、情感和敏感词分析
"""
import re
from typing import Dict, List, Optional
from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Float, Text
from sqlalchemy.ext.declarative import declarative_base

from services.seo_analyzer import get_seo_analyzer
from services.ai_model_manager import get_model_manager
from core.database_config import db_manager

import logging
logger = logging.getLogger(__name__)

Base = declarative_base()


class OptimizationHistoryModel(Base):
    """优化历史数据模型"""
    __tablename__ = 'optimization_history'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False, index=True)
    content_id = Column(Integer, nullable=True)
    original_content = Column(Text, nullable=False)
    optimized_content = Column(Text, nullable=False)
    optimization_type = Column(String(50), nullable=False)
    before_score = Column(Integer, default=0)
    before_seo_score = Column(Integer, default=0)
    before_readability_score = Column(Integer, default=0)
    after_score = Column(Integer, default=0)
    after_seo_score = Column(Integer, default=0)
    after_readability_score = Column(Integer, default=0)
    improvement_score = Column(Integer, default=0)
    model_used = Column(String(100), nullable=True)
    tokens_used = Column(Integer, default=0)
    cost = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.now)


class ReadabilityAnalyzer:
    """可读性分析器"""
    
    def analyze(self, content: str) -> Dict:
        """分析内容可读性"""
        # 基础统计
        sentences = re.split(r'[。！？.!?]', content)
        sentences = [s.strip() for s in sentences if s.strip()]
        words = content.split()
        chars = len(content)
        
        if not sentences or not words:
            return {'score': 0, 'level': 'unknown', 'issues': ['内容为空']}
        
        # 计算指标
        avg_sentence_length = len(words) / len(sentences)
        avg_word_length = chars / len(words)
        
        # 复杂句检测
        long_sentences = [s for s in sentences if len(s.split()) > 25]
        
        # 评分
        score = 100
        issues = []
        
        if avg_sentence_length > 25:
            score -= 20
            issues.append(f'平均句长过长（{avg_sentence_length:.1f}词），建议控制在20词以内')
        
        if len(long_sentences) > len(sentences) * 0.3:
            score -= 15
            issues.append(f'复杂句过多（{len(long_sentences)}个），建议简化')
        
        # 确定可读性等级
        if score >= 85:
            level = 'easy'
        elif score >= 70:
            level = 'moderate'
        else:
            level = 'hard'
        
        return {
            'score': max(0, score),
            'level': level,
            'avg_sentence_length': round(avg_sentence_length, 1),
            'avg_word_length': round(avg_word_length, 1),
            'long_sentences_count': len(long_sentences),
            'issues': issues
        }


class SentimentAnalyzer:
    """情感分析器（简化版）"""
    
    # 情感词典（简化）
    POSITIVE_WORDS = ['好', '优秀', '出色', '完美', '精彩', '成功', '喜欢', '爱', '棒', '赞']
    NEGATIVE_WORDS = ['坏', '差', '糟糕', '失败', '讨厌', '恨', '烂', '垃圾', '问题', '错误']
    
    def analyze(self, content: str) -> Dict:
        """分析情感倾向"""
        content_lower = content.lower()
        
        # 统计情感词
        positive_count = sum(1 for word in self.POSITIVE_WORDS if word in content_lower)
        negative_count = sum(1 for word in self.NEGATIVE_WORDS if word in content_lower)
        
        total = positive_count + negative_count
        
        if total == 0:
            sentiment = 'neutral'
            score = 0
            confidence = 0.5
        else:
            positive_ratio = positive_count / total
            
            if positive_ratio > 0.6:
                sentiment = 'positive'
                score = positive_ratio
                confidence = 0.7
            elif positive_ratio < 0.4:
                sentiment = 'negative'
                score = 1 - positive_ratio
                confidence = 0.7
            else:
                sentiment = 'neutral'
                score = 0.5
                confidence = 0.6
        
        return {
            'sentiment': sentiment,
            'score': round(score, 2),
            'confidence': round(confidence, 2),
            'positive_words': positive_count,
            'negative_words': negative_count
        }


class SensitiveWordDetector:
    """敏感词检测器"""
    
    # 敏感词库（示例，实际应该从配置文件或数据库加载）
    SENSITIVE_WORDS = [
        '政治敏感词', '暴力', '色情', '赌博', '毒品',
        # 实际使用时应该有完整的敏感词库
    ]
    
    def detect(self, content: str) -> Dict:
        """检测敏感词"""
        found_words = []
        positions = []
        
        content_lower = content.lower()
        
        for word in self.SENSITIVE_WORDS:
            if word in content_lower:
                found_words.append(word)
                # 找到所有出现位置
                start = 0
                while True:
                    pos = content_lower.find(word, start)
                    if pos == -1:
                        break
                    positions.append({
                        'word': word,
                        'position': pos,
                        'context': content[max(0, pos-10):min(len(content), pos+len(word)+10)]
                    })
                    start = pos + 1
        
        return {
            'has_sensitive': len(found_words) > 0,
            'count': len(found_words),
            'words': list(set(found_words)),
            'positions': positions,
            'risk_level': 'high' if len(found_words) > 0 else 'safe'
        }


class ContentOptimizer:
    """内容优化服务"""
    
    def __init__(self):
        self.seo_analyzer = get_seo_analyzer()
        self.readability_analyzer = ReadabilityAnalyzer()
        self.sentiment_analyzer = SentimentAnalyzer()
        self.sensitive_detector = SensitiveWordDetector()
        self.db_manager = db_manager
        self._ensure_table_exists()
    
    def _ensure_table_exists(self):
        """确保数据表存在"""
        try:
            Base.metadata.create_all(self.db_manager.engine)
        except Exception as e:
            logger.error(f"创建优化历史表失败: {str(e)}")
    
    async def analyze_content(
        self,
        content: str,
        title: str = "",
        keywords: List[str] = None
    ) -> Dict:
        """
        综合分析内容
        
        Args:
            content: 内容文本
            title: 标题
            keywords: 关键词列表
            
        Returns:
            综合分析结果
        """
        # SEO 分析
        seo_result = self.seo_analyzer.analyze(content, title, keywords or [])
        
        # 可读性分析
        readability_result = self.readability_analyzer.analyze(content)
        
        # 情感分析
        sentiment_result = self.sentiment_analyzer.analyze(content)
        
        # 敏感词检测
        sensitive_result = self.sensitive_detector.detect(content)
        
        # 综合评分
        overall_score = self._calculate_overall_score({
            'seo': seo_result['score'],
            'readability': readability_result['score'],
            'sensitive': 0 if sensitive_result['has_sensitive'] else 100
        })
        
        # 生成优化建议
        suggestions = self._generate_comprehensive_suggestions({
            'seo': seo_result,
            'readability': readability_result,
            'sentiment': sentiment_result,
            'sensitive': sensitive_result
        })
        
        return {
            'overall_score': overall_score,
            'overall_grade': self._get_grade(overall_score),
            'seo': seo_result,
            'readability': readability_result,
            'sentiment': sentiment_result,
            'sensitive': sensitive_result,
            'suggestions': suggestions,
            'summary': self._generate_summary(overall_score, suggestions)
        }
    
    async def optimize_content(
        self,
        content: str,
        optimization_type: str = 'comprehensive',
        user_id: int = 1,
        save_history: bool = True
    ) -> Dict:
        """
        使用 AI 优化内容
        
        Args:
            content: 原始内容
            optimization_type: 优化类型（seo, readability, comprehensive）
            user_id: 用户ID
            save_history: 是否保存历史记录
            
        Returns:
            优化后的内容和说明
        """
        # 分析优化前的内容
        before_analysis = await self.analyze_content(content)
        
        model_manager = get_model_manager()
        
        # 构建优化提示词
        if optimization_type == 'seo':
            prompt = f"请优化以下内容的SEO效果，保持原意但提高搜索引擎友好度：\n\n{content}"
        elif optimization_type == 'readability':
            prompt = f"请优化以下内容的可读性，使其更易理解：\n\n{content}"
        else:
            prompt = f"请全面优化以下内容，提高SEO效果和可读性：\n\n{content}"
        
        try:
            result = await model_manager.generate_text(
                prompt=prompt,
                max_tokens=2000,
                temperature=0.7
            )
            
            optimized_content = result['content']
            
            # 分析优化后的内容
            after_analysis = await self.analyze_content(optimized_content)
            
            # 计算改进分数
            improvement = after_analysis['overall_score'] - before_analysis['overall_score']
            
            # 保存历史记录
            if save_history:
                history_id = await self._save_history(
                    user_id=user_id,
                    original_content=content,
                    optimized_content=optimized_content,
                    optimization_type=optimization_type,
                    before_analysis=before_analysis,
                    after_analysis=after_analysis,
                    improvement=improvement,
                    model_used=result.get('model', 'unknown'),
                    tokens_used=result['tokens_used'],
                    cost=result.get('cost', 0.0)
                )
            else:
                history_id = None
            
            return {
                'success': True,
                'optimized_content': optimized_content,
                'original_content': content,
                'optimization_type': optimization_type,
                'tokens_used': result['tokens_used'],
                'before_score': before_analysis['overall_score'],
                'after_score': after_analysis['overall_score'],
                'improvement': improvement,
                'history_id': history_id
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'original_content': content
            }
    
    async def _save_history(
        self,
        user_id: int,
        original_content: str,
        optimized_content: str,
        optimization_type: str,
        before_analysis: Dict,
        after_analysis: Dict,
        improvement: int,
        model_used: str,
        tokens_used: int,
        cost: float
    ) -> int:
        """保存优化历史"""
        with self.db_manager.get_session() as session:
            history = OptimizationHistoryModel(
                user_id=user_id,
                original_content=original_content,
                optimized_content=optimized_content,
                optimization_type=optimization_type,
                before_score=before_analysis['overall_score'],
                before_seo_score=before_analysis['seo']['score'],
                before_readability_score=before_analysis['readability']['score'],
                after_score=after_analysis['overall_score'],
                after_seo_score=after_analysis['seo']['score'],
                after_readability_score=after_analysis['readability']['score'],
                improvement_score=improvement,
                model_used=model_used,
                tokens_used=tokens_used,
                cost=cost
            )
            session.add(history)
            session.commit()
            return history.id
    
    async def get_history(
        self,
        user_id: int,
        limit: int = 20,
        offset: int = 0
    ) -> List[Dict]:
        """获取优化历史记录"""
        with self.db_manager.get_session() as session:
            histories = session.query(OptimizationHistoryModel).filter(
                OptimizationHistoryModel.user_id == user_id
            ).order_by(
                OptimizationHistoryModel.created_at.desc()
            ).limit(limit).offset(offset).all()
            
            return [
                {
                    'id': h.id,
                    'optimization_type': h.optimization_type,
                    'before_score': h.before_score,
                    'after_score': h.after_score,
                    'improvement': h.improvement_score,
                    'model_used': h.model_used,
                    'tokens_used': h.tokens_used,
                    'cost': h.cost,
                    'created_at': h.created_at.isoformat()
                }
                for h in histories
            ]
    
    async def get_history_detail(
        self,
        user_id: int,
        history_id: int
    ) -> Optional[Dict]:
        """获取优化历史详情"""
        with self.db_manager.get_session() as session:
            history = session.query(OptimizationHistoryModel).filter(
                OptimizationHistoryModel.id == history_id,
                OptimizationHistoryModel.user_id == user_id
            ).first()
            
            if not history:
                return None
            
            return {
                'id': history.id,
                'original_content': history.original_content,
                'optimized_content': history.optimized_content,
                'optimization_type': history.optimization_type,
                'before_score': history.before_score,
                'before_seo_score': history.before_seo_score,
                'before_readability_score': history.before_readability_score,
                'after_score': history.after_score,
                'after_seo_score': history.after_seo_score,
                'after_readability_score': history.after_readability_score,
                'improvement': history.improvement_score,
                'model_used': history.model_used,
                'tokens_used': history.tokens_used,
                'cost': history.cost,
                'created_at': history.created_at.isoformat()
            }
    
    def _calculate_overall_score(self, scores: Dict) -> int:
        """计算综合评分"""
        weights = {
            'seo': 0.4,
            'readability': 0.3,
            'sensitive': 0.3
        }
        
        total = sum(scores[key] * weights[key] for key in weights if key in scores)
        return int(total)
    
    def _get_grade(self, score: int) -> str:
        """获取评级"""
        if score >= 90:
            return 'A'
        elif score >= 80:
            return 'B'
        elif score >= 70:
            return 'C'
        elif score >= 60:
            return 'D'
        else:
            return 'F'
    
    def _generate_comprehensive_suggestions(self, analyses: Dict) -> List[Dict]:
        """生成综合优化建议"""
        suggestions = []
        
        # SEO 建议
        if 'seo' in analyses and analyses['seo'].get('suggestions'):
            suggestions.extend(analyses['seo']['suggestions'])
        
        # 可读性建议
        if 'readability' in analyses:
            for issue in analyses['readability'].get('issues', []):
                suggestions.append({
                    'type': 'readability',
                    'priority': 'medium',
                    'message': issue,
                    'action': '优化可读性'
                })
        
        # 情感建议
        if 'sentiment' in analyses:
            sentiment = analyses['sentiment']['sentiment']
            if sentiment == 'negative':
                suggestions.append({
                    'type': 'sentiment',
                    'priority': 'low',
                    'message': '内容情感偏负面，可能影响读者体验',
                    'action': '调整情感倾向'
                })
        
        # 敏感词警告
        if 'sensitive' in analyses and analyses['sensitive']['has_sensitive']:
            suggestions.append({
                'type': 'sensitive',
                'priority': 'critical',
                'message': f'检测到{analyses["sensitive"]["count"]}个敏感词',
                'action': '立即处理敏感内容'
            })
        
        return suggestions
    
    def _generate_summary(self, score: int, suggestions: List[Dict]) -> str:
        """生成分析摘要"""
        grade = self._get_grade(score)
        critical_count = len([s for s in suggestions if s.get('priority') == 'critical'])
        high_count = len([s for s in suggestions if s.get('priority') == 'high'])
        
        if grade == 'A':
            summary = f"内容质量优秀（{score}分），"
        elif grade == 'B':
            summary = f"内容质量良好（{score}分），"
        elif grade == 'C':
            summary = f"内容质量一般（{score}分），"
        else:
            summary = f"内容质量需要改进（{score}分），"
        
        if critical_count > 0:
            summary += f"发现{critical_count}个严重问题需要立即处理。"
        elif high_count > 0:
            summary += f"有{high_count}个重要问题建议优化。"
        else:
            summary += "整体表现不错。"
        
        return summary


# 全局实例
_content_optimizer: Optional[ContentOptimizer] = None


def get_content_optimizer() -> ContentOptimizer:
    """获取全局内容优化器实例"""
    global _content_optimizer
    
    if _content_optimizer is None:
        _content_optimizer = ContentOptimizer()
    
    return _content_optimizer
