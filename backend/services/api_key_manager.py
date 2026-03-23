"""
API密钥管理服务
"""
import os
from typing import Dict, Optional, List
from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text
from sqlalchemy.ext.declarative import declarative_base

from core.database_config import db_manager
from services.encryption_service import get_encryption_service

import logging
logger = logging.getLogger(__name__)

Base = declarative_base()


class APIKeyModel(Base):
    """API密钥数据模型"""
    __tablename__ = 'api_keys'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False, index=True)
    provider = Column(String(50), nullable=False)  # qwen, wenxin, zhipu等
    key_name = Column(String(100), nullable=False)  # 密钥名称
    encrypted_api_key = Column(Text, nullable=False)  # 加密的API密钥
    encrypted_secret_key = Column(Text, nullable=True)  # 加密的Secret密钥（文心一言需要）
    is_active = Column(Boolean, default=True)  # 是否启用
    is_default = Column(Boolean, default=False)  # 是否为默认密钥
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    last_used_at = Column(DateTime, nullable=True)  # 最后使用时间


class APIKeyManager:
    """API密钥管理器"""
    
    def __init__(self):
        self.db_manager = db_manager
        self.encryption_service = get_encryption_service()
        self._ensure_table_exists()
    
    def _ensure_table_exists(self):
        """确保数据表存在"""
        try:
            # 创建表（如果不存在）
            Base.metadata.create_all(self.db_manager.engine)
        except Exception as e:
            logger.error(f"创建API密钥表失败: {str(e)}")
    
    async def save_api_key(
        self,
        user_id: int,
        provider: str,
        key_name: str,
        api_key: str,
        secret_key: Optional[str] = None,
        is_default: bool = False
    ) -> Dict:
        """
        保存API密钥
        
        Args:
            user_id: 用户ID
            provider: 提供商（qwen, wenxin, zhipu等）
            key_name: 密钥名称
            api_key: API密钥
            secret_key: Secret密钥（可选）
            is_default: 是否设为默认
            
        Returns:
            保存的密钥信息
        """
        # 加密密钥
        encrypted_api_key = self.encryption_service.encrypt(api_key)
        encrypted_secret_key = None
        if secret_key:
            encrypted_secret_key = self.encryption_service.encrypt(secret_key)
        
        # 如果设为默认，取消其他默认密钥
        if is_default:
            await self._clear_default_keys(user_id, provider)
        
        # 保存到数据库
        with self.db_manager.get_session() as session:
            key_model = APIKeyModel(
                user_id=user_id,
                provider=provider,
                key_name=key_name,
                encrypted_api_key=encrypted_api_key,
                encrypted_secret_key=encrypted_secret_key,
                is_default=is_default
            )
            session.add(key_model)
            session.commit()
            
            return {
                'id': key_model.id,
                'provider': key_model.provider,
                'key_name': key_model.key_name,
                'is_default': key_model.is_default,
                'created_at': key_model.created_at.isoformat()
            }
    
    async def get_api_key(
        self,
        user_id: int,
        provider: str,
        key_id: Optional[int] = None
    ) -> Optional[Dict]:
        """
        获取API密钥
        
        Args:
            user_id: 用户ID
            provider: 提供商
            key_id: 密钥ID（可选，不提供则返回默认密钥）
            
        Returns:
            解密后的密钥信息
        """
        with self.db_manager.get_session() as session:
            query = session.query(APIKeyModel).filter(
                APIKeyModel.user_id == user_id,
                APIKeyModel.provider == provider,
                APIKeyModel.is_active == True
            )
            
            if key_id:
                query = query.filter(APIKeyModel.id == key_id)
            else:
                query = query.filter(APIKeyModel.is_default == True)
            
            key_model = query.first()
            
            if not key_model:
                return None
            
            # 解密密钥
            api_key = self.encryption_service.decrypt(key_model.encrypted_api_key)
            secret_key = None
            if key_model.encrypted_secret_key:
                secret_key = self.encryption_service.decrypt(key_model.encrypted_secret_key)
            
            # 更新最后使用时间
            key_model.last_used_at = datetime.now()
            session.commit()
            
            return {
                'id': key_model.id,
                'provider': key_model.provider,
                'key_name': key_model.key_name,
                'api_key': api_key,
                'secret_key': secret_key,
                'is_default': key_model.is_default,
                'last_used_at': key_model.last_used_at.isoformat() if key_model.last_used_at else None
            }
    
    async def list_api_keys(
        self,
        user_id: int,
        provider: Optional[str] = None
    ) -> List[Dict]:
        """
        列出用户的API密钥
        
        Args:
            user_id: 用户ID
            provider: 提供商（可选）
            
        Returns:
            密钥列表（不包含实际密钥值）
        """
        with self.db_manager.get_session() as session:
            query = session.query(APIKeyModel).filter(
                APIKeyModel.user_id == user_id,
                APIKeyModel.is_active == True
            )
            
            if provider:
                query = query.filter(APIKeyModel.provider == provider)
            
            keys = query.order_by(APIKeyModel.created_at.desc()).all()
            
            return [
                {
                    'id': key.id,
                    'provider': key.provider,
                    'key_name': key.key_name,
                    'is_default': key.is_default,
                    'created_at': key.created_at.isoformat(),
                    'last_used_at': key.last_used_at.isoformat() if key.last_used_at else None
                }
                for key in keys
            ]
    
    async def delete_api_key(self, user_id: int, key_id: int) -> bool:
        """
        删除API密钥（软删除）
        
        Args:
            user_id: 用户ID
            key_id: 密钥ID
            
        Returns:
            是否删除成功
        """
        with self.db_manager.get_session() as session:
            key_model = session.query(APIKeyModel).filter(
                APIKeyModel.id == key_id,
                APIKeyModel.user_id == user_id
            ).first()
            
            if not key_model:
                return False
            
            key_model.is_active = False
            session.commit()
            return True
    
    async def set_default_key(self, user_id: int, key_id: int) -> bool:
        """
        设置默认密钥
        
        Args:
            user_id: 用户ID
            key_id: 密钥ID
            
        Returns:
            是否设置成功
        """
        with self.db_manager.get_session() as session:
            key_model = session.query(APIKeyModel).filter(
                APIKeyModel.id == key_id,
                APIKeyModel.user_id == user_id
            ).first()
            
            if not key_model:
                return False
            
            # 取消同提供商的其他默认密钥
            await self._clear_default_keys(user_id, key_model.provider)
            
            # 设置为默认
            key_model.is_default = True
            session.commit()
            return True
    
    async def _clear_default_keys(self, user_id: int, provider: str):
        """清除指定提供商的默认密钥标记"""
        with self.db_manager.get_session() as session:
            session.query(APIKeyModel).filter(
                APIKeyModel.user_id == user_id,
                APIKeyModel.provider == provider,
                APIKeyModel.is_default == True
            ).update({'is_default': False})
            session.commit()
    
    def get_key_from_env(self, provider: str) -> Optional[Dict]:
        """
        从环境变量获取密钥（向后兼容）
        
        Args:
            provider: 提供商
            
        Returns:
            密钥信息
        """
        key_mapping = {
            'qwen': ('DASHSCOPE_API_KEY', None),
            'wenxin': ('WENXIN_API_KEY', 'WENXIN_SECRET_KEY'),
            'zhipu': ('ZHIPU_API_KEY', None),
        }
        
        if provider not in key_mapping:
            return None
        
        api_key_env, secret_key_env = key_mapping[provider]
        api_key = os.getenv(api_key_env)
        
        if not api_key:
            return None
        
        result = {
            'provider': provider,
            'api_key': api_key,
            'secret_key': None,
            'source': 'environment'
        }
        
        if secret_key_env:
            result['secret_key'] = os.getenv(secret_key_env)
        
        return result


# 全局实例
_api_key_manager: Optional[APIKeyManager] = None


def get_api_key_manager() -> APIKeyManager:
    """获取全局API密钥管理器实例"""
    global _api_key_manager
    
    if _api_key_manager is None:
        _api_key_manager = APIKeyManager()
    
    return _api_key_manager
