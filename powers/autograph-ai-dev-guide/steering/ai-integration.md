# AI 模型集成指南

## 概述

Autograph.ai 支持多个国产大模型，采用适配器模式实现统一的 AI 调用接口。

## 支持的 AI 模型

| 模型 | 提供商 | 环境变量 | 特点 |
|------|--------|----------|------|
| 通义千问 | 阿里云 DashScope | `DASHSCOPE_API_KEY` | 性价比高，中文优秀 |
| 文心一言 | 百度千帆 | `WENXIN_API_KEY` | 知识丰富，理解力强 |
| 智谱AI | 智谱 | `ZHIPU_API_KEY` | GLM-4，推理能力强 |
| OpenAI | OpenAI | `OPENAI_API_KEY` | GPT-4，综合能力强 |

## 架构设计

```
ai_model_manager.py           # AI 模型管理器（统一入口）
    ↓
┌─────────────────────────────────────────────┐
│              BaseAdapter                     │
│         (AI 适配器基类)                       │
└─────────────────────────────────────────────┘
    ↓
┌─────────────┬─────────────┬─────────────┬─────────────┐
│ QwenAdapter │WenxinAdapter│ ZhipuAdapter│OpenAIAdapter│
│  (通义千问)  │  (文心一言)  │  (智谱AI)   │  (OpenAI)   │
└─────────────┴─────────────┴─────────────┴─────────────┘
```

## AI 适配器基类

```python
# backend/services/ai_adapters/base_adapter.py

from abc import ABC, abstractmethod

class BaseAIAdapter(ABC):
    """AI 适配器基类"""
    
    def __init__(self):
        self.model_name = None
        self.api_key = None
        self.max_tokens = 2000
    
    @abstractmethod
    async def generate(self, prompt: str, **kwargs) -> str:
        """生成内容（子类必须实现）"""
        pass
    
    @abstractmethod
    async def chat(self, messages: List[dict], **kwargs) -> str:
        """对话模式（子类必须实现）"""
        pass
    
    def build_system_prompt(self, content_type: str) -> str:
        """构建系统提示词"""
        prompts = {
            "article": "你是一位专业的内容创作者，擅长撰写高质量的文章。",
            "social": "你是一位社交媒体运营专家，擅长创作吸引人的帖子。",
            "summary": "你是一位信息整理专家，擅长提炼和总结内容要点。",
        }
        return prompts.get(content_type, prompts["article"])
```

## 添加新 AI 模型

### 步骤 1：创建适配器

```python
# backend/services/ai_adapters/moonshot_adapter.py

from .base_adapter import BaseAIAdapter
import httpx

class MoonshotAdapter(BaseAIAdapter):
    """Moonshot (Kimi) 适配器"""
    
    def __init__(self):
        super().__init__()
        self.model_name = "moonshot-v1-8k"
        self.api_key = os.getenv("MOONSHOT_API_KEY")
        self.base_url = "https://api.moonshot.cn/v1"
    
    async def generate(self, prompt: str, **kwargs) -> str:
        """生成内容"""
        messages = [
            {"role": "system", "content": self.build_system_prompt(kwargs.get("content_type", "article"))},
            {"role": "user", "content": prompt}
        ]
        return await self.chat(messages, **kwargs)
    
    async def chat(self, messages: List[dict], **kwargs) -> str:
        """对话模式"""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": self.model_name,
                    "messages": messages,
                    "max_tokens": kwargs.get("max_tokens", self.max_tokens),
                    "temperature": kwargs.get("temperature", 0.7)
                },
                timeout=60.0
            )
            
            data = response.json()
            return data["choices"][0]["message"]["content"]
```

### 步骤 2：注册到模型管理器

```python
# backend/services/ai_model_manager.py

from .ai_adapters.moonshot_adapter import MoonshotAdapter

class AIModelManager:
    def __init__(self):
        self.adapters = {
            "qwen": QwenAdapter(),
            "wenxin": WenxinAdapter(),
            "zhipu": ZhipuAdapter(),
            "openai": OpenAIAdapter(),
            "moonshot": MoonshotAdapter(),  # 新增
        }
        self.default_model = os.getenv("DEFAULT_AI_MODEL", "qwen")
    
    def get_adapter(self, model_name: str = None) -> BaseAIAdapter:
        """获取 AI 适配器"""
        name = model_name or self.default_model
        if name not in self.adapters:
            raise ValueError(f"不支持的模型: {name}")
        return self.adapters[name]
```

### 步骤 3：添加环境变量

```env
# .env
MOONSHOT_API_KEY=your_moonshot_api_key_here
MOONSHOT_MODEL=moonshot-v1-8k
```

### 步骤 4：更新前端模型选择器

```javascript
// frontend/src/config/platformInfoConfig.js

export const AI_MODELS = [
  { value: 'qwen', label: '通义千问', provider: '阿里云' },
  { value: 'wenxin', label: '文心一言', provider: '百度' },
  { value: 'zhipu', label: '智谱AI', provider: '智谱' },
  { value: 'moonshot', label: 'Kimi', provider: 'Moonshot' },  // 新增
]
```

## 提示词模板管理

### 内置模板

