"""
内容模板服务
提供模板的 CRUD、应用、分类和搜索功能
"""
from typing import List, Dict, Any, Optional
from datetime import datetime
import json
import re


class TemplateService:
    """内容模板服务"""
    
    def __init__(self, db_manager):
        self.db = db_manager
    
    async def create_template(
        self,
        name: str,
        description: str,
        template_content: str,
        variables: List[str],
        platform: Optional[str] = None,
        content_type: Optional[str] = None,
        style: Optional[str] = None,
        created_by: int = 1,
        is_system: bool = False
    ) -> Dict[str, Any]:
        """创建模板"""
        insert_query = """
            INSERT INTO content_templates (
                name, description, template_content, variables,
                platform, content_type, style,
                is_active, is_system, created_by, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        
        template_id = self.db.execute_update(insert_query, [
            name, description, template_content, json.dumps(variables),
            platform, content_type, style,
            True, is_system, created_by, datetime.now().isoformat()
        ])
        
        return {
            "id": template_id,
            "name": name,
            "description": description,
            "created_at": datetime.now().isoformat()
        }
    
    async def get_templates(
        self,
        platform: Optional[str] = None,
        content_type: Optional[str] = None,
        style: Optional[str] = None,
        is_active: bool = True,
        limit: int = 50,
        offset: int = 0
    ) -> Dict[str, Any]:
        """获取模板列表"""
        conditions = ["is_active = ?"] if is_active else []
        params = [is_active] if is_active else []
        
        if platform:
            conditions.append("(platform = ? OR platform IS NULL)")
            params.append(platform)
        
        if content_type:
            conditions.append("(content_type = ? OR content_type IS NULL)")
            params.append(content_type)
        
        if style:
            conditions.append("(style = ? OR style IS NULL)")
            params.append(style)
        
        where_clause = " AND ".join(conditions) if conditions else "1=1"
        
        # 查询模板列表
        query = f"""
            SELECT 
                id, name, description, platform, content_type, style,
                usage_count, success_rate, is_system, created_at
            FROM content_templates
            WHERE {where_clause}
            ORDER BY is_system DESC, usage_count DESC, created_at DESC
            LIMIT ? OFFSET ?
        """
        
        templates = self.db.execute_query(query, params + [limit, offset])
        
        # 查询总数
        count_query = f"""
            SELECT COUNT(*) as total
            FROM content_templates
            WHERE {where_clause}
        """
        
        total_result = self.db.execute_query(count_query, params)
        total = total_result[0]['total'] if total_result else 0
        
        return {
            "templates": templates,
            "total": total,
            "limit": limit,
            "offset": offset
        }
    
    async def get_template_detail(self, template_id: int) -> Optional[Dict[str, Any]]:
        """获取模板详情"""
        query = """
            SELECT 
                id, name, description, template_content, variables,
                platform, content_type, style,
                usage_count, success_rate,
                is_active, is_system, created_by, created_at, updated_at
            FROM content_templates
            WHERE id = ?
        """
        
        result = self.db.execute_query(query, [template_id])
        
        if not result:
            return None
        
        template = result[0]
        
        # 解析 JSON 字段
        if template.get('variables'):
            try:
                template['variables'] = json.loads(template['variables'])
            except Exception:
                template['variables'] = []
        
        return template
    
    async def update_template(
        self,
        template_id: int,
        name: Optional[str] = None,
        description: Optional[str] = None,
        template_content: Optional[str] = None,
        variables: Optional[List[str]] = None,
        platform: Optional[str] = None,
        content_type: Optional[str] = None,
        style: Optional[str] = None,
        is_active: Optional[bool] = None
    ) -> bool:
        """更新模板"""
        updates = []
        params = []
        
        if name is not None:
            updates.append("name = ?")
            params.append(name)
        
        if description is not None:
            updates.append("description = ?")
            params.append(description)
        
        if template_content is not None:
            updates.append("template_content = ?")
            params.append(template_content)
        
        if variables is not None:
            updates.append("variables = ?")
            params.append(json.dumps(variables))
        
        if platform is not None:
            updates.append("platform = ?")
            params.append(platform)
        
        if content_type is not None:
            updates.append("content_type = ?")
            params.append(content_type)
        
        if style is not None:
            updates.append("style = ?")
            params.append(style)
        
        if is_active is not None:
            updates.append("is_active = ?")
            params.append(is_active)
        
        if not updates:
            return False
        
        updates.append("updated_at = ?")
        params.append(datetime.now().isoformat())
        params.append(template_id)
        
        update_query = f"""
            UPDATE content_templates
            SET {', '.join(updates)}
            WHERE id = ?
        """
        
        self.db.execute_update(update_query, params)
        return True
    
    async def delete_template(self, template_id: int) -> bool:
        """删除模板（软删除）"""
        query = "UPDATE content_templates SET is_active = 0 WHERE id = ?"
        self.db.execute_update(query, [template_id])
        return True
    
    async def apply_template(
        self,
        template_id: int,
        variables: Dict[str, str]
    ) -> Dict[str, Any]:
        """应用模板，填充变量"""
        template = await self.get_template_detail(template_id)
        
        if not template:
            return {"error": "模板不存在"}
        
        # 替换变量
        content = template['template_content']
        
        for var_name, var_value in variables.items():
            placeholder = f"{{{{{var_name}}}}}"
            content = content.replace(placeholder, var_value)
        
        # 更新使用统计
        await self._update_usage_stats(template_id)
        
        return {
            "template_id": template_id,
            "template_name": template['name'],
            "content": content,
            "variables_used": variables
        }
    
    async def extract_variables(self, template_content: str) -> List[str]:
        """从模板内容中提取变量"""
        # 匹配 {{variable_name}} 格式的变量
        pattern = r'\{\{(\w+)\}\}'
        matches = re.findall(pattern, template_content)
        return list(set(matches))  # 去重
    
    async def search_templates(
        self,
        keyword: str,
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        """搜索模板"""
        query = """
            SELECT 
                id, name, description, platform, content_type, style,
                usage_count, is_system
            FROM content_templates
            WHERE is_active = 1
            AND (name LIKE ? OR description LIKE ?)
            ORDER BY usage_count DESC
            LIMIT ?
        """
        
        search_term = f"%{keyword}%"
        templates = self.db.execute_query(query, [search_term, search_term, limit])
        
        return templates
    
    async def get_popular_templates(self, limit: int = 10) -> List[Dict[str, Any]]:
        """获取热门模板"""
        query = """
            SELECT 
                id, name, description, platform, content_type, style,
                usage_count, success_rate
            FROM content_templates
            WHERE is_active = 1
            ORDER BY usage_count DESC, success_rate DESC
            LIMIT ?
        """
        
        templates = self.db.execute_query(query, [limit])
        return templates
    
    async def _update_usage_stats(self, template_id: int):
        """更新模板使用统计"""
        query = """
            UPDATE content_templates
            SET usage_count = usage_count + 1,
                updated_at = ?
            WHERE id = ?
        """
        
        self.db.execute_update(query, [datetime.now().isoformat(), template_id])
    
    async def get_template_categories(self) -> List[Dict[str, Any]]:
        """获取模板分类统计"""
        query = """
            SELECT 
                content_type,
                COUNT(*) as count
            FROM content_templates
            WHERE is_active = 1
            GROUP BY content_type
            ORDER BY count DESC
        """
        
        categories = self.db.execute_query(query, [])
        return categories
