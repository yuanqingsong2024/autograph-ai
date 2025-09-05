#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
AI模型管理模块

提供多AI模型集成和管理功能，包括：
- 多AI提供商支持（OpenAI、Claude、DeepSeek、千问等）
- 模型健康检查和故障转移
- 负载均衡和优先级管理
- 统一的API接口
"""

import asyncio
import json
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional, Any, Tuple
import openai
import anthropic
import requests
from datetime import datetime, timedelta

class AIProvider(Enum):
    """AI提供商枚举"""
    OPENAI = "openai"
    CLAUDE = "claude"
    DEEPSEEK = "deepseek"
    QWEN = "qwen"
    ZHIPU = "zhipu"
    MOCK = "mock"  # 用于测试

@dataclass
class ModelConfig:
    """模型配置"""
    provider: AIProvider
    model_name: str
    api_key: str
    base_url: Optional[str] = None
    max_tokens: int = 2000
    temperature: float = 0.7
    priority: int = 1  # 优先级，数字越大优先级越高
    max_retries: int = 3
    timeout: int = 30
    rate_limit: int = 60  # 每分钟请求限制
    enabled: bool = True

@dataclass
class GenerationRequest:
    """生成请求"""
    prompt: str
    system_prompt: Optional[str] = None
    max_tokens: Optional[int] = None
    temperature: Optional[float] = None
    top_p: Optional[float] = None
    frequency_penalty: Optional[float] = None
    presence_penalty: Optional[float] = None
    stop: Optional[List[str]] = None
    user_id: Optional[str] = None

@dataclass
class GenerationResponse:
    """生成响应"""
    content: str
    provider: AIProvider
    model_name: str
    tokens_used: int
    cost: float
    response_time: float
    success: bool
    error_message: Optional[str] = None
    metadata: Optional[Dict] = None

class BaseAIModel(ABC):
    """AI模型基类"""
    
    def __init__(self, config: ModelConfig):
        self.config = config
        self.provider = config.provider
        self.model_name = config.model_name
        self.last_health_check = None
        self.health_status = True
        self.request_count = 0
        self.last_request_time = None
        self.error_count = 0
        self.total_tokens_used = 0
        self.total_cost = 0.0
    
    @abstractmethod
    async def generate_content(self, request: GenerationRequest) -> GenerationResponse:
        """生成内容"""
        pass
    
    @abstractmethod
    async def health_check(self) -> bool:
        """健康检查"""
        pass
    
    def can_handle_request(self) -> bool:
        """检查是否可以处理请求（考虑速率限制）"""
        if not self.config.enabled or not self.health_status:
            return False
        
        # 检查速率限制
        if self.last_request_time:
            time_since_last = time.time() - self.last_request_time
            if time_since_last < 60 / self.config.rate_limit:
                return False
        
        return True
    
    def update_stats(self, response: GenerationResponse):
        """更新统计信息"""
        self.request_count += 1
        self.last_request_time = time.time()
        self.total_tokens_used += response.tokens_used
        self.total_cost += response.cost
        
        if not response.success:
            self.error_count += 1
    
    def get_stats(self) -> Dict:
        """获取统计信息"""
        return {
            "provider": self.provider.value,
            "model_name": self.model_name,
            "request_count": self.request_count,
            "error_count": self.error_count,
            "error_rate": self.error_count / max(self.request_count, 1),
            "total_tokens_used": self.total_tokens_used,
            "total_cost": self.total_cost,
            "health_status": self.health_status,
            "last_health_check": self.last_health_check
        }

class OpenAIModel(BaseAIModel):
    """OpenAI模型实现"""
    
    def __init__(self, config: ModelConfig):
        super().__init__(config)
        self.client = openai.OpenAI(
            api_key=config.api_key,
            base_url=config.base_url
        )
    
    async def generate_content(self, request: GenerationRequest) -> GenerationResponse:
        start_time = time.time()
        
        try:
            messages = []
            if request.system_prompt:
                messages.append({"role": "system", "content": request.system_prompt})
            messages.append({"role": "user", "content": request.prompt})
            
            response = await asyncio.to_thread(
                self.client.chat.completions.create,
                model=self.model_name,
                messages=messages,
                max_tokens=request.max_tokens or self.config.max_tokens,
                temperature=request.temperature or self.config.temperature,
                top_p=request.top_p,
                frequency_penalty=request.frequency_penalty,
                presence_penalty=request.presence_penalty,
                stop=request.stop,
                user=request.user_id
            )
            
            content = response.choices[0].message.content
            tokens_used = response.usage.total_tokens
            cost = self._calculate_cost(tokens_used)
            response_time = time.time() - start_time
            
            result = GenerationResponse(
                content=content,
                provider=self.provider,
                model_name=self.model_name,
                tokens_used=tokens_used,
                cost=cost,
                response_time=response_time,
                success=True,
                metadata={"finish_reason": response.choices[0].finish_reason}
            )
            
            self.update_stats(result)
            return result
            
        except Exception as e:
            response_time = time.time() - start_time
            result = GenerationResponse(
                content="",
                provider=self.provider,
                model_name=self.model_name,
                tokens_used=0,
                cost=0.0,
                response_time=response_time,
                success=False,
                error_message=str(e)
            )
            
            self.update_stats(result)
            self.health_status = False
            raise e
    
    async def health_check(self) -> bool:
        try:
            response = await asyncio.to_thread(
                self.client.chat.completions.create,
                model=self.model_name,
                messages=[{"role": "user", "content": "Hello"}],
                max_tokens=5
            )
            
            self.health_status = True
            self.last_health_check = datetime.now()
            return True
            
        except Exception as e:
            print(f"OpenAI健康检查失败: {e}")
            self.health_status = False
            self.last_health_check = datetime.now()
            return False
    
    def _calculate_cost(self, tokens: int) -> float:
        """计算成本（基于token数量）"""
        # 这里需要根据实际的定价来计算
        # 示例：GPT-4的定价
        if "gpt-4" in self.model_name.lower():
            return tokens * 0.00003  # $0.03 per 1K tokens
        elif "gpt-3.5" in self.model_name.lower():
            return tokens * 0.000002  # $0.002 per 1K tokens
        else:
            return tokens * 0.00001  # 默认价格

class ClaudeModel(BaseAIModel):
    """Claude模型实现"""
    
    def __init__(self, config: ModelConfig):
        super().__init__(config)
        self.client = anthropic.Anthropic(api_key=config.api_key)
    
    async def generate_content(self, request: GenerationRequest) -> GenerationResponse:
        start_time = time.time()
        
        try:
            response = await asyncio.to_thread(
                self.client.messages.create,
                model=self.model_name,
                max_tokens=request.max_tokens or self.config.max_tokens,
                temperature=request.temperature or self.config.temperature,
                system=request.system_prompt or "",
                messages=[{"role": "user", "content": request.prompt}]
            )
            
            content = response.content[0].text
            tokens_used = response.usage.input_tokens + response.usage.output_tokens
            cost = self._calculate_cost(tokens_used)
            response_time = time.time() - start_time
            
            result = GenerationResponse(
                content=content,
                provider=self.provider,
                model_name=self.model_name,
                tokens_used=tokens_used,
                cost=cost,
                response_time=response_time,
                success=True,
                metadata={"stop_reason": response.stop_reason}
            )
            
            self.update_stats(result)
            return result
            
        except Exception as e:
            response_time = time.time() - start_time
            result = GenerationResponse(
                content="",
                provider=self.provider,
                model_name=self.model_name,
                tokens_used=0,
                cost=0.0,
                response_time=response_time,
                success=False,
                error_message=str(e)
            )
            
            self.update_stats(result)
            self.health_status = False
            raise e
    
    async def health_check(self) -> bool:
        try:
            response = await asyncio.to_thread(
                self.client.messages.create,
                model=self.model_name,
                max_tokens=5,
                messages=[{"role": "user", "content": "Hello"}]
            )
            
            self.health_status = True
            self.last_health_check = datetime.now()
            return True
            
        except Exception as e:
            print(f"Claude健康检查失败: {e}")
            self.health_status = False
            self.last_health_check = datetime.now()
            return False
    
    def _calculate_cost(self, tokens: int) -> float:
        """计算成本"""
        # Claude的定价
        if "claude-3" in self.model_name.lower():
            return tokens * 0.000015  # 示例价格
        else:
            return tokens * 0.00001

class MockModel(BaseAIModel):
    """模拟模型（用于测试）"""
    
    def __init__(self, config: ModelConfig):
        super().__init__(config)
    
    async def generate_content(self, request: GenerationRequest) -> GenerationResponse:
        start_time = time.time()
        
        # 模拟处理时间
        await asyncio.sleep(0.5)
        
        # 生成模拟内容
        content = f"这是由{self.model_name}生成的模拟内容。\n\n基于提示：{request.prompt[:100]}..."
        
        if request.system_prompt:
            content += f"\n\n系统提示：{request.system_prompt[:50]}..."
        
        tokens_used = len(content) // 4  # 粗略估算
        cost = 0.0  # 模拟模型无成本
        response_time = time.time() - start_time
        
        result = GenerationResponse(
            content=content,
            provider=self.provider,
            model_name=self.model_name,
            tokens_used=tokens_used,
            cost=cost,
            response_time=response_time,
            success=True,
            metadata={"mock": True}
        )
        
        self.update_stats(result)
        return result
    
    async def health_check(self) -> bool:
        self.health_status = True
        self.last_health_check = datetime.now()
        return True

class AIModelManager:
    """AI模型管理器"""
    
    def __init__(self):
        self.models: Dict[str, BaseAIModel] = {}
        self.fallback_order: List[str] = []
        self.load_balancing_enabled = True
        self.health_check_interval = 300  # 5分钟
        self.last_health_check = None
    
    def register_model(self, model_id: str, model: BaseAIModel):
        """注册模型"""
        self.models[model_id] = model
        self._update_fallback_order()
        print(f"已注册模型: {model_id} ({model.provider.value}/{model.model_name})")
    
    def remove_model(self, model_id: str):
        """移除模型"""
        if model_id in self.models:
            del self.models[model_id]
            self._update_fallback_order()
            print(f"已移除模型: {model_id}")
    
    def get_model(self, model_id: str) -> Optional[BaseAIModel]:
        """获取指定模型"""
        return self.models.get(model_id)
    
    def get_available_models(self) -> List[str]:
        """获取可用模型列表"""
        return [mid for mid, model in self.models.items() if model.can_handle_request()]
    
    async def generate_with_fallback(self, request: GenerationRequest, 
                                   preferred_model: Optional[str] = None) -> GenerationResponse:
        """使用故障转移机制生成内容"""
        # 定期健康检查
        await self._periodic_health_check()
        
        # 确定尝试顺序
        if preferred_model and preferred_model in self.models:
            try_order = [preferred_model] + [mid for mid in self.fallback_order if mid != preferred_model]
        else:
            try_order = self.fallback_order.copy()
        
        last_error = None
        
        for model_id in try_order:
            model = self.models.get(model_id)
            if not model or not model.can_handle_request():
                continue
            
            try:
                print(f"尝试使用模型: {model_id}")
                response = await model.generate_content(request)
                print(f"模型 {model_id} 生成成功")
                return response
                
            except Exception as e:
                print(f"模型 {model_id} 失败: {e}")
                last_error = e
                continue
        
        # 所有模型都失败
        raise Exception(f"所有AI模型都不可用。最后错误: {last_error}")
    
    async def batch_generate(self, requests: List[GenerationRequest], 
                           max_concurrent: int = 3) -> List[GenerationResponse]:
        """批量生成内容"""
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def generate_single(request):
            async with semaphore:
                return await self.generate_with_fallback(request)
        
        tasks = [generate_single(req) for req in requests]
        return await asyncio.gather(*tasks, return_exceptions=True)
    
    def get_stats(self) -> Dict:
        """获取所有模型的统计信息"""
        stats = {
            "total_models": len(self.models),
            "available_models": len(self.get_available_models()),
            "models": {}
        }
        
        for model_id, model in self.models.items():
            stats["models"][model_id] = model.get_stats()
        
        return stats
    
    def _update_fallback_order(self):
        """更新故障转移顺序（按优先级排序）"""
        self.fallback_order = sorted(
            self.models.keys(),
            key=lambda mid: self.models[mid].config.priority,
            reverse=True
        )
    
    async def _periodic_health_check(self):
        """定期健康检查"""
        now = datetime.now()
        if (self.last_health_check is None or 
            (now - self.last_health_check).seconds > self.health_check_interval):
            
            print("执行定期健康检查...")
            tasks = []
            for model_id, model in self.models.items():
                tasks.append(model.health_check())
            
            await asyncio.gather(*tasks, return_exceptions=True)
            self.last_health_check = now
            print("健康检查完成")

def create_model_from_config(config: ModelConfig) -> BaseAIModel:
    """根据配置创建模型实例"""
    if config.provider == AIProvider.OPENAI:
        return OpenAIModel(config)
    elif config.provider == AIProvider.CLAUDE:
        return ClaudeModel(config)
    elif config.provider == AIProvider.MOCK:
        return MockModel(config)
    else:
        raise ValueError(f"不支持的AI提供商: {config.provider}")

def load_models_from_env() -> AIModelManager:
    """从环境变量加载模型配置"""
    import os
    
    manager = AIModelManager()
    
    # OpenAI模型
    openai_key = os.getenv('OPENAI_API_KEY')
    if openai_key:
        config = ModelConfig(
            provider=AIProvider.OPENAI,
            model_name=os.getenv('OPENAI_MODEL', 'gpt-3.5-turbo'),
            api_key=openai_key,
            base_url=os.getenv('OPENAI_BASE_URL'),
            priority=3
        )
        model = create_model_from_config(config)
        manager.register_model('openai_primary', model)
    
    # Claude模型
    claude_key = os.getenv('CLAUDE_API_KEY')
    if claude_key:
        config = ModelConfig(
            provider=AIProvider.CLAUDE,
            model_name=os.getenv('CLAUDE_MODEL', 'claude-3-sonnet-20240229'),
            api_key=claude_key,
            priority=2
        )
        model = create_model_from_config(config)
        manager.register_model('claude_primary', model)
    
    # 如果没有配置任何真实模型，添加模拟模型
    if not manager.models:
        config = ModelConfig(
            provider=AIProvider.MOCK,
            model_name='mock-model',
            api_key='mock',
            priority=1
        )
        model = create_model_from_config(config)
        manager.register_model('mock_fallback', model)
        print("⚠️ 未配置真实AI模型，使用模拟模型")
    
    return manager

# 测试函数
async def test_ai_models():
    """测试AI模型管理器"""
    print("=== AI模型管理器测试 ===")
    
    # 创建管理器
    manager = load_models_from_env()
    
    # 显示已注册的模型
    print(f"已注册模型: {list(manager.models.keys())}")
    print(f"故障转移顺序: {manager.fallback_order}")
    
    # 测试生成
    request = GenerationRequest(
        prompt="请写一段关于人工智能的简短介绍",
        system_prompt="你是一个专业的技术写作助手",
        max_tokens=200
    )
    
    try:
        response = await manager.generate_with_fallback(request)
        print(f"\n生成成功:")
        print(f"提供商: {response.provider.value}")
        print(f"模型: {response.model_name}")
        print(f"内容: {response.content[:200]}...")
        print(f"Token使用: {response.tokens_used}")
        print(f"成本: ${response.cost:.4f}")
        print(f"响应时间: {response.response_time:.2f}秒")
    except Exception as e:
        print(f"生成失败: {e}")
    
    # 显示统计信息
    stats = manager.get_stats()
    print(f"\n=== 统计信息 ===")
    print(f"总模型数: {stats['total_models']}")
    print(f"可用模型数: {stats['available_models']}")
    
    for model_id, model_stats in stats['models'].items():
        print(f"\n模型 {model_id}:")
        print(f"  请求次数: {model_stats['request_count']}")
        print(f"  错误次数: {model_stats['error_count']}")
        print(f"  健康状态: {model_stats['health_status']}")

if __name__ == "__main__":
    asyncio.run(test_ai_models())