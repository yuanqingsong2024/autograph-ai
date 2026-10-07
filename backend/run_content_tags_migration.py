#!/usr/bin/env python
"""创建内容标签表迁移脚本"""
from sqlalchemy import create_engine, text

db_path = 'autograph.db'
engine = create_engine(f'sqlite:///{db_path}')

sql = """
CREATE TABLE IF NOT EXISTS content_tags (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    name VARCHAR(100) NOT NULL,
    color VARCHAR(20),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(user_id, name)
);
CREATE INDEX IF NOT EXISTS idx_content_tags_user_id ON content_tags(user_id);
CREATE UNIQUE INDEX IF NOT EXISTS idx_content_tags_user_name ON content_tags(user_id, name);

CREATE TABLE IF NOT EXISTS content_tag_relations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    content_id INTEGER NOT NULL,
    tag_id INTEGER NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(content_id, tag_id),
    FOREIGN KEY (tag_id) REFERENCES content_tags(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_content_tag_relations_content_id ON content_tag_relations(content_id);
CREATE INDEX IF NOT EXISTS idx_content_tag_relations_tag_id ON content_tag_relations(tag_id);
"""

with engine.connect() as conn:
    for s in sql.strip().split(';'):
        if s.strip():
            conn.execute(text(s))
    conn.commit()

print("内容标签表创建成功")
