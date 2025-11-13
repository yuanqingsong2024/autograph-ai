-- 智能推荐系统
-- 创建时间: 2024-12-15
-- 版本: 1.3.0

-- 用户画像表
CREATE TABLE IF NOT EXISTS user_profiles (
    user_id INTEGER PRIMARY KEY,
    
    -- 偏好设置
    content_type_preferences JSON,  -- 内容类型偏好 {"marketing": 0.8, "tutorial": 0.6}
    platform_preferences JSON,  -- 平台偏好 {"weibo": 0.9, "wechat": 0.7}
    category_preferences JSON,  -- 分类偏好
    
    -- 创作规律
    creation_time_pattern JSON,  -- 创作时间规律 {"morning": 0.3, "afternoon": 0.5, "evening": 0.2}
    avg_creation_interval INTEGER DEFAULT 0,  -- 平均创作间隔（小时）
    
    -- 统计数据
    total_contents INTEGER DEFAULT 0,  -- 总创作数
    total_published INTEGER DEFAULT 0,  -- 总发布数
    avg_content_quality DECIMAL(5,2) DEFAULT 0.0,  -- 平均内容质量
    active_days INTEGER DEFAULT 0,  -- 活跃天数
    
    -- 时间戳
    last_active_at DATETIME,
    profile_updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    -- 外键约束
    FOREIGN KEY (user_id) REFERENCES users(id)
);

-- 热点话题表
CREATE TABLE IF NOT EXISTS trending_topics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- 基本信息
    title VARCHAR(500) NOT NULL,
    description TEXT,
    category VARCHAR(100),  -- 分类：科技、娱乐、社会、财经等
    
    -- 来源信息
    source VARCHAR(50) NOT NULL,  -- weibo, baidu, custom, rss
    source_url VARCHAR(1000),  -- 来源链接
    source_id VARCHAR(200),  -- 来源平台的ID
    
    -- 热度数据
    heat_index INTEGER DEFAULT 0,  -- 热度指数 (0-100)
    rank_position INTEGER,  -- 排名位置
    trend VARCHAR(20) DEFAULT 'stable',  -- up, down, stable, new
    
    -- 扩展信息
    keywords JSON,  -- 关键词列表
    related_topics JSON,  -- 相关话题
    tags JSON,  -- 标签
    
    -- 时效性
    trending_at DATETIME,  -- 开始热门的时间
    expires_at DATETIME,  -- 过期时间
    
    -- 状态
    status VARCHAR(20) DEFAULT 'active',  -- active, expired, hidden
    is_featured BOOLEAN DEFAULT FALSE,  -- 是否推荐
    
    -- 时间戳
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    -- 索引
    UNIQUE(source, source_id)
);

-- 推荐记录表
CREATE TABLE IF NOT EXISTS recommendation_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- 关联信息
    user_id INTEGER NOT NULL,
    topic_id INTEGER,
    topic_title VARCHAR(500),  -- 冗余存储，防止话题被删除
    
    -- 推荐信息
    recommendation_type VARCHAR(50),  -- trending, personalized, collaborative
    score DECIMAL(5,2),  -- 推荐分数
    position INTEGER,  -- 推荐位置
    
    -- 推荐理由
    reason JSON,  -- {"type": "trending", "heat": 95, "match": 0.8}
    
    -- 用户行为
    is_viewed BOOLEAN DEFAULT FALSE,  -- 是否查看
    is_clicked BOOLEAN DEFAULT FALSE,  -- 是否点击
    is_used BOOLEAN DEFAULT FALSE,  -- 是否使用
    is_dismissed BOOLEAN DEFAULT FALSE,  -- 是否忽略
    
    -- 反馈
    feedback VARCHAR(20),  -- like, dislike, neutral
    feedback_comment TEXT,
    
    -- 时间戳
    recommended_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    clicked_at DATETIME,
    used_at DATETIME,
    feedback_at DATETIME,
    
    -- 外键约束
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (topic_id) REFERENCES trending_topics(id) ON DELETE SET NULL
);

-- 内容统计表
CREATE TABLE IF NOT EXISTS content_statistics (
    content_id INTEGER PRIMARY KEY,
    
    -- 基础数据
    views INTEGER DEFAULT 0,  -- 浏览量
    likes INTEGER DEFAULT 0,  -- 点赞数
    shares INTEGER DEFAULT 0,  -- 分享数
    comments INTEGER DEFAULT 0,  -- 评论数
    favorites INTEGER DEFAULT 0,  -- 收藏数
    
    -- 计算指标
    engagement_rate DECIMAL(5,2) DEFAULT 0.0,  -- 互动率
    quality_score DECIMAL(5,2) DEFAULT 0.0,  -- 质量分数
    virality_score DECIMAL(5,2) DEFAULT 0.0,  -- 传播力分数
    
    -- 时间数据
    first_view_at DATETIME,
    peak_time DATETIME,  -- 峰值时间
    
    -- 时间戳
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    -- 外键约束
    FOREIGN KEY (content_id) REFERENCES generated_contents(id) ON DELETE CASCADE
);

