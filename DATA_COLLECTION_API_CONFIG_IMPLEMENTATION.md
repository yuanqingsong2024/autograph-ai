# 数据采集API配置实现文档

## 概述

已成功实现数据采集API配置的数据库持久化功能，配置按用户隔离存储，支持加密保存API密钥。

## 实现内容

### 1. 数据库表结构

创建了 `data_collection_api_configs` 表，包含以下字段：

- `id`: 主键
- `user_id`: 用户ID（外键关联users表）
- `service_name`: 服务名称（juhe, jina_reader, dify）
- `api_key`: API密钥（加密存储）
- `api_secret`: API密钥（可选，加密存储）
- `agent_id`: 智能体ID（Dify专用）
- `base_url`: API基础URL
- `enabled`: 是否启用
- `rate_limit`: 速率限制
- `monthly_quota`: 月度配额
- `cost_per_call`: 每次调用成本
- `total_calls`: 总调用次数
- `total_cost`: 总成本
- `last_call_at`: 最后调用时间
- `created_at`: 创建时间
- `updated_at`: 更新时间

**唯一约束**: (user_id, service_name) - 每个用户每个服务只能有一条配置

### 2. 数据库迁移文件

- `database/migrations/007_data_collection_api_configs.sql` - SQLite版本
- `database/migrations/007_data_collection_api_configs_postgresql.sql` - PostgreSQL版本
- `backend/migrations/007_create_data_collection_api_configs.py` - Python迁移脚本

### 3. 配置管理器更新

**文件**: `backend/services/config_manager.py`

#### 主要修改：

1. **初始化方法**
   - 添加了 `db_manager` 参数
   - 自动导入数据库管理器

2. **get_api_config 方法**
   - 新增 `user_id` 参数
   - 优先从数据库读取配置
   - 如果数据库中没有，则从环境变量读取（向后兼容）
   - 自动解密API密钥

3. **update_api_config 方法**
   - 新增 `user_id` 参数
   - 保存配置到数据库
   - API密钥自动加密存储
   - 支持插入和更新操作

4. **新增辅助方法**
   - `_save_to_database()`: 保存配置到数据库
   - `_save_to_env()`: 保存配置到环境变量（向后兼容）
   - `_get_service_display_name()`: 获取服务显示名称
   - `_get_default_base_url()`: 获取服务默认URL

### 4. API路由更新

**文件**: `backend/routers/api_config.py`

#### 主要修改：

1. **get_api_config 路由**
   - 获取当前用户ID
   - 传递user_id到配置管理器
   - 返回配置状态和统计信息

2. **save_api_config 路由**
   - 获取当前用户ID
   - 验证用户授权
   - 传递user_id到配置管理器
   - 自动启用服务

3. **list_api_configs 路由**
   - 获取当前用户ID
   - 返回所有服务的配置状态

## 功能特性

### 1. 用户隔离
- 每个用户的API配置独立存储
- 不同用户之间的配置互不影响

### 2. 安全性
- API密钥使用Fernet加密算法加密存储
- 前端只显示掩码后的密钥（前8位+****）
- 支持PBKDF2密钥派生

### 3. 向后兼容
- 如果数据库中没有配置，自动从环境变量读取
- 保留了原有的环境变量配置方式

### 4. 服务支持
- 聚合数据API (juhe)
- Jina Reader (jina_reader/jina)
- Dify AI (dify)

### 5. 统计功能
- 记录总调用次数
- 记录总成本
- 记录最后调用时间

## 使用方法

### 前端使用

前端无需修改，现有的 `APIConfig.vue` 组件已经可以正常工作：

1. 用户在界面上输入API密钥
2. 点击"保存配置"
3. 配置自动保存到数据库
4. 刷新页面后配置仍然存在

### 后端使用

```python
from backend.services.config_manager import ConfigManager

# 创建配置管理器
config_manager = ConfigManager()

# 保存配置
config_data = {
    "api_key": "your_api_key",
    "enabled": True
}
await config_manager.update_api_config("juhe", config_data, user_id=1)

# 读取配置
config = await config_manager.get_api_config("juhe", user_id=1)
print(config["api_key"])  # 自动解密
```

## 测试

运行测试脚本验证功能：

```bash
python backend/test_api_config.py
```

测试内容包括：
- 保存配置到数据库
- 从数据库读取配置
- API密钥加密/解密
- 多服务配置管理

## 数据库迁移

### SQLite

```bash
python backend/migrations/007_create_data_collection_api_configs.py
```

### PostgreSQL

设置环境变量 `DATABASE_TYPE=postgresql`，然后运行相同的迁移脚本。

## 注意事项

1. **用户认证**: 当前使用 `no_auth_middleware` 返回默认用户（ID=1），生产环境需要实现真实的用户认证。

2. **加密密钥**: 加密使用 `ENCRYPTION_MASTER_KEY` 环境变量，生产环境应该使用强随机密钥。

3. **数据迁移**: 如果之前使用环境变量配置，需要手动迁移到数据库。

4. **服务名称**: 支持 "jina" 作为 "jina_reader" 的别名，内部统一使用 "jina_reader"。

## 文件清单

### 新增文件
- `database/migrations/007_data_collection_api_configs.sql`
- `database/migrations/007_data_collection_api_configs_postgresql.sql`
- `backend/migrations/007_create_data_collection_api_configs.py`
- `backend/test_api_config.py`
- `DATA_COLLECTION_API_CONFIG_IMPLEMENTATION.md`

### 修改文件
- `backend/services/config_manager.py`
- `backend/routers/api_config.py`

## 下一步

1. 实现真实的用户认证系统
2. 添加API调用统计功能
3. 实现成本追踪和告警
4. 添加配置导入/导出功能
5. 实现配置历史记录
