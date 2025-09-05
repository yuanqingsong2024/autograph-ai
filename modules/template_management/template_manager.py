#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
模板管理系统

实现内容模板的管理功能，包括：
- 模板注册和管理
- 模板分类和检索
- 模板应用和渲染
- 平台适配
- 动态变量替换
- 模板验证和优化
"""

import json
import re
import os
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Any, Callable, Union
from enum import Enum
from pathlib import Path

class TemplateCategory(Enum):
    """模板分类"""
    ARTICLE = "article"              # 文章模板
    SOCIAL_MEDIA = "social_media"    # 社交媒体模板
    NEWS = "news"                    # 新闻模板
    BLOG = "blog"                    # 博客模板
    PRODUCT = "product"              # 产品介绍模板
    EMAIL = "email"                  # 邮件模板
    MARKETING = "marketing"          # 营销模板
    CREATIVE = "creative"            # 创意模板
    TECHNICAL = "technical"          # 技术文档模板
    EDUCATIONAL = "educational"      # 教育内容模板

class Platform(Enum):
    """平台类型"""
    WECHAT = "wechat"                # 微信
    WEIBO = "weibo"                  # 微博
    ZHIHU = "zhihu"                  # 知乎
    DOUYIN = "douyin"                # 抖音
    XIAOHONGSHU = "xiaohongshu"      # 小红书
    BILIBILI = "bilibili"            # B站
    TOUTIAO = "toutiao"              # 今日头条
    BAIDU = "baidu"                  # 百度
    GENERIC = "generic"              # 通用

class ContentStyle(Enum):
    """内容风格"""
    FORMAL = "formal"                # 正式
    CASUAL = "casual"                # 随意
    PROFESSIONAL = "professional"    # 专业
    HUMOROUS = "humorous"            # 幽默
    EMOTIONAL = "emotional"          # 情感化
    TECHNICAL = "technical"          # 技术性
    STORYTELLING = "storytelling"    # 故事性
    PERSUASIVE = "persuasive"        # 说服性

@dataclass
class TemplateVariable:
    """模板变量"""
    name: str
    description: str
    var_type: str = "string"  # string, number, list, dict, boolean
    required: bool = True
    default_value: Any = None
    validation_pattern: Optional[str] = None
    examples: List[str] = field(default_factory=list)
    
    def validate(self, value: Any) -> bool:
        """验证变量值"""
        if self.required and value is None:
            return False
        
        if value is None:
            return True
        
        # 类型检查
        if self.var_type == "string" and not isinstance(value, str):
            return False
        elif self.var_type == "number" and not isinstance(value, (int, float)):
            return False
        elif self.var_type == "list" and not isinstance(value, list):
            return False
        elif self.var_type == "dict" and not isinstance(value, dict):
            return False
        elif self.var_type == "boolean" and not isinstance(value, bool):
            return False
        
        # 正则验证
        if self.validation_pattern and isinstance(value, str):
            if not re.match(self.validation_pattern, value):
                return False
        
        return True
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'name': self.name,
            'description': self.description,
            'type': self.var_type,
            'required': self.required,
            'default_value': self.default_value,
            'validation_pattern': self.validation_pattern,
            'examples': self.examples
        }

@dataclass
class ContentTemplate:
    """内容模板"""
    id: str
    name: str
    description: str
    category: TemplateCategory
    platforms: List[Platform]
    style: ContentStyle
    template_content: str
    variables: List[TemplateVariable] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    author: str = ""
    version: str = "1.0"
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    usage_count: int = 0
    rating: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        if not self.id:
            # 生成ID
            import hashlib
            content_hash = hashlib.md5(f"{self.name}{self.template_content}".encode()).hexdigest()[:8]
            self.id = f"{self.category.value}_{content_hash}"
    
    def get_variable_names(self) -> List[str]:
        """获取模板中的变量名"""
        # 提取 {{variable}} 格式的变量
        pattern = r'\{\{\s*([^}]+)\s*\}\}'
        matches = re.findall(pattern, self.template_content)
        return list(set(matches))
    
    def validate_variables(self, variables: Dict[str, Any]) -> Dict[str, List[str]]:
        """验证变量"""
        errors = {'missing': [], 'invalid': [], 'type_mismatch': []}
        
        # 检查必需变量
        for template_var in self.variables:
            if template_var.required and template_var.name not in variables:
                errors['missing'].append(template_var.name)
            elif template_var.name in variables:
                if not template_var.validate(variables[template_var.name]):
                    errors['invalid'].append(template_var.name)
        
        # 检查模板中的变量是否都有定义
        template_vars = self.get_variable_names()
        defined_vars = [var.name for var in self.variables]
        
        for var_name in template_vars:
            if var_name not in defined_vars:
                errors['invalid'].append(f"未定义的变量: {var_name}")
        
        return {k: v for k, v in errors.items() if v}
    
    def render(self, variables: Dict[str, Any], platform: Platform = None) -> str:
        """渲染模板"""
        # 验证变量
        validation_errors = self.validate_variables(variables)
        if validation_errors:
            raise ValueError(f"变量验证失败: {validation_errors}")
        
        # 准备渲染变量
        render_vars = {}
        
        # 添加用户提供的变量
        for var_name, var_value in variables.items():
            render_vars[var_name] = var_value
        
        # 添加默认值
        for template_var in self.variables:
            if template_var.name not in render_vars and template_var.default_value is not None:
                render_vars[template_var.name] = template_var.default_value
        
        # 添加系统变量
        render_vars.update({
            'current_date': datetime.now().strftime('%Y-%m-%d'),
            'current_time': datetime.now().strftime('%H:%M:%S'),
            'current_datetime': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'platform': platform.value if platform else 'generic'
        })
        
        # 渲染内容
        content = self.template_content
        
        # 替换变量
        for var_name, var_value in render_vars.items():
            # 处理不同类型的变量
            if isinstance(var_value, list):
                # 列表类型：转换为换行分隔的字符串
                var_str = '\n'.join(str(item) for item in var_value)
            elif isinstance(var_value, dict):
                # 字典类型：转换为键值对字符串
                var_str = '\n'.join(f"{k}: {v}" for k, v in var_value.items())
            else:
                var_str = str(var_value)
            
            # 替换变量占位符
            pattern = r'\{\{\s*' + re.escape(var_name) + r'\s*\}\}'
            content = re.sub(pattern, var_str, content)
        
        # 平台特定处理
        if platform:
            content = self._apply_platform_formatting(content, platform)
        
        # 更新使用统计
        self.usage_count += 1
        self.updated_at = datetime.now()
        
        return content
    
    def _apply_platform_formatting(self, content: str, platform: Platform) -> str:
        """应用平台特定格式"""
        if platform == Platform.WEIBO:
            # 微博：限制长度，添加话题标签
            if len(content) > 140:
                content = content[:137] + "..."
            # 自动添加话题标签
            if '#' not in content and self.tags:
                content += f" #{self.tags[0]}#"
        
        elif platform == Platform.WECHAT:
            # 微信：优化段落格式
            content = re.sub(r'\n{3,}', '\n\n', content)
            # 添加表情符号支持
            content = content.replace('😊', '😊')
        
        elif platform == Platform.ZHIHU:
            # 知乎：支持Markdown格式
            content = self._enhance_markdown(content)
        
        elif platform == Platform.XIAOHONGSHU:
            # 小红书：添加表情和标签
            if not any(emoji in content for emoji in ['✨', '💕', '🌟']):
                content = '✨ ' + content
            if self.tags and not content.endswith('#'):
                tags_str = ' '.join(f"#{tag}" for tag in self.tags[:5])
                content += f"\n\n{tags_str}"
        
        return content
    
    def _enhance_markdown(self, content: str) -> str:
        """增强Markdown格式"""
        # 自动添加标题格式
        lines = content.split('\n')
        enhanced_lines = []
        
        for line in lines:
            line = line.strip()
            if line and not line.startswith('#') and len(line) < 50 and line.endswith(('：', ':')):
                # 可能是标题
                enhanced_lines.append(f"## {line}")
            else:
                enhanced_lines.append(line)
        
        return '\n'.join(enhanced_lines)
    
    def clone(self, new_id: str = None, new_name: str = None) -> 'ContentTemplate':
        """克隆模板"""
        import copy
        cloned = copy.deepcopy(self)
        
        if new_id:
            cloned.id = new_id
        else:
            cloned.id = f"{self.id}_copy_{int(datetime.now().timestamp())}"
        
        if new_name:
            cloned.name = new_name
        else:
            cloned.name = f"{self.name} (副本)"
        
        cloned.created_at = datetime.now()
        cloned.updated_at = datetime.now()
        cloned.usage_count = 0
        
        return cloned
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'category': self.category.value,
            'platforms': [p.value for p in self.platforms],
            'style': self.style.value,
            'template_content': self.template_content,
            'variables': [var.to_dict() for var in self.variables],
            'tags': self.tags,
            'author': self.author,
            'version': self.version,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat(),
            'usage_count': self.usage_count,
            'rating': self.rating,
            'metadata': self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ContentTemplate':
        """从字典创建模板"""
        template = cls(
            id=data['id'],
            name=data['name'],
            description=data['description'],
            category=TemplateCategory(data['category']),
            platforms=[Platform(p) for p in data['platforms']],
            style=ContentStyle(data['style']),
            template_content=data['template_content'],
            variables=[
                TemplateVariable(
                    name=var['name'],
                    description=var['description'],
                    var_type=var.get('type', 'string'),
                    required=var.get('required', True),
                    default_value=var.get('default_value'),
                    validation_pattern=var.get('validation_pattern'),
                    examples=var.get('examples', [])
                ) for var in data.get('variables', [])
            ],
            tags=data.get('tags', []),
            author=data.get('author', ''),
            version=data.get('version', '1.0'),
            usage_count=data.get('usage_count', 0),
            rating=data.get('rating', 0.0),
            metadata=data.get('metadata', {})
        )
        
        if 'created_at' in data:
            template.created_at = datetime.fromisoformat(data['created_at'])
        if 'updated_at' in data:
            template.updated_at = datetime.fromisoformat(data['updated_at'])
        
        return template

class TemplateFilter:
    """模板过滤器"""
    
    def __init__(self):
        self.filters: List[Callable[[ContentTemplate], bool]] = []
    
    def by_category(self, category: TemplateCategory) -> 'TemplateFilter':
        """按分类过滤"""
        self.filters.append(lambda t: t.category == category)
        return self
    
    def by_platform(self, platform: Platform) -> 'TemplateFilter':
        """按平台过滤"""
        self.filters.append(lambda t: platform in t.platforms)
        return self
    
    def by_style(self, style: ContentStyle) -> 'TemplateFilter':
        """按风格过滤"""
        self.filters.append(lambda t: t.style == style)
        return self
    
    def by_tags(self, tags: List[str], match_all: bool = False) -> 'TemplateFilter':
        """按标签过滤"""
        if match_all:
            self.filters.append(lambda t: all(tag in t.tags for tag in tags))
        else:
            self.filters.append(lambda t: any(tag in t.tags for tag in tags))
        return self
    
    def by_author(self, author: str) -> 'TemplateFilter':
        """按作者过滤"""
        self.filters.append(lambda t: t.author == author)
        return self
    
    def by_rating(self, min_rating: float) -> 'TemplateFilter':
        """按评分过滤"""
        self.filters.append(lambda t: t.rating >= min_rating)
        return self
    
    def by_usage(self, min_usage: int) -> 'TemplateFilter':
        """按使用次数过滤"""
        self.filters.append(lambda t: t.usage_count >= min_usage)
        return self
    
    def by_keyword(self, keyword: str) -> 'TemplateFilter':
        """按关键词过滤"""
        keyword_lower = keyword.lower()
        self.filters.append(
            lambda t: keyword_lower in t.name.lower() or 
                     keyword_lower in t.description.lower() or
                     keyword_lower in t.template_content.lower()
        )
        return self
    
    def apply(self, templates: List[ContentTemplate]) -> List[ContentTemplate]:
        """应用过滤器"""
        result = templates
        for filter_func in self.filters:
            result = [t for t in result if filter_func(t)]
        return result

class TemplateSorter:
    """模板排序器"""
    
    @staticmethod
    def by_name(templates: List[ContentTemplate], reverse: bool = False) -> List[ContentTemplate]:
        """按名称排序"""
        return sorted(templates, key=lambda t: t.name, reverse=reverse)
    
    @staticmethod
    def by_usage(templates: List[ContentTemplate], reverse: bool = True) -> List[ContentTemplate]:
        """按使用次数排序"""
        return sorted(templates, key=lambda t: t.usage_count, reverse=reverse)
    
    @staticmethod
    def by_rating(templates: List[ContentTemplate], reverse: bool = True) -> List[ContentTemplate]:
        """按评分排序"""
        return sorted(templates, key=lambda t: t.rating, reverse=reverse)
    
    @staticmethod
    def by_created_time(templates: List[ContentTemplate], reverse: bool = True) -> List[ContentTemplate]:
        """按创建时间排序"""
        return sorted(templates, key=lambda t: t.created_at, reverse=reverse)
    
    @staticmethod
    def by_updated_time(templates: List[ContentTemplate], reverse: bool = True) -> List[ContentTemplate]:
        """按更新时间排序"""
        return sorted(templates, key=lambda t: t.updated_at, reverse=reverse)
    
    @staticmethod
    def by_relevance(templates: List[ContentTemplate], query: str) -> List[ContentTemplate]:
        """按相关性排序"""
        def calculate_relevance(template: ContentTemplate) -> float:
            query_lower = query.lower()
            score = 0.0
            
            # 名称匹配
            if query_lower in template.name.lower():
                score += 3.0
            
            # 描述匹配
            if query_lower in template.description.lower():
                score += 2.0
            
            # 标签匹配
            for tag in template.tags:
                if query_lower in tag.lower():
                    score += 1.5
            
            # 内容匹配
            if query_lower in template.template_content.lower():
                score += 1.0
            
            # 使用次数加权
            score += template.usage_count * 0.01
            
            # 评分加权
            score += template.rating * 0.5
            
            return score
        
        return sorted(templates, key=calculate_relevance, reverse=True)

class TemplateManager:
    """模板管理器"""
    
    def __init__(self, storage_path: str = None):
        self.templates: Dict[str, ContentTemplate] = {}
        self.storage_path = storage_path or "templates"
        self.categories_stats: Dict[str, int] = {}
        self.platforms_stats: Dict[str, int] = {}
        
        # 确保存储目录存在
        Path(self.storage_path).mkdir(parents=True, exist_ok=True)
        
        # 加载已有模板
        self._load_templates()
    
    def register_template(self, template: ContentTemplate) -> bool:
        """注册模板"""
        try:
            # 验证模板
            validation_errors = self._validate_template(template)
            if validation_errors:
                print(f"模板验证失败: {validation_errors}")
                return False
            
            # 检查ID冲突
            if template.id in self.templates:
                print(f"模板ID已存在: {template.id}")
                return False
            
            # 注册模板
            self.templates[template.id] = template
            
            # 更新统计
            self._update_stats(template)
            
            # 保存到文件
            self._save_template(template)
            
            print(f"模板注册成功: {template.name} ({template.id})")
            return True
            
        except Exception as e:
            print(f"注册模板失败: {e}")
            return False
    
    def get_template(self, template_id: str) -> Optional[ContentTemplate]:
        """获取模板"""
        return self.templates.get(template_id)
    
    def update_template(self, template: ContentTemplate) -> bool:
        """更新模板"""
        try:
            if template.id not in self.templates:
                print(f"模板不存在: {template.id}")
                return False
            
            # 验证模板
            validation_errors = self._validate_template(template)
            if validation_errors:
                print(f"模板验证失败: {validation_errors}")
                return False
            
            # 更新时间
            template.updated_at = datetime.now()
            
            # 更新模板
            self.templates[template.id] = template
            
            # 保存到文件
            self._save_template(template)
            
            print(f"模板更新成功: {template.name}")
            return True
            
        except Exception as e:
            print(f"更新模板失败: {e}")
            return False
    
    def delete_template(self, template_id: str) -> bool:
        """删除模板"""
        try:
            if template_id not in self.templates:
                print(f"模板不存在: {template_id}")
                return False
            
            template = self.templates[template_id]
            
            # 从内存中删除
            del self.templates[template_id]
            
            # 删除文件
            template_file = Path(self.storage_path) / f"{template_id}.json"
            if template_file.exists():
                template_file.unlink()
            
            print(f"模板删除成功: {template.name}")
            return True
            
        except Exception as e:
            print(f"删除模板失败: {e}")
            return False
    
    def search_templates(self, query: str = "", 
                        category: TemplateCategory = None,
                        platform: Platform = None,
                        style: ContentStyle = None,
                        tags: List[str] = None,
                        author: str = "",
                        min_rating: float = 0.0,
                        sort_by: str = "relevance") -> List[ContentTemplate]:
        """搜索模板"""
        
        # 获取所有模板
        templates = list(self.templates.values())
        
        # 应用过滤器
        filter_obj = TemplateFilter()
        
        if category:
            filter_obj.by_category(category)
        
        if platform:
            filter_obj.by_platform(platform)
        
        if style:
            filter_obj.by_style(style)
        
        if tags:
            filter_obj.by_tags(tags)
        
        if author:
            filter_obj.by_author(author)
        
        if min_rating > 0:
            filter_obj.by_rating(min_rating)
        
        if query:
            filter_obj.by_keyword(query)
        
        filtered_templates = filter_obj.apply(templates)
        
        # 排序
        if sort_by == "name":
            return TemplateSorter.by_name(filtered_templates)
        elif sort_by == "usage":
            return TemplateSorter.by_usage(filtered_templates)
        elif sort_by == "rating":
            return TemplateSorter.by_rating(filtered_templates)
        elif sort_by == "created":
            return TemplateSorter.by_created_time(filtered_templates)
        elif sort_by == "updated":
            return TemplateSorter.by_updated_time(filtered_templates)
        elif sort_by == "relevance" and query:
            return TemplateSorter.by_relevance(filtered_templates, query)
        else:
            return filtered_templates
    
    def get_popular_templates(self, limit: int = 10) -> List[ContentTemplate]:
        """获取热门模板"""
        templates = list(self.templates.values())
        return TemplateSorter.by_usage(templates)[:limit]
    
    def get_recommended_templates(self, category: TemplateCategory = None,
                                platform: Platform = None,
                                limit: int = 5) -> List[ContentTemplate]:
        """获取推荐模板"""
        templates = list(self.templates.values())
        
        # 基于评分和使用次数的推荐算法
        def recommendation_score(template: ContentTemplate) -> float:
            score = template.rating * 0.6 + (template.usage_count / 100) * 0.4
            
            # 分类匹配加分
            if category and template.category == category:
                score += 1.0
            
            # 平台匹配加分
            if platform and platform in template.platforms:
                score += 0.5
            
            return score
        
        recommended = sorted(templates, key=recommendation_score, reverse=True)
        return recommended[:limit]
    
    def render_template(self, template_id: str, variables: Dict[str, Any],
                       platform: Platform = None) -> Optional[str]:
        """渲染模板"""
        template = self.get_template(template_id)
        if not template:
            print(f"模板不存在: {template_id}")
            return None
        
        try:
            return template.render(variables, platform)
        except Exception as e:
            print(f"模板渲染失败: {e}")
            return None
    
    def clone_template(self, template_id: str, new_name: str = None) -> Optional[ContentTemplate]:
        """克隆模板"""
        template = self.get_template(template_id)
        if not template:
            print(f"模板不存在: {template_id}")
            return None
        
        cloned = template.clone(new_name=new_name)
        
        if self.register_template(cloned):
            return cloned
        else:
            return None
    
    def rate_template(self, template_id: str, rating: float) -> bool:
        """评价模板"""
        template = self.get_template(template_id)
        if not template:
            print(f"模板不存在: {template_id}")
            return False
        
        if not 0 <= rating <= 5:
            print("评分必须在0-5之间")
            return False
        
        # 简单的评分更新（实际应用中可能需要更复杂的算法）
        template.rating = (template.rating + rating) / 2
        template.updated_at = datetime.now()
        
        self._save_template(template)
        return True
    
    def get_statistics(self) -> Dict[str, Any]:
        """获取统计信息"""
        templates = list(self.templates.values())
        
        if not templates:
            return {'message': '没有模板数据'}
        
        # 基本统计
        total_templates = len(templates)
        total_usage = sum(t.usage_count for t in templates)
        avg_rating = sum(t.rating for t in templates) / total_templates
        
        # 分类统计
        category_stats = {}
        for template in templates:
            category = template.category.value
            category_stats[category] = category_stats.get(category, 0) + 1
        
        # 平台统计
        platform_stats = {}
        for template in templates:
            for platform in template.platforms:
                platform_name = platform.value
                platform_stats[platform_name] = platform_stats.get(platform_name, 0) + 1
        
        # 风格统计
        style_stats = {}
        for template in templates:
            style = template.style.value
            style_stats[style] = style_stats.get(style, 0) + 1
        
        # 最受欢迎的模板
        most_used = max(templates, key=lambda t: t.usage_count)
        highest_rated = max(templates, key=lambda t: t.rating)
        
        return {
            'summary': {
                'total_templates': total_templates,
                'total_usage': total_usage,
                'average_rating': round(avg_rating, 2),
                'average_usage_per_template': round(total_usage / total_templates, 2)
            },
            'category_distribution': category_stats,
            'platform_distribution': platform_stats,
            'style_distribution': style_stats,
            'most_used_template': {
                'id': most_used.id,
                'name': most_used.name,
                'usage_count': most_used.usage_count
            },
            'highest_rated_template': {
                'id': highest_rated.id,
                'name': highest_rated.name,
                'rating': highest_rated.rating
            }
        }
    
    def export_templates(self, template_ids: List[str] = None, 
                        export_path: str = None) -> str:
        """导出模板"""
        if template_ids:
            templates_to_export = [self.templates[tid] for tid in template_ids if tid in self.templates]
        else:
            templates_to_export = list(self.templates.values())
        
        export_data = {
            'export_time': datetime.now().isoformat(),
            'template_count': len(templates_to_export),
            'templates': [template.to_dict() for template in templates_to_export]
        }
        
        if not export_path:
            export_path = f"templates_export_{int(datetime.now().timestamp())}.json"
        
        with open(export_path, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, ensure_ascii=False, indent=2)
        
        print(f"模板导出完成: {export_path}")
        return export_path
    
    def import_templates(self, import_path: str, overwrite: bool = False) -> int:
        """导入模板"""
        try:
            with open(import_path, 'r', encoding='utf-8') as f:
                import_data = json.load(f)
            
            imported_count = 0
            
            for template_data in import_data.get('templates', []):
                try:
                    template = ContentTemplate.from_dict(template_data)
                    
                    if template.id in self.templates and not overwrite:
                        print(f"跳过已存在的模板: {template.id}")
                        continue
                    
                    if self.register_template(template):
                        imported_count += 1
                        
                except Exception as e:
                    print(f"导入模板失败: {e}")
            
            print(f"模板导入完成，成功导入 {imported_count} 个模板")
            return imported_count
            
        except Exception as e:
            print(f"导入文件失败: {e}")
            return 0
    
    def _validate_template(self, template: ContentTemplate) -> List[str]:
        """验证模板"""
        errors = []
        
        # 基本字段验证
        if not template.name.strip():
            errors.append("模板名称不能为空")
        
        if not template.template_content.strip():
            errors.append("模板内容不能为空")
        
        if not template.platforms:
            errors.append("至少需要指定一个平台")
        
        # 变量验证
        template_vars = template.get_variable_names()
        defined_vars = [var.name for var in template.variables]
        
        for var_name in template_vars:
            if var_name not in defined_vars:
                errors.append(f"模板中使用了未定义的变量: {var_name}")
        
        return errors
    
    def _update_stats(self, template: ContentTemplate):
        """更新统计信息"""
        category = template.category.value
        self.categories_stats[category] = self.categories_stats.get(category, 0) + 1
        
        for platform in template.platforms:
            platform_name = platform.value
            self.platforms_stats[platform_name] = self.platforms_stats.get(platform_name, 0) + 1
    
    def _save_template(self, template: ContentTemplate):
        """保存模板到文件"""
        template_file = Path(self.storage_path) / f"{template.id}.json"
        with open(template_file, 'w', encoding='utf-8') as f:
            json.dump(template.to_dict(), f, ensure_ascii=False, indent=2)
    
    def _load_templates(self):
        """加载模板文件"""
        storage_dir = Path(self.storage_path)
        if not storage_dir.exists():
            return
        
        for template_file in storage_dir.glob("*.json"):
            try:
                with open(template_file, 'r', encoding='utf-8') as f:
                    template_data = json.load(f)
                
                template = ContentTemplate.from_dict(template_data)
                self.templates[template.id] = template
                self._update_stats(template)
                
            except Exception as e:
                print(f"加载模板文件失败 {template_file}: {e}")
        
        print(f"加载了 {len(self.templates)} 个模板")

# 预定义模板创建函数
def create_default_templates() -> List[ContentTemplate]:
    """创建默认模板"""
    templates = []
    
    # 文章模板
    article_template = ContentTemplate(
        id="article_tech_analysis",
        name="技术分析文章模板",
        description="用于技术分析和深度解读的文章模板",
        category=TemplateCategory.ARTICLE,
        platforms=[Platform.ZHIHU, Platform.WECHAT, Platform.GENERIC],
        style=ContentStyle.PROFESSIONAL,
        template_content="""# {{title}}

