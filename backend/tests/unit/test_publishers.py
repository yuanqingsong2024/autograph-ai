"""
发布器单元测试

测试所有发布器的核心功能：
- Playwright 基类功能
- Cookie 解析
- 配置验证
- 发布流程（Mock Playwright）
- 错误处理
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch, call
import os
from datetime import datetime

# 导入发布器基类
from backend.services.publishers.base_publisher import BasePublisher

# Playwright 为可选依赖：未安装时跳过 Playwright 相关测试，而非采集失败
try:
    from backend.services.publishers.playwright_base import PlaywrightBasePublisher
    _PLAYWRIGHT_AVAILABLE = True
except ImportError:  # pragma: no cover - 环境依赖
    _PLAYWRIGHT_AVAILABLE = False
    PlaywrightBasePublisher = None  # type: ignore

skip_no_playwright = pytest.mark.skipif(
    not _PLAYWRIGHT_AVAILABLE,
    reason="playwright 未安装（可选依赖，见 requirements-optional.txt）",
)


# ==================== 基础发布器测试 ====================

class TestBasePublisher:
    """测试基础发布器类"""
    
    def test_init(self):
        """测试初始化"""
        # 创建一个具体实现来测试抽象类
        class ConcretePublisher(BasePublisher):
            async def publish(self, content_data, platform_config):
                return {"success": True}
            
            async def validate_config(self, platform_config):
                return True
        
        publisher = ConcretePublisher("test_platform")
        assert publisher.platform_name == "test_platform"
        assert publisher.logger.name == "publisher.test_platform"
    
    def test_truncate_content(self):
        """测试内容截断功能"""
        class ConcretePublisher(BasePublisher):
            async def publish(self, content_data, platform_config):
                return {"success": True}
            
            async def validate_config(self, platform_config):
                return True
        
        publisher = ConcretePublisher("test")
        
        # 测试短内容（无需截断）
        short_text = "短内容"
        result = publisher._truncate_content(short_text, 10)
        assert result == "短内容"
        
        # 测试长内容（需要截断）
        long_text = "这是一段非常长的内容" * 10
        result = publisher._truncate_content(long_text, 20)
        assert len(result) == 20
        assert result.endswith("...")
    
    def test_truncate_html_content(self):
        """测试 HTML 内容截断（去除标签）"""
        class ConcretePublisher(BasePublisher):
            async def publish(self, content_data, platform_config):
                return {"success": True}
            
            async def validate_config(self, platform_config):
                return True
        
        publisher = ConcretePublisher("test")
        
        # 测试 HTML 内容
        html_text = "<p>这是<strong>HTML</strong>内容</p>"
        result = publisher._truncate_content(html_text, 20)
        assert "<p>" not in result
        assert "<strong>" not in result
        assert "这是HTML内容" in result


# ==================== Playwright 基类测试 ====================

@skip_no_playwright
class TestPlaywrightBasePublisher:
    """测试 Playwright 基础发布器类"""
    
    @pytest.fixture
    def playwright_publisher(self):
        """创建 Playwright 发布器实例"""
        class ConcretePlaywrightPublisher(PlaywrightBasePublisher):
            async def publish(self, content_data, platform_config):
                return {"success": True}
        
        return ConcretePlaywrightPublisher("test_platform")
    
    def test_init(self, playwright_publisher):
        """测试初始化"""
        assert playwright_publisher.platform_name == "test_platform"
        assert os.path.exists(playwright_publisher.screenshot_dir)
    
    @pytest.mark.asyncio
    async def test_validate_config_valid(self, playwright_publisher):
        """测试有效配置验证"""
        config = {"cookies": "session_id=abc123; user_token=xyz789"}
        result = await playwright_publisher.validate_config(config)
        assert result is True
    
    @pytest.mark.asyncio
    async def test_validate_config_invalid_empty(self, playwright_publisher):
        """测试无效配置验证 - 空 Cookie"""
        config = {"cookies": ""}
        result = await playwright_publisher.validate_config(config)
        assert result is False
    
    @pytest.mark.asyncio
    async def test_validate_config_invalid_short(self, playwright_publisher):
        """测试无效配置验证 - Cookie 太短"""
        config = {"cookies": "abc"}
        result = await playwright_publisher.validate_config(config)
        assert result is False
    
    @pytest.mark.asyncio
    async def test_validate_config_missing(self, playwright_publisher):
        """测试无效配置验证 - 缺少 Cookie"""
        config = {}
        result = await playwright_publisher.validate_config(config)
        assert result is False
    
    def test_parse_cookie_string(self, playwright_publisher):
        """测试 Cookie 字符串解析"""
        cookie_str = "session_id=abc123; user_token=xyz789; lang=zh_CN"
        domain = ".example.com"
        
        cookies = playwright_publisher._parse_cookie_string(cookie_str, domain)
        
        assert len(cookies) == 3
        assert cookies[0]["name"] == "session_id"
        assert cookies[0]["value"] == "abc123"
        assert cookies[0]["domain"] == ".example.com"
        assert cookies[0]["path"] == "/"
        
        assert cookies[1]["name"] == "user_token"
        assert cookies[1]["value"] == "xyz789"
        
        assert cookies[2]["name"] == "lang"
        assert cookies[2]["value"] == "zh_CN"
    
    def test_parse_cookie_string_empty(self, playwright_publisher):
        """测试解析空 Cookie 字符串"""
        cookies = playwright_publisher._parse_cookie_string("", ".example.com")
        assert cookies == []
    
    def test_parse_cookie_string_malformed(self, playwright_publisher):
        """测试解析格式错误的 Cookie"""
        cookie_str = "invalid_cookie_without_equals"
        cookies = playwright_publisher._parse_cookie_string(cookie_str, ".example.com")
        assert cookies == []
    
    @pytest.mark.asyncio
    async def test_take_error_screenshot(self, playwright_publisher, mocker):
        """测试错误截图功能"""
        # Mock Page 对象
        mock_page = AsyncMock()
        mock_page.screenshot = AsyncMock()
        
        result = await playwright_publisher._take_error_screenshot(mock_page, "test_action")
        
        # 验证截图被调用
        mock_page.screenshot.assert_called_once()
        call_args = mock_page.screenshot.call_args
        assert "err_test_platform_test_action" in call_args.kwargs["path"]
        assert call_args.kwargs["full_page"] is True
        
        # 验证返回路径
        assert result is not None
        assert "err_test_platform_test_action" in result
    
    @pytest.mark.asyncio
    async def test_take_error_screenshot_failure(self, playwright_publisher, mocker):
        """测试截图失败的情况"""
        mock_page = AsyncMock()
        mock_page.screenshot = AsyncMock(side_effect=Exception("Screenshot failed"))
        
        result = await playwright_publisher._take_error_screenshot(mock_page, "test_action")
        
        # 截图失败应返回 None
        assert result is None


# ==================== 小红书发布器测试 ====================

@skip_no_playwright
class TestXiaohongshuPublisher:
    """测试小红书发布器"""
    
    @pytest.fixture
    def xiaohongshu_publisher(self):
        """创建小红书发布器实例"""
        from backend.services.publishers.xiaohongshu_playwright import XiaohongshuPlaywrightPublisher
        return XiaohongshuPlaywrightPublisher()
    
    def test_init(self, xiaohongshu_publisher):
        """测试初始化"""
        assert xiaohongshu_publisher.platform_name == "xiaohongshu"
        assert xiaohongshu_publisher.publish_url == "https://creator.xiaohongshu.com/publish/publish"
    
    @pytest.mark.asyncio
    async def test_validate_config_valid(self, xiaohongshu_publisher):
        """测试有效配置"""
        config = {"cookies": "web_session=abc123456789"}
        result = await xiaohongshu_publisher.validate_config(config)
        assert result is True
    
    @pytest.mark.asyncio
    async def test_publish_invalid_config(self, xiaohongshu_publisher):
        """测试无效配置的发布"""
        content_data = {"title": "测试标题", "content": "测试内容"}
        platform_config = {"cookies": ""}
        
        result = await xiaohongshu_publisher.publish(content_data, platform_config)
        
        assert result["success"] is False
        assert "无效的平台配置" in result["error"]


# ==================== 微信公众号发布器测试 ====================

class TestWechatPublisher:
    """测试微信公众号发布器"""
    
    @pytest.fixture
    def wechat_publisher(self):
        """创建微信公众号发布器实例"""
        from backend.services.publishers.wechat_publisher import WeChatPublisher
        return WeChatPublisher()
    
    def test_init(self, wechat_publisher):
        """测试初始化"""
        assert wechat_publisher.platform_name == "wechat"
    
    @pytest.mark.asyncio
    async def test_publish_invalid_config(self, wechat_publisher):
        """测试无效配置的发布"""
        content_data = {"title": "测试标题", "content": "测试内容"}
        platform_config = {}  # 缺少 app_id 和 app_secret
        
        result = await wechat_publisher.publish(content_data, platform_config)
        
        assert result["success"] is False
        assert "配置缺失" in result["error"] or "app_id" in result["error"]


# ==================== 今日头条发布器测试 ====================

@skip_no_playwright
class TestToutiaoPublisher:
    """测试今日头条发布器"""
    
    @pytest.fixture
    def toutiao_publisher(self):
        """创建今日头条发布器实例"""
        from backend.services.publishers.toutiao_playwright import ToutiaoPlaywrightPublisher
        return ToutiaoPlaywrightPublisher()
    
    def test_init(self, toutiao_publisher):
        """测试初始化"""
        assert toutiao_publisher.platform_name == "toutiao"
    
    @pytest.mark.asyncio
    async def test_validate_config_valid(self, toutiao_publisher):
        """测试有效配置"""
        config = {"cookies": "sessionid=abc123456789"}
        result = await toutiao_publisher.validate_config(config)
        assert result is True
    
    @pytest.mark.asyncio
    async def test_publish_invalid_config(self, toutiao_publisher):
        """测试无效配置的发布"""
        content_data = {"title": "测试标题", "content": "测试内容"}
        platform_config = {"cookies": ""}
        
        result = await toutiao_publisher.publish(content_data, platform_config)
        
        assert result["success"] is False
        assert "无效" in result["error"] or "Cookie" in result["error"]


# ==================== 发布器工厂测试 ====================

class TestPublisherFactory:
    """测试发布器工厂"""

    def test_get_wechat_publisher(self):
        """测试获取微信公众号发布器"""
        from backend.services.publishers.publisher_factory import PublisherFactory
        from backend.services.publishers.wechat_publisher import WeChatPublisher

        publisher = PublisherFactory.get_publisher("wechat")
        assert isinstance(publisher, WeChatPublisher)

    def test_get_weibo_publisher(self):
        """测试获取微博发布器"""
        from backend.services.publishers.publisher_factory import PublisherFactory
        from backend.services.publishers.weibo_publisher import WeiboPublisher

        publisher = PublisherFactory.get_publisher("weibo")
        assert isinstance(publisher, WeiboPublisher)

    def test_get_unknown_publisher(self):
        """测试获取未知发布器"""
        from backend.services.publishers.publisher_factory import PublisherFactory

        publisher = PublisherFactory.get_publisher("unknown_platform")
        assert publisher is None

    def test_get_supported_platforms(self):
        """测试获取支持的平台列表（playwright 缺失时只含非浏览器平台）"""
        from backend.services.publishers.publisher_factory import PublisherFactory

        platforms = PublisherFactory.get_supported_platforms()
        assert isinstance(platforms, list)
        assert len(platforms) > 0
        # wechat/weibo 不依赖 playwright，必定注册
        assert "wechat" in platforms
        assert "weibo" in platforms
        # xiaohongshu/toutiao 依赖 playwright，仅在 playwright 可用时注册
        if _PLAYWRIGHT_AVAILABLE:
            assert "xiaohongshu" in platforms
            assert "toutiao" in platforms

    @skip_no_playwright
    def test_get_xiaohongshu_publisher(self):
        """测试获取小红书发布器（需 playwright）"""
        from backend.services.publishers.publisher_factory import PublisherFactory
        from backend.services.publishers.xiaohongshu_playwright import XiaohongshuPlaywrightPublisher

        publisher = PublisherFactory.get_publisher("xiaohongshu")
        assert isinstance(publisher, XiaohongshuPlaywrightPublisher)

    @skip_no_playwright
    def test_get_toutiao_publisher(self):
        """测试获取今日头条发布器（需 playwright）"""
        from backend.services.publishers.publisher_factory import PublisherFactory
        from backend.services.publishers.toutiao_playwright import ToutiaoPlaywrightPublisher

        publisher = PublisherFactory.get_publisher("toutiao")
        assert isinstance(publisher, ToutiaoPlaywrightPublisher)


# ==================== Cookie 解析边界测试 ====================

@skip_no_playwright
class TestCookieParsing:
    """测试 Cookie 解析的边界情况"""
    
    @pytest.fixture
    def playwright_publisher(self):
        """创建 Playwright 发布器实例"""
        class ConcretePlaywrightPublisher(PlaywrightBasePublisher):
            async def publish(self, content_data, platform_config):
                return {"success": True}
        
        return ConcretePlaywrightPublisher("test")
    
    def test_parse_cookie_with_spaces(self, playwright_publisher):
        """测试带空格的 Cookie"""
        cookie_str = "  session_id = abc123 ;  user_token = xyz789  "
        cookies = playwright_publisher._parse_cookie_string(cookie_str, ".example.com")
        
        assert len(cookies) == 2
        assert cookies[0]["name"] == "session_id"
        assert cookies[0]["value"] == "abc123"
    
    def test_parse_cookie_with_equals_in_value(self, playwright_publisher):
        """测试值中包含等号的 Cookie"""
        cookie_str = "token=abc=def=ghi"
        cookies = playwright_publisher._parse_cookie_string(cookie_str, ".example.com")
        
        assert len(cookies) == 1
        assert cookies[0]["name"] == "token"
        assert cookies[0]["value"] == "abc=def=ghi"
    
    def test_parse_cookie_single(self, playwright_publisher):
        """测试单个 Cookie"""
        cookie_str = "session_id=abc123"
        cookies = playwright_publisher._parse_cookie_string(cookie_str, ".example.com")
        
        assert len(cookies) == 1
        assert cookies[0]["name"] == "session_id"


# ==================== 错误处理测试 ====================

@skip_no_playwright
class TestErrorHandling:
    """测试发布器错误处理"""
    
    @pytest.fixture
    def playwright_publisher(self):
        """创建 Playwright 发布器实例"""
        class ConcretePlaywrightPublisher(PlaywrightBasePublisher):
            async def publish(self, content_data, platform_config):
                # 模拟发布过程中的错误
                raise Exception("模拟发布错误")
        
        return ConcretePlaywrightPublisher("test")
    
    @pytest.mark.asyncio
    async def test_publish_with_exception(self, playwright_publisher):
        """测试发布过程异常处理"""
        content_data = {"title": "测试", "content": "测试内容"}
        platform_config = {"cookies": "valid_cookie=12345"}
        
        with pytest.raises(Exception, match="模拟发布错误"):
            await playwright_publisher.publish(content_data, platform_config)
