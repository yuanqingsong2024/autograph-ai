"""
网站审计 MCP 工具

提供网站技术 SEO 审计、页面速度分析等 MCP 工具。
"""
import json
from typing import Optional

from mcp.types import Tool, TextContent


# =============================================================================
# 工具定义
# =============================================================================

TOOL_AUDIT_SITE = "seo_audit_site"
TOOL_TECHNICAL_SEO = "seo_check_technical_seo"
TOOL_PAGE_SPEED = "seo_analyze_page_speed"


# =============================================================================
# 工具实现
# =============================================================================

async def audit_site(
    user_id: int,
    url: str,
    audit_type: str = "comprehensive"
) -> dict:
    """
    网站审计

    对网站进行全面的 SEO 审计。

    Args:
        user_id: 用户 ID
        url: 网站 URL
        audit_type: 审计类型 (comprehensive/quick/technical)

    Returns:
        审计结果
    """
    try:
        from backend.services.technical_seo_service import TechnicalSeoService

        service = TechnicalSeoService()
        result = await service.audit_site(
            url=url,
            audit_type=audit_type,
        )

        return {
            "success": True,
            "url": url,
            "audit_type": audit_type,
            "score": result.get("score", 0),
            "issues": result.get("issues", []),
            "recommendations": result.get("recommendations", []),
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "url": url,
        }


async def check_technical_seo(
    user_id: int,
    url: str
) -> dict:
    """
    技术 SEO 检查

    检查网站的技术 SEO 要素。

    Args:
        user_id: 用户 ID
        url: 网站 URL

    Returns:
        技术 SEO 检查结果
    """
    try:
        from backend.services.technical_seo_service import TechnicalSeoService

        service = TechnicalSeoService()
        result = await service.check_technical_seo(url=url)

        return {
            "success": True,
            "url": url,
            "checks": result,
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "url": url,
        }


async def analyze_page_speed(
    user_id: int,
    url: str,
    device: str = "desktop"
) -> dict:
    """
    页面速度分析

    分析网站的页面加载速度性能。

    Args:
        user_id: 用户 ID
        url: 网站 URL
        device: 设备类型 (desktop/mobile)

    Returns:
        页面速度分析结果
    """
    try:
        from backend.services.technical_seo_service import TechnicalSeoService

        service = TechnicalSeoService()
        result = await service.analyze_page_speed(url=url, device=device)

        return {
            "success": True,
            "url": url,
            "device": device,
            "performance_score": result.get("score", 0),
            "metrics": result.get("metrics", {}),
            "recommendations": result.get("recommendations", []),
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "url": url,
        }


# =============================================================================
# 工具列表定义
# =============================================================================

def get_tools() -> list[Tool]:
    """返回所有网站审计相关的 MCP 工具定义"""
    return [
        Tool(
            name=TOOL_AUDIT_SITE,
            description="对网站进行全面的 SEO 审计，包括页面优化、技术 SEO、反向链接等",
            inputSchema={
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "网站 URL"
                    },
                    "audit_type": {
                        "type": "string",
                        "enum": ["comprehensive", "quick", "technical"],
                        "description": "审计类型",
                        "default": "comprehensive"
                    }
                },
                "required": ["url"],
            }
        ),
        Tool(
            name=TOOL_TECHNICAL_SEO,
            description="检查网站的技术 SEO 要素，包括 robots.txt、sitemap、移动端适配、结构化数据等",
            inputSchema={
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "网站 URL"
                    }
                },
                "required": ["url"],
            }
        ),
        Tool(
            name=TOOL_PAGE_SPEED,
            description="分析网站的页面加载速度性能，包括 LCP、FID、CLS 等指标",
            inputSchema={
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "网站 URL"
                    },
                    "device": {
                        "type": "string",
                        "enum": ["desktop", "mobile"],
                        "description": "设备类型",
                        "default": "desktop"
                    }
                },
                "required": ["url"],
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
        if tool_name == TOOL_AUDIT_SITE:
            result = await audit_site(
                user_id=user_id,
                url=arguments.get("url"),
                audit_type=arguments.get("audit_type", "comprehensive"),
            )

        elif tool_name == TOOL_TECHNICAL_SEO:
            result = await check_technical_seo(
                user_id=user_id,
                url=arguments.get("url"),
            )

        elif tool_name == TOOL_PAGE_SPEED:
            result = await analyze_page_speed(
                user_id=user_id,
                url=arguments.get("url"),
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