## 概述
{{overview}}

## 核心要点
{{key_points}}

## 详细分析
{{detailed_analysis}}

## 技术实现
{{technical_implementation}}

## 应用场景
{{use_cases}}

## 总结
{{conclusion}}

---
*发布时间：{{current_date}}*
*作者：{{author}}*""",
        variables=[
            TemplateVariable("title", "文章标题", "string", True, examples=["人工智能的最新发展"]),
            TemplateVariable("overview", "概述内容", "string", True),
            TemplateVariable("key_points", "核心要点", "list", True),
            TemplateVariable("detailed_analysis", "详细分析", "string", True),
            TemplateVariable("technical_implementation", "技术实现", "string", False, "暂无技术实现细节"),
            TemplateVariable("use_cases", "应用场景", "list", True),
            TemplateVariable("conclusion", "总结", "string", True),
            TemplateVariable("author", "作者", "string", False, "匿名")
        ],
        tags=["技术", "分析", "深度"],
        author="系统"
    )
    templates.append(article_template)
    
    # 社交媒体模板
    social_template = ContentTemplate(
        id="social_daily_share",
        name="日常分享模板",
        description="适用于日常生活分享的社交媒体模板",
        category=TemplateCategory.SOCIAL_MEDIA,
        platforms=[Platform.WEIBO, Platform.XIAOHONGSHU, Platform.WECHAT],
        style=ContentStyle.CASUAL,
        template_content="""{{emoji}} {{content}}

