"""
GSC 历史数据存储服务

定期从 Google Search Console 采集数据并存储，支持超越官方 16 个月限制的长期分析。
"""
from __future__ import annotations

import json
from datetime import datetime, date, timedelta
from typing import Optional

from sqlalchemy.orm import Session

try:
    from backend.models.db_models import GSCSnapshot, GSCKeywordSnapshot, TrafficAlert as AlertModel
    from backend.services.google_search_console import GoogleSearchConsoleClient
except ImportError:
    from models.db_models import GSCSnapshot, GSCKeywordSnapshot, TrafficAlert as AlertModel
    from backend.services.google_search_console import GoogleSearchConsoleClient

__all__ = ["GSCDataStore", "AlertStore"]


class GSCDataStore:
    """GSC 历史数据存储"""

    def __init__(self, db: Session, gsc_client: Optional[GoogleSearchConsoleClient] = None):
        self.db = db
        self.gsc = gsc_client or GoogleSearchConsoleClient()

    def save_snapshot(
        self,
        property_url: str,
        snapshot_date: date,
        clicks: int = 0,
        impressions: int = 0,
        ctr: float = 0.0,
        avg_position: float = 0.0
    ) -> GSCSnapshot:
        """保存每日快照"""
        snapshot = GSCSnapshot(
            property_url=property_url,
            date=datetime.combine(snapshot_date, datetime.min.time()),
            clicks=clicks,
            impressions=impressions,
            ctr=ctr,
            avg_position=avg_position
        )
        self.db.add(snapshot)
        self.db.commit()
        self.db.refresh(snapshot)
        return snapshot

    def save_keyword_snapshot(
        self,
        snapshot_id: int,
        property_url: str,
        snapshot_date: date,
        keyword: str,
        clicks: int = 0,
        impressions: int = 0,
        ctr: float = 0.0,
        position: float = 0.0
    ) -> GSCKeywordSnapshot:
        """保存关键词快照"""
        kw_snapshot = GSCKeywordSnapshot(
            snapshot_id=snapshot_id,
            property_url=property_url,
            date=datetime.combine(snapshot_date, datetime.min.time()),
            keyword=keyword,
            clicks=clicks,
            impressions=impressions,
            ctr=ctr,
            position=position
        )
        self.db.add(kw_snapshot)
        return kw_snapshot

    def get_snapshot(
        self,
        property_url: str,
        snapshot_date: date
    ) -> Optional[GSCSnapshot]:
        """获取指定日期的快照"""
        return self.db.query(GSCSnapshot).filter(
            GSCSnapshot.property_url == property_url,
            GSCSnapshot.date == datetime.combine(snapshot_date, datetime.min.time())
        ).first()

    def get_snapshots(
        self,
        property_url: str,
        start_date: date,
        end_date: date
    ) -> list[GSCSnapshot]:
        """获取日期范围内的快照"""
        start_dt = datetime.combine(start_date, datetime.min.time())
        end_dt = datetime.combine(end_date, datetime.min.time())
        return self.db.query(GSCSnapshot).filter(
            GSCSnapshot.property_url == property_url,
            GSCSnapshot.date >= start_dt,
            GSCSnapshot.date <= end_dt
        ).order_by(GSCSnapshot.date).all()

    def get_keyword_snapshots(
        self,
        property_url: str,
        keyword: str,
        start_date: date,
        end_date: date
    ) -> list[GSCKeywordSnapshot]:
        """获取关键词的历史快照"""
        start_dt = datetime.combine(start_date, datetime.min.time())
        end_dt = datetime.combine(end_date, datetime.min.time())
        return self.db.query(GSCKeywordSnapshot).filter(
            GSCKeywordSnapshot.property_url == property_url,
            GSCKeywordSnapshot.keyword == keyword,
            GSCKeywordSnapshot.date >= start_dt,
            GSCKeywordSnapshot.date <= end_dt
        ).order_by(GSCKeywordSnapshot.date).all()

    def collect_daily(
        self,
        property_url: str,
        target_date: Optional[date] = None
    ) -> Optional[GSCSnapshot]:
        """从 GSC API 采集每日数据"""
        target_date = target_date or date.today()

        # 检查是否已存在
        existing = self.get_snapshot(property_url, target_date)
        if existing:
            return existing

        try:
            # 从 GSC API 获取数据
            data = self.gsc.get_performance(
                site_url=property_url,
                start_date=target_date.isoformat(),
                end_date=target_date.isoformat(),
                dimensions=['query'],
                row_limit=5000
            )

            # 计算汇总
            total_clicks = 0
            total_impressions = 0
            positions = []

            for row in data.get('rows', []):
                total_clicks += row.get('clicks', 0)
                total_impressions += row.get('impressions', 0)
                pos = row.get('position', 0)
                if pos > 0:
                    positions.append(pos)

            avg_position = sum(positions) / len(positions) if positions else 0
            ctr = total_clicks / total_impressions if total_impressions > 0 else 0

            # 保存快照
            snapshot = self.save_snapshot(
                property_url=property_url,
                snapshot_date=target_date,
                clicks=total_clicks,
                impressions=total_impressions,
                ctr=ctr,
                avg_position=avg_position
            )

            # 保存关键词数据
            for row in data.get('rows', []):
                keyword = row.get('keys', [''])[0] if row.get('keys') else ''
                if keyword:
                    self.save_keyword_snapshot(
                        snapshot_id=snapshot.id,
                        property_url=property_url,
                        snapshot_date=target_date,
                        keyword=keyword,
                        clicks=row.get('clicks', 0),
                        impressions=row.get('impressions', 0),
                        ctr=row.get('ctr', 0),
                        position=row.get('position', 0)
                    )

            self.db.commit()
            return snapshot

        except Exception:
            self.db.rollback()
            return None

    def compare_periods(
        self,
        property_url: str,
        current_start: date,
        current_end: date,
        comparison_type: str = "week_over_week"
    ) -> dict:
        """对比两个周期的数据"""
        # 计算对比周期
        days = (current_end - current_start).days + 1
        if comparison_type == "year_over_year":
            offset = timedelta(days=365)
        elif comparison_type == "month_over_month":
            offset = timedelta(days=30)
        else:
            offset = timedelta(days=7)

        comp_start = current_start - offset
        comp_end = current_end - offset

        # 获取两个周期的数据
        current = self._aggregate_period(property_url, current_start, current_end)
        previous = self._aggregate_period(property_url, comp_start, comp_end)

        # 计算变化
        changes = {}
        for metric in ['clicks', 'impressions', 'ctr', 'avg_position']:
            curr = current.get(metric, 0)
            prev = previous.get(metric, 0)
            pct_change = ((curr - prev) / prev * 100) if prev > 0 else 0
            changes[metric] = {
                'current': curr,
                'previous': prev,
                'change_absolute': curr - prev,
                'change_percent': round(pct_change, 1)
            }

        return {
            'current_period': {
                'start': current_start.isoformat(),
                'end': current_end.isoformat(),
                **current
            },
            'comparison_period': {
                'start': comp_start.isoformat(),
                'end': comp_end.isoformat(),
                'type': comparison_type,
                **previous
            },
            'changes': changes
        }

    def _aggregate_period(
        self,
        property_url: str,
        start_date: date,
        end_date: date
    ) -> dict:
        """聚合周期内的数据"""
        snapshots = self.get_snapshots(property_url, start_date, end_date)

        if not snapshots:
            return {
                'clicks': 0,
                'impressions': 0,
                'ctr': 0.0,
                'avg_position': 0.0
            }

        total_clicks = sum(s.clicks for s in snapshots)
        total_impressions = sum(s.impressions for s in snapshots)
        positions = [s.avg_position for s in snapshots if s.avg_position > 0]

        return {
            'clicks': total_clicks,
            'impressions': total_impressions,
            'ctr': round(total_clicks / total_impressions, 4) if total_impressions > 0 else 0,
            'avg_position': round(sum(positions) / len(positions), 1) if positions else 0
        }


