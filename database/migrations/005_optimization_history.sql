-- 优化历史记录表
CREATE TABLE IF NOT EXISTS optimization_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    content_id INTEGER,
    original_content TEXT NOT NULL,
    optimized_content TEXT NOT NULL,
    optimization_type VARCHAR(50) NOT NULL,  -- seo, readability, comprehensive
    
    -- 优化前分析结果
    before_score INTEGER DEFAULT 0,
    before_seo_score INTEGER DEFAULT 0,
    before_readability_score INTEGER DEFAULT 0,
    
    -- 优化后分析结果
    after_score INTEGER DEFAULT 0,
    after_seo_score INTEGER DEFAULT 0,
    after_readability_score INTEGER DEFAULT 0,
    
    -- 改进指标
    improvement_score INTEGER DEFAULT 0,
    
    -- AI 使用信息
    model_used VARCHAR(100),
    tokens_used INTEGER DEFAULT 0,
    cost FLOAT DEFAULT 0.0,
    
    -- 时间戳
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    -- 索引
    FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE INDEX IF NOT EXISTS idx_optimization_history_user ON optimization_history(user_id);
CREATE INDEX IF NOT EXISTS idx_optimization_history_created ON optimization_history(created_at);
CREATE INDEX IF NOT EXISTS idx_optimization_history_type ON optimization_history(optimization_type);
