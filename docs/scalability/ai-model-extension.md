# Autograph.ai AI 模型扩展设计文档

## 概述

本文档描述 Autograph.ai 系统的 AI 模型扩展机制，包括模型适配器模式、新模型接入流程、模型管理和切换策略。通过标准化的模型接口，系统可以灵活支持多种 AI 模型。

## 1. AI 模型适配器架构

### 1.1 架构设计

```
┌─────────────────────────────────────────────┐
│         AI 内容生成服务                      │
│                                             │
│  ┌───────────────────────────────────────┐ │
│  │      模型管理器 (Model Manager)       │ │
│  │  - 模型注册                            │ │
│  │  - 模型选择                            │ │
│  │  - 负载均衡                            │ │
│  │  - 故障转移                            │ │
│  └───────────────┬───────────────────────┘ │
│                  │                          │
└──────────────────┼──────────────────────────┘
                   │
        ┌──────────┼──────────┬──────────┐
        │          │          │          │
   ┌────▼────┐┌────▼────┐┌────▼────┐┌────▼────┐
   │ OpenAI  ││ Claude  ││ 文心一言 ││自定义模型│
   │ Adapter ││ Adapter ││ Adapter ││ Adapter │
   └─────────┘└─────────┘└─────────┘└─────────┘
```

### 1.2 模型适配器接口

```python
# backend/core/ai_model_adapter.py
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
from enum import Enum

class ModelCapability(Enum):
    """模型能力"""
    TEXT_GENERATION = "text_generation"
    IMAGE_GENERATION = "image_generation"
    CODE_GENERATION = "code_generation"
    TRANSLATION = "translation"
    SUMMARIZATION = "summarization"

class AIModelAdapter(ABC):
    """AI 模型适配器基类"""
    
    @property
    @abstractmethod
    def model_id(self) -> str:
        """模型标识"""
        pass
    
    @property
    @abstractmethod
    def model_name(self) -> str:
        """模型名称"""
        pass
    
    @property
    @abstractmethod
    def provider(self) -> str:
        """提供商"""
        pass
    
    @property
    @abstractmethod
    def capabilities(self) -> List[ModelCapability]:
        """模型能力列表"""
        pass
    
    @abstractmethod
    def validate_config(self, config: Dict[str, Any]) -> bool:
        """验证配置"""
        pass
    
    @abstractmethod
    async def generate(
        self,
        prompt: str,
        params: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """生成内容"""
        pass
    
    @abstractmethod
    async def generate_stream(
        self,
        prompt: str,
        params: Optional[Dict[str, Any]] = None
    ):
        """流式生成内容"""
        pass
    
    def get_default_params(self) -> Dict[str, Any]:
        """获取默认参数"""
        return {
            "temperature": 0.7,
            "max_tokens": 2000,
            "top_p": 1.0
        }
    
    def get_param_schema(self) -> Dict[str, Any]:
        """获取参数模式"""
        return {}
    
    async def estimate_cost(self, prompt: str, params: Dict[str, Any]) -> float:
        """估算成本"""
        return 0.0
```

## 2. 模型适配器实现

### 2.1 OpenAI 适配器

