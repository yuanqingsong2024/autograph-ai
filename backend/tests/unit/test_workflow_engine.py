#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
工作流引擎 AI 节点测试

验证 _exec_ai_generate / _exec_ai_image 已收口到 ContentGenerator 薄壳，
不再直调 ai_model_manager。通过替换 backend.services.content_generator.get_content_generator
单例注入假 generator，绕开真实 AI 依赖。
"""

import pytest

from backend.services.workflow_engine import NodeConfig, NodeExecutor


class FakeGenerator:
    """假 ContentGenerator 薄壳，记录调用并返回固定结果"""

    def __init__(self):
        self.default_model = "fake-default"
        self.last_generate_text = None
        self.last_generate_image = None

    async def generate_text(self, prompt, *, model=None, max_tokens=2000,
                            temperature=0.7, user_id=None):
        self.last_generate_text = {
            "prompt": prompt,
            "model": model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "user_id": user_id,
        }
        return {
            "content": f"生成内容:{prompt}",
            "model": model or self.default_model,
            "provider": "fake_provider",
        }

    async def generate_image(self, prompt, size="1024x1024", quality="standard",
                             n=1, *, model=None, user_id=None):
        self.last_generate_image = {
            "prompt": prompt,
            "size": size,
            "quality": quality,
            "n": n,
            "model": model,
            "user_id": user_id,
        }
        return {
            "data": [{"url": f"https://example.com/img/{prompt[:8]}.png"}],
            "model": model or self.default_model,
            "provider": "fake_provider",
        }


@pytest.fixture
def fake_generator(monkeypatch):
    """注入假 generator 单例，供 NodeExecutor 的惰性 import 取到。"""
    gen = FakeGenerator()
    # NodeExecutor 内部 `from backend.services.content_generator import get_content_generator`
    import backend.services.content_generator as cg_mod
    monkeypatch.setattr(cg_mod, "get_content_generator", lambda: gen)
    return gen


class TestAINodesViaShell:
    """AI 文本/图片节点应走 ContentGenerator 薄壳"""

    @pytest.mark.asyncio
    async def test_ai_generate_uses_shell_and_extracts_content(self, fake_generator):
        node = NodeConfig(id="n1", type="ai_generate", params={
            "prompt": "写一篇关于 Python 的入门文章",
            "model_id": "qwen-turbo",
            "max_tokens": 1500,
        })
        executor = NodeExecutor()

        result = await executor.execute(node, context={})

        # 走薄壳 generate_text，参数正确透传
        assert fake_generator.last_generate_text["prompt"] == "写一篇关于 Python 的入门文章"
        assert fake_generator.last_generate_text["model"] == "qwen-turbo"
        assert fake_generator.last_generate_text["max_tokens"] == 1500
        # 返回结构：generated_text 从 content 提取，model_used 回填
        assert result["generated_text"] == "生成内容:写一篇关于 Python 的入门文章"
        assert result["model_used"] == "qwen-turbo"

    @pytest.mark.asyncio
    async def test_ai_generate_defaults_model_to_shell_default(self, fake_generator):
        """未指定 model_id 时用 generator.default_model 兜底"""
        node = NodeConfig(id="n1", type="ai_generate", params={"prompt": "hi"})
        executor = NodeExecutor()

        result = await executor.execute(node, context={})

        assert fake_generator.last_generate_text["model"] == "fake-default"
        assert result["model_used"] == "fake-default"

    @pytest.mark.asyncio
    async def test_ai_generate_appends_upstream_reference(self, fake_generator):
        """上游采集节点的 items 应被拼接为参考素材"""
        node = NodeConfig(id="n2", type="ai_generate", params={
            "prompt": "总结一下",
            "source_node": "collect1",
        })
        executor = NodeExecutor()

        await executor.execute(node, context={
            "collect1": {"items": [
                {"title": "t1", "content": "c1"},
                {"title": "t2", "content": "c2"},
            ]}
        })

        prompt = fake_generator.last_generate_text["prompt"]
        assert "总结一下" in prompt
        assert "参考素材" in prompt
        assert "t1" in prompt and "c1" in prompt

    @pytest.mark.asyncio
    async def test_ai_image_uses_shell_and_extracts_url_from_data(self, fake_generator):
        """图片节点走薄壳，且从 result['data'][0]['url'] 正确提取 URL（修原 result.get('url') bug）"""
        node = NodeConfig(id="n3", type="ai_image", params={
            "prompt": "一只猫",
            "model_id": "dall-e-3",
            "size": "512x512",
        })
        executor = NodeExecutor()

        result = await executor.execute(node, context={})

        # 走薄壳 generate_image，model_id 作为 model= 透传（修原 model_id= 关键字 bug）
        assert fake_generator.last_generate_image["prompt"] == "一只猫"
        assert fake_generator.last_generate_image["model"] == "dall-e-3"
        assert fake_generator.last_generate_image["size"] == "512x512"
        # URL 从 data[0].url 提取，不再是空串
        assert result["image_url"] == "https://example.com/img/一只猫.png"
        assert result["model_used"] == "dall-e-3"

    @pytest.mark.asyncio
    async def test_ai_image_defaults_model_to_shell_default(self, fake_generator):
        """未指定 model_id 时用 generator.default_model 兜底（原硬编码 dall-e-3 从未生效）"""
        node = NodeConfig(id="n3", type="ai_image", params={"prompt": "风景"})
        executor = NodeExecutor()

        result = await executor.execute(node, context={})

        assert fake_generator.last_generate_image["model"] == "fake-default"
        assert result["model_used"] == "fake-default"

    @pytest.mark.asyncio
    async def test_ai_image_reuses_upstream_generated_text_as_prompt(self, fake_generator):
        """上游 ai_generate 节点的 generated_text 可作为图片 prompt"""
        node = NodeConfig(id="n4", type="ai_image", params={
            "source_node": "gen1",
        })
        executor = NodeExecutor()

        await executor.execute(node, context={
            "gen1": {"generated_text": "夕阳下的海边"},
        })

        assert fake_generator.last_generate_image["prompt"] == "夕阳下的海边"
