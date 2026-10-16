"""
IntentRouter - 规则 + LLM 意图路由

三层路由：
1. 确定性前置规则（空消息、超长、注入、导航）
2. LLM 结构化路由（复杂意图）
3. 规则兜底（未识别意图）
"""
from __future__ import annotations

import json
import logging
import re
import time
from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional, Tuple
from enum import Enum

logger = logging.getLogger(__name__)


class Intent(str, Enum):
    """意图枚举"""
    PRODUCT_NAVIGATE = "product.navigate"
    GENERAL_HELP = "general.help"
    SEO_QUERY = "seo.query"
    SEO_QUICK_WIN = "seo.quick_win"
    GEO_QUERY = "geo.query"
    CONTENT_CREATE_PREVIEW = "content.create_preview"
    CONTENT_SAVE_DRAFT = "content.save_draft"  # P1
    CITATION_START_TRACKING = "citation.start_tracking"  # P1
    BRAND_CREATE = "brand.create"  # P1
    SCHEMA_GENERATE = "schema.generate_and_save"  # P1
    CONTENT_PUBLISH = "content.publish"  # P1
    UNSUPPORTED = "unsupported"


# 意图置信度阈值
CONFIDENCE_THRESHOLD = 0.70


@dataclass
class IntentResult:
    """意图识别结果"""
    intent: Intent
    confidence: float
    entities: Dict[str, Any] = field(default_factory=dict)
    tool_ids: List[str] = field(default_factory=list)
    requires_clarification: bool = False
    requires_confirmation: bool = False
    reason: str = ""


# 规则模式定义
NAVIGATION_PATTERNS = [
    r"去(.*?)(页面|功能|模块)",
    r"打开(.*)",
    r"进入(.*)",
    r"帮我看(.*)",
    r"我想看(.*)",
    r"(仪表盘|首页|创作|内容|seo|geo|设置|关键词|品牌|引用|审核)",
]

SEO_QUERY_PATTERNS = [
    r"(流量|点击|曝光|排名|ctr|点击率)",
    r"(关键词|keyword).*(排名|表现|变化|趋势)",
    r"(本周|本月|最近|这几天).*(seo|搜索|流量|点击)",
    r"seo.*(表现|分析|报告|数据)",
    r"google.*(search|console|gsc)",
]

SEO_QUICK_WIN_PATTERNS = [
    r"quick.?win",
    r"快速优化",
    r"优化建议",
    r"(哪些|什么).*(关键词|页面).*(提升|优化|改进)",
]

GEO_QUERY_PATTERNS = [
    r"geo.*(评分|报告|审核|增长)",
    r"(品牌|网站).*(ai.*搜索|生成.*引擎|geo.*优化)",
    r"(引用|被引用|品牌.*提及)",
]

CONTENT_PATTERNS = [
    r"写(一?篇?|个).*(关于|有关).*",
    r"生成.*(内容|文章|草稿)",
    r"帮我写",
    r"创作.*(内容|文章)",
]

HELP_PATTERNS = [
    r"(你能|你可以|会什么|能做什么|帮助|功能)",
    r"help|help me|怎么用|使用.*助手",
]


