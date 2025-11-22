-- 数据采集API配置表（PostgreSQL版本）
-- 创建时间: 2024-12-15
-- 用途: 存储用户的数据采集API配置（聚合数据、Jina Reader、Dify等）

-- PostgreSQL版本
CREATE TABLE IF NOT EXISTS data_collection_api_configs (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    service_name VARCHAR(50) NOT NULL,  -- 服务名称: juhe, jina_reader, dify
    api_key TEXT,  -- API密钥（加密存储）
    api_secret TEXT,  -- API密钥（可选，加密存储）
    agent_id VARCHAR(200),  -- 智能体ID（Dify专用）
    base_url VARCHAR(500),  -- API基础URL
    enabled BOOLEAN DEFAULT TRUE,  -- 是否启用
    rate_limit INTEGER DEFAULT 60,  -- 速率限制（次/分钟）
    monthly_quota INTEGER DEFAULT 10000,  -- 月度配额
    cost_per_call REAL DEFAULT 0.0,  -- 每次调用成本
    
    -- 统计数据
    total_calls INTEGER DEFAULT 0,  -- 总调用次数
    total_cost REAL DEFAULT 0.0,  -- 总成本
    last_call_at TIMESTAMP,  -- 最后调用时间
    
    -- 系统字段
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- 唯一约束：每个用户每个服务只能有一条配置
    UNIQUE(user_id, service_name),
    
    -- 外键约束
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 创建索引
CREATE INDEX IF NOT EXISTS idx_data_collection_api_configs_user_id 
    ON data_collection_api_configs(user_id);

CREATE INDEX IF NOT EXISTS idx_data_collection_api_configs_service_name 
    ON data_collection_api_configs(service_name);

CREATE INDEX IF NOT EXISTS idx_data_collection_api_configs_enabled 
    ON data_collection_api_configs(enabled);

-- 创建更新时间触发器
CREATE OR REPLACE FUNCTION update_data_collection_api_configs_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_update_data_collection_api_configs_updated_at
    BEFORE UPDATE ON data_collection_api_configs
    FOR EACH ROW
    EXECUTE FUNCTION update_data_collection_api_configs_updated_at();
