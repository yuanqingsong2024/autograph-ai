-- AI模型配置表 (PostgreSQL版本)
-- 创建时间: 2024-11-13
-- 版本: 1.0.0
-- 用于存储AI模型的配置信息，支持多模型管理

-- 创建AI模型配置表
CREATE TABLE IF NOT EXISTS ai_model_configs (
    id SERIAL PRIMARY KEY,
    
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
    temperature DECIMAL(3,2) DEFAULT 0.7,
    
    -- 成本配置
    cost_per_1k_tokens DECIMAL(10,6) DEFAULT 0.0,
    
    -- 状态管理
    is_default BOOLEAN DEFAULT FALSE,
    is_enabled BOOLEAN DEFAULT TRUE,
    is_available BOOLEAN DEFAULT TRUE,
    
    -- 使用统计
    total_requests INTEGER DEFAULT 0,
    total_tokens INTEGER DEFAULT 0,
    total_cost DECIMAL(10,2) DEFAULT 0.0,
    last_used_at TIMESTAMP WITH TIME ZONE,
    
    -- 系统字段
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    -- 约束
    CHECK (provider IN ('qwen', 'wenxin', 'zhipu', 'openai', 'custom'))
);

-- 创建索引以提高查询性能
CREATE INDEX IF NOT EXISTS idx_ai_model_provider ON ai_model_configs(provider);
CREATE INDEX IF NOT EXISTS idx_ai_model_enabled ON ai_model_configs(is_enabled);
CREATE INDEX IF NOT EXISTS idx_ai_model_default ON ai_model_configs(is_default);
CREATE INDEX IF NOT EXISTS idx_ai_model_name ON ai_model_configs(model_name);
CREATE INDEX IF NOT EXISTS idx_ai_model_updated_at ON ai_model_configs(updated_at);

-- 创建或替换触发器函数：自动更新updated_at字段
CREATE OR REPLACE FUNCTION update_ai_model_configs_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- 创建触发器：自动更新updated_at字段
DROP TRIGGER IF EXISTS trigger_update_ai_model_configs_timestamp ON ai_model_configs;
CREATE TRIGGER trigger_update_ai_model_configs_timestamp
    BEFORE UPDATE ON ai_model_configs
    FOR EACH ROW
    EXECUTE FUNCTION update_ai_model_configs_timestamp();

-- 创建或替换触发器函数：确保只有一个默认模型
CREATE OR REPLACE FUNCTION ensure_single_default_model()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.is_default = TRUE AND (OLD.is_default = FALSE OR OLD.is_default IS NULL) THEN
        UPDATE ai_model_configs 
        SET is_default = FALSE 
        WHERE is_default = TRUE AND id != NEW.id;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- 创建触发器：确保只有一个默认模型
DROP TRIGGER IF EXISTS trigger_ensure_single_default_model ON ai_model_configs;
CREATE TRIGGER trigger_ensure_single_default_model
    BEFORE UPDATE ON ai_model_configs
    FOR EACH ROW
    EXECUTE FUNCTION ensure_single_default_model();

-- 创建或替换触发器函数：防止删除默认模型
CREATE OR REPLACE FUNCTION prevent_delete_default_model()
RETURNS TRIGGER AS $$
BEGIN
    IF OLD.is_default = TRUE THEN
        RAISE EXCEPTION '无法删除默认模型，请先设置其他模型为默认';
    END IF;
    RETURN OLD;
END;
$$ LANGUAGE plpgsql;

-- 创建触发器：防止删除默认模型
DROP TRIGGER IF EXISTS trigger_prevent_delete_default_model ON ai_model_configs;
CREATE TRIGGER trigger_prevent_delete_default_model
    BEFORE DELETE ON ai_model_configs
    FOR EACH ROW
    EXECUTE FUNCTION prevent_delete_default_model();

-- 添加表注释
COMMENT ON TABLE ai_model_configs IS 'AI模型配置表，存储多个AI模型的配置信息';
COMMENT ON COLUMN ai_model_configs.model_name IS '模型唯一标识名称';
COMMENT ON COLUMN ai_model_configs.display_name IS '模型显示名称';
COMMENT ON COLUMN ai_model_configs.provider IS 'AI服务提供商：qwen, wenxin, zhipu, openai, custom';
COMMENT ON COLUMN ai_model_configs.api_key IS 'API密钥（加密存储）';
COMMENT ON COLUMN ai_model_configs.secret_key IS 'Secret密钥（部分提供商需要，如文心一言）';
COMMENT ON COLUMN ai_model_configs.base_url IS 'API基础URL（可选）';
COMMENT ON COLUMN ai_model_configs.model_type IS '具体模型类型，如qwen-turbo, gpt-4等';
COMMENT ON COLUMN ai_model_configs.max_tokens IS '最大token数';
COMMENT ON COLUMN ai_model_configs.temperature IS '生成温度参数（0-2）';
COMMENT ON COLUMN ai_model_configs.cost_per_1k_tokens IS '每1000 tokens的成本';
COMMENT ON COLUMN ai_model_configs.is_default IS '是否为默认模型';
COMMENT ON COLUMN ai_model_configs.is_enabled IS '是否启用';
COMMENT ON COLUMN ai_model_configs.is_available IS '是否可用（连接测试结果）';
COMMENT ON COLUMN ai_model_configs.total_requests IS '总请求次数';
COMMENT ON COLUMN ai_model_configs.total_tokens IS '总使用token数';
COMMENT ON COLUMN ai_model_configs.total_cost IS '总成本';
COMMENT ON COLUMN ai_model_configs.last_used_at IS '最后使用时间';

-- 插入示例数据（可选）
-- 注意：实际部署时应该从环境变量迁移现有配置
INSERT INTO ai_model_configs (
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
)
ON CONFLICT (model_name) DO NOTHING;
