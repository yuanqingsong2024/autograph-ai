"""
AI 适配器单元测试

测试所有 AI 模型适配器的核心功能：
- 文本生成
- 对话生成
- 图片生成（部分模型）
- 错误处理
- 成本计算
- 连接测试
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime

# 导入基础适配器和异常类
from backend.services.ai_adapters.base_adapter import (
    AIModelAdapter,
    AIModelError,
    APIKeyError,
    QuotaExceededError,
    ModelNotFoundError,
    RateLimitError
)


# ==================== 基础适配器测试 ====================

class TestAIModelAdapter:
    """测试基础适配器类的通用功能"""
    
    def test_calculate_cost(self):
        """测试成本计算"""
        from backend.services.ai_adapters.openai_adapter import OpenAIAdapter
        
        adapter = OpenAIAdapter(api_key="test_key", model="gpt-3.5-turbo")
        
        # 测试成本计算
        cost = adapter._calculate_cost(tokens_used=1000, cost_per_1k=0.002)
        assert cost == 0.002
        
        cost = adapter._calculate_cost(tokens_used=5000, cost_per_1k=0.01)
        assert cost == 0.05
        
        cost = adapter._calculate_cost(tokens_used=100, cost_per_1k=0.002)
        assert cost == 0.0002
    
    def test_format_response(self):
        """测试响应格式化"""
        from backend.services.ai_adapters.openai_adapter import OpenAIAdapter
        
        adapter = OpenAIAdapter(api_key="test_key", model="gpt-3.5-turbo")
        
        response = adapter._format_response(
            content="生成的内容",
            tokens_used=1000,
            finish_reason="stop",
            extra_field="extra_value"
        )
        
        # 验证必需字段
        assert response["content"] == "生成的内容"
        assert response["tokens_used"] == 1000
        assert response["model"] == "gpt-3.5-turbo"
        assert response["finish_reason"] == "stop"
        assert "cost" in response
        assert "timestamp" in response
        assert "provider" in response
        
        # 验证额外字段
        assert response["extra_field"] == "extra_value"


# ==================== OpenAI 适配器测试 ====================

class TestOpenAIAdapter:
    """测试 OpenAI 适配器（openai 与 pytest-mock 为可选依赖，缺包时整组跳过）"""

    @pytest.fixture
    def openai_adapter(self):
        """创建 OpenAI 适配器实例"""
        pytest.importorskip("openai")
        pytest.importorskip("pytest_mock")  # 用例依赖 mocker fixture
        from backend.services.ai_adapters.openai_adapter import OpenAIAdapter
        return OpenAIAdapter(api_key="test_api_key", model="gpt-3.5-turbo")
    
    @pytest.mark.asyncio
    async def test_generate_text_success(self, openai_adapter, mocker):
        """测试文本生成 - 成功场景"""
        # Mock OpenAI 响应
        mock_response = MagicMock()
        mock_response.choices = [
            MagicMock(
                message=MagicMock(content="这是生成的内容"),
                finish_reason="stop"
            )
        ]
        mock_response.usage = MagicMock(
            total_tokens=150,
            prompt_tokens=50,
            completion_tokens=100
        )
        
        # Mock client.chat.completions.create (必须是 AsyncMock)
        mocker.patch.object(
            openai_adapter.client.chat.completions,
            'create',
            new=AsyncMock(return_value=mock_response)
        )
        
        result = await openai_adapter.generate_text("测试提示词")
        
        # 验证结果
        assert result["content"] == "这是生成的内容"
        assert result["tokens_used"] == 150
        assert result["input_tokens"] == 50
        assert result["output_tokens"] == 100
        assert result["finish_reason"] == "stop"
        assert result["model"] == "gpt-3.5-turbo"
    
    @pytest.mark.asyncio
    async def test_chat_success(self, openai_adapter, mocker):
        """测试对话生成 - 成功场景"""
        mock_response = MagicMock()
        mock_response.choices = [
            MagicMock(
                message=MagicMock(content="AI 的回复"),
                finish_reason="stop"
            )
        ]
        mock_response.usage = MagicMock(
            total_tokens=200,
            prompt_tokens=100,
            completion_tokens=100
        )
        
        mocker.patch.object(
            openai_adapter.client.chat.completions,
            'create',
            new=AsyncMock(return_value=mock_response)
        )
        
        messages = [
            {"role": "user", "content": "你好"},
            {"role": "assistant", "content": "你好！有什么可以帮助你的？"},
            {"role": "user", "content": "告诉我今天的天气"}
        ]
        
        result = await openai_adapter.chat(messages)
        
        assert result["content"] == "AI 的回复"
        assert result["tokens_used"] == 200
    
    @pytest.mark.asyncio
    async def test_api_key_error(self, openai_adapter, mocker):
        """测试 API 密钥错误"""
        from openai import AuthenticationError
        
        mocker.patch.object(
            openai_adapter.client.chat.completions,
            'create',
            side_effect=AuthenticationError(
                message="Invalid API key",
                response=MagicMock(status_code=401),
                body=None
            )
        )
        
        with pytest.raises(APIKeyError, match="API密钥无效"):
            await openai_adapter.generate_text("测试")
    
    @pytest.mark.asyncio
    async def test_rate_limit_error(self, openai_adapter, mocker):
        """测试速率限制错误"""
        from openai import RateLimitError as OpenAIRateLimitError
        
        mocker.patch.object(
            openai_adapter.client.chat.completions,
            'create',
            side_effect=OpenAIRateLimitError(
                message="Rate limit exceeded",
                response=MagicMock(status_code=429),
                body=None
            )
        )
        
        with pytest.raises(RateLimitError, match="请求超限"):
            await openai_adapter.generate_text("测试")
    
    @pytest.mark.asyncio
    async def test_quota_exceeded_error(self, openai_adapter, mocker):
        """测试配额超限错误"""
        from openai import RateLimitError as OpenAIRateLimitError
        
        mocker.patch.object(
            openai_adapter.client.chat.completions,
            'create',
            side_effect=OpenAIRateLimitError(
                message="You exceeded your current quota",
                response=MagicMock(status_code=429),
                body=None
            )
        )
        
        with pytest.raises(QuotaExceededError, match="配额超限"):
            await openai_adapter.generate_text("测试")
    
    @pytest.mark.asyncio
    async def test_model_not_found_error(self, openai_adapter, mocker):
        """测试模型不存在错误"""
        from openai import NotFoundError
        
        mocker.patch.object(
            openai_adapter.client.chat.completions,
            'create',
            side_effect=NotFoundError(
                message="Model not found",
                response=MagicMock(status_code=404),
                body=None
            )
        )
        
        with pytest.raises(ModelNotFoundError, match="模型不存在"):
            await openai_adapter.generate_text("测试")
    
    def test_get_model_info(self, openai_adapter):
        """测试获取模型信息"""
        info = openai_adapter.get_model_info()
        
        assert info["provider"] == "openai"
        assert info["model"] == "gpt-3.5-turbo"
        assert "max_tokens" in info
        assert "cost_per_1k_tokens" in info
        assert info["supports_streaming"] is True
        assert info["supports_function_calling"] is True
    
    def test_get_model_info_16k(self):
        """测试 16k 模型信息"""
        from backend.services.ai_adapters.openai_adapter import OpenAIAdapter
        
        adapter = OpenAIAdapter(api_key="test", model="gpt-3.5-turbo-16k")
        info = adapter.get_model_info()
        
        assert info["max_tokens"] == 16384
    
    def test_get_model_info_deepseek(self):
        """测试 DeepSeek 模型识别"""
        from backend.services.ai_adapters.openai_adapter import OpenAIAdapter
        
        adapter = OpenAIAdapter(
            api_key="test",
            model="deepseek-chat",
            base_url="https://api.deepseek.com/v1"
        )
        info = adapter.get_model_info()
        
        assert info["provider"] == "deepseek"


# ==================== 智谱 AI 适配器测试 ====================

class TestZhipuAdapter:
    """测试智谱 AI 适配器（zhipuai 为可选依赖，缺包时整组跳过）"""

    @pytest.fixture
    def zhipu_adapter(self):
        """创建智谱 AI 适配器实例"""
        pytest.importorskip("zhipuai")
        from backend.services.ai_adapters.zhipu_adapter import ZhipuAdapter
        return ZhipuAdapter(api_key="test_api_key", model="glm-4")

    def test_get_model_info(self, zhipu_adapter):
        """测试智谱 AI 模型信息"""
        info = zhipu_adapter.get_model_info()

        assert info["provider"] == "zhipu"
        assert "glm" in info["model"]


# ==================== 适配器工厂测试 ====================

class TestAdapterFactory:
    """测试适配器工厂"""
    
    def test_create_openai_adapter(self):
        """测试创建 OpenAI 适配器"""
        from backend.services.ai_adapters.adapter_factory import AdapterFactory
        from backend.services.ai_adapters.openai_adapter import OpenAIAdapter
        
        adapter = AdapterFactory.create(
            provider_key="openai",
            api_key="test_key",
            model_id="gpt-3.5-turbo"
        )
        
        assert isinstance(adapter, OpenAIAdapter)
        assert adapter.model == "gpt-3.5-turbo"
    
    def test_create_qwen_adapter_openai_compatible(self):
        """测试创建通义千问适配器（使用 OpenAI 兼容模式）"""
        from backend.services.ai_adapters.adapter_factory import AdapterFactory
        from backend.services.ai_adapters.openai_adapter import OpenAIAdapter
        
        adapter = AdapterFactory.create(
            provider_key="qwen",
            api_key="test_key",
            model_id="qwen-turbo"
        )
        
        # qwen 在 OPENAI_COMPATIBLE_PROVIDERS 中，使用 OpenAI 适配器
        assert isinstance(adapter, OpenAIAdapter)
    
    def test_create_wenxin_adapter(self):
        """测试创建文心一言适配器"""
        from backend.services.ai_adapters.adapter_factory import AdapterFactory
        from backend.services.ai_adapters.wenxin_adapter import WenxinAdapter
        
        adapter = AdapterFactory.create(
            provider_key="wenxin",
            api_key="test_key",
            secret_key="test_secret",
            model_id="ERNIE-Bot-turbo"  # 使用实际支持的模型名
        )
        
        assert isinstance(adapter, WenxinAdapter)
    
    def test_create_wenxin_adapter_missing_secret_key(self):
        """测试创建文心一言适配器缺少 secret_key"""
        from backend.services.ai_adapters.adapter_factory import AdapterFactory
        
        with pytest.raises(ValueError, match="文心一言需要同时提供"):
            AdapterFactory.create(
                provider_key="wenxin",
                api_key="test_key",
                model_id="ERNIE-Bot-turbo"
            )
    
    def test_create_zhipu_adapter(self):
        """测试创建智谱 AI 适配器（zhipuai 为可选依赖，缺包时跳过）"""
        pytest.importorskip("zhipuai")
        from backend.services.ai_adapters.adapter_factory import AdapterFactory
        from backend.services.ai_adapters.zhipu_adapter import ZhipuAdapter

        adapter = AdapterFactory.create(
            provider_key="zhipu",
            api_key="test_key",
            model_id="glm-4"
        )

        assert isinstance(adapter, ZhipuAdapter)
    
    def test_create_deepseek_adapter(self):
        """测试创建 DeepSeek 适配器（OpenAI 兼容）"""
        from backend.services.ai_adapters.adapter_factory import AdapterFactory
        from backend.services.ai_adapters.openai_adapter import OpenAIAdapter
        
        adapter = AdapterFactory.create(
            provider_key="deepseek",
            api_key="test_key",
            model_id="deepseek-chat"
        )
        
        assert isinstance(adapter, OpenAIAdapter)
    
    def test_create_unknown_adapter_with_base_url(self):
        """测试创建未知适配器但提供 base_url（兜底到 OpenAI 兼容）"""
        from backend.services.ai_adapters.adapter_factory import AdapterFactory
        from backend.services.ai_adapters.openai_adapter import OpenAIAdapter
        
        adapter = AdapterFactory.create(
            provider_key="unknown_provider",
            api_key="test_key",
            model_id="some-model",
            base_url="https://api.custom.com/v1"
        )
        
        assert isinstance(adapter, OpenAIAdapter)
    
    def test_create_unknown_adapter_without_base_url(self):
        """测试创建未知适配器且无 base_url（抛出异常）"""
        from backend.services.ai_adapters.adapter_factory import AdapterFactory
        
        with pytest.raises(ValueError, match="不支持的供应商"):
            AdapterFactory.create(
                provider_key="unknown_provider",
                api_key="test_key",
                model_id="some-model"
            )
    
    def test_is_dual_key_provider(self):
        """测试判断双 key 供应商"""
        from backend.services.ai_adapters.adapter_factory import AdapterFactory
        
        assert AdapterFactory.is_dual_key_provider("wenxin") is True
        assert AdapterFactory.is_dual_key_provider("openai") is False
        assert AdapterFactory.is_dual_key_provider("anthropic") is False
    
    def test_get_default_base_url(self):
        """测试获取默认 base_url"""
        from backend.services.ai_adapters.adapter_factory import AdapterFactory
        
        assert AdapterFactory.get_default_base_url("openai") == "https://api.openai.com/v1"
        assert AdapterFactory.get_default_base_url("anthropic") == "https://api.anthropic.com"
        assert AdapterFactory.get_default_base_url("deepseek") == "https://api.deepseek.com/v1"
        assert AdapterFactory.get_default_base_url("unknown") is None


# ==================== 异常类测试 ====================

class TestExceptions:
    """测试自定义异常类"""
    
    def test_ai_model_error(self):
        """测试 AI 模型错误基类"""
        error = AIModelError("基础错误")
        assert str(error) == "基础错误"
        assert isinstance(error, Exception)
    
    def test_api_key_error(self):
        """测试 API 密钥错误"""
        error = APIKeyError("密钥无效")
        assert str(error) == "密钥无效"
        assert isinstance(error, AIModelError)
    
    def test_quota_exceeded_error(self):
        """测试配额超限错误"""
        error = QuotaExceededError("配额已用完")
        assert str(error) == "配额已用完"
        assert isinstance(error, AIModelError)
    
    def test_model_not_found_error(self):
        """测试模型不存在错误"""
        error = ModelNotFoundError("模型未找到")
        assert str(error) == "模型未找到"
        assert isinstance(error, AIModelError)
    
    def test_rate_limit_error(self):
        """测试速率限制错误"""
        error = RateLimitError("请求过快")
        assert str(error) == "请求过快"
        assert isinstance(error, AIModelError)
