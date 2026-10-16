"""
内容版本控制服务
提供版本保存、查询、对比和回滚功能
"""
from typing import List, Dict, Any, Optional
from datetime import datetime
import json
import difflib


class VersionService:
    """内容版本控制服务"""
    
    def __init__(self, db_manager):
        self.db = db_manager
    
    async def create_version(
        self,
        content_id: int,
        title: str,
        content: str,
        summary: Optional[str] = None,
        change_summary: Optional[str] = None,
        change_type: str = "edited",
        created_by: int = 1,
        content_type: Optional[str] = None,
        target_platform: Optional[str] = None,
        writing_style: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        创建新版本
        
        Args:
            content_id: 内容ID
            title: 标题
            content: 内容
            summary: 摘要
            change_summary: 变更说明
            change_type: 变更类型 (created, edited, auto_saved, restored)
            created_by: 创建者ID
            content_type: 内容类型
            target_platform: 目标平台
            writing_style: 写作风格
        
        Returns:
            新创建的版本信息
        """
        # 获取当前最大版本号
        query = """
            SELECT COALESCE(MAX(version), 0) as max_version 
            FROM content_versions 
            WHERE content_id = ?
        """
        result = self.db.execute_query(query, [content_id])
        max_version = result[0]['max_version'] if result else 0
        new_version = max_version + 1
        
        # 计算字数
        word_count = len(content)
        
        # 获取变更字段
        changed_fields = await self._detect_changed_fields(
            content_id, title, content, summary
        )
        
        # 插入新版本
        insert_query = """
            INSERT INTO content_versions (
                content_id, version, title, content, summary,
                content_type, target_platform, writing_style, word_count,
                change_summary, change_type, changed_fields,
                is_current, is_published, created_by, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        
        self.db.execute_update(insert_query, [
            content_id, new_version, title, content, summary,
            content_type, target_platform, writing_style, word_count,
            change_summary, change_type, json.dumps(changed_fields),
            1, 0, created_by, datetime.now().isoformat()  # QA R7 BUG-037: is_published 默认 0
        ])
        
        # 将其他版本设置为非当前版本
        update_query = """
            UPDATE content_versions 
            SET is_current = 0 
            WHERE content_id = ? AND version != ?
        """
        self.db.execute_update(update_query, [content_id, new_version])
        
        return {
            "content_id": content_id,
            "version": new_version,
            "title": title,
            "change_summary": change_summary,
            "change_type": change_type,
            "created_at": datetime.now().isoformat()
        }
    
    async def get_version_history(
        self,
        content_id: int,
        limit: int = 50,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """
        获取版本历史列表
        
        Args:
            content_id: 内容ID
            limit: 返回数量限制
            offset: 偏移量
        
        Returns:
            版本历史列表
        """
        query = """
            SELECT 
                id, content_id, version, title,
                change_summary, change_type, changed_fields,
                word_count, is_current, is_published,
                created_by, created_at
            FROM content_versions
            WHERE content_id = ?
            ORDER BY version DESC
            LIMIT ? OFFSET ?
        """
        
        versions = self.db.execute_query(query, [content_id, limit, offset])
        
        # 解析 JSON 字段
        for version in versions:
            if version.get('changed_fields'):
                try:
                    version['changed_fields'] = json.loads(version['changed_fields'])
                except Exception:
                    version['changed_fields'] = []
        
        return versions
    
    async def get_version_detail(
        self,
        content_id: int,
        version: int
    ) -> Optional[Dict[str, Any]]:
        """
        获取特定版本的详细信息
        
        Args:
            content_id: 内容ID
            version: 版本号
        
        Returns:
            版本详细信息
        """
        query = """
            SELECT 
                id, content_id, version, title, content, summary,
                content_type, target_platform, writing_style, word_count,
                change_summary, change_type, changed_fields,
                is_current, is_published, parent_version_id,
                created_by, created_at
            FROM content_versions
            WHERE content_id = ? AND version = ?
        """
        
        result = self.db.execute_query(query, [content_id, version])
        
        if not result:
            return None
        
        version_data = result[0]
        
        # 解析 JSON 字段
        if version_data.get('changed_fields'):
            try:
                version_data['changed_fields'] = json.loads(version_data['changed_fields'])
            except Exception:
                version_data['changed_fields'] = []
        
        return version_data
    
    async def compare_versions(
        self,
        content_id: int,
        version_from: int,
        version_to: int
    ) -> Dict[str, Any]:
        """
        对比两个版本
        
        Args:
            content_id: 内容ID
            version_from: 起始版本号
            version_to: 目标版本号
        
        Returns:
            版本对比结果
        """
        # 检查缓存
        cache_query = """
            SELECT diff_data, diff_summary, 
                   additions_count, deletions_count, modifications_count
            FROM version_comparisons
            WHERE content_id = ? AND version_from = ? AND version_to = ?
        """
        cached = self.db.execute_query(cache_query, [content_id, version_from, version_to])
        
        if cached:
            result = cached[0]
            result['diff_data'] = json.loads(result['diff_data'])
            return result
        
        # 获取两个版本
        version_from_data = await self.get_version_detail(content_id, version_from)
        version_to_data = await self.get_version_detail(content_id, version_to)
        
        if not version_from_data or not version_to_data:
            return {"error": "版本不存在"}
        
        # 执行对比
        diff_result = self._compute_diff(version_from_data, version_to_data)
        
        # 缓存对比结果
        # QA R5 BUG-027: INSERT OR REPLACE 仅 SQLite 支持；改为可移植的“先更新、无则插入”
        cache_values = [
            json.dumps(diff_result['diff_data']),
            diff_result['diff_summary'],
            diff_result['additions_count'],
            diff_result['deletions_count'],
            diff_result['modifications_count'],
            datetime.now().isoformat(),
        ]
        updated = self.db.execute_update("""
            UPDATE version_comparisons
            SET diff_data = ?, diff_summary = ?, additions_count = ?, deletions_count = ?,
                modifications_count = ?, created_at = ?
            WHERE content_id = ? AND version_from = ? AND version_to = ?
        """, cache_values + [content_id, version_from, version_to])
        if not updated:
            self.db.execute_update("""
                INSERT INTO version_comparisons (
                    diff_data, diff_summary,
                    additions_count, deletions_count, modifications_count,
                    created_at, content_id, version_from, version_to
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, cache_values + [content_id, version_from, version_to])

        return diff_result
    
    async def restore_version(
        self,
        content_id: int,
        version: int,
        created_by: int = 1
    ) -> Dict[str, Any]:
        """
        回滚到指定版本
        
        Args:
            content_id: 内容ID
            version: 要回滚到的版本号
            created_by: 操作者ID
        
        Returns:
            新创建的版本信息
        """
        # 获取要回滚的版本
        version_data = await self.get_version_detail(content_id, version)
        
        if not version_data:
            return {"error": "版本不存在"}
        
        # 创建新版本（回滚操作）
        new_version = await self.create_version(
            content_id=content_id,
            title=version_data['title'],
            content=version_data['content'],
            summary=version_data.get('summary'),
            change_summary=f"回滚到版本 {version}",
            change_type="restored",
            created_by=created_by,
            content_type=version_data.get('content_type'),
            target_platform=version_data.get('target_platform'),
            writing_style=version_data.get('writing_style')
        )
        
        # 更新主表内容
        update_query = """
            UPDATE generated_contents
            SET title = ?, content = ?, summary = ?,
                updated_at = ?
            WHERE id = ?
        """
        
        self.db.execute_update(update_query, [
            version_data['title'],
            version_data['content'],
            version_data.get('summary'),
            datetime.now().isoformat(),
            content_id
        ])
        
        return new_version
    
    async def _detect_changed_fields(
        self,
        content_id: int,
        new_title: str,
        new_content: str,
        new_summary: Optional[str]
    ) -> List[str]:
        """检测哪些字段发生了变更"""
        # 获取当前版本
        query = """
            SELECT title, content, summary
            FROM content_versions
            WHERE content_id = ? AND is_current = 1
        """
        result = self.db.execute_query(query, [content_id])
        
        if not result:
            return ["title", "content"]  # 首次创建
        
        current = result[0]
        changed = []
        
        if current['title'] != new_title:
            changed.append("title")
        if current['content'] != new_content:
            changed.append("content")
        if current.get('summary') != new_summary:
            changed.append("summary")
        
        return changed
    
    def _compute_diff(
        self,
        version_from: Dict[str, Any],
        version_to: Dict[str, Any]
    ) -> Dict[str, Any]:
        """计算两个版本之间的差异"""
        # 标题差异
        title_diff = {
            "from": version_from['title'],
            "to": version_to['title'],
            "changed": version_from['title'] != version_to['title']
        }
        
        # 内容差异（使用 difflib）
        content_from_lines = version_from['content'].splitlines()
        content_to_lines = version_to['content'].splitlines()
        
        differ = difflib.Differ()
        diff_lines = list(differ.compare(content_from_lines, content_to_lines))
        
        # 统计变更
        additions = sum(1 for line in diff_lines if line.startswith('+ '))
        deletions = sum(1 for line in diff_lines if line.startswith('- '))
        modifications = min(additions, deletions)
        
        # 生成 unified diff
        unified_diff = list(difflib.unified_diff(
            content_from_lines,
            content_to_lines,
            fromfile=f'版本 {version_from["version"]}',
            tofile=f'版本 {version_to["version"]}',
            lineterm=''
        ))
        
        # 摘要差异
        summary_diff = {
            "from": version_from.get('summary', ''),
            "to": version_to.get('summary', ''),
            "changed": version_from.get('summary') != version_to.get('summary')
        }
        
        # 生成差异摘要
        diff_summary = f"标题{'已修改' if title_diff['changed'] else '未修改'}, "
        diff_summary += f"内容: +{additions}行 -{deletions}行"
        
        return {
            "diff_data": {
                "title": title_diff,
                "content": {
                    "diff_lines": diff_lines[:100],  # 限制返回行数
                    "unified_diff": unified_diff[:100]
                },
                "summary": summary_diff,
                "metadata": {
                    "version_from": version_from['version'],
                    "version_to": version_to['version'],
                    "word_count_from": version_from['word_count'],
                    "word_count_to": version_to['word_count']
                }
            },
            "diff_summary": diff_summary,
            "additions_count": additions,
            "deletions_count": deletions,
            "modifications_count": modifications
        }
    
    async def get_version_count(self, content_id: int) -> int:
        """获取版本总数"""
        query = "SELECT COUNT(*) as count FROM content_versions WHERE content_id = ?"
        result = self.db.execute_query(query, [content_id])
        return result[0]['count'] if result else 0
    
    async def delete_old_versions(
        self,
        content_id: int,
        keep_count: int = 10
    ) -> int:
        """
        删除旧版本，保留最近的 N 个版本
        
        Args:
            content_id: 内容ID
            keep_count: 保留的版本数量
        
        Returns:
            删除的版本数量
        """
        query = """
            DELETE FROM content_versions
            WHERE content_id = ?
            AND version NOT IN (
                SELECT version FROM content_versions
                WHERE content_id = ?
                ORDER BY version DESC
                LIMIT ?
            )
        """
        
        deleted = self.db.execute_update(query, [content_id, content_id, keep_count])
        return deleted
