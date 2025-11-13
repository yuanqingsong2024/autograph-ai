# AI 模型使用指南

> **📢 重要更新**: 系统已升级到v2.0，现在支持通过Web界面动态管理AI模型配置！
> 
> - ✅ 无需编辑配置文件
> - ✅ 支持实时添加/删除模型
> - ✅ API密钥加密存储
> - ✅ 详细的使用统计
>
> 📖 查看[AI模型配置管理文档](./ai-model-management-README.md)了解新功能

## 快速开始

### 1. 配置 AI 模型

**推荐方式（v2.0+）**: 使用Web界面配置

1. 登录系统后，点击右上角的**设置**图标
2. 选择**AI模型配置**标签页
3. 点击**添加模型**按钮
4. 填写模型信息和API密钥
5. 点击**确认**保存

详细步骤请参考：[AI模型配置使用指南](./ai-model-configuration-guide.md)

**传统方式（v1.0，仍然支持）**: 在 `.env` 文件中配置

```bash
# 通义千问（推荐）
DASHSCOPE_API_KEY=sk-xxxxx
DASHSCOPE_MODEL=qwen-turbo

# 文心一言
WENXIN_API_KEY=xxxxx
WENXIN_SECRET_KEY=xxxxx
WENXIN_MODEL=ERNIE-Bot-turbo

# 智谱AI
ZHIPU_API_KEY=xxxxx
ZHIPU_MODEL=glm-4-flash

# 设置默认模型
DEFAULT_AI_MODEL=qwen
```

> **💡 提示**: 如果您已有环境变量配置，可以使用[迁移工具](../../backend/migrations/AI_MODEL_MIGRATION_GUIDE.md)将配置迁移到数据库

### 2. 启动服务

```bash
# 后端
cd backend
python main.py

# 前端
cd frontend
npm run dev
```

### 3. 使用 AI 生成

1. 访问 AI 生成页面
2. 选择数据源
3. 选择 AI 模型
4. 配置生成参数
5. 点击"开始生成"

## 模型选择建议

### 快速响应场景

- **qwen-turbo**：响应快，成本低
- **glm-4-flash**：超快响应
- **ERNIE-Speed**：百度快速模型

### 高质量内容场景

- **qwen-max**：最高质量
- **ERNIE-Bot-4**：百度旗舰模型
- **glm-4**：智谱高性能模型

### 平衡场景

- **qwen-plus**：性能与成本平衡
- **glm-4-air**：轻量高效
- **ERNIE-Bot-turbo**：百度平衡模型

## API 使用示例

### 后端调用

```python
from services.ai_model_manager import get_model_manager

# 获取管理器
manager = get_model_manager()

# 生成文本
result = await manager.generate_text(
    prompt="写一篇关于人工智能的文章",
    model="qwen",  # 可选，不指定则使用默认模型
    max_tokens=2000,
    temperature=0.7
)

print(result['content'])
print(f"使用 tokens: {result['tokens_used']}")
```

### 前端调用

```javascript
import api from '@/api'

// 生成文本
const result = await api.aiModels.generateText({
  prompt: "写一篇关于人工智能的文章",
  model: "qwen",
  max_tokens: 2000,
  temperature: 0.7
})

console.log(result.data.content)
```

## 成本估算

### 通义千问

- qwen-turbo: ¥0.002/1K tokens
- qwen-plus: ¥0.004/1K tokens
- qwen-max: ¥0.04/1K tokens

### 文心一言

- ERNIE-Speed: ¥0.004/1K tokens
- ERNIE-Bot-turbo: ¥0.008/1K tokens
- ERNIE-Bot-4: ¥0.12/1K tokens

### 智谱AI

- glm-4-flash: ¥0.001/1K tokens
- glm-3-turbo: ¥0.0005/1K tokens
- glm-4: ¥0.1/1K tokens

## 常见问题

### Q: 如何切换默认模型？

A: **推荐方式（v2.0+）**: 在Web界面中操作

1. 进入设置 → AI模型配置
2. 找到要设为默认的模型
3. 点击"设为默认"按钮

或通过 API 设置：

```javascript
await api.aiModels.setDefaultModel('wenxin')
```

**传统方式**: 修改 `.env` 文件中的 `DEFAULT_AI_MODEL` 配置

### Q: 如何测试模型连接？

A: **推荐方式（v2.0+）**: 在Web界面中测试

1. 进入设置 → AI模型配置
2. 找到要测试的模型
3. 点击"测试"按钮

或使用测试接口：

```javascript
const result = await api.aiModels.testModel('qwen')
console.log(result.data.is_available)
```

### Q: 遇到配额超限怎么办？

A: 
1. 检查 API 密钥是否有效
2. 确认账户余额充足
3. 切换到其他模型
4. 联系服务提供商

### Q: 如何优化成本？

A:
1. 使用 max_tokens 限制输出长度
2. 选择合适的模型（不一定要用最贵的）
3. 实现请求缓存
4. 批量处理请求

## 最佳实践

### 1. 错误处理

```python
from services.ai_adapters import APIKeyError, QuotaExceededError

try:
    result = await manager.generate_text(prompt)
except APIKeyError:
    # 密钥错误，提示用户配置
    pass
except QuotaExceededError:
    # 配额超限，切换模型或提示充值
    pass
```

### 2. 参数调优

- **temperature**: 0.1-0.3（精确）, 0.7-0.9（创意）
- **max_tokens**: 根据需求设置，避免浪费
- **top_p**: 0.8-0.95（推荐）

### 3. 提示词优化

```python
# 好的提示词
prompt = """
请写一篇关于人工智能的文章，要求：
1. 字数在1000字左右
2. 包含AI的定义、应用和未来发展
3. 语言通俗易懂
4. 结构清晰，有引言和总结
"""

# 避免模糊的提示词
prompt = "写点关于AI的东西"
```

## 监控和统计

### 查看使用统计

```javascript
const stats = await api.aiModels.getUsageStats()
console.log(stats.data)
// {
//   total_requests: 156,
//   total_tokens: 45230,
//   total_cost: 0.89,
//   models_used: {...}
// }
```

### 健康检查

```javascript
const health = await api.aiModels.healthCheck()
console.log(health.status) // "healthy"
```

## 故障排查

### 1. 模型加载失败

检查：
- API 密钥是否正确
- 网络连接是否正常
- 依赖包是否安装

### 2. 生成超时

解决：
- 增加 timeout 设置
- 减少 max_tokens
- 切换到更快的模型

### 3. 返回结果异常

检查：
- 提示词是否合理
- 参数设置是否正确
- 查看错误日志

## 更多资源

### 系统文档

- 📖 [AI模型配置管理文档](./ai-model-management-README.md) - 新功能总览
- 📖 [AI模型配置使用指南](./ai-model-configuration-guide.md) - 详细操作指南
- 📖 [AI模型API文档](./ai-model-api-documentation.md) - API接口说明
- 📖 [常见问题解答](./ai-model-faq.md) - FAQ和故障排除
- 📖 [数据迁移指南](../../backend/migrations/AI_MODEL_MIGRATION_GUIDE.md) - 从v1.0迁移到v2.0

### 外部资源

- [通义千问文档](https://help.aliyun.com/zh/dashscope/)
- [文心一言文档](https://cloud.baidu.com/doc/WENXINWORKSHOP/index.html)
- [智谱AI文档](https://open.bigmodel.cn/dev/api)
- [OpenAI文档](https://platform.openai.com/docs)

---

**更新时间**：2024-12-15  
**版本**：v2.0
