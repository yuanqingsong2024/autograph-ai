import asyncio
import logging
import os
import re
from typing import Any, Dict, List, Optional
from datetime import datetime

from playwright.async_api import async_playwright, Browser, BrowserContext, Page, Error as PlaywrightError
from playwright_stealth import stealth

from backend.services.publishers.base_publisher import BasePublisher


class PlaywrightBasePublisher(BasePublisher):
    """
    Playwright 无头浏览器发布基类
    封装了浏览器环境初始化、防检测处理(Stealth)、Cookie 注入及错误截图等底层逻辑
    """

    def __init__(self, platform_name: str):
        super().__init__(platform_name)
        # 错误截图保存路径
        self.screenshot_dir = os.path.join(os.getcwd(), "logs", "screenshots")
        os.makedirs(self.screenshot_dir, exist_ok=True)

    async def validate_config(self, platform_config: dict[str, Any]) -> bool:
        """验证配置中是否包含有效的 cookies"""
        cookies = platform_config.get("cookies", "")
        return bool(cookies and isinstance(cookies, str) and len(cookies) > 10)

    def _parse_cookie_string(self, cookie_str: str, domain: str) -> List[Dict[str, str]]:
        """
        将浏览器里复制的 header cookie 字符串转换为 Playwright 可用的格式
        "name1=value1; name2=value2" -> [{"name": "name1", "value": "value1", "domain": "domain"}]
        """
        cookies = []
        if not cookie_str:
            return cookies

        pairs = cookie_str.split(";")
        for pair in pairs:
            if "=" in pair:
                name, value = pair.split("=", 1)
                cookies.append({
                    "name": name.strip(),
                    "value": value.strip(),
                    "domain": domain,
                    "path": "/"
                })
        return cookies

    async def _take_error_screenshot(self, page: Page, action_name: str) -> Optional[str]:
        """截取错误现场图片"""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"err_{self.platform_name}_{action_name}_{timestamp}.png"
            filepath = os.path.join(self.screenshot_dir, filename)
            await page.screenshot(path=filepath, full_page=True)
            self.logger.info(f"已保存错误截图: {filepath}")
            return filepath
        except Exception as e:
            self.logger.error(f"截图失败: {e}")
            return None

    async def _launch_browser(self, p: Any, headless: bool = True) -> Browser:
        """启动浏览器环境"""
        # 添加防指纹参数
        args = [
            '--disable-blink-features=AutomationControlled',
            '--disable-infobars',
            '--no-sandbox',
            '--disable-setuid-sandbox',
            '--window-size=1280,800',
        ]
        
        browser = await p.chromium.launch(
            headless=headless,
            args=args
        )
        return browser

    async def _wait_and_click(self, page: Page, selector: str, timeout: int = 15000):
        """带超时的等待并点击封装"""
        await page.wait_for_selector(selector, state="visible", timeout=timeout)
        await page.click(selector)

    async def _wait_and_fill(self, page: Page, selector: str, text: str, timeout: int = 15000):
        """带超时的等待并输入封装"""
        await page.wait_for_selector(selector, state="visible", timeout=timeout)
        await page.fill(selector, text)

    async def _wait_and_type(self, page: Page, selector: str, text: str, delay: int = 50, timeout: int = 15000):
        """带超时的等待并模拟真人键盘输入"""
        await page.wait_for_selector(selector, state="visible", timeout=timeout)
        await page.type(selector, text, delay=delay)
