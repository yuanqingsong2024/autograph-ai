#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Pydantic数据模型定义

定义API请求和响应的数据结构
"""

from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

# 基础响应模型
class BaseResponse(BaseModel):
    """基础响应模型"""
    success: bool = True
    message: str = "操作成功"
    data: Optional[Any] = None

class ErrorResponse(BaseModel):
    """错误响应模型"""
    success: bool = False
    message: str
    error_code: Optional[str] = None

# 用户认证相关模型
class UserLogin(BaseModel):
    """用户登录请求模型"""
    username: str = Field(..., description="用户名或邮箱")
    password: str = Field(..., description="密码")
    remember_me: bool = Field(False, description="记住我")

class UserRegister(BaseModel):
    """用户注册请求模型"""
    username: str = Field(..., description="用户名")
    email: str = Field(..., description="邮箱")
    password: str = Field(..., description="密码")
    confirm_password: str = Field(..., description="确认密码")

class UserResponse(BaseModel):
    """用户信息响应模型"""
    id: int
    username: str
    email: str
    avatar: Optional[str] = None
    role: str = "user"
    permissions: List[str] = []
    created_at: datetime

# 通知消息相关模型
class NotificationCreate(BaseModel):
    """创建通知消息请求模型"""
    user_id: int = Field(..., description="用户ID")
    title: str = Field(..., description="通知标题")
    content: str = Field(..., description="通知内容")
    type: str = Field("info", description="通知类型：info, success, warning, error")

class NotificationResponse(BaseModel):
    """通知消息响应模型"""
    id: int
    user_id: int
    title: str
    content: str
    type: str
    is_read: str
    created_at: datetime
    
    class Config:
        from_attributes = True

class LoginResponse(BaseModel):
    """登录响应模型"""
    access_token: str
    token_type: str = "bearer"
    user: UserResponse

# 数据采集相关模型
class CollectedDataCreate(BaseModel):
    """创建采集数据请求模型"""
    title: str = Field(..., description="标题")
    content: Optional[str] = Field(None, description="内容")
    platform: Optional[str] = Field(None, description="平台")
    url: Optional[str] = Field(None, description="链接")
    engagement: Optional[int] = Field(0, description="互动数")
    keywords: Optional[str] = Field(None, description="关键词")

class CollectedDataResponse(BaseModel):
    """采集数据响应模型"""
    id: int
    code: str  # 添加编码字段
    user_id: int  # 添加用户ID字段
    title: str
    content: Optional[str]
    platform: Optional[str]
    url: Optional[str]
    engagement: int
    keywords: Optional[str]
    status: Optional[str] = Field(default="success", description="采集状态")  # 添加状态字段
    collected_at: datetime
    created_at: datetime

    class Config:
        from_attributes = True

class CollectedDataList(BaseModel):
    """采集数据列表响应模型"""
    items: List[CollectedDataResponse]
    total: int
    page: int
    page_size: int

# AI生成相关模型
class GeneratedContentCreate(BaseModel):
    """创建生成内容请求模型"""
    title: str = Field(..., description="标题")
    content: str = Field(..., description="内容")
    summary: Optional[str] = Field(None, description="摘要")
    tags: Optional[str] = Field(None, description="标签")
    platform: Optional[str] = Field(None, description="目标平台")
    content_type: Optional[str] = Field(None, description="内容类型")
    style: Optional[str] = Field(None, description="写作风格")
    source_data_ids: Optional[str] = Field(None, description="源数据ID")

class GeneratedContentUpdate(BaseModel):
    """更新生成内容请求模型"""
    title: Optional[str] = None
    content: Optional[str] = None
    summary: Optional[str] = None
    tags: Optional[str] = None
    platform: Optional[str] = None
    content_type: Optional[str] = None
    style: Optional[str] = None
    status: Optional[str] = None

class GeneratedContentResponse(BaseModel):
    """生成内容响应模型"""
    id: int
    user_id: int  # 添加用户ID字段
    title: str
    content: str
    summary: Optional[str] = None
    tags: Optional[str] = None
    platform: Optional[str] = None
    content_type: Optional[str] = None
    style: Optional[str] = None
    status: Optional[str] = None  # 改为可选，因为数据库中可能为NULL
    source_data_ids: Optional[str] = None
    
    # 统计数据
    word_count: Optional[int] = None
    char_count: Optional[int] = None
    sentence_count: Optional[int] = None
    paragraph_count: Optional[int] = None
    
    # 评分数据
    quality_score: Optional[float] = None
    quality_details: Optional[Dict[str, Any]] = None
    seo_score: Optional[float] = None
    seo_details: Optional[Dict[str, Any]] = None
    
    # 关键词
    keywords: Optional[List[str]] = None
    extracted_keywords: Optional[List[str]] = None
    
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class GeneratedContentList(BaseModel):
    """生成内容列表响应模型"""
    items: List[GeneratedContentResponse]
    total: int
    page: int
    page_size: int

# 内容发布相关模型
class PublishRecordCreate(BaseModel):
    """创建发布记录请求模型"""
    content_id: int = Field(..., description="内容ID")
    platform: str = Field(..., description="发布平台")
    platform_post_id: Optional[str] = Field(None, description="平台文章ID")
    status: str = Field("pending", description="发布状态")
    response_data: Optional[Dict] = Field(None, description="响应数据")
    error_message: Optional[str] = Field(None, description="错误信息")

class PublishRecordResponse(BaseModel):
    """发布记录响应模型"""
    id: int
    user_id: int  # 添加用户ID字段
    content_id: int
    platform: str
    platform_post_id: Optional[str]
    status: str
    publish_time: Optional[datetime]
    response_data: Optional[str]
    error_message: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True

class PublishRecordList(BaseModel):
    """发布记录列表响应模型"""
    items: List[PublishRecordResponse]
    total: int
    page: int
    page_size: int

# 系统配置相关模型
class UserConfigCreate(BaseModel):
    """创建用户配置请求模型"""
    config_key: str = Field(..., description="配置键")
    config_value: str = Field(..., description="配置值")
    description: Optional[str] = Field(None, description="配置描述")

class UserConfigUpdate(BaseModel):
    """更新用户配置请求模型"""
    config_value: str = Field(..., description="配置值")
    description: Optional[str] = Field(None, description="配置描述")

class UserConfigResponse(BaseModel):
    """用户配置响应模型"""
    id: int
    user_id: int  # 添加用户ID字段
    config_key: str
    config_value: str
    description: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class UserConfigList(BaseModel):
    """用户配置列表响应模型"""
    items: List[UserConfigResponse]
    total: int

# AI生成请求模型
class AIGenerateRequest(BaseModel):
    """AI生成请求模型"""
    source_data_ids: List[int] = Field(..., description="源数据ID列表")
    content_type: str = Field(..., description="内容类型")
    style: str = Field(..., description="写作风格")
    platform: str = Field(..., description="目标平台")
    additional_requirements: Optional[str] = Field(None, description="额外要求")

# 数据采集请求模型
class DataCollectionRequest(BaseModel):
    """数据采集请求模型"""
    platforms: List[str] = Field(..., description="采集平台列表")
    keywords: List[str] = Field(default=[], description="关键词列表")
    max_count: int = Field(default=50, description="最大采集数量")
    date_range: Optional[str] = Field(default=None, description="日期范围")

# 内容统计相关模型
class ContentStatsRequest(BaseModel):
    """内容统计请求模型"""
    content: str = Field(..., description="内容文本")
    title: Optional[str] = Field("", description="标题")
    keywords: Optional[List[str]] = Field(default=[], description="关键词列表")

class ContentStatsResponse(BaseModel):
    """内容统计响应模型"""
    word_count: int = Field(..., description="字数统计")
    char_count: int = Field(..., description="字符数统计")
    sentence_count: int = Field(..., description="句子数统计")
    paragraph_count: int = Field(..., description="段落数统计")
    quality_score: float = Field(..., description="质量评分")
    quality_details: Dict[str, Any] = Field(..., description="质量评分详情")
    seo_score: float = Field(..., description="SEO评分")
    seo_details: Dict[str, Any] = Field(..., description="SEO评分详情")
    basic_stats: Dict[str, Any] = Field(..., description="基础统计数据")

class ContentSaveRequest(BaseModel):
    """内容保存请求模型"""
    title: str = Field(..., description="标题")
    content: str = Field(..., description="内容")
    content_type: Optional[str] = Field("article", description="内容类型")
    target_platform: Optional[str] = Field(None, description="目标平台")
    keywords: Optional[List[str]] = Field(default=[], description="关键词列表")
    source_data_ids: Optional[List[int]] = Field(default=[], description="源数据ID列表")
    generation_params: Optional[Dict[str, Any]] = Field(default={}, description="生成参数")

# 统计数据模型
class ContentOptimizationRequest(BaseModel):
    """内容优化请求模型"""
    content: str = Field(..., description="待优化内容")
    optimization_type: str = Field(..., description="优化类型")
    target_platform: Optional[str] = Field(None, description="目标平台")
    additional_requirements: Optional[str] = Field(None, description="额外要求")

class PublishRequest(BaseModel):
    """发布请求模型"""
    content_id: int = Field(..., description="内容ID")
    platform: str = Field(..., description="发布平台")
    publish_config: Optional[Dict[str, Any]] = Field(None, description="发布配置")
    schedule_time: Optional[datetime] = Field(None, description="定时发布时间")

class BatchPublishRequest(BaseModel):
    """批量发布请求模型"""
    content_ids: List[int] = Field(..., description="内容ID列表")
    platforms: List[str] = Field(..., description="发布平台列表")
    publish_config: Optional[Dict[str, Any]] = Field(None, description="发布配置")
    schedule_time: Optional[datetime] = Field(None, description="定时发布时间")

class SystemConfigRequest(BaseModel):
    """系统配置请求模型"""
    config_key: str = Field(..., description="配置键")
    config_value: str = Field(..., description="配置值")
    description: Optional[str] = Field(None, description="配置描述")

class DatabaseStatsResponse(BaseModel):
    """数据库统计响应模型"""
    total_records: int = Field(..., description="总记录数")
    table_stats: Dict[str, int] = Field(..., description="表统计")
    database_size: str = Field(..., description="数据库大小")
    last_backup: Optional[datetime] = Field(None, description="最后备份时间")

class StatisticsResponse(BaseModel):
    """统计数据响应模型"""
    collected_data_count: int
    generated_content_count: int
    published_content_count: int
    draft_content_count: int
    today_generated: int
    today_published: int
    platform_stats: Dict[str, int]
    recent_activity: List[Dict[str, Any]]

# 系统设置相关模型
class SystemSettingCreate(BaseModel):
    setting_key: str
    setting_value: Optional[str] = None
    setting_type: str = "string"
    description: Optional[str] = None
    is_active: bool = True

class SystemSettingUpdate(BaseModel):
    setting_value: Optional[str] = None
    setting_type: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None

class SystemSettingResponse(BaseModel):
    id: int
    setting_key: str
    setting_value: Optional[str]
    setting_type: str
    description: Optional[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# 平台设置相关模型
class PlatformSettingCreate(BaseModel):
    platform_name: str
    setting_key: str
    setting_value: Optional[str] = None
    is_encrypted: bool = False
    is_active: bool = True

class PlatformSettingUpdate(BaseModel):
    setting_value: Optional[str] = None
    is_encrypted: Optional[bool] = None
    is_active: Optional[bool] = None

class PlatformSettingResponse(BaseModel):
    id: int
    platform_name: str
    setting_key: str
    setting_value: Optional[str]
    is_encrypted: bool
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# 安全设置相关模型
class SecuritySettingCreate(BaseModel):
    setting_key: str
    setting_value: Optional[str] = None
    setting_type: str = "string"
    is_sensitive: bool = False
    description: Optional[str] = None
    is_active: bool = True

class SecuritySettingUpdate(BaseModel):
    setting_value: Optional[str] = None
    setting_type: Optional[str] = None
    is_sensitive: Optional[bool] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None

class SecuritySettingResponse(BaseModel):
    id: int
    setting_key: str
    setting_value: Optional[str]
    setting_type: str
    is_sensitive: bool
    description: Optional[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# 备份记录相关模型
class BackupRecordCreate(BaseModel):
    backup_type: str
    backup_path: Optional[str] = None
    file_size: Optional[int] = None
    status: str = "pending"

class BackupRecordUpdate(BaseModel):
    backup_path: Optional[str] = None
    file_size: Optional[int] = None
    status: Optional[str] = None
    error_message: Optional[str] = None
    completed_at: Optional[datetime] = None

class BackupRecordResponse(BaseModel):
    id: int
    backup_type: str
    backup_path: Optional[str]
    file_size: Optional[int]
    status: str
    error_message: Optional[str]
    created_at: datetime
    completed_at: Optional[datetime]

    class Config:
        from_attributes = True

# 数据库设置相关模型
class DatabaseSettingCreate(BaseModel):
    setting_key: str
    setting_value: Optional[str] = None
    setting_type: str = "string"
    description: Optional[str] = None
    is_active: bool = True

class DatabaseSettingUpdate(BaseModel):
    setting_value: Optional[str] = None
    setting_type: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None

class DatabaseSettingResponse(BaseModel):
    id: int
    setting_key: str
    setting_value: Optional[str]
    setting_type: str
    description: Optional[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# 配置列表响应模型
class SystemSettingList(BaseModel):
    settings: List[SystemSettingResponse]
    total: int

class PlatformSettingList(BaseModel):
    settings: List[PlatformSettingResponse]
    total: int

class SecuritySettingList(BaseModel):
    settings: List[SecuritySettingResponse]
    total: int

class BackupRecordList(BaseModel):
    records: List[BackupRecordResponse]
    total: int

class DatabaseSettingList(BaseModel):
    settings: List[DatabaseSettingResponse]
    total: int