```python
# backend/services/content_optimizer.py

PROMPT_TEMPLATES = {
    "article": """
请根据以下素材撰写一篇文章：

标题：{title}
素材：{content}
风格：{style}
字数要求：{word_count}

要求：
1. 内容原创，不要直接复制素材
2. 结构清晰，有引言、正文、结尾
3. 语言流畅，符合{style}风格
""",
    
    "social_post": """
请根据以下内容创作一条社交媒体帖子：

主题：{title}
参考内容：{content}
平台：{platform}
风格：{style}

要求：
1. 简洁有力，吸引眼球
2. 适合{platform}平台的表达方式
3. 可以适当使用 emoji
""",
    
    "summary": """
请总结以下内容的要点：

{content}

要求：
1. 提取 3-5 个核心要点
2. 每个要点一句话概括
3. 保持客观准确
"""
}
```

### 自定义模板

```python
# 使用自定义模板
async def generate_with_template(self, template: str, variables: dict):
    """使用自定义模板生成内容"""
    prompt = template.format(**variables)
    return await self.adapter.generate(prompt)
```

## 成本控制

### Token 计算

```python
def estimate_tokens(text: str) -> int:
    """估算 token 数量（中文约 1.5 字符/token）"""
    return int(len(text) / 1.5)

def estimate_cost(model: str, input_tokens: int, output_tokens: int) -> float:
    """估算调用成本（单位：元）"""
    prices = {
        "qwen-turbo": {"input": 0.008, "output": 0.008},      # 每千 token
        "qwen-plus": {"input": 0.02, "output": 0.02},
        "ernie-bot-turbo": {"input": 0.008, "output": 0.008},
        "glm-4-flash": {"input": 0.0001, "output": 0.0001},   # 免费额度
    }
    
    price = prices.get(model, {"input": 0.01, "output": 0.01})
    return (input_tokens * price["input"] + output_tokens * price["output"]) / 1000
```

### 配额管理

```env
# .env
MAX_MONTHLY_COST=100.00           # 月度成本预算（元）
COST_ALERT_THRESHOLD=80.00        # 告警阈值（%）
MAX_DAILY_GENERATIONS=1000        # 每日最大生成次数
```

```python
# backend/services/ai_model_service.py

class AIModelService:
    async def check_quota(self, user_id: int) -> bool:
        """检查用户配额"""
        usage = await self.get_monthly_usage(user_id)
        limit = float(os.getenv("MAX_MONTHLY_COST", 100))
        
        if usage >= limit:
            raise QuotaExceededError("月度配额已用完")
        
        if usage >= limit * 0.8:
            await self.send_alert(user_id, "配额即将用完")
        
        return True
```

## 模型切换和降级

```python
class AIModelManager:
    async def generate_with_fallback(self, prompt: str, **kwargs) -> str:
        """带降级的内容生成"""
        
        # 模型优先级
        models = ["qwen", "zhipu", "wenxin", "openai"]
        
        for model in models:
            try:
                adapter = self.get_adapter(model)
                if not adapter.is_available():
                    continue
                    
                result = await adapter.generate(prompt, **kwargs)
                return result
                
            except Exception as e:
                logger.warning(f"{model} 调用失败: {e}")
                continue
        
        raise AIGenerationError("所有 AI 模型均不可用")
```

## 流式响应

```python
# 支持流式输出的适配器
async def stream_generate(self, prompt: str, **kwargs):
    """流式生成内容"""
    async with httpx.AsyncClient() as client:
        async with client.stream(
            "POST",
            f"{self.base_url}/chat/completions",
            headers=self.headers,
            json={
                "model": self.model_name,
                "messages": [{"role": "user", "content": prompt}],
                "stream": True
            }
        ) as response:
            async for line in response.aiter_lines():
                if line.startswith("data: "):
                    data = json.loads(line[6:])
                    if content := data["choices"][0].get("delta", {}).get("content"):
                        yield content
```

## 数据库配置管理

AI 模型配置存储在数据库中，支持动态管理：

```python
# backend/routers/ai_model_config.py

@router.post("/models")
async def create_model_config(config: AIModelConfigCreate):
    """创建 AI 模型配置"""
    return await ai_model_service.create_config(config)

@router.get("/models")
async def list_model_configs():
    """获取所有 AI 模型配置"""
    return await ai_model_service.list_configs()

@router.put("/models/{model_id}")
async def update_model_config(model_id: int, config: AIModelConfigUpdate):
    """更新 AI 模型配置"""
    return await ai_model_service.update_config(model_id, config)
```

## 常见问题

### API 调用超时

```python
# 增加超时时间
async with httpx.AsyncClient(timeout=120.0) as client:
    # ...
```

### Token 超限

```python
def truncate_content(content: str, max_tokens: int = 3000) -> str:
    """截断内容以避免超限"""
    estimated = estimate_tokens(content)
    if estimated <= max_tokens:
        return content
    
    # 按比例截断
    ratio = max_tokens / estimated
    return content[:int(len(content) * ratio)]
```

### 内容安全过滤

```python
async def check_content_safety(self, content: str) -> bool:
    """检查内容安全性"""
    # 调用内容安全 API 或本地规则
    sensitive_words = ["敏感词1", "敏感词2"]
    return not any(word in content for word in sensitive_words)
```

## 相关文件

- `backend/services/ai_adapters/` - AI 适配器目录
- `backend/services/ai_model_manager.py` - 模型管理器
- `backend/services/ai_model_service.py` - 模型服务
- `backend/routers/ai_model_config.py` - 模型配置 API
- `docs/guides/ai-model-usage.md` - 使用指南
- `docs/features/ai-model-integration.md` - 集成文档
