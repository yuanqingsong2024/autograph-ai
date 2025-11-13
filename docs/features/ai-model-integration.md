# AI 模型集成方案

## 概述

为了支持中国区域用户，系统需要集成国内主流的 AI 大模型服务。本文档描述了多模型集成的架构设计和实现方案。

## 支持的模型

### 1. 通义千问（阿里云）
- **模型**: qwen-turbo, qwen-plus, qwen-max
- **优势**: 阿里云生态、稳定性高、中文能力强
- **API**: DashScope API
- **文档**: https://help.aliyun.com/zh/dashscope/

### 2. 文心一言（百度）
- **模型**: ERNIE-Bot, ERNIE-Bot-turbo, ERNIE-Bot-4
- **优势**: 百度生态、中文理解优秀
- **API**: 千帆大模型平台
- **文档**: https://cloud.baidu.com/doc/WENXINWORKSHOP/

### 3. 智谱 AI（GLM）
- **模型**: glm-4, glm-4-flash, glm-3-turbo
- **优势**: 开源友好、性价比高
- **API**: 智谱开放平台
- **文档**: https://open.bigmodel.cn/

### 4. OpenAI（备用）
- **模型**: gpt-3.5-turbo, gpt-4
- **优势**: 能力最强、生态完善
- **限制**: 需要特殊网络环境
- **API**: OpenAI API

## 架构设计

### 统一接口层

```python
class AIModelAdapter(ABC):
    """AI 模型适配器基类"""
    
    @abstractmethod
    async def generate_text(
        self,
        prompt: str,
        **kwargs
    ) -> str:
        """生成文本"""
        pass
    
    @abstractmethod
    async def chat(
        self,
        messages: List[Dict],
        **kwargs
    ) -> str:
        """对话生成"""
        pass
    
    @abstractmethod
    def get_model_info(self) -> Dict:
        """获取模型信息"""
        pass
```

### 模型管理器

```python
class AIModelManager:
    """AI 模型管理器"""
    
    def __init__(self):
        self.adapters = {}
        self.default_model = None
    
    def register_adapter(
        self,
        name: str,
        adapter: AIModelAdapter
    ):
        """注册适配器"""
        self.adapters[name] = adapter
    
    async def generate(
        self,
        prompt: str,
        model: str = None,
        **kwargs
    ) -> str:
        """使用指定模型生成内容"""
        model = model or self.default_model
        adapter = self.adapters.get(model)
        
        if not adapter:
            raise ValueError(f"Model {model} not found")
        
        return await adapter.generate_text(prompt, **kwargs)
```

## 配置管理

### 环境变量配置

```env
# 通义千问
DASHSCOPE_API_KEY=your_api_key
DASHSCOPE_MODEL=qwen-turbo

# 文心一言
WENXIN_API_KEY=your_api_key
WENXIN_SECRET_KEY=your_secret_key
WENXIN_MODEL=ERNIE-Bot-turbo

# 智谱 AI
ZHIPU_API_KEY=your_api_key
ZHIPU_MODEL=glm-4-flash

# OpenAI（备用）
OPENAI_API_KEY=your_api_key
OPENAI_MODEL=gpt-3.5-turbo
OPENAI_BASE_URL=https://api.openai.com/v1

# 默认模型
DEFAULT_AI_MODEL=qwen-turbo
```

### 数据库配置

```sql
CREATE TABLE ai_model_configs (
    id INTEGER PRIMARY KEY,
    user_id INTEGER,
    model_provider VARCHAR(50),  -- qwen, wenxin, zhipu, openai
    model_name VARCHAR(100),
    api_key_encrypted TEXT,
    is_default BOOLEAN DEFAULT FALSE,
    is_active BOOLEAN DEFAULT TRUE,
    created_at DATETIME,
    updated_at DATETIME
);
```

## API 适配实现

### 通义千问适配器

