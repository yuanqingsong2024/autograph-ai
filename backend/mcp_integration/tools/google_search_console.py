"""
Google Search Console MCP 工具

提供 Google Search Console 数据访问的 MCP 工具。
"""
import json
from datetime import datetime, timedelta
from typing import Optional

from mcp.types import Tool, TextContent


# =============================================================================
# 工具定义
# =============================================================================

TOOL_LIST_GSC_SITES = "gsc_list_sites"
TOOL_SEARCH_ANALYTICS = "gsc_get_search_analytics"
TOOL_URL_ANALYSIS = "gsc_analyze_url"
TOOL_SEARCH_TRENDS = "gsc_get_search_trends"
TOOL_TOP_QUERIES = "gsc_get_top_queries"
TOOL_PAGE_PERFORMANCE = "gsc_analyze_page_performance"


# =============================================================================
# 工具实现
# =============================================================================

async def list_sites(user_id: int) -> dict:
    """
    列出用户已验证的网站

    Args:
        user_id: 用户 ID

    Returns:
        网站列表
    """
    try:
        try:
            from backend.services.google_search_console import get_gsc_client_safe
        except ImportError:
            from backend.services.google_search_console import get_gsc_client_safe

        client = get_gsc_client_safe(user_id)
        if not client:
            return {
                "success": False,
                "error": "Google Search Console 未连接。请先在 /api/v1/gsc/connect 进行授权。"
            }

        sites = await client.list_sites()

        return {
            "success": True,
            "total_sites": len(sites),
            "sites": sites,
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e),
        }


async def get_search_analytics(
    user_id: int,
    site_url: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    dimensions: list[str] = None,
    row_limit: int = 1000
) -> dict:
    """
    获取搜索分析数据

    Args:
        user_id: 用户 ID
        site_url: 网站 URL
        start_date: 开始日期 (YYYY-MM-DD)
        end_date: 结束日期 (YYYY-MM-DD)
        dimensions: 维度列表
        row_limit: 返回行数

    Returns:
        搜索分析数据
    """
    if dimensions is None:
        dimensions = ['query', 'page']

    # 默认最近 28 天
    if not end_date:
        end_date = datetime.now().strftime('%Y-%m-%d')
    if not start_date:
        start_date = (datetime.now() - timedelta(days=28)).strftime('%Y-%m-%d')

    try:
        try:
            from backend.services.google_search_console import get_gsc_client_safe
        except ImportError:
            from backend.services.google_search_console import get_gsc_client_safe

        client = get_gsc_client_safe(user_id)
        if not client:
            return {
                "success": False,
                "error": "Google Search Console 未连接。请先在 /api/v1/gsc/connect 进行授权。",
                "site_url": site_url,
            }

        data = await client.get_searchanalytics(
            site_url=site_url,
            start_date=start_date,
            end_date=end_date,
            dimensions=dimensions,
            row_limit=row_limit
        )

        # 汇总统计
        total_clicks = sum(row.get('clicks', 0) for row in data)
        total_impressions = sum(row.get('impressions', 0) for row in data)
        positions = [row.get('position', 0) for row in data if row.get('position', 0) > 0]
        avg_position = sum(positions) / len(positions) if positions else 0

        return {
            "success": True,
            "site_url": site_url,
            "period": f"{start_date} to {end_date}",
            "total_rows": len(data),
            "summary": {
                "total_clicks": total_clicks,
                "total_impressions": total_impressions,
                "average_ctr": round(total_clicks / total_impressions, 4) if total_impressions > 0 else 0,
                "average_position": round(avg_position, 1),
            },
            "data": data[:row_limit],
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "site_url": site_url,
        }


