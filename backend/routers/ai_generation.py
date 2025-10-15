#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
AI生成API路由

提供AI内容生成相关的API接口
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from typing import List, Optional, Dict, Any
import sys
import os
import json

# 添加项目根目录到Python路径
sys.path.append(os.path.join(os.path.dirname(__file__), '../../'))

from backend.core.database import get_db, get_async_db, GeneratedContent
from modules.core.database import CollectedData
from models.schemas import (
    BaseResponse, ErrorResponse,
    GeneratedContentCreate, GeneratedContentResponse, GeneratedContentList,
    AIGenerateRequest, ContentOptimizationRequest
)
from middleware.auth_middleware import get_current_user

# 导入原有的AI生成模块
try:
    sys.path.append(os.path.join(os.path.dirname(__file__), '../../modules'))
    from ai_models.ai_generator import AIContentGenerator, GenerationConfig
except ImportError:
    AIContentGenerator = None
    GenerationConfig = None

router = APIRouter()

# 内部工具：加载当前用户的AI配置
async def _load_ai_config(db: AsyncSession, user_id: str) -> Dict[str, Any]:
    """从数据库加载AI配置，结构与前端一致"""
    # 默认配置
    ai_config = {
        "provider": "openai",
        "apiKey": "",
        "apiEndpoint": "",
        "defaultModel": "gpt-3.5-turbo",
        "maxTokens": 2000,
        "temperature": 0.7,
        "timeout": 30
    }
    try:
        query = text(
            """
            SELECT config_key, config_value 
            FROM user_configs 
            WHERE user_id = :user_id AND config_key LIKE 'ai_%'
            """
        )
        result = await db.execute(query, {"user_id": user_id})
        rows = result.fetchall()
        for row in rows:
            key = row.config_key.replace("ai_", "")
            if key in ai_config:
                try:
                    ai_config[key] = json.loads(row.config_value)
                except Exception:
                    ai_config[key] = row.config_value
    except Exception:
        # 若查询失败（例如表不存在或列不匹配），回滚事务以解除事务中断状态
        try:
            await db.rollback()
        except Exception:
            # 忽略回滚中的异常，保持默认配置
            pass
        # 读取失败时保留默认配置
        pass
    return ai_config

@router.get("/health", response_model=BaseResponse)
async def health_check():
    """健康检查"""
    return BaseResponse(message="AI生成服务正常")

