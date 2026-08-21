"""
浏览器凭据管理服务

使用 KMS/应用主密钥 envelope encryption 存储凭据。
数据库只保存 ciphertext、key version 和 metadata。
API 仅返回 configured/enabled/last_verified。
"""

from __future__ import annotations

import hashlib
import os
import uuid
from datetime import datetime, timezone
from typing import Optional

# 加密密钥版本（生产环境使用 KMS）
_ENCRYPTION_KEY = os.getenv("GEO_ENCRYPTION_KEY", "dev-only-key-32-chars!!!!!")
_KEY_VERSION = os.getenv("GEO_KEY_VERSION", "1")


class BrowserCredentialService:
    """浏览器凭据服务 — 设计 12.2"""

    def __init__(self):
        self._credentials: dict[str, dict] = {}  # 内存存储（生产环境使用 DB + KMS）

    def store_credential(self, user_id: int, platform: str, credential_data: dict) -> str:
        """加密存储凭据，返回 credential_ref"""
        credential_ref = f"geo_browser_{user_id}_{platform}_{uuid.uuid4().hex[:8]}"

        # 模拟加密（生产环境使用 KMS envelope encryption）
        ciphertext = self._encrypt(str(credential_data))

        self._credentials[credential_ref] = {
            "user_id": user_id,
            "platform": platform,
            "ciphertext": ciphertext,
            "key_version": _KEY_VERSION,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }

        return credential_ref

    def get_credential_ref(self, user_id: int, platform: str) -> Optional[str]:
        """获取用户在某平台的凭据引用"""
        for ref, data in self._credentials.items():
            if data["user_id"] == user_id and data["platform"] == platform:
                return ref
        return None

    def verify_credential(self, credential_ref: str) -> bool:
        """验证凭据是否有效"""
        return credential_ref in self._credentials

    def rotate_credential(self, credential_ref: str) -> Optional[str]:
        """轮换凭据，返回新引用"""
        data = self._credentials.get(credential_ref)
        if not data:
            return None

        # 模拟轮换（生产环境重新加密）
        new_ref = f"{credential_ref}_rotated_{uuid.uuid4().hex[:4]}"
        self._credentials[new_ref] = data.copy()
        self._credentials[new_ref]["key_version"] = str(int(_KEY_VERSION) + 1)
        self._credentials.pop(credential_ref, None)

        return new_ref

    def get_status(self, credential_ref: str) -> dict:
        """获取凭据状态（仅返回脱敏字段）"""
        data = self._credentials.get(credential_ref)
        if not data:
            return {"configured": False, "enabled": False, "last_verified": None}
        return {
            "configured": True,
            "enabled": True,
            "last_verified": data.get("created_at"),
        }

    def _encrypt(self, plaintext: str) -> str:
        """模拟加密（生产环境使用 KMS）"""
        return hashlib.sha256(f"{plaintext}:{_ENCRYPTION_KEY}".encode()).hexdigest()


# 全局单例
credential_service = BrowserCredentialService()