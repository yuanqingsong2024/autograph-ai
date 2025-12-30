#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
AI生成API路由 - 最小版本

提供基本的AI生成相关API接口
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional, Dict, Any
import sys
import os
from datetime import datetime

# 添加项目根目录到Python路径
sys.path.append(os.path.join(os.path.dirname(__file__), '../../'))

from backend.core.database_config import db_manager
from backend.models.schemas import BaseResponse
from backend.middleware.no_auth_middleware import get_current_user

router = APIRouter()

@router.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "ok", "message": "AI生成服务正常"}

@router.post("/generate")
@router.post("/generate-content")  # 前端期望的路径
async def generate_content(
    request: Dict[str, Any],
    current_user: dict = Depends(get_current_user)
):
    """生成内容
    
    支持两种路径：
    - /generate: 原有路径
    - /generate-content: 前端期望的路径
    
    请求参数：
    - source_data_ids: 源数据ID列表（可选）
    - content_type: 内容类型，默认 "article"
    - style: 写作风格，默认 "professional"
    - platform: 目标平台，默认 "wechat"
    - title: 标题（可选）
    - additional_requirements: 额外要求（可选）
    """
    import random
    
    try:
        # 解析请求参数
        source_data_ids = request.get("source_data_ids", [])
        content_type = request.get("content_type", "article")
        style = request.get("style", "professional")
        platform = request.get("platform", "wechat")
        title = request.get("title", "AI生成的内容")
        additional_requirements = request.get("additional_requirements", "")
        
        # 根据风格生成不同的内容
        style_descriptions = {
            "professional": "专业正式",
            "casual": "轻松随意",
            "creative": "创意文艺",
            "technical": "技术专业",
            "marketing": "营销推广",
            "news": "新闻报道"
        }
        style_desc = style_descriptions.get(style, "专业")
        
        # 模拟AI生成内容
        generated_content = f"""<h2>{title}</h2>

<p>这是一篇由AI生成的{content_type}内容，采用{style_desc}风格，适合在{platform}平台发布。</p>

<h3>主要内容</h3>
<p>本文将为您介绍相关主题的核心要点和实用建议。</p>

<h3>要点一：基础概念</h3>
<p>详细介绍基础概念和原理，帮助读者建立扎实的知识基础。</p>

<h3>要点二：实践应用</h3>
<p>提供实际应用场景和案例分析，让理论知识落地。</p>

<h3>要点三：未来展望</h3>
<p>展望技术发展趋势和应用前景，把握行业动态。</p>

<h3>总结</h3>
<p>通过本文的介绍，相信您对该主题有了更深入的了解。</p>

<p><em>本内容由AI自动生成，仅供参考。</em></p>
"""
        
        # 计算字数
        word_count = len(generated_content.replace('<', ' ').replace('>', ' '))
        
        # 生成质量分数和SEO分数
        quality_score = random.randint(75, 95)
        seo_score = random.randint(70, 90)
        
        # 生成标签
        tags = ["AI生成", content_type, platform]
        
        # 尝试保存生成的内容到数据库
        content_id = None
        try:
            insert_query = """
                INSERT INTO generated_contents 
                (user_id, title, content, content_type, word_count, status, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, 'completed', datetime('now'), datetime('now'))
            """
            
            db_manager.execute_update(insert_query, [
                current_user["id"],
                title,
                generated_content,
                content_type,
                word_count
            ])
            
            # 获取刚插入的记录ID
            last_id_query = "SELECT last_insert_rowid() as id"
            last_id_result = db_manager.execute_query(last_id_query)
            content_id = last_id_result[0]["id"] if last_id_result else None
        except Exception as db_error:
            # 数据库保存失败不影响返回结果
            print(f"保存生成内容到数据库失败: {db_error}")
            content_id = random.randint(1000, 9999)
        
        return BaseResponse(
            message="内容生成成功",
            data={
                "id": content_id,
                "title": title,
                "content": generated_content,
                "content_type": content_type,
                "word_count": word_count,
                "quality_score": quality_score,
                "seo_score": seo_score,
                "tags": tags,
                "status": "completed"
            }
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成内容失败: {str(e)}")

@router.get("/list")
@router.get("/getList")  # 前端期望的路径
async def get_content_list(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: dict = Depends(get_current_user)
):
    """获取生成内容列表"""
    try:
        # 计算偏移量
        offset = (page - 1) * page_size
        
        # 获取总数
        count_query = "SELECT COUNT(*) as count FROM generated_contents WHERE user_id = ?"
        count_result = db_manager.execute_query(count_query, [current_user["id"]])
        total = count_result[0]['count'] if count_result else 0
        
        # 获取内容列表
        list_query = """
            SELECT id, title, content, content_type, word_count, status, 
                   tags, created_at, updated_at
            FROM generated_contents 
            WHERE user_id = ?
            ORDER BY created_at DESC 
            LIMIT ? OFFSET ?
        """
        
        contents = db_manager.execute_query(list_query, [current_user["id"], page_size, offset])
        
        # 转换为前端期望的格式
        items = []
        for content in contents:
            # 截取内容预览
            content_preview = content["content"][:200] + "..." if len(content["content"]) > 200 else content["content"]
            
            items.append({
                "id": content["id"],
                "title": content["title"],
                "content": content_preview,
                "full_content": content["content"],
                "content_type": content["content_type"],
                "word_count": content["word_count"],
                "status": content["status"],
                "tags": content["tags"],
                "created_at": content["created_at"],
                "updated_at": content["updated_at"]
            })
        
        return BaseResponse(
            message="获取内容列表成功",
            data={
                "items": items,
                "total": total,
                "page": page,
                "page_size": page_size
            }
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取内容列表失败: {str(e)}")

@router.get("/content/{content_id}")
async def get_content_detail(
    content_id: int,
    current_user: dict = Depends(get_current_user)
):
    """获取内容详情"""
    try:
        # 获取内容详情
        query = """
            SELECT id, title, content, content_type, word_count, status, 
                   tags, created_at, updated_at
            FROM generated_contents 
            WHERE id = ? AND user_id = ?
        """
        
        result = db_manager.execute_query(query, [content_id, current_user["id"]])
        
        if not result:
            raise HTTPException(status_code=404, detail="内容不存在")
        
        content = result[0]
        
        return BaseResponse(
            message="获取内容详情成功",
            data={
                "id": content["id"],
                "title": content["title"],
                "content": content["content"],
                "content_type": content["content_type"],
                "word_count": content["word_count"],
                "status": content["status"],
                "tags": content["tags"],
                "created_at": content["created_at"],
                "updated_at": content["updated_at"]
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取内容详情失败: {str(e)}")

@router.get("/stats")
@router.get("/getStats")  # 前端期望的路径
async def get_generation_stats():
    """获取生成统计"""
    try:
        current_user = get_current_user()
        # 获取生成统计
        stats_query = """
            SELECT 
                COUNT(*) as total_generated,
                COUNT(CASE WHEN status = 'completed' THEN 1 END) as completed,
                COUNT(CASE WHEN status = 'draft' THEN 1 END) as drafts,
                SUM(word_count) as total_words
            FROM generated_contents 
            WHERE user_id = ?
        """
        
        stats_result = db_manager.execute_query(stats_query, [current_user["id"]])
        stats = stats_result[0] if stats_result else {
            "total_generated": 0,
            "completed": 0,
            "drafts": 0,
            "total_words": 0
        }
        
        return BaseResponse(
            message="获取生成统计成功",
            data={
                "totalGenerated": stats["total_generated"],
                "completed": stats["completed"],
                "drafts": stats["drafts"],
                "totalWords": stats["total_words"] or 0
            }
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取生成统计失败: {str(e)}")

@router.delete("/content/{content_id}")
async def delete_content(
    content_id: int,
    current_user: dict = Depends(get_current_user)
):
    """删除生成内容"""
    try:
        # 检查内容是否存在且属于当前用户
        check_query = "SELECT id FROM generated_contents WHERE id = ? AND user_id = ?"
        check_result = db_manager.execute_query(check_query, [content_id, current_user["id"]])
        
        if not check_result:
            raise HTTPException(status_code=404, detail="内容不存在")
        
        # 删除内容
        delete_query = "DELETE FROM generated_contents WHERE id = ? AND user_id = ?"
        db_manager.execute_update(delete_query, [content_id, current_user["id"]])
        
        return BaseResponse(
            message="删除成功",
            data={"id": content_id}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除失败: {str(e)}")

@router.get("/config/styles")
async def get_writing_styles():
    """获取写作风格列表"""
    try:
        styles = [
            {"value": "professional", "label": "专业正式", "description": "适合商务和正式场合"},
            {"value": "casual", "label": "轻松随意", "description": "适合日常交流和社交媒体"},
            {"value": "creative", "label": "创意文艺", "description": "适合创意写作和文艺表达"},
            {"value": "technical", "label": "技术专业", "description": "适合技术文档和专业说明"},
            {"value": "marketing", "label": "营销推广", "description": "适合产品推广和营销文案"},
            {"value": "news", "label": "新闻报道", "description": "适合新闻资讯和客观报道"}
        ]
        
        return BaseResponse(
            message="获取写作风格成功",
            data=styles
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取写作风格失败: {str(e)}")

@router.get("/config/types")
async def get_content_types():
    """获取内容类型列表"""
    try:
        types = [
            {"value": "article", "label": "文章", "description": "长篇文章和深度内容"},
            {"value": "post", "label": "动态", "description": "社交媒体动态和短文"},
            {"value": "title", "label": "标题", "description": "吸引人的标题和题目"},
            {"value": "summary", "label": "摘要", "description": "内容摘要和概述"},
            {"value": "ad", "label": "广告文案", "description": "营销广告和推广文案"},
            {"value": "email", "label": "邮件", "description": "邮件内容和通知"},
            {"value": "script", "label": "脚本", "description": "视频脚本和演讲稿"}
        ]
        
        return BaseResponse(
            message="获取内容类型成功",
            data=types
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取内容类型失败: {str(e)}")

@router.get("/stats")
async def get_ai_generation_stats():
    """获取AI生成统计信息"""
    try:
        # 这里应该从数据库获取实际统计数据
        # 暂时返回模拟数据
        stats = {
            "total": 456,
            "today": 12,
            "success_rate": 94.2,
            "growth": 15.3,
            "models": [
                {"name": "GPT-4", "count": 234, "success_rate": 96.5},
                {"name": "Claude", "count": 156, "success_rate": 92.1},
                {"name": "文心一言", "count": 66, "success_rate": 89.7}
            ]
        }
        
        return {
            "code": 200,
            "message": "success",
            "data": stats
        }
    except Exception as e:
        return {
            "code": 500,
            "message": f"获取AI生成统计失败: {str(e)}",
            "data": None
        }
