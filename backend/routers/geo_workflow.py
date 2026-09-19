"""
GEO 工作流 API 路由

提供生成 → 采样 → 发布的完整工作流接口。
"""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional

from backend.middleware.auth_middleware import get_current_user

router = APIRouter(prefix="/api/v1/geo-workflow", tags=["GEO 工作流"])


class WorkflowConfigRequest(BaseModel):
    """工作流配置"""
    generation_type: str = "article"  # article, faq, product_comparison, video_script
    sampling_queries: list[str] = []
    sampling_brand_name: str = ""
    publish_platforms: list[str] = ["wechat"]
    sampling_enabled: bool = True
    publish_enabled: bool = True


class WorkflowExecuteRequest(BaseModel):
    """工作流执行请求"""
    snapshot_id: int
    question_ids: list[int]
    input_params: dict
    config: Optional[WorkflowConfigRequest] = None


class WorkflowResultResponse(BaseModel):
    """工作流结果"""
    status: str
    content: Optional[dict] = None
    sampling_results: list[dict] = []
    publish_results: list[dict] = []
    errors: list[str] = []
    started_at: Optional[str] = None
    completed_at: Optional[str] = None


@router.post("/execute", response_model=dict)
async def execute_workflow(
    request: WorkflowExecuteRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    执行 GEO 完整工作流：生成 → 采样 → 发布
    
    - snapshot_id: 知识快照 ID
    - question_ids: 问题 ID 列表
    - input_params: 生成参数（包含 entity 等）
    - config: 工作流配置（可选）
    
    Returns:
        工作流执行结果
    """
    try:
        # 导入工作流服务
        from backend.services.geo_workflow_service import (
            get_geo_workflow_service,
            WorkflowConfig
        )
        
        # 获取知识快照
        from backend.repositories.geo_question_set_repository import GEOQuestionSetRepository
        from backend.core.database import get_db_session
        
        with get_db_session() as db:
            repo = GEOQuestionSetRepository(db)
            snapshot = repo.get_snapshot(request.snapshot_id)
            
            if snapshot is None:
                raise HTTPException(
                    status_code=404,
                    detail=f"知识快照 {request.snapshot_id} 不存在"
                )
        
        # 构建配置
        if request.config:
            config = WorkflowConfig(
                generation_type=request.config.generation_type,
                sampling_queries=request.config.sampling_queries,
                sampling_brand_name=request.config.sampling_brand_name,
                publish_platforms=request.config.publish_platforms,
                sampling_enabled=request.config.sampling_enabled,
                publish_enabled=request.config.publish_enabled
            )
        else:
            config = None
        
        # 获取工作流服务
        service = get_geo_workflow_service()
        service.set_current_user(current_user["id"])
        
        # 执行工作流
        result = await service.execute(
            snapshot=snapshot,
            question_ids=request.question_ids,
            input_params=request.input_params,
            config=config
        )
        
        return {
            "success": True,
            "data": {
                "status": result.status.value,
                "content": result.content,
                "sampling_results": result.sampling_results,
                "publish_results": result.publish_results,
                "errors": result.errors,
                "started_at": result.started_at.isoformat() if result.started_at else None,
                "completed_at": result.completed_at.isoformat() if result.completed_at else None
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"工作流执行失败: {str(e)}")


@router.get("/generate-only")
async def generate_only(
    snapshot_id: int,
    question_ids: str,  # comma-separated
    generation_type: str = "article",
    entity: str = "",
    current_user: dict = Depends(get_current_user)
):
    """
    仅执行内容生成（不采样不发布）
    
    用于快速预览生成结果。
    """
    try:
        from backend.services.geo_generation_service import GEOGenerationService
        from backend.repositories.geo_question_set_repository import GEOQuestionSetRepository
        from backend.core.database import get_db_session
        
        # 解析 question_ids
        qids = [int(q.strip()) for q in question_ids.split(",") if q.strip()]
        
        with get_db_session() as db:
            repo = GEOQuestionSetRepository(db)
            snapshot = repo.get_snapshot(snapshot_id)
            
            if snapshot is None:
                raise HTTPException(
                    status_code=404,
                    detail=f"知识快照 {snapshot_id} 不存在"
                )
        
        service = GEOGenerationService()
        input_params = {"entity": entity}
        
        content = service.generate(
            generation_type=generation_type,
            snapshot=snapshot,
            question_ids=qids,
            input_params=input_params
        )
        
        return {
            "success": True,
            "data": {
                "title": content.get("title"),
                "content": content.get("content"),
                "metadata": content.get("metadata"),
                "structured_fields": content.get("structured_fields")
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成失败: {str(e)}")


@router.post("/sample-only")
async def sample_only(
    queries: list[str],
    brand_name: str,
    content: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """
    仅执行采样检测（不生成不发布）
    
    用于检测品牌在 AI 搜索中的表现。
    """
    try:
        from backend.services.geo_search_adapter import get_geo_search_adapter
        
        adapter = get_geo_search_adapter()
        results = []
        
        for query in queries:
            result = await adapter.search(
                query=query,
                brand_name=brand_name,
                context={"generated_content": content[:500] if content else None}
            )
            results.append({
                "query": result.query,
                "answer": result.answer,
                "brand_mentioned": result.brand_mentioned,
                "brand_rank": result.brand_rank,
                "has_citation": result.has_citation,
                "sources": result.sources,
                "model": result.model
            })
        
        return {
            "success": True,
            "data": {
                "results": results,
                "summary": {
                    "total": len(results),
                    "brand_mentioned_count": sum(1 for r in results if r["brand_mentioned"]),
                    "citation_count": sum(1 for r in results if r["has_citation"])
                }
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"采样失败: {str(e)}")


@router.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "ok", "service": "geo-workflow"}
