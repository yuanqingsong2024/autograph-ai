-- Autograph.ai PostgreSQL 数据库建表语句
-- 创建时间: 2025-01-19
-- 版本: 1.0

-- 创建数据库（如果不存在）
-- CREATE DATABASE autograph_db;
-- \c autograph_db;

-- 创建用户表
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(100),
    avatar_url VARCHAR(255),
    is_active VARCHAR(10) DEFAULT 'true',
    is_admin VARCHAR(10) DEFAULT 'false',
    github_id VARCHAR(50),
    google_id VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_login TIMESTAMP
);

-- 创建数据采集表
CREATE TABLE IF NOT EXISTS collected_data (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(500) NOT NULL,
    content TEXT,
    platform VARCHAR(50),
    url VARCHAR(1000),
    engagement INTEGER DEFAULT 0,
    keywords TEXT,
    collected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 创建生成内容表
CREATE TABLE IF NOT EXISTS generated_content (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(500) NOT NULL,
    content TEXT NOT NULL,
    summary TEXT,
    tags TEXT,
    platform VARCHAR(50),
    content_type VARCHAR(50),
    style VARCHAR(50),
    status VARCHAR(20) DEFAULT 'draft',
    source_data_ids TEXT,
    word_count INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 创建发布记录表
CREATE TABLE IF NOT EXISTS publish_records (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    content_id INTEGER REFERENCES generated_content(id) ON DELETE CASCADE,
    platform VARCHAR(50),
    platform_post_id VARCHAR(100),
    status VARCHAR(20) DEFAULT 'pending',
    publish_time TIMESTAMP,
    response_data TEXT,
    error_message TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 创建用户配置表
CREATE TABLE IF NOT EXISTS user_config (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    config_key VARCHAR(100) NOT NULL,
    config_value TEXT,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 创建索引以提高查询性能
CREATE INDEX IF NOT EXISTS idx_collected_data_user_id ON collected_data(user_id);
CREATE INDEX IF NOT EXISTS idx_collected_data_platform ON collected_data(platform);
CREATE INDEX IF NOT EXISTS idx_collected_data_created_at ON collected_data(created_at);

CREATE INDEX IF NOT EXISTS idx_generated_content_user_id ON generated_content(user_id);
CREATE INDEX IF NOT EXISTS idx_generated_content_status ON generated_content(status);
CREATE INDEX IF NOT EXISTS idx_generated_content_platform ON generated_content(platform);
CREATE INDEX IF NOT EXISTS idx_generated_content_created_at ON generated_content(created_at);

CREATE INDEX IF NOT EXISTS idx_publish_records_user_id ON publish_records(user_id);
CREATE INDEX IF NOT EXISTS idx_publish_records_content_id ON publish_records(content_id);
CREATE INDEX IF NOT EXISTS idx_publish_records_status ON publish_records(status);
CREATE INDEX IF NOT EXISTS idx_publish_records_platform ON publish_records(platform);

CREATE INDEX IF NOT EXISTS idx_user_config_user_id ON user_config(user_id);
CREATE INDEX IF NOT EXISTS idx_user_config_key ON user_config(config_key);

CREATE INDEX IF NOT EXISTS idx_users_username ON users(username);
CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
CREATE INDEX IF NOT EXISTS idx_users_github_id ON users(github_id);
CREATE INDEX IF NOT EXISTS idx_users_google_id ON users(google_id);

-- 创建复合索引
CREATE INDEX IF NOT EXISTS idx_user_config_user_key ON user_config(user_id, config_key);
CREATE INDEX IF NOT EXISTS idx_collected_data_user_platform ON collected_data(user_id, platform);
CREATE INDEX IF NOT EXISTS idx_generated_content_user_status ON generated_content(user_id, status);

-- 创建触发器函数用于自动更新 updated_at 字段
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- 为需要的表创建触发器
CREATE TRIGGER update_users_updated_at 
    BEFORE UPDATE ON users 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_generated_content_updated_at 
    BEFORE UPDATE ON generated_content 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_user_config_updated_at 
    BEFORE UPDATE ON user_config 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- 插入默认管理员用户（密码: admin123）
INSERT INTO users (username, email, password_hash, full_name, is_admin) 
VALUES (
    'admin', 
    'admin@autograph.ai', 
    '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBdXwtO5S5EM9S', 
    '系统管理员', 
    'true'
) ON CONFLICT (username) DO NOTHING;

-- 插入默认普通用户（密码: user123）
INSERT INTO users (username, email, password_hash, full_name, is_admin) 
VALUES (
    'user', 
    'user@autograph.ai', 
    '$2b$12$92IXUNpkjO0rOQ5byMi.Ye4oKoEa3Ro9llC/.og/at2.uheWG/igi', 
    '普通用户', 
    'false'
) ON CONFLICT (username) DO NOTHING;

-- 显示创建结果
\echo '✅ PostgreSQL 数据库表结构创建完成！'
\echo '📊 已创建的表:'
\echo '   - users (用户表)'
\echo '   - collected_data (数据采集表)'
\echo '   - generated_content (生成内容表)'
\echo '   - publish_records (发布记录表)'
\echo '   - user_config (用户配置表)'
\echo '🔍 已创建索引以优化查询性能'
\echo '⚡ 已创建触发器自动更新时间戳'
\echo '👤 已插入默认用户账号'