"""
MCP 兼容 SEO API 服务

提供 MCP 协议兼容的 HTTP API，支持 Claude、Cursor 等 AI 工具接入。

注意：这是一个简化实现，完整的 MCP 服务器需要：
1. MCP SDK 集成
2. OAuth 2.1 动态客户端注册
3. WebSocket/Streamable HTTP 传输层
"""
from __future__ import annotations

import json
from datetime import datetime, date, timedelta
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Query, HTTPException, Request
from pydantic import BaseModel, Field

try:
    from backend.middleware.auth_middleware import get_current_user
except ImportError:
    from middleware.auth_middleware import get_current_user

try:
    from backend.services.google_search_console import GoogleSearchConsoleClient
    from backend.services.quick_win_detector import QuickWinDetector
    from backend.services.traffic_alert_detector import TrafficAlertDetector
    from backend.services.seo_chatbot import SEOChatbot
    from backend.services.gsc_data_store import GSCDataStore
except ImportError:
    from services.google_search_console import GoogleSearchConsoleClient
    from services.quick_win_detector import QuickWinDetector
    from services.traffic_alert_detector import TrafficAlertDetector
    from services.seo_chatbot import SEOChatbot
    from services.gsc_data_store import GSCDataStore

# 尝试导入 SDK 分析器
try:
    from autograph_content_sdk.analyzers.geo_citability import GEOCitabilityScorer
except ImportError:
    GEOCitabilityScorer = None

router = APIRouter(prefix="/api/v1/mcp", tags=["MCP 兼容接口"])


# =============================================================================
# MCP 协议类型定义
# =============================================================================

class MCPRequest(BaseModel):
    """MCP JSON-RPC 请求格式"""
    jsonrpc: str = "2.0"
    id: Optional[str] = None
    method: str
    params: Optional[Dict[str, Any]] = None


class MCPResponse(BaseModel):
    """MCP JSON-RPC 响应格式"""
    jsonrpc: str = "2.0"
    id: Optional[str] = None
    result: Optional[Any] = None
    error: Optional[Dict[str, Any]] = None


# =============================================================================
# MCP 工具定义
# =============================================================================

# MCP 工具列表（供客户端发现）
MCP_TOOLS = [
    {
        "name": "seo_list_properties",
        "description": "列出用户有权访问的所有 GSC 属性",
        "inputSchema": {
            "type": "object",
            "properties": {}
        }
    },
    {
        "name": "seo_performance",
        "description": "获取搜索性能数据（点击、展示、CTR、排名）",
        "inputSchema": {
            "type": "object",
            "properties": {
                "site_url": {"type": "string", "description": "GSC 属性 URL"},
                "start_date": {"type": "string", "description": "开始日期 (YYYY-MM-DD)"},
                "end_date": {"type": "string", "description": "结束日期 (YYYY-MM-DD)"},
                "dimensions": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "分组维度"
                },
                "row_limit": {"type": "number", "default": 1000}
            },
            "required": ["site_url", "start_date", "end_date"]
        }
    },
    {
        "name": "seo_opportunities",
        "description": "获取 Quick-Win SEO 机会（4-20名关键词）",
        "inputSchema": {
            "type": "object",
            "properties": {
                "site_url": {"type": "string"},
                "days": {"type": "number", "default": 90},
                "limit": {"type": "number", "default": 50}
            },
            "required": ["site_url"]
        }
    },
    {
        "name": "seo_movers",
        "description": "获取流量变化最大的查询或页面",
        "inputSchema": {
            "type": "object",
            "properties": {
                "site_url": {"type": "string"},
                "dimension": {"type": "string", "enum": ["query", "page"], "default": "query"},
                "months_back": {"type": "number", "default": 1},
                "limit": {"type": "number", "default": 20}
            },
            "required": ["site_url"]
        }
    },
    {
        "name": "seo_geo_score",
        "description": "分析 URL 的 GEO 可引用性评分",
        "inputSchema": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "要分析的 URL"}
            },
            "required": ["url"]
        }
    },
    {
        "name": "seo_trends",
        "description": "获取流量趋势分析",
        "inputSchema": {
            "type": "object",
            "properties": {
                "site_url": {"type": "string"},
                "period": {"type": "string", "enum": ["week", "month", "quarter"], "default": "week"},
                "compare": {"type": "string", "enum": ["previous", "year_ago"], "default": "previous"}
            },
            "required": ["site_url"]
        }
    },
    {
        "name": "seo_chat",
        "description": "对话式 SEO 助手",
        "inputSchema": {
            "type": "object",
            "properties": {
                "site_url": {"type": "string"},
                "message": {"type": "string", "description": "用户消息"}
            },
            "required": ["site_url", "message"]
        }
    }
]


