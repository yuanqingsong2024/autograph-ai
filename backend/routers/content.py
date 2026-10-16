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


@router.get("/{content_id:int}")  # QA R6: 避免吞掉 GET /tags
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


@router.delete("/{content_id:int}")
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
    """生成内容 — 委托真实 ContentGenerator；失败不落假文。

    推荐客户端改用 /api/v1/ai-generation/generate。本端点保留兼容，但不再返回模板假文。
    """
    try:
        keyword = request.get("keyword") or request.get("title") or ""
        platform = request.get("platform", "blog")
        style = request.get("style", "informative")
        content_type = request.get("content_type", "article")

        if not keyword:
            raise HTTPException(status_code=400, detail="缺少必要参数: keyword")

        try:
            from backend.services.content_generator import get_content_generator
        except ImportError:
            from services.content_generator import get_content_generator

        generator = get_content_generator()
        if not generator.has_available_model():
            raise HTTPException(
                status_code=503,
                detail={
                    "error_code": "AI_NOT_CONFIGURED",
                    "message": "暂无可用的 AI 模型，请先配置 API 密钥；或改用 /api/v1/ai-generation/generate",
                },
            )

        title = request.get("title") or f"{keyword}"
        additional = request.get("additional_requirements") or f"围绕关键词「{keyword}」创作专业内容。"

        result = await generator.generate(
            content_type=content_type,
            style=style,
            platform=platform,
            title=title,
            additional_requirements=additional,
            source_content="",
            brand_context="",
            model=request.get("model"),
            max_tokens=request.get("max_tokens", 2000),
            temperature=request.get("temperature", 0.7),
            user_id=current_user["id"],
        )

        generated_content = (result or {}).get("content") or ""
        generated_title = (result or {}).get("title") or title
        if not generated_content.strip():
            raise HTTPException(
                status_code=502,
                detail={"error_code": "AI_EMPTY_RESPONSE", "message": "AI 未返回有效内容"},
            )

        # 拒绝历史模板假文特征（防御性）
        if "这是一篇关于" in generated_content and "的专业文章" in generated_content:
            raise HTTPException(
                status_code=502,
                detail={"error_code": "AI_FAKE_BLOCKED", "message": "检测到模板假文，已拒绝落库"},
            )

        word_count = len(generated_content)
        insert_query = """
            INSERT INTO generated_content 
            (user_id, title, content, platform, status, word_count, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
        """
        db_result = db_manager.execute_update(
            insert_query,
            [current_user["id"], generated_title, generated_content, platform, "draft", word_count],
        )

        return BaseResponse(
            message="内容生成成功",
            data={
                "id": db_result.lastrowid if hasattr(db_result, "lastrowid") else None,
                "title": generated_title,
                "content": generated_content,
                "platform": platform,
                "status": "draft",
                "word_count": word_count,
                "model": (result or {}).get("model"),
            },
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"生成内容失败: {e}")
        raise HTTPException(status_code=500, detail=f"生成失败: {str(e)}")


# =============================================================================
# 内容库多维度筛选
# =============================================================================

@router.get("/list", response_model=BaseResponse)
async def get_content_list_filtered(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    status: Optional[str] = Query(None, description="状态: draft/published/pending"),
    platform: Optional[str] = Query(None, description="平台: wechat/zhihu/xiaohongshu等"),
    tag_id: Optional[int] = Query(None, description="标签ID"),
    date_from: Optional[str] = Query(None, description="开始日期 YYYY-MM-DD"),
    date_to: Optional[str] = Query(None, description="结束日期 YYYY-MM-DD"),
    keyword: Optional[str] = Query(None, description="标题/内容关键词"),
    current_user: dict = Depends(get_current_user),
):
    """
    多维度筛选内容列表

    支持：状态、平台、标签、日期范围、关键词筛选
    """
    try:
        offset = (page - 1) * size
        conditions = ["user_id = ?"]
        params = [current_user["id"]]

        if status:
            conditions.append("status = ?")
            params.append(status)

        if platform:
            conditions.append("platform = ?")
            params.append(platform)

        if date_from:
            conditions.append("created_at >= ?")
            params.append(f"{date_from} 00:00:00")

        if date_to:
            conditions.append("created_at <= ?")
            params.append(f"{date_to} 23:59:59")

        if keyword:
            conditions.append("(title LIKE ? OR content LIKE ?)")
            params.extend([f"%{keyword}%", f"%{keyword}%"])

        where_clause = " AND ".join(conditions)

        # 按标签筛选需要 JOIN
        if tag_id:
            where_clause = f"""
                content_id IN (
                    SELECT content_id FROM content_tag_relations WHERE tag_id = ?
                ) AND {where_clause}
            """
            params = [tag_id] + params

        # 获取总数
        count_query = f"SELECT COUNT(*) as cnt FROM generated_content WHERE {where_clause}"
        count_result = db_manager.execute_query(count_query, params)
        total = count_result[0]["cnt"] if count_result else 0

        # 获取内容列表
        list_query = f"""
            SELECT id, title, content, platform, status, word_count, 
                   created_at, updated_at
            FROM generated_content
            WHERE {where_clause}
            ORDER BY created_at DESC
            LIMIT ? OFFSET ?
        """
        contents = db_manager.execute_query(list_query, params + [size, offset])

        items = []
        for c in contents:
            # 获取标签
            tag_query = """
                SELECT t.id, t.name, t.color 
                FROM content_tags t
                JOIN content_tag_relations r ON t.id = r.tag_id
                WHERE r.content_id = ?
            """
            tags = db_manager.execute_query(tag_query, [c["id"]])

            items.append({
                "id": c["id"],
                "title": c.get("title") or "",
                "content": c.get("content") or "",
                "platform": c.get("platform") or "",
                "status": c.get("status") or "draft",
                "word_count": c.get("word_count") or 0,
                "created_at": c.get("created_at"),
                "updated_at": c.get("updated_at"),
                "tags": [{"id": t["id"], "name": t["name"], "color": t.get("color")} for t in (tags or [])],
            })

        return BaseResponse(
            message="获取成功",
            data={"items": items, "total": total, "page": page, "size": size}
        )
    except Exception as e:
        logger.error(f"获取内容列表失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取失败: {str(e)}")


