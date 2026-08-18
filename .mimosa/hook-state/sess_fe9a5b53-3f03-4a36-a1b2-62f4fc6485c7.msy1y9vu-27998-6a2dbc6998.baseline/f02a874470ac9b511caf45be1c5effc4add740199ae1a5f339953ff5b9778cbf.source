"""
竞争对手分析 MCP 工具

提供竞争对手发现、对比分析、反向链接分析等 MCP 工具。
"""
import json
from typing import Optional

from mcp.types import Tool, TextContent


# =============================================================================
# 工具定义
# =============================================================================

TOOL_DISCOVER_COMPETITORS = "seo_discover_competitors"
TOOL_COMPARE_SITES = "seo_compare_sites"
TOOL_ANALYZE_BACKLINKS = "seo_analyze_backlinks"
TOOL_CONTENT_GAPS = "seo_find_content_gaps"


# =============================================================================
# 工具实现
# =============================================================================

async def discover_competitors(
    user_id: int,
    url: str,
    keywords: list[str],
    max_competitors: int = 10
) -> dict:
    """
    发现竞争对手

    基于关键词搜索结果发现竞争对手网站。

    Args:
        user_id: 用户 ID
        url: 目标网站 URL
        keywords: 核心关键词列表
        max_competitors: 最大竞争对手数量

    Returns:
        竞争对手列表
    """
    try:
        from backend.services.competitor_analysis_service import CompetitorAnalysisService

        service = CompetitorAnalysisService()
        competitors = await service.discover_competitors(
            url=url,
            keywords=keywords,
            max_competitors=max_competitors,
        )

        return {
            "success": True,
            "target_url": url,
            "total_competitors": len(competitors),
            "competitors": competitors,
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "target_url": url,
        }


async def compare_sites(
    user_id: int,
    target_url: str,
    competitor_urls: list[str]
) -> dict:
    """
    网站对比分析

    对比目标网站与竞争对手的 SEO 指标。

    Args:
        user_id: 用户 ID
        target_url: 目标网站 URL
        competitor_urls: 竞争对手 URL 列表

    Returns:
        对比分析结果
    """
    try:
        from backend.services.competitor_analysis_service import CompetitorAnalysisService

        service = CompetitorAnalysisService()
        comparison = await service.compare_sites(
            target_url=target_url,
            competitor_urls=competitor_urls,
        )

        return {
            "success": True,
            "target_url": target_url,
            "competitor_count": len(competitor_urls),
            "comparison": comparison,
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e),
        }


async def analyze_backlinks(
    user_id: int,
    url: str
) -> dict:
    """
    分析反向链接

    分析指定网站的反向链接情况。

    Args:
        user_id: 用户 ID
        url: 要分析的 URL

    Returns:
        反向链接分析结果
    """
    try:
        from backend.services.competitor_analysis_service import CompetitorAnalysisService

        service = CompetitorAnalysisService()
        backlinks = await service.analyze_backlinks(url=url)

        return {
            "success": True,
            "url": url,
            "backlinks": backlinks,
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "url": url,
        }


async def find_content_gaps(
    user_id: int,
    target_url: str,
    competitor_urls: list[str]
) -> dict:
    """
    查找内容差距

    找出竞争对手有但目标网站没有的内容主题。

    Args:
        user_id: 用户 ID
        target_url: 目标网站 URL
        competitor_urls: 竞争对手 URL 列表

    Returns:
        内容差距分析结果
    """
    try:
        from backend.services.competitor_analysis_service import CompetitorAnalysisService

        service = CompetitorAnalysisService()
        gaps = await service.find_content_gaps(
            target_url=target_url,
            competitor_urls=competitor_urls,
        )

        return {
            "success": True,
            "target_url": target_url,
            "competitor_count": len(competitor_urls),
            "gaps": gaps,
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e),
        }


# =============================================================================
# 工具列表定义
# =============================================================================

def get_tools() -> list[Tool]:
    """返回所有竞争对手分析相关的 MCP 工具定义"""
    return [
        Tool(
            name=TOOL_DISCOVER_COMPETITORS,
            description="基于关键词搜索结果发现竞争对手网站，了解市场格局",
            inputSchema={
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "目标网站 URL"
                    },
                    "keywords": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "核心关键词列表"
                    },
                    "max_competitors": {
                        "type": "integer",
                        "description": "最大竞争对手数量",
                        "default": 10
                    }
                },
                "required": ["url", "keywords"],
            }
        ),
        Tool(
            name=TOOL_COMPARE_SITES,
            description="对比目标网站与竞争对手的 SEO 指标，包括域名权重、流量、关键词数量等",
            inputSchema={
                "type": "object",
                "properties": {
                    "target_url": {
                        "type": "string",
                        "description": "目标网站 URL"
                    },
                    "competitor_urls": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "竞争对手 URL 列表"
                    }
                },
                "required": ["target_url", "competitor_urls"],
            }
        ),
        Tool(
            name=TOOL_ANALYZE_BACKLINKS,
            description="分析网站的反向链接情况，包括链接数量、来源域名、质量评分等",
            inputSchema={
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "要分析的 URL"
                    }
                },
                "required": ["url"],
            }
        ),
        Tool(
            name=TOOL_CONTENT_GAPS,
            description="找出竞争对手有但目标网站没有的内容主题，帮助发现内容机会",
            inputSchema={
                "type": "object",
                "properties": {
                    "target_url": {
                        "type": "string",
                        "description": "目标网站 URL"
                    },
                    "competitor_urls": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "竞争对手 URL 列表"
                    }
                },
                "required": ["target_url", "competitor_urls"],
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
        if tool_name == TOOL_DISCOVER_COMPETITORS:
            result = await discover_competitors(
                user_id=user_id,
                url=arguments.get("url"),
                keywords=arguments.get("keywords", []),
                max_competitors=arguments.get("max_competitors", 10),
            )

        elif tool_name == TOOL_COMPARE_SITES:
            result = await compare_sites(
                user_id=user_id,
                target_url=arguments.get("target_url"),
                competitor_urls=arguments.get("competitor_urls", []),
            )

        elif tool_name == TOOL_ANALYZE_BACKLINKS:
            result = await analyze_backlinks(
                user_id=user_id,
                url=arguments.get("url"),
            )

        elif tool_name == TOOL_CONTENT_GAPS:
            result = await find_content_gaps(
                user_id=user_id,
                target_url=arguments.get("target_url"),
                competitor_urls=arguments.get("competitor_urls", []),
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
