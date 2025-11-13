# 数据库迁移脚本

本目录包含数据库迁移脚本，用于管理数据库架构的变更。

## 迁移文件

### 006_create_ai_model_configs.py
创建AI模型配置表（ai_model_configs），用于存储多个AI模型的配置信息。

**功能：**
- 创建ai_model_configs表
- 创建相关索引
- 创建触发器（自动更新时间戳、确保单一默认模型、防止删除默认模型）

**使用方法：**

```bash
# 执行迁移
python backend/migrations/006_create_ai_model_configs.py

# 回滚迁移
python backend/migrations/006_create_ai_model_configs.py --rollback
```

### migrate_ai_models_from_env.py
从环境变量迁移AI模型配置到数据库。

**功能：**
- 读取.env文件中的AI模型配置
- 将配置迁移到ai_model_configs表
- 支持的模型：通义千问、文心一言、智谱AI、OpenAI

**使用方法：**

```bash
# 执行数据迁移
python backend/migrations/migrate_ai_models_from_env.py

# 仅验证迁移结果
python backend/migrations/migrate_ai_models_from_env.py --verify
```

## 迁移步骤

### 完整迁移流程

1. **创建表结构**
   ```bash
   python backend/migrations/006_create_ai_model_configs.py
   ```

2. **迁移现有配置**
   ```bash
   python backend/migrations/migrate_ai_models_from_env.py
   ```

3. **验证迁移结果**
   ```bash
   python backend/migrations/migrate_ai_models_from_env.py --verify
   ```

### 环境变量配置

确保.env文件中包含以下AI模型配置：

```env
# 通义千问
QWEN_API_KEY=your_qwen_api_key
QWEN_MODEL=qwen-turbo
QWEN_MAX_TOKENS=2000
QWEN_TEMPERATURE=0.7

# 文心一言
WENXIN_API_KEY=your_wenxin_api_key
WENXIN_SECRET_KEY=your_wenxin_secret_key
WENXIN_MODEL=ernie-bot-turbo
WENXIN_MAX_TOKENS=2000
WENXIN_TEMPERATURE=0.7

# 智谱AI
ZHIPU_API_KEY=your_zhipu_api_key
ZHIPU_MODEL=glm-4
ZHIPU_MAX_TOKENS=2000
ZHIPU_TEMPERATURE=0.7

# OpenAI
OPENAI_API_KEY=your_openai_api_key
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-3.5-turbo
OPENAI_MAX_TOKENS=2000
OPENAI_TEMPERATURE=0.7
```

## 表结构

### ai_model_configs

| 字段 | 类型 | 说明 |
|------|------|------|
| id | SERIAL | 主键 |
| model_name | VARCHAR(100) | 模型唯一标识 |
| display_name | VARCHAR(200) | 显示名称 |
| provider | VARCHAR(50) | 提供商 |
| api_key | TEXT | API密钥（加密） |
| secret_key | TEXT | Secret密钥（可选） |
| base_url | VARCHAR(500) | API基础URL |
| model_type | VARCHAR(50) | 模型类型 |
| max_tokens | INTEGER | 最大token数 |
| temperature | DECIMAL(3,2) | 温度参数 |
| cost_per_1k_tokens | DECIMAL(10,6) | 成本 |
| is_default | BOOLEAN | 是否默认 |
| is_enabled | BOOLEAN | 是否启用 |
| is_available | BOOLEAN | 是否可用 |
| total_requests | INTEGER | 总请求数 |
| total_tokens | INTEGER | 总token数 |
| total_cost | DECIMAL(10,2) | 总成本 |
| last_used_at | TIMESTAMP | 最后使用时间 |
| created_at | TIMESTAMP | 创建时间 |
| updated_at | TIMESTAMP | 更新时间 |

### 索引

- `idx_ai_model_provider`: provider字段索引
- `idx_ai_model_enabled`: is_enabled字段索引
- `idx_ai_model_default`: is_default字段索引
- `idx_ai_model_name`: model_name字段索引
- `idx_ai_model_updated_at`: updated_at字段索引

### 触发器

1. **update_ai_model_configs_timestamp**: 自动更新updated_at字段
2. **ensure_single_default_model**: 确保只有一个默认模型
3. **prevent_delete_default_model**: 防止删除默认模型

## 注意事项

1. **备份数据**: 执行迁移前请备份数据库
2. **环境变量**: 确保.env文件配置正确
3. **API密钥**: 迁移后的API密钥需要加密存储（由应用层处理）
4. **默认模型**: 系统会自动将第一个迁移的模型设为默认
5. **回滚**: 如需回滚，请使用--rollback参数

## 故障排除

### 表已存在
如果表已存在，迁移脚本会跳过创建步骤。

### 数据已存在
如果模型配置已存在，数据迁移脚本会跳过该模型。

### 连接失败
检查DATABASE_URL环境变量是否正确配置。

### 权限问题
确保数据库用户有CREATE TABLE和CREATE TRIGGER权限。

## 相关文件

- SQL迁移文件: `database/migrations/006_ai_model_configs_postgresql.sql`
- SQLite版本: `database/migrations/006_ai_model_configs.sql`
