-- 内容版本控制系统
-- 创建时间: 2024-12-15
-- 版本: 1.1.0

-- 内容版本表
CREATE TABLE IF NOT EXISTS content_versions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    content_id INTEGER NOT NULL,
    version INTEGER NOT NULL,
    
    -- 版本内容
    title VARCHAR(500) NOT NULL,
    content TEXT NOT NULL,
    summary TEXT,
    
    -- 内容属性快照
    content_type VARCHAR(50),
    target_platform VARCHAR(50),
    writing_style VARCHAR(50),
    word_count INTEGER DEFAULT 0,
    
    -- 变更信息
    change_summary TEXT,
    change_type VARCHAR(50),  -- created, edited, auto_saved, restored
    changed_fields JSON,  -- 记录哪些字段被修改
    
    -- 版本元数据
    is_current BOOLEAN DEFAULT FALSE,
    is_published BOOLEAN DEFAULT FALSE,
    parent_version_id INTEGER,  -- 父版本ID，用于追踪版本树
    
    -- 创建信息
    created_by INTEGER DEFAULT 1,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    -- 外键约束
    FOREIGN KEY (content_id) REFERENCES generated_contents(id) ON DELETE CASCADE,
    FOREIGN KEY (parent_version_id) REFERENCES content_versions(id),
    FOREIGN KEY (created_by) REFERENCES users(id),
    
    -- 唯一约束：同一内容的版本号唯一
    UNIQUE(content_id, version)
);

-- 版本对比记录表（可选，用于缓存对比结果）
CREATE TABLE IF NOT EXISTS version_comparisons (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    content_id INTEGER NOT NULL,
    version_from INTEGER NOT NULL,
    version_to INTEGER NOT NULL,
    
    -- 对比结果
    diff_data JSON,  -- 存储详细的差异数据
    diff_summary TEXT,  -- 差异摘要
    
    -- 统计信息
    additions_count INTEGER DEFAULT 0,
    deletions_count INTEGER DEFAULT 0,
    modifications_count INTEGER DEFAULT 0,
    
    -- 创建时间
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    -- 外键约束
    FOREIGN KEY (content_id) REFERENCES generated_contents(id) ON DELETE CASCADE,
    
    -- 唯一约束：同一对比只存储一次
    UNIQUE(content_id, version_from, version_to)
);

-- 创建索引
CREATE INDEX IF NOT EXISTS idx_content_versions_content ON content_versions(content_id);
CREATE INDEX IF NOT EXISTS idx_content_versions_version ON content_versions(content_id, version);
CREATE INDEX IF NOT EXISTS idx_content_versions_current ON content_versions(content_id, is_current);
CREATE INDEX IF NOT EXISTS idx_content_versions_created ON content_versions(created_at);
CREATE INDEX IF NOT EXISTS idx_content_versions_creator ON content_versions(created_by);
CREATE INDEX IF NOT EXISTS idx_version_comparisons_content ON version_comparisons(content_id);

-- 创建触发器：自动更新 generated_contents 的 version 字段
CREATE TRIGGER IF NOT EXISTS update_content_version_after_insert
AFTER INSERT ON content_versions
FOR EACH ROW
BEGIN
    UPDATE generated_contents 
    SET version = NEW.version,
        updated_at = CURRENT_TIMESTAMP
    WHERE id = NEW.content_id;
END;

-- 创建触发器：确保只有一个当前版本
CREATE TRIGGER IF NOT EXISTS ensure_single_current_version
AFTER UPDATE OF is_current ON content_versions
FOR EACH ROW
WHEN NEW.is_current = 1
BEGIN
    UPDATE content_versions 
    SET is_current = 0 
    WHERE content_id = NEW.content_id 
    AND id != NEW.id 
    AND is_current = 1;
END;

-- 创建触发器：删除内容时清理版本数据
CREATE TRIGGER IF NOT EXISTS cleanup_versions_on_content_delete
AFTER UPDATE OF is_deleted ON generated_contents
FOR EACH ROW
WHEN NEW.is_deleted = 1
BEGIN
    -- 标记所有版本为已删除（通过删除或软删除）
    DELETE FROM content_versions WHERE content_id = NEW.id;
    DELETE FROM version_comparisons WHERE content_id = NEW.id;
END;
