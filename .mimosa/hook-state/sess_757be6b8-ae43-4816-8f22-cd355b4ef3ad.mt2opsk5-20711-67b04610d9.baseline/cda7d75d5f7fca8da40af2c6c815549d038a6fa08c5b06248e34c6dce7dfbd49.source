"""
AI 搜索结果模拟服务

模拟内容在各大 AI 搜索引擎（Perplexity、秘塔搜索、天工 AI 等）中的展示效果。
"""
import re
import random
from datetime import datetime
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
import logging

logger = logging.getLogger(__name__)


# AI 搜索平台配置
AI_SEARCH_PLATFORMS = {
    "perplexity": {
        "name": "Perplexity",
        "icon": "🌐",
        "region": "GLOBAL",
        "max_response_length": 3000,
        "features": ["实时搜索", "来源追溯", "学术引用"],
        "response_style": "concise",
        "citation_style": "numbered",
        "strengths": ["实时信息", "来源透明", "深度搜索"],
    },
    "metaso": {
        "name": "秘塔搜索",
        "icon": "🔍",
        "region": "CN",
        "max_response_length": 2500,
        "features": ["学术搜索", "信息聚合", "知识整理"],
        "response_style": "structured",
        "citation_style": "inline",
        "strengths": ["学术资源", "结构清晰", "信息全面"],
    },
    "tiangong": {
        "name": "天工 AI",
        "icon": "🏛️",
        "region": "CN",
        "max_response_length": 3000,
        "features": ["AI 搜索", "知识图谱", "内容创作"],
        "response_style": "detailed",
        "citation_style": "footnote",
        "strengths": ["知识图谱", "深度分析", "多源整合"],
    },
    "kimi": {
        "name": "Kimi",
        "icon": "🌙",
        "region": "CN",
        "max_response_length": 4000,
        "features": ["超长上下文", "文件阅读", "联网搜索"],
        "response_style": "conversational",
        "citation_style": "inline",
        "strengths": ["长文本处理", "多文档整合", "深度理解"],
    },
    "you": {
        "name": "You.com",
        "icon": "👤",
        "region": "GLOBAL",
        "max_response_length": 2500,
        "features": ["个性化搜索", "AI 助手", "代码助手"],
        "response_style": "concise",
        "citation_style": "numbered",
        "strengths": ["个性化", "代码能力", "实时信息"],
    },
    "phind": {
        "name": "Phind",
        "icon": "💻",
        "region": "GLOBAL",
        "max_response_length": 2000,
        "features": ["开发者搜索", "代码解释", "技术问答"],
        "response_style": "technical",
        "citation_style": "inline",
        "strengths": ["技术深度", "代码示例", "开发友好"],
    },
    "iAsk": {
        "name": "iAsk",
        "icon": "❓",
        "region": "CN",
        "max_response_length": 2000,
        "features": ["即时问答", "事实核查", "简洁回答"],
        "response_style": "brief",
        "citation_style": "source",
        "strengths": ["快速响应", "事实准确", "简洁明了"],
    },
}


@dataclass
class SearchResult:
    """搜索结果"""
    platform: str
    platform_name: str
    query: str
    response: str
    sources: List[Dict[str, Any]] = field(default_factory=list)
    citations: List[int] = field(default_factory=list)
    confidence: float = 0.0
    generated_at: str = ""


@dataclass
class SERPSimulation:
    """SERP 模拟结果"""
    platform: str
    platform_name: str
    position: int  # 排名位置
    click_probability: float  # 点击概率
    impression_probability: float  # 展示概率
    content_preview: str  # 内容预览
    snippet: str  # 摘要片段
    meta_description: str  # 元描述
    title_tag: str  # 标题标签
    url_display: str  # 显示的 URL
    rich_snippet: Optional[Dict[str, Any]] = None  # 富媒体摘要


@dataclass
class AIResponseSimulation:
    """AI 响应模拟"""
    platform: str
    platform_name: str
    content_in_response: bool
    relevance_score: float  # 0-1
    response_excerpt: str  # 响应摘要
    citation_probability: float  # 被引用概率
    mentioned_entities: List[str] = field(default_factory=list)
    quoted_texts: List[str] = field(default_factory=list)


