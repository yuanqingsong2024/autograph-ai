import asyncio
import os
from typing import Any, Dict

from playwright.async_api import async_playwright
from playwright_stealth import stealth

from backend.services.publishers.playwright_base import PlaywrightBasePublisher


class ToutiaoPlaywrightPublisher(PlaywrightBasePublisher):
    """
    今日头条创作者后台 Playwright 自动化发文适配器
    
    用于发布头条文章（非微头条），处理富文本输入与单图封面配置
    """

    def __init__(self):
        super().__init__("toutiao")
        self.publish_url = "https://mp.toutiao.com/profile_v4/graphic/publish"

    async def publish(
        self, content_data: Dict[str, Any], platform_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """执行发布到头条号"""

        if not await self.validate_config(platform_config):
            return {"success": False, "error": "无效的头条号平台配置(缺少 Cookie)"}

        raw_cookies = platform_config.get("cookies", "")
        cookies = self._parse_cookie_string(raw_cookies, domain=".toutiao.com")

        async with async_playwright() as p:
            browser = await self._launch_browser(p, headless=True)
            context = await browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            )
            
            try:
                if cookies:
                    await context.add_cookies(cookies)

                page = await context.new_page()
                await stealth(page)

                self.logger.info("正在导航至头条号发文页面...")
                await page.goto(self.publish_url, wait_until="networkidle", timeout=30000)

                # 检查登录状态：如果URL重定向到登录或页面出现密码输入框
                if "login" in page.url or await page.query_selector('text="密码登录"'):
                    self.logger.error("头条号 Cookie 获取或已失效，需重新登录")
                    await self._take_error_screenshot(page, "login_failed")
                    return {"success": False, "error": "头条号 Cookie已失效，请重新登录"}

                # --- 1. 填写标题 ---
                self.logger.info("填写标题...")
                title = content_data.get("title", "")
                title = self._truncate_content(title, 30)  # 头条通常限制更严格
                try:
                    # 头条编辑器通常的标题框
                    title_selector = '.textarea-title'
                    # Prosemirror 标题框
                    await self._wait_and_fill(page, title_selector, title)
                except Exception as e:
                    self.logger.warning(f"标题填入失败，尝试备用选择器: {e}")
                    try:
                        await self._wait_and_fill(page, 'input[placeholder*="标题"]', title)
                    except Exception:
                        pass

                # --- 2. 填写正文 (富文本组件) ---
                self.logger.info("填写正文...")
                # 头条后台采用复杂的富文本编辑器 (通常是 ProseMirror 变体)
                # 直接注入 HTML 或纯文本
                content_html = content_data.get("content", "").replace('\n', '<br>')
                editor_selector = '.ProseMirror'
                
                try:
                    await page.wait_for_selector(editor_selector, state="visible", timeout=10000)
                    
                    # 最暴力但有效的办法是通过 JS 设置其 innerHTML
                    await page.evaluate(f"document.querySelector('{editor_selector}').innerHTML = `{content_html}`")
                    
                    # 触发一次输入事件，让框架接管并更新字数统计等状态
                    await page.type(editor_selector, " ")
                    await page.keyboard.press("Backspace")
                except Exception as e:
                    self.logger.error(f"正文输入失败: {e}")
                    await self._take_error_screenshot(page, "fill_content_err")
                    return {"success": False, "error": "正文编辑框查找或写入失败"}

                # --- 3. 智能选择单图封面 ---
                self.logger.info("配置封面...")
                try:
                    # 头条通常默认选择"单图"并尝试从正文抓取
                    # 此处模拟点击"单图"封面类型的单选框
                    await self._wait_and_click(page, 'text="单图"', timeout=5000)
                except Exception as e:
                    self.logger.info(f"设置单图封面跳过或超时: {e}")

                # --- 4. 点击发布 ---
                self.logger.info("点击发布按钮...")
                try:
                    # 获取底部的发布按钮
                    submit_btn = page.locator('button:has-text("发布")').last
                    await submit_btn.click()
                    
                    # 等待发布状态
                    self.logger.info("等待文章提交通知...")
                    # 头条号发布往往有个二次确定的弹窗或者跳到文章管理列表
                    # 我们简单等待 5s 环境稳定
                    await asyncio.sleep(5)
                    
                    # 如果页面出现提示表示被拒，否则认为提交成功
                    if await page.query_selector('text="标题不能为空"'):
                        raise Exception("标题验证未通过")
                        
                    return {
                        "success": True, 
                        "post_id": "auto_published", 
                        "url": "https://mp.toutiao.com/profile_v4/graphic/articles", 
                        "error": None
                    }
                except Exception as e:
                    self.logger.error(f"点击发布超时失败: {e}")
                    err_path = await self._take_error_screenshot(page, "click_publish_err")
                    return {"success": False, "error": f"点击发布报错, 截图: {err_path}"}

            except Exception as e:
                self.logger.error(f"头条号发布流程致命异常: {e}")
                return {"success": False, "error": f"头条发布环境异常: {str(e)}"}
            finally:
                await browser.close()
