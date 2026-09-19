"""
内容生成服务

根据内容类型 / 写作风格 / 目标平台等参数构建提示词，并调用 AI 生成正文。

原项目 backend/routers/ai_generation.py 的 _build_prompt + generate_text 的解耦版：
  - 去掉 get_model_manager() 全局单例，改为构造注入 AIAdapter
  - 风格 / 平台 / 内容类型字典收口为本类的单一来源（同时供后端 /config 端点读取）
"""
from __future__ import annotations

from typing import Any, Dict, List

from autograph_content_sdk.protocols import AIAdapter, ChatCapable, ImageCapable

__all__ = ["ContentGenerator"]


class ContentGenerator:
    """内容生成服务（解耦版）"""

    # ------------------------------------------------------------------
    # 数据资产 —— 风格 / 平台 / 内容类型的单一来源
    #
    # 每条 preset 同时承载：
    #   - guidance:    驱动 AI 生成的详细指引（原 _build_prompt 字典的 value）
    #   - description: 面向 UI 的简短说明（原 /config/styles、/config/types 的描述）
    # 两套文本刻意不同（历史如此），此处各自原样保留，行为零变化。
    # ------------------------------------------------------------------
    STYLE_PRESETS: List[Dict[str, str]] = [
        {"value": "professional", "label": "专业正式", "description": "适合商务和正式场合",
         "guidance": "专业正式、逻辑清晰、数据驱动"},
        {"value": "casual", "label": "轻松随意", "description": "适合日常交流和社交媒体",
         "guidance": "轻松随意、口语化、亲切自然"},
        {"value": "creative", "label": "创意文艺", "description": "适合创意写作和文艺表达",
         "guidance": "创意文艺、富有想象力、文笔优美"},
        {"value": "technical", "label": "技术专业", "description": "适合技术文档和专业说明",
         "guidance": "技术专业、严谨准确、术语规范"},
        {"value": "marketing", "label": "营销推广", "description": "适合产品推广和营销文案",
         "guidance": "营销推广、吸引眼球、引导转化"},
        {"value": "news", "label": "新闻报道", "description": "适合新闻资讯和客观报道",
         "guidance": "新闻报道、客观中立、信息密集"},
    ]

    # 平台仅用于驱动生成，没有对应的 /config 端点，故只保留 guidance
    PLATFORM_GUIDELINES: Dict[str, str] = {
        "wechat": "微信公众号文章，适合深度阅读，段落分明，配合小标题，字数1500-3000字",
        "weibo": "微博动态，简洁有力，140字以内核心观点，可附带话题标签",
        "zhihu": "知乎回答/文章，逻辑严密，引用数据，专业深度，字数1000-2000字",
        "xiaohongshu": "小红书笔记，生活化语气，emoji点缀，分点列举，配合关键词标签",
        "toutiao": "今日头条文章，标题吸引点击，内容通俗易懂，字数800-1500字",
        "douyin": "抖音文案/脚本，短小精悍，节奏感强，适合口播",
        "bilibili": "B站专栏/视频脚本，年轻化表达，互动感强",
    }

    CONTENT_TYPE_PRESETS: List[Dict[str, str]] = [
        {"value": "article", "label": "文章", "description": "长篇文章和深度内容",
         "guidance": "长篇深度文章"},
        {"value": "post", "label": "动态", "description": "社交媒体动态和短文",
         "guidance": "社交媒体短动态"},
        {"value": "title", "label": "标题", "description": "吸引人的标题和题目",
         "guidance": "吸引人的标题（生成5-10个备选）"},
        {"value": "summary", "label": "摘要", "description": "内容摘要和概述",
         "guidance": "内容摘要/概述"},
        {"value": "ad", "label": "广告文案", "description": "营销广告和推广文案",
         "guidance": "营销广告文案"},
        {"value": "email", "label": "邮件", "description": "邮件内容和通知",
         "guidance": "邮件内容"},
        {"value": "script", "label": "脚本", "description": "视频脚本和演讲稿",
         "guidance": "视频脚本/演讲稿"},
    ]

    def __init__(self, ai_adapter: AIAdapter) -> None:
        """
        Args:
            ai_adapter: AI 适配器（注入）
        """
        self.ai_adapter = ai_adapter

    # ------------------------------------------------------------------
    # 数据资产访问（供后端 /config 端点消费，返回 {value,label,description}）
    # ------------------------------------------------------------------
    @classmethod
    def get_styles(cls) -> List[Dict[str, str]]:
        """写作风格列表（UI 用）"""
        return [
            {"value": s["value"], "label": s["label"], "description": s["description"]}
            for s in cls.STYLE_PRESETS
        ]

    @classmethod
    def get_content_types(cls) -> List[Dict[str, str]]:
        """内容类型列表（UI 用）"""
        return [
            {"value": t["value"], "label": t["label"], "description": t["description"]}
            for t in cls.CONTENT_TYPE_PRESETS
        ]

    # ------------------------------------------------------------------
    # prompt 构建（原样迁自 backend _build_prompt）
    # ------------------------------------------------------------------
    def build_prompt(
        self,
        content_type: str,
        style: str,
        platform: str,
        title: str,
        additional_requirements: str = "",
        source_content: str = "",
        brand_context: str = "",
    ) -> str:
        """根据参数构建中文 Prompt"""
        style_guidance = self._style_guidance(style, "专业正式")
        platform_guide = self.PLATFORM_GUIDELINES.get(platform, "通用平台，适当控制篇幅")
        type_desc = self._content_type_guidance(content_type, "文章")

        prompt_parts = [
            "你是一位资深的中文内容创作专家。请根据以下要求创作内容：",
            "",
            f"【内容类型】{type_desc}",
            f"【写作风格】{style_guidance}",
            f"【目标平台】{platform_guide}",
            f"【标题/主题】{title}",
        ]

        if brand_context:
            prompt_parts.append(brand_context)

        if additional_requirements:
            prompt_parts.append(f"【额外要求】{additional_requirements}")

        if source_content:
            truncated = source_content[:3000] if len(source_content) > 3000 else source_content
            prompt_parts.append(
                f"【参考素材】请基于以下素材进行创作（可以改写、扩展、提炼观点）：\n{truncated}"
            )

        prompt_parts.extend([
            "",
            "【输出要求】",
            "1. 直接输出正文内容，使用 HTML 格式（h2/h3/p/ul/li/em/strong 标签）",
            "2. 内容原创，不要出现「本文由AI生成」等提示",
            "3. 确保内容有价值、有深度、有可读性",
            "4. 适当使用小标题分段，提升阅读体验",
        ])

        return "\n".join(prompt_parts)

    def _style_guidance(self, style: str, default: str) -> str:
        for s in self.STYLE_PRESETS:
            if s["value"] == style:
                return s["guidance"]
        return default

    def _content_type_guidance(self, content_type: str, default: str) -> str:
        for t in self.CONTENT_TYPE_PRESETS:
            if t["value"] == content_type:
                return t["guidance"]
        return default

    # ------------------------------------------------------------------
    # AI 生成
    # ------------------------------------------------------------------
    async def generate(
        self,
        content_type: str = "article",
        style: str = "professional",
        platform: str = "wechat",
        title: str = "",
        additional_requirements: str = "",
        source_content: str = "",
        brand_context: str = "",
        *,
        max_tokens: int = 2000,
        temperature: float = 0.7,
        **adapter_kwargs: Any,
    ) -> Dict[str, Any]:
        """
        构建提示词并调用 AI 生成内容。

        adapter_kwargs 透传给 AIAdapter.generate_text（如后端的 model=、user_id=），
        由具体适配器决定是否使用；SDK 内置适配器会忽略不识别的参数。

        Returns:
            {
                "success": True,
                "content": "...",
                "tokens_used": 0, "input_tokens": 0, "output_tokens": 0,
                "cost": 0.0, "provider": "...", "model": "..."
            }
            失败时返回 {"success": False, "error": "..."}.
        """
        prompt = self.build_prompt(
            content_type=content_type,
            style=style,
            platform=platform,
            title=title,
            additional_requirements=additional_requirements,
            source_content=source_content,
            brand_context=brand_context,
        )

        try:
            result = await self.ai_adapter.generate_text(
                prompt=prompt,
                max_tokens=max_tokens,
                temperature=temperature,
                **adapter_kwargs,
            )
            return {
                "success": True,
                "content": result.get("content", ""),
                "tokens_used": result.get("tokens_used", 0),
                "input_tokens": result.get("input_tokens", 0),
                "output_tokens": result.get("output_tokens", 0),
                "cost": result.get("cost", 0.0),
                "provider": result.get("provider", "unknown"),
                "model": result.get("model", "unknown"),
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
            }

    # ------------------------------------------------------------------
    # 裸 prompt 文本生成（透传 AIAdapter.generate_text）
    # ------------------------------------------------------------------

    async def generate_text(
        self,
        prompt: str,
        max_tokens: int = 2000,
        temperature: float = 0.7,
        **adapter_kwargs: Any,
    ) -> Dict[str, Any]:
        """裸 prompt 文本生成。

        与 generate()（结构化内容生成，内部构建提示词）不同，本方法直接把
        prompt 透传给 AIAdapter.generate_text，适用于工作流等只需"执行一段
        提示词"的场景。adapter_kwargs 透传给 AIAdapter（如后端的 model=、
        user_id=），由具体适配器决定是否使用。

        Returns:
            adapter 原始返回 Dict（至少含 content/model/provider）。
        """
        return await self.ai_adapter.generate_text(
            prompt=prompt,
            max_tokens=max_tokens,
            temperature=temperature,
            **adapter_kwargs,
        )

    # ------------------------------------------------------------------
    # 生图提示词优化（单一来源：从 backend routers/ai_generation.py 迁入）
    # ------------------------------------------------------------------

    _IMAGE_PROMPT_OPTIMIZER_SYS: str = (
        "你是一个专业的Midjourney/Stable Diffusion等AI绘画提示词（Prompt）优化专家。"
        "请将用户输入的简短意图或中文描述，扩写为一段高质量、细节丰富、结构合理的英文绘画提示词（Prompt）。"
        "要求：\n"
        "1. 包含主体描述、环境背景、光影细节、镜头视角、艺术风格（例如：8k resolution, highly detailed, masterpieces, cinematic lighting, conceptual art 等）。\n"
        "2. **直接且仅** 输出扩写后的英文提示词，不要输出任何额外的解释和问候语。"
    )

    async def optimize_image_prompt(
        self,
        original_prompt: str,
        *,
        max_tokens: int = 800,
        temperature: float = 0.7,
        **adapter_kwargs: Any,
    ) -> Dict[str, Any]:
        """
        一键优化生图提示词。

        将用户输入的简短意图或中文描述，扩写为高质量的英文绘画提示词。

        adapter_kwargs 透传给 AIAdapter.chat（如后端的 model=、user_id=）。

        Returns:
            {
                "success": True,
                "optimized_prompt": "cinematic lighting, ultra detailed, ...",
                "provider": "...",
                "model": "..."
            }
            失败时返回 {"success": False, "error": "..."}.
        """
        if not isinstance(self.ai_adapter, ChatCapable):
            return {
                "success": False,
                "error": (
                    f"AI 适配器 {type(self.ai_adapter).__name__} 不支持 chat 方法"
                    "（需实现 autograph_content_sdk.protocols.ChatCapable）"
                ),
            }

        messages = [
            {"role": "system", "content": self._IMAGE_PROMPT_OPTIMIZER_SYS},
            {"role": "user", "content": f"需要优化的提示词目标：\n{original_prompt}"},
        ]

        try:
            result = await self.ai_adapter.chat(
                messages=messages,
                max_tokens=max_tokens,
                temperature=temperature,
                **adapter_kwargs,
            )
            return {
                "success": True,
                "optimized_prompt": result.get("content", "").strip(),
                "provider": result.get("provider", "unknown"),
                "model": result.get("model", "unknown"),
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
            }

    # ------------------------------------------------------------------
    # 图片生成（纯透传，不归一化返回结构——三家 adapter 返回字段不一致，
    # 归一化会破坏前端契约。各 adapter 原始返回什么，SDK 透传什么。）
    # ------------------------------------------------------------------

    async def generate_image(
        self,
        prompt: str,
        size: str = "1024x1024",
        quality: str = "standard",
        n: int = 1,
        **adapter_kwargs: Any,
    ) -> Dict[str, Any]:
        """
        生成图片。

        adapter_kwargs 透传给 AIAdapter.generate_image（如后端的 model=、user_id=）。

        Returns:
            adapter 原始返回 Dict（至少含 data/provider/model）。
            后端 ModelManagerAIAdapter 透传 AIModelManager.generate_image 的结果，
            即 {"data": [{"url": ..., ...}], "model": "...", "provider": "..."}。
        """
        if not isinstance(self.ai_adapter, ImageCapable):
            raise TypeError(
                f"AI 适配器 {type(self.ai_adapter).__name__} 不支持 generate_image 方法"
                "（需实现 autograph_content_sdk.protocols.ImageCapable）"
            )

        return await self.ai_adapter.generate_image(
            prompt=prompt,
            size=size,
            quality=quality,
            n=n,
            **adapter_kwargs,
        )