class AlertStore:
    """流量告警存储"""

    def __init__(self, db: Session):
        self.db = db

    def save_alert(
        self,
        user_id: int,
        property_url: str,
        alert_type: str,
        severity: str,
        metric_name: str,
        current_value: float,
        previous_value: float,
        change_percent: float,
        period: str,
        compared_period: str,
        possible_causes: list[str] = None,
        recommended_actions: list[dict] = None
    ) -> AlertModel:
        """保存告警"""
        alert = AlertModel(
            user_id=user_id,
            property_url=property_url,
            alert_type=alert_type,
            severity=severity,
            metric_name=metric_name,
            current_value=current_value,
            previous_value=previous_value,
            change_percent=change_percent,
            change_absolute=current_value - previous_value,
            period=period,
            compared_period=compared_period,
            possible_causes=json.dumps(possible_causes or []),
            recommended_actions=json.dumps(recommended_actions or [])
        )
        self.db.add(alert)
        self.db.commit()
        self.db.refresh(alert)
        return alert

    def get_alerts(
        self,
        user_id: int,
        property_url: Optional[str] = None,
        status: Optional[str] = None,
        severity: Optional[str] = None,
        limit: int = 50
    ) -> list[AlertModel]:
        """获取告警列表"""
        query = self.db.query(AlertModel).filter(AlertModel.user_id == user_id)

        if property_url:
            query = query.filter(AlertModel.property_url == property_url)
        if status:
            query = query.filter(AlertModel.status == status)
        if severity:
            query = query.filter(AlertModel.severity == severity)

        return query.order_by(AlertModel.created_at.desc()).limit(limit).all()

    def update_status(
        self,
        alert_id: int,
        user_id: int,
        status: str,
        notes: Optional[str] = None
    ) -> Optional[AlertModel]:
        """更新告警状态"""
        alert = self.db.query(AlertModel).filter(
            AlertModel.id == alert_id,
            AlertModel.user_id == user_id
        ).first()

        if alert:
            alert.status = status
            if notes:
                alert.notes = notes
            if status == 'resolved':
                alert.resolved_at = datetime.utcnow()
            self.db.commit()
            self.db.refresh(alert)

        return alert

    def get_summary(
        self,
        user_id: int,
        property_url: Optional[str] = None
    ) -> dict:
        """获取告警汇总"""
        query = self.db.query(AlertModel).filter(
            AlertModel.user_id == user_id,
            AlertModel.status == 'active'
        )

        if property_url:
            query = query.filter(AlertModel.property_url == property_url)

        alerts = query.all()

        return {
            'critical': sum(1 for a in alerts if a.severity == 'critical'),
            'warning': sum(1 for a in alerts if a.severity == 'warning'),
            'info': sum(1 for a in alerts if a.severity == 'info'),
            'total_active': len(alerts)
        }
