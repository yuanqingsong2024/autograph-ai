-- 用户采集偏好表 (PostgreSQL版本)
-- 创建时间: 2024-12-10
-- 用途: 存储用户的数据采集方式偏好设置
-- 需求: 15.1, 15.2

CREATE TABLE IF NOT EXISTS user_collection_preferences (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL UNIQUE,
    default_method VARCHAR(20) DEFAULT 'auto',  -- 默认采集方式: api/crawler/ai/auto
    remember_choice BOOLEAN DEFAULT TRUE,  -- 是否记住选择
    cost_warning_threshold DECIMAL(10, 2) DEFAULT 10.0,  -- 成本警告阈值（元）
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- 外键约束
    CONSTRAINT fk_user_collection_preferences_user
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 创建索引
CREATE INDEX IF NOT EXISTS idx_user_collection_preferences_user_id 
    ON user_collection_preferences(user_id);

-- 创建更新时间触发器
CREATE OR REPLACE FUNCTION update_user_collection_preferences_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trigger_update_user_collection_preferences_updated_at 
    ON user_collection_preferences;

CREATE TRIGGER trigger_update_user_collection_preferences_updated_at
    BEFORE UPDATE ON user_collection_preferences
    FOR EACH ROW
    EXECUTE FUNCTION update_user_collection_preferences_updated_at();
