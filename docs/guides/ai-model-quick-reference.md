# AI模型管理快速参考卡

## 🚀 5分钟快速上手

```
登录 → 设置 → AI模型配置 → 添加模型 → 填写信息 → 确认 → 测试 → 完成
```

---

## 📋 常用操作

| 操作 | 步骤 | 快捷方式 |
|------|------|---------|
| 添加模型 | 设置 → AI模型配置 → 添加模型 | - |
| 编辑模型 | 找到模型 → 点击编辑 | - |
| 删除模型 | 找到模型 → 点击删除 → 确认 | ⚠️ 不能删除默认模型 |
| 设为默认 | 找到模型 → 点击设为默认 | - |
| 测试连接 | 找到模型 → 点击测试 | - |

---

## 🔑 API密钥获取

| 提供商 | 获取地址 | 所需密钥 |
|--------|---------|---------|
| 通义千问 | https://dashscope.aliyun.com/ | API Key |
| 文心一言 | https://console.bce.baidu.com/qianfan/ | API Key + Secret Key |
| 智谱AI | https://open.bigmodel.cn/ | API Key |
| OpenAI | https://platform.openai.com/ | API Key |

---

## ⚙️ 推荐参数设置

### 通用场景
```
最大令牌数: 2000
温度: 0.7
```

### 精确输出
```
最大令牌数: 1000
温度: 0.2
```

### 创意写作
```
最大令牌数: 3000
温度: 0.9
```

---

## 🐛 快速故障排除

| 问题 | 解决方案 |
|------|---------|
| 无法删除模型 | 先设置其他模型为默认 |
| 连接测试失败 | 检查API密钥是否正确 |
| 模型列表为空 | 点击"添加模型"创建配置 |
| 配置未生效 | 刷新页面（Ctrl+F5） |

---

## 📞 获取帮助

1. 📖 [完整使用指南](./ai-model-configuration-guide.md)
2. 📖 [API文档](./ai-model-api-documentation.md)
3. 📖 [常见问题](./ai-model-faq.md)
4. 💬 技术支持

---

## 🔐 安全提示

- ✅ 定期更换API密钥（建议3-6个月）
- ✅ 不要在代码中硬编码密钥
- ✅ 监控异常的API调用
- ✅ 定期备份配置

---

## 💰 成本参考

### 通义千问
- Turbo: ¥0.002/1K tokens ⚡
- Plus: ¥0.004/1K tokens ⭐
- Max: ¥0.04/1K tokens 💎

### 文心一言
- Speed: ¥0.004/1K tokens ⚡
- Turbo: ¥0.008/1K tokens ⭐
- 4.0: ¥0.12/1K tokens 💎

### 智谱AI
- Flash: ¥0.001/1K tokens ⚡
- Turbo: ¥0.0005/1K tokens ⚡⚡
- GLM-4: ¥0.1/1K tokens 💎

---

## 📊 API端点速查

```
GET    /api/ai/models              # 获取所有模型
GET    /api/ai/models/{name}       # 获取单个模型
POST   /api/ai/models              # 创建模型
PUT    /api/ai/models/{name}       # 更新模型
DELETE /api/ai/models/{name}       # 删除模型
POST   /api/ai/models/{name}/test  # 测试连接
POST   /api/ai/models/{name}/set-default  # 设为默认
```

---

## 🎯 最佳实践速记

### DO ✅
- 根据任务选择合适的模型
- 设置合理的令牌限制
- 定期检查使用统计
- 测试新配置的模型

### DON'T ❌
- 不要删除默认模型（先设置其他）
- 不要在日志中暴露API密钥
- 不要忽略连接测试失败
- 不要使用过大的令牌数

---

**打印此页作为快速参考** 📄

---

**版本**: 2.0 | **更新**: 2024-12-15