{{hashtags}}

#{{main_topic}}# #{{secondary_topic}}#""",
        variables=[
            TemplateVariable("emoji", "表情符号", "string", False, "✨"),
            TemplateVariable("content", "分享内容", "string", True),
            TemplateVariable("hashtags", "话题标签", "list", False, []),
            TemplateVariable("main_topic", "主要话题", "string", True),
            TemplateVariable("secondary_topic", "次要话题", "string", False, "生活")
        ],
        tags=["日常", "分享", "生活"],
        author="系统"
    )
    templates.append(social_template)
    
    # 产品介绍模板
    product_template = ContentTemplate(
        id="product_introduction",
        name="产品介绍模板",
        description="用于产品功能介绍和推广的模板",
        category=TemplateCategory.PRODUCT,
        platforms=[Platform.GENERIC, Platform.WECHAT, Platform.ZHIHU],
        style=ContentStyle.PERSUASIVE,
        template_content="""🚀 {{product_name}} - {{tagline}}

## 产品亮点
{{highlights}}

## 核心功能
{{features}}

## 用户收益
{{benefits}}

## 使用场景
{{scenarios}}

{{call_to_action}}

💡 立即体验：{{contact_info}}""",
        variables=[
            TemplateVariable("product_name", "产品名称", "string", True),
            TemplateVariable("tagline", "产品标语", "string", True),
            TemplateVariable("highlights", "产品亮点", "list", True),
            TemplateVariable("features", "核心功能", "list", True),
            TemplateVariable("benefits", "用户收益", "list", True),
            TemplateVariable("scenarios", "使用场景", "list", True),
            TemplateVariable("call_to_action", "行动号召", "string", True),
            TemplateVariable("contact_info", "联系方式", "string", True)
        ],
        tags=["产品", "介绍", "推广"],
        author="系统"
    )
    templates.append(product_template)
    
    return templates

