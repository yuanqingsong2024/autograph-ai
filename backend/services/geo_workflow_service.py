"""
GEO 内容生成 → 采样 → 发布 完整工作流

串联以下三个服务：
1. GEOGenerationService - 生成内容
2. GEOAISearchAdapter - 采样检测
3. PublisherFactory - 发布平台
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional

from backend.models.geo_trusted_models import GEOKnowledgeSnapshot

logger = logging.getLogger(__name__)


class WorkflowStatus(str, Enum):
    """工作流状态"""
    PENDING = "pending"
    GENERATING = "generating"
    SAMPLING = "sampling"
    PUBLISHING = "publishing"
    COMPLETED = "completed"
    FAILED = "failed"
    PARTIAL_FAILED = "partial_failed"


class WorkflowError(Exception):
    """工作流错误"""
    pass


@dataclass
class WorkflowResult:
    """工作流执行结果"""
    status: WorkflowStatus
    content: Optional[dict] = None
    sampling_results: list[dict] = field(default_factory=list)
    publish_results: list[dict] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


@dataclass
class WorkflowConfig:
    """工作流配置"""
    generation_type: str = "article"  # article, faq, product_comparison, video_script
    sampling_queries: list[str] = field(default_factory=list)
    sampling_brand_name: str = ""
    publish_platforms: list[str] = field(default_factory=lambda: ["wechat"])
    sampling_enabled: bool = True
    publish_enabled: bool = True


class GEOWorkflowService:
    """
    GEO 完整工作流服务
    
    执行：生成 → 采样 → 发布 完整流程
    
    使用示例：
        service = GEOWorkflowService()
        
        # 执行完整工作流
        result = await service.execute(
            snapshot=snapshot,
            question_ids=[1, 2, 3],
            input_params={"entity": "品牌名称"},
            config=WorkflowConfig(
                generation_type="article",
                sampling_queries=["品牌对比", "品牌评测"],
                sampling_brand_name="测试品牌",
                publish_platforms=["wechat", "weibo"]
            )
        )
    """
    
    def __init__(self):
        self._generation_service = None
        self._sampling_adapter = None
        self._quota_service = None
        self._current_user_id: Optional[int] = None
    
    @property
    def generation_service(self):
        """延迟加载生成服务"""
        if self._generation_service is None:
            from backend.services.geo_generation_service import GEOGenerationService
            self._generation_service = GEOGenerationService()
        return self._generation_service
    
    @property
    def sampling_adapter(self):
        """延迟加载采样适配器"""
        if self._sampling_adapter is None:
            from backend.services.geo_search_adapter import get_geo_search_adapter
            self._sampling_adapter = get_geo_search_adapter()
        return self._sampling_adapter
    
    def _get_quota_service(self):
        """延迟加载配额服务"""
        if self._quota_service is None:
            from backend.services.geo_quota_service import get_geo_quota_service
            self._quota_service = get_geo_quota_service()
        return self._quota_service
    
    async def execute(
        self,
        snapshot: GEOKnowledgeSnapshot,
        question_ids: list[int],
        input_params: dict[str, Any],
        config: Optional[WorkflowConfig] = None
    ) -> WorkflowResult:
        """
        执行完整工作流
        
        Args:
            snapshot: 知识快照
            question_ids: 问题 ID 列表
            input_params: 生成参数（包含 entity 等）
            config: 工作流配置
            
        Returns:
            WorkflowResult: 工作流执行结果
        """
        if config is None:
            config = WorkflowConfig()
        
        result = WorkflowResult(
            status=WorkflowStatus.PENDING,
            started_at=datetime.now()
        )
        
        # 配额检查
        if self._current_user_id:
            quota_service = self._get_quota_service()
            cost_estimate = quota_service.estimate_cost(config.generation_type)
            
            quota_result = await quota_service.check_quota(
                user_id=self._current_user_id,
                quota_type="generation",
                estimated_tokens=cost_estimate["estimated_tokens"],
                estimated_cost=cost_estimate["estimated_cost"]
            )
            
            if not quota_result.get("can_proceed", True):
                result.status = WorkflowStatus.FAILED
                result.errors.append(f"配额不足: {quota_result.get('tokens', {}).get('remaining', 0)} tokens 剩余")
                result.completed_at = datetime.now()
                return result
        
        # 阶段1：内容生成
        logger.info("📝 工作流阶段1：内容生成")
        result.status = WorkflowStatus.GENERATING
        
        try:
            content = self.generation_service.generate(
                generation_type=config.generation_type,
                snapshot=snapshot,
                question_ids=question_ids,
                input_params=input_params
            )
            result.content = content
            logger.info(f"✅ 内容生成完成，标题: {content.get('title', 'N/A')}")
        except Exception as e:
            logger.error(f"❌ 内容生成失败: {e}")
            result.status = WorkflowStatus.FAILED
            result.errors.append(f"生成失败: {str(e)}")
            result.completed_at = datetime.now()
            return result
        
        # 阶段2：采样检测
        if config.sampling_enabled and config.sampling_queries:
            logger.info("🔍 工作流阶段2：采样检测")
            result.status = WorkflowStatus.SAMPLING
            
            try:
                sampling_results = await self._run_sampling(
                    queries=config.sampling_queries,
                    brand_name=config.sampling_brand_name,
                    content=content
                )
                result.sampling_results = sampling_results
                logger.info(f"✅ 采样完成，检测 {len(sampling_results)} 个查询")
            except Exception as e:
                logger.error(f"⚠️ 采样检测失败: {e}")
                result.errors.append(f"采样失败: {str(e)}")
                # 采样失败不影响后续流程
        
        # 阶段3：发布
        if config.publish_enabled and config.publish_platforms:
            logger.info("📤 工作流阶段3：发布")
            result.status = WorkflowStatus.PUBLISHING
            
            try:
                publish_results = await self._run_publish(
                    content=content,
                    platforms=config.publish_platforms
                )
                result.publish_results = publish_results
                logger.info(f"✅ 发布完成，成功 {sum(1 for r in publish_results if r.get('success'))} 个平台")
            except Exception as e:
                logger.error(f"⚠️ 发布失败: {e}")
                result.errors.append(f"发布失败: {str(e)}")
        
        # 完成
        result.status = WorkflowStatus.COMPLETED
        result.completed_at = datetime.now()
        
        if result.errors:
            result.status = WorkflowStatus.PARTIAL_FAILED
        
        return result
    
    async def _run_sampling(
        self,
        queries: list[str],
        brand_name: str,
        content: dict
    ) -> list[dict]:
        """执行采样检测（带重试）"""
        from backend.services.geo_retry_service import RetryConfig, with_retry, RetryableError
        
        results = []
        retry_config = RetryConfig(max_attempts=3, base_delay=1.0)
        
        for query in queries:
            attempt = 0
            max_attempts = retry_config.max_attempts
            
            while attempt < max_attempts:
                try:
                    result = await self.sampling_adapter.search(
                        query=query,
                        brand_name=brand_name,
                        context={"generated_content": content.get("content", "")[:500]}
                    )
                    results.append({
                        "query": result.query,
                        "brand_mentioned": result.brand_mentioned,
                        "brand_rank": result.brand_rank,
                        "has_citation": result.has_citation,
                        "answer_preview": result.answer[:200] if result.answer else None
                    })
                    break
                except Exception as e:
                    attempt += 1
                    if attempt >= max_attempts:
                        logger.warning(f"采样查询 '{query}' 重试 {max_attempts} 次后失败: {e}")
                        results.append({
                            "query": query,
                            "error": str(e),
                            "attempts": attempt
                        })
                    else:
                        delay = retry_config.get_delay(attempt)
                        logger.warning(f"采样查询 '{query}' 失败，{delay:.1f}s 后重试...")
                        await asyncio.sleep(delay)
        
        return results
    
    async def _run_publish(
        self,
        content: dict,
        platforms: list[str]
    ) -> list[dict]:
        """执行多平台发布（带重试）"""
        from backend.services.publishers.publisher_factory import PublisherFactory
        from backend.services.sqlite_platform_config_service import SQLitePlatformConfigService
        from backend.services.geo_retry_service import RetryConfig
        
        results = []
        retry_config = RetryConfig(max_attempts=2, base_delay=2.0)  # 发布重试次数较少
        
        configs = {}
        try:
            config_service = SQLitePlatformConfigService()
            configs = config_service.get_user_platform_configs(self._current_user_id or 0)
        except Exception:
            pass
        
        content_data = {
            "title": content.get("title", ""),
            "content": content.get("content", "")
        }
        
        for platform in platforms:
            publisher = None
            try:
                publisher = PublisherFactory.get_publisher(platform)
                if publisher is None:
                    results.append({"platform": platform, "success": False, "error": f"平台 {platform} 不支持"})
                    continue
            except Exception as e:
                results.append({"platform": platform, "success": False, "error": str(e)})
                continue
            
            platform_config = configs.get("platforms", {}).get(platform, {})
            if not platform_config.get("configured"):
                results.append({"platform": platform, "success": False, "error": f"平台 {platform} 未配置"})
                continue
            
            # 带重试的发布
            attempt = 0
            max_attempts = retry_config.max_attempts
            publish_result = None
            
            while attempt < max_attempts:
                try:
                    publish_result = await publisher.publish(
                        content_data=content_data,
                        platform_config=platform_config
                    )
                    break
                except Exception as e:
                    attempt += 1
                    if attempt >= max_attempts:
                        logger.error(f"发布到 {platform} 重试 {max_attempts} 次后失败: {e}")
                        results.append({
                            "platform": platform,
                            "success": False,
                            "error": str(e),
                            "attempts": attempt
                        })
                    else:
                        delay = retry_config.get_delay(attempt)
                        logger.warning(f"发布到 {platform} 失败，{delay:.1f}s 后重试...")
                        await asyncio.sleep(delay)
            
            if publish_result:
                results.append({
                    "platform": platform,
                    "success": publish_result.get("success", False),
                    "post_id": publish_result.get("post_id"),
                    "url": publish_result.get("url"),
                    "error": publish_result.get("error")
                })
        
        return results
    
    def set_current_user(self, user_id: int):
        """设置当前用户（用于发布）"""
        self._current_user_id = user_id


# 全局单例
_workflow_service: Optional[GEOWorkflowService] = None


def get_geo_workflow_service() -> GEOWorkflowService:
    """获取工作流服务单例"""
    global _workflow_service
    if _workflow_service is None:
        _workflow_service = GEOWorkflowService()
    return _workflow_service
