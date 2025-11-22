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
from pathlib import Path
from datetime import datetime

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
    
    def __init__(self, db_manager=None):
        """初始化配置管理器
        
        Args:
            db_manager: 数据库管理器实例（可选）
        """
        self.encryption_key = self._get_encryption_key()
        self.cipher = Fernet(self.encryption_key)
        self.env_file = Path('.env')
        self.db_manager = db_manager
        
        # 如果没有提供db_manager，尝试导入
        if self.db_manager is None:
            try:
                from backend.core.database_config import db_manager as default_db_manager
                self.db_manager = default_db_manager
            except Exception as e:
                logger.warning(f"无法导入数据库管理器: {str(e)}")
                self.db_manager = None
        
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
    
    async def get_api_config(self, service: str, user_id: Optional[int] = None) -> Dict[str, Any]:
        """
        获取API配置（优先从数据库读取，如果没有则从环境变量读取）
        
        Args:
            service: 服务名称 (juhe, jina_reader, jina, dify)
            user_id: 用户ID（可选）
            
        Returns:
            API配置字典
        """
        # 标准化服务名称
        if service == "jina":
            service = "jina_reader"
        
        # 如果提供了user_id且数据库可用，从数据库读取
        if user_id and self.db_manager:
            try:
                query = """
                    SELECT api_key, api_secret, agent_id, base_url, enabled, 
                           rate_limit, cost_per_call, total_calls, total_cost
                    FROM data_collection_api_configs
                    WHERE user_id = ? AND service_name = ?
                """
                result = self.db_manager.execute_query(query, [user_id, service])
                
                if result and len(result) > 0:
                    row = result[0]
                    # 解密API密钥
                    api_key = self.decrypt_api_key(row['api_key']) if row['api_key'] else ''
                    api_secret = self.decrypt_api_key(row['api_secret']) if row['api_secret'] else None
                    
                    config = {
                        "service_name": self._get_service_display_name(service),
                        "api_key": api_key,
                        "api_secret": api_secret,
                        "agent_id": row['agent_id'],
                        "base_url": row['base_url'] or self._get_default_base_url(service),
                        "enabled": bool(row['enabled']),
                        "rate_limit": row['rate_limit'] or 60,
                        "cost_per_call": row['cost_per_call'] or 0.0,
                        "total_calls": row['total_calls'] or 0,
                        "total_cost": row['total_cost'] or 0.0,
                    }
                    return config
            except Exception as e:
                logger.error(f"从数据库读取配置失败: {str(e)}")
        
        # 如果数据库中没有配置，从环境变量读取（向后兼容）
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
    
    def _get_service_display_name(self, service: str) -> str:
        """获取服务显示名称"""
        names = {
            "juhe": "聚合数据API",
            "jina_reader": "Jina Reader",
            "dify": "Dify AI"
        }
        return names.get(service, service)
    
    def _get_default_base_url(self, service: str) -> str:
        """获取服务默认基础URL"""
        urls = {
            "juhe": "http://apis.juhe.cn",
            "jina_reader": "https://r.jina.ai",
            "dify": "https://api.dify.ai/v1"
        }
        return urls.get(service, "")
    
    async def _save_to_database(self, service: str, config: Dict[str, Any], user_id: int) -> bool:
        """
        保存配置到数据库
        
        Args:
            service: 服务名称
            config: 配置字典
            user_id: 用户ID
            
        Returns:
            是否保存成功
        """
        try:
            # 加密API密钥
            encrypted_api_key = None
            if 'api_key' in config and config['api_key']:
                encrypted_api_key = self.encrypt_api_key(config['api_key'])
            
            encrypted_api_secret = None
            if 'api_secret' in config and config['api_secret']:
                encrypted_api_secret = self.encrypt_api_key(config['api_secret'])
            
            # 检查配置是否已存在
            check_query = """
                SELECT id FROM data_collection_api_configs
                WHERE user_id = ? AND service_name = ?
            """
            existing = self.db_manager.execute_query(check_query, [user_id, service])
            
            if existing and len(existing) > 0:
                # 更新现有配置
                update_query = """
                    UPDATE data_collection_api_configs
                    SET api_key = ?,
                        api_secret = ?,
                        agent_id = ?,
                        base_url = ?,
                        enabled = ?,
                        rate_limit = ?,
                        cost_per_call = ?,
                        updated_at = ?
                    WHERE user_id = ? AND service_name = ?
                """
                params = [
                    encrypted_api_key,
                    encrypted_api_secret,
                    config.get('agent_id'),
                    config.get('base_url', self._get_default_base_url(service)),
                    config.get('enabled', True),
                    config.get('rate_limit', 60),
                    config.get('cost_per_call', 0.0),
                    datetime.now().isoformat(),
                    user_id,
                    service
                ]
                self.db_manager.execute_update(update_query, params)
                logger.info(f"更新用户 {user_id} 的 {service} 配置")
            else:
                # 插入新配置
                insert_query = """
                    INSERT INTO data_collection_api_configs
                    (user_id, service_name, api_key, api_secret, agent_id, base_url, 
                     enabled, rate_limit, cost_per_call, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """
                params = [
                    user_id,
                    service,
                    encrypted_api_key,
                    encrypted_api_secret,
                    config.get('agent_id'),
                    config.get('base_url', self._get_default_base_url(service)),
                    config.get('enabled', True),
                    config.get('rate_limit', 60),
                    config.get('cost_per_call', 0.0),
                    datetime.now().isoformat(),
                    datetime.now().isoformat()
                ]
                self.db_manager.execute_update(insert_query, params)
                logger.info(f"创建用户 {user_id} 的 {service} 配置")
            
            return True
            
        except Exception as e:
            logger.error(f"保存配置到数据库失败: {str(e)}")
            return False
    
    async def _save_to_env(self, service: str, config: Dict[str, Any]) -> bool:
        """
        保存配置到环境变量和.env文件（向后兼容）
        
        Args:
            service: 服务名称
            config: 配置字典
            
        Returns:
            是否保存成功
        """
        try:
            # 读取现有的.env文件内容
            env_lines = []
            key_found = False
            
            if self.env_file.exists():
                with open(self.env_file, 'r', encoding='utf-8') as f:
                    env_lines = f.readlines()
            
            # 更新或添加配置项
            new_lines = []
            for line in env_lines:
                stripped = line.strip()
                # 跳过空行和注释
                if not stripped or stripped.startswith('#'):
                    new_lines.append(line)
                    continue
                
                # 检查是否是要更新的键
                if '=' in stripped:
                    current_key = stripped.split('=')[0].strip()
                    if current_key == key:
                        # 如果值为空，删除该行
                        if value:
                            new_lines.append(f"{key}={value}\n")
                        key_found = True
                    else:
                        new_lines.append(line)
                else:
                    new_lines.append(line)
            
            # 如果键不存在且值不为空，添加新行
            if not key_found and value:
                new_lines.append(f"{key}={value}\n")
            
            # 写回文件
            with open(self.env_file, 'w', encoding='utf-8') as f:
                f.writelines(new_lines)
            
            return True
            
        except Exception as e:
            logger.error(f"更新.env文件失败: {str(e)}")
            return False
    
    async def update_api_config(
        self,
        service: str,
        config: Dict[str, Any],
        user_id: Optional[int] = None
    ) -> bool:
        """
        更新API配置并持久化到数据库
        
        Args:
            service: 服务名称
            config: 配置字典
            user_id: 用户ID（必需）
            
        Returns:
            是否更新成功
        """
        # 标准化服务名称
        if service == "jina":
            service = "jina_reader"
        
        try:
            # 如果提供了user_id且数据库可用，保存到数据库
            if user_id and self.db_manager:
                return await self._save_to_database(service, config, user_id)
            else:
                # 向后兼容：保存到环境变量和.env文件
                return await self._save_to_env(service, config)
            # 更新环境变量和.env文件
            if service == "juhe":
                if 'api_key' in config:
                    os.environ['JUHE_API_KEY'] = config['api_key']
                    self._update_env_file('JUHE_API_KEY', config['api_key'])
                    # 如果提供了API密钥，自动启用服务
                    if config['api_key']:
                        os.environ['JUHE_API_ENABLED'] = 'true'
                        self._update_env_file('JUHE_API_ENABLED', 'true')
                if 'enabled' in config:
                    enabled_value = str(config['enabled']).lower()
                    os.environ['JUHE_API_ENABLED'] = enabled_value
                    self._update_env_file('JUHE_API_ENABLED', enabled_value)
                    
            elif service == "jina_reader":
                if 'api_key' in config:
                    os.environ['JINA_READER_API_KEY'] = config['api_key']
                    self._update_env_file('JINA_READER_API_KEY', config['api_key'])
                    # 如果提供了API密钥，自动启用服务
                    if config['api_key']:
                        os.environ['JINA_READER_ENABLED'] = 'true'
                        self._update_env_file('JINA_READER_ENABLED', 'true')
                if 'enabled' in config:
                    enabled_value = str(config['enabled']).lower()
                    os.environ['JINA_READER_ENABLED'] = enabled_value
                    self._update_env_file('JINA_READER_ENABLED', enabled_value)
                    
            elif service == "dify":
                if 'api_key' in config:
                    os.environ['DIFY_API_KEY'] = config['api_key']
                    self._update_env_file('DIFY_API_KEY', config['api_key'])
                    # 如果提供了API密钥，自动启用服务
                    if config['api_key']:
                        os.environ['DIFY_ENABLED'] = 'true'
                        self._update_env_file('DIFY_ENABLED', 'true')
                if 'agent_id' in config:
                    os.environ['DIFY_AGENT_ID'] = config['agent_id']
                    self._update_env_file('DIFY_AGENT_ID', config['agent_id'])
                if 'enabled' in config:
                    enabled_value = str(config['enabled']).lower()
                    os.environ['DIFY_ENABLED'] = enabled_value
                    self._update_env_file('DIFY_ENABLED', enabled_value)
            
            logger.info(f"成功更新并持久化 {service} 配置到环境变量")
            return True
            
        except Exception as e:
            logger.error(f"更新API配置到环境变量失败: {str(e)}")
            return False
    
    def _update_env_file(self, key: str, value: str) -> bool:
        """
        更新.env文件中的配置项
        
        Args:
            key: 环境变量名
            value: 环境变量值
            
        Returns:
            是否更新成功
        """
        try:
            # 读取现有的.env文件内容
            env_lines = []
            key_found = False
            
            if self.env_file.exists():
                with open(self.env_file, 'r', encoding='utf-8') as f:
                    env_lines = f.readlines()
            
            # 更新或添加配置项
            new_lines = []
            for line in env_lines:
                stripped = line.strip()
                # 跳过空行和注释
                if not stripped or stripped.startswith('#'):
                    new_lines.append(line)
                    continue
                
                # 检查是否是要更新的键
                if '=' in stripped:
                    current_key = stripped.split('=')[0].strip()
                    if current_key == key:
                        # 如果值为空，删除该行
                        if value:
                            new_lines.append(f"{key}={value}\n")
                        key_found = True
                    else:
                        new_lines.append(line)
                else:
                    new_lines.append(line)
            
            # 如果键不存在且值不为空，添加新行
            if not key_found and value:
                new_lines.append(f"{key}={value}\n")
            
            # 写回文件
            with open(self.env_file, 'w', encoding='utf-8') as f:
                f.writelines(new_lines)
            
            return True
            
        except Exception as e:
            logger.error(f"更新.env文件失败: {str(e)}")
            return False
    
    async def validate_api_key(
        self,
        service: str,
        api_key: str
    ) -> ValidationResult:
        """
        验证API密钥（通过实际API调用测试）
        
        Args:
            service: 服务名称
            api_key: API密钥
            
        Returns:
            验证结果
        """
        # Jina Reader 特殊处理：允许空密钥（使用免费版）
        if service in ["jina_reader", "jina"]:
            # 空密钥表示使用免费版
            if not api_key or api_key.strip() == '':
                # 直接测试免费版连接
                try:
                    from backend.services.collectors.jina_adapter import JinaReaderAdapter
                    
                    async with JinaReaderAdapter(None) as adapter:
                        is_valid = await adapter.test_connection()
                        
                        if is_valid:
                            return ValidationResult(
                                valid=True,
                                message="Jina Reader免费版连接测试成功（每天20次）",
                                service=service
                            )
                        else:
                            return ValidationResult(
                                valid=False,
                                message="Jina Reader免费版连接测试失败，请检查网络连接",
                                service=service
                            )
                except Exception as e:
                    logger.error(f"Jina Reader免费版验证失败: {str(e)}")
                    return ValidationResult(
                        valid=False,
                        message=f"免费版验证失败: {str(e)}",
                        service=service
                    )
            # 有密钥时检查格式
            elif not api_key.startswith('jina_'):
                return ValidationResult(
                    valid=False,
                    message="密钥格式提示：Jina Reader的API密钥通常以'jina_'开头",
                    service=service
                )
        else:
            # 其他服务：检查密钥是否为空
            if not api_key or api_key.strip() == '':
                return ValidationResult(
                    valid=False,
                    message="API密钥不能为空",
                    service=service
                )
        
        # 格式验证：检查密钥格式是否匹配服务
        if service == "juhe":
            # 聚合数据API密钥通常是32位十六进制字符串
            if api_key.startswith('jina_'):
                return ValidationResult(
                    valid=False,
                    message="密钥格式错误：这看起来是Jina Reader的API密钥，请填入聚合数据的API密钥",
                    service=service
                )
            if len(api_key) != 32 or not all(c in '0123456789abcdefABCDEF' for c in api_key):
                return ValidationResult(
                    valid=False,
                    message="密钥格式错误：聚合数据API密钥应为32位十六进制字符串",
                    service=service
                )
        
        # 根据不同服务进行实际API调用测试
        if service == "juhe":
            # 聚合数据API密钥通过实际API调用验证
            try:
                from backend.services.collectors.juhe_adapter import JuheAPIAdapter
                
                async with JuheAPIAdapter(api_key) as adapter:
                    is_valid = await adapter.test_connection()
                    
                    if is_valid:
                        return ValidationResult(
                            valid=True,
                            message="聚合数据API密钥验证成功",
                            service=service
                        )
                    else:
                        return ValidationResult(
                            valid=False,
                            message="聚合数据API密钥无效或API调用失败",
                            service=service
                        )
            except Exception as e:
                logger.error(f"聚合数据API验证失败: {str(e)}")
                return ValidationResult(
                    valid=False,
                    message=f"API验证失败: {str(e)}",
                    service=service
                )
                
        elif service in ["jina_reader", "jina"]:  # 支持 jina 作为 jina_reader 的别名
            # Jina Reader可能不需要API密钥（有免费版本）
            try:
                from backend.services.collectors.jina_adapter import JinaReaderAdapter
                
                async with JinaReaderAdapter(api_key if api_key else None) as adapter:
                    is_valid = await adapter.test_connection()
                    
                    if is_valid:
                        # 检查是否有API密钥
                        if api_key:
                            message = "Jina Reader API密钥验证成功（注意：如果账户余额不足，实际使用时可能失败）"
                        else:
                            message = "Jina Reader免费版连接测试成功"
                        
                        return ValidationResult(
                            valid=True,
                            message=message,
                            service=service
                        )
                    else:
                        return ValidationResult(
                            valid=False,
                            message="Jina Reader API连接测试失败，请检查API密钥或网络连接",
                            service=service
                        )
            except Exception as e:
                logger.error(f"Jina Reader API验证失败: {str(e)}")
                return ValidationResult(
                    valid=False,
                    message=f"API验证失败: {str(e)}",
                    service=service
                )
                
        elif service == "dify":
            # Dify API密钥通过实际API调用验证
            try:
                from backend.services.collectors.dify_adapter import DifyAgentAdapter
                
                async with DifyAgentAdapter(api_key) as adapter:
                    is_valid = await adapter.test_connection()
                    
                    if is_valid:
                        return ValidationResult(
                            valid=True,
                            message="Dify API密钥验证成功",
                            service=service
                        )
                    else:
                        return ValidationResult(
                            valid=False,
                            message="Dify API密钥无效或API调用失败",
                            service=service
                        )
            except Exception as e:
                logger.error(f"Dify API验证失败: {str(e)}")
                return ValidationResult(
                    valid=False,
                    message=f"API验证失败: {str(e)}",
                    service=service
                )
        
        # 未知服务
        return ValidationResult(
            valid=False,
            message=f"不支持的服务: {service}",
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
            "jina": "JINA_READER_ENABLED",  # 支持 jina 作为 jina_reader 的别名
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
