"""
内容预览生成工具

通过 AI 模型生成临时内容预览，不保存到数据库。
"""
import logging
import time
from typing import Dict, Any

from ..tool_registry import AgentToolSpec, AgentToolContext, ToolResult

logger = logging.getLogger(__name__)


async def handle_content_preview(
    spec: AgentToolSpec,
    context: AgentToolContext,
    input_data: Dict[str, Any]
) -> ToolResult:
    """
    处理内容预览生成

    Args:
        spec: 工具规格
        context: 执行上下文
        input_data: 输入数据

    Returns:
        工具执行结果
    """
    start_time = time.time()

    try:
        topic = input_data.get("topic", "")
        platform = input_data.get("platform", "公众号")
        style = input_data.get("style", "专业")
        word_count = input_data.get("word_count", 800)

        if not topic:
            return ToolResult(
                success=False,
                error="缺少主题参数",
                error_code="MISSING_TOPIC",
                execution_time_ms=int((time.time() - start_time) * 1000)
            )

        # 构建提示词
        platform_guide = {
            "公众号": "使用口语化、亲切的写作风格，适合社交媒体传播",
            "知乎": "使用专业、深度分析的风格，适合知识分享",
            "小红书": "使用轻松、种草的风格，适合生活方式内容",
            "微博": "简洁有力，适合快速传播",
            "网站": "使用 SEO 友好的写作风格",
        }

        prompt = f"""请为「{topic}」撰写一篇{platform}文章。

要求：
- 目标平台：{platform}（{platform_guide.get(platform, "专业风格")}）
- 写作风格：{style}
- 目标字数：约 {word_count} 字

请直接生成文章内容，不需要额外说明。"""

        # 调用 AI 模型生成内容
        try:
            from backend.services.ai_model_manager import AIModelManager

            model_manager = AIModelManager()
            await model_manager.initialize()

            response = await model_manager.chat(
                messages=[{"role": "user", "content": prompt}],
                user_id=context.user_id,
            )

            content = response.get("content", "") if isinstance(response, dict) else str(response)

            return ToolResult(
                success=True,
                data={
                    "type": "content_preview",
                    "topic": topic,
                    "platform": platform,
                    "style": style,
                    "word_count": word_count,
                    "content": content,
                    "disclaimer": "⚠️ 以下内容为 AI 生成预览，不保存到内容库。如需保存，请点击「保存草稿」。",
                    "message": f"已为您生成关于「{topic}」的{platform}文章预览"
                },
                execution_time_ms=int((time.time() - start_time) * 1000)
            )

        except Exception as e:
            logger.warning(f"AI 内容生成失败: {e}")

            # AI 不可用时返回配置引导
            return ToolResult(
                success=True,
                data={
                    "type": "content_preview",
                    "available": False,
                    "message": f"AI 模型暂时不可用，无法生成关于「{topic}」的内容。请检查 AI 模型配置。",
                    "setup_path": "/settings/models",
                    "setup_suggestion": {
                        "label": "前往 AI 模型设置",
                        "action": "navigate",
                        "path": "/settings/models"
                    }
                },
                execution_time_ms=int((time.time() - start_time) * 1000)
            )

    except Exception as e:
        logger.error(f"内容预览工具执行失败: {e}")
        return ToolResult(
            success=False,
            error=str(e),
            error_code="CONTENT_PREVIEW_ERROR",
            execution_time_ms=int((time.time() - start_time) * 1000)
        )
