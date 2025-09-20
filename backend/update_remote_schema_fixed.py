#!/usr/bin/env python3
"""
更新远程PostgreSQL数据库结构 (修复版本)
添加缺失的外键约束、索引和触发器
"""

import os
import psycopg2
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

def execute_with_rollback(cursor, query, description):
    """执行SQL语句，如果失败则回滚"""
    try:
        cursor.execute(query)
        print(f"   ✅ {description}成功")
        return True
    except psycopg2.Error as e:
        if "already exists" in str(e) or "duplicate key" in str(e):
            print(f"   ⚠️  {description}已存在，跳过")
            return True
        else:
            print(f"   ❌ {description}失败: {e}")
            return False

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
        
        conn.autocommit = True  # 使用自动提交模式
        cursor = conn.cursor()
        
        # 1. 检查并添加缺失的列
        print("🔍 检查表结构...")
        
        # 检查 user_id 列是否存在并且有正确的类型
        tables_to_check = ['collected_data', 'generated_content', 'publish_records', 'user_config']
        
        for table in tables_to_check:
            cursor.execute("""
                SELECT column_name, data_type 
                FROM information_schema.columns 
                WHERE table_name = %s AND column_name = 'user_id';
            """, (table,))
            
            result = cursor.fetchone()
            if not result:
                print(f"   ⚠️  表 {table} 缺少 user_id 列，添加中...")
                cursor.execute(f"ALTER TABLE {table} ADD COLUMN user_id INTEGER;")
                print(f"   ✅ 为表 {table} 添加 user_id 列成功")
        
        # 2. 添加外键约束（一个一个添加，避免事务问题）
        print("\n📎 添加外键约束...")
        
        foreign_keys = [
            ("collected_data", "fk_collected_data_user_id", "user_id", "users(id)"),
            ("generated_content", "fk_generated_content_user_id", "user_id", "users(id)"),
            ("publish_records", "fk_publish_records_user_id", "user_id", "users(id)"),
            ("publish_records", "fk_publish_records_content_id", "content_id", "generated_content(id)"),
            ("user_config", "fk_user_config_user_id", "user_id", "users(id)")
        ]
        
        for table, constraint_name, column, reference in foreign_keys:
            # 先检查约束是否已存在
            cursor.execute("""
                SELECT constraint_name 
                FROM information_schema.table_constraints 
                WHERE table_name = %s AND constraint_name = %s;
            """, (table, constraint_name))
            
            if cursor.fetchone():
                print(f"   ⚠️  外键约束 {constraint_name} 已存在，跳过")
                continue
            
            query = f"""
                ALTER TABLE {table} 
                ADD CONSTRAINT {constraint_name} 
                FOREIGN KEY ({column}) REFERENCES {reference} ON DELETE CASCADE;
            """
            execute_with_rollback(cursor, query, f"外键约束 {constraint_name}")
        
        # 3. 添加索引（一个一个添加）
        print("\n🔍 添加性能索引...")
        
        indexes = [
            ("idx_collected_data_user_id", "collected_data", "user_id"),
            ("idx_collected_data_created_at", "collected_data", "created_at"),
            ("idx_collected_data_platform", "collected_data", "platform"),
            ("idx_generated_content_user_id", "generated_content", "user_id"),
            ("idx_generated_content_created_at", "generated_content", "created_at"),
            ("idx_generated_content_status", "generated_content", "status"),
            ("idx_generated_content_platform", "generated_content", "platform"),
            ("idx_publish_records_user_id", "publish_records", "user_id"),
            ("idx_publish_records_content_id", "publish_records", "content_id"),
            ("idx_publish_records_platform", "publish_records", "platform"),
            ("idx_publish_records_status", "publish_records", "status"),
            ("idx_user_config_user_id", "user_config", "user_id"),
            ("idx_users_created_at", "users", "created_at"),
            ("idx_users_is_active", "users", "is_active")
        ]
        
        for index_name, table, column in indexes:
            query = f"CREATE INDEX IF NOT EXISTS {index_name} ON {table}({column});"
            execute_with_rollback(cursor, query, f"索引 {index_name}")
        
        # 4. 创建更新时间戳触发器函数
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
        
        execute_with_rollback(cursor, trigger_function, "触发器函数")
        
        # 5. 为需要的表添加触发器
        triggers = [
            ("users", "update_users_updated_at"),
            ("generated_content", "update_generated_content_updated_at"),
            ("user_config", "update_user_config_updated_at")
        ]
        
        for table, trigger_name in triggers:
            # 先删除可能存在的触发器
            cursor.execute(f"DROP TRIGGER IF EXISTS {trigger_name} ON {table};")
            
            query = f"""
            CREATE TRIGGER {trigger_name}
                BEFORE UPDATE ON {table}
                FOR EACH ROW
                EXECUTE FUNCTION update_updated_at_column();
            """
            execute_with_rollback(cursor, query, f"触发器 {trigger_name}")
        
        # 6. 插入默认管理员用户（如果不存在）
        print("\n👤 检查默认管理员用户...")
        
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