```python
class QwenAdapter(AIModelAdapter):
    """通义千问适配器"""
    
    def __init__(self, api_key: str, model: str = "qwen-turbo"):
        self.api_key = api_key
        self.model = model
        dashscope.api_key = api_key
    
    async def generate_text(
        self,
        prompt: str,
        **kwargs
    ) -> str:
        response = dashscope.Generation.call(
            model=self.model,
            prompt=prompt,
            **kwargs
        )
        
        if response.status_code == 200:
            return response.output.text
        else:
            raise Exception(f"API Error: {response.message}")
    
    async def chat(
        self,
        messages: List[Dict],
        **kwargs
    ) -> str:
        response = dashscope.Generation.call(
            model=self.model,
            messages=messages,
            **kwargs
        )
        
        if response.status_code == 200:
            return response.output.choices[0].message.content
        else:
            raise Exception(f"API Error: {response.message}")
```

### 文心一言适配器

```python
class WenxinAdapter(AIModelAdapter):
    """文心一言适配器"""
    
    def __init__(
        self,
        api_key: str,
        secret_key: str,
        model: str = "ERNIE-Bot-turbo"
    ):
        self.api_key = api_key
        self.secret_key = secret_key
        self.model = model
        self.access_token = None
    
    async def _get_access_token(self):
        """获取访问令牌"""
        url = f"https://aip.baidubce.com/oauth/2.0/token"
        params = {
            "grant_type": "client_credentials",
            "client_id": self.api_key,
            "client_secret": self.secret_key
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(url, params=params) as response:
                data = await response.json()
                return data.get("access_token")
    
    async def chat(
        self,
        messages: List[Dict],
        **kwargs
    ) -> str:
        if not self.access_token:
            self.access_token = await self._get_access_token()
        
        url = f"https://aip.baidubce.com/rpc/2.0/ai_custom/v1/wenxinworkshop/chat/{self.model}"
        params = {"access_token": self.access_token}
        
        payload = {
            "messages": messages,
            **kwargs
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(url, params=params, json=payload) as response:
                data = await response.json()
                return data.get("result", "")
```

### 智谱 AI 适配器

```python
class ZhipuAdapter(AIModelAdapter):
    """智谱 AI 适配器"""
    
    def __init__(self, api_key: str, model: str = "glm-4-flash"):
        self.api_key = api_key
        self.model = model
        self.client = ZhipuAI(api_key=api_key)
    
    async def chat(
        self,
        messages: List[Dict],
        **kwargs
    ) -> str:
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            **kwargs
        )
        
        return response.choices[0].message.content
```

## 功能特性

### 1. 模型选择
- 用户可以选择使用的 AI 模型
- 支持设置默认模型
- 支持按场景选择不同模型

### 2. API 密钥管理
- 加密存储 API 密钥
- 支持多个密钥配置
- 密钥有效性验证

### 3. 成本控制
- Token 使用统计
- 成本预估
- 配额限制
- 使用报警

### 4. 错误处理
- API 调用失败重试
- 自动切换备用模型
- 详细的错误日志

### 5. 性能优化
- 请求缓存
- 并发控制
- 超时设置

## API 接口设计

### 生成内容

```
POST /api/ai/generate
{
  "prompt": "写一篇关于AI的文章",
  "model": "qwen-turbo",  // 可选
  "max_tokens": 2000,
  "temperature": 0.7
}

Response:
{
  "success": true,
  "data": {
    "content": "生成的内容...",
    "model": "qwen-turbo",
    "tokens_used": 1500,
    "cost": 0.003
  }
}
```

### 对话生成

```
POST /api/ai/chat
{
  "messages": [
    {"role": "user", "content": "你好"}
  ],
  "model": "qwen-turbo"
}
```

### 模型列表

