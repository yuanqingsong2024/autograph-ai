-- Autograph.ai 初始数据库架构
-- 创建时间: 2024-12-15
-- 版本: 1.0.0

-- 采集内容表
CREATE TABLE IF NOT EXISTS collected_contents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title VARCHAR(500) NOT NULL,
    content TEXT,
    summary TEXT,
    source_platform VARCHAR(50) NOT NULL,
    source_url VARCHAR(1000),
    author VARCHAR(200),
    publish_time DATETIME,
    
    -- 互动数据
    engagement_metrics JSON,
    view_count INTEGER DEFAULT 0,
    like_count INTEGER DEFAULT 0,
    share_count INTEGER DEFAULT 0,
    comment_count INTEGER DEFAULT 0,
    
    -- 内容分析
    keywords JSON,
    tags JSON,
    category VARCHAR(100),
    sentiment_score REAL,
    quality_score REAL,
    
    -- 系统字段
    is_processed BOOLEAN DEFAULT FALSE,
    is_deleted BOOLEAN DEFAULT FALSE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 生成内容表
CREATE TABLE IF NOT EXISTS generated_contents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title VARCHAR(500) NOT NULL,
    content TEXT NOT NULL,
    summary TEXT,
    
    -- 内容属性
    content_type VARCHAR(50),
    target_platform VARCHAR(50),
    writing_style VARCHAR(50),
    target_audience VARCHAR(100),
    
    -- 生成参数
    source_data_ids JSON,
    generation_params JSON,
    ai_model VARCHAR(100),
    template_id INTEGER,
    
    -- 内容统计
    word_count INTEGER DEFAULT 0,
    reading_time INTEGER,
    seo_score REAL,
    readability_score REAL,
    
    -- 状态管理
    status VARCHAR(20) DEFAULT 'draft',
    version INTEGER DEFAULT 1,
    
    -- 系统字段
    is_deleted BOOLEAN DEFAULT FALSE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 内容模板表
CREATE TABLE IF NOT EXISTS content_templates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(200) NOT NULL,
    description TEXT,
    
    -- 模板配置
    template_content TEXT NOT NULL,
    variables JSON,
    platform VARCHAR(50),
    content_type VARCHAR(50),
    style VARCHAR(50),
    
    -- 使用统计
    usage_count INTEGER DEFAULT 0,
    success_rate REAL,
    
    -- 状态管理
    is_active BOOLEAN DEFAULT TRUE,
    is_system BOOLEAN DEFAULT FALSE,
    
    -- 系统字段
    created_by INTEGER,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 平台账号表
CREATE TABLE IF NOT EXISTS platform_accounts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    platform VARCHAR(50) NOT NULL,
    account_name VARCHAR(200) NOT NULL,
    account_id VARCHAR(200),
    
    -- 认证信息
    credentials JSON,
    access_token TEXT,
    refresh_token TEXT,
    token_expires_at DATETIME,
    
    -- 账号配置
    config JSON,
    rate_limit JSON,
    
    -- 状态管理
    status VARCHAR(20) DEFAULT 'active',
    last_used DATETIME,
    last_error TEXT,
    
    -- 统计信息
    total_posts INTEGER DEFAULT 0,
    success_posts INTEGER DEFAULT 0,
    failed_posts INTEGER DEFAULT 0,
    
    -- 系统字段
    is_deleted BOOLEAN DEFAULT FALSE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 发布任务表
CREATE TABLE IF NOT EXISTS publish_tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    content_id INTEGER NOT NULL,
    platform_account_id INTEGER NOT NULL,
    
    -- 任务配置
    platform VARCHAR(50) NOT NULL,
    publish_config JSON,
    scheduled_time DATETIME,
    
    -- 发布结果
    status VARCHAR(20) DEFAULT 'pending',
    platform_post_id VARCHAR(200),
    platform_post_url VARCHAR(1000),
    
    -- 执行信息
    executed_at DATETIME,
    completed_at DATETIME,
    response_data JSON,
    error_message TEXT,
    error_code VARCHAR(50),
    
    -- 重试机制
    retry_count INTEGER DEFAULT 0,
    max_retries INTEGER DEFAULT 3,
    next_retry_at DATETIME,
    
    -- 系统字段
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    -- 外键约束
    FOREIGN KEY (content_id) REFERENCES generated_contents(id),
    FOREIGN KEY (platform_account_id) REFERENCES platform_accounts(id)
);

