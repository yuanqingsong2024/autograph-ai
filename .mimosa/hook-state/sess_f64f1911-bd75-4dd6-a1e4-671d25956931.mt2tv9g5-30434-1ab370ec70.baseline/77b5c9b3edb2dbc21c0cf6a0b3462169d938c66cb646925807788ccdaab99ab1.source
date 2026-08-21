"""
排名追踪 MCP 工具

提供关键词排名追踪相关的 MCP 工具。
"""
import json
from typing import Any, Optional

from mcp.types import Tool, TextContent
from mcp.server import Server
from mcp.server.stdio import stdio_server

from backend.services.rank_tracking_service import RankTrackingService
from backend.mcp_integration.auth import get_mcp_auth


# =============================================================================
# 工具定义
# =============================================================================

TOOL_GET_CONFIGS = "seo_get_rank_tracking_configs"
TOOL_GET_RANKINGS = "seo_get_keyword_rankings"
TOOL_GET_TRENDS = "seo_get_ranking_trends"
TOOL_TRACK_RANK = "seo_track_keyword_rank"


# =============================================================================
# 工具实现
# =============================================================================

async def get_rank_tracking_configs(user_id: int) -> dict:
    """
    获取用户的排名追踪配置列表

    Args:
        user_id: 用户 ID

    Returns:
        配置列表
    """
    service = RankTrackingService(user_id)
    configs = await service.get_configs()

    return {
        "success": True,
        "configs": [
            {
                "id": config.id,
                "name": config.name or config.domain,
                "domain": config.domain,
                "is_active": config.is_active,
                "keyword_count": len(config.keywords) if hasattr(config, 'keywords') else 0,
                "location": config.location_name or config.location_code,
                "language": config.language_code,
                "schedule": config.schedule_interval,
            }
            for config in configs
        ]
    }


async def get_keyword_rankings(
    user_id: int,
    config_id: int,
    device: str = "desktop",
    limit: int = 100
) -> dict:
    """
    获取关键词排名结果

    Args:
        user_id: 用户 ID
        config_id: 配置 ID
        device: 设备类型 (desktop/mobile)
        limit: 返回结果数量限制

    Returns:
        关键词排名数据
    """
    service = RankTrackingService(user_id)
    results = await service.get_results(config_id, device)

    # 格式化结果
    rankings = []
    for result in results[:limit]:
        rankings.append({
            "keyword": result.get("keyword", ""),
            "position": result.get("position", 0),
            "previous_position": result.get("previous_position"),
            "change": result.get("position_change", 0),
            "url": result.get("url", ""),
            "device": device,
            "search_volume": result.get("search_volume", 0),
        })

    return {
        "success": True,
        "config_id": config_id,
        "device": device,
        "total_count": len(rankings),
        "rankings": rankings,
    }


async def get_ranking_trends(
    user_id: int,
    config_id: int,
    device: str = "desktop",
    since_days: int = 30
) -> dict:
    """
    获取排名趋势数据

    Args:
        user_id: 用户 ID
        config_id: 配置 ID
        device: 设备类型
        since_days: 历史天数 (7-365)

    Returns:
        排名趋势数据
    """
    service = RankTrackingService(user_id)
    trends = await service.get_trends(config_id, device, since_days)

    return {
        "success": True,
        "config_id": config_id,
        "device": device,
        "since_days": since_days,
        "trends": trends,
    }


async def track_keyword_rank(
    user_id: int,
    keyword: str,
    domain: str,
    location: str = "zh-CN",
    language: str = "zh",
    device: str = "desktop"
) -> dict:
    """
    追踪单个关键词在指定域名的排名

    Args:
        user_id: 用户 ID
        keyword: 关键词
        domain: 目标域名
        location: 地理位置代码
        language: 语言代码
        device: 设备类型

    Returns:
        排名结果
    """
    service = RankTrackingService(user_id)

    # 使用 DataForSEO API 获取排名
    result = await service.check_single_keyword(
        keyword=keyword,
        domain=domain,
        location_code=location,
        language_code=language,
        device=device,
    )

    return {
        "success": True,
        "keyword": keyword,
        "domain": domain,
        "location": location,
        "language": language,
        "device": device,
        "position": result.get("position", 0),
        "previous_position": result.get("previous_position"),
        "change": result.get("position_change", 0),
        "url": result.get("url", ""),
        "serp_features": result.get("serp_features", []),
    }


