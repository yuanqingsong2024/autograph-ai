"""
关键词研究 MCP 工具

提供关键词挖掘、难度分析、分组等 MCP 工具。
"""
import json
from typing import Optional

from mcp.types import Tool, TextContent


# =============================================================================
# 工具定义
# =============================================================================

TOOL_EXPAND_KEYWORDS = "seo_expand_keywords"
TOOL_KEYWORD_DIFFICULTY = "seo_analyze_keyword_difficulty"
TOOL_GROUP_KEYWORDS = "seo_group_keywords"
TOOL_KEYWORD_SUGGESTIONS = "seo_get_keyword_suggestions"


# =============================================================================
# 工具实现
# =============================================================================

async def expand_keywords(
    user_id: int,
    seed_keyword: str,
    max_results: int = 50,
    language: str = "zh"
) -> dict:
    """
    基于种子关键词扩展相关关键词

    Args:
        user_id: 用户 ID
        seed_keyword: 种子关键词
        max_results: 最大返回数量
        language: 语言代码

    Returns:
        扩展后的关键词列表
    """
    try:
        from backend.services.keyword_research_service import KeywordResearchService

        service = KeywordResearchService()
        keywords = await service.expand_keywords(
            seed_keyword=seed_keyword,
            max_results=max_results,
            language=language,
        )

        return {
            "success": True,
            "seed_keyword": seed_keyword,
            "total_count": len(keywords),
            "keywords": keywords,
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "seed_keyword": seed_keyword,
        }


async def analyze_keyword_difficulty(
    user_id: int,
    keyword: str,
    target_url: Optional[str] = None
) -> dict:
    """
    分析关键词难度

    Args:
        user_id: 用户 ID
        keyword: 关键词
        target_url: 目标 URL（可选，用于竞争度分析）

    Returns:
        关键词难度分析结果
    """
    try:
        from backend.services.keyword_research_service import KeywordResearchService

        service = KeywordResearchService()
        difficulty = await service.analyze_difficulty(
            keyword=keyword,
            target_url=target_url,
        )

        return {
            "success": True,
            "keyword": keyword,
            "difficulty_score": difficulty.get("difficulty", 0),
            "difficulty_level": difficulty.get("level", "unknown"),
            "search_volume": difficulty.get("search_volume", 0),
            "cpc": difficulty.get("cpc", 0),
            "competition": difficulty.get("competition", "unknown"),
            "target_url": target_url,
            "recommendations": difficulty.get("recommendations", []),
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "keyword": keyword,
        }


async def group_keywords(
    user_id: int,
    keywords: list[str],
    strategy: str = "semantic"
) -> dict:
    """
    将关键词分组

    Args:
        user_id: 用户 ID
        keywords: 关键词列表
        strategy: 分组策略 (semantic/intent/topic)

    Returns:
        分组结果
    """
    try:
        from backend.services.keyword_research_service import KeywordResearchService

        service = KeywordResearchService()
        groups = await service.group_keywords(
            keywords=keywords,
            strategy=strategy,
        )

        return {
            "success": True,
            "strategy": strategy,
            "total_keywords": len(keywords),
            "total_groups": len(groups.get("groups", [])),
            "groups": groups,
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e),
        }


async def get_keyword_suggestions(
    user_id: int,
    seed_keyword: str,
    max_results: int = 20
) -> dict:
    """
    获取关键词建议（包括问答、相关搜索等）

    Args:
        user_id: 用户 ID
        seed_keyword: 种子关键词
        max_results: 最大返回数量

    Returns:
        关键词建议
    """
    try:
        from backend.services.keyword_research_service import KeywordResearchService

        service = KeywordResearchService()
        suggestions = await service.get_suggestions(
            seed_keyword=seed_keyword,
            max_results=max_results,
        )

        return {
            "success": True,
            "seed_keyword": seed_keyword,
            "total_count": len(suggestions),
            "suggestions": suggestions,
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "seed_keyword": seed_keyword,
        }


