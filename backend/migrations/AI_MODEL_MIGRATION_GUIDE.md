# AI模型配置迁移指南

## 概述

本指南说明如何将AI模型配置从环境变量迁移到数据库中。迁移后，AI模型配置将存储在`ai_model_configs`表中，支持通过UI界面进行管理。

## 迁移脚本

### SQLite版本（推荐用于开发环境）

**脚本路径**: `backend/migrations/migrate_ai_models_sqlite.py`

**适用场景**:
- 使用SQLite数据库（`DATABASE_TYPE=sqlite`）
- 开发环境
- 本地测试

**使用方法**:

```bash
# 执行迁移
python backend/migrations/migrate_ai_models_sqlite.py

# 仅验证迁移结果
python backend/migrations/migrate_ai_models_sqlite.py --verify
```

### PostgreSQL版本（用于生产环境）

**脚本路径**: `backend/migrations/migrate_ai_models_from_env.py`

**适用场景**:
- 使用PostgreSQL数据库
- 生产环境
- 需要高并发支持

**使用方法**:

```bash
# 执行迁移
python backend/migrations/migrate_ai_models_from_env.py

# 仅验证迁移结果
python backend/migrations/migrate_ai_models_from_env.py --verify
```

## 支持的AI模型提供商

迁移脚本会自动检测并迁移以下AI模型配置：

### 1. 通义千问（阿里云DashScope）

**环境变量**:
```bash
DASHSCOPE_API_KEY=your_api_key_here
DASHSCOPE_MODEL=qwen-turbo
QWEN_MAX_TOKENS=2000
QWEN_TEMPERATURE=0.7
```

或使用旧版变量名:
```bash
QWEN_API_KEY=your_api_key_here
QWEN_MODEL=qwen-turbo
```

### 2. 文心一言（百度千帆）

**环境变量**:
```bash
WENXIN_API_KEY=your_api_key_here
WENXIN_SECRET_KEY=your_secret_key_here
WENXIN_MODEL=ERNIE-Bot-turbo
WENXIN_MAX_TOKENS=2000
WENXIN_TEMPERATURE=0.7
```

### 3. 智谱AI

**环境变量**:
```bash
ZHIPU_API_KEY=your_api_key_here
ZHIPU_MODEL=glm-4-flash
ZHIPU_MAX_TOKENS=2000
ZHIPU_TEMPERATURE=0.7
```

### 4. OpenAI / DeepSeek

**环境变量**:
```bash
OPENAI_API_KEY=your_api_key_here
OPENAI_BASE_URL=https://api.openai.com/v1  # 或 https://api.deepseek.com
OPENAI_MODEL=gpt-3.5-turbo  # 或 deepseek-chat
OPENAI_MAX_TOKENS=2000
OPENAI_TEMPERATURE=0.7
```

**注意**: 脚本会根据`OPENAI_BASE_URL`自动判断是OpenAI还是DeepSeek。

## 迁移流程

### 步骤1: 准备环境

1. 确保已安装所需依赖:
```bash
pip install python-dotenv cryptography sqlalchemy
```

2. 确保`.env`文件存在并包含AI模型配置

3. 确保数据库文件存在（SQLite）或数据库连接正常（PostgreSQL）

### 步骤2: 创建数据库表

如果`ai_model_configs`表不存在，迁移脚本会自动创建。

**表结构**:
- `id`: 主键
- `model_name`: 模型名称（唯一）
- `display_name`: 显示名称
- `provider`: 提供商（qwen/wenxin/zhipu/openai）
- `api_key`: API密钥（加密存储）
- `secret_key`: Secret密钥（加密存储，可选）
- `base_url`: API基础URL（可选）
- `model_type`: 模型类型
- `max_tokens`: 最大token数
- `temperature`: 温度参数
- `cost_per_1k_tokens`: 每1K tokens成本
- `is_default`: 是否为默认模型
- `is_enabled`: 是否启用
- `is_available`: 是否可用
- 使用统计字段（total_requests, total_tokens, total_cost, last_used_at）
- 时间戳字段（created_at, updated_at）

### 步骤3: 执行迁移

```bash
# SQLite版本
python backend/migrations/migrate_ai_models_sqlite.py

# PostgreSQL版本
python backend/migrations/migrate_ai_models_from_env.py
```

**迁移过程**:
1. 读取`.env`文件中的AI模型配置
2. 检测所有有效的API密钥
3. 加密API密钥（使用Fernet加密）
4. 检查模型是否已存在（避免重复）
5. 插入模型配置到数据库
6. 设置默认模型（第一个有效模型）
7. 显示迁移结果

