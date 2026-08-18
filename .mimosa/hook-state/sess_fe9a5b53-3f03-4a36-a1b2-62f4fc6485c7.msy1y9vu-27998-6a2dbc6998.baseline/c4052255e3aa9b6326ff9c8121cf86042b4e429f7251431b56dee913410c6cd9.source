"""
内容模板路由
提供模板的 CRUD、分类和搜索功能
"""
from fastapi import APIRouter, HTTPException, Depends, Query
from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime
import json
from services.template_service import TemplateService
from core.database_config import db_manager

router = APIRouter(prefix="/api/v1/templates")

# 模板服务
template_service = TemplateService(db_manager)


class TemplateCreate(BaseModel):
    """创建模板请求"""
    name: str
    description: str
    template_content: str
    variables: List[str]
    platform: Optional[str] = None
    content_type: Optional[str] = None
    style: Optional[str] = None


class TemplateUpdate(BaseModel):
    """更新模板请求"""
    name: Optional[str] = None
    description: Optional[str] = None
    template_content: Optional[str] = None
    variables: Optional[List[str]] = None
    platform: Optional[str] = None
    content_type: Optional[str] = None
    style: Optional[str] = None
    is_active: Optional[bool] = None


@router.get("/categories")
async def get_categories():
    """获取模板分类列表"""
    try:
        # 返回预定义的分类
        categories = [
            {"value": "social", "label": "社交媒体", "count": 0},
            {"value": "article", "label": "文章", "count": 0},
            {"value": "marketing", "label": "营销", "count": 0},
            {"value": "email", "label": "邮件", "count": 0},
            {"value": "other", "label": "其他", "count": 0}
        ]
        
        # 统计每个分类的模板数量
        query = """
            SELECT content_type, COUNT(*) as count
            FROM content_templates
            WHERE is_active = 1
            GROUP BY content_type
        """
        results = db_manager.execute_query(query)
        
        # 更新分类计数
        count_map = {row["content_type"]: row["count"] for row in results if row["content_type"]}
        for category in categories:
            if category["value"] in count_map:
                category["count"] = count_map[category["value"]]
        
        return {
            "code": 200,
            "message": "获取分类成功",
            "data": categories
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取分类失败: {str(e)}")


@router.get("/list")
async def get_templates(
    tags: Optional[str] = Query(None, description="标签筛选，逗号分隔"),
    search: Optional[str] = Query(None, description="搜索关键词"),
    sort_by: str = Query("created_at", description="排序字段"),
    sort_order: str = Query("DESC", description="排序方向"),
    limit: int = Query(12, description="每页数量"),
    offset: int = Query(0, description="偏移量")
):
    """获取模板列表"""
    try:
        # 构建查询条件
        conditions = ["is_active = 1"]
        params = []
        
        # 标签筛选
        if tags:
            tag_list = [t.strip() for t in tags.split(",") if t.strip()]
            if tag_list:
                # 这里简化处理，实际应该有标签表
                conditions.append("content_type IN ({})".format(",".join(["?" for _ in tag_list])))
                params.extend(tag_list)
        
        # 搜索关键词
        if search:
            conditions.append("(name LIKE ? OR description LIKE ?)")
            search_pattern = f"%{search}%"
            params.extend([search_pattern, search_pattern])
        
        # 构建查询
        where_clause = " AND ".join(conditions) if conditions else "1=1"
        
        # 获取总数
        count_query = f"SELECT COUNT(*) as total FROM content_templates WHERE {where_clause}"
        count_result = db_manager.execute_query(count_query, params)
        total = count_result[0]["total"] if count_result else 0
        
        # 获取列表
        list_query = f"""
            SELECT id, name, description, template_content, variables,
                   platform, content_type, style, usage_count,
                   created_at, updated_at
            FROM content_templates
            WHERE {where_clause}
            ORDER BY {sort_by} {sort_order}
            LIMIT ? OFFSET ?
        """
        params.extend([limit, offset])
        templates = db_manager.execute_query(list_query, params)
        
        return {
            "code": 200,
            "message": "获取模板列表成功",
            "data": {
                "templates": templates,
                "total": total,
                "limit": limit,
                "offset": offset
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取模板列表失败: {str(e)}")


@router.get("/{template_id}")
async def get_template(template_id: int):
    """获取模板详情"""
    try:
        query = """
            SELECT id, name, description, template_content, variables,
                   platform, content_type, style, usage_count,
                   is_active, is_system, created_by,
                   created_at, updated_at
            FROM content_templates
            WHERE id = ?
        """
        results = db_manager.execute_query(query, [template_id])
        
        if not results:
            raise HTTPException(status_code=404, detail="模板不存在")
        
        return {
            "code": 200,
            "message": "获取模板成功",
            "data": results[0]
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取模板失败: {str(e)}")


@router.post("")
async def create_template(template: TemplateCreate):
    """创建模板"""
    try:
        result = await template_service.create_template(
            name=template.name,
            description=template.description,
            template_content=template.template_content,
            variables=template.variables,
            platform=template.platform,
            content_type=template.content_type,
            style=template.style
        )
        
        return {
            "code": 200,
            "message": "创建模板成功",
            "data": result
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"创建模板失败: {str(e)}")


@router.put("/{template_id}")
async def update_template(template_id: int, template: TemplateUpdate):
    """更新模板"""
    try:
        # 构建更新字段
        update_fields = []
        params = []
        
        if template.name is not None:
            update_fields.append("name = ?")
            params.append(template.name)
        if template.description is not None:
            update_fields.append("description = ?")
            params.append(template.description)
        if template.template_content is not None:
            update_fields.append("template_content = ?")
            params.append(template.template_content)
        if template.variables is not None:
            update_fields.append("variables = ?")
            params.append(json.dumps(template.variables))
        if template.platform is not None:
            update_fields.append("platform = ?")
            params.append(template.platform)
        if template.content_type is not None:
            update_fields.append("content_type = ?")
            params.append(template.content_type)
        if template.style is not None:
            update_fields.append("style = ?")
            params.append(template.style)
        if template.is_active is not None:
            update_fields.append("is_active = ?")
            params.append(template.is_active)
        
        if not update_fields:
            raise HTTPException(status_code=400, detail="没有要更新的字段")
        
        update_fields.append("updated_at = ?")
        params.append(datetime.now().isoformat())
        params.append(template_id)
        
        update_query = f"""
            UPDATE content_templates
            SET {", ".join(update_fields)}
            WHERE id = ?
        """
        
        db_manager.execute_update(update_query, params)
        
        return {
            "code": 200,
            "message": "更新模板成功"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"更新模板失败: {str(e)}")


@router.delete("/{template_id}")
async def delete_template(template_id: int):
    """删除模板（软删除）"""
    try:
        query = "UPDATE content_templates SET is_active = 0 WHERE id = ?"
        db_manager.execute_update(query, [template_id])
        
        return {
            "code": 200,
            "message": "删除模板成功"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除模板失败: {str(e)}")