-- 话题使用记录表
CREATE TABLE IF NOT EXISTS topic_usage_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    user_id INTEGER NOT NULL,
    topic_id INTEGER NOT NULL,
    content_id INTEGER,  -- 生成的内容ID
    
    -- 使用信息
    usage_type VARCHAR(50),  -- direct, template, ai_generation
    success BOOLEAN DEFAULT TRUE,
    
    -- 时间戳
    used_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    -- 外键约束
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (topic_id) REFERENCES trending_topics(id) ON DELETE CASCADE,
    FOREIGN KEY (content_id) REFERENCES generated_contents(id) ON DELETE SET NULL
);

-- 创建索引
CREATE INDEX IF NOT EXISTS idx_user_profiles_user ON user_profiles(user_id);
CREATE INDEX IF NOT EXISTS idx_trending_topics_source ON trending_topics(source);
CREATE INDEX IF NOT EXISTS idx_trending_topics_category ON trending_topics(category);
CREATE INDEX IF NOT EXISTS idx_trending_topics_heat ON trending_topics(heat_index);
CREATE INDEX IF NOT EXISTS idx_trending_topics_status ON trending_topics(status);
CREATE INDEX IF NOT EXISTS idx_trending_topics_trending_at ON trending_topics(trending_at);
CREATE INDEX IF NOT EXISTS idx_recommendation_logs_user ON recommendation_logs(user_id);
CREATE INDEX IF NOT EXISTS idx_recommendation_logs_topic ON recommendation_logs(topic_id);
CREATE INDEX IF NOT EXISTS idx_recommendation_logs_time ON recommendation_logs(recommended_at);
CREATE INDEX IF NOT EXISTS idx_recommendation_logs_clicked ON recommendation_logs(is_clicked);
CREATE INDEX IF NOT EXISTS idx_recommendation_logs_used ON recommendation_logs(is_used);
CREATE INDEX IF NOT EXISTS idx_content_statistics_quality ON content_statistics(quality_score);
CREATE INDEX IF NOT EXISTS idx_topic_usage_user ON topic_usage_logs(user_id);
CREATE INDEX IF NOT EXISTS idx_topic_usage_topic ON topic_usage_logs(topic_id);
CREATE INDEX IF NOT EXISTS idx_topic_usage_time ON topic_usage_logs(used_at);

-- 创建触发器：更新话题使用次数
CREATE TRIGGER IF NOT EXISTS update_topic_heat_on_usage
AFTER INSERT ON topic_usage_logs
FOR EACH ROW
WHEN NEW.success = 1
BEGIN
    UPDATE trending_topics 
    SET heat_index = MIN(100, heat_index + 1),
        updated_at = CURRENT_TIMESTAMP
    WHERE id = NEW.topic_id;
END;

-- 创建触发器：更新用户画像
CREATE TRIGGER IF NOT EXISTS update_user_profile_on_content
AFTER INSERT ON generated_contents
FOR EACH ROW
BEGIN
    INSERT OR REPLACE INTO user_profiles (
        user_id, 
        total_contents, 
        last_active_at,
        profile_updated_at
    )
    VALUES (
        NEW.user_id,
        COALESCE((SELECT total_contents FROM user_profiles WHERE user_id = NEW.user_id), 0) + 1,
        CURRENT_TIMESTAMP,
        CURRENT_TIMESTAMP
    );
END;

-- 创建触发器：更新内容统计的互动率
CREATE TRIGGER IF NOT EXISTS update_engagement_rate
AFTER UPDATE OF views, likes, shares, comments ON content_statistics
FOR EACH ROW
WHEN NEW.views > 0
BEGIN
    UPDATE content_statistics
    SET engagement_rate = CAST((NEW.likes + NEW.shares + NEW.comments) AS REAL) / NEW.views * 100,
        updated_at = CURRENT_TIMESTAMP
    WHERE content_id = NEW.content_id;
END;

-- 插入默认话题分类
INSERT OR IGNORE INTO trending_topics (
    title, description, category, source, heat_index, 
    status, is_featured, trending_at, expires_at
) VALUES
(
    '年终总结写作技巧',
    '年底将至，如何写好年终总结？分享实用技巧和模板',
    '职场',
    'custom',
    85,
    'active',
    1,
    datetime('now'),
    datetime('now', '+30 days')
),
(
    '新年营销活动策划',
    '新年将至，如何策划吸引人的营销活动？',
    '营销',
    'custom',
    90,
    'active',
    1,
    datetime('now'),
    datetime('now', '+30 days')
),
(
    '冬季养生小贴士',
    '冬季如何保持健康？分享养生知识和生活小窍门',
    '健康',
    'custom',
    75,
    'active',
    1,
    datetime('now'),
    datetime('now', '+60 days')
),
(
    '科技行业年度盘点',
    '回顾本年度科技行业的重大事件和技术突破',
    '科技',
    'custom',
    80,
    'active',
    1,
    datetime('now'),
    datetime('now', '+30 days')
),
(
    '社交媒体运营技巧',
    '如何提升社交媒体账号的影响力和互动率？',
    '运营',
    'custom',
    88,
    'active',
    1,
    datetime('now'),
    datetime('now', '+90 days')
);