# =============================================================================
# MCP 工具处理器
# =============================================================================

class MCPToolHandler:
    """MCP 工具处理器"""

    def __init__(self, gsc_client: Optional[GoogleSearchConsoleClient] = None):
        self.gsc_client = gsc_client or GoogleSearchConsoleClient()
        self.quick_win = QuickWinDetector(self.gsc_client)
        self.traffic = TrafficAlertDetector(self.gsc_client)
        self.chatbot = SEOChatbot(self.gsc_client)
        self.scorer = GEOCitabilityScorer() if GEOCitabilityScorer else None

    async def handle(self, method: str, params: Dict[str, Any], user_id: int) -> Any:
        """处理 MCP 方法调用"""
        handlers = {
            "seo.list_properties": self._list_properties,
            "seo.performance": self._get_performance,
            "seo.opportunities": self._get_opportunities,
            "seo.movers": self._get_movers,
            "seo.geo_score": self._get_geo_score,
            "seo.trends": self._get_trends,
            "seo.chat": self._chat,
        }

        handler = handlers.get(method)
        if not handler:
            raise ValueError(f"Unknown method: {method}")

        return await handler(params, user_id)

    async def _list_properties(self, params: Dict, user_id: int) -> List[Dict]:
        """列出 GSC 属性（简化版，返回占位）"""
        # 实际应从数据库获取用户授权的属性
        return []

    async def _get_performance(
        self,
        params: Dict,
        user_id: int
    ) -> Dict[str, Any]:
        """获取性能数据"""
        site_url = params.get("site_url")
        start_date = params.get("start_date")
        end_date = params.get("end_date")
        dimensions = params.get("dimensions", ["query"])
        row_limit = params.get("row_limit", 1000)

        if not all([site_url, start_date, end_date]):
            raise ValueError("Missing required parameters")

        data = self.gsc_client.get_performance(
            site_url=site_url,
            start_date=start_date,
            end_date=end_date,
            dimensions=dimensions,
            row_limit=row_limit
        )

        # 计算汇总
        rows = data.get("rows", [])
        total_clicks = sum(r.get("clicks", 0) for r in rows)
        total_impressions = sum(r.get("impressions", 0) for r in rows)
        positions = [r.get("position", 0) for r in rows if r.get("position", 0) > 0]
        avg_position = sum(positions) / len(positions) if positions else 0

        return {
            "property": site_url,
            "dateRange": {"start": start_date, "end": end_date},
            "summary": {
                "clicks": total_clicks,
                "impressions": total_impressions,
                "ctr": round(total_clicks / total_impressions, 4) if total_impressions > 0 else 0,
                "avgPosition": round(avg_position, 1)
            },
            "rows": rows
        }

    async def _get_opportunities(
        self,
        params: Dict,
        user_id: int
    ) -> Dict[str, Any]:
        """获取 Quick-Win 机会"""
        site_url = params.get("site_url")
        days = params.get("days", 90)
        limit = params.get("limit", 50)

        if not site_url:
            raise ValueError("Missing site_url")

        result = self.quick_win.analyze(
            property_url=site_url,
            days=days,
            limit=limit
        )

        return {
            "property": site_url,
            "period": f"last_{days}_days",
            "totalOpportunities": result.summary.quick_win_count,
            "totalPotentialClicks": result.summary.total_potential_clicks,
            "opportunities": [
                {
                    "keyword": o.keyword,
                    "position": round(o.current_position, 1),
                    "impressions": o.impressions,
                    "ctr": o.ctr,
                    "potentialClicks": o.potential_clicks,
                    "difficulty": o.difficulty,
                    "suggestedAction": o.suggested_action
                }
                for o in result.opportunities
            ]
        }

    async def _get_movers(
        self,
        params: Dict,
        user_id: int
    ) -> Dict[str, Any]:
        """获取流量变化最大的项目"""
        site_url = params.get("site_url")
        dimension = params.get("dimension", "query")
        months_back = params.get("months_back", 1)
        limit = params.get("limit", 20)

        if not site_url:
            raise ValueError("Missing site_url")

        result = self.traffic.analyze_trend(
            property_url=site_url,
            period="month",
            compare="previous"
        )

        movers = result.top_movers
        gaining = movers.get("gaining", [])[:limit]
        losing = movers.get("losing", [])[:limit]

        return {
            "property": site_url,
            "period": f"{months_back}_month_over_month",
            "gaining": [
                {
                    "name": m.name,
                    "currentValue": m.current_value,
                    "previousValue": m.previous_value,
                    "changePercent": round(m.change_percent, 1)
                }
                for m in gaining
            ],
            "losing": [
                {
                    "name": m.name,
                    "currentValue": m.current_value,
                    "previousValue": m.previous_value,
                    "changePercent": round(m.change_percent, 1)
                }
                for m in losing
            ]
        }

    async def _get_geo_score(
        self,
        params: Dict,
        user_id: int
    ) -> Dict[str, Any]:
        """获取 GEO 评分"""
        url = params.get("url")

        if not url:
            raise ValueError("Missing url")

        if not self.scorer:
            return {"error": "GEO scorer not available"}

        # 获取页面内容（简化，实际应使用爬虫）
        try:
            import httpx
            response = httpx.get(url, timeout=10)
            content = response.text
        except Exception:
            return {"error": "Failed to fetch content"}

        result = self.scorer.score(content=content, url=url)

        return {
            "url": url,
            "score": result.score,
            "grade": result.grade,
            "breakdown": result.breakdown
        }

    async def _get_trends(
        self,
        params: Dict,
        user_id: int
    ) -> Dict[str, Any]:
        """获取趋势分析"""
        site_url = params.get("site_url")
        period = params.get("period", "week")
        compare = params.get("compare", "previous")

        if not site_url:
            raise ValueError("Missing site_url")

        result = self.traffic.analyze_trend(
            property_url=site_url,
            period=period,
            compare=compare
        )

        changes = result.changes
        return {
            "property": site_url,
            "changes": {
                k: {
                    "current": v.current,
                    "previous": v.previous,
                    "changePercent": round(v.percent_change, 1),
                    "trend": v.trend
                }
                for k, v in changes.items()
            },
            "alert": result.alert.to_dict() if result.alert else None
        }

    async def _chat(
        self,
        params: Dict,
        user_id: int
    ) -> Dict[str, Any]:
        """对话式查询"""
        site_url = params.get("site_url")
        message = params.get("message", "")

        if not all([site_url, message]):
            raise ValueError("Missing required parameters")

        response = self.chatbot.chat(
            message=message,
            property_url=site_url
        )

        return {
            "content": response.content,
            "attachments": response.attachments,
            "createdAt": response.created_at
        }


