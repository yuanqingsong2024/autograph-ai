#!/usr/bin/env python3
"""
更新远程PostgreSQL数据库结构
添加缺失的外键约束、索引和触发器
"""

import os
import psycopg2
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

def update_database_schema():
    """更新数据库结构"""
    print("🔧 更新远程数据库结构...")
    
    try:
        # 连接数据库
        conn = psycopg2.connect(
            host=os.getenv('POSTGRES_HOST'),
            port=os.getenv('POSTGRES_PORT'),
            database=os.getenv('POSTGRES_DB'),
            user=os.getenv('POSTGRES_USER'),
            password=os.getenv('POSTGRES_PASSWORD')
        )
        
        cursor = conn.cursor()
        
        # 1. 添加外键约束
        print("📎 添加外键约束...")
        
        foreign_key_queries = [
            # collected_data 表的外键
            """
            ALTER TABLE collected_data 
            ADD CONSTRAINT fk_collected_data_user_id 
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE;
            """,
            
            # generated_content 表的外键
            """
            ALTER TABLE generated_content 
            ADD CONSTRAINT fk_generated_content_user_id 
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE;
            """,
            
            # publish_records 表的外键
            """
            ALTER TABLE publish_records 
            ADD CONSTRAINT fk_publish_records_user_id 
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE;
            """,
            """
            ALTER TABLE publish_records 
            ADD CONSTRAINT fk_publish_records_content_id 
            FOREIGN KEY (content_id) REFERENCES generated_content(id) ON DELETE CASCADE;
            """,
            
            # user_config 表的外键
            """
            ALTER TABLE user_config 
            ADD CONSTRAINT fk_user_config_user_id 
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE;
            """
        ]
        
        for query in foreign_key_queries:
            try:
                cursor.execute(query)
                print(f"   ✅ 外键约束添加成功")
            except psycopg2.Error as e:
                if "already exists" in str(e):
                    print(f"   ⚠️  外键约束已存在，跳过")
                else:
                    print(f"   ❌ 外键约束添加失败: {e}")
        
        # 2. 添加索引
        print("\n🔍 添加性能索引...")
        
        index_queries = [
            # 用户相关索引
            "CREATE INDEX IF NOT EXISTS idx_collected_data_user_id ON collected_data(user_id);",
            "CREATE INDEX IF NOT EXISTS idx_collected_data_created_at ON collected_data(created_at);",
            "CREATE INDEX IF NOT EXISTS idx_collected_data_platform ON collected_data(platform);",
            
            "CREATE INDEX IF NOT EXISTS idx_generated_content_user_id ON generated_content(user_id);",
            "CREATE INDEX IF NOT EXISTS idx_generated_content_created_at ON generated_content(created_at);",
            "CREATE INDEX IF NOT EXISTS idx_generated_content_status ON generated_content(status);",
            "CREATE INDEX IF NOT EXISTS idx_generated_content_platform ON generated_content(platform);",
            
            "CREATE INDEX IF NOT EXISTS idx_publish_records_user_id ON publish_records(user_id);",
            "CREATE INDEX IF NOT EXISTS idx_publish_records_content_id ON publish_records(content_id);",
            "CREATE INDEX IF NOT EXISTS idx_publish_records_platform ON publish_records(platform);",
            "CREATE INDEX IF NOT EXISTS idx_publish_records_status ON publish_records(status);",
            
            "CREATE INDEX IF NOT EXISTS idx_user_config_user_id ON user_config(user_id);",
            "CREATE INDEX IF NOT EXISTS idx_user_config_key ON user_config(config_key);",
            
            "CREATE INDEX IF NOT EXISTS idx_users_created_at ON users(created_at);",
            "CREATE INDEX IF NOT EXISTS idx_users_is_active ON users(is_active);",
        ]
        
        for query in index_queries:
            try:
                cursor.execute(query)
                print(f"   ✅ 索引创建成功")
            except psycopg2.Error as e:
                print(f"   ❌ 索引创建失败: {e}")
        
        # 3. 创建更新时间戳触发器函数
        print("\n⏰ 创建时间戳触发器...")
        
        trigger_function = """
        CREATE OR REPLACE FUNCTION update_updated_at_column()
        RETURNS TRIGGER AS $$
        BEGIN
            NEW.updated_at = CURRENT_TIMESTAMP;
            RETURN NEW;
        END;
        $$ language 'plpgsql';
        """
        
        cursor.execute(trigger_function)
        print("   ✅ 触发器函数创建成功")
        
        # 4. 为需要的表添加触发器
        trigger_queries = [
            """
            DROP TRIGGER IF EXISTS update_users_updated_at ON users;
            CREATE TRIGGER update_users_updated_at
                BEFORE UPDATE ON users
                FOR EACH ROW
                EXECUTE FUNCTION update_updated_at_column();
            """,
            """
            DROP TRIGGER IF EXISTS update_generated_content_updated_at ON generated_content;
            CREATE TRIGGER update_generated_content_updated_at
                BEFORE UPDATE ON generated_content
                FOR EACH ROW
                EXECUTE FUNCTION update_updated_at_column();
            """,
            """
            DROP TRIGGER IF EXISTS update_user_config_updated_at ON user_config;
            CREATE TRIGGER update_user_config_updated_at
                BEFORE UPDATE ON user_config
                FOR EACH ROW
                EXECUTE FUNCTION update_updated_at_column();
            """
        ]
        
        for query in trigger_queries:
            try:
                cursor.execute(query)
                print(f"   ✅ 触发器创建成功")
            except psycopg2.Error as e:
                print(f"   ❌ 触发器创建失败: {e}")
        
        # 5. 设置默认值
        print("\n🔧 设置默认值...")
        
        default_queries = [
            "ALTER TABLE users ALTER COLUMN is_active SET DEFAULT 'true';",
            "ALTER TABLE users ALTER COLUMN is_admin SET DEFAULT 'false';",
            "ALTER TABLE users ALTER COLUMN created_at SET DEFAULT CURRENT_TIMESTAMP;",
            "ALTER TABLE users ALTER COLUMN updated_at SET DEFAULT CURRENT_TIMESTAMP;",
            
            "ALTER TABLE collected_data ALTER COLUMN engagement SET DEFAULT 0;",
            "ALTER TABLE collected_data ALTER COLUMN collected_at SET DEFAULT CURRENT_TIMESTAMP;",
            "ALTER TABLE collected_data ALTER COLUMN created_at SET DEFAULT CURRENT_TIMESTAMP;",
            
            "ALTER TABLE generated_content ALTER COLUMN status SET DEFAULT 'draft';",
            "ALTER TABLE generated_content ALTER COLUMN word_count SET DEFAULT 0;",
            "ALTER TABLE generated_content ALTER COLUMN created_at SET DEFAULT CURRENT_TIMESTAMP;",
            "ALTER TABLE generated_content ALTER COLUMN updated_at SET DEFAULT CURRENT_TIMESTAMP;",
            
            "ALTER TABLE publish_records ALTER COLUMN status SET DEFAULT 'pending';",
            "ALTER TABLE publish_records ALTER COLUMN created_at SET DEFAULT CURRENT_TIMESTAMP;",
            
            "ALTER TABLE user_config ALTER COLUMN created_at SET DEFAULT CURRENT_TIMESTAMP;",
            "ALTER TABLE user_config ALTER COLUMN updated_at SET DEFAULT CURRENT_TIMESTAMP;",
        ]
        
        for query in default_queries:
            try:
                cursor.execute(query)
                print(f"   ✅ 默认值设置成功")
            except psycopg2.Error as e:
                print(f"   ⚠️  默认值设置跳过: {e}")
        
        # 6. 插入默认管理员用户（如果不存在）
        print("\n👤 创建默认管理员用户...")
        
        cursor.execute("SELECT COUNT(*) FROM users WHERE username = 'admin';")
        admin_exists = cursor.fetchone()[0] > 0
        
        if not admin_exists:
            cursor.execute("""
                INSERT INTO users (username, email, password_hash, full_name, is_active, is_admin, created_at, updated_at)
                VALUES ('admin', 'admin@autograph.ai', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj3bp.Gm.F5W', 
                        'System Administrator', 'true', 'true', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP);
            """)
            print("   ✅ 默认管理员用户创建成功 (用户名: admin, 密码: admin123)")
        else:
            print("   ⚠️  管理员用户已存在，跳过创建")
        
        # 提交所有更改
        conn.commit()
        cursor.close()
        conn.close()
        
        print("\n🎉 数据库结构更新完成!")
        return True
        
    except Exception as e:
        print(f"❌ 更新失败: {e}")
        return False

def main():
    """主函数"""
    print("🚀 开始更新远程数据库结构...\n")
    
    success = update_database_schema()
    
    if success:
        print("\n✅ 数据库结构更新成功!")
        print("📋 建议运行 check_remote_schema.py 验证更新结果")
    else:
        print("\n❌ 数据库结构更新失败!")
    
    return success

if __name__ == "__main__":
    main()