-- 创建系统设置相关表的SQL脚本

-- 1. 系统设置表 (system_settings)
CREATE TABLE IF NOT EXISTS system_settings (
    id SERIAL PRIMARY KEY,
    setting_key VARCHAR(100) NOT NULL UNIQUE,
    setting_value TEXT,
    setting_type VARCHAR(50) DEFAULT 'string',
    description TEXT,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. 平台设置表 (platform_settings)
CREATE TABLE IF NOT EXISTS platform_settings (
    id SERIAL PRIMARY KEY,
    platform_name VARCHAR(50) NOT NULL,
    setting_key VARCHAR(100) NOT NULL,
    setting_value TEXT,
    is_encrypted BOOLEAN DEFAULT false,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(platform_name, setting_key)
);

-- 3. 安全设置表 (security_settings)
CREATE TABLE IF NOT EXISTS security_settings (
    id SERIAL PRIMARY KEY,
    setting_key VARCHAR(100) NOT NULL UNIQUE,
    setting_value TEXT,
    setting_type VARCHAR(50) DEFAULT 'string',
    is_sensitive BOOLEAN DEFAULT false,
    description TEXT,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 4. 备份记录表 (backup_records)
CREATE TABLE IF NOT EXISTS backup_records (
    id SERIAL PRIMARY KEY,
    backup_type VARCHAR(50) NOT NULL,
    backup_path TEXT,
    file_size BIGINT,
    status VARCHAR(20) DEFAULT 'pending',
    error_message TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP
);

-- 5. 数据库配置表 (database_settings)
CREATE TABLE IF NOT EXISTS database_settings (
    id SERIAL PRIMARY KEY,
    setting_key VARCHAR(100) NOT NULL UNIQUE,
    setting_value TEXT,
    setting_type VARCHAR(50) DEFAULT 'string',
    description TEXT,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 插入默认系统设置
INSERT INTO system_settings (setting_key, setting_value, setting_type, description) VALUES
('app_name', 'Autograph.ai', 'string', '应用程序名称'),
('app_version', '1.0.0', 'string', '应用程序版本'),
('log_level', 'INFO', 'string', '日志级别'),
('max_log_files', '10', 'integer', '最大日志文件数'),
('auto_backup', 'true', 'boolean', '自动备份开关'),
('backup_interval', '24', 'integer', '备份间隔(小时)'),
('data_retention_days', '90', 'integer', '数据保留天数'),
('enable_analytics', 'true', 'boolean', '启用分析'),
('enable_notifications', 'true', 'boolean', '启用通知'),
('auto_update', 'false', 'boolean', '自动更新')
ON CONFLICT (setting_key) DO NOTHING;

-- 插入默认安全设置
INSERT INTO security_settings (setting_key, setting_value, setting_type, description, is_sensitive) VALUES
('session_timeout', '3600', 'integer', '会话超时时间(秒)', false),
('password_min_length', '8', 'integer', '密码最小长度', false),
('password_require_uppercase', 'true', 'boolean', '密码需要大写字母', false),
('password_require_lowercase', 'true', 'boolean', '密码需要小写字母', false),
('password_require_numbers', 'true', 'boolean', '密码需要数字', false),
('password_require_symbols', 'false', 'boolean', '密码需要特殊字符', false),
('max_login_attempts', '5', 'integer', '最大登录尝试次数', false),
('lockout_duration', '900', 'integer', '锁定持续时间(秒)', false),
('api_rate_limit', '1000', 'integer', 'API速率限制(每小时)', false),
('enable_api_logging', 'true', 'boolean', '启用API日志', false),
('cors_origins', '*', 'string', 'CORS允许的源', false),
('encryption_algorithm', 'AES-256', 'string', '加密算法', true)
ON CONFLICT (setting_key) DO NOTHING;

-- 插入默认数据库设置
INSERT INTO database_settings (setting_key, setting_value, setting_type, description) VALUES
('db_type', 'postgresql', 'string', '数据库类型'),
('db_host', 'localhost', 'string', '数据库主机'),
('db_port', '5432', 'integer', '数据库端口'),
('db_name', 'autograph', 'string', '数据库名称'),
('connection_pool_size', '10', 'integer', '连接池大小'),
('connection_timeout', '30', 'integer', '连接超时时间(秒)'),
('query_timeout', '60', 'integer', '查询超时时间(秒)')
ON CONFLICT (setting_key) DO NOTHING;

-- 创建更新时间触发器函数
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- 为各表创建更新时间触发器
CREATE TRIGGER update_system_settings_updated_at BEFORE UPDATE ON system_settings FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_platform_settings_updated_at BEFORE UPDATE ON platform_settings FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_security_settings_updated_at BEFORE UPDATE ON security_settings FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_database_settings_updated_at BEFORE UPDATE ON database_settings FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();