class AISearchSimulator:
    """AI 搜索结果模拟器
    
    模拟内容在 AI 搜索引擎中的展示效果。
    """

    def __init__(self):
        self.platforms = AI_SEARCH_PLATFORMS

    def _extract_key_entities(self, content: str, title: str = "") -> List[str]:
        """提取关键实体"""
        entities = []
        
        # 从标题提取
        if title:
            # 移除停用词
            stopwords = {'的', '了', '是', '在', '和', '与', '对', '为', '有', '这', '那'}
            words = [w for w in title if len(w) > 1 and w not in stopwords]
            entities.extend(words[:5])
        
        # 提取数字和百分比
        numbers = re.findall(r'\d+(?:\.\d+)?[%℃℃万亿美元个]?', content)
        entities.extend(numbers[:3])
        
        # 提取英文词
        english_words = re.findall(r'[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*', content)
        entities.extend(english_words[:5])
        
        return list(set(entities))[:10]

    def _calculate_relevance(
        self,
        content: str,
        query: str,
        entities: List[str]
    ) -> float:
        """计算内容与查询的相关性"""
        # 基础相关性
        content_lower = content.lower()
        query_lower = query.lower()
        
        # 查询词匹配
        query_words = query_lower.split()
        matches = sum(1 for w in query_words if w in content_lower)
        base_score = matches / len(query_words) if query_words else 0.5
        
        # 实体匹配
        entity_matches = sum(1 for e in entities if e in content_lower)
        entity_score = entity_matches / len(entities) if entities else 0
        
        # 内容长度（适中最好）
        word_count = len(content)
        length_score = min(word_count / 1000, 1.0) if word_count < 1000 else max(0, 1 - (word_count - 1000) / 9000)
        
        return min(1.0, (base_score * 0.4 + entity_score * 0.3 + length_score * 0.3))

    def _generate_sources(
        self,
        content: str,
        title: str,
        url: str = ""
    ) -> List[Dict[str, Any]]:
        """生成引用来源"""
        sources = []
        
        # 主来源
        if url:
            sources.append({
                "url": url,
                "title": title or "本文",
                "domain": url.split('/')[2] if '/' in url else "",
                "relevance": 0.9,
            })
        
        # 添加一些通用来源
        sources.append({
            "url": "https://example.com/related-1",
            "title": "相关内容来源",
            "domain": "example.com",
            "relevance": 0.7,
        })
        
        return sources[:5]

    def _format_citation(
        self,
        text: str,
        style: str,
        index: int
    ) -> str:
        """格式化引用"""
        if style == "numbered":
            return f"{text}[{index}]"
        elif style == "inline":
            return f'"{text}"'
        elif style == "footnote":
            return f"{text}（注{index}）"
        else:
            return text

    def simulate_ai_search(
        self,
        content: str,
        title: str = "",
        query: str = "",
        platform: str = "perplexity"
    ) -> AIResponseSimulation:
        """
        模拟 AI 搜索响应
        
        Args:
            content: 内容文本
            title: 内容标题
            query: 搜索查询
            platform: AI 搜索平台 ID
            
        Returns:
            AIResponseSimulation: AI 响应模拟结果
        """
        config = self.platforms.get(platform, self.platforms["perplexity"])
        
        # 提取实体
        entities = self._extract_key_entities(content, title)
        
        # 计算相关性
        relevance = self._calculate_relevance(content, query, entities)
        
        # 判断内容是否被引用
        content_in_response = relevance > 0.4
        
        # 提取可能被引用的文本片段
        quoted_texts = []
        if content_in_response and len(content) > 100:
            # 取内容的一部分作为引用
            sentences = re.split(r'[。！？]', content)
            if sentences:
                quoted = random.choice([s for s in sentences if len(s) > 20])
                if quoted:
                    quoted_texts.append(quoted[:200])
        
        # 生成响应摘要
        if content_in_response:
            response_excerpt = self._generate_response_excerpt(
                content, title, config["response_style"], relevance
            )
        else:
            response_excerpt = "未找到相关内容。"
        
        # 计算引用概率
        citation_probability = relevance * 0.8 + 0.1
        
        return AIResponseSimulation(
            platform=platform,
            platform_name=config["name"],
            content_in_response=content_in_response,
            relevance_score=relevance,
            mentioned_entities=entities[:5],
            quoted_texts=quoted_texts,
            response_excerpt=response_excerpt,
            citation_probability=citation_probability,
        )

    def _generate_response_excerpt(
        self,
        content: str,
        title: str,
        style: str,
        relevance: float
    ) -> str:
        """生成响应摘要"""
        # 根据风格生成不同类型的摘要
        if style == "concise":
            return f"根据搜索结果，{title or '相关内容'}的主要信息如下：{content[:200]}..."
        elif style == "structured":
            return f"【概述】{title or '相关内容'}\n\n{content[:300]}...\n\n【关键信息】\n- 核心要点1\n- 核心要点2"
        elif style == "detailed":
            return f"{title or '相关内容'}是一个重要的话题。\n\n{content[:400]}...\n\n根据多个来源的综合分析，该内容具有较高的参考价值。"
        elif style == "conversational":
            return f"根据您的问题，我来为您解答关于「{title or '相关内容'}」的信息：\n\n{content[:250]}...\n\n希望这个回答对您有帮助！"
        elif style == "technical":
            return f"Technical analysis:\n\n{content[:300]}...\n\nReferences:\n1. Source A\n2. Source B"
        else:
            return f"{content[:300]}..."

    def simulate_serp(
        self,
        content: str,
        title: str = "",
        url: str = "",
        keyword: str = ""
    ) -> List[SERPSimulation]:
        """
        模拟 SERP（搜索引擎结果页）展示效果
        
        Args:
            content: 内容文本
            title: 内容标题
            url: 内容 URL
            keyword: 目标关键词
            
        Returns:
            List[SERPSimulation]: 各平台的 SERP 模拟结果
        """
        results = []
        
        # 评估内容的 SEO 质量
        word_count = len(content)
        has_headings = bool(re.search(r'^#+\s', content, re.MULTILINE))
        has_lists = bool(re.search(r'[-*]\s', content))
        has_links = 'http' in content or '[链接]' in content
        
        # 计算基础得分
        seo_score = min(1.0, (
            (word_count / 1000) * 0.2 +  # 长度
            (0.3 if has_headings else 0) +  # 标题
            (0.2 if has_lists else 0) +  # 列表
            (0.15 if has_links else 0) +  # 链接
            0.15  # 基础分
        ))
        
        # 为每个平台生成 SERP 模拟
        positions = [3, 5, 7, 8, 10, 12]  # 假设的位置
        
        for idx, (platform_id, config) in enumerate(self.platforms.items()):
            position = positions[idx % len(positions)]
            
            # 点击概率（基于位置）
            click_prob = max(0, 1 - (position - 1) * 0.1) * seo_score
            
            # 展示概率
            impression_prob = max(0, 1 - position * 0.05)
            
            # 生成内容预览
            preview = content[:150] + "..." if len(content) > 150 else content
            
            # 生成摘要
            meta_desc = content[:160] + "..." if len(content) > 160 else content
            
            # 生成标题
            title_tag = title if title else f"{keyword} - 完整指南" if keyword else "相关内容"
            
            results.append(SERPSimulation(
                platform=platform_id,
                platform_name=config["name"],
                position=position,
                click_probability=round(click_prob, 2),
                impression_probability=round(impression_prob, 2),
                content_preview=preview,
                snippet=meta_desc,
                meta_description=meta_desc,
                title_tag=title_tag,
                url_display=url or "https://example.com/article",
                rich_snippet={
                    "rating": round(seo_score * 5, 1),
                    "votes": random.randint(10, 100),
                } if seo_score > 0.5 else None,
            ))
        
        # 按点击概率排序
        results.sort(key=lambda x: x.click_probability, reverse=True)
        
        return results

    def simulate_all_platforms(
        self,
        content: str,
        title: str = "",
        query: str = ""
    ) -> Dict[str, Any]:
        """
        模拟所有平台的搜索效果
        
        Returns:
            综合模拟结果
        """
        results = {}
        serp_results = self.simulate_serp(content, title, "", query)
        
        for platform_id in self.platforms:
            ai_result = self.simulate_ai_search(content, title, query, platform_id)
            serp = next((s for s in serp_results if s.platform == platform_id), None)
            
            results[platform_id] = {
                "ai_response": {
                    "platform": ai_result.platform,
                    "platform_name": ai_result.platform_name,
                    "content_in_response": ai_result.content_in_response,
                    "relevance_score": round(ai_result.relevance_score, 2),
                    "mentioned_entities": ai_result.mentioned_entities,
                    "quoted_texts": ai_result.quoted_texts,
                    "response_excerpt": ai_result.response_excerpt,
                    "citation_probability": round(ai_result.citation_probability, 2),
                },
                "serp": {
                    "position": serp.position if serp else 0,
                    "click_probability": serp.click_probability if serp else 0,
                    "impression_probability": serp.impression_probability if serp else 0,
                    "title_tag": serp.title_tag if serp else "",
                    "snippet": serp.snippet if serp else "",
                } if serp else None,
            }
        
        # 计算平均得分
        avg_relevance = sum(
            r["ai_response"]["relevance_score"] 
            for r in results.values()
        ) / len(results)
        
        avg_position = sum(
            r["serp"]["position"] 
            for r in results.values() if r["serp"]
        ) / max(1, sum(1 for r in results.values() if r["serp"]))
        
        return {
            "platforms": results,
            "summary": {
                "total_platforms": len(results),
                "avg_relevance": round(avg_relevance, 2),
                "avg_position": round(avg_position, 1),
                "content_in_ai_responses": sum(
                    1 for r in results.values() 
                    if r["ai_response"]["content_in_response"]
                ),
                "estimated_total_reach": sum(
                    r["serp"]["impression_probability"] * 1000 
                    for r in results.values() if r["serp"]
                ),
            }
        }

    def get_supported_platforms(self) -> List[Dict[str, Any]]:
        """获取支持的 AI 搜索平台列表"""
        return [
            {
                "id": platform_id,
                "name": config["name"],
                "icon": config["icon"],
                "region": config["region"],
                "features": config["features"],
                "max_response_length": config["max_response_length"],
            }
            for platform_id, config in self.platforms.items()
        ]