```python
# backend/adapters/openai_adapter.py
from core.ai_model_adapter import AIModelAdapter, ModelCapability
import openai
from typing import Dict, Any, List, Optional

class OpenAIAdapter(AIModelAdapter):
    """OpenAI 模型适配器"""
    
    def __init__(self, model_version: str = "gpt-4"):
        self.model_version = model_version
        self.client = None
    
    @property
    def model_id(self) -> str:
        return f"openai_{self.model_version.replace('-', '_')}"
    
    @property
    def model_name(self) -> str:
        return f"OpenAI {self.model_version.upper()}"
    
    @property
    def provider(self) -> str:
        return "OpenAI"
    
    @property
    def capabilities(self) -> List[ModelCapability]:
        return [
            ModelCapability.TEXT_GENERATION,
            ModelCapability.CODE_GENERATION,
            ModelCapability.TRANSLATION,
            ModelCapability.SUMMARIZATION
        ]
    
    def validate_config(self, config: Dict[str, Any]) -> bool:
        """验证配置"""
        return "api_key" in config
    
    async def generate(
        self,
        prompt: str,
        params: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """生成内容"""
        params = params or self.get_default_params()
        
        try:
            response = await openai.ChatCompletion.acreate(
                model=self.model_version,
                messages=[
                    {"role": "system", "content": "You are a helpful assistant."},
                    {"role": "user", "content": prompt}
                ],
                temperature=params.get("temperature", 0.7),
                max_tokens=params.get("max_tokens", 2000),
                top_p=params.get("top_p", 1.0)
            )
            
            return {
                "success": True,
                "content": response.choices[0].message.content,
                "model": self.model_version,
                "usage": {
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens
                }
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    async def generate_stream(
        self,
        prompt: str,
        params: Optional[Dict[str, Any]] = None
    ):
        """流式生成内容"""
        params = params or self.get_default_params()
        
        response = await openai.ChatCompletion.acreate(
            model=self.model_version,
            messages=[
                {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": prompt}
            ],
            temperature=params.get("temperature", 0.7),
            max_tokens=params.get("max_tokens", 2000),
            stream=True
        )
        
        async for chunk in response:
            if chunk.choices[0].delta.get("content"):
                yield chunk.choices[0].delta.content
    
    def get_param_schema(self) -> Dict[str, Any]:
        """获取参数模式"""
        return {
            "type": "object",
            "properties": {
                "temperature": {
                    "type": "number",
                    "minimum": 0,
                    "maximum": 2,
                    "default": 0.7,
                    "description": "控制输出的随机性"
                },
                "max_tokens": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 4000,
                    "default": 2000,
                    "description": "最大生成令牌数"
                },
                "top_p": {
                    "type": "number",
                    "minimum": 0,
                    "maximum": 1,
                    "default": 1.0,
                    "description": "核采样参数"
                }
            }
        }
    
    async def estimate_cost(self, prompt: str, params: Dict[str, Any]) -> float:
        """估算成本"""
        # GPT-4 定价（示例）
        prompt_tokens = len(prompt) / 4  # 粗略估算
        completion_tokens = params.get("max_tokens", 2000)
        
        if self.model_version == "gpt-4":
            prompt_cost = prompt_tokens * 0.03 / 1000
            completion_cost = completion_tokens * 0.06 / 1000
        else:  # gpt-3.5-turbo
            prompt_cost = prompt_tokens * 0.0015 / 1000
            completion_cost = completion_tokens * 0.002 / 1000
        
        return prompt_cost + completion_cost
```

### 2.2 Claude 适配器

```python
# backend/adapters/claude_adapter.py
from core.ai_model_adapter import AIModelAdapter, ModelCapability
import anthropic

class ClaudeAdapter(AIModelAdapter):
    """Claude 模型适配器"""
    
    def __init__(self, model_version: str = "claude-3-sonnet"):
        self.model_version = model_version
        self.client = None
    
    @property
    def model_id(self) -> str:
        return f"claude_{self.model_version.replace('-', '_')}"
    
    @property
    def model_name(self) -> str:
        return f"Claude {self.model_version}"
    
    @property
    def provider(self) -> str:
        return "Anthropic"
    
    @property
    def capabilities(self) -> List[ModelCapability]:
        return [
            ModelCapability.TEXT_GENERATION,
            ModelCapability.CODE_GENERATION,
            ModelCapability.SUMMARIZATION
        ]
    
    def validate_config(self, config: Dict[str, Any]) -> bool:
        return "api_key" in config
    
    async def generate(
        self,
        prompt: str,
        params: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """生成内容"""
        params = params or self.get_default_params()
        
        try:
            client = anthropic.Anthropic(api_key=self.api_key)
            
            response = client.messages.create(
                model=self.model_version,
                max_tokens=params.get("max_tokens", 2000),
                temperature=params.get("temperature", 0.7),
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )
            
            return {
                "success": True,
                "content": response.content[0].text,
                "model": self.model_version,
                "usage": {
                    "input_tokens": response.usage.input_tokens,
                    "output_tokens": response.usage.output_tokens
                }
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    async def generate_stream(
        self,
        prompt: str,
        params: Optional[Dict[str, Any]] = None
    ):
        """流式生成内容"""
        params = params or self.get_default_params()
        
        client = anthropic.Anthropic(api_key=self.api_key)
        
        with client.messages.stream(
            model=self.model_version,
            max_tokens=params.get("max_tokens", 2000),
            messages=[{"role": "user", "content": prompt}]
        ) as stream:
            for text in stream.text_stream:
                yield text
```

