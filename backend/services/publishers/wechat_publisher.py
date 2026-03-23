from typing import Any, Dict, Optional, Tuple

import aiohttp

from .base_publisher import BasePublisher


class WeChatPublisher(BasePublisher):
    """微信公众号发布器（草稿箱）"""

    TOKEN_URL = "https://api.weixin.qq.com/cgi-bin/token"
    DRAFT_ADD_URL = "https://api.weixin.qq.com/cgi-bin/draft/add"

    # 微信常见错误码（按发布场景聚焦）
    TOKEN_EXPIRED_CODES = {40001, 42001}
    RATE_LIMIT_CODES = {45009, 45011}
    INVALID_CONTENT_CODES = {40007, 40008, 40009, 44001, 44004, 47001}

    def __init__(self):
        super().__init__("wechat")

    async def publish(
        self, content_data: dict[str, Any], platform_config: dict[str, Any]
    ) -> dict[str, Any]:
        """发布内容到微信公众号草稿箱"""
        try:
            app_id, app_secret = self._extract_credentials(platform_config)
            if not app_id or not app_secret:
                return {
                    "success": False,
                    "post_id": None,
                    "url": None,
                    "error": "微信公众号配置缺失：需要 app_id/app_secret",
                }

            token = await self._get_access_token(app_id, app_secret)
            if not token:
                return {
                    "success": False,
                    "post_id": None,
                    "url": None,
                    "error": "获取微信 access_token 失败",
                }

            payload = self._build_draft_payload(content_data, platform_config)
            publish_result = await self._create_draft(token, payload)

            # token 过期时自动重试 1 次
            if (
                not publish_result.get("success")
                and publish_result.get("errcode") in self.TOKEN_EXPIRED_CODES
            ):
                self.logger.info("微信 access_token 可能已过期，尝试刷新后重试")
                refreshed = await self._get_access_token(app_id, app_secret)
                if refreshed:
                    publish_result = await self._create_draft(refreshed, payload)

            if publish_result.get("success"):
                media_id = publish_result.get("media_id")
                self.logger.info("微信公众号草稿创建成功，media_id=%s", media_id)
                return {
                    "success": True,
                    "post_id": media_id,
                    "url": None,
                    "error": None,
                }

            err_msg = self._format_wechat_error(
                publish_result.get("errcode"), publish_result.get("errmsg", "未知错误")
            )
            self.logger.warning("微信公众号发布失败：%s", err_msg)
            return {
                "success": False,
                "post_id": None,
                "url": None,
                "error": err_msg,
            }
        except Exception as exc:
            self.logger.exception("微信公众号发布异常")
            return {
                "success": False,
                "post_id": None,
                "url": None,
                "error": f"微信公众号发布异常: {str(exc)}",
            }

    async def validate_config(self, platform_config: dict[str, Any]) -> bool:
        """验证微信公众号配置是否有效（通过 token 接口验证）"""
        app_id, app_secret = self._extract_credentials(platform_config)
        if not app_id or not app_secret:
            return False
        token = await self._get_access_token(app_id, app_secret)
        return bool(token)

    def _extract_credentials(
        self, platform_config: Dict[str, Any]
    ) -> Tuple[Optional[str], Optional[str]]:
        """从多种配置结构中提取 app_id 和 app_secret"""
        credentials = platform_config.get("credentials") or {}

        app_id = (
            credentials.get("app_id")
            or credentials.get("appid")
            or credentials.get("api_key")
            or platform_config.get("app_id")
            or platform_config.get("appid")
            or platform_config.get("api_key")
        )
        app_secret = (
            credentials.get("app_secret")
            or credentials.get("appsecret")
            or credentials.get("api_secret")
            or platform_config.get("app_secret")
            or platform_config.get("appsecret")
            or platform_config.get("api_secret")
        )

        return app_id, app_secret

    async def _get_access_token(self, app_id: str, app_secret: str) -> Optional[str]:
        """获取微信公众号 access_token"""
        params = {
            "grant_type": "client_credential",
            "appid": app_id,
            "secret": app_secret,
        }

        timeout = aiohttp.ClientTimeout(total=15)
        try:
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(self.TOKEN_URL, params=params) as resp:
                    if resp.status != 200:
                        self.logger.error(
                            "微信 token 接口 HTTP 状态异常: %s", resp.status
                        )
                        return None

                    data = await resp.json(content_type=None)
                    token = data.get("access_token")
                    if token:
                        return token

                    errcode = data.get("errcode")
                    errmsg = data.get("errmsg", "未知错误")
                    self.logger.error(
                        "微信 token 获取失败，errcode=%s, errmsg=%s", errcode, errmsg
                    )
                    return None
        except aiohttp.ClientError as exc:
            self.logger.error("微信 token 网络请求失败: %s", str(exc))
            return None
        except Exception as exc:
            self.logger.exception("微信 token 获取异常: %s", str(exc))
            return None

    def _build_draft_payload(
        self, content_data: Dict[str, Any], platform_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """构建草稿创建请求体"""
        title = (content_data.get("title") or "未命名标题").strip()
        content_html = (content_data.get("content") or "").strip()

        credentials = platform_config.get("credentials") or {}
        author = (
            content_data.get("author")
            or platform_config.get("author")
            or credentials.get("author")
            or "Autograph.ai"
        )
        digest = (
            content_data.get("digest")
            or content_data.get("summary")
            or self._truncate_content(content_html, 120)
        )

        thumb_media_id = (
            content_data.get("thumb_media_id")
            or platform_config.get("thumb_media_id")
            or platform_config.get("default_thumb_media_id")
            or credentials.get("thumb_media_id")
            or credentials.get("default_thumb_media_id")
        )

        article = {
            "title": title,
            "author": author,
            "digest": digest,
            "content": content_html,
        }
        if thumb_media_id:
            article["thumb_media_id"] = thumb_media_id

        return {"articles": [article]}

    async def _create_draft(
        self, access_token: str, payload: Dict[str, Any]
    ) -> Dict[str, Any]:
        """调用微信草稿接口创建图文草稿"""
        timeout = aiohttp.ClientTimeout(total=20)
        try:
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.post(
                    self.DRAFT_ADD_URL,
                    params={"access_token": access_token},
                    json=payload,
                ) as resp:
                    if resp.status != 200:
                        return {
                            "success": False,
                            "errcode": None,
                            "errmsg": f"HTTP 状态异常: {resp.status}",
                        }

                    data = await resp.json(content_type=None)

                    if "media_id" in data:
                        return {"success": True, "media_id": data.get("media_id")}

                    return {
                        "success": False,
                        "errcode": data.get("errcode"),
                        "errmsg": data.get("errmsg", "未知错误"),
                    }
        except aiohttp.ClientError as exc:
            return {
                "success": False,
                "errcode": None,
                "errmsg": f"网络请求失败: {str(exc)}",
            }
        except Exception as exc:
            self.logger.exception("创建微信草稿异常")
            return {
                "success": False,
                "errcode": None,
                "errmsg": f"请求异常: {str(exc)}",
            }

    def _format_wechat_error(self, errcode: Optional[int], errmsg: str) -> str:
        """格式化微信错误信息，增强可读性"""
        if errcode in self.TOKEN_EXPIRED_CODES:
            return (
                f"微信授权已过期，请重新获取凭证（errcode={errcode}, errmsg={errmsg}）"
            )
        if errcode in self.RATE_LIMIT_CODES:
            return f"微信接口触发频率限制，请稍后重试（errcode={errcode}, errmsg={errmsg}）"
        if errcode in self.INVALID_CONTENT_CODES:
            return f"微信内容校验失败，请检查标题/正文/封面参数（errcode={errcode}, errmsg={errmsg}）"
        if errcode is None:
            return f"微信发布失败：{errmsg}"
        return f"微信发布失败（errcode={errcode}, errmsg={errmsg}）"