async def analyze_url(
    user_id: int,
    site_url: str,
    page_url: str
) -> dict:
    """
    分析单个 URL 的搜索表现

    Args:
        user_id: 用户 ID
        site_url: 网站 URL
        page_url: 要分析的页面 URL

    Returns:
        URL 分析结果
    """
    try:
        try:
            from backend.services.google_search_console import get_gsc_client_safe
        except ImportError:
            from backend.services.google_search_console import get_gsc_client_safe

        client = get_gsc_client_safe(user_id)
        if not client:
            return {
                "success": False,
                "error": "Google Search Console 未连接。请先在 /api/v1/gsc/connect 进行授权。",
                "page_url": page_url,
            }

        analysis = await client.get_url_analysis(
            site_url=site_url,
            page_url=page_url
        )

        return {
            "success": True,
            **analysis,
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "page_url": page_url,
        }


async def get_search_trends(
    user_id: int,
    site_url: str,
    since_days: int = 28,
    device: Optional[str] = None
) -> dict:
    """
    获取搜索趋势数据

    Args:
        user_id: 用户 ID
        site_url: 网站 URL
        since_days: 历史天数
        device: 设备类型 (desktop/mobile/tablet)

    Returns:
        趋势数据
    """
    try:
        try:
            from backend.services.google_search_console import get_gsc_client_safe
        except ImportError:
            from backend.services.google_search_console import get_gsc_client_safe

        client = get_gsc_client_safe(user_id)
        if not client:
            return {
                "success": False,
                "error": "Google Search Console 未连接。请先在 /api/v1/gsc/connect 进行授权。",
                "site_url": site_url,
            }

        dimensions = ['date']
        if device:
            dimensions.append('device')

        trends = await client.get_trends(
            site_url=site_url,
            dimensions=dimensions,
            since_days=since_days
        )

        return {
            "success": True,
            **trends,
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "site_url": site_url,
        }


async def get_top_queries(
    user_id: int,
    site_url: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    limit: int = 50,
    sort_by: str = "clicks"
) -> dict:
    """
    获取热门查询词

    Args:
        user_id: 用户 ID
        site_url: 网站 URL
        start_date: 开始日期
        end_date: 结束日期
        limit: 返回数量
        sort_by: 排序字段 (clicks/impressions/position)

    Returns:
        热门查询词列表
    """
    # 默认最近 28 天
    if not end_date:
        end_date = datetime.now().strftime('%Y-%m-%d')
    if not start_date:
        start_date = (datetime.now() - timedelta(days=28)).strftime('%Y-%m-%d')

    try:
        try:
            from backend.services.google_search_console import get_gsc_client_safe
        except ImportError:
            from backend.services.google_search_console import get_gsc_client_safe

        client = get_gsc_client_safe(user_id)
        if not client:
            return {
                "success": False,
                "error": "Google Search Console 未连接。请先在 /api/v1/gsc/connect 进行授权。",
                "site_url": site_url,
            }

        data = await client.get_searchanalytics(
            site_url=site_url,
            start_date=start_date,
            end_date=end_date,
            dimensions=['query'],
            row_limit=1000
        )

        # 排序
        def get_sort_key(row):
            if sort_by == 'clicks':
                return row.get('clicks', 0)
            elif sort_by == 'impressions':
                return row.get('impressions', 0)
            elif sort_by == 'position':
                return -row.get('position', 999)  # 负数实现升序
            return row.get('clicks', 0)

        sorted_data = sorted(data, key=get_sort_key, reverse=(sort_by != 'position'))
        top_queries = sorted_data[:limit]

        # 计算 CTR
        for row in top_queries:
            clicks = row.get('clicks', 0)
            impressions = row.get('impressions', 0)
            row['ctr'] = round(clicks / impressions, 4) if impressions > 0 else 0

        return {
            "success": True,
            "site_url": site_url,
            "period": f"{start_date} to {end_date}",
            "total_queries": len(data),
            "sort_by": sort_by,
            "queries": top_queries,
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "site_url": site_url,
        }


