#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
凭据加密管理器

提供API密钥和敏感信息的加密存储和管理
"""

import os
import json
import base64
import hashlib
from typing import Dict, Any, Optional, List
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

class CredentialManager:
    """凭据加密管理器"""
    
    def __init__(self):
        self.encryption_key = self._get_or_create_encryption_key()
        self.cipher = Fernet(self.encryption_key)
    
    def _get_or_create_encryption_key(self) -> bytes:
        """获取或创建加密密钥"""
        # 尝试从环境变量获取
        key_env = os.getenv('ENCRYPTION_KEY')
        if key_env:
            return key_env.encode()
        
        # 尝试从文件获取
        key_file = 'data/encryption.key'
        if os.path.exists(key_file):
            with open(key_file, 'rb') as f:
                return f.read()
        
        # 生成新密钥
        return self._generate_encryption_key()
    
    def _generate_encryption_key(self) -> bytes:
        """生成新的加密密钥"""
        try:
            # 使用系统随机数和用户输入生成密钥
            password = os.getenv('SECRET_KEY', 'autograph-ai-default-secret').encode()
            salt = os.urandom(16)
            
            # 使用PBKDF2生成密钥
            kdf = PBKDF2HMAC(
                algorithm=hashes.SHA256(),
                length=32,
                salt=salt,
                iterations=100000,
            )
            key = base64.urlsafe_b64encode(kdf.derive(password))
            
            # 保存密钥到文件
            os.makedirs('data', exist_ok=True)
            with open('data/encryption.key', 'wb') as f:
                f.write(key)
            
            # 保存盐值
            with open('data/encryption.salt', 'wb') as f:
                f.write(salt)
            
            print("✅ 已生成新的加密密钥")
            return key
            
        except Exception as e:
            print(f"❌ 生成加密密钥失败: {e}")
            # 使用Fernet生成密钥作为备选方案
            key = Fernet.generate_key()
            
            os.makedirs('data', exist_ok=True)
            with open('data/encryption.key', 'wb') as f:
                f.write(key)
            
            return key
    
    def encrypt_credentials(self, credentials: Dict[str, Any]) -> str:
        """
        加密凭据
        
        Args:
            credentials: 凭据字典
            
        Returns:
            加密后的字符串
        """
        try:
            # 转换为JSON字符串
            credentials_json = json.dumps(credentials, ensure_ascii=False)
            
            # 加密
            encrypted_data = self.cipher.encrypt(credentials_json.encode())
            
            # 返回base64编码的字符串
            return base64.urlsafe_b64encode(encrypted_data).decode()
            
        except Exception as e:
            print(f"❌ 加密凭据失败: {e}")
            raise
    
    def decrypt_credentials(self, encrypted_data: str) -> Dict[str, Any]:
        """
        解密凭据
        
        Args:
            encrypted_data: 加密的数据字符串
            
        Returns:
            解密后的凭据字典
        """
        try:
            # base64解码
            encrypted_bytes = base64.urlsafe_b64decode(encrypted_data.encode())
            
            # 解密
            decrypted_data = self.cipher.decrypt(encrypted_bytes)
            
            # 解析JSON
            credentials = json.loads(decrypted_data.decode())
            
            return credentials
            
        except Exception as e:
            print(f"❌ 解密凭据失败: {e}")
            return {}
    
    def store_platform_credentials(self, 
                                 platform: str,
                                 credentials: Dict[str, Any]) -> bool:
        """
        存储平台凭据
        
        Args:
            platform: 平台名称
            credentials: 凭据信息
            
        Returns:
            是否存储成功
        """
        try:
            # 加密凭据
            encrypted_credentials = self.encrypt_credentials(credentials)
            
            # 存储到数据库
            from database.models.base import get_db_session
            from database.models.platform import PlatformAccount
            
            session = get_db_session()
            
            # 查找现有账号
            account = session.query(PlatformAccount).filter(
                PlatformAccount.platform == platform
            ).first()
            
            if account:
                # 更新现有账号
                account.credentials = encrypted_credentials
                account.status = 'active'
            else:
                # 创建新账号
                account = PlatformAccount(
                    platform=platform,
                    account_name=credentials.get('account_name', f'{platform}_account'),
                    credentials=encrypted_credentials,
                    status='active'
                )
                session.add(account)
            
            session.commit()
            session.close()
            
            print(f"✅ 已存储 {platform} 平台凭据")
            return True
            
        except Exception as e:
            print(f"❌ 存储平台凭据失败: {e}")
            return False
    
    def get_platform_credentials(self, platform: str) -> Optional[Dict[str, Any]]:
        """
        获取平台凭据
        
        Args:
            platform: 平台名称
            
        Returns:
            凭据字典或None
        """
        try:
            from database.models.base import get_db_session
            from database.models.platform import PlatformAccount
            
            session = get_db_session()
            
            account = session.query(PlatformAccount).filter(
                PlatformAccount.platform == platform,
                PlatformAccount.status == 'active'
            ).first()
            
            session.close()
            
            if account and account.credentials:
                return self.decrypt_credentials(account.credentials)
            
            return None
            
        except Exception as e:
            print(f"❌ 获取平台凭据失败: {e}")
            return None
    
    def update_platform_credentials(self,
                                  platform: str,
                                  credentials: Dict[str, Any]) -> bool:
        """
        更新平台凭据
        
        Args:
            platform: 平台名称
            credentials: 新的凭据信息
            
        Returns:
            是否更新成功
        """
        return self.store_platform_credentials(platform, credentials)
    
    def delete_platform_credentials(self, platform: str) -> bool:
        """
        删除平台凭据
        
        Args:
            platform: 平台名称
            
        Returns:
            是否删除成功
        """
        try:
            from database.models.base import get_db_session
            from database.models.platform import PlatformAccount
            
            session = get_db_session()
            
            account = session.query(PlatformAccount).filter(
                PlatformAccount.platform == platform
            ).first()
            
            if account:
                account.status = 'inactive'
                account.credentials = None
                session.commit()
            
            session.close()
            
            print(f"✅ 已删除 {platform} 平台凭据")
            return True
            
        except Exception as e:
            print(f"❌ 删除平台凭据失败: {e}")
            return False
    
    def list_platform_credentials(self) -> List[Dict[str, Any]]:
        """
        列出所有平台凭据
        
        Returns:
            平台凭据列表
        """
        try:
            from database.models.base import get_db_session
            from database.models.platform import PlatformAccount
            
            session = get_db_session()
            
            accounts = session.query(PlatformAccount).filter(
                PlatformAccount.status == 'active'
            ).all()
            
            session.close()
            
            result = []
            for account in accounts:
                result.append({
                    'id': account.id,
                    'platform': account.platform,
                    'account_name': account.account_name,
                    'has_credentials': bool(account.credentials),
                    'last_used': account.last_used.isoformat() if account.last_used else None,
                    'created_at': account.created_at.isoformat() if account.created_at else None
                })
            
            return result
            
        except Exception as e:
            print(f"❌ 获取平台凭据列表失败: {e}")
            return []
    
    def encrypt_sensitive_config(self, config_key: str, config_value: str) -> bool:
        """
        加密敏感配置
        
        Args:
            config_key: 配置键
            config_value: 配置值
            
        Returns:
            是否加密成功
        """
        try:
            # 加密配置值
            encrypted_value = self.cipher.encrypt(config_value.encode())
            encrypted_str = base64.urlsafe_b64encode(encrypted_value).decode()
            
            # 存储到数据库
            from shared.config import config_manager
            
            return config_manager.set(
                key=config_key,
                value=encrypted_str,
                source='database',
                description=f'加密存储的敏感配置: {config_key}'
            )
            
        except Exception as e:
            print(f"❌ 加密敏感配置失败: {e}")
            return False
    
    def decrypt_sensitive_config(self, config_key: str) -> Optional[str]:
        """
        解密敏感配置
        
        Args:
            config_key: 配置键
            
        Returns:
            解密后的配置值或None
        """
        try:
            from shared.config import config_manager
            
            encrypted_str = config_manager.get(config_key)
            if not encrypted_str:
                return None
            
            # 解密
            encrypted_value = base64.urlsafe_b64decode(encrypted_str.encode())
            decrypted_value = self.cipher.decrypt(encrypted_value)
            
            return decrypted_value.decode()
            
        except Exception as e:
            print(f"❌ 解密敏感配置失败: {e}")
            return None
    
    def generate_api_token(self, user_id: int, expires_in: int = 3600) -> str:
        """
        生成API访问令牌
        
        Args:
            user_id: 用户ID
            expires_in: 过期时间(秒)
            
        Returns:
            访问令牌
        """
        try:
            import time
            
            token_data = {
                'user_id': user_id,
                'issued_at': int(time.time()),
                'expires_at': int(time.time()) + expires_in
            }
            
            # 加密令牌数据
            token_json = json.dumps(token_data)
            encrypted_token = self.cipher.encrypt(token_json.encode())
            
            return base64.urlsafe_b64encode(encrypted_token).decode()
            
        except Exception as e:
            print(f"❌ 生成API令牌失败: {e}")
            raise
    
    def verify_api_token(self, token: str) -> Optional[Dict[str, Any]]:
        """
        验证API访问令牌
        
        Args:
            token: 访问令牌
            
        Returns:
            令牌数据或None
        """
        try:
            import time
            
            # 解密令牌
            encrypted_token = base64.urlsafe_b64decode(token.encode())
            decrypted_data = self.cipher.decrypt(encrypted_token)
            token_data = json.loads(decrypted_data.decode())
            
            # 检查过期时间
            if token_data['expires_at'] < int(time.time()):
                return None
            
            return token_data
            
        except Exception as e:
            print(f"❌ 验证API令牌失败: {e}")
            return None
    
    def hash_password(self, password: str) -> str:
        """
        哈希密码
        
        Args:
            password: 明文密码
            
        Returns:
            哈希后的密码
        """
        try:
            import bcrypt
            
            # 生成盐值并哈希密码
            salt = bcrypt.gensalt()
            hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
            
            return hashed.decode('utf-8')
            
        except ImportError:
            # 如果没有bcrypt，使用hashlib作为备选
            salt = os.urandom(32)
            pwdhash = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, 100000)
            
            return base64.urlsafe_b64encode(salt + pwdhash).decode('utf-8')
    
    def verify_password(self, password: str, hashed: str) -> bool:
        """
        验证密码
        
        Args:
            password: 明文密码
            hashed: 哈希密码
            
        Returns:
            是否匹配
        """
        try:
            import bcrypt
            
            return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))
            
        except ImportError:
            # 使用hashlib验证
            try:
                decoded = base64.urlsafe_b64decode(hashed.encode('utf-8'))
                salt = decoded[:32]
                stored_hash = decoded[32:]
                
                pwdhash = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, 100000)
                
                return pwdhash == stored_hash
            except:
                return False

# 全局凭据管理器实例
credential_manager = CredentialManager()