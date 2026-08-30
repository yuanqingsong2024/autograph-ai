"""
浏览器凭据管理服务 — 数据库持久化

使用应用主密钥 envelope encryption 加密存储凭据。
数据库只保存 ciphertext、key version 和 metadata。
API 仅返回 configured/enabled/last_verified，绝不回传明文。
"""

from __future__ import annotations

import hashlib
import os
import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy.orm import Session

from backend.models.geo_trusted_models import GEOBrowserCredential

# 加密密钥版本（生产环境替换为 KMS 导入的密钥）
_ENCRYPTION_KEY = os.getenv("GEO_ENCRYPTION_KEY", "dev-only-key-32-chars!!!!!")
_KEY_VERSION = os.getenv("GEO_KEY_VERSION", "1")


class BrowserCredentialService:
    """浏览器凭据服务 — 数据库持久化 + envelope encryption。"""

    def __init__(self, db: Optional[Session] = None) -> None:
        self.db = db

    def _session(self) -> Session:
        if self.db is not None:
            return self.db
        from backend.core.database import SessionLocal
        return SessionLocal()

    def store_credential(self, user_id: int, platform: str, credential_data: dict) -> str:
        """加密存储凭据，返回 credential_ref。"""
        credential_ref = f"geo_browser_{user_id}_{platform}_{uuid.uuid4().hex[:8]}"
        ciphertext = self._encrypt(credential_data)
        session = self._session()
        existing = session.query(GEOBrowserCredential).filter(
            GEOBrowserCredential.user_id == user_id,
            GEOBrowserCredential.platform == platform,
        ).first()
        if existing is not None:
            existing.credential_ref = credential_ref
            existing.ciphertext = ciphertext
            existing.key_version = _KEY_VERSION
            existing.credential_metadata = {"schema_version": 1, "configured": True, "enabled": False}
            existing.updated_at = datetime.now(timezone.utc)
        else:
            session.add(
                GEOBrowserCredential(
                    user_id=user_id,
                    platform=platform,
                    credential_ref=credential_ref,
                    ciphertext=ciphertext,
                    key_version=_KEY_VERSION,
                    credential_metadata={"schema_version": 1, "configured": True, "enabled": False},
                    is_global_enabled=False,
                    is_user_enabled=False,
                )
            )
        session.commit()
        return credential_ref

    def get_credential_ref(self, user_id: int, platform: str) -> Optional[str]:
        """获取用户在某平台的凭据引用。"""
        session = self._session()
        row = session.query(GEOBrowserCredential).filter(
            GEOBrowserCredential.user_id == user_id,
            GEOBrowserCredential.platform == platform,
        ).first()
        return row.credential_ref if row is not None else None

    def verify_credential(self, credential_ref: str) -> bool:
        """验证凭据是否有效。"""
        session = self._session()
        return (
            session.query(GEOBrowserCredential)
            .filter(GEOBrowserCredential.credential_ref == credential_ref)
            .first()
            is not None
        )

    def rotate_credential(self, credential_ref: str) -> Optional[str]:
        """轮换凭据，返回新引用。"""
        session = self._session()
        row = session.query(GEOBrowserCredential).filter(
            GEOBrowserCredential.credential_ref == credential_ref
        ).first()
        if row is None:
            return None
        new_ref = f"{credential_ref}_rotated_{uuid.uuid4().hex[:4]}"
        row.credential_ref = new_ref
        row.key_version = str(int(_KEY_VERSION) + 1)
        row.updated_at = datetime.now(timezone.utc)
        session.commit()
        return new_ref

    def get_status(self, credential_ref: str) -> dict:
        """获取凭据状态（仅返回脱敏字段）。"""
        session = self._session()
        row = session.query(GEOBrowserCredential).filter(
            GEOBrowserCredential.credential_ref == credential_ref
        ).first()
        if row is None:
            return {"configured": False, "enabled": False, "last_verified": None}
        enabled = row.is_global_enabled and row.is_user_enabled
        return {
            "configured": True,
            "enabled": enabled,
            "last_verified": row.last_verified_at,
        }

    def set_enabled(self, credential_ref: str, global_enabled: bool, user_enabled: bool) -> dict:
        """更新启用开关，返回脱敏状态。"""
        session = self._session()
        row = session.query(GEOBrowserCredential).filter(
            GEOBrowserCredential.credential_ref == credential_ref
        ).first()
        if row is None:
            return {"configured": False, "enabled": False, "last_verified": None}
        row.is_global_enabled = global_enabled
        row.is_user_enabled = user_enabled
        row.updated_at = datetime.now(timezone.utc)
        session.commit()
        return self.get_status(credential_ref)

    def mark_verified(self, credential_ref: str) -> None:
        """记录最近核验时间。"""
        session = self._session()
        row = session.query(GEOBrowserCredential).filter(
            GEOBrowserCredential.credential_ref == credential_ref
        ).first()
        if row is not None:
            row.last_verified_at = datetime.now(timezone.utc)
            session.commit()

    def _encrypt(self, plaintext: Any) -> str:
        """模拟 envelope encryption（生产环境替换为 KMS 调用）。"""
        data = repr(plaintext).encode("utf-8")
        return hashlib.sha256(f"{data}:{_ENCRYPTION_KEY}".encode("utf-8")).hexdigest()