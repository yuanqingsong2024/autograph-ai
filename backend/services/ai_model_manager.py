"""
AI 模型管理器
统一管理多个 AI 模型适配器
"""
from typing import Dict, List, Any, Optional
import os
from dotenv import load_dotenv
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import logging

from backend.services.ai_adapters.base_adapter import AIModelAdapter, AIModelError
from backend.services.ai_adapters.qwen_adapter import QwenAdapter
from backend.services.ai_adapters.wenxin_adapter import WenxinAdapter
from backend.services.usage_tracker import get_usage_tracker

load_dotenv()
logger = logging.getLogger(__name__)


class AIModelManager:
    """AI 模型管理器"""
    
    def __init__(self):
        self.adapters: Dict[str, AIModelAdapter] = {}
        self.default_model: Optional[str] = None
        self._initialized = False
        self._db_initialized = False
    
    async def initialize(self, db: Optional[AsyncSession] = None):
        """
        初始化模型管理器
        优先从数据库加载配置，如果数据库不可用则从环境变量加载
        
        Args:
            db: 数据库会话（可选）
        """
        if self._initialized:
            return
        
        # 尝试从数据库加载配置
        if db is not None:
            try:
                await self._load_from_database(db)
                self._db_initialized = True
                logger.info("✅ 从数据库加载AI模型配置")
            except Exception as e:
                logger.warning(f"⚠️  从数据库加载配置失败，将使用环境变量: {str(e)}")
                await self._load_from_env()
        else:
            # 从环境变量加载
            await self._load_from_env()
        
        self._initialized = True
    
    async def _load_from_database(self, db: AsyncSession):
        """
        从数据库加载模型配置
        
        Args:
            db: 数据库会话
        """
        try:
            # 导入必要的模块
            from backend.services.ai_model_service import AIModelConfig
            from backend.services.config_manager import config_manager
            
            # 查询所有启用的模型
            result = await db.execute(
                select(AIModelConfig)
                .where(AIModelConfig.is_enabled == True)
                .order_by(AIModelConfig.is_default.desc())
            )
            models = result.scalars().all()
            
            if not models:
                logger.warning("数据库中没有启用的AI模型配置")
                return
            
            # 加载每个模型
            for model in models:
                try:
                    # 解密API密钥
                    api_key = config_manager.decrypt_api_key(model.api_key)
                    secret_key = None
                    if model.secret_key:
                        secret_key = config_manager.decrypt_api_key(model.secret_key)
                    
                    # 创建适配器
                    adapter = None
                    if model.provider == 'qwen':
                        adapter = QwenAdapter(api_key, model.model_type)
                    elif model.provider == 'wenxin':
                        if secret_key:
                            adapter = WenxinAdapter(api_key, secret_key, model.model_type)
                    
                    # 注册适配器
                    if adapter:
                        await self.register_adapter(model.model_name, adapter)
                        logger.info(f"✅ 已加载模型: {model.display_name} ({model.model_name})")
                        
                        # 设置默认模型
                        if model.is_default:
                            self.default_model = model.model_name
                            logger.info(f"✅ 默认模型: {model.model_name}")
                
                except Exception as e:
                    logger.error(f"⚠️  加载模型 {model.model_name} 失败: {str(e)}")
            
            # 如果没有设置默认模型，使用第一个可用的
            if not self.default_model and self.adapters:
                self.default_model = list(self.adapters.keys())[0]
                logger.info(f"✅ 默认模型: {self.default_model}")
        
        except Exception as e:
            logger.error(f"从数据库加载模型配置失败: {str(e)}")
            raise
    
    async def _load_from_env(self):
        """从环境变量加载模型配置"""
        # 加载通义千问
        qwen_api_key = os.getenv('DASHSCOPE_API_KEY')
        qwen_model = os.getenv('DASHSCOPE_MODEL', 'qwen-turbo')
        
        if qwen_api_key:
            try:
                adapter = QwenAdapter(qwen_api_key, qwen_model)
                await self.register_adapter('qwen', adapter)
                logger.info(f"✅ 通义千问已加载: {qwen_model}")
            except Exception as e:
                logger.warning(f"⚠️  通义千问加载失败: {str(e)}")
        
        # 加载文心一言
        wenxin_api_key = os.getenv('WENXIN_API_KEY')
        wenxin_secret_key = os.getenv('WENXIN_SECRET_KEY')
        wenxin_model = os.getenv('WENXIN_MODEL', 'ERNIE-Bot-turbo')
        
        if wenxin_api_key and wenxin_secret_key:
            try:
                adapter = WenxinAdapter(wenxin_api_key, wenxin_secret_key, wenxin_model)
                await self.register_adapter('wenxin', adapter)
                logger.info(f"✅ 文心一言已加载: {wenxin_model}")
            except Exception as e:
                logger.warning(f"⚠️  文心一言加载失败: {str(e)}")
        
        # 设置默认模型
        default_model = os.getenv('DEFAULT_AI_MODEL', 'qwen')
        if default_model in self.adapters:
            self.default_model = default_model
            logger.info(f"✅ 默认模型: {default_model}")
        elif self.adapters:
            # 使用第一个可用的模型
            self.default_model = list(self.adapters.keys())[0]
            logger.info(f"✅ 默认模型: {self.default_model}")
    
    async def register_adapter(
        self,
        name: str,
        adapter: AIModelAdapter,
        skip_test: bool = False
    ):
        """
        注册适配器
        
        Args:
            name: 适配器名称
            adapter: 适配器实例
            skip_test: 是否跳过连接测试（用于批量加载）
        """
        # 测试连接
        if not skip_test:
            if not await adapter.test_connection():
                raise AIModelError(f"适配器 {name} 连接测试失败")
        
        self.adapters[name] = adapter
        logger.info(f"成功注册适配器: {name}")
    
    def unregister_adapter(self, name: str):
        """
        注销适配器
        
        Args:
            name: 适配器名称
        """
        if name in self.adapters:
            del self.adapters[name]
            logger.info(f"成功注销适配器: {name}")
            
            # 如果注销的是默认模型，清除默认模型设置
            if self.default_model == name:
                self.default_model = None
                # 如果还有其他模型，设置第一个为默认
                if self.adapters:
                    self.default_model = list(self.adapters.keys())[0]
                    logger.info(f"默认模型已更改为: {self.default_model}")
    
    def get_adapter(self, model: Optional[str] = None) -> AIModelAdapter:
        """
        获取适配器
        
        Args:
            model: 模型名称，如果为None则使用默认模型
        
        Returns:
            AIModelAdapter实例
        """
        model = model or self.default_model
        
        if not model:
            raise AIModelError("未配置任何AI模型")
        
        adapter = self.adapters.get(model)
        if not adapter:
            raise AIModelError(f"模型 {model} 不存在")
        
        return adapter
    
    async def generate_text(
        self,
        prompt: str,
        model: Optional[str] = None,
        max_tokens: int = 2000,
        temperature: float = 0.7,
        user_id: Optional[int] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        生成文本
        
        Args:
            prompt: 输入提示词
            model: 模型名称
            max_tokens: 最大生成token数
            temperature: 温度参数
            **kwargs: 其他参数
        
        Returns:
            生成结果
        """
        adapter = self.get_adapter(model)
        result = await adapter.generate_text(
            prompt=prompt,
            max_tokens=max_tokens,
            temperature=temperature,
            **kwargs
        )
        
        # 记录使用情况
        if user_id:
            try:
                tracker = get_usage_tracker()
                await tracker.record_usage(
                    user_id=user_id,
                    provider=result.get("provider", "unknown"),
                    model=result.get("model", model or self.default_model or "unknown"),
                    request_type="generate_text",
                    prompt_tokens=result.get("tokens_used", 0) // 2, # 估算
                    completion_tokens=result.get("tokens_used", 0) // 2, # 估算
                    cost=result.get("cost", 0.0),
                    status="success"
                )
            except Exception as e:
                logger.error(f"记录使用情况失败: {str(e)}")
                
        return result
    
    async def chat(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        max_tokens: int = 2000,
        temperature: float = 0.7,
        user_id: Optional[int] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        对话生成
        
        Args:
            messages: 对话消息列表
            model: 模型名称
            max_tokens: 最大生成token数
            temperature: 温度参数
            **kwargs: 其他参数
        
        Returns:
            生成结果
        """
        adapter = self.get_adapter(model)
        result = await adapter.chat(
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
            **kwargs
        )
        
        # 记录使用情况
        if user_id:
            try:
                tracker = get_usage_tracker()
                await tracker.record_usage(
                    user_id=user_id,
                    provider=result.get("provider", "unknown"),
                    model=result.get("model", model or self.default_model or "unknown"),
                    request_type="chat",
                    prompt_tokens=result.get("tokens_used", 0) // 2, # 估算
                    completion_tokens=result.get("tokens_used", 0) // 2, # 估算
                    cost=result.get("cost", 0.0),
                    status="success"
                )
            except Exception as e:
                logger.error(f"记录使用情况失败: {str(e)}")
                
        return result
    
    def get_available_models(self) -> List[Dict[str, Any]]:
        """
        获取所有可用模型列表
        
        Returns:
            模型列表
        """
        models = []
        
        for name, adapter in self.adapters.items():
            model_info = adapter.get_model_info()
            model_info['adapter_name'] = name
            model_info['is_default'] = (name == self.default_model)
            model_info['is_available'] = True
            models.append(model_info)
        
        return models
    
    def get_model_info(self, model: Optional[str] = None) -> Dict[str, Any]:
        """
        获取模型信息
        
        Args:
            model: 模型名称
        
        Returns:
            模型信息
        """
        adapter = self.get_adapter(model)
        return adapter.get_model_info()
    
    def set_default_model(self, model: str):
        """
        设置默认模型
        
        Args:
            model: 模型名称
        """
        if model not in self.adapters:
            raise AIModelError(f"模型 {model} 不存在")
        
        self.default_model = model
        logger.info(f"默认模型已设置为: {model}")
    
    async def reload_from_database(self, db: AsyncSession):
        """
        从数据库重新加载模型配置
        用于配置更新后刷新模型管理器
        
        Args:
            db: 数据库会话
        """
        # 清空现有适配器
        self.adapters.clear()
        self.default_model = None
        
        # 重新加载
        await self._load_from_database(db)
        logger.info("已从数据库重新加载模型配置")
    
    async def test_model(self, model: str) -> bool:
        """
        测试模型连接
        
        Args:
            model: 模型名称
        
        Returns:
            True if successful, False otherwise
        """
        try:
            adapter = self.get_adapter(model)
            return await adapter.test_connection()
        except Exception as e:
            print(f"模型测试失败: {str(e)}")
            return False


# 全局单例
_model_manager: Optional[AIModelManager] = None


def get_model_manager() -> AIModelManager:
    """
    获取模型管理器单例
    
    Returns:
        AIModelManager实例
    """
    global _model_manager
    
    if _model_manager is None:
        _model_manager = AIModelManager()
    
    return _model_manager


async def initialize_model_manager(db: Optional[AsyncSession] = None):
    """
    初始化模型管理器
    应该在应用启动时调用
    
    Args:
        db: 数据库会话（可选）
    """
    manager = get_model_manager()
    await manager.initialize(db)
    return manager