### 步骤4: 验证迁移

```bash
# 验证迁移结果
python backend/migrations/migrate_ai_models_sqlite.py --verify
```

**验证内容**:
- ✓ 表是否存在
- ✓ 数据是否已导入
- ✓ 是否有默认模型
- ✓ API密钥是否已加密
- ✓ 显示所有模型配置详情

## 安全性

### API密钥加密

迁移脚本使用`ConfigManager`的加密功能对API密钥进行加密存储：

1. **加密算法**: Fernet（对称加密）
2. **密钥派生**: PBKDF2-HMAC-SHA256
3. **主密钥**: 从环境变量`ENCRYPTION_MASTER_KEY`读取
4. **存储格式**: Base64编码的加密数据

**重要**: 请确保`ENCRYPTION_MASTER_KEY`环境变量已设置且保密。

### 环境变量配置

在`.env`文件中添加:
```bash
ENCRYPTION_MASTER_KEY=your_encryption_master_key_here
```

**生产环境建议**:
- 使用强随机密钥（至少32字符）
- 不要将主密钥提交到版本控制
- 定期轮换加密密钥

## 迁移后操作

### 1. 验证模型可用性

迁移完成后，建议通过UI界面测试每个模型的连接:

1. 打开设置页面
2. 进入"AI模型配置"标签
3. 点击每个模型的"测试"按钮
4. 确认连接成功

### 2. 设置默认模型

如果需要更改默认模型:

```bash
# 使用辅助脚本
python backend/migrations/set_default_model.py
```

或通过UI界面:
1. 打开设置页面
2. 进入"AI模型配置"标签
3. 点击目标模型的"设为默认"按钮

### 3. 管理模型配置

迁移后，所有模型配置都可以通过UI界面管理:

- **添加模型**: 点击"添加模型"按钮
- **编辑模型**: 点击模型的"编辑"按钮
- **删除模型**: 点击模型的"删除"按钮（默认模型不可删除）
- **启用/禁用**: 通过编辑对话框切换状态
- **测试连接**: 点击"测试"按钮验证API密钥

## 故障排除

### 问题1: 数据库连接失败

**症状**: `connection to server failed`

**解决方案**:
1. 检查数据库配置（`.env`文件）
2. 确认数据库服务正在运行
3. 验证数据库凭据正确
4. 对于SQLite，确保数据库文件路径正确

### 问题2: 未找到模型配置

**症状**: `未找到需要迁移的AI模型配置`

**解决方案**:
1. 检查`.env`文件是否存在
2. 确认API密钥已配置且不是占位符值
3. 验证环境变量名称正确

### 问题3: 加密失败

**症状**: `无法导入ConfigManager` 或 `加密API密钥失败`

**解决方案**:
1. 确保已安装`cryptography`包: `pip install cryptography`
2. 检查`ENCRYPTION_MASTER_KEY`环境变量是否设置
3. 如果无法加密，脚本会使用明文存储（不推荐）

### 问题4: 模型已存在

**症状**: `模型 xxx 已存在，跳过`

**解决方案**:
- 这是正常行为，表示模型已经迁移过
- 如需重新迁移，先删除现有记录:
```sql
DELETE FROM ai_model_configs WHERE model_name = 'xxx';
```

### 问题5: 没有默认模型

**症状**: `没有设置默认模型`

**解决方案**:
```bash
# 运行辅助脚本设置默认模型
python backend/migrations/set_default_model.py
```

## 回滚迁移

如果需要回滚迁移（删除所有迁移的数据）:

```sql
-- SQLite
DELETE FROM ai_model_configs;

-- 或删除整个表
DROP TABLE IF EXISTS ai_model_configs;
```

**注意**: 回滚后需要重新运行迁移脚本。

## 最佳实践

1. **备份数据**: 迁移前备份数据库
2. **测试环境**: 先在测试环境验证迁移
3. **验证结果**: 迁移后运行验证脚本
4. **测试连接**: 通过UI测试所有模型连接
5. **监控日志**: 检查应用日志确认模型加载正常

## 相关文档

- [AI模型管理设计文档](../../.kiro/specs/ai-model-delete-fix/design.md)
- [AI模型管理需求文档](../../.kiro/specs/ai-model-delete-fix/requirements.md)
- [AI模型管理任务列表](../../.kiro/specs/ai-model-delete-fix/tasks.md)

## 技术支持

如遇到问题，请:
1. 查看迁移脚本输出的错误信息
2. 检查应用日志文件
3. 参考本文档的故障排除部分
4. 联系技术支持团队