# 测试函数
def test_template_manager():
    """测试模板管理器"""
    print("=== 模板管理器测试 ===")
    
    # 创建管理器
    manager = TemplateManager("test_templates")
    
    # 注册默认模板
    default_templates = create_default_templates()
    for template in default_templates:
        manager.register_template(template)
    
    print(f"\n注册了 {len(default_templates)} 个默认模板")
    
    # 搜索测试
    print("\n=== 搜索测试 ===")
    
    # 按分类搜索
    article_templates = manager.search_templates(category=TemplateCategory.ARTICLE)
    print(f"文章模板数量: {len(article_templates)}")
    
    # 按平台搜索
    wechat_templates = manager.search_templates(platform=Platform.WECHAT)
    print(f"微信平台模板数量: {len(wechat_templates)}")
    
    # 关键词搜索
    tech_templates = manager.search_templates(query="技术")
    print(f"包含'技术'的模板数量: {len(tech_templates)}")
    
    # 模板渲染测试
    print("\n=== 模板渲染测试 ===")
    
    template_id = "article_tech_analysis"
    variables = {
        "title": "深度学习在自然语言处理中的应用",
        "overview": "本文将深入探讨深度学习技术在NLP领域的最新进展和应用。",
        "key_points": [
            "Transformer架构的突破性进展",
            "预训练模型的广泛应用",
            "多模态学习的兴起"
        ],
        "detailed_analysis": "深度学习技术的发展为自然语言处理带来了革命性的变化...",
        "use_cases": [
            "机器翻译",
            "文本摘要",
            "情感分析",
            "问答系统"
        ],
        "conclusion": "深度学习将继续推动NLP技术的发展，为人工智能应用开辟新的可能性。",
        "author": "AI研究员"
    }
    
    rendered_content = manager.render_template(template_id, variables, Platform.ZHIHU)
    if rendered_content:
        print(f"渲染成功，内容长度: {len(rendered_content)}")
        print("\n渲染结果预览:")
        print(rendered_content[:200] + "...")
    
    # 推荐模板测试
    print("\n=== 推荐模板测试 ===")
    recommended = manager.get_recommended_templates(category=TemplateCategory.SOCIAL_MEDIA, limit=3)
    print(f"推荐的社交媒体模板: {[t.name for t in recommended]}")
    
    # 统计信息
    print("\n=== 统计信息 ===")
    stats = manager.get_statistics()
    print(f"总模板数: {stats['summary']['total_templates']}")
    print(f"平均评分: {stats['summary']['average_rating']}")
    print(f"分类分布: {stats['category_distribution']}")
    
    # 克隆模板测试
    print("\n=== 克隆模板测试 ===")
    cloned = manager.clone_template("article_tech_analysis", "技术分析文章模板 (自定义版)")
    if cloned:
        print(f"克隆成功: {cloned.name} ({cloned.id})")
    
    print("\n模板管理器测试完成！")

if __name__ == "__main__":
    test_template_manager()