### 2.3 自定义模型适配器

```python
# backend/adapters/custom_adapter.py
from core.ai_model_adapter import AIModelAdapter, ModelCapability
import requests

class CustomModelAdapter(AIModelAdapter):
    """自定义模型适配器"""
    
    def __init__(self, api_endpoint: str, model_name: str):
        self.api_endpoint = api_endpoint
        self._model_name = model_name
    
    @property
    def model_id(self) -> str:
        return f"custom_{self._model_name}"
    
    @property
    def model_name(self) -> str:
        return self._model_name
    
    @property
    def provider(self) -> str:
        return "Custom"
    
    @property
    def capabilities(self) -> List[ModelCapability]:
        return [ModelCapability.TEXT_GENERATION]
    
    def validate_config(self, config: Dict[str, Any]) -> bool:
        return "api_endpoint" in config
    
    async def generate(
        self,
        prompt: str,
        params: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """生成内容"""
        params = params or self.get_default_params()
        
        try:
            response = requests.post(
                self.api_endpoint,
                json={
                    "prompt": prompt,
                    "parameters": params
                },
                timeout=120
            )
            
            if response.status_code == 200:
                data = response.json()
                return {
                    "success": True,
                    "content": data.get("generated_text"),
                    "model": self._model_name
                }
            else:
                return {
                    "success": False,
                    "error": f"API error: {response.status_code}"
                }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    async def generate_stream(self, prompt: str, params: Optional[Dict[str, Any]] = None):
        """流式生成（如果支持）"""
        # 实现流式生成逻辑
        pass
```

## 3. 模型管理器

### 3.1 模型管理器实现

```python
# backend/core/model_manager.py
from typing import Dict, List, Optional
from core.ai_model_adapter import AIModelAdapter, ModelCapability
import random

class ModelManager:
    """AI 模型管理器"""
    
    def __init__(self):
        self.models: Dict[str, AIModelAdapter] = {}
        self.default_model: Optional[str] = None
        self.model_weights: Dict[str, float] = {}
    
    def register_model(
        self,
        adapter: AIModelAdapter,
        is_default: bool = False,
        weight: float = 1.0
    ):
        """注册模型"""
        model_id = adapter.model_id
        self.models[model_id] = adapter
        self.model_weights[model_id] = weight
        
        if is_default or self.default_model is None:
            self.default_model = model_id
        
        print(f"Registered model: {adapter.model_name} ({model_id})")
    
    def get_model(self, model_id: Optional[str] = None) -> AIModelAdapter:
        """获取模型"""
        if model_id is None:
            model_id = self.default_model
        
        if model_id not in self.models:
            raise ValueError(f"Model not found: {model_id}")
        
        return self.models[model_id]
    
    def list_models(
        self,
        capability: Optional[ModelCapability] = None
    ) -> List[Dict[str, Any]]:
        """列出模型"""
        models = []
        for model_id, adapter in self.models.items():
            if capability is None or capability in adapter.capabilities:
                models.append({
                    "id": model_id,
                    "name": adapter.model_name,
                    "provider": adapter.provider,
                    "capabilities": [c.value for c in adapter.capabilities],
                    "is_default": model_id == self.default_model
                })
        return models
    
    def select_model_by_load(
        self,
        capability: Optional[ModelCapability] = None
    ) -> AIModelAdapter:
        """根据负载选择模型"""
        available_models = [
            (model_id, adapter)
            for model_id, adapter in self.models.items()
            if capability is None or capability in adapter.capabilities
        ]
        
        if not available_models:
            raise ValueError("No available models")
        
        # 加权随机选择
        weights = [self.model_weights[model_id] for model_id, _ in available_models]
        selected = random.choices(available_models, weights=weights, k=1)[0]
        
        return selected[1]
    
    async def generate_with_fallback(
        self,
        prompt: str,
        params: Optional[Dict[str, Any]] = None,
        model_id: Optional[str] = None,
        max_retries: int = 3
    ) -> Dict[str, Any]:
        """带故障转移的生成"""
        primary_model = self.get_model(model_id)
        
        # 尝试主模型
        result = await primary_model.generate(prompt, params)
        if result["success"]:
            return result
        
        # 故障转移到其他模型
        for _ in range(max_retries):
            fallback_model = self.select_model_by_load()
            if fallback_model.model_id == primary_model.model_id:
                continue
            
            result = await fallback_model.generate(prompt, params)
            if result["success"]:
                result["fallback_model"] = fallback_model.model_id
                return result
        
        return {
            "success": False,
            "error": "All models failed"
        }

# 全局模型管理器
model_manager = ModelManager()
```