@router.post("/generate-title", response_model=BaseResponse)
async def generate_title(
    source_content: str,
    writing_style: str = "专业",
    content_type: str = "文章",
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """生成标题"""
    try:
        if not AIContentGenerator:
            raise HTTPException(status_code=500, detail="AI生成模块未正确加载")
        
        # 读取AI配置并实例化生成器
        ai_conf = await _load_ai_config(db, current_user["id"])
        generator = AIContentGenerator(
            api_key=ai_conf.get("apiKey") or os.getenv("OPENAI_API_KEY"),
            base_url=ai_conf.get("apiEndpoint") or os.getenv("OPENAI_BASE_URL"),
            model_name=ai_conf.get("defaultModel") or os.getenv("OPENAI_MODEL")
        )
        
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
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """生成内容"""
    try:
        if not AIContentGenerator:
            raise HTTPException(status_code=500, detail="AI生成模块未正确加载")
        
        # 验证源数据是否属于当前用户（使用 IN 动态占位符，避免 ANY 参数类型问题）
        ids = request.source_data_ids or []
        if not ids:
            raise HTTPException(status_code=400, detail="请提供有效的源数据ID")

        placeholders = ','.join([f":id_{i}" for i in range(len(ids))])
        query_str = f"""
            SELECT id, title, content, platform, url, collected_at
            FROM collected_data 
            WHERE id IN ({placeholders}) AND user_id = :user_id
        """
        params = {f"id_{i}": ids[i] for i in range(len(ids))}
        params["user_id"] = current_user["id"]
        result = await db.execute(text(query_str), params)
        source_data_rows = result.fetchall()
        
        if len(source_data_rows) != len(request.source_data_ids):
            raise HTTPException(status_code=403, detail="部分源数据不存在或无权访问")
        
        # 将Row对象转换为字典列表，解决JSON序列化问题（修正字段映射）
        source_data = []
        for row in source_data_rows:
            source_data.append({
                'id': row.id,
                'title': row.title,
                'content': row.content,
                'platform': getattr(row, 'platform', None),
                'source_url': getattr(row, 'url', None),
                'collected_at': row.collected_at.isoformat() if getattr(row, 'collected_at', None) else None
            })
        
        # 读取AI配置并实例化生成器
        ai_conf = await _load_ai_config(db, current_user["id"])
        generator = AIContentGenerator(
            api_key=ai_conf.get("apiKey") or os.getenv("OPENAI_API_KEY"),
            base_url=ai_conf.get("apiEndpoint") or os.getenv("OPENAI_BASE_URL"),
            model_name=ai_conf.get("defaultModel") or os.getenv("OPENAI_MODEL")
        )
        
        # 准备生成配置
        config = GenerationConfig(
            content_type=request.content_type,
            writing_style=request.style
        )
        
        # 生成内容
        result = generator.generate_content(
            source_data=source_data,
            config=config
        )
        
        # 保存生成的内容，添加用户ID
        insert_query = text("""
            INSERT INTO generated_content (user_id, title, content, summary, tags, platform, content_type, style, source_data_ids, word_count, created_at, updated_at)
            VALUES (:user_id, :title, :content, :summary, :tags, :platform, :content_type, :style, :source_data_ids, :word_count, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            RETURNING id
        """)
        result_db = await db.execute(insert_query, {
            "user_id": current_user["id"],
            "title": result.get('title', ''),
            "content": result.get('content', ''),
            "summary": result.get('summary', ''),
            "tags": result.get('tags', ''),
            "platform": request.platform,
            "content_type": request.content_type,
            "style": request.style,
            "source_data_ids": ','.join(map(str, request.source_data_ids)),
            "word_count": len(result.get('content', ''))
        })
        await db.commit()
        
        content_id = result_db.fetchone().id
        
        return BaseResponse(
            message="内容生成成功",
            data={
                "id": content_id,
                "title": result.get('title', ''),
                "content": result.get('content', ''),
                "word_count": len(result.get('content', '')),
                "user_id": current_user["id"]
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"内容生成失败: {str(e)}")

@router.post("/content", response_model=BaseResponse)
async def create_generated_content(
    content: GeneratedContentCreate,
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """创建生成内容"""
    try:
        insert_query = text("""
            INSERT INTO generated_content (user_id, title, content, summary, tags, platform, content_type, style, source_data_ids, word_count, created_at, updated_at)
            VALUES (:user_id, :title, :content, :summary, :tags, :platform, :content_type, :style, :source_data_ids, :word_count, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            RETURNING id
        """)
        result = await db.execute(insert_query, {
            "user_id": current_user["id"],
            "title": content.title,
            "content": content.content,
            "summary": content.summary,
            "tags": content.tags,
            "platform": content.platform,
            "content_type": content.content_type,
            "style": content.style,
            "source_data_ids": content.source_data_ids,
            "word_count": len(content.content)
        })
        await db.commit()
        
        content_id = result.fetchone().id
        
        return BaseResponse(
            message="内容创建成功",
            data={"id": content_id, "user_id": current_user["id"]}
        )
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"创建失败: {str(e)}")

@router.get("/content", response_model=GeneratedContentList)
async def get_generated_content_list(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(10, ge=1, le=100, description="每页数量"),
    content_type: str = Query(None, description="内容类型筛选"),
    platform: str = Query(None, description="平台筛选"),
    status: str = Query(None, description="状态筛选"),
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """获取生成内容列表（仅返回当前用户的内容）"""
    try:
        # 构建基本查询
        query_str = "SELECT * FROM generated_content WHERE user_id = :user_id"
        params = {"user_id": current_user["id"]}
        
        # 添加筛选条件
        if platform:
            query_str += " AND platform = :platform"
            params["platform"] = platform
        if content_type:
            query_str += " AND content_type = :content_type"
            params["content_type"] = content_type
        if status:
            query = query.filter(GeneratedContent.status == status)
        
        # 计算总数
        count_query = f"SELECT COUNT(*) FROM ({query_str}) AS count_query"
        result = await db.execute(text(count_query), params)
        total = result.scalar() or 0
        
        # 添加排序和分页
        query_str += " ORDER BY created_at DESC LIMIT :limit OFFSET :offset"
        params["limit"] = page_size
        params["offset"] = (page - 1) * page_size
        
        # 执行查询
        result = await db.execute(text(query_str), params)
        items = result.fetchall()
        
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
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """获取指定生成内容（仅允许访问当前用户的内容）"""
    try:
        query = text("""
            SELECT * FROM generated_content 
            WHERE id = :content_id AND user_id = :user_id
        """)
        result = await db.execute(query, {
            "content_id": content_id,
            "user_id": current_user["id"]
        })
        content = result.fetchone()
        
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
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """删除生成内容（仅允许删除当前用户的内容）"""
    try:
        # 先检查内容是否存在且属于当前用户
        check_query = text("""
            SELECT id FROM generated_content 
            WHERE id = :content_id AND user_id = :user_id
        """)
        result = await db.execute(check_query, {
            "content_id": content_id,
            "user_id": current_user["id"]
        })
        content = result.fetchone()
        
        if not content:
            raise HTTPException(status_code=404, detail="内容不存在或无权访问")
        
        # 删除内容
        delete_query = text("""
            DELETE FROM generated_content 
            WHERE id = :content_id AND user_id = :user_id
        """)
        await db.execute(delete_query, {
            "content_id": content_id,
            "user_id": current_user["id"]
        })
        await db.commit()
        
        return BaseResponse(message="内容删除成功")
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"删除内容失败: {str(e)}")

@router.post("/optimize-content", response_model=BaseResponse)
async def optimize_content(
    request: ContentOptimizationRequest,
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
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
    db: AsyncSession = Depends(get_async_db)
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
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """获取生成内容列表（仅返回当前用户的数据）"""
    try:
        # 构建基本查询
        query_str = "SELECT * FROM generated_content WHERE user_id = :user_id"
        params = {"user_id": current_user["id"]}
        
        # 内容类型筛选
        if content_type:
            query_str += " AND content_type = :content_type"
            params["content_type"] = content_type
        
        # 写作风格筛选
        if writing_style:
            query_str += " AND writing_style = :writing_style"
            params["writing_style"] = writing_style
        
        # 总数统计
        count_query = f"SELECT COUNT(*) FROM ({query_str}) AS count_query"
        result = await db.execute(text(count_query), params)
        total = result.scalar() or 0
        
        # 添加排序和分页
        query_str += " ORDER BY created_at DESC LIMIT :limit OFFSET :offset"
        params["limit"] = page_size
        params["offset"] = (page - 1) * page_size
        
        # 执行查询
        result = await db.execute(text(query_str), params)
        items = result.fetchall()
        
        # 转换为响应模型
        result_items = []
        for item in items:
            result_items.append({
                "id": item.id,
                "title": item.title,
                "content": item.content,
                "content_type": item.content_type,
                "writing_style": item.writing_style if hasattr(item, "writing_style") else None,
                "platform": item.platform if hasattr(item, "platform") else None,
                "status": item.status if hasattr(item, "status") else None,
                "created_at": item.created_at,
                "updated_at": item.updated_at if hasattr(item, "updated_at") else None,
                "user_id": item.user_id
            })
            
        return GeneratedContentList(
            items=result_items,
            total=total,
            page=page,
            page_size=page_size
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取生成内容失败: {str(e)}")

@router.get("/{content_id}", response_model=GeneratedContentResponse)
async def get_generated_content_detail(
    content_id: int,
    db: AsyncSession = Depends(get_async_db)
):
    """获取生成内容详情"""
    try:
        query = text("SELECT * FROM generated_content WHERE id = :content_id")
        result = await db.execute(query, {"content_id": content_id})
        item = result.fetchone()
        
        if not item:
            raise HTTPException(status_code=404, detail="内容不存在")
        
        return GeneratedContentResponse.from_orm(item)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取内容详情失败: {str(e)}")

@router.delete("/{content_id}", response_model=BaseResponse)
async def delete_generated_content_by_id(
    content_id: int,
    db: AsyncSession = Depends(get_async_db)
):
    """删除生成内容"""
    try:
        # 先检查内容是否存在
        check_query = text("SELECT id FROM generated_content WHERE id = :content_id")
        result = await db.execute(check_query, {"content_id": content_id})
        item = result.fetchone()
        
        if not item:
            raise HTTPException(status_code=404, detail="内容不存在")
        
        # 删除内容
        delete_query = text("DELETE FROM generated_content WHERE id = :content_id")
        await db.execute(delete_query, {"content_id": content_id})
        await db.commit()
        
        return BaseResponse(message="内容删除成功")
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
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