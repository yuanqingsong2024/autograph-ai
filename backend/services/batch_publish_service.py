"""
批量发布服务

支持一次发布内容到多个平台，自动进行格式适配。
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional
from uuid import uuid4

logger = logging.getLogger(__name__)


class BatchPublishStatus(str, Enum):
    PENDING = "pending"
    VALIDATING = "validating"
    ADAPTING = "adapting"
    PUBLISHING = "publishing"
    COMPLETED = "completed"
    PARTIAL_FAILED = "partial_failed"
    FAILED = "failed"


class ContentFormat(str, Enum):
    RICH_TEXT = "rich_text"      # 微信公众号
    MARKDOWN = "markdown"        # 通用
    SHORT_TEXT = "short_text"    # 微博/小红书
    SUMMARY = "summary"          # 头条摘要


@dataclass
class BatchOptions:
    publish_draft: bool = True
    scheduled_time: Optional[datetime] = None
    adaptive_content: bool = True


@dataclass
class PlatformPublishResult:
    platform: str
    success: bool
    post_id: Optional[str] = None
    url: Optional[str] = None
    error: Optional[str] = None
    adapted_content: Optional[str] = None
    duration_ms: int = 0


@dataclass
class BatchPublishResult:
    batch_id: str
    status: BatchPublishStatus
    results: list[PlatformPublishResult] = field(default_factory=list)
    total: int = 0
    success_count: int = 0
    failed_count: int = 0
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    errors: list[str] = field(default_factory=list)


class BatchPublishService:
    """
    批量发布服务
    
    使用示例：
        service = BatchPublishService()
        
        result = await service.publish_batch(
            content={"title": "标题", "content": "内容"},
            platforms=["wechat", "weibo", "xiaohongshu"],
            platform_configs={
                "wechat": {...},
                "weibo": {...}
            },
            options=BatchOptions(adaptive_content=True)
        )
    """
    
    def __init__(self):
        self._content_adapter = None
    
    @property
    def content_adapter(self):
        if self._content_adapter is None:
            from backend.services.publishers.content_adapter import ContentAdapter
            self._content_adapter = ContentAdapter()
        return self._content_adapter
    
    @staticmethod
    def _mark_all_failed(result: "BatchPublishResult", platforms: list[str], error: str) -> None:
        """QA R2 BUG-020: 整批失败时，未出结果的平台逐个记为失败，保证计数/结果与 status 一致。"""
        done = {r.platform for r in result.results}
        for platform in platforms:
            if platform not in done:
                result.results.append(PlatformPublishResult(platform=platform, success=False, error=error))
        result.success_count = sum(1 for r in result.results if r.success)
        result.failed_count = len(result.results) - result.success_count
        result.status = BatchPublishStatus.FAILED if result.success_count == 0 else BatchPublishStatus.PARTIAL_FAILED

    async def publish_batch(
        self,
        content: dict[str, Any],
        platforms: list[str],
        platform_configs: dict[str, dict[str, Any]],
        options: Optional[BatchOptions] = None,
        user_id: Optional[int] = None,
    ) -> BatchPublishResult:
        """
        批量发布内容到多个平台

        P1a：发布前执行发布额度预检（check_resource_quota），超限抛
        PLAN_QUOTA_EXCEEDED（429，发布属频次型；拦截必须在发布动作之前）。
        user_id 必填 —— 缺失时显式拒绝，不得静默跳过额度预检（静默跳过 =
        批量发布完全不计额度的绕过口，PM 决策 14 方案 A）。
        """
        # P1a：发布额度预检（checker 可独立调用；user_id 必填）
        from backend.services.resource_quota import (
            check_and_raise,
            get_user_org_id,
            PlanQuotaExceededError,
        )

        if user_id is None:
            logger.error("publish_batch 缺少 user_id —— 额度预检必须按组织执行，拒绝发布")
            raise PlanQuotaExceededError(
                quota_type="publish",
                limit=0,
                current=0,
                plan="",
                plan_id="free",
                message="当前请求缺少用户身份，无法进行发布额度校验。请重新登录后重试。",
            )

        from backend.core.database_config import db_manager

        _real_org = get_user_org_id(db_manager, user_id)
        check_and_raise(
            db_manager,
            feature="publish",
            user_id=user_id,
            org_id=_real_org,
            delta=1,
        )
        if options is None:
            options = BatchOptions()
        
        batch_id = str(uuid4())[:8]
        result = BatchPublishResult(
            batch_id=batch_id,
            status=BatchPublishStatus.PENDING,
            total=len(platforms),
            started_at=datetime.now()
        )
        
        logger.info(f"🚀 开始批量发布 batch={batch_id} platforms={platforms}")
        
        try:
            # 阶段1: 验证参数
            result.status = BatchPublishStatus.VALIDATING
            validation_error = await self._validate_params(content, platforms, platform_configs)
            if validation_error:
                result.errors.append(validation_error)
                self._mark_all_failed(result, platforms, validation_error)
                result.completed_at = datetime.now()
                return result
            
            # 阶段2: 内容适配
            result.status = BatchPublishStatus.ADAPTING
            adapted_contents = {}
            
            if options.adaptive_content:
                for platform in platforms:
                    config = platform_configs.get(platform, {})
                    adapted = self.content_adapter.adapt(
                        content=content,
                        platform=platform,
                        config=config
                    )
                    adapted_contents[platform] = adapted
                    logger.info(f"📝 内容适配完成 platform={platform}")
            else:
                adapted_contents = {p: content for p in platforms}
            
            # 阶段3: 并行发布
            result.status = BatchPublishStatus.PUBLISHING
            publish_tasks = []
            
            for platform in platforms:
                task = self._publish_to_platform(
                    batch_id=batch_id,
                    platform=platform,
                    content=adapted_contents.get(platform, content),
                    config=platform_configs.get(platform, {}),
                    options=options
                )
                publish_tasks.append(task)
            
            # 并行执行所有发布任务
            results = await asyncio.gather(*publish_tasks, return_exceptions=True)
            
            # 处理结果
            for i, r in enumerate(results):
                platform = platforms[i]
                
                if isinstance(r, Exception):
                    logger.error(f"发布异常 platform={platform} error={r}")
                    result.results.append(PlatformPublishResult(
                        platform=platform,
                        success=False,
                        error=str(r)
                    ))
                    result.errors.append(f"{platform}: {str(r)}")
                    result.failed_count += 1
                else:
                    result.results.append(r)
                    if r.success:
                        result.success_count += 1
                        logger.info(f"✅ 发布成功 platform={platform} post_id={r.post_id}")
                    else:
                        result.failed_count += 1
                        logger.warning(f"⚠️ 发布失败 platform={platform} error={r.error}")
            
            # 确定最终状态
            result.status = BatchPublishStatus.COMPLETED
            if result.failed_count > 0:
                result.status = BatchPublishStatus.PARTIAL_FAILED
            if result.success_count == 0:
                result.status = BatchPublishStatus.FAILED
            
        except Exception as e:
            logger.exception(f"批量发布异常 batch={batch_id}")
            result.errors.append(str(e))
            self._mark_all_failed(result, platforms, str(e))
        
        result.completed_at = datetime.now()
        logger.info(
            f"🏁 批量发布完成 batch={batch_id} "
            f"status={result.status.value} "
            f"success={result.success_count}/{result.total}"
        )
        
        return result
    
    async def _validate_params(
        self,
        content: dict[str, Any],
        platforms: list[str],
        platform_configs: dict[str, dict[str, Any]]
    ) -> Optional[str]:
        """验证参数"""
        if not content:
            return "内容不能为空"
        
        if not platforms:
            return "至少选择一个发布平台"
        
        if not content.get("title"):
            return "内容标题不能为空"
        
        # 检查平台配置
        missing_platforms = []
        for platform in platforms:
            config = platform_configs.get(platform, {})
            if not config.get("configured"):
                missing_platforms.append(platform)
        
        if missing_platforms:
            return f"以下平台未配置: {', '.join(missing_platforms)}"
        
        return None
    
    async def _publish_to_platform(
        self,
        batch_id: str,
        platform: str,
        content: dict[str, Any],
        config: dict[str, Any],
        options: BatchOptions
    ) -> PlatformPublishResult:
        """发布到单个平台"""
        from backend.services.publishers.publisher_factory import PublisherFactory
        
        start_time = datetime.now()
        result = PlatformPublishResult(platform=platform, success=False)
        
        try:
            publisher = PublisherFactory.get_publisher(platform)
            if publisher is None:
                result.error = f"不支持的平台: {platform}"
                return result
            
            # 构建发布数据
            content_data = {
                "title": content.get("title", ""),
                "content": content.get("content", ""),
                "summary": content.get("summary"),
                "author": content.get("author"),
            }
            
            # 调用发布器
            publish_result = await publisher.publish(
                content_data=content_data,
                platform_config=config
            )
            
            result.success = publish_result.get("success", False)
            result.post_id = publish_result.get("post_id")
            result.url = publish_result.get("url")
            result.error = publish_result.get("error")
            result.adapted_content = content.get("content")
            
        except Exception as e:
            logger.exception(f"发布异常 platform={platform}")
            result.error = str(e)
        
        result.duration_ms = int((datetime.now() - start_time).total_seconds() * 1000)
        return result
    
    async def preview_adapted_content(
        self,
        content: dict[str, Any],
        platforms: list[str],
        platform_configs: dict[str, dict[str, Any]]
    ) -> dict[str, dict[str, Any]]:
        """
        预览各平台适配后的内容
        
        Returns:
            {platform: {title, content, warnings}}
        """
        results = {}
        
        for platform in platforms:
            config = platform_configs.get(platform, {})
            adapted = self.content_adapter.adapt(content, platform, config)
            
            warnings = []
            
            # QA-1016 BUG-014: platform_limits 的值是 PlatformLimit 数据类，不是 dict
            limits = self.content_adapter.get_platform_info(platform)

            # 检查标题长度
            title_limit = limits["title_max"]
            if len(adapted.get("title", "")) > title_limit:
                warnings.append(f"标题超过{title_limit}字限制")
            
            # 检查内容长度（按去 HTML 后的纯文本计）
            content_limit = limits["content_max"]
            plain_content = self.content_adapter._strip_html(adapted.get("content", ""))
            if len(plain_content) > content_limit:
                warnings.append(f"内容超过{content_limit}字限制")
            
            results[platform] = {
                "title": adapted.get("title", ""),
                "content": adapted.get("content", ""),
                "warnings": warnings
            }
        
        return results


# 全局单例
_batch_publish_service: Optional[BatchPublishService] = None


def get_batch_publish_service() -> BatchPublishService:
    """获取批量发布服务单例"""
    global _batch_publish_service
    if _batch_publish_service is None:
        _batch_publish_service = BatchPublishService()
    return _batch_publish_service
