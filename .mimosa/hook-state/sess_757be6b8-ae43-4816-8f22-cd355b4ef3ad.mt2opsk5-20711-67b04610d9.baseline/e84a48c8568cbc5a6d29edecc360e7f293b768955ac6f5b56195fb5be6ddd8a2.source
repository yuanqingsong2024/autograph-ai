"""
协议（Protocol）定义 —— 解耦的核心

通过 Protocol 定义 AI 适配器和历史记录存储的接口契约，
让 SDK 不绑定任何具体实现。
"""
from __future__ import annotations

from typing import Any, Awaitable, Callable, Dict, List, Optional, Protocol, runtime_checkable


# ---------------------------------------------------------------------------
# AI 能力协议
#
# AIAdapter（generate_text）是核心协议，已有的适配器均已实现。
# ChatCapable（chat）和 ImageCapable（generate_image）是可选能力协议，
# 用于需要多轮对话或图片生成的高级场景。
# 采用独立协议而非向 AIAdapter 追加方法的理由：
#   1. 保持"实现了 generate_text 即为 AIAdapter"的最小契约不变；
#   2. generate_image 并非所有模型都具备，避免强制所有适配器实现它；
#   3. SDK 内置适配器（OpenAI/Wenxin/Qwen）均已实现 chat，generate_image
#      则由后端通过 ModelManagerAIAdapter（包装 AIModelManager）提供，
#      SDK 内置适配器本身不需要该方法。
# ---------------------------------------------------------------------------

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


@runtime_checkable
class ChatCapable(Protocol):
    """
    多轮对话能力协议（可选实现）

    适配器若实现了 chat 方法，可用于需要多轮上下文的内容生成场景。
    SDK 内置 OpenAI/Wenxin 适配器均已实现该协议。
    """

    async def chat(
        self,
        messages: List[Dict[str, str]],
        max_tokens: int = 2000,
        temperature: float = 0.7,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """
        多轮对话

        Args:
            messages: 消息列表，每条消息为 {"role": "...", "content": "..."}
            max_tokens: 最大生成 token 数
            temperature: 采样温度

        Returns:
            至少包含以下字段:
            {
                "content": "模型回复内容",
                "model": "model_name",
                "provider": "provider_name",
                ...
            }
        """
        ...


@runtime_checkable
class ImageCapable(Protocol):
    """
    图片生成能力协议（可选实现）

    适配器若实现了 generate_image 方法，可用于文生图场景。
    SDK 内置适配器暂不实现该协议（由后端 ModelManagerAIAdapter 通过
    AIModelManager 提供）；独立 SDK 用户可按需实现。
    """

    async def generate_image(
        self,
        prompt: str,
        size: str = "1024x1024",
        quality: str = "standard",
        n: int = 1,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """
        生成图片

        Args:
            prompt: 图片描述
            size: 尺寸，如 "1024x1024"
            quality: 质量，"standard" 或 "hd"
            n: 生成数量

        Returns:
            至少包含以下字段:
            {
                "data": [{"url": "...", "b64_json": "...", ...}, ...],
                "model": "model_name",
                "provider": "provider_name",
                ...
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
