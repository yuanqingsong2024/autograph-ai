#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
AI生成API路由

提供AI内容生成相关的API接口
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
import sys
import os

# 添加项目根目录到Python路径
sys.path.append(os.path.join(os.path.dirname(__file__), '../../'))

from core.database import get_db, GeneratedContent, CollectedData
from models.schemas import (
    BaseResponse, ErrorResponse,
    GeneratedContentCreate, GeneratedContentResponse, GeneratedContentList,
    AIGenerateRequest, ContentOptimizationRequest
)
from routers.auth import get_current_user_from_token

# 导入原有的AI生成模块
try:
    sys.path.append(os.path.join(os.path.dirname(__file__), '../../modules'))
    from ai_models.ai_generator import AIContentGenerator, GenerationConfig
except ImportError:
    AIContentGenerator = None
    GenerationConfig = None

router = APIRouter()

@router.get("/health", response_model=BaseResponse)
async def health_check():
    """健康检查"""
    return BaseResponse(message="AI生成服务正常")

@router.post("/generate-title", response_model=BaseResponse)
async def generate_title(
    source_content: str,
    writing_style: str = "专业",
    content_type: str = "文章",
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user_from_token)
):
    """生成标题"""
    try:
        if not AIContentGenerator:
            raise HTTPException(status_code=500, detail="AI生成模块未正确加载")
        
        generator = AIContentGenerator()
        
        # 生成标题
        titles = generator.generate_titles(
            content=source_content,
            style=writing_style,
            content_type=content_type,
            count=5
        )
        
        return BaseResponse(
            message="标题生成成功",
            data={
                "titles": titles,
                "user_id": current_user["id"]
            }
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"标题生成失败: {str(e)}")

@router.post("/generate-content", response_model=BaseResponse)
async def generate_content(
    request: AIGenerateRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user_from_token)
):
    """生成内容"""
    try:
        if not AIContentGenerator:
            raise HTTPException(status_code=500, detail="AI生成模块未正确加载")
        
        # 验证源数据是否属于当前用户
        source_data = db.query(CollectedData).filter(
            CollectedData.id.in_(request.source_data_ids),
            CollectedData.user_id == current_user["id"]  # 添加用户ID过滤
        ).all()
        
        if len(source_data) != len(request.source_data_ids):
            raise HTTPException(status_code=403, detail="部分源数据不存在或无权访问")
        
        generator = AIContentGenerator()
        
        # 准备生成配置
        config = GenerationConfig(
            content_type=request.content_type,
            style=request.style,
            platform=request.platform,
            additional_requirements=request.additional_requirements
        )
        
        # 合并源数据内容
        source_content = "\n\n".join([data.content or data.title for data in source_data])
        
        # 生成内容
        result = generator.generate_content(
            source_content=source_content,
            config=config
        )
        
        # 保存生成的内容，添加用户ID
        db_content = GeneratedContent(
            user_id=current_user["id"],  # 添加用户ID
            title=result.get('title', ''),
            content=result.get('content', ''),
            summary=result.get('summary', ''),
            tags=result.get('tags', ''),
            platform=request.platform,
            content_type=request.content_type,
            style=request.style,
            source_data_ids=','.join(map(str, request.source_data_ids)),
            word_count=len(result.get('content', ''))
        )
        
        db.add(db_content)
        db.commit()
        db.refresh(db_content)
        
        return BaseResponse(
            message="内容生成成功",
            data={
                "id": db_content.id,
                "title": db_content.title,
                "content": db_content.content,
                "word_count": db_content.word_count,
                "user_id": current_user["id"]
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"内容生成失败: {str(e)}")

@router.post("/content", response_model=BaseResponse)
async def create_generated_content(
    content: GeneratedContentCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user_from_token)
):
    """创建生成内容"""
    try:
        db_content = GeneratedContent(
            user_id=current_user["id"],  # 添加用户ID
            title=content.title,
            content=content.content,
            summary=content.summary,
            tags=content.tags,
            platform=content.platform,
            content_type=content.content_type,
            style=content.style,
            source_data_ids=content.source_data_ids,
            word_count=len(content.content)
        )
        
        db.add(db_content)
        db.commit()
        db.refresh(db_content)
        
        return BaseResponse(
            message="内容创建成功",
            data={"id": db_content.id, "user_id": current_user["id"]}
        )
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"创建失败: {str(e)}")

