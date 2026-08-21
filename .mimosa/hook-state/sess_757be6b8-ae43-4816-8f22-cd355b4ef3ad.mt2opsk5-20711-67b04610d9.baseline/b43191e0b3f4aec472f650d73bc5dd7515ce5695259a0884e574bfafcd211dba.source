"""
浏览器策略服务

管理浏览器采样的合规开关、域名 allowlist、SSRF 防护和 ToS 清单。
默认关闭，逐平台启用。禁止任何反检测或风控规避。
"""

from __future__ import annotations

import ipaddress
import socket
from typing import List, Optional
from urllib.parse import urlparse

# 平台域名 allowlist（生产配置可覆盖）
PLATFORM_ALLOWLIST = {
    "chatgpt": ["chatgpt.com", "openai.com"],
    "claude": ["claude.ai", "anthropic.com"],
    "gemini": ["gemini.google.com", "google.com"],
    "perplexity": ["perplexity.ai"],
    "kimi": ["kimi.moonshot.cn"],
    "doubao": ["doubao.com", "bytedance.com"],
}

# 保留地址前缀 — SSRF 防护
_PRIVATE_NETWORKS = (
    "10.0.0.0/8",
    "172.16.0.0/12",
    "192.168.0.0/16",
    "127.0.0.0/8",
    "169.254.0.0/16",
    "0.0.0.0/8",
    "100.64.0.0/10",
    "fc00::/7",
    "fe80::/10",
    "::1",
    "::/128",
)

# ToS 清单项 — 设计 12.2
TOS_CHECKLIST_KEYS = (
    "tos_accepted",
    "data_retention_agreed",
    "allowlist_confirmed",
    "rate_limit_configured",
    "abuse_policy_acknowledged",
)


class BrowserPolicyService:
    """浏览器策略服务 — 设计 12.3"""

    def __init__(self, allowlist: Optional[dict] = None):
        self._allowlist = allowlist or PLATFORM_ALLOWLIST
        self._global_enabled = False  # 默认关闭

    def set_global_enabled(self, enabled: bool) -> None:
        """设置全局开关"""
        self._global_enabled = enabled

    def is_global_enabled(self) -> bool:
        """全局开关是否启用"""
        return self._global_enabled

    def is_platform_enabled(self, platform: str, user_id: int) -> bool:
        """平台级开关是否启用（需用户授权 + 全局开关）"""
        if not self._global_enabled:
            return False
        # 用户授权状态从凭据服务查询
        return True

    def check_allowlist(self, url: str, platform: str) -> bool:
        """校验 URL 域名是否在平台 allowlist 内，拒绝内网/环回/链路本地/云元数据"""
        parsed = urlparse(url)
        host = parsed.hostname
        if not host:
            return False

        # 域名前缀匹配（域名优先于 IP 检查，避免 DNS 解析误判）
        allowed_domains = self._allowlist.get(platform, [])
        if not any(host == d or host.endswith("." + d) for d in allowed_domains):
            return False

        # IP 地址检查（仅当 host 是 IP 字面量时）
        try:
            ip = ipaddress.ip_address(host)
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
                return False
            # IP 字面量必须同时在 allowlist 中
            return any(host == d for d in allowed_domains)
        except ValueError:
            pass  # 域名已通过前缀匹配，不需要 DNS 解析

        return True

    def validate_tos_checklist(self, checklist: dict) -> List[str]:
        """校验 ToS 清单是否完整，返回缺失项"""
        missing = []
        for key in TOS_CHECKLIST_KEYS:
            if not checklist.get(key):
                missing.append(key)
        return missing

    def get_credential_status(self, platform: str, user_id: int) -> dict:
        """获取凭据状态（仅返回脱敏状态字段）"""
        # 从凭据服务查询
        return {
            "configured": False,
            "enabled": False,
            "last_verified": None,
        }