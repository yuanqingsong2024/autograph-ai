-- 创建用户配置表
-- 用于存储用户的各种配置信息，包括平台配置、AI配置等

-- 创建用户配置表
CREATE TABLE IF NOT EXISTS user_configs (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    config_key VARCHAR(255) NOT NULL,
    config_value TEXT,
    category VARCHAR(100) DEFAULT 'general',
    description TEXT,
    is_encrypted BOOLEAN DEFAULT FALSE,
    is_sensitive BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    -- 创建唯一约束，确保每个用户的每个配置键只有一条记录
    UNIQUE(user_id, config_key)
);

-- 创建索引以提高查询性能
CREATE INDEX IF NOT EXISTS idx_user_configs_user_id ON user_configs(user_id);
CREATE INDEX IF NOT EXISTS idx_user_configs_category ON user_configs(category);
CREATE INDEX IF NOT EXISTS idx_user_configs_config_key ON user_configs(config_key);
CREATE INDEX IF NOT EXISTS idx_user_configs_updated_at ON user_configs(updated_at);

-- 创建用户设置表（用于更复杂的配置）
CREATE TABLE IF NOT EXISTS user_settings (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    setting_type VARCHAR(100) NOT NULL,
    setting_key VARCHAR(255) NOT NULL,
    setting_value TEXT,
    is_encrypted BOOLEAN DEFAULT FALSE,
    is_sensitive BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    -- 创建唯一约束
    UNIQUE(user_id, setting_type, setting_key)
);

-- 创建用户设置表的索引
CREATE INDEX IF NOT EXISTS idx_user_settings_user_id ON user_settings(user_id);
CREATE INDEX IF NOT EXISTS idx_user_settings_type ON user_settings(setting_type);
CREATE INDEX IF NOT EXISTS idx_user_settings_updated_at ON user_settings(updated_at);

-- 插入一些示例配置数据（用于测试）
INSERT INTO user_configs (user_id, config_key, config_value, category, description) VALUES
(1, 'platform.wechat', '{"enabled": true, "configured": true, "status": "已启用", "config": {"appId": "wx1234567890abcdef", "appSecret": "demo_secret", "account_name": "AI科技公众号"}}', 'platform', '微信公众号平台配置'),
(1, 'platform.weibo', '{"enabled": true, "configured": true, "status": "已启用", "config": {"appKey": "12345678", "appSecret": "demo_secret", "account_name": "AI科技微博"}}', 'platform', '新浪微博平台配置'),
(1, 'platform.zhihu', '{"enabled": true, "configured": true, "status": "已启用", "config": {"clientId": "zhihu_client_123", "clientSecret": "demo_secret", "account_name": "AI技术专栏"}}', 'platform', '知乎平台配置'),
(1, 'platform.xiaohongshu', '{"enabled": false, "configured": false, "status": "未配置", "config": {}}', 'platform', '小红书平台配置'),
(1, 'platform.toutiao', '{"enabled": false, "configured": false, "status": "未配置", "config": {}}', 'platform', '今日头条平台配置'),
(1, 'platform.douyin', '{"enabled": false, "configured": false, "status": "未配置", "config": {}}', 'platform', '抖音平台配置'),
(1, 'platform.bilibili', '{"enabled": false, "configured": false, "status": "未配置", "config": {}}', 'platform', 'B站平台配置'),
(1, 'platform.kuaishou', '{"enabled": false, "configured": false, "status": "未配置", "config": {}}', 'platform', '快手平台配置')
ON CONFLICT (user_id, config_key) DO NOTHING;

-- 插入AI配置示例
INSERT INTO user_configs (user_id, config_key, config_value, category, description) VALUES
(1, 'ai_provider', '"openai"', 'ai', 'AI服务提供商'),
(1, 'ai_apiKey', '"demo_api_key"', 'ai', 'AI API密钥'),
(1, 'ai_apiEndpoint', '"https://api.openai.com/v1"', 'ai', 'AI API端点'),
(1, 'ai_defaultModel', '"gpt-4"', 'ai', '默认AI模型'),
(1, 'ai_maxTokens', '4000', 'ai', '最大Token数'),
(1, 'ai_temperature', '0.7', 'ai', 'AI生成温度参数')
ON CONFLICT (user_id, config_key) DO NOTHING;

-- 插入系统配置示例
INSERT INTO user_configs (user_id, config_key, config_value, category, description) VALUES
(1, 'system_appName', '"Autograph.ai"', 'system', '应用名称'),
(1, 'system_version', '"1.0.0"', 'system', '系统版本'),
(1, 'system_logLevel', '"info"', 'system', '日志级别'),
(1, 'system_enableAnalytics', 'true', 'system', '启用分析'),
(1, 'system_enableNotifications', 'true', 'system', '启用通知')
ON CONFLICT (user_id, config_key) DO NOTHING;

-- 创建更新时间触发器函数
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- 为user_configs表创建更新时间触发器
DROP TRIGGER IF EXISTS update_user_configs_updated_at ON user_configs;
CREATE TRIGGER update_user_configs_updated_at
    BEFORE UPDATE ON user_configs
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- 为user_settings表创建更新时间触发器
DROP TRIGGER IF EXISTS update_user_settings_updated_at ON user_settings;
CREATE TRIGGER update_user_settings_updated_at
    BEFORE UPDATE ON user_settings
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- 添加注释
COMMENT ON TABLE user_configs IS '用户配置表，存储用户的各种配置信息';
COMMENT ON COLUMN user_configs.user_id IS '用户ID';
COMMENT ON COLUMN user_configs.config_key IS '配置键，格式如：platform.wechat, ai_provider等';
COMMENT ON COLUMN user_configs.config_value IS '配置值，JSON格式或简单字符串';
COMMENT ON COLUMN user_configs.category IS '配置分类：platform, ai, system, ui等';
COMMENT ON COLUMN user_configs.description IS '配置描述';
COMMENT ON COLUMN user_configs.is_encrypted IS '是否加密存储';
COMMENT ON COLUMN user_configs.is_sensitive IS '是否为敏感信息';

COMMENT ON TABLE user_settings IS '用户设置表，存储更复杂的用户设置';
COMMENT ON COLUMN user_settings.setting_type IS '设置类型：ai_models, preferences等';
COMMENT ON COLUMN user_settings.setting_key IS '设置键';
COMMENT ON COLUMN user_settings.setting_value IS '设置值，通常为JSON格式';