@router.get("/content", response_model=GeneratedContentList)
async def get_generated_content(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(10, ge=1, le=100, description="每页数量"),
    platform: Optional[str] = Query(None, description="平台筛选"),
    content_type: Optional[str] = Query(None, description="内容类型筛选"),
    status: Optional[str] = Query(None, description="状态筛选"),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user_from_token)
):
    """获取生成内容列表（仅返回当前用户的内容）"""
    try:
        # 构建查询，添加用户ID过滤
        query = db.query(GeneratedContent).filter(GeneratedContent.user_id == current_user["id"])
        
        # 添加筛选条件
        if platform:
            query = query.filter(GeneratedContent.platform == platform)
        if content_type:
            query = query.filter(GeneratedContent.content_type == content_type)
        if status:
            query = query.filter(GeneratedContent.status == status)
        
        # 计算总数
        total = query.count()
        
        # 分页查询
        offset = (page - 1) * page_size
        items = query.order_by(GeneratedContent.created_at.desc()).offset(offset).limit(page_size).all()
        
        return GeneratedContentList(
            items=[GeneratedContentResponse.from_orm(item) for item in items],
            total=total,
            page=page,
            page_size=page_size
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"查询失败: {str(e)}")

@router.get("/content/{content_id}", response_model=GeneratedContentResponse)
async def get_generated_content_by_id(
    content_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user_from_token)
):
    """获取指定生成内容（仅允许访问当前用户的内容）"""
    try:
        content = db.query(GeneratedContent).filter(
            GeneratedContent.id == content_id,
            GeneratedContent.user_id == current_user["id"]  # 添加用户ID过滤
        ).first()
        
        if not content:
            raise HTTPException(status_code=404, detail="内容不存在或无权访问")
        
        return GeneratedContentResponse.from_orm(content)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"查询失败: {str(e)}")

@router.delete("/content/{content_id}", response_model=BaseResponse)
async def delete_generated_content(
    content_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user_from_token)
):
    """删除生成内容（仅允许删除当前用户的内容）"""
    try:
        content = db.query(GeneratedContent).filter(
            GeneratedContent.id == content_id,
            GeneratedContent.user_id == current_user["id"]  # 添加用户ID过滤
        ).first()
        
        if not content:
            raise HTTPException(status_code=404, detail="内容不存在或无权访问")
        
        db.delete(content)
        db.commit()
        
        return BaseResponse(message="内容删除成功")
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"删除失败: {str(e)}")
        
        # 创建生成器实例
        generator = AIContentGenerator()
        
        # 创建配置
        config = GenerationConfig(
            content_type=content_type,
            writing_style=writing_style
        )
        
        # 生成标题
        title = generator.generate_title(source_content, config)
        
        return BaseResponse(
            message="标题生成成功",
            data={
                "title": title,
                "source_length": len(source_content),
                "style": writing_style,
                "type": content_type
            }
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"标题生成失败: {str(e)}")