### 3.2 模型注册

```python
# backend/main.py
from core.model_manager import model_manager
from adapters.openai_adapter import OpenAIAdapter
from adapters.claude_adapter import ClaudeAdapter
from adapters.custom_adapter import CustomModelAdapter

# 注册 OpenAI 模型
model_manager.register_model(
    OpenAIAdapter("gpt-4"),
    is_default=True,
    weight=1.0
)

model_manager.register_model(
    OpenAIAdapter("gpt-3.5-turbo"),
    weight=0.8
)

# 注册 Claude 模型
model_manager.register_model(
    ClaudeAdapter("claude-3-sonnet"),
    weight=0.9
)

# 注册自定义模型
model_manager.register_model(
    CustomModelAdapter(
        api_endpoint="https://api.example.com/generate",
        model_name="Custom Model"
    ),
    weight=0.5
)
```

## 4. 模型切换策略

### 4.1 手动切换

```python
# 用户指定模型
result = await model_manager.get_model("openai_gpt_4").generate(prompt)
```

### 4.2 自动负载均衡

```python
# 根据负载自动选择
model = model_manager.select_model_by_load()
result = await model.generate(prompt)
```

### 4.3 故障转移

```python
# 自动故障转移
result = await model_manager.generate_with_fallback(
    prompt=prompt,
    model_id="openai_gpt_4",
    max_retries=3
)
```

### 4.4 成本优化

```python
async def generate_with_cost_optimization(
    prompt: str,
    max_cost: float = 0.1
) -> Dict[str, Any]:
    """成本优化生成"""
    models = model_manager.list_models()
    
    # 按成本排序
    for model_info in sorted(models, key=lambda m: m.get("cost", 0)):
        model = model_manager.get_model(model_info["id"])
        estimated_cost = await model.estimate_cost(prompt, {})
        
        if estimated_cost <= max_cost:
            result = await model.generate(prompt)
            if result["success"]:
                return result
    
    return {"success": False, "error": "No model within budget"}
```

## 5. 模型配置管理

### 5.1 配置文件

```json
{
  "models": {
    "openai_gpt_4": {
      "enabled": true,
      "api_key": "sk-xxx",
      "default_params": {
        "temperature": 0.7,
        "max_tokens": 2000
      },
      "rate_limit": {
        "requests_per_minute": 60,
        "tokens_per_minute": 90000
      }
    },
    "claude_3_sonnet": {
      "enabled": true,
      "api_key": "sk-ant-xxx",
      "default_params": {
        "temperature": 0.7,
        "max_tokens": 2000
      }
    }
  },
  "default_model": "openai_gpt_4",
  "fallback_models": ["claude_3_sonnet", "openai_gpt_3_5_turbo"]
}
```

### 5.2 动态配置

