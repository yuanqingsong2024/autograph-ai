"""
内容改写服务

支持改写、扩写、缩写、翻译。

原项目 backend/services/content_rewriter.py 的解耦版：
  - 去掉 get_model_manager() 全局单例，改为构造注入
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from autograph_content_sdk.protocols import AIAdapter

__all__ = ["ContentRewriter"]


class ContentRewriter:
    """内容改写服务（解耦版）"""

    def __init__(self, ai_adapter: AIAdapter) -> None:
        """
        Args:
            ai_adapter: AI 适配器（注入）
        """
        self.ai_adapter = ai_adapter

    async def rewrite(
        self,
        content: str,
        style: str = "professional",
        preserve_meaning: bool = True,
        *,
        max_tokens: int = 2000,
        temperature: float = 0.8,
    ) -> Dict:
        """改写内容"""
        style_prompts = {
            "professional": "专业、正式的风格",
            "casual": "轻松、随意的风格",
            "formal": "正式、严谨的风格",
            "creative": "创意、生动的风格",
        }
        style_desc = style_prompts.get(style, "专业风格")
        preserve_text = "保持原意" if preserve_meaning else "可以适当调整"

        prompt = f"""请用{style_desc}改写以下内容，{preserve_text}：

{content}

要求：
1. 改变表达方式但保持核心信息
2. 使用不同的词汇和句式
3. 保持内容的完整性
4. 风格统一"""

        try:
            result = await self.ai_adapter.generate_text(
                prompt=prompt,
                max_tokens=max_tokens,
                temperature=temperature,
            )
            return {
                "success": True,
                "rewritten_content": result["content"],
                "original_content": content,
                "style": style,
                "tokens_used": result.get("tokens_used", 0),
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "original_content": content,
            }

    async def expand(
        self,
        content: str,
        target_length: Optional[int] = None,
        expansion_type: str = "detailed",
        *,
        max_tokens: int = 3000,
        temperature: float = 0.7,
    ) -> Dict:
        """扩写内容"""
        expansion_prompts = {
            "detailed": "添加更多细节和描述",
            "examples": "增加具体例子和案例",
            "explanation": "增加解释和说明",
        }
        expansion_desc = expansion_prompts.get(expansion_type, "添加更多细节")
        length_text = f"扩写到约{target_length}字" if target_length else "适当扩写"

        prompt = f"""请{length_text}，{expansion_desc}：

{content}

要求：
1. 保持原有内容的核心观点
2. 增加相关的细节、例子或解释
3. 保持逻辑连贯
4. 内容充实但不冗余"""

        try:
            result = await self.ai_adapter.generate_text(
                prompt=prompt,
                max_tokens=max_tokens,
                temperature=temperature,
            )
            return {
                "success": True,
                "expanded_content": result["content"],
                "original_content": content,
                "expansion_type": expansion_type,
                "tokens_used": result.get("tokens_used", 0),
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "original_content": content,
            }

    async def summarize(
        self,
        content: str,
        target_length: Optional[int] = None,
        summary_type: str = "concise",
        *,
        max_tokens: int = 1500,
        temperature: float = 0.5,
    ) -> Dict:
        """缩写/摘要内容"""
        summary_prompts = {
            "concise": "简洁摘要",
            "key_points": "提取关键要点",
            "abstract": "学术摘要风格",
        }
        summary_desc = summary_prompts.get(summary_type, "简洁摘要")
        length_text = f"控制在{target_length}字以内" if target_length else "适当精简"

        prompt = f"""请{length_text}，生成{summary_desc}：

{content}

要求：
1. 保留核心信息和关键观点
2. 删除冗余和次要内容
3. 语言简洁明了
4. 逻辑清晰"""

        try:
            result = await self.ai_adapter.generate_text(
                prompt=prompt,
                max_tokens=max_tokens,
                temperature=temperature,
            )
            return {
                "success": True,
                "summarized_content": result["content"],
                "original_content": content,
                "summary_type": summary_type,
                "tokens_used": result.get("tokens_used", 0),
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "original_content": content,
            }

    async def translate(
        self,
        content: str,
        target_language: str,
        source_language: str = "auto",
        *,
        max_tokens: int = 2000,
        temperature: float = 0.3,
    ) -> Dict:
        """翻译内容"""
        language_names = {
            "zh": "中文", "en": "英文", "ja": "日文", "ko": "韩文",
            "fr": "法文", "de": "德文", "es": "西班牙文", "ru": "俄文",
        }
        target_lang_name = language_names.get(target_language, target_language)

        if source_language == "auto":
            prompt = f"请将以下内容翻译成{target_lang_name}：\n\n{content}"
        else:
            source_lang_name = language_names.get(source_language, source_language)
            prompt = f"请将以下{source_lang_name}内容翻译成{target_lang_name}：\n\n{content}"

        try:
            result = await self.ai_adapter.generate_text(
                prompt=prompt,
                max_tokens=max_tokens,
                temperature=temperature,
            )
            return {
                "success": True,
                "translated_content": result["content"],
                "original_content": content,
                "source_language": source_language,
                "target_language": target_language,
                "tokens_used": result.get("tokens_used", 0),
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "original_content": content,
            }