```
GET /api/ai/models

Response:
{
  "success": true,
  "data": {
    "models": [
      {
        "provider": "qwen",
        "name": "qwen-turbo",
        "display_name": "通义千问-Turbo",
        "description": "快速响应，适合日常对话",
        "cost_per_1k_tokens": 0.002,
        "is_available": true
      }
    ]
  }
}
```

### 配置模型

```
POST /api/ai/config
{
  "provider": "qwen",
  "model": "qwen-turbo",
  "api_key": "your_api_key",
  "is_default": true
}
```

## 前端集成

### 模型选择器组件

```vue
<template>
  <el-select v-model="selectedModel" placeholder="选择AI模型">
    <el-option-group
      v-for="group in modelGroups"
      :key="group.provider"
      :label="group.label"
    >
      <el-option
        v-for="model in group.models"
        :key="model.name"
        :label="model.display_name"
        :value="model.name"
        :disabled="!model.is_available"
      >
        <span>{{ model.display_name }}</span>
        <span class="model-cost">
          ¥{{ model.cost_per_1k_tokens }}/1K tokens
        </span>
      </el-option>
    </el-option-group>
  </el-select>
</template>
```

### 模型配置界面

```vue
<template>
  <el-form :model="config" label-width="120px">
    <el-form-item label="模型提供商">
      <el-select v-model="config.provider">
        <el-option label="通义千问" value="qwen" />
        <el-option label="文心一言" value="wenxin" />
        <el-option label="智谱AI" value="zhipu" />
        <el-option label="OpenAI" value="openai" />
      </el-select>
    </el-form-item>
    
    <el-form-item label="API密钥">
      <el-input
        v-model="config.api_key"
        type="password"
        show-password
        placeholder="请输入API密钥"
      />
    </el-form-item>
    
    <el-form-item label="默认模型">
      <el-switch v-model="config.is_default" />
    </el-form-item>
    
    <el-form-item>
      <el-button type="primary" @click="testConnection">
        测试连接
      </el-button>
      <el-button type="primary" @click="saveConfig">
        保存配置
      </el-button>
    </el-form-item>
  </el-form>
</template>
```

## 安全考虑

### 1. API 密钥安全
- 使用 AES 加密存储
- 传输时使用 HTTPS
- 不在日志中记录密钥

### 2. 访问控制
- 用户只能访问自己的配置
- 管理员可以管理全局配置
- API 调用频率限制

### 3. 数据隐私
- 不存储用户的生成内容
- 敏感信息脱敏
- 遵守数据保护法规

## 成本优化

### 1. 缓存策略
- 相同请求缓存结果
- 设置合理的缓存时间
- 缓存命中率统计

### 2. Token 优化
- 精简 prompt
- 控制输出长度
- 使用更经济的模型

### 3. 配额管理
- 设置每日/每月配额
- 超额预警
- 自动降级到免费模型

## 监控和日志

### 1. 使用统计
- 每个模型的调用次数
- Token 消耗统计
- 成本统计

### 2. 性能监控
- API 响应时间
- 成功率
- 错误率

### 3. 日志记录
- API 调用日志
- 错误日志
- 审计日志

## 实施计划

### Phase 1: 基础集成
- ✅ 实现统一适配层
- ✅ 集成通义千问
- ✅ 基础 API 接口
- ✅ 前端模型选择

### Phase 2: 多模型支持
- 集成文心一言
- 集成智谱 AI
- 模型配置管理
- 成本统计

### Phase 3: 高级功能
- 智能模型选择
- 成本优化
- 性能监控
- A/B 测试

## 依赖包

```txt
# 通义千问
dashscope>=1.14.0

# 文心一言
# 使用 aiohttp 直接调用 API

# 智谱 AI
zhipuai>=2.0.0

# OpenAI（备用）
openai>=1.0.0

# 加密
cryptography>=41.0.0
```

## 总结

通过统一的适配层设计，系统可以灵活地集成多个 AI 模型，为用户提供更多选择。同时通过成本控制和性能优化，确保系统的可持续运行。
