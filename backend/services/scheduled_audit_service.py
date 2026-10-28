"""
定时审计任务服务

提供定时自动执行网站审计的功能。
"""
import asyncio
import hashlib
import secrets
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
import json
import logging

from sqlalchemy.orm import Session
from sqlalchemy import and_, func

# QA R7: scheduled_audits.is_active 是 String(5)（'true'/'false'）。与布尔/整数直接比较在 PG 上报错，
# 在 SQLite 上又匹配不到默认值 'true'。统一按字符串写入/比较。
_ACTIVE_VALUES = ("true", "1")


def _active_str(value: bool) -> str:
    return "true" if value else "false"

try:
    from backend.models.db_models import ScheduledAudit, ScheduledAuditRun, WebsiteAuditReport, Notification
    from backend.core.database import get_db
except ImportError:
    from models.db_models import ScheduledAudit, ScheduledAuditRun, WebsiteAuditReport, Notification
    from backend.core.database import get_db

logger = logging.getLogger(__name__)


class ScheduledAuditService:
    """定时审计服务"""

    # 调度类型到 cron 的映射
    SCHEDULE_TYPE_MAP = {
        'daily': '0 2 * * *',      # 每天凌晨 2 点
        'weekly': '0 2 * * 0',     # 每周日凌晨 2 点
        'monthly': '0 2 1 * *',    # 每月 1 日凌晨 2 点
    }

    def __init__(self, db: Session = None):
        if db is None:
            from backend.core.database_config import db_manager
            db = db_manager.get_session()
        self.db = db

    async def create_scheduled_audit(
        self,
        user_id: int,
        url: str,
        name: str,
        schedule_type: str = 'daily',
        max_pages: int = 50,
        custom_cron: str = None
    ) -> ScheduledAudit:
        """创建定时审计任务"""
        from urllib.parse import urlparse

        parsed = urlparse(url)
        domain = parsed.netloc or parsed.path

        # 计算下次执行时间
        next_run = self._calculate_next_run(schedule_type, custom_cron)

        task = ScheduledAudit(
            user_id=user_id,
            name=name,
            url=url,
            domain=domain,
            max_pages=max_pages,
            schedule_type=schedule_type,
            schedule_cron=custom_cron or self.SCHEDULE_TYPE_MAP.get(schedule_type),
            next_run_at=next_run,
        )

        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)

        return task

    async def update_scheduled_audit(
        self,
        task_id: int,
        user_id: int,
        name: str = None,
        schedule_type: str = None,
        max_pages: int = None,
        is_active: bool = None
    ) -> Optional[ScheduledAudit]:
        """更新定时审计任务"""
        task = self.db.query(ScheduledAudit).filter(
            and_(
                ScheduledAudit.id == task_id,
                ScheduledAudit.user_id == user_id
            )
        ).first()

        if not task:
            return None

        if name is not None:
            task.name = name
        if schedule_type is not None:
            task.schedule_type = schedule_type
            task.schedule_cron = self.SCHEDULE_TYPE_MAP.get(schedule_type)
        if max_pages is not None:
            task.max_pages = max_pages
        if is_active is not None:
            task.is_active = _active_str(is_active)

        # 更新下次执行时间
        task.next_run_at = self._calculate_next_run(task.schedule_type, task.schedule_cron)

        self.db.commit()
        self.db.refresh(task)

        return task

    async def delete_scheduled_audit(self, task_id: int, user_id: int) -> bool:
        """删除定时审计任务"""
        task = self.db.query(ScheduledAudit).filter(
            and_(
                ScheduledAudit.id == task_id,
                ScheduledAudit.user_id == user_id
            )
        ).first()

        if not task:
            return False

        self.db.delete(task)
        self.db.commit()
        return True

    async def get_scheduled_audit(self, task_id: int, user_id: int) -> Optional[ScheduledAudit]:
        """获取定时审计任务"""
        return self.db.query(ScheduledAudit).filter(
            and_(
                ScheduledAudit.id == task_id,
                ScheduledAudit.user_id == user_id
            )
        ).first()

    async def list_scheduled_audits(
        self,
        user_id: int,
        is_active: bool = None
    ) -> List[ScheduledAudit]:
        """列出用户的定时审计任务"""
        query = self.db.query(ScheduledAudit).filter(
            ScheduledAudit.user_id == user_id
        )

        if is_active is not None:
            active_expr = func.lower(ScheduledAudit.is_active).in_(_ACTIVE_VALUES)
            query = query.filter(active_expr if is_active else ~active_expr)

        return query.order_by(ScheduledAudit.created_at.desc()).all()

    async def execute_scheduled_audit(self, task_id: int) -> Dict[str, Any]:
        """执行定时审计任务"""
        task = self.db.query(ScheduledAudit).filter(
            ScheduledAudit.id == task_id
        ).first()

        if not task:
            return {"success": False, "error": "Task not found"}

        # 创建执行记录
        run = ScheduledAuditRun(
            task_id=task_id,
            status='running',
            started_at=datetime.now(),
        )
        self.db.add(run)

        # 更新任务状态
        task.last_run_at = datetime.now()
        task.run_count += 1

        self.db.commit()
        self.db.refresh(run)

        try:
            # 执行审计
            from backend.services.website_audit_service import WebsiteAuditService

            audit_service = WebsiteAuditService()
            result = await audit_service.start_audit(
                user_id=task.user_id,
                url=task.url,
                max_pages=task.max_pages
            )

            # 更新执行记录
            run.report_id = result.get('report_id')
            run.status = 'completed'
            run.completed_at = datetime.now()

            # 获取审计结果对比
            if result.get('report_id'):
                report = self.db.query(WebsiteAuditReport).filter(
                    WebsiteAuditReport.id == result['report_id']
                ).first()

                if report:
                    run.seo_score_after = report.seo_score_avg
                    run.geo_score_after = report.geo_score_avg
                    run.issues_count_after = (
                        report.issues_critical +
                        report.issues_warning +
                        report.issues_suggestion
                    )

            # 更新下次执行时间
            task.next_run_at = self._calculate_next_run(task.schedule_type, task.schedule_cron)

            self.db.commit()

            # 发送通知
            await self._send_notification(task, run)

            return {
                "success": True,
                "report_id": result.get('report_id'),
                "run_id": run.id
            }

        except Exception as e:
            logger.error(f"Scheduled audit execution failed: {e}")
            run.status = 'failed'
            run.error_message = str(e)
            run.completed_at = datetime.now()
            self.db.commit()

            return {"success": False, "error": str(e)}

    async def get_upcoming_audits(self, limit: int = 10) -> List[ScheduledAudit]:
        """获取即将执行的审计任务"""
        return self.db.query(ScheduledAudit).filter(
            and_(
                func.lower(ScheduledAudit.is_active).in_(_ACTIVE_VALUES),
                ScheduledAudit.next_run_at <= datetime.now() + timedelta(minutes=5)
            )
        ).order_by(ScheduledAudit.next_run_at).limit(limit).all()

    async def get_task_history(
        self,
        task_id: int,
        user_id: int,
        limit: int = 20
    ) -> List[ScheduledAuditRun]:
        """获取任务执行历史"""
        # 验证任务归属
        task = await self.get_scheduled_audit(task_id, user_id)
        if not task:
            return []

        return self.db.query(ScheduledAuditRun).filter(
            ScheduledAuditRun.task_id == task_id
        ).order_by(ScheduledAuditRun.created_at.desc()).limit(limit).all()

    def _calculate_next_run(
        self,
        schedule_type: str,
        custom_cron: str = None
    ) -> datetime:
        """计算下次执行时间"""
        now = datetime.now()

        if schedule_type == 'daily':
            # 每天凌晨 2 点
            next_run = now.replace(hour=2, minute=0, second=0, microsecond=0)
            if next_run <= now:
                next_run += timedelta(days=1)
        elif schedule_type == 'weekly':
            # 每周日凌晨 2 点
            days_until_sunday = (7 - now.weekday()) % 7
            next_run = now.replace(hour=2, minute=0, second=0, microsecond=0)
            if now.weekday() == 6 and now.hour < 2:
                pass  # 今天就是周日，还没到 2 点
            else:
                next_run += timedelta(days=days_until_sunday if days_until_sunday > 0 else 7)
        elif schedule_type == 'monthly':
            # 每月 1 日凌晨 2 点
            if now.day == 1 and now.hour < 2:
                next_run = now.replace(day=1, hour=2, minute=0, second=0, microsecond=0)
            else:
                # 下个月 1 日
                if now.month == 12:
                    next_run = now.replace(year=now.year + 1, month=1, day=1, hour=2, minute=0, second=0, microsecond=0)
                else:
                    next_run = now.replace(month=now.month + 1, day=1, hour=2, minute=0, second=0, microsecond=0)
        else:
            # 默认每天
            next_run = now.replace(hour=2, minute=0, second=0, microsecond=0)
            if next_run <= now:
                next_run += timedelta(days=1)

        return next_run

    async def _send_notification(self, task: ScheduledAudit, run: ScheduledAuditRun):
        """发送任务执行通知"""
        try:
            notification = Notification(
                user_id=task.user_id,
                title=f"定时审计完成: {task.name}",
                content=f"网站 {task.url} 的定时审计已完成。"
                       f"SEO 分数: {run.seo_score_after or 'N/A'}, "
                       f"GEO 分数: {run.geo_score_after or 'N/A'}",
                type='success'
            )
            self.db.add(notification)
            self.db.commit()
        except Exception as e:
            logger.error(f"Failed to send notification: {e}")


