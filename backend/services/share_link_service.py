"""
报告分享链接服务

提供报告分享功能，支持密码保护和过期时间。
"""
import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import json

from sqlalchemy.orm import Session

try:
    from backend.models.db_models import ReportShareLink, WebsiteAuditReport
except ImportError:
    from models.db_models import ReportShareLink, WebsiteAuditReport


class ShareLinkService:
    """分享链接服务"""

    # Token 长度
    TOKEN_LENGTH = 32

    # 默认过期时间（30 天）
    DEFAULT_EXPIRY_DAYS = 30

    def __init__(self, db: Session = None):
        if db is None:
            from backend.core.database_config import db_manager
            db = db_manager.get_session()
        self.db = db

    def create_share_link(
        self,
        report_id: int,
        user_id: int,
        title: str = None,
        description: str = None,
        password: str = None,
        expires_in_days: int = None,
        allow_download: bool = False
    ) -> Optional[ReportShareLink]:
        """创建分享链接"""
        # 验证报告存在且属于该用户
        report = self.db.query(WebsiteAuditReport).filter(
            WebsiteAuditReport.id == report_id,
            WebsiteAuditReport.user_id == user_id
        ).first()

        if not report:
            return None

        # 生成安全的 Token
        token = self._generate_token()

        # 计算过期时间
        expires_at = None
        if expires_in_days:
            expires_at = datetime.now() + timedelta(days=expires_in_days)
        elif expires_in_days != 0:  # 0 表示不过期
            expires_at = datetime.now() + timedelta(days=self.DEFAULT_EXPIRY_DAYS)

        # 哈希密码
        password_hash = None
        if password:
            password_hash = self._hash_password(password)

        share_link = ReportShareLink(
            report_id=report_id,
            share_token=token,
            title=title or f"{report.domain} SEO 审计报告",
            description=description,
            password=password_hash,
            expires_at=expires_at,
            allow_download=allow_download,
        )

        self.db.add(share_link)
        self.db.commit()
        self.db.refresh(share_link)

        return share_link

    def get_share_link(self, token: str) -> Optional[ReportShareLink]:
        """通过 Token 获取分享链接"""
        return self.db.query(ReportShareLink).filter(
            ReportShareLink.share_token == token,
            ReportShareLink.is_active == True
        ).first()

    def verify_share_link(
        self,
        token: str,
        password: str = None
    ) -> Dict[str, Any]:
        """验证分享链接"""
        share_link = self.get_share_link(token)

        if not share_link:
            return {"valid": False, "error": "分享链接不存在或已失效"}

        # 检查过期
        if share_link.expires_at and share_link.expires_at < datetime.now():
            return {"valid": False, "error": "分享链接已过期"}

        # 检查密码
        if share_link.password:
            if not password:
                return {"valid": False, "error": "请输入访问密码", "requires_password": True}
            if not self._verify_password(password, share_link.password):
                return {"valid": False, "error": "密码错误"}

        return {
            "valid": True,
            "report_id": share_link.report_id,
            "requires_password": False
        }

    def access_share_link(self, token: str, password: str = None) -> Optional[Dict[str, Any]]:
        """访问分享链接（增加浏览计数）"""
        # 验证链接
        verification = self.verify_share_link(token, password)
        if not verification["valid"]:
            return verification

        share_link = self.get_share_link(token)
        if not share_link:
            return None

        # 增加浏览计数
        share_link.view_count += 1
        self.db.commit()

        # 获取报告数据
        report = self.db.query(WebsiteAuditReport).filter(
            WebsiteAuditReport.id == share_link.report_id
        ).first()

        if not report:
            return None

        # 构建返回数据
        return {
            "report_id": report.id,
            "title": share_link.title,
            "description": share_link.description,
            "domain": report.domain,
            "url": report.url,
            "seo_score_avg": float(report.seo_score_avg) if report.seo_score_avg else 0,
            "geo_score_avg": float(report.geo_score_avg) if report.geo_score_avg else 0,
            "total_pages": report.total_pages,
            "analyzed_pages": report.analyzed_pages,
            "issues_critical": report.issues_critical,
            "issues_warning": report.issues_warning,
            "issues_suggestion": report.issues_suggestion,
            "view_count": share_link.view_count,
            "allow_download": share_link.allow_download,
            "created_at": share_link.created_at.isoformat() if share_link.created_at else None,
            "expires_at": share_link.expires_at.isoformat() if share_link.expires_at else None,
            "report_data": json.loads(report.report_data) if report.report_data else None,
        }

    def update_share_link(
        self,
        token: str,
        user_id: int,
        title: str = None,
        description: str = None,
        password: str = None,
        expires_at: datetime = None,
        allow_download: bool = None,
        is_active: bool = None
    ) -> Optional[ReportShareLink]:
        """更新分享链接"""
        share_link = self._get_user_share_link(token, user_id)
        if not share_link:
            return None

        if title is not None:
            share_link.title = title
        if description is not None:
            share_link.description = description
        if password is not None:
            share_link.password = self._hash_password(password) if password else None
        if expires_at is not None:
            share_link.expires_at = expires_at
        if allow_download is not None:
            share_link.allow_download = allow_download
        if is_active is not None:
            share_link.is_active = is_active

        self.db.commit()
        self.db.refresh(share_link)

        return share_link

    def delete_share_link(self, token: str, user_id: int) -> bool:
        """删除分享链接"""
        share_link = self._get_user_share_link(token, user_id)
        if not share_link:
            return False

        self.db.delete(share_link)
        self.db.commit()
        return True

    def list_user_share_links(self, user_id: int, report_id: int = None) -> list:
        """列出用户的分享链接"""
        query = self.db.query(ReportShareLink).join(
            WebsiteAuditReport,
            ReportShareLink.report_id == WebsiteAuditReport.id
        ).filter(
            WebsiteAuditReport.user_id == user_id
        )

        if report_id:
            query = query.filter(ReportShareLink.report_id == report_id)

        return query.order_by(ReportShareLink.created_at.desc()).all()

    def get_share_link_info(self, token: str, user_id: int) -> Optional[Dict[str, Any]]:
        """获取分享链接信息（所有者视角）"""
        share_link = self._get_user_share_link(token, user_id)
        if not share_link:
            return None

        return {
            "token": share_link.share_token,
            "report_id": share_link.report_id,
            "title": share_link.title,
            "description": share_link.description,
            "has_password": share_link.password is not None,
            "expires_at": share_link.expires_at.isoformat() if share_link.expires_at else None,
            "view_count": share_link.view_count,
            "allow_download": share_link.allow_download,
            "is_active": share_link.is_active,
            "created_at": share_link.created_at.isoformat() if share_link.created_at else None,
            "share_url": f"/share/{share_link.share_token}",
        }

    def _get_user_share_link(self, token: str, user_id: int) -> Optional[ReportShareLink]:
        """获取属于用户的分享链接"""
        return self.db.query(ReportShareLink).join(
            WebsiteAuditReport,
            ReportShareLink.report_id == WebsiteAuditReport.id
        ).filter(
            ReportShareLink.share_token == token,
            WebsiteAuditReport.user_id == user_id
        ).first()

    def _generate_token(self) -> str:
        """生成安全的随机 Token"""
        random_bytes = secrets.token_bytes(self.TOKEN_LENGTH)
        timestamp = str(datetime.now().timestamp()).encode()
        return hashlib.sha256(random_bytes + timestamp).hexdigest()[:self.TOKEN_LENGTH * 2]

    def _hash_password(self, password: str) -> str:
        """哈希密码"""
        return hashlib.sha256(password.encode()).hexdigest()

    def _verify_password(self, password: str, password_hash: str) -> bool:
        """验证密码"""
        return self._hash_password(password) == password_hash
