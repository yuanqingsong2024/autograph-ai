#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
运行用户配置表迁移脚本

创建user_configs和user_settings表，解决平台配置数据存储问题
"""

import asyncio
import asyncpg
import os
import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

# 数据库连接配置
DATABASE_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "database": "autograph_ai",
    "user": "postgres",
    "password": "postgres"
}

async def run_migration():
    """运行用户配置表迁移"""
    print("🚀 开始运行用户配置表迁移...")
    
    try:
        # 连接数据库
        print("📡 连接数据库...")
        conn = await asyncpg.connect(**DATABASE_CONFIG)
        
        # 读取迁移SQL文件
        migration_file = project_root / "database" / "migrations" / "003_create_user_configs_table.sql"
        
        if not migration_file.exists():
            print(f"❌ 迁移文件不存在: {migration_file}")
            return False
        
        print(f"📄 读取迁移文件: {migration_file}")
        with open(migration_file, 'r', encoding='utf-8') as f:
            migration_sql = f.read()
        
        # 执行迁移
        print("⚡ 执行迁移SQL...")
        await conn.execute(migration_sql)
        
        print("✅ 用户配置表迁移完成！")
        
        # 验证表是否创建成功
        print("🔍 验证表创建...")
        
        # 检查user_configs表
        result = await conn.fetchval("""
            SELECT COUNT(*) FROM information_schema.tables 
            WHERE table_name = 'user_configs'
        """)
        
        if result > 0:
            print("✅ user_configs表创建成功")
            
            # 检查示例数据
            count = await conn.fetchval("SELECT COUNT(*) FROM user_configs")
            print(f"📊 user_configs表中有 {count} 条记录")
            
            # 显示平台配置
            platform_configs = await conn.fetch("""
                SELECT config_key, config_value 
                FROM user_configs 
                WHERE category = 'platform' AND user_id = 1
                ORDER BY config_key
            """)
            
            print("🌐 平台配置:")
            for config in platform_configs:
                import json
                try:
                    config_data = json.loads(config['config_value'])
                    status = config_data.get('status', '未知')
                    enabled = config_data.get('enabled', False)
                    platform_name = config['config_key'].replace('platform.', '')
                    print(f"  - {platform_name}: {status} (启用: {enabled})")
                except:
                    print(f"  - {config['config_key']}: 配置格式错误")
        else:
            print("❌ user_configs表创建失败")
            return False
        
        # 检查user_settings表
        result = await conn.fetchval("""
            SELECT COUNT(*) FROM information_schema.tables 
            WHERE table_name = 'user_settings'
        """)
        
        if result > 0:
            print("✅ user_settings表创建成功")
        else:
            print("❌ user_settings表创建失败")
            return False
        
        # 检查索引
        print("🔍 检查索引...")
        indexes = await conn.fetch("""
            SELECT indexname FROM pg_indexes 
            WHERE tablename IN ('user_configs', 'user_settings')
            ORDER BY indexname
        """)
        
        print(f"📋 创建的索引数量: {len(indexes)}")
        for index in indexes:
            print(f"  - {index['indexname']}")
        
        await conn.close()
        print("🎉 迁移验证完成！")
        return True
        
    except Exception as e:
        print(f"❌ 迁移失败: {e}")
        return False

async def test_platform_config_api():
    """测试平台配置API是否能正常工作"""
    print("\n🧪 测试平台配置功能...")
    
    try:
        conn = await asyncpg.connect(**DATABASE_CONFIG)
        
        # 模拟平台配置服务的查询
        query = """
            SELECT config_key, config_value, updated_at 
            FROM user_configs 
            WHERE user_id = $1 AND config_key LIKE 'platform.%'
            ORDER BY config_key
        """
        
        configs = await conn.fetch(query, 1)
        print(f"📊 找到 {len(configs)} 个平台配置")
        
        # 解析配置数据
        platform_configs = {}
        
        for config_key, config_value, updated_at in configs:
            platform_key = config_key.replace('platform.', '')
            
            try:
                import json
                config_data = json.loads(config_value) if config_value else {}
                
                platform_configs[platform_key] = {
                    "enabled": config_data.get("enabled", False),
                    "configured": config_data.get("configured", False),
                    "config": config_data.get("config", {}),
                    "last_updated": updated_at.isoformat() if updated_at else None,
                    "status": config_data.get("status", "未配置")
                }
                
                print(f"  ✅ {platform_key}: {config_data.get('status', '未配置')}")
                
            except json.JSONDecodeError:
                print(f"  ❌ {platform_key}: 配置格式错误")
        
        # 生成配置摘要
        total = len(platform_configs)
        enabled = sum(1 for config in platform_configs.values() if config["enabled"])
        configured = sum(1 for config in platform_configs.values() if config["configured"])
        
        summary = {
            "total_platforms": total,
            "enabled_platforms": enabled,
            "configured_platforms": configured,
            "unconfigured_platforms": total - configured,
            "enabled_percentage": round((enabled / total) * 100, 1) if total > 0 else 0
        }
        
        print(f"📈 配置摘要:")
        print(f"  - 总平台数: {summary['total_platforms']}")
        print(f"  - 已启用: {summary['enabled_platforms']}")
        print(f"  - 已配置: {summary['configured_platforms']}")
        print(f"  - 启用率: {summary['enabled_percentage']}%")
        
        await conn.close()
        print("✅ 平台配置功能测试通过！")
        return True
        
    except Exception as e:
        print(f"❌ 平台配置功能测试失败: {e}")
        return False

def main():
    """主函数"""
    print("=" * 60)
    print("🔧 用户配置表迁移工具")
    print("=" * 60)
    
    # 运行迁移
    migration_success = asyncio.run(run_migration())
    
    if migration_success:
        # 测试功能
        test_success = asyncio.run(test_platform_config_api())
        
        if test_success:
            print("\n🎉 迁移和测试全部完成！")
            print("\n📝 后续步骤:")
            print("1. 重启后端服务")
            print("2. 在Streamlit应用中测试发布内容页面")
            print("3. 检查平台配置是否正常显示")
        else:
            print("\n⚠️ 迁移完成但功能测试失败，请检查配置")
    else:
        print("\n❌ 迁移失败，请检查数据库连接和权限")

if __name__ == "__main__":
    main()