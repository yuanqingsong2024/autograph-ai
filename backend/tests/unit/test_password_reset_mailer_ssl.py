#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""OBS-1c · 密码重置邮件 465 隐式 SSL（SMTP_USE_SSL 开关）单元测试。

背景：`password_reset_mailer._smtp_send()` 此前只走 `SMTP()` + 可选 `starttls()`，
无法支持 465 端口（隐式 SSL）。本卡新增 `smtp_use_ssl` 开关：
- True  ⇒ `smtplib.SMTP_SSL`（465），且**不得**再调 `starttls()`；
- False ⇒ 保持原有 `SMTP()` + 可选 `starttls()` 行为（回归红线，一行不改）。

⛔ 测试全程 **mock `smtplib`**（不真连网）；断言的是**被调用的对象与顺序**，
不是「没有抛异常」——否则实现退化成「永远 SMTP + starttls」也会假绿。

变异鉴别力：把实现的 `SMTP_SSL` 改回 `SMTP` ⇒ `test_ssl_true_uses_smtp_ssl`
与 `test_ssl_true_no_mixed_smtp_then_starttls` 必须变红（见 OBS-1c-report.md）。
"""

import asyncio
import smtplib
from unittest.mock import MagicMock, patch

import pytest

from backend.core.settings import settings
from backend.services import password_reset_mailer


def _configured(monkeypatch):
    """把 settings 配成「已配置」状态，让 send_password_reset_email 走到 _smtp_send。"""
    monkeypatch.setattr(settings, "smtp_host", "smtp.example.com")
    monkeypatch.setattr(settings, "smtp_from", "noreply@example.com")
    monkeypatch.setattr(settings, "smtp_port", 465)
    monkeypatch.setattr(settings, "smtp_username", "user@example.com")
    monkeypatch.setattr(settings, "smtp_password", "secret")  # 测试假凭据，非真实


def _ctx(inst):
    """让 MagicMock 实例作为 context manager 时 __enter__ 返回自身（模拟 smtplib.SMTP/SMTP_SSL）。"""
    inst.__enter__ = MagicMock(return_value=inst)
    inst.__exit__ = MagicMock(return_value=False)
    return inst


def _run_send():
    """同步驱动 async send_password_reset_email（内部 to_thread 跑 _smtp_send）。"""
    asyncio.run(
        password_reset_mailer.send_password_reset_email(
            "to@example.com", "https://x/reset-password?token=abc", expire_minutes=60
        )
    )


class TestSmtpSslSwitch:
    """4 条核心路径：SSL/STARTTLS/明文，断言被调用的对象与顺序。"""

    def test_ssl_true_uses_smtp_ssl_and_skips_starttls(self, monkeypatch):
        """smtp_use_ssl=True ⇒ 走 SMTP_SSL，且不调用 starttls。"""
        _configured(monkeypatch)
        monkeypatch.setattr(settings, "smtp_use_ssl", True)
        monkeypatch.setattr(settings, "smtp_use_tls", True)

        ssl_instance = _ctx(MagicMock())
        with patch.object(smtplib, "SMTP_SSL", return_value=ssl_instance) as mock_ssl, \
             patch.object(smtplib, "SMTP") as mock_plain:
            _run_send()

        mock_ssl.assert_called_once_with("smtp.example.com", 465, timeout=30)
        mock_plain.assert_not_called()  # ⛔ 不得回退到 SMTP()
        ssl_instance.starttls.assert_not_called()  # ⛔ SSL 路径不得 starttls
        ssl_instance.login.assert_called_once_with("user@example.com", "secret")
        ssl_instance.send_message.assert_called_once()

    def test_no_ssl_with_tls_uses_smtp_and_starttls(self, monkeypatch):
        """smtp_use_ssl=False + smtp_use_tls=True ⇒ 走 SMTP 且调用 starttls（原有路径）。"""
        _configured(monkeypatch)
        monkeypatch.setattr(settings, "smtp_use_ssl", False)
        monkeypatch.setattr(settings, "smtp_use_tls", True)

        plain_instance = _ctx(MagicMock())
        with patch.object(smtplib, "SMTP_SSL") as mock_ssl, \
             patch.object(smtplib, "SMTP", return_value=plain_instance) as mock_plain:
            _run_send()

        mock_plain.assert_called_once_with("smtp.example.com", 465, timeout=30)
        mock_ssl.assert_not_called()
        plain_instance.starttls.assert_called_once_with()
        plain_instance.login.assert_called_once_with("user@example.com", "secret")
        plain_instance.send_message.assert_called_once()

    def test_no_ssl_no_tls_plaintext_path(self, monkeypatch):
        """smtp_use_ssl=False + smtp_use_tls=False ⇒ 走 SMTP 且不调 starttls（明文路径，本地 sink）。"""
        _configured(monkeypatch)
        monkeypatch.setattr(settings, "smtp_use_ssl", False)
        monkeypatch.setattr(settings, "smtp_use_tls", False)

        plain_instance = _ctx(MagicMock())
        with patch.object(smtplib, "SMTP", return_value=plain_instance) as mock_plain:
            _run_send()

        mock_plain.assert_called_once_with("smtp.example.com", 465, timeout=30)
        plain_instance.starttls.assert_not_called()
        plain_instance.login.assert_called_once_with("user@example.com", "secret")
        plain_instance.send_message.assert_called_once()

    def test_ssl_true_no_mixed_smtp_then_starttls(self, monkeypatch):
        """smtp_use_ssl=True 时 ⛔ 不得出现「先 SMTP 再 starttls」的混合调用。"""
        _configured(monkeypatch)
        monkeypatch.setattr(settings, "smtp_use_ssl", True)
        monkeypatch.setattr(settings, "smtp_use_tls", True)

        ssl_instance = _ctx(MagicMock())
        with patch.object(smtplib, "SMTP_SSL", return_value=ssl_instance), \
             patch.object(smtplib, "SMTP") as mock_plain:
            _run_send()

        # 混合调用即违规：既开 SMTP_SSL 又碰 starttls，或又回退开 SMTP
        mock_plain.assert_not_called()
        ssl_instance.starttls.assert_not_called()

    def test_ssl_true_tls_flag_ignored_no_error(self, monkeypatch):
        """smtp_use_ssl=True 且 smtp_use_tls=True 同时成立 ⇒ 允许，TLS 开关被忽略，不报错阻断。"""
        _configured(monkeypatch)
        monkeypatch.setattr(settings, "smtp_use_ssl", True)
        monkeypatch.setattr(settings, "smtp_use_tls", True)

        ssl_instance = _ctx(MagicMock())
        with patch.object(smtplib, "SMTP_SSL", return_value=ssl_instance):
            # 不抛异常即通过（TLS 开关对该路径无意义，被静默忽略）
            _run_send()

        ssl_instance.starttls.assert_not_called()
        ssl_instance.send_message.assert_called_once()

    def test_default_false_keeps_legacy_behavior(self, monkeypatch):
        """默认（不配 SMTP_USE_SSL）⇒ smtp_use_ssl=False ⇒ 走原有 SMTP 路径，行为不变。"""
        _configured(monkeypatch)
        # 不显式 setattr smtp_use_ssl，验证 settings 默认值为 False
        assert settings.smtp_use_ssl is False

        plain_instance = _ctx(MagicMock())
        monkeypatch.setattr(settings, "smtp_use_tls", True)
        with patch.object(smtplib, "SMTP_SSL") as mock_ssl, \
             patch.object(smtplib, "SMTP", return_value=plain_instance):
            _run_send()

        mock_ssl.assert_not_called()
        plain_instance.starttls.assert_called_once_with()
