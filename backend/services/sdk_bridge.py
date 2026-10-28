"""
SDK 桥接层

将后端现有组件包装为 autograph_content_sdk 所需的协议对象，
使后端成为 SDK 的消费方：业务逻辑以 SDK 为唯一来源，后端只负责
注入适配器、维护全局单例与持久化。

SDK 的 AIAdapter 协议（autograph_content_sdk.protocols.AIAdapter）只要求实现：
    async def generate_text(prompt, max_tokens=2000, temperature=0.7, **kwargs) -> Dict
后端 AIModelManager.generate_text 的返回字段是 SDK 所需字段的超集
（content / tokens_used / model / cost 均存在），故可直接透传。
"""
from __future__ import annotations

from typing import Any, Dict


class ModelManagerAIAdapter:
    """
    把后端 AIModelManager 包装为 SDK 的 AIAdapter 协议。

    采用惰性获取单例：
      - 模块导入时不 import ai_model_manager，避免其（可选 AI 适配器）
        导入链在缺少 dashscope/zhipuai 等依赖时报错，从而拖累所有
        引用本桥的服务/路由；
      - 构造时不触碰 model_manager，规避应用启动期的初始化顺序问题；
      - 真正发起请求时（此时启动期 initialize 已完成）再 import 并取
        get_model_manager()。
    """

    def __init__(self, model_manager: Any = None) -> None:
        self._model_manager = model_manager

    async def generate_text(
        self,
        prompt: str,
        max_tokens: int = 2000,
        temperature: float = 0.7,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        # 惰性获取 manager：仅在未注入时才 import ai_model_manager，
        # 避免其（可选 AI 适配器）导入链在缺包时报错或产生副作用，
        # 也让注入 manager 的测试/定制场景完全绕开该依赖。
        manager = self._model_manager
        if manager is None:
            from backend.services.ai_model_manager import get_model_manager
            manager = get_model_manager()
        # 透传 kwargs（如 model=、user_id=）给后端 AIModelManager；
        # optimizer/rewriter 不传额外 kwargs，行为不受影响。
        return await manager.generate_text(
            prompt=prompt,
            max_tokens=max_tokens,
            temperature=temperature,
            **kwargs,
        )

    async def chat(
        self,
        messages,
        max_tokens: int = 2000,
        temperature: float = 0.7,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """多轮对话（ChatCapable 协议）"""
        manager = self._model_manager
        if manager is None:
            from backend.services.ai_model_manager import get_model_manager
            manager = get_model_manager()
        return await manager.chat(
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
            **kwargs,
        )

    async def generate_image(
        self,
        prompt: str,
        size: str = "1024x1024",
        quality: str = "standard",
        n: int = 1,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """图片生成（ImageCapable 协议）"""
        manager = self._model_manager
        if manager is None:
            from backend.services.ai_model_manager import get_model_manager
            manager = get_model_manager()
        return await manager.generate_image(
            prompt=prompt,
            size=size,
            quality=quality,
            n=n,
            **kwargs,
        )
