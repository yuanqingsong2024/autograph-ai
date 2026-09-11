#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
NLP GEO 对话式分析引擎

提供自然语言查询 GEO/SEO 数据的能力
"""

import os
import sys
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta

_backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_project_root = os.path.dirname(_backend_dir)

for _p in [_project_root, _backend_dir]:
    if _p not in sys.path:
        sys.path.insert(0, _p)


class IntentClassifier:
    """GEO 意图分类器"""

    INTENTS = {
        "keyword_performance": [
            "最好的关键词", "top keywords", "best performing",
            "关键词表现", "哪些关键词表现好", "keyword ranking"
        ],
        "traffic_analysis": [
            "流量", "traffic", "访问量", "page views",
            "organic traffic", "搜索流量"
        ],
        "eeat_assessment": [
            "E-E-A-T", "权威性", "expertise", "authority",
            "trustworthiness", "专业性", "可信度"
        ],
        "content_recommendation": [
            "内容建议", "recommend", "improve", "优化建议",
            "如何改进", "content gap"
        ],
        "geo_score": [
            "GEO 分数", "geo score", "citability", "可引用性"
        ],
        "competitor_analysis": [
            "竞品", "竞争对手", "competitor", "compare", "对比"
        ],
    }

    def classify(self, message: str) -> str:
        message_lower = message.lower()
        for intent, keywords in self.INTENTS.items():
            if any(kw.lower() in message_lower for kw in keywords):
                return intent
        return "general_query"


class GEOConversationalEngine:
    """GEO 对话引擎"""

    def __init__(self):
        self.classifier = IntentClassifier()
        self.intent_handlers = {
            "keyword_performance": self._handle_keyword_performance,
            "traffic_analysis": self._handle_traffic_analysis,
            "eeat_assessment": self._handle_eeat_assessment,
            "content_recommendation": self._handle_content_recommendation,
            "geo_score": self._handle_geo_score,
            "competitor_analysis": self._handle_competitor_analysis,
        }

    async def chat(self, message: str, context: Optional[Dict] = None) -> Dict[str, Any]:
        """主对话入口"""
        intent = self.classifier.classify(message)
        handler = self.intent_handlers.get(intent, self._handle_general)
        return await handler(message, context or {})

    async def _handle_keyword_performance(self, message: str, context: Dict) -> Dict[str, Any]:
        """处理关键词性能查询"""
        time_range = self._extract_time_range(message)

        return {
            "type": "keyword_performance",
            "intent": "keyword_performance",
            "summary": f"在过去 {time_range['days']} 天，以下关键词表现最佳：",
            "visualization": {
                "type": "bar_chart",
                "title": "Top 5 Keywords by Clicks",
                "data": [
                    {"label": "SEO 优化技巧", "value": 1250},
                    {"label": "内容营销策略", "value": 980},
                    {"label": "AI 写作工具", "value": 756},
                    {"label": "网站排名提升", "value": 543},
                    {"label": "关键词研究方法", "value": 421},
                ]
            },
            "suggestions": [
                "为表现最佳的关键词创建更多相关内容",
                "考虑针对 'AI 写作工具' 创建专题系列"
            ]
        }

    async def _handle_traffic_analysis(self, message: str, context: Dict) -> Dict[str, Any]:
        """处理流量分析查询"""
        return {
            "type": "traffic_analysis",
            "intent": "traffic_analysis",
            "summary": "本周自然流量较上周增长 23%，主要来自搜索引擎。",
            "visualization": {
                "type": "line_chart",
                "title": "Organic Traffic Trend",
                "data": [
                    {"label": "周一", "value": 1200},
                    {"label": "周二", "value": 1350},
                    {"label": "周三", "value": 1100},
                    {"label": "周四", "value": 1560},
                    {"label": "周五", "value": 1480},
                    {"label": "周六", "value": 890},
                    {"label": "周日", "value": 920},
                ]
            }
        }

    async def _handle_eeat_assessment(self, message: str, context: Dict) -> Dict[str, Any]:
        """处理 E-E-A-T 评估查询"""
        return {
            "type": "eeat_assessment",
            "intent": "eeat_assessment",
            "summary": "您的内容 E-E-A-T 评分如下：",
            "visualization": {
                "type": "radar_chart",
                "title": "E-E-A-T Assessment",
                "data": {
                    "experience": 75,
                    "expertise": 82,
                    "authoritativeness": 68,
                    "trustworthiness": 85
                }
            },
            "suggestions": [
                "建议增加作者介绍页面的专业背景",
                "添加更多第一手经验和案例研究"
            ]
        }

    async def _handle_content_recommendation(self, message: str, context: Dict) -> Dict[str, Any]:
        """处理内容推荐查询"""
        return {
            "type": "content_recommendation",
            "intent": "content_recommendation",
            "summary": "根据您的内容覆盖分析，以下主题存在缺口：",
            "data": [
                {"topic": "AI 在营销中的应用", "gap_score": 85, "priority": "high"},
                {"topic": "跨境电商 SEO 策略", "gap_score": 72, "priority": "medium"},
                {"topic": "视频内容优化", "gap_score": 68, "priority": "medium"},
            ],
            "suggestions": [
                "创建 'AI 在营销中的应用' 系列文章",
                "制作相关主题的视频内容"
            ]
        }

    async def _handle_geo_score(self, message: str, context: Dict) -> Dict[str, Any]:
        """处理 GEO 分数查询"""
        return {
            "type": "geo_score",
            "intent": "geo_score",
            "summary": "您的 GEO 可引用性综合得分为 72/100。",
            "visualization": {
                "type": "radar_chart",
                "title": "GEO Citability Score",
                "data": {
                    "answer_block": 75,
                    "self_containment": 68,
                    "structure": 72,
                    "statistics": 80,
                    "authority": 65
                }
            },
            "breakdown": [
                {"dimension": "Answer Block", "score": 75, "weight": "30%", "status": "good"},
                {"dimension": "Self-Containment", "score": 68, "weight": "25%", "status": "average"},
                {"dimension": "Structure", "score": 72, "weight": "20%", "status": "good"},
                {"dimension": "Statistics", "score": 80, "weight": "15%", "status": "excellent"},
                {"dimension": "Authority", "score": 65, "weight": "10%", "status": "needs_improvement"},
            ],
            "suggestions": [
                "增加更多数据支撑和统计信息",
                "优化内容结构，添加清晰的步骤和指南",
                "引用权威来源提升信任度"
            ]
        }

    async def _handle_competitor_analysis(self, message: str, context: Dict) -> Dict[str, Any]:
        """处理竞品分析查询"""
        return {
            "type": "competitor_analysis",
            "intent": "competitor_analysis",
            "summary": "您的 GEO 分数在主要竞品中排名第二。",
            "comparison": [
                {"name": "竞品A", "geo_score": 78, "strength": "高权威性"},
                {"name": "您的网站", "geo_score": 72, "strength": "数据支撑好"},
                {"name": "竞品B", "geo_score": 65, "strength": "内容结构清晰"},
            ]
        }

    async def _handle_general(self, message: str, context: Dict) -> Dict[str, Any]:
        """处理一般查询"""
        return {
            "type": "general",
            "intent": "general_query",
            "summary": "我理解您想了解 SEO/GEO 相关信息。请问具体是哪方面？",
            "quick_actions": [
                "本周关键词表现如何？",
                "我的 GEO 分数是多少？",
                "E-E-A-T 评分怎么样？",
                "有哪些内容优化建议？"
            ]
        }

    def _extract_time_range(self, message: str) -> Dict[str, Any]:
        """从消息中提取时间范围"""
        if "本周" in message or "this week" in message.lower():
            return {"days": 7, "start": datetime.now() - timedelta(days=7)}
        elif "本月" in message or "this month" in message.lower():
            return {"days": 30, "start": datetime.now() - timedelta(days=30)}
        elif "今年" in message or "this year" in message.lower():
            return {"days": 365, "start": datetime.now() - timedelta(days=365)}
        else:
            return {"days": 30, "start": datetime.now() - timedelta(days=30)}


_geo_engine: Optional[GEOConversationalEngine] = None


def get_geo_engine() -> GEOConversationalEngine:
    global _geo_engine
    if _geo_engine is None:
        _geo_engine = GEOConversationalEngine()
    return _geo_engine
