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
async def generate_content(
    request: Dict[str, Any],
    current_user: dict = Depends(get_current_user)
):
    """生成内容"""
    try:
        content_type = request.get("content_type", "article")
        title = request.get("title", "AI生成的内容")
        
        # 模拟AI生成内容
        generated_content = f"""# {title}

这是一篇由AI生成的{content_type}内容。

## 主要内容

本文将为您介绍相关主题的核心要点和实用建议。

### 要点一：基础概念
详细介绍基础概念和原理。

### 要点二：实践应用
提供实际应用场景和案例分析。

### 要点三：未来展望
展望技术发展趋势和应用前景。

## 总结

通过本文的介绍，相信您对该主题有了更深入的了解。

---
*本内容由AI自动生成，仅供参考。*
"""
        
        # 保存生成的内容
        insert_query = """
            INSERT INTO generated_contents 
            (user_id, title, content, content_type, word_count, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, 'completed', datetime('now'), datetime('now'))
        """
        
        word_count = len(generated_content)
        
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
        
        return BaseResponse(
            message="内容生成成功",
            data={
                "id": content_id,
                "title": title,
                "content": generated_content,
                "content_type": content_type,
                "word_count": word_count,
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