# =============================================================================
# 标签管理
# =============================================================================

@router.get("/tags", response_model=BaseResponse)
async def list_tags(
    current_user: dict = Depends(get_current_user),
):
    """获取用户的所有标签及统计"""
    try:
        query = """
            SELECT t.id, t.name, t.color, t.created_at,
                   COUNT(r.id) as content_count
            FROM content_tags t
            LEFT JOIN content_tag_relations r ON t.id = r.tag_id
            WHERE t.user_id = ?
            GROUP BY t.id
            ORDER BY t.created_at DESC
        """
        tags = db_manager.execute_query(query, [current_user["id"]])

        return BaseResponse(
            message="获取成功",
            data=[{
                "id": t["id"],
                "name": t["name"],
                "color": t.get("color"),
                "content_count": t["content_count"] or 0,
                "created_at": t.get("created_at"),
            } for t in (tags or [])]
        )
    except Exception as e:
        logger.error(f"获取标签列表失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/tags", response_model=BaseResponse)
async def create_tag(
    name: str = Query(..., min_length=1, max_length=100),
    color: Optional[str] = Query(None, description="颜色如 #FF5722"),
    current_user: dict = Depends(get_current_user),
):
    """创建标签"""
    try:
        # 检查是否已存在
        check_query = "SELECT id FROM content_tags WHERE user_id = ? AND name = ?"
        existing = db_manager.execute_query(check_query, [current_user["id"], name])
        if existing:
            raise HTTPException(status_code=409, detail="标签已存在")

        insert_query = """
            INSERT INTO content_tags (user_id, name, color, created_at)
            VALUES (?, ?, ?, CURRENT_TIMESTAMP)
        """
        # QA R5 BUG-036: execute_update 只返回行数，改用 RETURNING 拿真实 id
        tag_id = db_manager.execute_insert(insert_query, [current_user["id"], name, color])

        return BaseResponse(
            message="创建成功",
            data={"id": tag_id, "name": name, "color": color}
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"创建标签失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/tags/{tag_id}", response_model=BaseResponse)
async def delete_tag(
    tag_id: int,
    current_user: dict = Depends(get_current_user),
):
    """删除标签"""
    try:
        # 验证归属
        check_query = "SELECT id FROM content_tags WHERE id = ? AND user_id = ?"
        existing = db_manager.execute_query(check_query, [tag_id, current_user["id"]])
        if not existing:
            raise HTTPException(status_code=404, detail="标签不存在")

        # 删除关联和标签（CASCADE 会自动删除关联）
        db_manager.execute_update("DELETE FROM content_tags WHERE id = ?", [tag_id])

        return BaseResponse(message="删除成功")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除标签失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/contents/{content_id}/tags", response_model=BaseResponse)
async def update_content_tags(
    content_id: int,
    tag_ids: List[int] = Query(..., description="标签ID列表"),
    current_user: dict = Depends(get_current_user),
):
    """
    更新内容的标签（批量替换）

    - 先删除所有现有标签关联
    - 再插入新的标签关联
    """
    try:
        # 验证内容归属
        check_query = "SELECT id FROM generated_content WHERE id = ? AND user_id = ?"
        existing = db_manager.execute_query(check_query, [content_id, current_user["id"]])
        if not existing:
            raise HTTPException(status_code=404, detail="内容不存在")

        # 删除现有标签关联
        db_manager.execute_update(
            "DELETE FROM content_tag_relations WHERE content_id = ?",
            [content_id]
        )

        # 插入新标签关联
        for tag_id in tag_ids:
            # 验证标签归属
            tag_check = db_manager.execute_query(
                "SELECT id FROM content_tags WHERE id = ? AND user_id = ?",
                [tag_id, current_user["id"]]
            )
            if not tag_check:
                continue  # 跳过不属于自己的标签

            db_manager.execute_update(
                "INSERT INTO content_tag_relations (content_id, tag_id, created_at) VALUES (?, ?, CURRENT_TIMESTAMP) "
                "ON CONFLICT (content_id, tag_id) DO NOTHING",  # QA R5 BUG-027 / BUG-031
                [content_id, tag_id]
            )

        # 返回更新后的标签列表
        tag_query = """
            SELECT t.id, t.name, t.color 
            FROM content_tags t
            JOIN content_tag_relations r ON t.id = r.tag_id
            WHERE r.content_id = ?
        """
        tags = db_manager.execute_query(tag_query, [content_id])

        return BaseResponse(
            message="更新成功",
            data={"content_id": content_id, "tags": [{"id": t["id"], "name": t["name"], "color": t.get("color")} for t in (tags or [])]}
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"更新内容标签失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))
