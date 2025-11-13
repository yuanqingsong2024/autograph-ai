"""
配置管理器
负责管理API密钥和系统配置，包括加密存储和验证
"""
import os
import json
from typing import Dict, Any, Optional
from dataclasses import dataclass
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64
import logging

logger = logging.getLogger(__name__)


@dataclass
class ValidationResult:
    """API密钥验证结果"""
    valid: bool
    message: str
    service: str


@dataclass
class APIConfig:
    """API配置数据类"""
    service_name: str
    api_key: str
    api_secret: Optional[str] = None
    base_url: str = ""
    rate_limit: int = 60
    monthly_quota: int = 10000
    cost_per_call: float = 0.0
    enabled: bool = True


class ConfigManager:
    """配置管理器"""
    
    def __init__(self):
        """初始化配置管理器"""
        self.encryption_key = self._get_encryption_key()
        self.cipher = Fernet(self.encryption_key)
        
    def _get_encryption_key(self) -> bytes:
        """
        获取或生成加密密钥
        使用环境变量中的主密钥派生加密密钥
        """
        master_key = os.getenv('ENCRYPTION_MASTER_KEY', 'default_master_key_change_in_production')
        
        # 使用PBKDF2从主密钥派生加密密钥
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=b'autograph_ai_salt',  # 在生产环境中应该使用随机salt
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(master_key.encode()))
        return key
    
    def encrypt_api_key(self, api_key: str) -> str:
        """
        加密API密钥
        
        Args:
            api_key: 原始API密钥
            
        Returns:
            加密后的API密钥（base64编码）
        """
        try:
            encrypted = self.cipher.encrypt(api_key.encode())
            return base64.urlsafe_b64encode(encrypted).decode()
        except Exception as e:
            logger.error(f"加密API密钥失败: {str(e)}")
            raise
    
    def decrypt_api_key(self, encrypted_key: str) -> str:
        """
        解密API密钥
        
        Args:
            encrypted_key: 加密的API密钥
            
        Returns:
            原始API密钥
        """
        try:
            encrypted_bytes = base64.urlsafe_b64decode(encrypted_key.encode())
            decrypted = self.cipher.decrypt(encrypted_bytes)
            return decrypted.decode()
        except Exception as e:
            logger.error(f"解密API密钥失败: {str(e)}")
            raise
    
    async def get_api_config(self, service: str) -> Dict[str, Any]:
        """
        获取API配置
        
        Args:
            service: 服务名称 (juhe, jina_reader, dify)
            
        Returns:
            API配置字典
        """
        config = {}
        
        if service == "juhe":
            config = {
                "service_name": "聚合数据API",
                "api_key": os.getenv('JUHE_API_KEY', ''),
                "base_url": "http://apis.juhe.cn",
                "enabled": os.getenv('JUHE_API_ENABLED', 'false').lower() == 'true',
                "rate_limit": 60,
                "cost_per_call": 0.01,
            }
        elif service == "jina_reader":
            config = {
                "service_name": "Jina Reader",
                "api_key": os.getenv('JINA_READER_API_KEY', ''),
                "base_url": "https://r.jina.ai",
                "enabled": os.getenv('JINA_READER_ENABLED', 'false').lower() == 'true',
                "rate_limit": 60,
                "cost_per_call": 0.0,  # Jina Reader有免费额度
            }
        elif service == "dify":
            config = {
                "service_name": "Dify AI",
                "api_key": os.getenv('DIFY_API_KEY', ''),
                "agent_id": os.getenv('DIFY_AGENT_ID', ''),
                "base_url": os.getenv('DIFY_API_BASE_URL', 'https://api.dify.ai/v1'),
                "enabled": os.getenv('DIFY_ENABLED', 'false').lower() == 'true',
                "rate_limit": 60,
                "cost_per_call": 0.02,
            }
        else:
            logger.warning(f"未知的服务: {service}")
            
        return config
    
    async def update_api_config(
        self,
        service: str,
        config: Dict[str, Any]
    ) -> bool:
        """
        更新API配置
        注意：这个方法只更新内存中的配置
        实际的环境变量需要通过其他方式持久化
        
        Args:
            service: 服务名称
            config: 配置字典
            
        Returns:
            是否更新成功
        """
        try:
            # 更新环境变量
            if service == "juhe":
                if 'api_key' in config:
                    os.environ['JUHE_API_KEY'] = config['api_key']
                if 'enabled' in config:
                    os.environ['JUHE_API_ENABLED'] = str(config['enabled']).lower()
                    
            elif service == "jina_reader":
                if 'api_key' in config:
                    os.environ['JINA_READER_API_KEY'] = config['api_key']
                if 'enabled' in config:
                    os.environ['JINA_READER_ENABLED'] = str(config['enabled']).lower()
                    
            elif service == "dify":
                if 'api_key' in config:
                    os.environ['DIFY_API_KEY'] = config['api_key']
                if 'agent_id' in config:
                    os.environ['DIFY_AGENT_ID'] = config['agent_id']
                if 'enabled' in config:
                    os.environ['DIFY_ENABLED'] = str(config['enabled']).lower()
            
            logger.info(f"成功更新 {service} 配置")
            return True
            
        except Exception as e:
            logger.error(f"更新API配置失败: {str(e)}")
            return False
    
    async def validate_api_key(
        self,
        service: str,
        api_key: str
    ) -> ValidationResult:
        """
        验证API密钥
        
        Args:
            service: 服务名称
            api_key: API密钥
            
        Returns:
            验证结果
        """
        # 基本验证：检查密钥是否为空
        if not api_key or api_key.strip() == '':
            return ValidationResult(
                valid=False,
                message="API密钥不能为空",
                service=service
            )
        
        # 根据不同服务进行格式验证
        if service == "juhe":
            # 聚合数据API密钥通常是32位字符
            if len(api_key) < 20:
                return ValidationResult(
                    valid=False,
                    message="聚合数据API密钥格式不正确（长度过短）",
                    service=service
                )
                
        elif service == "jina_reader":
            # Jina Reader可能不需要API密钥（有免费版本）
            if api_key and not api_key.startswith('jina_'):
                logger.warning("Jina Reader API密钥格式可能不正确")
                
        elif service == "dify":
            # Dify API密钥格式验证
            if len(api_key) < 20:
                return ValidationResult(
                    valid=False,
                    message="Dify API密钥格式不正确（长度过短）",
                    service=service
                )
        
        # 基本验证通过
        # 注意：真实的验证应该调用API进行测试
        return ValidationResult(
            valid=True,
            message="API密钥格式验证通过（建议进行实际API调用测试）",
            service=service
        )
    
    def get_cost_config(self) -> Dict[str, Any]:
        """
        获取成本控制配置
        
        Returns:
            成本配置字典
        """
        return {
            "max_monthly_cost": float(os.getenv('MAX_MONTHLY_COST', '100.0')),
            "cost_alert_threshold": float(os.getenv('COST_ALERT_THRESHOLD', '80.0')),
            "max_daily_collections": int(os.getenv('MAX_DAILY_COLLECTIONS', '1000')),
            "api_rate_limit_per_minute": int(os.getenv('API_RATE_LIMIT_PER_MINUTE', '60')),
        }
    
    def is_service_enabled(self, service: str) -> bool:
        """
        检查服务是否启用
        
        Args:
            service: 服务名称
            
        Returns:
            是否启用
        """
        env_var_map = {
            "juhe": "JUHE_API_ENABLED",
            "jina_reader": "JINA_READER_ENABLED",
            "dify": "DIFY_ENABLED",
        }
        
        env_var = env_var_map.get(service)
        if not env_var:
            return False
            
        return os.getenv(env_var, 'false').lower() == 'true'
    
    def get_all_services_status(self) -> Dict[str, Dict[str, Any]]:
        """
        获取所有服务的状态
        
        Returns:
            服务状态字典
        """
        services = ["juhe", "jina_reader", "dify"]
        status = {}
        
        for service in services:
            config = {
                "enabled": self.is_service_enabled(service),
                "has_api_key": bool(os.getenv(f"{service.upper()}_API_KEY")),
            }
            status[service] = config
            
        return status


# 全局配置管理器实例
config_manager = ConfigManager()
