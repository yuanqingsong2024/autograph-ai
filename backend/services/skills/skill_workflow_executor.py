"""基于 Skills 的工作流执行器 - Skill-driven Workflow Executor。

将 Skills 系统与工作流引擎集成，支持：
- 自然语言意图路由到最佳 Skill
- Skill 驱动的 DAG 节点执行
- 渐进式加载和专业工作流
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, TYPE_CHECKING

from .loader import SkillLoader
from .registry import SkillRegistry
from .types import LoadLevel, Skill

if TYPE_CHECKING:
    pass

logger = logging.getLogger(__name__)


class SkillWorkflowExecutor:
    """基于 Skills 的工作流执行器。

    使用 SkillRegistry 进行意图路由，自动选择最佳 Skill 执行任务。
    支持 Skill 驱动的 DAG 节点（type="skill"）。
    """

    def __init__(self, skills_root: Path | None = None):
        self._loader = SkillLoader()
        self._registry = SkillRegistry(self._loader)
        self._initialized = False

        if skills_root:
            self._skills_root = skills_root
        else:
            self._skills_root = Path(__file__).parent / "skills"

    def initialize(self, root_dir: Path | None = None) -> int:
        """初始化 Skill 注册表。

        Args:
            root_dir: 项目根目录，用于搜索 Skills

        Returns:
            加载的 Skills 数量
        """
        if root_dir is None:
            root_dir = self._skills_root.parent.parent

        count = self._registry.initialize(root_dir)
        self._initialized = True
        logger.info(f"[SkillWorkflowExecutor] 初始化完成，加载 {count} 个 Skills")
        return count

    def ensure_initialized(self) -> None:
        """确保已初始化。"""
        if not self._initialized:
            self.initialize()

    def route_intent(self, intent: str) -> str | None:
        """将自然语言意图路由到最佳 Skill。

        Args:
            intent: 自然语言描述的任务

        Returns:
            匹配的 Skill 名称，未匹配返回 None
        """
        self.ensure_initialized()
        matched = self._registry.route_intent(intent)
        if matched:
            logger.debug(f"[SkillWorkflowExecutor] 意图 '{intent}' → Skill '{matched.name}'")
            return matched.name
        logger.warning(f"[SkillWorkflowExecutor] 意图 '{intent}' 未匹配到 Skill")
        return None

    async def execute_skill(
        self,
        skill_name: str,
        task: str,
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """执行指定的 Skill 任务。

        Args:
            skill_name: Skill 名称
            task: 具体任务描述
            context: 上下文数据

        Returns:
            执行结果
        """
        self.ensure_initialized()

        skill = self._registry.load_skill(skill_name, LoadLevel.FULL)
        if not skill:
            raise ValueError(f"Skill 未找到: {skill_name}")

        logger.info(f"[SkillWorkflowExecutor] 执行 Skill '{skill_name}': {task}")

        result = {
            "skill_name": skill_name,
            "task": task,
            "context": context or {},
        }

        if skill_name == "seo-analysis":
            result.update(await self._exec_seo_analysis(skill, task, context))
        elif skill_name == "geo-optimization":
            result.update(await self._exec_geo_optimization(skill, task, context))
        elif skill_name == "content-generation":
            result.update(await self._exec_content_generation(skill, task, context))
        elif skill_name == "multi-platform-publish":
            result.update(await self._exec_multi_platform_publish(skill, task, context))
        else:
            result["output"] = f"Skill '{skill_name}' 执行完成（通用模式）"
            result["status"] = "success"

        return result

    async def _exec_seo_analysis(
        self,
        skill: Skill,
        task: str,
        context: dict[str, Any] | None,
    ) -> dict[str, Any]:
        """执行 SEO 分析任务。"""
        try:
            from backend.services.seo_analyzer import SEOAnalyzer
        except ImportError:
            from backend.services.seo_analyzer import SEOAnalyzer

        content = context.get("content", "") if context else task
        title = context.get("title", "") if context else ""
        keywords = context.get("keywords", []) if context else []

        analyzer = SEOAnalyzer()
        analysis_result = await analyzer.analyze(
            content=content,
            title=title,
            keywords=keywords,
        )

        return {
            "analysis_result": analysis_result,
            "status": "success",
        }

    async def _exec_geo_optimization(
        self,
        skill: Skill,
        task: str,
        context: dict[str, Any] | None,
    ) -> dict[str, Any]:
        """执行 GEO 优化任务。"""
        try:
            from backend.services.geo_optimizer_engine import GEOOptimizerEngine
        except ImportError:
            from backend.services.geo_optimizer_engine import GEOOptimizerEngine

        content = context.get("content", "") if context else task
        title = context.get("title", "") if context else ""

        optimizer = GEOOptimizerEngine()
        result = await optimizer.optimize(
            content=content,
            title=title,
        )

        return {
            "optimization_result": result,
            "status": "success",
        }

    async def _exec_content_generation(
        self,
        skill: Skill,
        task: str,
        context: dict[str, Any] | None,
    ) -> dict[str, Any]:
        """执行内容生成任务。"""
        try:
            from backend.services.content_generator import get_content_generator
        except ImportError:
            from backend.services.content_generator import get_content_generator

        topic = context.get("topic", task) if context else task
        keywords = context.get("keywords", []) if context else []
        content_type = context.get("content_type", "article") if context else "article"

        generator = get_content_generator()
        result = await generator.generate_text(
            prompt=f"请生成一篇关于 {topic} 的{content_type}类型内容，关键词: {', '.join(keywords)}",
            model=generator.default_model,
        )

        return {
            "generated_content": result.get("content", "") if isinstance(result, dict) else str(result),
            "status": "success",
        }

    async def _exec_multi_platform_publish(
        self,
        skill: Skill,
        task: str,
        context: dict[str, Any] | None,
    ) -> dict[str, Any]:
        """执行多平台发布任务。"""
        content = context.get("content", "") if context else ""
        platform = context.get("platform", "wechat") if context else "wechat"

        return {
            "platform": platform,
            "converted_content": content,
            "status": "queued",
            "message": f"已创建发布任务到 {platform}",
        }

    def get_skill_info(self, skill_name: str) -> dict[str, Any] | None:
        """获取 Skill 信息。

        Args:
            skill_name: Skill 名称

        Returns:
            Skill 元数据，未找到返回 None
        """
        self.ensure_initialized()
        skill = self._registry.load_skill(skill_name, LoadLevel.METADATA)
        if not skill:
            return None

        return {
            "name": skill.metadata.name,
            "description": skill.metadata.description,
            "version": skill.metadata.version,
            "category": skill.metadata.category,
            "timeout": skill.metadata.timeout,
        }

    def list_skills(self) -> list[dict[str, Any]]:
        """列出所有可用的 Skills。"""
        self.ensure_initialized()
        return [
            {
                "name": m.name,
                "description": m.description,
                "category": m.category,
            }
            for m in self._loader.get_all_metadata()
        ]

    def suggest_next_skill(self, current_skill: str | None, output: Any) -> str | None:
        """基于当前 Skill 和输出建议下一个 Skill。

        Args:
            current_skill: 当前执行的 Skill
            output: 当前 Skill 的输出

        Returns:
            建议的下一个 Skill 名称
        """
        workflow_hints = {
            ("seo-analysis",): "geo-optimization",
            ("geo-optimization",): "content-generation",
            ("content-generation",): "multi-platform-publish",
            ("content-generation", "geo-optimization"): "multi-platform-publish",
        }

        key = (current_skill,) if current_skill else ()
        return workflow_hints.get(key)

    def get_statistics(self) -> dict[str, Any]:
        """获取统计信息。"""
        self.ensure_initialized()
        return self._registry.get_statistics()


# 单例模式
_skill_executor: SkillWorkflowExecutor | None = None


def get_skill_executor() -> SkillWorkflowExecutor:
    """获取 SkillWorkflowExecutor 单例。"""
    global _skill_executor
    if _skill_executor is None:
        _skill_executor = SkillWorkflowExecutor()
    return _skill_executor
