-- 为PostgreSQL添加内容统计字段的迁移脚本
-- 执行时间: 2024-01-01

-- 为 generated_contents 表添加新的统计字段
ALTER TABLE generated_contents 
ADD COLUMN IF NOT EXISTS char_count INTEGER DEFAULT 0;

ALTER TABLE generated_contents 
ADD COLUMN IF NOT EXISTS sentence_count INTEGER DEFAULT 0;

ALTER TABLE generated_contents 
ADD COLUMN IF NOT EXISTS paragraph_count INTEGER DEFAULT 0;

ALTER TABLE generated_contents 
ADD COLUMN IF NOT EXISTS quality_score REAL DEFAULT 0.0;

ALTER TABLE generated_contents 
ADD COLUMN IF NOT EXISTS quality_details JSONB;

ALTER TABLE generated_contents 
ADD COLUMN IF NOT EXISTS seo_details JSONB;

ALTER TABLE generated_contents 
ADD COLUMN IF NOT EXISTS keywords JSONB;

ALTER TABLE generated_contents 
ADD COLUMN IF NOT EXISTS extracted_keywords JSONB;

-- 更新现有记录的默认值
UPDATE generated_contents 
SET char_count = 0, 
    sentence_count = 0, 
    paragraph_count = 0, 
    quality_score = 0.0, 
    seo_score = COALESCE(seo_score, 0.0),
    quality_details = '{}',
    seo_details = '{}',
    keywords = '[]',
    extracted_keywords = '[]'
WHERE char_count IS NULL 
   OR sentence_count IS NULL 
   OR paragraph_count IS NULL 
   OR quality_score IS NULL;

-- 添加索引以提高查询性能
CREATE INDEX IF NOT EXISTS idx_generated_quality_score ON generated_contents(quality_score);
CREATE INDEX IF NOT EXISTS idx_generated_seo_score ON generated_contents(seo_score);
CREATE INDEX IF NOT EXISTS idx_generated_word_count ON generated_contents(word_count);
CREATE INDEX IF NOT EXISTS idx_generated_char_count ON generated_contents(char_count);

-- 创建视图用于统计查询
CREATE OR REPLACE VIEW content_stats_summary AS
SELECT 
    COUNT(*) as total_contents,
    AVG(word_count) as avg_word_count,
    AVG(quality_score) as avg_quality_score,
    AVG(seo_score) as avg_seo_score,
    MAX(word_count) as max_word_count,
    MIN(word_count) as min_word_count,
    COUNT(CASE WHEN quality_score >= 80 THEN 1 END) as high_quality_count,
    COUNT(CASE WHEN seo_score >= 80 THEN 1 END) as high_seo_count
FROM generated_contents 
WHERE is_deleted = FALSE;

-- 添加注释
COMMENT ON COLUMN generated_contents.char_count IS '字符数统计';
COMMENT ON COLUMN generated_contents.sentence_count IS '句子数统计';
COMMENT ON COLUMN generated_contents.paragraph_count IS '段落数统计';
COMMENT ON COLUMN generated_contents.quality_score IS '质量评分';
COMMENT ON COLUMN generated_contents.quality_details IS '质量评分详情';
COMMENT ON COLUMN generated_contents.seo_details IS 'SEO评分详情';
COMMENT ON COLUMN generated_contents.keywords IS '关键词列表';
COMMENT ON COLUMN generated_contents.extracted_keywords IS '自动提取的关键词';

COMMIT;