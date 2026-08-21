"""
加密服务 - 用于安全存储敏感信息
"""
import os
import base64
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from typing import Optional

import logging
logger = logging.getLogger(__name__)


class EncryptionService:
    """加密服务类"""
    
    def __init__(self, master_key: Optional[str] = None):
        """
        初始化加密服务
        
        Args:
            master_key: 主密钥，如果不提供则从环境变量读取
        """
        self.master_key = master_key or os.getenv('ENCRYPTION_MASTER_KEY')
        
        if not self.master_key:
            # 如果没有主密钥，生成一个新的
            self.master_key = Fernet.generate_key().decode()
            logger.warning("⚠️  未找到加密主密钥，已生成新密钥")
            logger.info(f"   请将以下密钥添加到 .env 文件：")
            logger.info(f"   ENCRYPTION_MASTER_KEY={self.master_key}")
        
        # 使用 PBKDF2HMAC 从主密钥派生加密密钥
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=b'autograph_ai_salt',  # 在生产环境应该使用随机盐
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(
            kdf.derive(self.master_key.encode())
        )
        
        self.cipher = Fernet(key)
    
    def encrypt(self, plaintext: str) -> str:
        """
        加密文本
        
        Args:
            plaintext: 明文
            
        Returns:
            加密后的文本（Base64编码）
        """
        if not plaintext:
            return ""
        
        encrypted = self.cipher.encrypt(plaintext.encode())
        return base64.urlsafe_b64encode(encrypted).decode()
    
    def decrypt(self, ciphertext: str) -> str:
        """
        解密文本
        
        Args:
            ciphertext: 密文（Base64编码）
            
        Returns:
            解密后的明文
        """
        if not ciphertext:
            return ""
        
        try:
            encrypted = base64.urlsafe_b64decode(ciphertext.encode())
            decrypted = self.cipher.decrypt(encrypted)
            return decrypted.decode()
        except Exception as e:
            logger.error(f"解密失败: {str(e)}")
            return ""
    
    def encrypt_dict(self, data: dict, keys_to_encrypt: list) -> dict:
        """
        加密字典中的指定字段
        
        Args:
            data: 原始数据字典
            keys_to_encrypt: 需要加密的字段列表
            
        Returns:
            加密后的数据字典
        """
        encrypted_data = data.copy()
        
        for key in keys_to_encrypt:
            if key in encrypted_data and encrypted_data[key]:
                encrypted_data[key] = self.encrypt(str(encrypted_data[key]))
        
        return encrypted_data
    
    def decrypt_dict(self, data: dict, keys_to_decrypt: list) -> dict:
        """
        解密字典中的指定字段
        
        Args:
            data: 加密的数据字典
            keys_to_decrypt: 需要解密的字段列表
            
        Returns:
            解密后的数据字典
        """
        decrypted_data = data.copy()
        
        for key in keys_to_decrypt:
            if key in decrypted_data and decrypted_data[key]:
                decrypted_data[key] = self.decrypt(str(decrypted_data[key]))
        
        return decrypted_data


# 全局加密服务实例
_encryption_service: Optional[EncryptionService] = None


def get_encryption_service() -> EncryptionService:
    """获取全局加密服务实例"""
    global _encryption_service
    
    if _encryption_service is None:
        _encryption_service = EncryptionService()
    
    return _encryption_service


# 便捷函数
def encrypt_api_key(api_key: str) -> str:
    """加密API密钥"""
    service = get_encryption_service()
    return service.encrypt(api_key)


def decrypt_api_key(encrypted_key: str) -> str:
    """解密API密钥"""
    service = get_encryption_service()
    return service.decrypt(encrypted_key)
