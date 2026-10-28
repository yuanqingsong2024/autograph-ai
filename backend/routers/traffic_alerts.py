"""
流量波动预警 API 路由

提供流量异常检测和趋势分析的 HTTP API 接口。
"""
from typing import Optional
from fastapi import APIRouter, Depends, Query, HTTPException, Body
from pydantic import BaseModel, Field

try:
    from backend.middleware.auth_middleware import get_current_user
except ImportError:
    from middleware.auth_middleware import get_current_user

try:
    from backend.services.traffic_alert_detector import (
        TrafficAlertDetector,
        alert_to_dict,
        trend_result_to_dict
    )
except ImportError:
    from backend.services.traffic_alert_detector import (
        TrafficAlertDetector,
        alert_to_dict,
        trend_result_to_dict
    )

router = APIRouter(prefix="/api/v1/traffic", tags=["流量监控"])


# =============================================================================
# 请求模型
# =============================================================================

class UpdateAlertStatusRequest(BaseModel):
    """更新告警状态请求"""
    status: str = Field(..., pattern="^(acknowledged|resolved)$")
    notes: Optional[str] = None


# =============================================================================
# 缓存（简单内存缓存）
# =============================================================================

_alerts_cache: dict = {}


# =============================================================================
# API 端点
# =============================================================================

