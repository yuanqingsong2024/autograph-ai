#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
内容统计API路由
"""

import asyncio
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional

from backend.models.schemas import (
    BaseResponse,
    ContentStatsRequest,
    ContentStatsResponse,
    ContentSaveRequest,
    GeneratedContentResponse,
    GeneratedContentList
)
from backend.repositories.simple_content_repository import SimpleContentRepository, get_simple_content_repository
from backend.services.content_analyzer import ContentStatsCalculator
from backend.utils.data_validator import ErrorHandler

router = APIRouter(prefix="/api/v1/content", tags=["内容统计"])

# 初始化组件
stats_calculator = ContentStatsCalculator()
error_handler = ErrorHandler()


@router.post("/analyze", response_model=ContentStatsResponse, summary="分析内容统计")
async def analyze_content(request: ContentStatsRequest):
    """
    实时分析内容统计数据（不保存到数据库）
    
    - **content**: 要分析的内容文本
    - **title**: 内容标题（可选）
    - **keywords**: 关键词列表（可选）
    
    返回包含字数、质量评分、SEO评分等统计信息
    """
    try:
        # 直接使用统计计算器进行分析
        stats = stats_calculator.calculate_all_stats(
            content=request.content,
            title=request.title or "",
            keywords=request.keywords or []
        )
        
        return ContentStatsResponse(
            word_count=stats['word_count'],
            char_count=stats['char_count'],
            sentence_count=stats['sentence_count'],
            paragraph_count=stats['paragraph_count'],
            quality_score=stats['quality_score'],
            quality_details=stats['quality_details'],
            seo_score=stats['seo_score'],
            seo_details=stats['seo_details'],
            basic_stats=stats['basic_stats']
        )
    except Exception as e:
        # 使用错误处理器返回默认值
        error_result = error_handler.handle_content_analysis_error(e)
        return ContentStatsResponse(
            word_count=error_result['word_count'],
            char_count=error_result['char_count'],
            sentence_count=error_result['sentence_count'],
            paragraph_count=error_result['paragraph_count'],
            quality_score=error_result['quality_score'],
            quality_details=error_result['quality_details'],
            seo_score=error_result['seo_score'],
            seo_details=error_result['seo_details'],
            basic_stats=error_result['basic_stats']
        )


@router.post("/", response_model=BaseResponse, summary="创建生成内容")
async def create_content(
    request: ContentSaveRequest,
    content_repo: SimpleContentRepository = Depends(get_simple_content_repository)
):
    """
    创建新的生成内容记录
    
    - **title**: 内容标题
    - **content**: 内容正文
    - **content_type**: 内容类型（默认: article）
    - **target_platform**: 目标平台（可选）
    - **keywords**: 关键词列表（可选）
    - **source_data_ids**: 源数据ID列表（可选）
    - **generation_params**: 生成参数（可选）
    """
    try:
        # 准备内容数据
        content_data = {
            'title': request.title,
            'content': request.content,
            'content_type': request.content_type,
            'target_platform': request.target_platform,
            'keywords': request.keywords or [],
            'source_data_ids': request.source_data_ids or [],
            'generation_params': request.generation_params or {},
            'user_id': 1  # 默认用户ID，实际应用中应从认证信息获取
        }
        
        # 创建内容记录
        saved_content = content_repo.create_content(content_data)
        
        return BaseResponse(
            success=True,
            message="内容创建成功",
            data=saved_content
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"创建内容失败: {str(e)}"
        )


@router.post("/save", response_model=BaseResponse, summary="保存生成内容")
async def save_content(
    request: ContentSaveRequest,
    content_repo: SimpleContentRepository = Depends(get_simple_content_repository)
):
    """
    保存生成的内容到数据库（兼容旧接口）
    
    - **title**: 内容标题
    - **content**: 内容正文
    - **content_type**: 内容类型（默认: article）
    - **target_platform**: 目标平台（可选）
    - **keywords**: 关键词列表（可选）
    - **source_data_ids**: 源数据ID列表（可选）
    - **generation_params**: 生成参数（可选）
    """
    # 重定向到创建接口
    return await create_content(request, content_repo)


@router.get("/", response_model=BaseResponse, summary="获取内容列表")
async def get_content_list(
    page: int = 1, 
    page_size: int = 20,
    status: Optional[str] = None,
    content_type: Optional[str] = None,
    platform: Optional[str] = None,
    content_repo: SimpleContentRepository = Depends(get_simple_content_repository)
):
    """
    获取生成内容列表
    
    - **page**: 页码（默认: 1）
    - **page_size**: 每页数量（默认: 20）
    - **status**: 状态过滤（可选）
    - **content_type**: 内容类型过滤（可选）
    - **platform**: 平台过滤（可选）
    """
    try:
        if page < 1:
            page = 1
        if page_size < 1 or page_size > 100:
            page_size = 20
            
        # 获取内容列表
        content_list = content_repo.get_content_list(
            user_id=1,  # 默认用户ID
            page=page,
            page_size=page_size,
            status=status,
            content_type=content_type,
            platform=platform
        )
        
        return BaseResponse(
            success=True,
            message="获取内容列表成功",
            data=content_list
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取内容列表失败: {str(e)}"
        )


@router.get("/list", response_model=BaseResponse, summary="获取内容列表")
async def get_content_list_legacy(
    page: int = 1, 
    page_size: int = 20,
    content_repo: SimpleContentRepository = Depends(get_simple_content_repository)
):
    """
    获取生成内容列表（兼容旧接口）
    
    - **page**: 页码（默认: 1）
    - **page_size**: 每页数量（默认: 20）
    """
    # 重定向到新接口
    return await get_content_list(page, page_size, None, None, None, content_repo)


@router.get("/{content_id}", response_model=BaseResponse, summary="获取单个内容")
async def get_content(
    content_id: int,
    content_repo: SimpleContentRepository = Depends(get_simple_content_repository)
):
    """
    根据ID获取单个内容详情
    
    - **content_id**: 内容ID
    """
    try:
        content = content_repo.get_content_by_id(content_id)
        
        if not content:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="内容不存在"
            )
        
        return BaseResponse(
            success=True,
            message="获取内容成功",
            data=content
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取内容失败: {str(e)}"
        )


@router.put("/{content_id}/stats", response_model=BaseResponse, summary="更新内容统计")
async def update_content_stats(
    content_id: int, 
    request: ContentStatsRequest,
    content_repo: SimpleContentRepository = Depends(get_simple_content_repository)
):
    """
    更新指定内容的统计数据
    
    - **content_id**: 内容ID
    - **content**: 更新后的内容文本
    - **title**: 更新后的标题（可选）
    - **keywords**: 关键词列表（可选）
    """
    try:
        updated_content = content_repo.update_content_stats(
            content_id=content_id,
            content=request.content,
            title=request.title or "",
            keywords=request.keywords or []
        )
        
        if not updated_content:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"内容不存在: {content_id}"
            )
        
        return BaseResponse(
            success=True,
            message="内容统计更新成功",
            data=updated_content
        )
    except HTTPException:
        raise
    except Exception as e:
        if "not found" in str(e).lower() or "不存在" in str(e):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=str(e)
            )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"更新内容统计失败: {str(e)}"
        )


@router.post("/batch-analyze", response_model=BaseResponse, summary="批量分析内容")
async def batch_analyze_content(requests: List[ContentStatsRequest]):
    """
    批量分析多个内容的统计数据
    
    - **requests**: 内容分析请求列表
    """
    try:
        if len(requests) > 10:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="批量分析最多支持10个内容"
            )
        
        content_service = get_content_service()
        results = []
        for req in requests:
            stats = await content_service.analyze_content_stats(
                content=req.content,
                title=req.title or "",
                keywords=req.keywords or []
            )
            results.append(stats.dict())
        
        content_service.db.close()
        return BaseResponse(
            success=True,
            message="批量分析完成",
            data=results
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"批量分析失败: {str(e)}"
        )


@router.get("/stats/summary", response_model=BaseResponse, summary="获取统计摘要")
async def get_stats_summary(
    content_repo: SimpleContentRepository = Depends(get_simple_content_repository)
):
    """
    获取内容统计摘要信息
    
    包括总数、平均评分、质量分布等
    """
    try:
        # 使用ContentRepository的统计方法
        summary = content_repo.get_content_statistics(user_id=1)
        
        return BaseResponse(
            success=True,
            message="获取统计摘要成功",
            data=summary
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取统计摘要失败: {str(e)}"
        )