-- 用户表
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username VARCHAR(100) UNIQUE NOT NULL,
    email VARCHAR(200) UNIQUE,
    password_hash VARCHAR(255),
    
    -- 用户信息
    full_name VARCHAR(200),
    avatar_url VARCHAR(500),
    bio TEXT,
    
    -- 权限和状态
    role VARCHAR(50) DEFAULT 'user',
    is_active BOOLEAN DEFAULT TRUE,
    is_verified BOOLEAN DEFAULT FALSE,
    
    -- 登录信息
    last_login DATETIME,
    login_count INTEGER DEFAULT 0,
    
    -- 系统字段
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 用户配置表
CREATE TABLE IF NOT EXISTS user_configs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER DEFAULT 1,
    config_key VARCHAR(100) NOT NULL,
    config_value TEXT,
    config_type VARCHAR(50) DEFAULT 'string',
    
    -- 配置元信息
    category VARCHAR(50),
    description TEXT,
    is_sensitive BOOLEAN DEFAULT FALSE,
    is_system BOOLEAN DEFAULT FALSE,
    
    -- 验证规则
    validation_rules JSON,
    default_value TEXT,
    
    -- 系统字段
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 内容分析表
CREATE TABLE IF NOT EXISTS content_analytics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    content_id INTEGER NOT NULL,
    
    -- 内容质量指标
    readability_score REAL,
    seo_score REAL,
    engagement_prediction REAL,
    
    -- 关键词分析
    keywords JSON,
    keyword_density JSON,
    
    -- 情感分析
    sentiment_score REAL,
    sentiment_label VARCHAR(20),
    
    -- 内容特征
    word_count INTEGER,
    sentence_count INTEGER,
    paragraph_count INTEGER,
    
    -- 分析时间
    analyzed_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    -- 外键约束
    FOREIGN KEY (content_id) REFERENCES generated_contents(id)
);

-- 发布分析表
CREATE TABLE IF NOT EXISTS publish_analytics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    publish_task_id INTEGER NOT NULL,
    platform VARCHAR(50) NOT NULL,
    
    -- 发布效果数据
    view_count INTEGER DEFAULT 0,
    like_count INTEGER DEFAULT 0,
    share_count INTEGER DEFAULT 0,
    comment_count INTEGER DEFAULT 0,
    click_count INTEGER DEFAULT 0,
    
    -- 互动率计算
    engagement_rate REAL,
    click_through_rate REAL,
    
    -- 时间序列数据
    metrics_data JSON,
    
    -- 数据收集时间
    collected_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    data_source VARCHAR(50),
    
    -- 外键约束
    FOREIGN KEY (publish_task_id) REFERENCES publish_tasks(id)
);

-- 创建索引以优化查询性能
-- 采集内容索引
CREATE INDEX IF NOT EXISTS idx_collected_platform ON collected_contents(source_platform);
CREATE INDEX IF NOT EXISTS idx_collected_created_at ON collected_contents(created_at);
CREATE INDEX IF NOT EXISTS idx_collected_quality ON collected_contents(quality_score);
CREATE INDEX IF NOT EXISTS idx_collected_category ON collected_contents(category);

-- 生成内容索引
CREATE INDEX IF NOT EXISTS idx_generated_status ON generated_contents(status);
CREATE INDEX IF NOT EXISTS idx_generated_created_at ON generated_contents(created_at);
CREATE INDEX IF NOT EXISTS idx_generated_platform ON generated_contents(target_platform);
CREATE INDEX IF NOT EXISTS idx_generated_type ON generated_contents(content_type);

