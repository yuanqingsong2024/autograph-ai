from typing import Any, Dict, Optional

import aiohttp

from .base_publisher import BasePublisher


class WeiboPublisher(BasePublisher):
    """微博发布器"""

    SHARE_URL = "https://api.weibo.com/2/statuses/share.json"
    UID_URL = "https://api.weibo.com/2/account/get_uid.json"

    TOKEN_EXPIRED_CODES = {21314, 21315, 21316, 21317, 21327}
    RATE_LIMIT_CODES = {10023, 20016}
    DUPLICATE_CONTENT_CODES = {20019}

    def __init__(self):
        super().__init__("weibo")

    async def publish(
        self, content_data: dict[str, Any], platform_config: dict[str, Any]
    ) -> dict[str, Any]:
        """发布内容到微博"""
        try:
            access_token = self._extract_access_token(platform_config)
            if not access_token:
                return {
                    "success": False,
                    "post_id": None,
                    "url": None,
                    "error": "微博配置缺失：需要 access_token",
                }

            title = (content_data.get("title") or "").strip()
            content = (content_data.get("content") or "").strip()
            merged = f"{title} {content}".strip() if title else content
            status_text = self._truncate_content(merged, 2000)

            if not status_text:
                return {
                    "success": False,
                    "post_id": None,
                    "url": None,
                    "error": "微博发布内容为空",
                }

            timeout = aiohttp.ClientTimeout(total=20)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.post(
                    self.SHARE_URL,
                    data={"access_token": access_token, "status": status_text},
                ) as resp:
                    if resp.status != 200:
                        self.logger.warning("微博发布 HTTP 状态异常: %s", resp.status)
                        return {
                            "success": False,
                            "post_id": None,
                            "url": None,
                            "error": f"微博接口 HTTP 状态异常: {resp.status}",
                        }

                    data = await resp.json(content_type=None)

                    # 成功响应包含 id / idstr
                    if data.get("id") or data.get("idstr"):
                        post_id = str(data.get("idstr") or data.get("id"))
                        weibo_url = self._build_weibo_url(data)
                        self.logger.info("微博发布成功，post_id=%s", post_id)
                        return {
                            "success": True,
                            "post_id": post_id,
                            "url": weibo_url,
                            "error": None,
                        }

                    error_code = data.get("error_code")
                    error_msg = data.get("error", "未知错误")
                    formatted = self._format_weibo_error(error_code, error_msg)
                    self.logger.warning("微博发布失败：%s", formatted)
                    return {
                        "success": False,
                        "post_id": None,
                        "url": None,
                        "error": formatted,
                    }
        except aiohttp.ClientError as exc:
            self.logger.error("微博网络请求失败: %s", str(exc))
            return {
                "success": False,
                "post_id": None,
                "url": None,
                "error": f"微博网络请求失败: {str(exc)}",
            }
        except Exception as exc:
            self.logger.exception("微博发布异常")
            return {
                "success": False,
                "post_id": None,
                "url": None,
                "error": f"微博发布异常: {str(exc)}",
            }

    async def validate_config(self, platform_config: dict[str, Any]) -> bool:
        """验证微博配置是否有效（通过 get_uid 接口验证 token）"""
        access_token = self._extract_access_token(platform_config)
        if not access_token:
            return False

        timeout = aiohttp.ClientTimeout(total=15)
        try:
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(
                    self.UID_URL,
                    params={"access_token": access_token},
                ) as resp:
                    if resp.status != 200:
                        return False
                    data = await resp.json(content_type=None)
                    return bool(data.get("uid")) and data.get("error_code") is None
        except Exception:
            return False

    def _extract_access_token(self, platform_config: Dict[str, Any]) -> Optional[str]:
        """从平台配置中提取 access_token"""
        credentials = platform_config.get("credentials") or {}
        return (
            credentials.get("access_token")
            or credentials.get("token")
            or platform_config.get("access_token")
            or platform_config.get("token")
        )

    def _build_weibo_url(self, response_data: Dict[str, Any]) -> Optional[str]:
        """根据返回数据拼接微博链接"""
        user = response_data.get("user") or {}
        uid = user.get("id") or user.get("idstr")
        bid = response_data.get("bid")
        idstr = response_data.get("idstr") or response_data.get("id")

        if uid and bid:
            return f"https://weibo.com/{uid}/{bid}"
        if idstr:
            return f"https://m.weibo.cn/status/{idstr}"
        return None

    def _format_weibo_error(self, error_code: Optional[int], error_msg: str) -> str:
        """格式化微博错误，给出更清晰语义"""
        if error_code in self.TOKEN_EXPIRED_CODES:
            return f"微博授权已失效，请重新授权（error_code={error_code}, error={error_msg}）"
        if error_code in self.RATE_LIMIT_CODES:
            return f"微博接口触发频控，请稍后重试（error_code={error_code}, error={error_msg}）"
        if error_code in self.DUPLICATE_CONTENT_CODES:
            return f"微博内容重复，需修改文案后重试（error_code={error_code}, error={error_msg}）"
        if error_code is None:
            return f"微博发布失败：{error_msg}"
        return f"微博发布失败（error_code={error_code}, error={error_msg}）"
