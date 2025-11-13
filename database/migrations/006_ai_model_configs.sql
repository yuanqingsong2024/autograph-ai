-- AI模型配置表
-- 创建时间: 2024-11-13
-- 版本: 1.0.0
-- 用于存储AI模型的配置信息，支持多模型管理

-- 创建AI模型配置表
CREATE TABLE IF NOT EXISTS ai_model_configs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- 模型标识
    model_name VARCHAR(100) NOT NULL UNIQUE,
    display_name VARCHAR(200) NOT NULL,
    provider VARCHAR(50) NOT NULL,
    
    -- API配置
    api_key TEXT NOT NULL,
    secret_key TEXT,
    base_url VARCHAR(500),
    
    -- 模型参数
    model_type VARCHAR(50) NOT NULL,
    max_tokens INTEGER DEFAULT 2000,
    temperature REAL DEFAULT 0.7,
    
    -- 成本配置
    cost_per_1k_tokens REAL DEFAULT 0.0,
    
    -- 状态管理
    is_default BOOLEAN DEFAULT FALSE,
    is_enabled BOOLEAN DEFAULT TRUE,
    is_available BOOLEAN DEFAULT TRUE,
    
    -- 使用统计
    total_requests INTEGER DEFAULT 0,
    total_tokens INTEGER DEFAULT 0,
    total_cost REAL DEFAULT 0.0,
    last_used_at DATETIME,
    
    -- 系统字段
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    -- 约束
    CHECK (provider IN ('qwen', 'wenxin', 'zhipu', 'openai', 'custom'))
);

-- 创建索引以提高查询性能
CREATE INDEX IF NOT EXISTS idx_ai_model_provider ON ai_model_configs(provider);
CREATE INDEX IF NOT EXISTS idx_ai_model_enabled ON ai_model_configs(is_enabled);
CREATE INDEX IF NOT EXISTS idx_ai_model_default ON ai_model_configs(is_default);
CREATE INDEX IF NOT EXISTS idx_ai_model_name ON ai_model_configs(model_name);

-- 创建触发器：自动更新updated_at字段
CREATE TRIGGER IF NOT EXISTS update_ai_model_configs_timestamp
AFTER UPDATE ON ai_model_configs
FOR EACH ROW
BEGIN
    UPDATE ai_model_configs 
    SET updated_at = CURRENT_TIMESTAMP 
    WHERE id = NEW.id;
END;

-- 创建触发器：确保只有一个默认模型
CREATE TRIGGER IF NOT EXISTS ensure_single_default_model
BEFORE UPDATE ON ai_model_configs
FOR EACH ROW
WHEN NEW.is_default = TRUE AND OLD.is_default = FALSE
BEGIN
    UPDATE ai_model_configs 
    SET is_default = FALSE 
    WHERE is_default = TRUE AND id != NEW.id;
END;

-- 创建触发器：防止删除默认模型
CREATE TRIGGER IF NOT EXISTS prevent_delete_default_model
BEFORE DELETE ON ai_model_configs
FOR EACH ROW
WHEN OLD.is_default = TRUE
BEGIN
    SELECT RAISE(ABORT, '无法删除默认模型，请先设置其他模型为默认');
END;

-- 插入示例数据（可选）
-- 注意：实际部署时应该从环境变量迁移现有配置
INSERT OR IGNORE INTO ai_model_configs (
    model_name, 
    display_name, 
    provider, 
    api_key, 
    model_type, 
    max_tokens, 
    temperature, 
    cost_per_1k_tokens,
    is_default,
    is_enabled
) VALUES
(
    'qwen-turbo',
    '通义千问 Turbo',
    'qwen',
    'demo_api_key_replace_with_real',
    'qwen-turbo',
    2000,
    0.7,
    0.002,
    TRUE,
    TRUE
);