```python
# backend/core/model_config.py
class ModelConfig:
    """模型配置管理"""
    
    def __init__(self, config_file: str = "models.json"):
        self.config_file = config_file
        self.config = self.load_config()
    
    def load_config(self) -> Dict[str, Any]:
        """加载配置"""
        with open(self.config_file, 'r') as f:
            return json.load(f)
    
    def get_model_config(self, model_id: str) -> Dict[str, Any]:
        """获取模型配置"""
        return self.config["models"].get(model_id, {})
    
    def update_model_config(self, model_id: str, config: Dict[str, Any]):
        """更新模型配置"""
        self.config["models"][model_id] = config
        self.save_config()
    
    def save_config(self):
        """保存配置"""
        with open(self.config_file, 'w') as f:
            json.dump(self.config, f, indent=2)
```

## 6. 模型监控

### 6.1 性能监控

```python
# backend/core/model_monitor.py
from datetime import datetime
import time

class ModelMonitor:
    """模型监控"""
    
    def __init__(self):
        self.metrics = {}
    
    async def track_generation(
        self,
        model_id: str,
        prompt: str,
        result: Dict[str, Any]
    ):
        """跟踪生成"""
        if model_id not in self.metrics:
            self.metrics[model_id] = {
                "total_requests": 0,
                "successful_requests": 0,
                "failed_requests": 0,
                "total_tokens": 0,
                "total_cost": 0.0,
                "avg_response_time": 0.0
            }
        
        metrics = self.metrics[model_id]
        metrics["total_requests"] += 1
        
        if result["success"]:
            metrics["successful_requests"] += 1
            if "usage" in result:
                metrics["total_tokens"] += result["usage"].get("total_tokens", 0)
        else:
            metrics["failed_requests"] += 1
    
    def get_metrics(self, model_id: Optional[str] = None) -> Dict[str, Any]:
        """获取指标"""
        if model_id:
            return self.metrics.get(model_id, {})
        return self.metrics
```

### 6.2 告警系统

```python
class ModelAlertSystem:
    """模型告警系统"""
    
    def __init__(self, monitor: ModelMonitor):
        self.monitor = monitor
        self.thresholds = {
            "error_rate": 0.1,  # 10% 错误率
            "response_time": 10.0  # 10秒响应时间
        }
    
    def check_alerts(self):
        """检查告警"""
        alerts = []
        
        for model_id, metrics in self.monitor.metrics.items():
            # 检查错误率
            if metrics["total_requests"] > 0:
                error_rate = metrics["failed_requests"] / metrics["total_requests"]
                if error_rate > self.thresholds["error_rate"]:
                    alerts.append({
                        "model_id": model_id,
                        "type": "high_error_rate",
                        "value": error_rate,
                        "threshold": self.thresholds["error_rate"]
                    })
            
            # 检查响应时间
            if metrics["avg_response_time"] > self.thresholds["response_time"]:
                alerts.append({
                    "model_id": model_id,
                    "type": "slow_response",
                    "value": metrics["avg_response_time"],
                    "threshold": self.thresholds["response_time"]
                })
        
        return alerts
```

## 7. 最佳实践

### 7.1 模型选择建议

- **GPT-4**: 复杂任务、高质量要求
- **GPT-3.5-Turbo**: 一般任务、成本敏感
- **Claude**: 长文本处理、对话场景
- **自定义模型**: 特定领域、私有部署

### 7.2 参数调优

- **temperature**: 0.7-0.9 创意内容，0.1-0.3 事实性内容
- **max_tokens**: 根据内容类型调整
- **top_p**: 通常保持 1.0

### 7.3 成本控制

- 使用缓存减少重复调用
- 根据任务复杂度选择模型
- 设置合理的 token 限制
- 监控使用量和成本

### 7.4 错误处理

- 实现重试机制
- 配置故障转移
- 记录错误日志
- 提供降级方案

## 总结

通过模型适配器模式和统一的模型管理器，Autograph.ai 可以灵活支持多种 AI 模型，实现模型的热插拔、负载均衡和故障转移。开发者可以轻松接入新模型，系统可以根据需求自动选择最合适的模型，确保服务的稳定性和成本效益。