# 全局审计任务调度器（用于后台任务执行）
class AuditScheduler:
    """审计任务调度器"""

    def __init__(self):
        self._running = False
        self._task = None

    async def start(self):
        """启动调度器"""
        if self._running:
            return

        self._running = True
        self._task = asyncio.create_task(self._run_scheduler())
        logger.info("Audit scheduler started")

    async def stop(self):
        """停止调度器"""
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        logger.info("Audit scheduler stopped")

    async def _run_scheduler(self):
        """调度器主循环"""
        while self._running:
            try:
                # 每分钟检查一次
                await asyncio.sleep(60)

                # 获取待执行的审计任务
                from backend.core.database_config import db_manager
                from backend.core.sql_time import utc_ago

                upcoming = db_manager.execute_query("""
                    SELECT id FROM scheduled_audits
                    WHERE LOWER(is_active) IN ('true', '1')
                    AND next_run_at <= CURRENT_TIMESTAMP
                    AND (last_run_at IS NULL OR last_run_at < ?)
                    LIMIT 5
                """, [utc_ago(hours=1)])

                for task_data in upcoming:
                    task_id = task_data.get('id')
                    if task_id:
                        service = ScheduledAuditService()
                        await service.execute_scheduled_audit(task_id)

            except Exception as e:
                logger.error(f"Scheduler error: {e}")


# 全局调度器实例
_scheduler = AuditScheduler()


async def start_scheduler():
    """启动全局调度器"""
    await _scheduler.start()


async def stop_scheduler():
    """停止全局调度器"""
    await _scheduler.stop()