# =============================================================================
# 全局处理器实例
# =============================================================================

_handler: Optional[MCPToolHandler] = None


def get_handler() -> MCPToolHandler:
    global _handler
    if _handler is None:
        _handler = MCPToolHandler()
    return _handler


# =============================================================================
# MCP 兼容 API 端点
# =============================================================================

@router.get("/tools", response_model=dict)
async def list_tools(current_user: dict = Depends(get_current_user)):
    """
    列出可用的 MCP 工具

    返回所有可用的 SEO 工具定义，供 MCP 客户端发现。
    """
    return {
        "success": True,
        "data": {
            "tools": MCP_TOOLS,
            "count": len(MCP_TOOLS)
        }
    }


@router.post("/tools/call", response_model=dict)
async def call_tool(
    request: MCPRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    调用 MCP 工具

    兼容 MCP JSON-RPC 格式。
    """
    handler = get_handler()

    try:
        user_id = int(current_user.get("id", 0))
        result = await handler.handle(
            method=request.method,
            params=request.params or {},
            user_id=user_id
        )

        return {
            "jsonrpc": "2.0",
            "id": request.id,
            "result": result
        }

    except ValueError as e:
        return {
            "jsonrpc": "2.0",
            "id": request.id,
            "error": {
                "code": -32602,
                "message": str(e)
            }
        }
    except Exception as e:
        return {
            "jsonrpc": "2.0",
            "id": request.id,
            "error": {
                "code": -32603,
                "message": f"Internal error: {str(e)}"
            }
        }


@router.post("/tools/seo_performance", response_model=dict)
async def seo_performance(
    site_url: str = Query(..., description="GSC 属性 URL"),
    start_date: str = Query(..., description="开始日期"),
    end_date: str = Query(..., description="结束日期"),
    dimensions: str = Query("query", description="维度，逗号分隔"),
    row_limit: int = Query(1000, ge=1, le=50000),
    current_user: dict = Depends(get_current_user)
):
    """
    获取搜索性能数据

    直接 HTTP 接口，兼容 MCP 协议。
    """
    handler = get_handler()
    dims = [d.strip() for d in dimensions.split(",") if d.strip()]

    try:
        result = await handler._get_performance(
            {
                "site_url": site_url,
                "start_date": start_date,
                "end_date": end_date,
                "dimensions": dims,
                "row_limit": row_limit
            },
            user_id=0
        )
        return {"success": True, "data": result}
    except Exception as e:
        return {"success": False, "error": str(e)}


@router.post("/tools/seo_opportunities", response_model=dict)
async def seo_opportunities(
    site_url: str = Query(..., description="GSC 属性 URL"),
    days: int = Query(90, ge=7, le=365),
    limit: int = Query(50, ge=1, le=200),
    current_user: dict = Depends(get_current_user)
):
    """获取 Quick-Win SEO 机会"""
    handler = get_handler()

    try:
        result = await handler._get_opportunities(
            {"site_url": site_url, "days": days, "limit": limit},
            user_id=0
        )
        return {"success": True, "data": result}
    except Exception as e:
        return {"success": False, "error": str(e)}


@router.post("/tools/seo_geo_score", response_model=dict)
async def seo_geo_score(
    url: str = Query(..., description="要分析的 URL"),
    current_user: dict = Depends(get_current_user)
):
    """分析 URL 的 GEO 可引用性评分"""
    handler = get_handler()

    try:
        result = await handler._get_geo_score({"url": url}, user_id=0)
        return {"success": True, "data": result}
    except Exception as e:
        return {"success": False, "error": str(e)}


@router.post("/tools/seo_chat", response_model=dict)
async def seo_chat(
    site_url: str = Query(..., description="GSC 属性 URL"),
    message: str = Query(..., description="用户消息"),
    current_user: dict = Depends(get_current_user)
):
    """对话式 SEO 助手"""
    handler = get_handler()

    try:
        result = await handler._chat(
            {"site_url": site_url, "message": message},
            user_id=0
        )
        return {"success": True, "data": result}
    except Exception as e:
        return {"success": False, "error": str(e)}


# =============================================================================
# MCP 配置生成
# =============================================================================

@router.get("/config", response_model=dict)
async def get_mcp_config(current_user: dict = Depends(get_current_user)):
    """
    获取 MCP 客户端配置

    返回可复制的 MCP 服务器配置片段。
    """
    import os

    base_url = os.getenv("API_BASE_URL", "http://localhost:8888")

    return {
        "success": True,
        "data": {
            "name": "Autograph SEO MCP",
            "description": "SEO 数据查询和 GEO 评分的 MCP 兼容 API",
            "serverUrl": f"{base_url}/api/v1/mcp/tools/call",
            "auth": "Bearer token required",
            "tools": [t["name"] for t in MCP_TOOLS],
            "configExamples": {
                "curl": f"""curl -X POST {base_url}/api/v1/mcp/tools/seo_performance \\
  -H "Authorization: Bearer YOUR_TOKEN" \\
  -d "site_url=https://example.com&start_date=2026-08-01&end_date=2026-08-31" """,
                "python": f"""
import httpx

response = httpx.post(
    "{base_url}/api/v1/mcp/tools/seo_performance",
    headers={{"Authorization": "Bearer YOUR_TOKEN"}},
    data={{
        "site_url": "https://example.com",
        "start_date": "2026-08-01",
        "end_date": "2026-08-31"
    }}
)
data = response.json()
"""
            }
        }
    }
