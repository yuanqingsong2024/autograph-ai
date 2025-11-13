# AI模型配置迁移指南

本指南说明如何将AI模型配置从环境变量迁移到数据库。

## 快速开始

### 1. 前置条件

- PostgreSQL数据库已安装并运行
- 已配置DATABASE_URL环境变量
- .env文件中包含AI模型配置

### 2. 执行迁移（3步）

```bash
# 步骤1: 创建表结构
cd backend
python migrations/006_create_ai_model_configs.py

# 步骤2: 迁移数据
python migrations/migrate_ai_models_from_env.py

# 步骤3: 验证结果
python migrations/migrate_ai_models_from_env.py --verify
```

## 详细说明

### 步骤1: 创建表结构

此步骤创建`ai_model_configs`表及相关索引和触发器。

**执行命令：**
```bash
python migrations/006_create_ai_model_configs.py
```

**预期输出：**
```
开始执行AI模型配置表迁移...
执行语句 1/XX...
执行语句 2/XX...
...
✅ AI模型配置表迁移成功完成
📋 创建的表: ai_model_configs
📋 创建的索引: 5个
📋 创建的触发器: 3个
```

**如果出错：**
- 检查数据库连接
- 确认DATABASE_URL配置正确
- 查看错误信息并根据提示修复

### 步骤2: 迁移数据

此步骤从.env文件读取AI模型配置并导入数据库。

**执行命令：**
```bash
python migrations/migrate_ai_models_from_env.py
```

**预期输出：**
```
开始从环境变量迁移AI模型配置...
找到 X 个模型配置需要迁移
✅ 成功迁移模型: 通义千问 Turbo (qwen-turbo)
✅ 成功迁移模型: 文心一言 Turbo (ernie-bot-turbo)
...

迁移完成:
  - 成功迁移: X 个模型
  - 跳过已存在: 0 个模型

当前数据库中的AI模型配置:
  - 通义千问 Turbo (qwen-turbo) - qwen [默认] [启用]
  - 文心一言 Turbo (ernie-bot-turbo) - wenxin [启用]
  ...
```

**支持的模型：**
- 通义千问 (QWEN_API_KEY)
- 文心一言 (WENXIN_API_KEY + WENXIN_SECRET_KEY)
- 智谱AI (ZHIPU_API_KEY)
- OpenAI (OPENAI_API_KEY)

### 步骤3: 验证结果

验证迁移是否成功完成。

**执行命令：**
```bash
python migrations/migrate_ai_models_from_env.py --verify
```

**预期输出：**
```
验证迁移结果...
✅ 验证通过: 共有 X 个模型配置，其中 1 个默认模型
```

## 环境变量配置示例

在.env文件中配置AI模型：

```env
# 通义千问（必需）
QWEN_API_KEY=sk-xxxxxxxxxxxxxxxx
QWEN_MODEL=qwen-turbo
QWEN_MAX_TOKENS=2000
QWEN_TEMPERATURE=0.7

# 文心一言（可选）
WENXIN_API_KEY=xxxxxxxxxxxxxxxx
WENXIN_SECRET_KEY=xxxxxxxxxxxxxxxx
WENXIN_MODEL=ernie-bot-turbo
WENXIN_MAX_TOKENS=2000
WENXIN_TEMPERATURE=0.7

# 智谱AI（可选）
ZHIPU_API_KEY=xxxxxxxxxxxxxxxx
ZHIPU_MODEL=glm-4
ZHIPU_MAX_TOKENS=2000
ZHIPU_TEMPERATURE=0.7

# OpenAI（可选）
OPENAI_API_KEY=sk-xxxxxxxxxxxxxxxx
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-3.5-turbo
OPENAI_MAX_TOKENS=2000
OPENAI_TEMPERATURE=0.7
```

## 回滚迁移

如果需要回滚迁移（删除表和数据）：

```bash
python migrations/006_create_ai_model_configs.py --rollback
```

**警告：** 此操作会删除所有AI模型配置数据，请谨慎使用！

## 常见问题

### Q1: 迁移脚本找不到.env文件
**A:** 确保在backend目录下有.env文件，或者在项目根目录有.env文件。

### Q2: 没有找到需要迁移的配置
**A:** 检查.env文件中是否配置了AI模型的API密钥，且不是默认的占位符值。

### Q3: 模型已存在，跳过
**A:** 这是正常的，说明该模型已经在数据库中，不会重复迁移。

### Q4: 数据库连接失败
**A:** 检查DATABASE_URL环境变量，确保PostgreSQL服务正在运行。

### Q5: 权限不足
**A:** 确保数据库用户有CREATE TABLE、CREATE INDEX、CREATE TRIGGER权限。

### Q6: 如何添加新的AI模型？
**A:** 迁移完成后，可以通过前端界面或API添加新模型，不需要再次运行迁移脚本。

## 迁移后的工作

1. **更新应用代码**: 确保应用从数据库读取AI模型配置，而不是环境变量
2. **测试功能**: 测试AI模型的增删改查功能
3. **备份数据**: 定期备份ai_model_configs表
4. **监控使用**: 查看模型使用统计（total_requests, total_tokens, total_cost）

## 数据库查询示例

### 查看所有模型
```sql
SELECT model_name, display_name, provider, is_default, is_enabled 
FROM ai_model_configs 
ORDER BY is_default DESC, created_at ASC;
```

### 查看默认模型
```sql
SELECT * FROM ai_model_configs WHERE is_default = TRUE;
```

### 查看使用统计
```sql
SELECT 
    model_name, 
    display_name, 
    total_requests, 
    total_tokens, 
    total_cost,
    last_used_at
FROM ai_model_configs 
ORDER BY total_requests DESC;
```

### 更新模型状态
```sql
UPDATE ai_model_configs 
SET is_enabled = TRUE 
WHERE model_name = 'qwen-turbo';
```

### 设置默认模型
```sql
-- 先取消所有默认
UPDATE ai_model_configs SET is_default = FALSE;
-- 设置新默认
UPDATE ai_model_configs SET is_default = TRUE WHERE model_name = 'qwen-turbo';
```

## 技术细节

### 表结构特性
- **唯一约束**: model_name字段唯一
- **检查约束**: provider字段只能是预定义的值
- **自动时间戳**: created_at和updated_at自动管理
- **触发器保护**: 防止删除默认模型，确保只有一个默认模型

### 索引优化
- provider索引：快速按提供商查询
- is_enabled索引：快速查询启用的模型
- is_default索引：快速查找默认模型
- model_name索引：快速按名称查询
- updated_at索引：支持按更新时间排序

### 数据完整性
- 外键约束：确保数据关联正确
- 触发器：自动维护数据一致性
- 检查约束：防止无效数据

## 支持

如有问题，请查看：
- 迁移日志输出
- PostgreSQL日志
- 应用日志

或联系开发团队获取帮助。