# =============================================================================
# 工具列表定义
# =============================================================================

def get_tools() -> list[Tool]:
    """返回所有排名追踪相关的 MCP 工具定义"""
    return [
        Tool(
            name=TOOL_GET_CONFIGS,
            description="获取用户的所有排名追踪配置列表，包括域名、关键词数量、调度设置等信息",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": [],
            }
        ),
        Tool(
            name=TOOL_GET_RANKINGS,
            description="获取指定配置的关键词排名结果，包括当前排名、变化趋势、URL 等信息",
            inputSchema={
                "type": "object",
                "properties": {
                    "config_id": {
                        "type": "integer",
                        "description": "排名追踪配置 ID"
                    },
                    "device": {
                        "type": "string",
                        "enum": ["desktop", "mobile"],
                        "description": "设备类型 (desktop/mobile)",
                        "default": "desktop"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "返回结果数量限制",
                        "default": 100
                    }
                },
                "required": ["config_id"],
            }
        ),
        Tool(
            name=TOOL_GET_TRENDS,
            description="获取关键词排名的历史趋势数据，用于分析排名变化规律",
            inputSchema={
                "type": "object",
                "properties": {
                    "config_id": {
                        "type": "integer",
                        "description": "排名追踪配置 ID"
                    },
                    "device": {
                        "type": "string",
                        "enum": ["desktop", "mobile"],
                        "description": "设备类型",
                        "default": "desktop"
                    },
                    "since_days": {
                        "type": "integer",
                        "description": "历史天数 (7-365)",
                        "default": 30
                    }
                },
                "required": ["config_id"],
            }
        ),
        Tool(
            name=TOOL_TRACK_RANK,
            description="追踪单个关键词在指定域名的排名，可指定地理位置和设备",
            inputSchema={
                "type": "object",
                "properties": {
                    "keyword": {
                        "type": "string",
                        "description": "要追踪的关键词"
                    },
                    "domain": {
                        "type": "string",
                        "description": "目标域名 (如: example.com)"
                    },
                    "location": {
                        "type": "string",
                        "description": "地理位置代码",
                        "default": "zh-CN"
                    },
                    "language": {
                        "type": "string",
                        "description": "语言代码",
                        "default": "zh"
                    },
                    "device": {
                        "type": "string",
                        "enum": ["desktop", "mobile"],
                        "description": "设备类型",
                        "default": "desktop"
                    }
                },
                "required": ["keyword", "domain"],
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
        if tool_name == TOOL_GET_CONFIGS:
            result = await get_rank_tracking_configs(user_id)

        elif tool_name == TOOL_GET_RANKINGS:
            result = await get_keyword_rankings(
                user_id=user_id,
                config_id=arguments.get("config_id"),
                device=arguments.get("device", "desktop"),
                limit=arguments.get("limit", 100),
            )

        elif tool_name == TOOL_GET_TRENDS:
            result = await get_ranking_trends(
                user_id=user_id,
                config_id=arguments.get("config_id"),
                device=arguments.get("device", "desktop"),
                since_days=arguments.get("since_days", 30),
            )

        elif tool_name == TOOL_TRACK_RANK:
            result = await track_keyword_rank(
                user_id=user_id,
                keyword=arguments.get("keyword"),
                domain=arguments.get("domain"),
                location=arguments.get("location", "zh-CN"),
                language=arguments.get("language", "zh"),
                device=arguments.get("device", "desktop"),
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
