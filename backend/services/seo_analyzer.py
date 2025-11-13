"""
SEO 分析引擎
"""
import re
from typing import Dict, List, Optional
from collections import Counter


class SEOAnalyzer:
    """SEO分析器"""
    
    # SEO 最佳实践配置
    TITLE_MIN_LENGTH = 30
    TITLE_MAX_LENGTH = 60
    DESCRIPTION_MIN_LENGTH = 120
    DESCRIPTION_MAX_LENGTH = 160
    KEYWORD_DENSITY_MIN = 0.5  # 0.5%
    KEYWORD_DENSITY_MAX = 2.5  # 2.5%
    HEADING_MIN_COUNT = 2
    IMAGE_ALT_REQUIRED = True
    INTERNAL_LINKS_MIN = 2
    EXTERNAL_LINKS_MIN = 1
    
    def __init__(self):
        pass
    
    def analyze(self, content: str, title: str = "", keywords: List[str] = None) -> Dict:
        """
        综合 SEO 分析
        
        Args:
            content: 内容文本
            title: 标题
            keywords: 关键词列表
            
        Returns:
            SEO 分析结果
        """
        if keywords is None:
            keywords = []
        
        # 各项分析
        title_analysis = self._analyze_title(title)
        keyword_analysis = self._analyze_keywords(content, keywords)
        content_analysis = self._analyze_content(content)
        structure_analysis = self._analyze_structure(content)
        readability_score = self._calculate_readability(content)
        
        # 计算总分
        total_score = self._calculate_total_score({
            'title': title_analysis,
            'keywords': keyword_analysis,
            'content': content_analysis,
            'structure': structure_analysis,
            'readability': readability_score
        })
        
        # 生成建议
        suggestions = self._generate_suggestions({
            'title': title_analysis,
            'keywords': keyword_analysis,
            'content': content_analysis,
            'structure': structure_analysis
        })
        
        return {
            'score': total_score,
            'grade': self._get_grade(total_score),
            'title': title_analysis,
            'keywords': keyword_analysis,
            'content': content_analysis,
            'structure': structure_analysis,
            'readability': readability_score,
            'suggestions': suggestions
        }
    
    def _analyze_title(self, title: str) -> Dict:
        """分析标题"""
        length = len(title)
        
        score = 0
        issues = []
        
        if length == 0:
            issues.append("缺少标题")
        elif length < self.TITLE_MIN_LENGTH:
            issues.append(f"标题过短（{length}字符），建议至少{self.TITLE_MIN_LENGTH}字符")
            score = 50
        elif length > self.TITLE_MAX_LENGTH:
            issues.append(f"标题过长（{length}字符），建议不超过{self.TITLE_MAX_LENGTH}字符")
            score = 70
        else:
            score = 100
        
        return {
            'length': length,
            'score': score,
            'optimal_range': f"{self.TITLE_MIN_LENGTH}-{self.TITLE_MAX_LENGTH}",
            'issues': issues
        }
    
    def _analyze_keywords(self, content: str, keywords: List[str]) -> Dict:
        """分析关键词"""
        if not keywords:
            return {
                'density': {},
                'score': 50,
                'issues': ["未设置关键词"]
            }
        
        # 计算词频
        content_lower = content.lower()
        word_count = len(content.split())
        
        density = {}
        issues = []
        total_score = 0
        
        for keyword in keywords:
            count = content_lower.count(keyword.lower())
            if word_count > 0:
                kw_density = (count / word_count) * 100
            else:
                kw_density = 0
            
            density[keyword] = {
                'count': count,
                'density': round(kw_density, 2)
            }
            
            # 评分
            if count == 0:
                issues.append(f"关键词 '{keyword}' 未出现")
                total_score += 0
            elif kw_density < self.KEYWORD_DENSITY_MIN:
                issues.append(f"关键词 '{keyword}' 密度过低（{kw_density:.2f}%）")
                total_score += 50
            elif kw_density > self.KEYWORD_DENSITY_MAX:
                issues.append(f"关键词 '{keyword}' 密度过高（{kw_density:.2f}%），可能被视为关键词堆砌")
                total_score += 60
            else:
                total_score += 100
        
        avg_score = total_score / len(keywords) if keywords else 0
        
        return {
            'density': density,
            'score': int(avg_score),
            'optimal_range': f"{self.KEYWORD_DENSITY_MIN}-{self.KEYWORD_DENSITY_MAX}%",
            'issues': issues
        }
    
    def _analyze_content(self, content: str) -> Dict:
        """分析内容质量"""
        word_count = len(content.split())
        char_count = len(content)
        paragraph_count = len([p for p in content.split('\n\n') if p.strip()])
        
        score = 0
        issues = []
        
        # 字数评估
        if word_count < 300:
            issues.append(f"内容过短（{word_count}字），建议至少300字")
            score = 50
        elif word_count < 500:
            score = 70
        elif word_count < 1000:
            score = 85
        else:
            score = 100
        
        # 段落评估
        if paragraph_count < 3:
            issues.append("段落过少，建议分段以提高可读性")
            score = min(score, 80)
        
        return {
            'word_count': word_count,
            'char_count': char_count,
            'paragraph_count': paragraph_count,
            'score': score,
            'issues': issues
        }
    
    def _analyze_structure(self, content: str) -> Dict:
        """分析内容结构"""
        # 检测标题（简单的 Markdown 标题检测）
        h1_count = len(re.findall(r'^# .+', content, re.MULTILINE))
        h2_count = len(re.findall(r'^## .+', content, re.MULTILINE))
        h3_count = len(re.findall(r'^### .+', content, re.MULTILINE))
        
        # 检测列表
        list_count = len(re.findall(r'^\s*[-*+]\s+.+', content, re.MULTILINE))
        
        # 检测链接
        link_count = len(re.findall(r'\[.+?\]\(.+?\)', content))
        
        # 检测图片
        image_count = len(re.findall(r'!\[.*?\]\(.+?\)', content))
        
        score = 100
        issues = []
        
        if h1_count == 0:
            issues.append("缺少主标题（H1）")
            score -= 20
        elif h1_count > 1:
            issues.append("主标题（H1）过多，建议只使用一个")
            score -= 10
        
        if h2_count < self.HEADING_MIN_COUNT:
            issues.append(f"子标题过少（{h2_count}个），建议至少{self.HEADING_MIN_COUNT}个")
            score -= 15
        
        if list_count == 0:
            issues.append("建议使用列表来组织信息")
            score -= 10
        
        if link_count < self.INTERNAL_LINKS_MIN:
            issues.append(f"链接过少（{link_count}个），建议添加相关链接")
            score -= 10
        
        if image_count == 0:
            issues.append("建议添加图片以增强内容吸引力")
            score -= 10
        
        return {
            'headings': {
                'h1': h1_count,
                'h2': h2_count,
                'h3': h3_count
            },
            'lists': list_count,
            'links': link_count,
            'images': image_count,
            'score': max(0, score),
            'issues': issues
        }
    
    def _calculate_readability(self, content: str) -> Dict:
        """计算可读性分数（简化版）"""
        sentences = re.split(r'[。！？.!?]', content)
        sentences = [s.strip() for s in sentences if s.strip()]
        
        words = content.split()
        
        if not sentences or not words:
            return {
                'score': 0,
                'level': 'unknown',
                'avg_sentence_length': 0
            }
        
        avg_sentence_length = len(words) / len(sentences)
        
        # 简单的可读性评分
        if avg_sentence_length < 15:
            score = 100
            level = 'easy'
        elif avg_sentence_length < 20:
            score = 85
            level = 'moderate'
        elif avg_sentence_length < 25:
            score = 70
            level = 'moderate_hard'
        else:
            score = 50
            level = 'hard'
        
        return {
            'score': score,
            'level': level,
            'avg_sentence_length': round(avg_sentence_length, 1),
            'sentence_count': len(sentences)
        }
    
    def _calculate_total_score(self, analyses: Dict) -> int:
        """计算总分"""
        weights = {
            'title': 0.2,
            'keywords': 0.25,
            'content': 0.25,
            'structure': 0.2,
            'readability': 0.1
        }
        
        total = 0
        for key, weight in weights.items():
            if key in analyses:
                score = analyses[key].get('score', 0)
                total += score * weight
        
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
    
    def _generate_suggestions(self, analyses: Dict) -> List[Dict]:
        """生成优化建议"""
        suggestions = []
        
        # 标题建议
        if analyses['title']['score'] < 100:
            for issue in analyses['title']['issues']:
                suggestions.append({
                    'type': 'title',
                    'priority': 'high',
                    'message': issue,
                    'action': '优化标题长度'
                })
        
        # 关键词建议
        if analyses['keywords']['score'] < 80:
            for issue in analyses['keywords']['issues']:
                suggestions.append({
                    'type': 'keywords',
                    'priority': 'high',
                    'message': issue,
                    'action': '调整关键词使用'
                })
        
        # 内容建议
        if analyses['content']['score'] < 80:
            for issue in analyses['content']['issues']:
                suggestions.append({
                    'type': 'content',
                    'priority': 'medium',
                    'message': issue,
                    'action': '扩充内容'
                })
        
        # 结构建议
        if analyses['structure']['score'] < 80:
            for issue in analyses['structure']['issues']:
                suggestions.append({
                    'type': 'structure',
                    'priority': 'medium',
                    'message': issue,
                    'action': '优化内容结构'
                })
        
        return suggestions


# 全局实例
_seo_analyzer: Optional[SEOAnalyzer] = None


def get_seo_analyzer() -> SEOAnalyzer:
    """获取全局 SEO 分析器实例"""
    global _seo_analyzer
    
    if _seo_analyzer is None:
        _seo_analyzer = SEOAnalyzer()
    
    return _seo_analyzer
