-- 用户采集偏好表
-- 创建时间: 2024-12-10
-- 用途: 存储用户的数据采集方式偏好设置
-- 需求: 15.1, 15.2

-- SQLite版本
CREATE TABLE IF NOT EXISTS user_collection_preferences (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL UNIQUE,
    default_method VARCHAR(20) DEFAULT 'auto',  -- 默认采集方式: api/crawler/ai/auto
    remember_choice BOOLEAN DEFAULT TRUE,  -- 是否记住选择
    cost_warning_threshold REAL DEFAULT 10.0,  -- 成本警告阈值（元）
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    -- 外键约束
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 创建索引
CREATE INDEX IF NOT EXISTS idx_user_collection_preferences_user_id 
    ON user_collection_preferences(user_id);
