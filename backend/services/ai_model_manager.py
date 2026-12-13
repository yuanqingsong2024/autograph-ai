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
from backend.services.ai_adapters.openai_adapter import OpenAIAdapter
from backend.services.ai_adapters.anthropic_adapter import AnthropicAdapter
from backend.services.ai_adapters.adapter_factory import AdapterFactory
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

        加载策略：
          1. 优先从新 ai_providers + ai_provider_models 表加载（供应商分层架构）
          2. 若新表无数据，则回退到旧 ai_model_configs 表
        """
        try:
            from backend.services.config_manager import config_manager

            # ── 尝试从新供应商表加载 ──────────────────────────────────────
            try:
                from backend.services.ai_provider_service import AIProviderService, AIProvider, AIProviderModel
                provider_service = AIProviderService(db=db, config_manager=config_manager)
                provider_data_list = await provider_service.get_enabled_providers_with_models()

                if provider_data_list:
                    for pdata in provider_data_list:
                        for mdata in pdata["models"]:
                            try:
                                adapter = AdapterFactory.create(
                                    provider_key=pdata["provider_key"],
                                    api_key=pdata["api_key"],
                                    model_id=mdata["model_id"],
                                    base_url=pdata.get("base_url"),
                                    secret_key=pdata.get("secret_key"),
                                )
                                # adapter_name = "provider_key/model_id" 格式，便于唯一标识
                                adapter_name = f"{pdata['provider_key']}/{mdata['model_id']}"
                                await self.register_adapter(adapter_name, adapter, skip_test=True)
                                logger.info("✅ 已加载模型: %s (%s)", mdata["display_name"], adapter_name)

                                if mdata.get("is_default") and not self.default_model:
                                    self.default_model = adapter_name
                                    logger.info("✅ 默认模型: %s", adapter_name)
                            except Exception as e:
                                logger.error("⚠️  加载模型 %s/%s 失败: %s", pdata["provider_key"], mdata["model_id"], e)

                    # 若没有明确的默认模型，取第一个
                    if not self.default_model and self.adapters:
                        self.default_model = list(self.adapters.keys())[0]
                        logger.info("✅ 默认模型（自动选取）: %s", self.default_model)

                    logger.info("✅ 从新供应商表加载完成，共 %d 个适配器", len(self.adapters))
                    return

            except Exception as e:
                logger.warning("⚠️  从新供应商表加载失败，将尝试旧表: %s", e)

            # ── 回退：从旧 ai_model_configs 表加载 ───────────────────────
            from backend.services.ai_model_service import AIModelConfig
            result = await db.execute(
                select(AIModelConfig)
                .where(AIModelConfig.is_enabled == True)
                .order_by(AIModelConfig.is_default.desc())
            )
            models = result.scalars().all()

            if not models:
                logger.warning("数据库中没有启用的AI模型配置")
                return

            for model in models:
                try:
                    api_key = config_manager.decrypt_api_key(model.api_key)
                    secret_key = (
                        config_manager.decrypt_api_key(model.secret_key)
                        if model.secret_key else None
                    )
                    adapter = AdapterFactory.create(
                        provider_key=model.provider,
                        api_key=api_key,
                        model_id=model.model_type,
                        base_url=model.base_url,
                        secret_key=secret_key,
                    )
                    await self.register_adapter(model.model_name, adapter, skip_test=True)
                    logger.info("✅ 已加载模型(旧表): %s (%s)", model.display_name, model.model_name)

                    if model.is_default:
                        self.default_model = model.model_name
                        logger.info("✅ 默认模型: %s", model.model_name)
                except Exception as e:
                    logger.error("⚠️  加载模型 %s 失败: %s", model.model_name, e)

            if not self.default_model and self.adapters:
                self.default_model = list(self.adapters.keys())[0]
                logger.info("✅ 默认模型（自动选取）: %s", self.default_model)

        except Exception as e:
            logger.error("从数据库加载模型配置失败: %s", e)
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
    
    def has_available_model(self) -> bool:
        """是否有可用 AI 模型（供路由做 503 预检）。

        与 ContentGenerator.has_available_model 同语义：适配器字典非空即认为
        有可用模型。路由（如 geo.py GEO AI 优化）用它判定「未配置 AI 模型」，
        若缺失该方法会在调用点抛 AttributeError，被路由的 except 吞掉 →
        503 守卫永不触发，退化成下游莫名其妙的失败。
        """
        return bool(self.adapters)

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
            # BE-R1-1：缺默认模型时给可读中文原因（缺什么 + 去哪配），不再抛
            # 「未配置任何AI模型」这种无指引文案。区分两种空态：
            #   ① 全站一个适配器都没有 → 供应商/key/模型都没配
            #   ② 有适配器但没定默认 → 仅缺「设为默认」这一步
            if not self.adapters:
                raise AIModelError(
                    "尚未配置可用的 AI 模型：请到 设置 → AI 模型 添加供应商"
                    "（填写 API Key）并至少添加一个模型后重试"
                )
            raise AIModelError(
                "已配置 AI 模型但未设置默认模型：请到 设置 → AI 模型 选择一个模型"
                "并设为默认模型后重试"
            )
        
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
        await self.ensure_ready()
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
    
    async def generate_image(
        self,
        prompt: str,
        size: str = "1024x1024",
        quality: str = "standard",
        n: int = 1,
        model: Optional[str] = None,
        user_id: Optional[int] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        生成图片
        
        Args:
            prompt: 图片描述提示词
            size: 图片尺寸
            quality: 图片质量
            n: 生成数量
            model: 模型名称
            user_id: 用户ID，用于记录使用情况
            **kwargs: 其他参数
        """
        await self.ensure_ready()
        adapter = self.get_adapter(model)
        result = await adapter.generate_image(
            prompt=prompt,
            size=size,
            quality=quality,
            n=n,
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
                    request_type="generate_image",
                    prompt_tokens=0,
                    completion_tokens=n, # 以张数计算
                    cost=result.get("cost", 0.0), # 如果适配器计算了成本
                    status="success"
                )
            except Exception as e:
                logger.error(f"记录图片生成使用情况失败: {str(e)}")
                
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
        await self.ensure_ready()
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

    async def ensure_ready(self) -> None:
        """确保「按用户取默认模型」的可靠路径可用（BE-R1-1）。

        **为什么必须有这一步**：`initialize()` 有 `_initialized` 早退守卫，
        应用启动时若 DB 还没有模型配置（线上三表 0 行的真实空态），单例就会以
        「0 个适配器」定形。用户在【设置 → AI 模型】添加供应商 + Key + 模型后，
        DB 里有数据了，但**进程内单例永远不再读 DB** ⇒ 业务链路持续报
        「未配置任何AI模型」，且重启才生效 —— 这正是走查里「配了也没用」的根因。

        本方法在**每次业务调用前**兜底：单例当前没有任何可用模型时，主动从 DB
        重新加载一次（新表 ai_providers + ai_provider_models 优先，回退旧表）。
        ⛔ 不做「返回固定模型」之类的假成功：DB 仍为空时依旧取不到，报错可读。

        幂等：已有默认模型且适配器非空 ⇒ 直接返回，不重复查库。
        """
        if self.default_model and self.adapters:
            return
        try:
            from backend.core.database import AsyncSessionLocal

            async with AsyncSessionLocal() as db:
                await self._load_from_database(db)
            self._initialized = True
            if self.default_model:
                logger.info("✅ 业务调用触发从 DB 补加载模型配置，默认模型: %s", self.default_model)
            else:
                logger.warning("⚠️  业务调用触发从 DB 补加载，但 DB 中仍无可用模型配置")
        except Exception as exc:  # noqa: BLE001 — 补加载失败不改变既有行为，仅留痕
            logger.warning("⚠️  从 DB 补加载模型配置失败（继续按现有配置执行）: %s", exc)
    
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
            logger.error(f"模型测试失败: {str(e)}")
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
