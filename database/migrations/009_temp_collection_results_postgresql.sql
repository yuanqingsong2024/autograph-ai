-- 临时采集结果表 (PostgreSQL版本)
-- 创建时间: 2024-12-18
-- 用途: 存储采集任务完成后的临时结果，等待用户筛选保留
-- 需求: 5.1

CREATE TABLE IF NOT EXISTS temp_collection_results (
    id SERIAL PRIMARY KEY,
    session_id VARCHAR(36) NOT NULL,           -- 采集会话ID (UUID)
    user_id INTEGER NOT NULL,                  -- 用户ID
    title TEXT NOT NULL,                       -- 标题
    content TEXT,                              -- 内容
    source VARCHAR(50),                        -- 来源平台
    source_url TEXT,                           -- 原始链接
    author VARCHAR(100),                       -- 作者
    images JSONB,                              -- JSON格式存储图片列表
    featured_image JSONB,                      -- JSON格式存储特色图片
    metadata JSONB,                            -- JSON格式存储元数据
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP,                      -- 过期时间（24小时后自动清理）
    
    -- 外键约束
    CONSTRAINT fk_temp_collection_results_user 
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 创建索引
CREATE INDEX IF NOT EXISTS idx_temp_collection_results_session_id 
    ON temp_collection_results(session_id);

CREATE INDEX IF NOT EXISTS idx_temp_collection_results_user_id 
    ON temp_collection_results(user_id);

CREATE INDEX IF NOT EXISTS idx_temp_collection_results_expires_at 
    ON temp_collection_results(expires_at);

-- 组合索引：用于按会话和用户查询
CREATE INDEX IF NOT EXISTS idx_temp_collection_results_session_user 
    ON temp_collection_results(session_id, user_id);
