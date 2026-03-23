"""
AI模型配置服务
负责AI模型配置的CRUD操作
"""
from typing import List, Dict, Any, Optional
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete, and_
from sqlalchemy.exc import IntegrityError
import logging

from backend.core.database import Base
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, Float
from backend.services.config_manager import ConfigManager
from backend.services.ai_model_manager import AIModelManager
from backend.services.ai_adapters.base_adapter import AIModelError
from backend.services.ai_adapters.qwen_adapter import QwenAdapter
from backend.services.ai_adapters.wenxin_adapter import WenxinAdapter
from backend.services.ai_adapters.openai_adapter import OpenAIAdapter
from backend.services.ai_adapters.anthropic_adapter import AnthropicAdapter

logger = logging.getLogger(__name__)


# AI模型配置数据模型
class AIModelConfig(Base):
    """AI模型配置表"""
    __tablename__ = 'ai_model_configs'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # 模型标识
    model_name = Column(String(100), unique=True, nullable=False, index=True)
    display_name = Column(String(200), nullable=False)
    provider = Column(String(50), nullable=False, index=True)
    
    # API配置
    api_key = Column(Text, nullable=False)
    secret_key = Column(Text, nullable=True)
    base_url = Column(String(500), nullable=True)
    
    # 模型参数
    model_type = Column(String(50), nullable=False)
    max_tokens = Column(Integer, default=2000)
    temperature = Column(Float, default=0.7)
    
    # 成本配置
    cost_per_1k_tokens = Column(Float, default=0.0)
    
    # 状态管理
    is_default = Column(Boolean, default=False, index=True)
    is_enabled = Column(Boolean, default=True, index=True)
    is_available = Column(Boolean, default=True)
    
    # 使用统计
    total_requests = Column(Integer, default=0)
    total_tokens = Column(Integer, default=0)
    total_cost = Column(Float, default=0.0)
    last_used_at = Column(DateTime, nullable=True)
    
    # 系统字段
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class AIModelService:
    """AI模型配置服务"""
    
    def __init__(
        self,
        db: AsyncSession,
        config_manager: ConfigManager,
        model_manager: AIModelManager
    ):
        """
        初始化AI模型服务
        
        Args:
            db: 数据库会话
            config_manager: 配置管理器（用于加密）
            model_manager: 模型管理器（用于注册/注销适配器）
        """
        self.db = db
        self.config_manager = config_manager
        self.model_manager = model_manager
    
    async def create_model(self, config_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        创建AI模型配置
        
        Args:
            config_data: 模型配置数据
            
        Returns:
            创建的模型配置
            
        Raises:
            ValueError: 验证失败
            IntegrityError: 模型名称已存在
        """
        try:
            # 1. 验证必填字段
            required_fields = ['model_name', 'display_name', 'provider', 'api_key', 'model_type']
            for field in required_fields:
                if field not in config_data or not config_data[field]:
                    raise ValueError(f"缺少必填字段: {field}")
            
            # 2. 验证provider值
            # 国内主流提供商 + 国际提供商 + 自定义
            valid_providers = [
                'qwen', 'wenxin', 'zhipu', 'deepseek', 'moonshot', 'baichuan', 'minimax',  # 国内
                'openai', 'anthropic', 'google', 'meta', 'mistral', 'cohere',  # 国际
                'custom'  # 自定义
            ]
            if config_data['provider'] not in valid_providers:
                raise ValueError(f"无效的provider值: {config_data['provider']}")
            
            # 3. 加密API密钥
            encrypted_api_key = self.config_manager.encrypt_api_key(config_data['api_key'])
            encrypted_secret_key = None
            if config_data.get('secret_key'):
                encrypted_secret_key = self.config_manager.encrypt_api_key(config_data['secret_key'])
            
            # 4. 测试API连接（使用原始密钥）
            is_available = await self._test_model_connection_internal(
                provider=config_data['provider'],
                api_key=config_data['api_key'],
                secret_key=config_data.get('secret_key'),
                model_type=config_data['model_type'],
                base_url=config_data.get('base_url')
            )
            
            # 5. 如果设置为默认，更新其他模型的默认状态
            if config_data.get('is_default', False):
                await self._clear_default_models()
            
            # 6. 创建模型配置记录
            model_config = AIModelConfig(
                model_name=config_data['model_name'],
                display_name=config_data['display_name'],
                provider=config_data['provider'],
                api_key=encrypted_api_key,
                secret_key=encrypted_secret_key,
                base_url=config_data.get('base_url'),
                model_type=config_data['model_type'],
                max_tokens=config_data.get('max_tokens', 2000),
                temperature=config_data.get('temperature', 0.7),
                cost_per_1k_tokens=config_data.get('cost_per_1k_tokens', 0.0),
                is_default=config_data.get('is_default', False),
                is_enabled=config_data.get('is_enabled', True),
                is_available=is_available
            )
            
            self.db.add(model_config)
            await self.db.commit()
            await self.db.refresh(model_config)
            
            # 7. 注册到模型管理器
            if model_config.is_enabled:
                await self._register_model_to_manager(model_config, config_data['api_key'], config_data.get('secret_key'))
            
            logger.info(f"成功创建AI模型配置: {config_data['model_name']}")
            
            return self._model_to_dict(model_config)
            
        except IntegrityError:
            await self.db.rollback()
            raise ValueError(f"模型名称已存在: {config_data.get('model_name')}")
        except Exception as e:
            await self.db.rollback()
            logger.error(f"创建AI模型配置失败: {str(e)}")
            raise
    
    async def get_all_models(self) -> List[Dict[str, Any]]:
        """
        获取所有AI模型配置
        
        Returns:
            模型配置列表
        """
        try:
            result = await self.db.execute(
                select(AIModelConfig).order_by(AIModelConfig.is_default.desc(), AIModelConfig.created_at)
            )
            models = result.scalars().all()
            
            return [self._model_to_dict(model, include_api_key=False) for model in models]
            
        except Exception as e:
            logger.error(f"获取AI模型配置列表失败: {str(e)}")
            raise
    
    async def get_model(self, model_name: str, include_api_key: bool = False) -> Dict[str, Any]:
        """
        获取单个AI模型配置
        
        Args:
            model_name: 模型名称
            include_api_key: 是否包含API密钥（解密后）
            
        Returns:
            模型配置
            
        Raises:
            ValueError: 模型不存在
        """
        try:
            result = await self.db.execute(
                select(AIModelConfig).where(AIModelConfig.model_name == model_name)
            )
            model = result.scalar_one_or_none()
            
            if not model:
                raise ValueError(f"模型不存在: {model_name}")
            
            return self._model_to_dict(model, include_api_key=include_api_key)
            
        except ValueError:
            raise
        except Exception as e:
            logger.error(f"获取AI模型配置失败: {str(e)}")
            raise
    
    async def update_model(self, model_name: str, update_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        更新AI模型配置
        
        Args:
            model_name: 模型名称
            update_data: 更新数据
            
        Returns:
            更新后的模型配置
            
        Raises:
            ValueError: 模型不存在或验证失败
        """
        try:
            # 1. 获取现有模型
            result = await self.db.execute(
                select(AIModelConfig).where(AIModelConfig.model_name == model_name)
            )
            model = result.scalar_one_or_none()
            
            if not model:
                raise ValueError(f"模型不存在: {model_name}")
            
            # 2. 准备更新数据
            update_fields = {}
            
            # 更新基本字段
            if 'display_name' in update_data:
                update_fields['display_name'] = update_data['display_name']
            
            if 'base_url' in update_data:
                update_fields['base_url'] = update_data['base_url']
            
            if 'max_tokens' in update_data:
                update_fields['max_tokens'] = update_data['max_tokens']
            
            if 'temperature' in update_data:
                update_fields['temperature'] = update_data['temperature']
            
            if 'cost_per_1k_tokens' in update_data:
                update_fields['cost_per_1k_tokens'] = update_data['cost_per_1k_tokens']
            
            if 'is_enabled' in update_data:
                update_fields['is_enabled'] = update_data['is_enabled']
            
            # 3. 处理API密钥更新
            api_key_updated = False
            new_api_key = None
            new_secret_key = None
            
            if 'api_key' in update_data and update_data['api_key']:
                new_api_key = update_data['api_key']
                update_fields['api_key'] = self.config_manager.encrypt_api_key(new_api_key)
                api_key_updated = True
            
            if 'secret_key' in update_data:
                if update_data['secret_key']:
                    new_secret_key = update_data['secret_key']
                    update_fields['secret_key'] = self.config_manager.encrypt_api_key(new_secret_key)
                else:
                    update_fields['secret_key'] = None
                api_key_updated = True
            
            # 4. 如果更新了API密钥，重新测试连接
            if api_key_updated:
                test_api_key = new_api_key or self.config_manager.decrypt_api_key(model.api_key)
                test_secret_key = new_secret_key if new_secret_key is not None else (
                    self.config_manager.decrypt_api_key(model.secret_key) if model.secret_key else None
                )
                
                is_available = await self._test_model_connection_internal(
                    provider=model.provider,
                    api_key=test_api_key,
                    secret_key=test_secret_key,
                    model_type=model.model_type,
                    base_url=update_fields.get('base_url', model.base_url)
                )
                update_fields['is_available'] = is_available
            
            # 5. 处理默认模型设置
            if 'is_default' in update_data and update_data['is_default']:
                await self._clear_default_models()
                update_fields['is_default'] = True
            
            # 6. 更新updated_at
            update_fields['updated_at'] = datetime.utcnow()
            
            # 7. 执行更新
            if update_fields:
                await self.db.execute(
                    update(AIModelConfig)
                    .where(AIModelConfig.model_name == model_name)
                    .values(**update_fields)
                )
                await self.db.commit()
            
            # 8. 重新注册到模型管理器
            await self.db.refresh(model)
            if model.is_enabled:
                decrypted_api_key = new_api_key or self.config_manager.decrypt_api_key(model.api_key)
                decrypted_secret_key = new_secret_key if new_secret_key is not None else (
                    self.config_manager.decrypt_api_key(model.secret_key) if model.secret_key else None
                )
                await self._register_model_to_manager(model, decrypted_api_key, decrypted_secret_key)
            else:
                await self._unregister_model_from_manager(model_name)
            
            logger.info(f"成功更新AI模型配置: {model_name}")
            
            return self._model_to_dict(model, include_api_key=False)
            
        except ValueError:
            raise
        except Exception as e:
            await self.db.rollback()
            logger.error(f"更新AI模型配置失败: {str(e)}")
            raise
    
    async def delete_model(self, model_name: str) -> bool:
        """
        删除AI模型配置
        
        Args:
            model_name: 模型名称
            
        Returns:
            是否删除成功
            
        Raises:
            ValueError: 模型不存在或是默认模型
        """
        try:
            # 1. 获取模型
            result = await self.db.execute(
                select(AIModelConfig).where(AIModelConfig.model_name == model_name)
            )
            model = result.scalar_one_or_none()
            
            if not model:
                raise ValueError(f"模型不存在: {model_name}")
            
            # 2. 检查是否为默认模型
            if model.is_default:
                raise ValueError("无法删除默认模型，请先设置其他模型为默认")
            
            # 3. 从模型管理器注销
            await self._unregister_model_from_manager(model_name)
            
            # 4. 从数据库删除
            await self.db.execute(
                delete(AIModelConfig).where(AIModelConfig.model_name == model_name)
            )
            await self.db.commit()
            
            logger.info(f"成功删除AI模型配置: {model_name}")
            
            return True
            
        except ValueError:
            raise
        except Exception as e:
            await self.db.rollback()
            logger.error(f"删除AI模型配置失败: {str(e)}")
            raise
    
    async def set_default_model(self, model_name: str) -> bool:
        """
        设置默认模型
        
        Args:
            model_name: 模型名称
            
        Returns:
            是否设置成功
            
        Raises:
            ValueError: 模型不存在或不可用
        """
        try:
            # 1. 获取模型
            result = await self.db.execute(
                select(AIModelConfig).where(AIModelConfig.model_name == model_name)
            )
            model = result.scalar_one_or_none()
            
            if not model:
                raise ValueError(f"模型不存在: {model_name}")
            
            # 2. 检查模型是否可用
            if not model.is_enabled or not model.is_available:
                raise ValueError(f"模型不可用: {model_name}")
            
            # 3. 清除其他模型的默认状态
            await self._clear_default_models()
            
            # 4. 设置为默认
            await self.db.execute(
                update(AIModelConfig)
                .where(AIModelConfig.model_name == model_name)
                .values(is_default=True, updated_at=datetime.utcnow())
            )
            await self.db.commit()
            
            # 5. 更新模型管理器的默认模型
            self.model_manager.set_default_model(model_name)
            
            logger.info(f"成功设置默认模型: {model_name}")
            
            return True
            
        except ValueError:
            raise
        except Exception as e:
            await self.db.rollback()
            logger.error(f"设置默认模型失败: {str(e)}")
            raise
    
    async def test_model_connection(self, model_name: str) -> Dict[str, Any]:
        """
        测试模型连接
        
        Args:
            model_name: 模型名称
            
        Returns:
            测试结果
            
        Raises:
            ValueError: 模型不存在
        """
        try:
            # 1. 获取模型
            result = await self.db.execute(
                select(AIModelConfig).where(AIModelConfig.model_name == model_name)
            )
            model = result.scalar_one_or_none()
            
            if not model:
                raise ValueError(f"模型不存在: {model_name}")
            
            # 2. 解密API密钥
            api_key = self.config_manager.decrypt_api_key(model.api_key)
            secret_key = None
            if model.secret_key:
                secret_key = self.config_manager.decrypt_api_key(model.secret_key)
            
            # 3. 测试连接
            start_time = datetime.utcnow()
            is_available = await self._test_model_connection_internal(
                provider=model.provider,
                api_key=api_key,
                secret_key=secret_key,
                model_type=model.model_type,
                base_url=model.base_url
            )
            end_time = datetime.utcnow()
            response_time = (end_time - start_time).total_seconds()
            
            # 4. 更新可用状态
            if model.is_available != is_available:
                await self.db.execute(
                    update(AIModelConfig)
                    .where(AIModelConfig.model_name == model_name)
                    .values(is_available=is_available, updated_at=datetime.utcnow())
                )
                await self.db.commit()
            
            return {
                "model_name": model_name,
                "is_available": is_available,
                "message": "连接成功" if is_available else "连接失败",
                "response_time": response_time
            }
            
        except ValueError:
            raise
        except Exception as e:
            logger.error(f"测试模型连接失败: {str(e)}")
            return {
                "model_name": model_name,
                "is_available": False,
                "message": f"测试失败: {str(e)}",
                "response_time": 0
            }
    
    # 私有辅助方法
    
    async def _clear_default_models(self):
        """清除所有模型的默认状态"""
        await self.db.execute(
            update(AIModelConfig)
            .where(AIModelConfig.is_default == True)
            .values(is_default=False, updated_at=datetime.utcnow())
        )
    
    async def _test_model_connection_internal(
        self,
        provider: str,
        api_key: str,
        secret_key: Optional[str],
        model_type: str,
        base_url: Optional[str] = None
    ) -> bool:
        """
        内部测试模型连接方法
        
        Args:
            provider: 提供商
            api_key: API密钥
            secret_key: Secret密钥（可选）
            model_type: 模型类型
            
        Returns:
            是否连接成功
        """
        try:
            # 创建临时适配器
            adapter = None
            
            if provider == 'qwen':
                adapter = QwenAdapter(api_key, model_type)
            elif provider == 'wenxin':
                if not secret_key:
                    return False
                adapter = WenxinAdapter(api_key, secret_key, model_type)
            elif provider in ['openai', 'deepseek', 'moonshot', 'baichuan', 'minimax', 'mistral', 'google', 'custom']:
                adapter = OpenAIAdapter(api_key, model_type, base_url=base_url)
            elif provider == 'anthropic':
                adapter = AnthropicAdapter(api_key, model_type, base_url=base_url)
            # 可以添加更多provider支持
            else:
                logger.warning(f"不支持的provider: {provider}")
                return False
            
            # 测试连接
            if adapter:
                return await adapter.test_connection()
            
            return False
            
        except Exception as e:
            logger.error(f"测试连接失败: {str(e)}")
            return False
    
    async def _register_model_to_manager(
        self,
        model: AIModelConfig,
        api_key: str,
        secret_key: Optional[str]
    ):
        """
        注册模型到模型管理器
        
        Args:
            model: 模型配置
            api_key: API密钥（解密后）
            secret_key: Secret密钥（解密后，可选）
        """
        try:
            adapter = None
            
            if model.provider == 'qwen':
                adapter = QwenAdapter(api_key, model.model_type)
            elif model.provider == 'wenxin':
                if secret_key:
                    adapter = WenxinAdapter(api_key, secret_key, model.model_type)
            elif model.provider in ['openai', 'deepseek', 'moonshot', 'baichuan', 'minimax', 'mistral', 'google', 'custom']:
                adapter = OpenAIAdapter(api_key, model.model_type, base_url=model.base_url)
            elif model.provider == 'anthropic':
                adapter = AnthropicAdapter(api_key, model.model_type, base_url=model.base_url)
            
            if adapter:
                await self.model_manager.register_adapter(model.model_name, adapter)
                
                # 如果是默认模型，设置为默认
                if model.is_default:
                    self.model_manager.set_default_model(model.model_name)
                
                logger.info(f"成功注册模型到管理器: {model.model_name}")
            
        except Exception as e:
            logger.error(f"注册模型到管理器失败: {str(e)}")
    
    async def _unregister_model_from_manager(self, model_name: str):
        """
        从模型管理器注销模型
        
        Args:
            model_name: 模型名称
        """
        try:
            if model_name in self.model_manager.adapters:
                del self.model_manager.adapters[model_name]
                logger.info(f"成功从管理器注销模型: {model_name}")
        except Exception as e:
            logger.error(f"从管理器注销模型失败: {str(e)}")
    
    def _model_to_dict(self, model: AIModelConfig, include_api_key: bool = False) -> Dict[str, Any]:
        """
        将模型对象转换为字典
        
        Args:
            model: 模型对象
            include_api_key: 是否包含API密钥（解密后）
            
        Returns:
            模型字典
        """
        result = {
            "id": model.id,
            "model_name": model.model_name,
            "display_name": model.display_name,
            "provider": model.provider,
            "model_type": model.model_type,
            "base_url": model.base_url,
            "max_tokens": model.max_tokens,
            "temperature": model.temperature,
            "cost_per_1k_tokens": model.cost_per_1k_tokens,
            "is_default": model.is_default,
            "is_enabled": model.is_enabled,
            "is_available": model.is_available,
            "total_requests": model.total_requests,
            "total_tokens": model.total_tokens,
            "total_cost": model.total_cost,
            "last_used_at": model.last_used_at.isoformat() if model.last_used_at else None,
            "created_at": model.created_at.isoformat() if model.created_at else None,
            "updated_at": model.updated_at.isoformat() if model.updated_at else None
        }
        
        if include_api_key:
            try:
                result["api_key"] = self.config_manager.decrypt_api_key(model.api_key)
                if model.secret_key:
                    result["secret_key"] = self.config_manager.decrypt_api_key(model.secret_key)
            except Exception as e:
                logger.error(f"解密API密钥失败: {str(e)}")
        
        return result