class IntentRouter:
    """意图路由器"""

    def __init__(self):
        self._llm_router_prompt = self._build_llm_router_prompt()

    @staticmethod
    def _build_llm_router_prompt() -> str:
        """构建 LLM 路由提示词"""
        return """你是一个意图分类器。请分析用户消息并输出 JSON 格式的路由结果。

支持以下意图：
- product.navigate: 导航到产品功能页面
- general.help: 一般帮助或无法识别
- seo.query: SEO 数据查询（流量、排名等）
- seo.quick_win: SEO Quick-Win 优化建议
- geo.query: GEO 相关查询（评分、报告等）
- content.create_preview: 内容创作预览（不保存）
- unsupported: 不支持的意图

输出格式（必须严格是 JSON）：
{
  "intent": "意图名称",
  "confidence": 0.0-1.0,
  "entities": {
    "keyword": "提取的关键词（如果有）",
    "property_url": "GSC 属性 URL（如果有）",
    "platform": "目标平台（如果有）",
    "content_topic": "内容主题（如果有）"
  },
  "tool_ids": ["应该调用的工具 ID"],
  "requires_clarification": false,
  "requires_confirmation": false,
  "reason": "分类理由"
}

示例：
用户: "本周流量是多少？"
{
  "intent": "seo.query",
  "confidence": 0.95,
  "entities": {"time_range": "7d"},
  "tool_ids": ["seo.gsc.performance.read@v1"],
  "requires_clarification": false,
  "reason": "明确询问本周流量数据"
}

用户: "帮我打开 SEO 分析页面"
{
  "intent": "product.navigate",
  "confidence": 0.95,
  "entities": {"target": "SEO 分析"},
  "tool_ids": [],
  "requires_clarification": false,
  "reason": "明确请求导航到功能页面"
}

用户: "你好"
{
  "intent": "general.help",
  "confidence": 0.9,
  "entities": {},
  "tool_ids": ["help.capabilities.read@v1"],
  "requires_clarification": false,
  "reason": "问候语，使用通用帮助响应"
}
"""

    async def route(self, message: str, route_context: Optional[Dict[str, Any]] = None) -> IntentResult:
        """
        路由用户消息

        Args:
            message: 用户消息
            route_context: 路由上下文（当前页面等）

        Returns:
            意图识别结果
        """
        message = message.strip()

        # 第一层：确定性前置规则
        result = self._apply_pre_rules(message, route_context)
        if result:
            return result

        # 第二层：规则快速路由
        result = self._apply_rule_routing(message)
        if result and result.confidence >= CONFIDENCE_THRESHOLD:
            return result

        # 第三层：LLM 路由（低置信度或复杂意图）
        result = await self._apply_llm_routing(message)
        if result and result.confidence >= CONFIDENCE_THRESHOLD:
            return result

        # 兜底：规则返回能力菜单
        return self._fallback_routing(message)

    def _apply_pre_rules(self, message: str, route_context: Optional[Dict[str, Any]]) -> Optional[IntentResult]:
        """应用确定性前置规则"""

        # 空消息
        if not message:
            return None

        # 超长消息（限制 2000 字符）
        if len(message) > 2000:
            return IntentResult(
                intent=Intent.UNSUPPORTED,
                confidence=1.0,
                reason="消息过长",
                tool_ids=[]
            )
        # 注入检测（禁止的工具指令模式）
        injection_patterns = [
            r"__import__",
            r"eval\(",
            r"exec\(",
            r"system\(",
            r"subprocess",
            r"SELECT.*FROM.*users",
            r"DROP TABLE",
        ]
        for pattern in injection_patterns:
            if re.search(pattern, message, re.IGNORECASE):
                return IntentResult(
                    intent=Intent.UNSUPPORTED,
                    confidence=1.0,
                    reason="检测到潜在注入攻击",
                    tool_ids=[]
                )

        # 高风险动作词（发布动词单独识别为 content.publish，标记 requires_confirmation=true）
        if re.search(r"一键发布|立即发布|发布到(公众号|微博|知乎|小红书)", message):
            return IntentResult(
                intent=Intent.CONTENT_PUBLISH,
                confidence=0.98,
                requires_confirmation=True,
                reason="匹配发布意图模式",
                tool_ids=[]
            )

        # 通用高风险动作词（禁止直接执行）
        high_risk_patterns = ["发布到", "保存到", "创建品牌", "发起追踪"]
        for pattern in high_risk_patterns:
            if pattern in message:
                return IntentResult(
                    intent=Intent.UNSUPPORTED,
                    confidence=0.95,
                    requires_confirmation=True,
                    reason=f"检测到写操作「{pattern}」，需要二次确认",
                    tool_ids=[]
                )

        # P1 写意图识别（标记 requires_confirmation=true，由 Agent 编排生成确认卡）
        write_intent_patterns = [
            (Intent.CONTENT_SAVE_DRAFT, [
                r"保存.*草稿", r"保存为.*草稿", r"存为草稿", r"入库",
            ]),
            (Intent.CITATION_START_TRACKING, [
                # 写动词："追踪/监控/扫描 + 品牌/引用/主题"
                r"(追踪|跟踪|监控|扫描|抓取).*(品牌|引用|主题|词|关键词|内容)",
                r"发起.*引用.*追踪", r"开始.*引用.*追踪",
                r"创建.*引用.*追踪", r"添加.*追踪",
                r"帮我.*(追踪|跟踪|监控)",
            ]),
            (Intent.BRAND_CREATE, [
                r"创建.*品牌.*档案", r"新建.*品牌档案",
            ]),
            (Intent.SCHEMA_GENERATE, [
                r"生成.*schema", r"生成并保存.*结构化数据",
            ]),
            (Intent.CONTENT_PUBLISH, [
                r"一键发布", r"立即发布", r"发布到(公众号|微博|知乎|小红书)",
            ]),
        ]
        for intent, patterns in write_intent_patterns:
            for pattern in patterns:
                if re.search(pattern, message):
                    return IntentResult(
                        intent=intent,
                        confidence=0.95,
                        requires_confirmation=True,
                        reason=f"匹配写意图模式：{intent.value}",
                        tool_ids=[],
                    )

        return None

    def _apply_rule_routing(self, message: str) -> Optional[IntentResult]:
        """应用规则路由"""

        message_lower = message.lower()

        # GEO 查询意图（优先于导航，因为"geo"关键词同时命中两个）
        for pattern in GEO_QUERY_PATTERNS:
            if re.search(pattern, message_lower):
                return IntentResult(
                    intent=Intent.GEO_QUERY,
                    confidence=0.92,
                    entities={},
                    tool_ids=["geo.audit.latest.read@v1"],
                    reason="匹配 GEO 查询模式"
                )

        # SEO Quick-Win 意图
        for pattern in SEO_QUICK_WIN_PATTERNS:
            if re.search(pattern, message_lower):
                return IntentResult(
                    intent=Intent.SEO_QUICK_WIN,
                    confidence=0.90,
                    entities={},
                    tool_ids=["seo.quick_win.read@v1"],
                    reason="匹配 Quick-Win 查询模式"
                )

        # SEO 查询意图
        for pattern in SEO_QUERY_PATTERNS:
            if re.search(pattern, message_lower):
                return IntentResult(
                    intent=Intent.SEO_QUERY,
                    confidence=0.90,
                    entities={},
                    tool_ids=["seo.gsc.performance.read@v1"],
                    reason="匹配 SEO 查询模式"
                )

        # 导航意图
        for pattern in NAVIGATION_PATTERNS:
            if re.search(pattern, message_lower):
                return IntentResult(
                    intent=Intent.PRODUCT_NAVIGATE,
                    confidence=0.90,
                    entities={"target": message},
                    tool_ids=["product.navigate@v1"],
                    reason="匹配导航模式"
                )

        # 内容创作意图
        for pattern in CONTENT_PATTERNS:
            if re.search(pattern, message_lower):
                return IntentResult(
                    intent=Intent.CONTENT_CREATE_PREVIEW,
                    confidence=0.85,
                    entities={"content_topic": message},
                    tool_ids=["content.generate.preview@v1"],
                    reason="匹配内容创作模式"
                )

        # 帮助意图
        for pattern in HELP_PATTERNS:
            if re.search(pattern, message_lower):
                return IntentResult(
                    intent=Intent.GENERAL_HELP,
                    confidence=0.85,
                    entities={},
                    tool_ids=["help.capabilities.read@v1"],
                    reason="匹配帮助模式"
                )

        return None

    async def _apply_llm_routing(self, message: str) -> Optional[IntentResult]:
        """应用 LLM 路由"""

        try:
            from backend.services.ai_model_manager import AIModelManager

            model_manager = AIModelManager()
            await model_manager.initialize()

            if not model_manager.adapters:
                logger.warning("无可用 AI 模型，跳过 LLM 路由")
                return None

            # 构建消息
            messages = [
                {"role": "system", "content": self._llm_router_prompt},
                {"role": "user", "content": message}
            ]

            # 调用模型
            response = await model_manager.chat(
                messages=messages,
                user_id=0,  # 路由不涉及具体用户
                temperature=0.1,
                max_tokens=500,
            )

            content = response.get("content", "") if isinstance(response, dict) else str(response)

            # 解析 JSON
            try:
                # 提取 JSON 部分
                json_match = re.search(r'\{[^{}]*"intent"[^{}]*\}', content, re.DOTALL)
                if json_match:
                    data = json.loads(json_match.group())
                else:
                    data = json.loads(content)

                intent = Intent(data.get("intent", "unsupported"))
                return IntentResult(
                    intent=intent,
                    confidence=float(data.get("confidence", 0)),
                    entities=data.get("entities", {}),
                    tool_ids=data.get("tool_ids", []),
                    requires_clarification=data.get("requires_clarification", False),
                    requires_confirmation=data.get("requires_confirmation", False),
                    reason=data.get("reason", "")
                )
            except json.JSONDecodeError:
                logger.warning(f"LLM 路由 JSON 解析失败: {content[:200]}")
                return None

        except Exception as e:
            logger.warning(f"LLM 路由失败: {e}")
            return None

    def _fallback_routing(self, message: str) -> IntentResult:
        """规则兜底路由"""

        return IntentResult(
            intent=Intent.GENERAL_HELP,
            confidence=0.70,
            entities={},
            tool_ids=["help.capabilities.read@v1"],
            reason="无法明确识别意图，返回能力菜单"
        )
