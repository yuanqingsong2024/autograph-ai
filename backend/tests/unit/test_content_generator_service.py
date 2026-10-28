#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
内容生成服务（薄壳）测试

不经路由（路由 ai_generation.py 顶层 import ai_model_manager 会触发
zhipu_adapter 的 logger bug 导致无法 collect），改为直接测薄壳服务：
    backend ContentGenerator（薄壳）→ SDK ContentGenerator → ModelManagerAIAdapter

通过向 ModelManagerAIAdapter 注入一个假 manager，绕开真实 ai_model_manager，
从而在缺少 zhipuai/dashscope 的环境下也能验证 /generate 的字段传递链路。
"""

import sys
import types

import pytest

from backend.services.content_generator import ContentGenerator, get_content_generator
from backend.services.sdk_bridge import ModelManagerAIAdapter


def _stub_manager_module(monkeypatch, adapters):
    """用 sys.modules 桩替换 backend.services.ai_model_manager（双导入根治后
    生产惰性 import 为 `from backend.services.ai_model_manager import ...`，
    桩必须挂在同一路径下，否则 monkeypatch 失效走真实 AI 依赖 —— AC-34
    services 维度同款问题），让 has_available_model 的惰性 import 取到桩，
    绕开真实 zhipu/dashscope 依赖。"""
    mod = types.ModuleType("backend.services.ai_model_manager")
    mod.get_model_manager = lambda: types.SimpleNamespace(
        adapters=adapters,
        default_model="stub-default",
    )
    monkeypatch.setitem(sys.modules, "backend.services.ai_model_manager", mod)


class FakeManager:
    """假 AIModelManager，记录调用参数并返回固定结果"""

    def __init__(self):
        self.adapters = {"fake-model": object()}
        self.default_model = "fake-model"
        self.last_call = None

    async def generate_text(self, prompt, model=None, max_tokens=2000, temperature=0.7, **kwargs):
        self.last_call = {
            "method": "generate_text",
            "prompt": prompt,
            "model": model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "kwargs": kwargs,
        }
        return {
            "content": "<h2>标题</h2><p>正文</p>",
            "tokens_used": 128,
            "input_tokens": 64,
            "output_tokens": 64,
            "cost": 0.12,
            "provider": "fake_provider",
            "model": model or self.default_model,
        }

    async def chat(self, messages, model=None, max_tokens=2000, temperature=0.7, **kwargs):
        self.last_call = {
            "method": "chat",
            "messages": messages,
            "model": model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "kwargs": kwargs,
        }
        return {
            "content": "  cinematic lighting, ultra detailed  ",
            "provider": "fake_provider",
            "model": model or self.default_model,
        }

    async def generate_image(self, prompt, size="1024x1024", quality="standard", n=1, model=None, **kwargs):
        self.last_call = {
            "method": "generate_image",
            "prompt": prompt,
            "size": size,
            "quality": quality,
            "n": n,
            "model": model,
            "kwargs": kwargs,
        }
        return {
            "data": [{"url": f"https://example.com/{prompt[:8]}"}],
            "provider": "fake_provider",
            "model": model or self.default_model,
        }


class TestContentGeneratorShell:
    """内容生成薄壳测试"""

    def _shell(self, manager):
        adapter = ModelManagerAIAdapter(model_manager=manager)
        shell = ContentGenerator()
        shell._sdk.ai_adapter = adapter  # 注入假 adapter，绕开真实 model_manager
        return shell

    @pytest.mark.asyncio
    async def test_generate_passes_model_and_user_id_through_bridge(self):
        manager = FakeManager()
        shell = self._shell(manager)

        result = await shell.generate(
            content_type="article",
            style="professional",
            platform="wechat",
            title="测试主题",
            model="qwen-turbo",
            max_tokens=1000,
            temperature=0.5,
            user_id=21,
        )

        # 桥接应把 model / user_id 透传到后端 manager
        assert manager.last_call["model"] == "qwen-turbo"
        # user_id 经 **kwargs 透传，落在 last_call["kwargs"]
        assert manager.last_call["kwargs"]["user_id"] == 21
        assert manager.last_call["max_tokens"] == 1000
        assert manager.last_call["temperature"] == 0.5

        # 返回字段齐全（与路由 /generate 契约所需的字段一致）
        assert result["success"] is True
        for key in ("content", "tokens_used", "input_tokens", "output_tokens",
                    "cost", "provider", "model"):
            assert key in result
        assert result["provider"] == "fake_provider"
        assert result["model"] == "qwen-turbo"

    @pytest.mark.asyncio
    async def test_generate_prompt_contains_request_dimensions(self):
        manager = FakeManager()
        shell = self._shell(manager)

        await shell.generate(
            content_type="post", style="casual", platform="weibo",
            title="我的主题", source_content="参考素材",
        )

        prompt = manager.last_call["prompt"]
        assert "【内容类型】" in prompt
        assert "【写作风格】" in prompt
        assert "【目标平台】" in prompt
        assert "我的主题" in prompt
        assert "参考素材" in prompt

    def test_get_styles_and_content_types_from_single_source(self):
        shell = self._shell(FakeManager())
        styles = shell.get_styles()
        types = shell.get_content_types()

        assert any(s["value"] == "professional" for s in styles)
        assert any(t["value"] == "article" for t in types)
        # 返回的是 {value,label,description}，不含 guidance（guidance 仅驱动生成）
        assert all(set(s) == {"value", "label", "description"} for s in styles)

    def test_has_available_model_true_when_adapters_present(self, monkeypatch):
        # has_available_model 独立 import 真实 ai_model_manager（会撞 zhipu bug），
        # 用 sys.modules 桩替换，仅验证预检逻辑本身。
        _stub_manager_module(monkeypatch, adapters={"fake-model": object()})
        shell = ContentGenerator()
        assert shell.has_available_model() is True

    def test_has_available_model_false_when_empty(self, monkeypatch):
        _stub_manager_module(monkeypatch, adapters={})
        shell = ContentGenerator()
        assert shell.has_available_model() is False

    def test_get_content_generator_is_singleton(self):
        a = get_content_generator()
        b = get_content_generator()
        assert a is b

    # ------------------------------------------------------------------
    # optimize_image_prompt 委托
    # ------------------------------------------------------------------
    @pytest.mark.asyncio
    async def test_optimize_image_prompt_delegates_to_sdk(self):
        manager = FakeManager()
        shell = self._shell(manager)

        result = await shell.optimize_image_prompt(
            original_prompt="a sunset",
            model="qwen-turbo",
            user_id=42,
        )

        assert manager.last_call["method"] == "chat"
        assert manager.last_call["model"] == "qwen-turbo"
        assert manager.last_call["kwargs"]["user_id"] == 42
        # 路由只取 optimized_prompt 字段
        assert "optimized_prompt" in result
        assert result["optimized_prompt"] == "cinematic lighting, ultra detailed"
        assert result["provider"] == "fake_provider"

    # ------------------------------------------------------------------
    # generate_image 委托
    # ------------------------------------------------------------------
    @pytest.mark.asyncio
    async def test_generate_image_delegates_and_passes_through(self):
        manager = FakeManager()
        shell = self._shell(manager)

        result = await shell.generate_image(
            prompt="a cat",
            size="512x512",
            quality="hd",
            n=2,
            model="dall-e-3",
            user_id=7,
        )

        assert manager.last_call["method"] == "generate_image"
        assert manager.last_call["prompt"] == "a cat"
        assert manager.last_call["size"] == "512x512"
        assert manager.last_call["quality"] == "hd"
        assert manager.last_call["n"] == 2
        assert manager.last_call["model"] == "dall-e-3"
        assert manager.last_call["kwargs"]["user_id"] == 7
        # generate_image 纯透传，data 字段原样保留
        assert result["data"] == [{"url": "https://example.com/a cat"}]
        assert result["provider"] == "fake_provider"

    # ------------------------------------------------------------------
    # generate_text（裸 prompt）委托
    # ------------------------------------------------------------------
    @pytest.mark.asyncio
    async def test_generate_text_delegates_and_passes_through(self):
        manager = FakeManager()
        shell = self._shell(manager)

        result = await shell.generate_text(
            prompt="写一段产品文案",
            model="qwen-turbo",
            max_tokens=800,
            temperature=0.3,
            user_id=9,
        )

        # 桥接应把全部参数透传到后端 manager.generate_text
        assert manager.last_call["method"] == "generate_text"
        assert manager.last_call["prompt"] == "写一段产品文案"
        assert manager.last_call["model"] == "qwen-turbo"
        assert manager.last_call["max_tokens"] == 800
        assert manager.last_call["temperature"] == 0.3
        assert manager.last_call["kwargs"]["user_id"] == 9
        # 裸 prompt 纯透传 adapter 原始返回（含 content，无 success 包装）
        assert result["content"] == "<h2>标题</h2><p>正文</p>"
        assert result["model"] == "qwen-turbo"
        assert result["provider"] == "fake_provider"

    def test_default_model_from_manager(self, monkeypatch):
        """default_model 属性惰性取 manager.default_model（经 stub 验证路径正确）"""
        _stub_manager_module(monkeypatch, adapters={"m": object()})
        shell = ContentGenerator()
        # stub SimpleNamespace.default_model = "stub-default"
        assert shell.default_model == "stub-default"
