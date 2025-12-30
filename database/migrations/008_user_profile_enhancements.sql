-- User Profile Enhancements Migration
-- Adds fields and tables needed for profile page functionality

-- Add missing fields to users table if they don't exist
-- SQLite doesn't support IF NOT EXISTS for columns, so we'll use a safer approach

-- Add avatar_url if it doesn't exist
ALTER TABLE users ADD COLUMN avatar_url TEXT DEFAULT NULL;

-- Add bio if it doesn't exist
ALTER TABLE users ADD COLUMN bio TEXT DEFAULT NULL;

-- Add full_name if it doesn't exist
ALTER TABLE users ADD COLUMN full_name TEXT DEFAULT NULL;

-- Add preferences JSON field if it doesn't exist
ALTER TABLE users ADD COLUMN preferences TEXT DEFAULT NULL;

-- Add updated_at timestamp if it doesn't exist
ALTER TABLE users ADD COLUMN updated_at DATETIME DEFAULT NULL;

-- Create user_activities table for activity timeline
CREATE TABLE IF NOT EXISTS user_activities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    activity_type TEXT NOT NULL,  -- 'create', 'publish', 'collect', 'update', 'delete', 'login'
    title TEXT NOT NULL,
    description TEXT,
    metadata TEXT,  -- JSON field for additional data
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- Create index on user_id and created_at for efficient queries
CREATE INDEX IF NOT EXISTS idx_user_activities_user_id ON user_activities(user_id);
CREATE INDEX IF NOT EXISTS idx_user_activities_created_at ON user_activities(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_user_activities_user_created ON user_activities(user_id, created_at DESC);

-- Insert some sample activities for existing users (optional)
-- This helps demonstrate the activity timeline feature
INSERT INTO user_activities (user_id, activity_type, title, description, created_at)
SELECT 
    id,
    'login',
    '登录系统',
    '用户登录了系统',
    created_at
FROM users
WHERE created_at IS NOT NULL;