-- 内容模板索引
CREATE INDEX IF NOT EXISTS idx_template_platform ON content_templates(platform);
CREATE INDEX IF NOT EXISTS idx_template_type ON content_templates(content_type);
CREATE INDEX IF NOT EXISTS idx_template_active ON content_templates(is_active);

-- 平台账号索引
CREATE INDEX IF NOT EXISTS idx_platform_accounts_platform ON platform_accounts(platform);
CREATE INDEX IF NOT EXISTS idx_platform_accounts_status ON platform_accounts(status);
CREATE INDEX IF NOT EXISTS idx_platform_accounts_name ON platform_accounts(account_name);

-- 发布任务索引
CREATE INDEX IF NOT EXISTS idx_publish_tasks_status ON publish_tasks(status);
CREATE INDEX IF NOT EXISTS idx_publish_tasks_platform ON publish_tasks(platform);
CREATE INDEX IF NOT EXISTS idx_publish_tasks_scheduled ON publish_tasks(scheduled_time);
CREATE INDEX IF NOT EXISTS idx_publish_tasks_content ON publish_tasks(content_id);

-- 用户索引
CREATE INDEX IF NOT EXISTS idx_users_username ON users(username);
CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
CREATE INDEX IF NOT EXISTS idx_users_role ON users(role);

-- 用户配置索引
CREATE INDEX IF NOT EXISTS idx_user_configs_key ON user_configs(config_key);
CREATE INDEX IF NOT EXISTS idx_user_configs_category ON user_configs(category);
CREATE INDEX IF NOT EXISTS idx_user_configs_user ON user_configs(user_id);

-- 分析表索引
CREATE INDEX IF NOT EXISTS idx_content_analytics_content ON content_analytics(content_id);
CREATE INDEX IF NOT EXISTS idx_content_analytics_analyzed ON content_analytics(analyzed_at);
CREATE INDEX IF NOT EXISTS idx_publish_analytics_task ON publish_analytics(publish_task_id);
CREATE INDEX IF NOT EXISTS idx_publish_analytics_platform ON publish_analytics(platform);
CREATE INDEX IF NOT EXISTS idx_publish_analytics_collected ON publish_analytics(collected_at);

-- 插入默认数据
-- 创建默认用户
INSERT OR IGNORE INTO users (id, username, email, full_name, role, is_active, is_verified) 
VALUES (1, 'admin', 'admin@autograph.ai', 'System Administrator', 'admin', TRUE, TRUE);

-- 插入默认系统配置
INSERT OR IGNORE INTO user_configs (config_key, config_value, category, description, is_system) VALUES
('system.version', '1.0.0', 'system', '系统版本号', TRUE),
('system.initialized', 'true', 'system', '系统是否已初始化', TRUE),
('ai.default_model', 'gpt-3.5-turbo', 'ai', '默认AI模型', FALSE),
('ai.max_tokens', '2000', 'ai', 'AI生成最大token数', FALSE),
('collection.batch_size', '50', 'collection', '数据采集批次大小', FALSE),
('publish.retry_count', '3', 'publish', '发布重试次数', FALSE);

-- 插入默认内容模板
INSERT OR IGNORE INTO content_templates (name, description, template_content, platform, content_type, style, is_system) VALUES
('通用文章模板', '适用于各平台的通用文章模板', 
'# {{title}}

## 引言
{{introduction}}

## 主要内容
{{main_content}}

## 总结
{{conclusion}}

---
*本文由 Autograph.ai 自动生成*', 
'general', 'article', 'professional', TRUE),

('社交媒体帖子模板', '适用于微博、Twitter等社交媒体的短文本模板',
'{{content}}

{{hashtags}}

#AI生成 #自动化内容',
'social', 'post', 'casual', TRUE),

('新闻摘要模板', '新闻内容摘要模板',
'📰 {{title}}

🔍 核心要点：
{{key_points}}

💡 影响分析：
{{impact_analysis}}

🔗 了解更多：{{source_url}}',
'news', 'summary', 'informative', TRUE);