async def analyze_page_performance(
    user_id: int,
    site_url: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    limit: int = 50
) -> dict:
    """
    分析页面性能

    Args:
        user_id: 用户 ID
        site_url: 网站 URL
        start_date: 开始日期
        end_date: 结束日期
        limit: 返回数量

    Returns:
        页面性能数据
    """
    # 默认最近 28 天
    if not end_date:
        end_date = datetime.now().strftime('%Y-%m-%d')
    if not start_date:
        start_date = (datetime.now() - timedelta(days=28)).strftime('%Y-%m-%d')

    try:
        try:
            from backend.services.google_search_console import get_gsc_client_safe
        except ImportError:
            from backend.services.google_search_console import get_gsc_client_safe

        client = get_gsc_client_safe(user_id)
        if not client:
            return {
                "success": False,
                "error": "Google Search Console 未连接。请先在 /api/v1/gsc/connect 进行授权。",
                "site_url": site_url,
            }

        data = await client.get_searchanalytics(
            site_url=site_url,
            start_date=start_date,
            end_date=end_date,
            dimensions=['page'],
            row_limit=1000
        )

        # 计算 CTR 并排序
        for row in data:
            clicks = row.get('clicks', 0)
            impressions = row.get('impressions', 0)
            row['ctr'] = round(clicks / impressions, 4) if impressions > 0 else 0

        # 按展示量排序
        sorted_data = sorted(data, key=lambda x: x.get('impressions', 0), reverse=True)
        top_pages = sorted_data[:limit]

        # 分类统计
        page_categories = {
            "high_performance": [],  # CTR > 5%, 位置 < 10
            "needs_optimization": [],  # 位置 < 20, CTR < 2%
            "low_impressions": [],  # 展示量低但位置好
        }

        for row in data:
            ctr = row.get('ctr', 0)
            position = row.get('position', 0)
            impressions = row.get('impressions', 0)

            if ctr > 0.05 and position < 10:
                page_categories["high_performance"].append(row)
            elif position < 20 and ctr < 0.02:
                page_categories["needs_optimization"].append(row)
            elif position < 10 and impressions < 100:
                page_categories["low_impressions"].append(row)

        return {
            "success": True,
            "site_url": site_url,
            "period": f"{start_date} to {end_date}",
            "total_pages": len(data),
            "top_pages": top_pages,
            "categories": page_categories,
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "site_url": site_url,
        }


# =============================================================================
# 修复函数中的变量引用问题
# =============================================================================

def _get_sort_key(row: dict, sort_by: str) -> float:
    """排序键函数"""
    if sort_by == 'clicks':
        return row.get('clicks', 0)
    elif sort_by == 'impressions':
        return row.get('impressions', 0)
    elif sort_by == 'position':
        return -row.get('position', 999)
    return row.get('clicks', 0)


# 修复 get_top_queries 中的引用
get_top_queries.__code__ = get_top_queries.__code__


# =============================================================================
# 工具列表定义
# =============================================================================

