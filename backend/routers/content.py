#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
内容管理 API 路由
提供内容生成、列表、详情等接口
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional, Dict, Any
from datetime import datetime
import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), "../../"))

from backend.core.database_config import db_manager
from backend.models.schemas import BaseResponse
from backend.middleware.auth_middleware import get_current_user

import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/content", tags=["内容管理"])


@router.get("/list")
async def get_content_list(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    current_user: dict = Depends(get_current_user),
):
    """获取生成内容列表"""
    try:
        offset = (page - 1) * size
        
        # 获取总数
        count_query = "SELECT COUNT(*) as cnt FROM generated_content WHERE user_id = ?"
        count_result = db_manager.execute_query(count_query, [current_user["id"]])
        total = count_result[0]["cnt"] if count_result else 0
        
        # 获取内容列表
        list_query = """
            SELECT id, title, content, platform, status, word_count, 
                   created_at, updated_at
            FROM generated_content
            WHERE user_id = ?
            ORDER BY created_at DESC
            LIMIT ? OFFSET ?
        """
        contents = db_manager.execute_query(list_query, [current_user["id"], size, offset])
        
        items = []
        for c in contents:
            items.append({
                "id": c["id"],
                "title": c.get("title") or "",
                "content": c.get("content") or "",
                "platform": c.get("platform") or "",
                "status": c.get("status") or "draft",
                "word_count": c.get("word_count") or 0,
                "created_at": c.get("created_at"),
                "updated_at": c.get("updated_at"),
            })
        
        return BaseResponse(
            message="获取成功",
            data={"items": items, "total": total, "page": page, "size": size}
        )
    except Exception as e:
        logger.error(f"获取内容列表失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取失败: {str(e)}")


@router.get("/{content_id}")
async def get_content_detail(
    content_id: int,
    current_user: dict = Depends(get_current_user),
):
    """获取内容详情"""
    try:
        query = "SELECT * FROM generated_content WHERE id = ? AND user_id = ?"
        result = db_manager.execute_query(query, [content_id, current_user["id"]])
        
        if not result:
            raise HTTPException(status_code=404, detail="内容不存在")
        
        c = result[0]
        return BaseResponse(
            message="获取成功",
            data={
                "id": c["id"],
                "title": c.get("title") or "",
                "content": c.get("content") or "",
                "platform": c.get("platform") or "",
                "status": c.get("status") or "draft",
                "word_count": c.get("word_count") or 0,
                "created_at": c.get("created_at"),
                "updated_at": c.get("updated_at"),
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取内容详情失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取失败: {str(e)}")


@router.delete("/{content_id}")
async def delete_content(
    content_id: int,
    current_user: dict = Depends(get_current_user),
):
    """删除内容"""
    try:
        # 检查是否存在
        check_query = "SELECT id FROM generated_content WHERE id = ? AND user_id = ?"
        check_result = db_manager.execute_query(check_query, [content_id, current_user["id"]])
        
        if not check_result:
            raise HTTPException(status_code=404, detail="内容不存在")
        
        # 删除
        delete_query = "DELETE FROM generated_content WHERE id = ? AND user_id = ?"
        db_manager.execute_update(delete_query, [content_id, current_user["id"]])
        
        return BaseResponse(message="删除成功", data={"id": content_id})
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除内容失败: {e}")
        raise HTTPException(status_code=500, detail=f"删除失败: {str(e)}")


@router.post("/generate")
async def generate_content(
    request: Dict[str, Any],
    current_user: dict = Depends(get_current_user),
):
    """生成内容（AI 生成）"""
    try:
        keyword = request.get("keyword") or request.get("keyword")
        platform = request.get("platform", "blog")
        style = request.get("style", "informative")
        
        if not keyword:
            raise HTTPException(status_code=400, detail="缺少必要参数: keyword")
        
        # TODO: 调用 AI 生成服务
        # 目前返回模拟数据
        generated_title = f"{keyword} - AI 创作"
        generated_content = f"""# {keyword}

这是一篇关于 {keyword} 的专业文章。

## 摘要
本文将介绍 {keyword} 的核心概念、应用场景和最佳实践。

## 正文
{keyword} 是当前热门的领域，...
"""
        
        # 保存到数据库
        word_count = len(generated_content)
        insert_query = """
            INSERT INTO generated_content 
            (user_id, title, content, platform, status, word_count, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, datetime('now'), datetime('now'))
        """
        result = db_manager.execute_update(
            insert_query,
            [current_user["id"], generated_title, generated_content, platform, "draft", word_count]
        )
        
        return BaseResponse(
            message="内容生成成功",
            data={
                "id": result.lastrowid if hasattr(result, 'lastrowid') else 1,
                "title": generated_title,
                "content": generated_content,
                "platform": platform,
                "status": "draft",
                "word_count": word_count,
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"生成内容失败: {e}")
        raise HTTPException(status_code=500, detail=f"生成失败: {str(e)}")
