"""
协议（Protocol）定义 —— 解耦的核心

通过 Protocol 定义 AI 适配器和历史记录存储的接口契约，
让 SDK 不绑定任何具体实现。
"""
from __future__ import annotations

from typing import Any, Awaitable, Callable, Dict, List, Optional, Protocol, runtime_checkable


@runtime_checkable
class AIAdapter(Protocol):
    """
    AI 适配器协议

    任何实现了 generate_text 方法的对象都可以作为 AI 适配器。
    用户可以：
      - 使用 SDK 内置的适配器（QwenAdapter / OpenAIAdapter / ...）
      - 使用 LiteLLM 等第三方库包装一个适配器
      - 自行实现一个 Mock 适配器用于测试
    """

    async def generate_text(
        self,
        prompt: str,
        max_tokens: int = 2000,
        temperature: float = 0.7,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """
        生成文本

        Returns:
            至少包含以下字段:
            {
                "content": "生成的内容",
                "tokens_used": 1500,
                "model": "model_name",
                "cost": 0.02,           # 可选
                "finish_reason": "stop"  # 可选
            }
        """
        ...


# 历史记录回调类型
# 接收一个 dict（优化结果），异步处理（如保存到数据库）
HistoryCallback = Callable[[Dict[str, Any]], Optional[Awaitable[None]]]


@runtime_checkable
class HistorySink(Protocol):
    """
    历史记录存储协议（可选实现）

    如果用户希望把优化历史存到数据库/文件/Redis，
    可以实现这个协议，或直接传一个 history_callback 函数。
    """

    async def save(self, record: Dict[str, Any]) -> None:
        """保存一条优化记录"""
        ...