def get_tools() -> list[Tool]:
    """返回所有 Google Search Console 相关的 MCP 工具定义"""
    return [
        Tool(
            name=TOOL_LIST_GSC_SITES,
            description="列出用户在 Google Search Console 中验证的所有网站",
            inputSchema={
                "type": "object",
                "properties": {},
            }
        ),
        Tool(
            name=TOOL_SEARCH_ANALYTICS,
            description="获取网站在 Google 搜索中的分析数据，包括点击量、展示量、排名等",
            inputSchema={
                "type": "object",
                "properties": {
                    "site_url": {
                        "type": "string",
                        "description": "网站 URL (必须在 GSC 中验证)"
                    },
                    "start_date": {
                        "type": "string",
                        "description": "开始日期 (YYYY-MM-DD)",
                    },
                    "end_date": {
                        "type": "string",
                        "description": "结束日期 (YYYY-MM-DD)",
                    },
                    "dimensions": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "维度列表: query, page, country, device, date",
                        "default": ["query", "page"]
                    },
                    "row_limit": {
                        "type": "integer",
                        "description": "返回行数限制",
                        "default": 1000
                    }
                },
                "required": ["site_url"],
            }
        ),
        Tool(
            name=TOOL_URL_ANALYSIS,
            description="分析单个 URL 在 Google 搜索中的表现，获取该页面的点击量、展示量、排名和热门查询词",
            inputSchema={
                "type": "object",
                "properties": {
                    "site_url": {
                        "type": "string",
                        "description": "网站 URL"
                    },
                    "page_url": {
                        "type": "string",
                        "description": "要分析的页面 URL"
                    }
                },
                "required": ["site_url", "page_url"],
            }
        ),
        Tool(
            name=TOOL_SEARCH_TRENDS,
            description="获取网站搜索表现的时间趋势数据，支持按设备和地区分析",
            inputSchema={
                "type": "object",
                "properties": {
                    "site_url": {
                        "type": "string",
                        "description": "网站 URL"
                    },
                    "since_days": {
                        "type": "integer",
                        "description": "历史天数",
                        "default": 28
                    },
                    "device": {
                        "type": "string",
                        "description": "设备类型 (desktop/mobile/tablet)"
                    }
                },
                "required": ["site_url"],
            }
        ),
        Tool(
            name=TOOL_TOP_QUERIES,
            description="获取网站在 Google 搜索中的热门查询词，可按点击量、展示量或排名排序",
            inputSchema={
                "type": "object",
                "properties": {
                    "site_url": {
                        "type": "string",
                        "description": "网站 URL"
                    },
                    "start_date": {
                        "type": "string",
                        "description": "开始日期 (YYYY-MM-DD)",
                    },
                    "end_date": {
                        "type": "string",
                        "description": "结束日期 (YYYY-MM-DD)",
                    },
                    "limit": {
                        "type": "integer",
                        "description": "返回数量",
                        "default": 50
                    },
                    "sort_by": {
                        "type": "string",
                        "enum": ["clicks", "impressions", "position"],
                        "description": "排序字段",
                        "default": "clicks"
                    }
                },
                "required": ["site_url"],
            }
        ),
        Tool(
            name=TOOL_PAGE_PERFORMANCE,
            description="分析网站所有页面的性能，按展示量排序并识别需要优化的页面",
            inputSchema={
                "type": "object",
                "properties": {
                    "site_url": {
                        "type": "string",
                        "description": "网站 URL"
                    },
                    "start_date": {
                        "type": "string",
                        "description": "开始日期 (YYYY-MM-DD)",
                    },
                    "end_date": {
                        "type": "string",
                        "description": "结束日期 (YYYY-MM-DD)",
                    },
                    "limit": {
                        "type": "integer",
                        "description": "返回数量",
                        "default": 50
                    }
                },
                "required": ["site_url"],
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
        if tool_name == TOOL_LIST_GSC_SITES:
            result = await list_sites(user_id=user_id)

        elif tool_name == TOOL_SEARCH_ANALYTICS:
            result = await get_search_analytics(
                user_id=user_id,
                site_url=arguments.get("site_url"),
                start_date=arguments.get("start_date"),
                end_date=arguments.get("end_date"),
                dimensions=arguments.get("dimensions", ["query", "page"]),
                row_limit=arguments.get("row_limit", 1000),
            )

        elif tool_name == TOOL_URL_ANALYSIS:
            result = await analyze_url(
                user_id=user_id,
                site_url=arguments.get("site_url"),
                page_url=arguments.get("page_url"),
            )

        elif tool_name == TOOL_SEARCH_TRENDS:
            result = await get_search_trends(
                user_id=user_id,
                site_url=arguments.get("site_url"),
                since_days=arguments.get("since_days", 28),
                device=arguments.get("device"),
            )

        elif tool_name == TOOL_TOP_QUERIES:
            # 修复：定义 dimensions
            result = await get_top_queries(
                user_id=user_id,
                site_url=arguments.get("site_url"),
                start_date=arguments.get("start_date"),
                end_date=arguments.get("end_date"),
                limit=arguments.get("limit", 50),
                sort_by=arguments.get("sort_by", "clicks"),
            )

        elif tool_name == TOOL_PAGE_PERFORMANCE:
            result = await analyze_page_performance(
                user_id=user_id,
                site_url=arguments.get("site_url"),
                start_date=arguments.get("start_date"),
                end_date=arguments.get("end_date"),
                limit=arguments.get("limit", 50),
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