@router.get("/alerts", response_model=dict)
async def get_traffic_alerts(
    property_url: str = Query(..., description="GSC 属性 URL"),
    status: str = Query("active", regex="^(active|acknowledged|resolved|all)$", description="告警状态"),
    severity: str = Query("all", regex="^(critical|warning|info|all)$", description="严重程度"),
    limit: int = Query(50, ge=1, le=200, description="返回数量"),
    current_user: dict = Depends(get_current_user)
):
    """
    获取流量告警列表

    自动检测最近的流量异常，并返回告警。
    """
    try:
        detector = TrafficAlertDetector()

        # 检测告警
        days = 28 if status == "active" else 90

        alerts = detector.detect(
            property_url=property_url,
            days=days
        )

        # 过滤
        filtered = alerts
        if severity != "all":
            filtered = [a for a in filtered if a.severity == severity]

        if status != "all":
            filtered = [a for a in filtered if a.status == status]

        # 限制数量
        filtered = filtered[:limit]

        # 统计
        summary = {
            "critical": len([a for a in alerts if a.severity == "critical"]),
            "warning": len([a for a in alerts if a.severity == "warning"]),
            "info": len([a for a in alerts if a.severity == "info"])
        }

        return {
            "success": True,
            "data": {
                "alerts": [alert_to_dict(a) for a in filtered],
                "summary": summary
            }
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取告警失败: {str(e)}")


@router.get("/alerts/{alert_id}", response_model=dict)
async def get_alert_details(
    alert_id: str,
    property_url: str = Query(..., description="GSC 属性 URL"),
    current_user: dict = Depends(get_current_user)
):
    """
    获取告警详情
    """
    try:
        detector = TrafficAlertDetector()

        # 重新检测以获取最新告警
        alerts = detector.detect(
            property_url=property_url,
            days=28
        )

        # 查找指定告警
        for alert in alerts:
            if alert.id == alert_id:
                return {
                    "success": True,
                    "data": alert_to_dict(alert)
                }

        raise HTTPException(status_code=404, detail="告警不存在")

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取详情失败: {str(e)}")


@router.patch("/alerts/{alert_id}", response_model=dict)
async def update_alert_status(
    alert_id: str,
    request: UpdateAlertStatusRequest,
    property_url: str = Query(..., description="GSC 属性 URL"),
    current_user: dict = Depends(get_current_user)
):
    """
    更新告警状态

    将告警标记为已确认或已解决。
    """
    from datetime import datetime

    # 注意：实际应保存到数据库
    # 这里简化处理，只返回成功

    return {
        "success": True,
        "data": {
            "id": alert_id,
            "status": request.status,
            "updated_at": datetime.utcnow().isoformat()
        }
    }


@router.get("/trends", response_model=dict)
async def get_traffic_trends(
    property_url: str = Query(..., description="GSC 属性 URL"),
    period: str = Query("week", regex="^(week|month|quarter)$", description="周期"),
    compare: str = Query("previous", regex="^(previous|year_ago)$", description="对比基准"),
    current_user: dict = Depends(get_current_user)
):
    """
    获取流量趋势分析

    返回当前周期与对比周期的详细对比，以及 Top 变化项。
    """
    try:
        detector = TrafficAlertDetector()

        result = detector.analyze_trend(
            property_url=property_url,
            period=period,
            compare=compare
        )

        return {
            "success": True,
            "data": trend_result_to_dict(result)
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取趋势失败: {str(e)}")


@router.get("/trends/summary", response_model=dict)
async def get_trends_summary(
    property_url: str = Query(..., description="GSC 属性 URL"),
    current_user: dict = Depends(get_current_user)
):
    """
    获取流量趋势摘要

    快速获取当前 vs 上周的流量对比。
    """
    try:
        detector = TrafficAlertDetector()

        result = detector.analyze_trend(
            property_url=property_url,
            period="week",
            compare="previous"
        )

        # 提取关键指标
        changes = result.changes

        return {
            "success": True,
            "data": {
                "property": property_url,
                "summary": {
                    "clicks": {
                        "current": changes.get("clicks", {}).current,
                        "previous": changes.get("clicks", {}).previous,
                        "change_percent": round(changes.get("clicks", {}).percent_change, 1) if changes.get("clicks") else 0,
                        "trend": changes.get("clicks", {}).trend
                    },
                    "impressions": {
                        "current": changes.get("impressions", {}).current,
                        "previous": changes.get("impressions", {}).previous,
                        "change_percent": round(changes.get("impressions", {}).percent_change, 1) if changes.get("impressions") else 0,
                        "trend": changes.get("impressions", {}).trend
                    },
                    "ctr": {
                        "current": round(changes.get("ctr", {}).current * 100, 2) if changes.get("ctr") else 0,
                        "previous": round(changes.get("ctr", {}).previous * 100, 2) if changes.get("ctr") else 0,
                        "change_percent": round(changes.get("ctr", {}).percent_change, 1) if changes.get("ctr") else 0,
                        "trend": changes.get("ctr", {}).trend
                    }
                },
                "alert": alert_to_dict(result.alert) if result.alert else None
            }
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取摘要失败: {str(e)}")


@router.get("/trends/top-movers", response_model=dict)
async def get_top_movers(
    property_url: str = Query(..., description="GSC 属性 URL"),
    type: str = Query("both", regex="^(gaining|losing|both)$", description="变化类型"),
    limit: int = Query(10, ge=1, le=50, description="返回数量"),
    current_user: dict = Depends(get_current_user)
):
    """
    获取流量变化最大的项目

    返回点击量增长或下降最多的关键词/页面。
    """
    try:
        detector = TrafficAlertDetector()

        result = detector.analyze_trend(
            property_url=property_url,
            period="month",
            compare="previous"
        )

        movers = result.top_movers

        response = {
            "property": property_url,
            "period": "month_over_month"
        }

        if type in ("gaining", "both"):
            response["gaining"] = [
                {
                    "name": m.name,
                    "current_value": m.current_value,
                    "previous_value": m.previous_value,
                    "change_percent": round(m.change_percent, 1),
                    "change_absolute": m.change_absolute
                }
                for m in movers.get("gaining", [])[:limit]
            ]

        if type in ("losing", "both"):
            response["losing"] = [
                {
                    "name": m.name,
                    "current_value": m.current_value,
                    "previous_value": m.previous_value,
                    "change_percent": round(m.change_percent, 1),
                    "change_absolute": m.change_absolute
                }
                for m in movers.get("losing", [])[:limit]
            ]

        return {
            "success": True,
            "data": response
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取失败: {str(e)}")


@router.post("/alerts/detect", response_model=dict)
async def detect_traffic_anomalies(
    property_url: str = Query(..., description="GSC 属性 URL"),
    days: int = Body(28, ge=7, le=90, description="分析天数"),
    compare_type: str = Body("week_over_week", regex="^(week_over_week|month_over_month|year_over_year)$", description="对比类型"),
    current_user: dict = Depends(get_current_user)
):
    """
    手动触发流量异常检测

    实时检测指定属性的流量异常。
    """
    try:
        detector = TrafficAlertDetector()

        alerts = detector.detect(
            property_url=property_url,
            days=days,
            compare_type=compare_type
        )

        return {
            "success": True,
            "data": {
                "property": property_url,
                "detected_count": len(alerts),
                "alerts": [alert_to_dict(a) for a in alerts]
            }
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"检测失败: {str(e)}")