# =============================================================================
# 工具列表定义
# =============================================================================

def get_tools() -> list[Tool]:
    """返回所有关键词研究相关的 MCP 工具定义"""
    return [
        Tool(
            name=TOOL_EXPAND_KEYWORDS,
            description="基于种子关键词扩展相关关键词、长尾词、问答词等，用于关键词研究和内容规划",
            inputSchema={
                "type": "object",
                "properties": {
                    "seed_keyword": {
                        "type": "string",
                        "description": "种子关键词"
                    },
                    "max_results": {
                        "type": "integer",
                        "description": "最大返回数量",
                        "default": 50
                    },
                    "language": {
                        "type": "string",
                        "description": "语言代码 (zh/en)",
                        "default": "zh"
                    }
                },
                "required": ["seed_keyword"],
            }
        ),
        Tool(
            name=TOOL_KEYWORD_DIFFICULTY,
            description="分析关键词的SEO难度，包括搜索量、竞争度、CPC等指标",
            inputSchema={
                "type": "object",
                "properties": {
                    "keyword": {
                        "type": "string",
                        "description": "要分析的关键词"
                    },
                    "target_url": {
                        "type": "string",
                        "description": "目标URL（可选，用于竞争度分析）"
                    }
                },
                "required": ["keyword"],
            }
        ),
        Tool(
            name=TOOL_GROUP_KEYWORDS,
            description="将关键词列表按语义、搜索意图或主题分组",
            inputSchema={
                "type": "object",
                "properties": {
                    "keywords": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "关键词列表"
                    },
                    "strategy": {
                        "type": "string",
                        "enum": ["semantic", "intent", "topic"],
                        "description": "分组策略",
                        "default": "semantic"
                    }
                },
                "required": ["keywords"],
            }
        ),
        Tool(
            name=TOOL_KEYWORD_SUGGESTIONS,
            description="获取关键词的建议，包括相关搜索、问答等",
            inputSchema={
                "type": "object",
                "properties": {
                    "seed_keyword": {
                        "type": "string",
                        "description": "种子关键词"
                    },
                    "max_results": {
                        "type": "integer",
                        "description": "最大返回数量",
                        "default": 20
                    }
                },
                "required": ["seed_keyword"],
            }
        ),
    ]


# =============================================================================
# 工具执行
# =============================================================================

async def execute_tool(
    tool_name: str,
    arguments: dict,
    user_id: int
) -> list[TextContent]:
    """
    执行指定的 MCP 工具

    Args:
        tool_name: 工具名称
        arguments: 工具参数
        user_id: 用户 ID

    Returns:
        工具执行结果
    """
    try:
        if tool_name == TOOL_EXPAND_KEYWORDS:
            result = await expand_keywords(
                user_id=user_id,
                seed_keyword=arguments.get("seed_keyword"),
                max_results=arguments.get("max_results", 50),
                language=arguments.get("language", "zh"),
            )

        elif tool_name == TOOL_KEYWORD_DIFFICULTY:
            result = await analyze_keyword_difficulty(
                user_id=user_id,
                keyword=arguments.get("keyword"),
                target_url=arguments.get("target_url"),
            )

        elif tool_name == TOOL_GROUP_KEYWORDS:
            result = await group_keywords(
                user_id=user_id,
                keywords=arguments.get("keywords", []),
                strategy=arguments.get("strategy", "semantic"),
            )

        elif tool_name == TOOL_KEYWORD_SUGGESTIONS:
            result = await get_keyword_suggestions(
                user_id=user_id,
                seed_keyword=arguments.get("seed_keyword"),
                max_results=arguments.get("max_results", 20),
            )

        else:
            result = {
                "success": False,
                "error": f"Unknown tool: {tool_name}"
            }

        return [TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]

    except Exception as e:
        return [TextContent(
            type="text",
            text=json.dumps({
                "success": False,
                "error": str(e),
                "tool": tool_name,
            }, ensure_ascii=False, indent=2)
        )]
