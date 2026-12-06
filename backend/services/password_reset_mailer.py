#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
密码重置邮件发送层（OBS-1）

职责：把「一次性重置链接」投递到用户邮箱。设计要点：
- 可注入/可配置：发送函数引用模块级 `send_password_reset_email`，测试可 monkeypatch 替换，
  生产走默认 SMTP 实现。
- ⛔ 未配置 SMTP（`smtp_host` 为空）**不得静默假成功**：抛 `EmailNotConfiguredError`，
  由调用方决定对外话术（对用户仍返回成功以不泄露账号存在性，但日志明确记录未投递）。
- 真实外发投递依赖用户在 `deploy/docker/.env.test` 配置 `SMTP_*` 凭据（本仓/线上均无）。
"""

import logging
import smtplib
from email.message import EmailMessage
from typing import Optional

from backend.core.settings import settings

logger = logging.getLogger(__name__)


class EmailNotConfiguredError(RuntimeError):
    """SMTP 未配置（smtp_host 为空）⇒ 无法真实投递，明确报错而非静默假成功。"""


class EmailSendError(RuntimeError):
    """SMTP 已配置但投递失败（网络/认证/被拒等）。"""


def is_email_configured() -> bool:
    """判断邮件服务是否已配置（smtp_host 与 smtp_from 均非空才算配置）。"""
    return bool(settings.smtp_host.strip() and settings.smtp_from.strip())


def build_reset_link(token: str) -> str:
    """拼装前端重置链接：`{base}/reset-password?token={token}`。

    base 取 `password_reset_frontend_base`，为空则回退 `api_base_url`。
    """
    base = (settings.password_reset_frontend_base or settings.api_base_url or "").rstrip("/")
    return f"{base}/reset-password?token={token}"


def build_reset_email(to_email: str, reset_link: str, expire_minutes: int) -> EmailMessage:
    """构造重置邮件（含一次性链接 + 有效期 + 「非本人请忽略」）。"""
    msg = EmailMessage()
    msg["Subject"] = "重置你的登录密码"
    msg["From"] = settings.smtp_from
    msg["To"] = to_email
    body = (
        "你好，\n\n"
        "我们收到了重置你账户密码的请求。请点击下面的链接设置新密码：\n\n"
        f"{reset_link}\n\n"
        f"该链接为一次性使用，{expire_minutes} 分钟内有效。超时后请重新申请。\n\n"
        "如果这不是你本人的操作，请忽略本邮件，你的密码不会被更改。\n"
    )
    msg.set_content(body)
    return msg


async def send_password_reset_email(
    to_email: str, reset_link: str, expire_minutes: Optional[int] = None
) -> None:
    """通过 SMTP 发送密码重置邮件（默认实现，可被测试 monkeypatch 替换）。

    Raises:
        EmailNotConfiguredError: SMTP 未配置（不得静默假成功）。
        EmailSendError: 已配置但投递失败。
    """
    if not is_email_configured():
        raise EmailNotConfiguredError(
            "邮件服务未配置（SMTP_HOST/SMTP_FROM 为空），无法发送重置邮件"
        )
    if expire_minutes is None:
        expire_minutes = settings.password_reset_token_expire_minutes

    msg = build_reset_email(to_email, reset_link, expire_minutes)

    def _smtp_send() -> None:
        # ── 连接建立：两条路径二选一 ──────────────────────────────────────
        # - smtp_use_ssl=True  ⇒ SMTP_SSL（465 隐式 SSL，连接即 TLS 握手）；
        #   此路径**不得**再调 starttls()（对 SMTP_SSL 调 starttls 会报错）。
        #   ⚠️ SSL 路径下 smtp_use_tls 被忽略（SSL 本身已加密，TLS 开关无意义），不报错阻断。
        # - smtp_use_ssl=False ⇒ 保持原有行为：SMTP() + 可选 starttls()（默认路径，回归红线）。
        if settings.smtp_use_ssl:
            server_obj = smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=30)
        else:
            server_obj = smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=30)
        # ⛔ 非 SSL 路径（SMTP + 可选 STARTTLS）的既有行为一行不改（回归红线）；
        #   两条路径共用下方同一套 login() / send_message() 逻辑。
        with server_obj as server:
            if not settings.smtp_use_ssl and settings.smtp_use_tls:
                try:
                    server.starttls()
                except smtplib.SMTPNotSupportedError:
                    logger.warning("SMTP 服务器不支持 STARTTLS，已以明文继续（仅测试环境）")
            if settings.smtp_username and settings.smtp_password:
                server.login(settings.smtp_username, settings.smtp_password)
            server.send_message(msg)

    try:
        # SMTP 是阻塞 IO，丢线程池避免卡事件循环
        import asyncio

        await asyncio.to_thread(_smtp_send)
    except Exception as e:  # noqa: BLE001 - 统一归一为 EmailSendError
        raise EmailSendError(f"重置邮件投递失败: {e}") from e

    logger.info(f"密码重置邮件已投递至 {to_email}")