@router.post("/generate-content", response_model=BaseResponse)
async def generate_content(
    request: AIGenerateRequest,
    db: Session = Depends(get_db)
):
    """生成内容"""
    try:
        if not AIContentGenerator:
            raise HTTPException(status_code=500, detail="AI生成模块未正确加载")
        
        # 获取源数据
        source_data = []
        if request.source_data_ids:
            for data_id in request.source_data_ids:
                data = db.query(CollectedData).filter(CollectedData.id == data_id).first()
                if data:
                    source_data.append({
                        'title': data.title,
                        'content': data.content,
                        'platform': data.platform,
                        'url': data.url,
                        'engagement': data.engagement
                    })
        
        if not source_data:
            raise HTTPException(status_code=400, detail="未找到有效的源数据")
        
        # 创建生成器实例
        generator = AIContentGenerator()
        
        # 创建配置
        config = GenerationConfig(
            content_type=request.content_type,
            writing_style=request.writing_style,
            target_length=request.target_length,
            target_audience=request.target_audience,
            tone=request.tone,
            include_keywords=request.keywords,
            temperature=request.temperature
        )
        
        # 生成内容
        result = generator.generate_content(source_data, config)
        
        # 保存到数据库
        db_content = GeneratedContent(
            title=result['title'],
            content=result['content'],
            content_type=request.content_type,
            writing_style=request.writing_style,
            target_length=request.target_length,
            actual_length=result['word_count'],
            keywords=','.join(request.keywords) if request.keywords else '',
            source_data_ids=','.join(map(str, request.source_data_ids))
        )
        db.add(db_content)
        db.commit()
        db.refresh(db_content)
        
        return BaseResponse(
            message="内容生成成功",
            data={
                "id": db_content.id,
                "title": result['title'],
                "content": result['content'],
                "word_count": result['word_count'],
                "generation_time": result['generation_time'],
                "source_count": len(source_data)
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"内容生成失败: {str(e)}")

@router.post("/optimize-content", response_model=BaseResponse)
async def optimize_content(
    request: ContentOptimizationRequest,
    db: Session = Depends(get_db)
):
    """优化内容"""
    try:
        if not AIContentGenerator:
            raise HTTPException(status_code=500, detail="AI生成模块未正确加载")
        
        generator = AIContentGenerator()
        
        # 执行内容优化
        optimized_content = generator.optimize_content(
            request.content,
            request.optimization_type
        )
        
        return BaseResponse(
            message="内容优化成功",
            data={
                "original_length": len(request.content),
                "optimized_length": len(optimized_content),
                "optimized_content": optimized_content,
                "optimization_type": request.optimization_type
            }
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"内容优化失败: {str(e)}")

@router.post("/generate-summary", response_model=BaseResponse)
async def generate_summary(
    content: str,
    max_length: int = Query(200, ge=50, le=1000, description="摘要最大长度"),
    db: Session = Depends(get_db)
):
    """生成摘要"""
    try:
        if not AIContentGenerator:
            raise HTTPException(status_code=500, detail="AI生成模块未正确加载")
        
        generator = AIContentGenerator()
        summary = generator.generate_summary(content, max_length)
        
        return BaseResponse(
            message="摘要生成成功",
            data={
                "summary": summary,
                "original_length": len(content),
                "summary_length": len(summary),
                "compression_ratio": round(len(summary) / len(content), 2)
            }
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"摘要生成失败: {str(e)}")

@router.get("/list", response_model=GeneratedContentList)
async def get_generated_content(
    content_type: Optional[str] = Query(None, description="内容类型筛选"),
    writing_style: Optional[str] = Query(None, description="写作风格筛选"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    db: Session = Depends(get_db)
):
    """获取生成内容列表"""
    try:
        query = db.query(GeneratedContent)
        
        # 内容类型筛选
        if content_type:
            query = query.filter(GeneratedContent.content_type == content_type)
        
        # 写作风格筛选
        if writing_style:
            query = query.filter(GeneratedContent.writing_style == writing_style)
        
        # 总数统计
        total = query.count()
        
        # 分页查询
        offset = (page - 1) * page_size
        items = query.order_by(GeneratedContent.created_at.desc()).offset(offset).limit(page_size).all()
        
        return GeneratedContentList(
            items=[GeneratedContentResponse.from_orm(item) for item in items],
            total=total,
            page=page,
            page_size=page_size
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取生成内容失败: {str(e)}")

@router.get("/{content_id}", response_model=GeneratedContentResponse)
async def get_generated_content_detail(
    content_id: int,
    db: Session = Depends(get_db)
):
    """获取生成内容详情"""
    try:
        item = db.query(GeneratedContent).filter(GeneratedContent.id == content_id).first()
        if not item:
            raise HTTPException(status_code=404, detail="内容不存在")
        
        return GeneratedContentResponse.from_orm(item)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取内容详情失败: {str(e)}")

@router.delete("/{content_id}", response_model=BaseResponse)
async def delete_generated_content(
    content_id: int,
    db: Session = Depends(get_db)
):
    """删除生成内容"""
    try:
        item = db.query(GeneratedContent).filter(GeneratedContent.id == content_id).first()
        if not item:
            raise HTTPException(status_code=404, detail="内容不存在")
        
        db.delete(item)
        db.commit()
        
        return BaseResponse(message="内容删除成功")
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"删除内容失败: {str(e)}")

@router.get("/config/styles", response_model=BaseResponse)
async def get_writing_styles():
    """获取支持的写作风格列表"""
    styles = [
        {"key": "专业", "name": "专业风格", "description": "使用准确的术语，逻辑清晰，论证充分"},
        {"key": "通俗", "name": "通俗风格", "description": "避免专业术语，多用比喻和例子"},
        {"key": "幽默", "name": "幽默风格", "description": "适当使用幽默元素，但保持内容的准确性"},
        {"key": "正式", "name": "正式风格", "description": "用词正式，结构严谨，避免口语化表达"},
        {"key": "创意", "name": "创意风格", "description": "思路新颖，表达方式独特，富有想象力"}
    ]
    
    return BaseResponse(
        message="获取写作风格列表成功",
        data=styles
    )

@router.get("/config/types", response_model=BaseResponse)
async def get_content_types():
    """获取支持的内容类型列表"""
    types = [
        {"key": "新闻报道", "name": "新闻报道", "description": "客观报道事实，包含时间、地点、人物、事件要素"},
        {"key": "科技分析", "name": "科技分析", "description": "深入分析技术原理、发展趋势和应用前景"},
        {"key": "观点评论", "name": "观点评论", "description": "表达明确观点，提供有力论证和分析"},
        {"key": "教程指南", "name": "教程指南", "description": "提供详细步骤和实用建议"},
        {"key": "营销文案", "name": "营销文案", "description": "突出产品优势，激发用户兴趣和购买欲望"}
    ]
    
    return BaseResponse(
        message="获取内容类型列表成功",
        data=types
    )