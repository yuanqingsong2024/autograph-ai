"""
DAG 工作流引擎

负责解析用户定义的 DAG 工作流配置，按拓扑序逐节点执行。
支持节点类型：collect / ai_generate / ai_image / filter / save / publish / skill

使用 FastAPI BackgroundTasks + Redis 状态广播实现异步执行。

集成 Skills 系统：
- skill 节点类型支持自然语言意图路由
- SkillWorkflowExecutor 提供专业 Skill 执行能力
"""

import json
import asyncio
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional
from collections import defaultdict, deque
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


# =============================================================================
# 数据结构
# =============================================================================

@dataclass
class NodeConfig:
    """DAG 节点配置"""
    id: str
    type: str               # collect / ai_generate / ai_image / filter / save / publish
    label: str = ""
    params: Dict[str, Any] = field(default_factory=dict)


@dataclass
class EdgeConfig:
    """DAG 边配置"""
    source: str
    target: str


@dataclass
class DAGConfig:
    """DAG 完整配置"""
    nodes: List[NodeConfig]
    edges: List[EdgeConfig]


@dataclass
class NodeResult:
    """单个节点的执行结果"""
    node_id: str
    status: str  # success / failed / skipped
    output: Any = None
    error: Optional[str] = None
    duration_ms: float = 0


# =============================================================================
# DAG 解析器
# =============================================================================

class DAGParser:
    """将 JSON 配置解析为可执行的拓扑序列"""

    @staticmethod
    def parse(config_json: str) -> DAGConfig:
        """
        解析 JSON 字符串为 DAGConfig

        Args:
            config_json: {"nodes": [...], "edges": [...]} 格式的 JSON

        Returns:
            DAGConfig 实例

        Raises:
            ValueError: 配置格式错误
        """
        try:
            config = json.loads(config_json)
        except json.JSONDecodeError as e:
            raise ValueError(f"DAG 配置 JSON 解析失败: {e}")

        nodes = [
            NodeConfig(
                id=n["id"],
                type=n["type"],
                label=n.get("label", ""),
                params=n.get("params", {})
            )
            for n in config.get("nodes", [])
        ]

        edges = [
            EdgeConfig(source=e["source"], target=e["target"])
            for e in config.get("edges", [])
        ]

        if not nodes:
            raise ValueError("DAG 至少需要一个节点")

        return DAGConfig(nodes=nodes, edges=edges)

    @staticmethod
    def topological_sort(dag: DAGConfig) -> List[str]:
        """
        对 DAG 做 Kahn 拓扑排序，返回节点 ID 执行顺序

        Raises:
            ValueError: 存在环依赖
        """
        in_degree: Dict[str, int] = {n.id: 0 for n in dag.nodes}
        adjacency: Dict[str, List[str]] = defaultdict(list)

        for edge in dag.edges:
            adjacency[edge.source].append(edge.target)
            in_degree[edge.target] = in_degree.get(edge.target, 0) + 1

        queue = deque([nid for nid, deg in in_degree.items() if deg == 0])
        order: List[str] = []

        while queue:
            current = queue.popleft()
            order.append(current)
            for neighbor in adjacency[current]:
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)

        if len(order) != len(dag.nodes):
            raise ValueError("DAG 配置中存在环依赖，无法执行")

        return order


# =============================================================================
# 节点执行器
# =============================================================================

class NodeExecutor:
    """
    节点执行器 — 根据节点类型调用对应后端服务

    每个 handler 接收 (node_config, context) 并返回执行输出，
    context 是前序节点的输出合集，允许后续节点引用上游结果。
    """

    def __init__(self):
        self._handlers = {
            "collect": self._exec_collect,
            "ai_generate": self._exec_ai_generate,
            "ai_image": self._exec_ai_image,
            "filter": self._exec_filter,
            "save": self._exec_save,
            "publish": self._exec_publish,
            "skill": self._exec_skill,
            "seo_analyze": self._exec_seo_analyze,
            "geo_optimize": self._exec_geo_optimize,
            "content_generate": self._exec_content_generate,
            "multi_publish": self._exec_multi_publish,
        }
        self._skill_executor = None

    async def execute(self, node: NodeConfig, context: Dict[str, Any]) -> Any:
        """
        执行单个节点

        Args:
            node: 节点配置
            context: 上下文（前序节点的输出映射）

        Returns:
            节点执行输出
        """
        handler = self._handlers.get(node.type)
        if not handler:
            raise ValueError(f"不支持的节点类型: {node.type}")

        logger.info(f"[WorkflowEngine] 执行节点 [{node.id}] 类型={node.type}")
        return await handler(node, context)

    # ---- 以下为各节点类型的具体实现 ----

    async def _exec_collect(self, node: NodeConfig, context: Dict[str, Any]) -> Any:
        """数据采集节点"""
        from backend.services.collector_manager import CollectorManager
        from backend.services.config_manager import ConfigManager

        params = node.params
        platforms = params.get("platforms", ["weibo"])
        keywords = params.get("keywords", [])
        max_count = params.get("max_count", 10)

        # BUG-COLLECT-TZ-01 缺陷 A 修复：CollectorManager() 缺必需参数 config_manager
        # 必崩（QA 实测 workflow_runs.status='failed'：missing 1 required positional
        # argument: 'config_manager'）。与 routers/data_collection.py get_collector_manager
        # 及 services/collector_manager.py create_collector_manager 用法对齐：
        #   构造(config_manager, user_id) -> initialize(user_id) -> collect -> cleanup
        # user_id 由 WorkflowEngine.run() 注入 node.params（用于按用户加载 API 配置）。
        user_id = params.get("user_id")

        config_manager = ConfigManager()
        collector = CollectorManager(config_manager, user_id=user_id)
        try:
            await collector.initialize(user_id=user_id)
            results = await collector.collect(
                platforms=platforms,
                keywords=keywords,
                max_count=max_count
            )
        finally:
            # 释放适配器资源（与 data_collection.get_collector_manager 重置时一致）
            try:
                await collector.cleanup()
            except Exception as e:
                logger.warning(f"[WorkflowEngine] 清理采集管理器失败: {e}")

        # 注意：collect() 返回 CollectionResult（dataclass，无 __len__），
        # 不能 len(results)；items/collected_count 是其字段。
        return {
            "collected_count": results.collected_count if results else 0,
            "items": results.items if results else []
        }

    async def _exec_ai_generate(self, node: NodeConfig, context: Dict[str, Any]) -> Any:
        """AI 文本生成节点"""
        from backend.services.content_generator import get_content_generator

        params = node.params
        # 从上游节点获取内容，或使用 params 中的 prompt
        source_node = params.get("source_node")
        prompt = params.get("prompt", "")

        if source_node and source_node in context:
            upstream = context[source_node]
            # 如果上游是采集节点，拼接内容作为参考素材
            if isinstance(upstream, dict) and "items" in upstream:
                items = upstream["items"]
                reference = "\n---\n".join([
                    f"标题: {item.get('title', '')}\n内容: {item.get('content', '')}"
                    for item in items[:5]
                ])
                prompt = f"{prompt}\n\n参考素材:\n{reference}"

        generator = get_content_generator()
        model_id = params.get("model_id") or generator.default_model

        result = await generator.generate_text(
            prompt=prompt,
            model=model_id,
            max_tokens=params.get("max_tokens", 2000)
        )

        return {
            "generated_text": result.get("content", "") if isinstance(result, dict) else str(result),
            "model_used": model_id
        }

    async def _exec_ai_image(self, node: NodeConfig, context: Dict[str, Any]) -> Any:
        """AI 图片生成节点"""
        from backend.services.content_generator import get_content_generator

        params = node.params
        prompt = params.get("prompt", "")

        # 支持从上游文本节点提取关键词作为图片 prompt
        source_node = params.get("source_node")
        if source_node and source_node in context:
            upstream = context[source_node]
            if isinstance(upstream, dict) and "generated_text" in upstream:
                prompt = prompt or upstream["generated_text"][:200]

        generator = get_content_generator()
        # 用 default_model 兜底：原代码硬编码 "dall-e-3" 且因 model_id= 关键字
        # 不匹配签名而从未生效（始终落到默认适配器），改走薄壳后用 default_model
        # 保持"未指定模型时用默认适配器"的实际行为。
        model_id = params.get("model_id") or generator.default_model

        result = await generator.generate_image(
            prompt=prompt,
            model=model_id,
            size=params.get("size", "1024x1024")
        )

        # generate_image 返回 {"data": [{"url": ...}, ...], ...}，
        # 原代码误取 result.get("url") 永远为空，这里按真实结构取首张 URL。
        image_url = ""
        if isinstance(result, dict):
            data = result.get("data") or []
            if data and isinstance(data, list):
                image_url = data[0].get("url", "") or ""

        return {
            "image_url": image_url,
            "model_used": model_id
        }

    async def _exec_filter(self, node: NodeConfig, context: Dict[str, Any]) -> Any:
        """过滤节点 — 根据条件筛选上游数据"""
        params = node.params
        source_node = params.get("source_node")

        if not source_node or source_node not in context:
            return {"items": [], "filtered_count": 0}

        upstream = context[source_node]
        items = upstream.get("items", []) if isinstance(upstream, dict) else []

        min_length = params.get("min_content_length", 0)
        keyword_filter = params.get("must_contain", "")

        filtered = []
        for item in items:
            content = item.get("content", "")
            if len(content) < min_length:
                continue
            if keyword_filter and keyword_filter.lower() not in content.lower():
                continue
            filtered.append(item)

        return {
            "items": filtered,
            "filtered_count": len(filtered),
            "original_count": len(items)
        }

    async def _exec_save(self, node: NodeConfig, context: Dict[str, Any]) -> Any:
        """保存到素材库节点"""
        try:
            from backend.core.database_config import db_manager
        except ImportError:
            from backend.core.database_config import db_manager

        params = node.params
        source_node = params.get("source_node")

        if not source_node or source_node not in context:
            return {"saved_count": 0}

        upstream = context[source_node]
        items = []

        # 兼容不同上游输出格式
        if isinstance(upstream, dict):
            if "items" in upstream:
                items = upstream["items"]
            elif "generated_text" in upstream:
                items = [{"title": "AI 生成内容", "content": upstream["generated_text"]}]

        saved_count = 0
        tags = params.get("tags", [])
        tags_json = json.dumps(tags, ensure_ascii=False) if tags else None

        # P1a 决策 18：归属用户组织（无组织/无 users 表 → 留 NULL，不猜测）
        _wf_user_id = params.get("user_id", 1)
        _org_id = None
        try:
            _org_rows = db_manager.execute_query(
                "SELECT organization_id FROM users WHERE id = ?",
                [_wf_user_id],
            )
            _org_id = _org_rows[0]["organization_id"] if _org_rows else None
        except Exception:
            _org_id = None

        for item in items:
            try:
                import uuid
                code = f"WF-{int(datetime.now().timestamp())}-{uuid.uuid4().hex[:6]}"
                query = """
                INSERT INTO collected_data (
                    user_id, organization_id, code, title, content, platform, url,
                    keywords, tags, status, collected_at, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """
                db_manager.execute_query(query, (
                    params.get("user_id", 1),
                    _org_id,
                    code,
                    item.get("title", ""),
                    item.get("content", ""),
                    item.get("source", "workflow"),
                    item.get("source_url", ""),
                    json.dumps(item.get("keywords", []), ensure_ascii=False),
                    tags_json,
                    "success",
                    datetime.now(),
                    datetime.now()
                ))
                saved_count += 1
            except Exception as e:
                logger.error(f"保存素材失败: {e}")

        return {"saved_count": saved_count}

    async def _exec_publish(self, node: NodeConfig, context: Dict[str, Any]) -> Any:
        """发布节点 — 调用真实发布服务并落库"""
        params = node.params
        platforms = params.get("platforms", [])
        user_id = params.get("user_id")
        source_node = params.get("source_node")

        content = ""
        if source_node and source_node in context:
            upstream = context[source_node]
            if isinstance(upstream, dict):
                content = upstream.get("generated_text", "") or upstream.get("content", "")
            elif isinstance(upstream, str):
                content = upstream

        if not content:
            content = params.get("content", "")

        if not content:
            return {
                "status": "failed",
                "platforms": platforms,
                "message": "无可发布内容（上游未提供内容）",
            }

        # P1a：发布额度预检（工作流发布，多平台单内容 → content_id 去重口径，计 1 篇；
        # 须在发布动作之前，超限整批拒绝）
        if user_id:
            try:
                from backend.core.database_config import db_manager
                from backend.services.resource_quota import check_and_raise, get_user_org_id

                _real_org = get_user_org_id(db_manager, int(user_id))
                check_and_raise(
                    db_manager,
                    feature="publish",
                    user_id=int(user_id),
                    org_id=_real_org,
                    delta=1 if content else 0,  # content_id 去重：1 篇内容发多平台计 1 篇
                )
            except Exception as pub_quota_err:
                logger.warning(f"发布额度预检异常（放行，避免工作流中断）: {pub_quota_err}")

        results = []
        for platform in platforms:
            try:
                result = await self._publish_to_platform(user_id, platform, content, params)
                results.append({
                    "platform": platform,
                    "success": result.get("success", False),
                    "url": result.get("url"),
                    "error": result.get("error"),
                })
            except Exception as e:
                logger.error(f"工作流发布到 {platform} 失败: {e}")
                results.append({
                    "platform": platform,
                    "success": False,
                    "error": str(e),
                })

        return {
            "status": "completed",
            "platforms": platforms,
            "results": results,
        }

    async def _publish_to_platform(
        self,
        user_id: Optional[int],
        platform: str,
        content: str,
        params: Dict[str, Any],
    ) -> Dict[str, Any]:
        """发布内容到单个平台并写入发布记录"""
        try:
            from backend.core.database_config import db_manager
            from backend.services.publishers.publisher_factory import PublisherFactory
            from backend.services.sqlite_platform_config_service import SQLitePlatformConfigService
        except ImportError:
            from backend.core.database_config import db_manager
            from backend.services.publishers.publisher_factory import PublisherFactory
            from backend.services.sqlite_platform_config_service import SQLitePlatformConfigService

        publish_status = "success"
        error_message = None
        platform_post_id = None
        publish_url = None
        title = params.get("title", "")

        try:
            platform_service = SQLitePlatformConfigService()
            platform_configs = platform_service.get_user_platform_configs(user_id or 0)
            platform_config = platform_configs.get("platforms", {}).get(platform, {})

            if platform_config.get("configured") and platform_config.get("enabled"):
                publisher = PublisherFactory.get_publisher(platform)
                if publisher:
                    result = await publisher.publish(
                        content_data={"title": title, "content": content},
                        platform_config=platform_config,
                    )
                    publish_status = "success" if result.get("success") else "failed"
                    error_message = result.get("error")
                    platform_post_id = result.get("post_id")
                    publish_url = result.get("url")
                else:
                    publish_status = "skipped"
                    error_message = f"平台 {platform} 暂无发布适配器"
            else:
                publish_status = "skipped"
                error_message = f"平台 {platform} 未配置或未启用"
        except Exception as pub_err:
            publish_status = "failed"
            error_message = str(pub_err)
            logger.error(f"发布到 {platform} 失败: {pub_err}")

        try:
            # P1a：加 organization_id（发布记录按组织计数的第三处写库入口）
            _org_rows = db_manager.execute_query(
                "SELECT organization_id FROM users WHERE id = ?",
                [user_id or 0],
            )
            _org_id = _org_rows[0]["organization_id"] if _org_rows else None
            db_manager.execute_update(
                """
                INSERT INTO publish_records
                (user_id, organization_id, content_id, platform, platform_post_id, status, publish_time, error_message, created_at)
                VALUES (?, ?, NULL, ?, ?, ?, CURRENT_TIMESTAMP, ?, CURRENT_TIMESTAMP)
                """,
                [user_id or 0, _org_id, platform, platform_post_id, publish_status, error_message],
            )
        except Exception as rec_err:
            logger.warning(f"写入发布记录失败: {rec_err}")

        return {
            "success": publish_status == "success",
            "status": publish_status,
            "url": publish_url,
            "post_id": platform_post_id,
            "error": error_message,
        }

    async def _exec_skill(self, node: NodeConfig, context: Dict[str, Any]) -> Any:
        """Skill 节点 — 基于自然语言意图路由执行 Skill"""
        params = node.params
        intent = params.get("intent", params.get("task", ""))

        if not intent:
            raise ValueError("Skill 节点缺少 intent 参数")

        if self._skill_executor is None:
            from backend.services.skills.skill_workflow_executor import get_skill_executor
            self._skill_executor = get_skill_executor()
            self._skill_executor.initialize()

        result = await self._skill_executor.execute_skill(
            skill_name="",
            task=intent,
            context=context,
        )

        return result

    async def _exec_seo_analyze(self, node: NodeConfig, context: Dict[str, Any]) -> Any:
        """SEO 分析节点 — 执行 SEO 分析任务"""
        params = node.params
        source_node = params.get("source_node")

        content = ""
        if source_node and source_node in context:
            upstream = context[source_node]
            if isinstance(upstream, dict):
                content = upstream.get("generated_text", "") or upstream.get("content", "")
            elif isinstance(upstream, str):
                content = upstream

        title = params.get("title", "")
        keywords = params.get("keywords", [])

        try:
            from backend.services.seo_analyzer import SEOAnalyzer
        except ImportError:
            from backend.services.seo_analyzer import SEOAnalyzer

        analyzer = SEOAnalyzer()
        result = await analyzer.analyze(
            content=content or params.get("content", ""),
            title=title,
            keywords=keywords,
        )

        return result

    async def _exec_geo_optimize(self, node: NodeConfig, context: Dict[str, Any]) -> Any:
        """GEO 优化节点 — 执行 GEO 优化任务"""
        params = node.params
        source_node = params.get("source_node")

        content = ""
        if source_node and source_node in context:
            upstream = context[source_node]
            if isinstance(upstream, dict):
                content = upstream.get("generated_text", "") or upstream.get("content", "")
            elif isinstance(upstream, str):
                content = upstream

        title = params.get("title", "")

        try:
            from backend.services.geo_optimizer_engine import GEOOptimizerEngine
        except ImportError:
            from backend.services.geo_optimizer_engine import GEOOptimizerEngine

        optimizer = GEOOptimizerEngine()
        result = await optimizer.optimize(
            content=content or params.get("content", ""),
            title=title,
        )

        return result

    async def _exec_content_generate(self, node: NodeConfig, context: Dict[str, Any]) -> Any:
        """内容生成节点 — 基于 Skill 生成内容"""
        params = node.params
        source_node = params.get("source_node")

        prompt = params.get("prompt", "")
        if source_node and source_node in context:
            upstream = context[source_node]
            if isinstance(upstream, dict) and "analysis_result" in upstream:
                analysis = upstream["analysis_result"]
                keywords = analysis.get("keywords", []) if isinstance(analysis, dict) else []
                prompt = f"{prompt}\n\n目标关键词: {', '.join(keywords)}"

        from backend.services.content_generator import get_content_generator

        generator = get_content_generator()
        model_id = params.get("model_id") or generator.default_model

        result = await generator.generate_text(
            prompt=prompt,
            model=model_id,
            max_tokens=params.get("max_tokens", 2000)
        )

        return {
            "generated_text": result.get("content", "") if isinstance(result, dict) else str(result),
            "model_used": model_id
        }

    async def _exec_multi_publish(self, node: NodeConfig, context: Dict[str, Any]) -> Any:
        """多平台发布节点 — 转换并发布到多个平台"""
        params = node.params
        source_node = params.get("source_node")
        platforms = params.get("platforms", ["wechat"])

        content = ""
        if source_node and source_node in context:
            upstream = context[source_node]
            if isinstance(upstream, dict):
                content = upstream.get("generated_text", "") or upstream.get("content", "")
            elif isinstance(upstream, str):
                content = upstream

        from backend.services.skills.skill_workflow_executor import get_skill_executor
        executor = get_skill_executor()
        executor.initialize()

        results = {}
        for platform in platforms:
            result = await executor.execute_skill(
                skill_name="multi-platform-publish",
                task=f"发布到 {platform}",
                context={"content": content, "platform": platform},
            )
            results[platform] = result

        return {
            "platforms": platforms,
            "results": results,
            "status": "queued",
        }


# =============================================================================
# 工作流引擎
# =============================================================================

class WorkflowEngine:
    """
    工作流引擎 — 解析 DAG 并按拓扑序执行

    使用方式:
        engine = WorkflowEngine()
        results = await engine.run(dag_config_json, user_id, run_id)
    """

    def __init__(self):
        self._parser = DAGParser()
        self._executor = NodeExecutor()

    async def run(
        self,
        dag_config_json: str,
        user_id: int,
        run_id: int,
        on_node_start: Optional[callable] = None,
        on_node_complete: Optional[callable] = None,
    ) -> Dict[str, NodeResult]:
        """
        执行整个工作流

        Args:
            dag_config_json: DAG JSON 配置
            user_id: 执行用户 ID
            run_id: 执行记录 ID
            on_node_start: 节点开始回调 (node_id, node_type)
            on_node_complete: 节点完成回调 (node_id, result)

        Returns:
            各节点执行结果的映射 {node_id: NodeResult}
        """
        # 1. 解析 DAG
        dag = self._parser.parse(dag_config_json)
        execution_order = self._parser.topological_sort(dag)
        node_map = {n.id: n for n in dag.nodes}

        logger.info(f"[WorkflowEngine] 工作流 run_id={run_id} 开始，共 {len(execution_order)} 个节点")

        # 2. 按拓扑序执行
        context: Dict[str, Any] = {}  # 存储各节点输出，供下游引用
        results: Dict[str, NodeResult] = {}

        for node_id in execution_order:
            node = node_map[node_id]

            # 注入 user_id 到 params
            node.params["user_id"] = user_id

            if on_node_start:
                await on_node_start(node_id, node.type)

            start_time = datetime.now()
            try:
                output = await self._executor.execute(node, context)
                duration = (datetime.now() - start_time).total_seconds() * 1000

                context[node_id] = output
                result = NodeResult(
                    node_id=node_id,
                    status="success",
                    output=output,
                    duration_ms=duration
                )
            except Exception as e:
                duration = (datetime.now() - start_time).total_seconds() * 1000
                logger.error(f"[WorkflowEngine] 节点 {node_id} 执行失败: {e}")
                result = NodeResult(
                    node_id=node_id,
                    status="failed",
                    error=str(e),
                    duration_ms=duration
                )
                # 失败后终止整个工作流
                results[node_id] = result
                if on_node_complete:
                    await on_node_complete(node_id, result)
                break

            results[node_id] = result
            if on_node_complete:
                await on_node_complete(node_id, result)

        logger.info(f"[WorkflowEngine] 工作流 run_id={run_id} 完成，成功 {sum(1 for r in results.values() if r.status == 'success')} / {len(results)} 节点")
        return results

    @staticmethod
    def get_available_node_types() -> List[Dict[str, Any]]:
        """获取可用的节点类型列表"""
        return [
            {
                "type": "collect",
                "label": "数据采集",
                "icon": "Collection",
                "color": "#409EFF",
                "description": "从指定平台采集内容数据",
                "params_schema": {
                    "platforms": {"type": "array", "label": "目标平台", "required": True},
                    "keywords": {"type": "array", "label": "关键词"},
                    "max_count": {"type": "number", "label": "最大采集数", "default": 10}
                }
            },
            {
                "type": "ai_generate",
                "label": "AI 文本生成",
                "icon": "MagicStick",
                "color": "#E6A23C",
                "description": "使用 AI 模型生成或改写文本内容",
                "params_schema": {
                    "prompt": {"type": "string", "label": "提示词"},
                    "model_id": {"type": "string", "label": "模型"},
                    "source_node": {"type": "string", "label": "上游节点 ID"},
                    "max_tokens": {"type": "number", "label": "最大 Token 数", "default": 2000}
                }
            },
            {
                "type": "ai_image",
                "label": "AI 图片生成",
                "icon": "Picture",
                "color": "#F56C6C",
                "description": "使用 AI 模型生成图片",
                "params_schema": {
                    "prompt": {"type": "string", "label": "图片提示词"},
                    "model_id": {"type": "string", "label": "模型", "default": "dall-e-3"},
                    "size": {"type": "string", "label": "尺寸", "default": "1024x1024"},
                    "source_node": {"type": "string", "label": "上游节点 ID"}
                }
            },
            {
                "type": "filter",
                "label": "数据过滤",
                "icon": "Filter",
                "color": "#67C23A",
                "description": "根据规则过滤上游数据",
                "params_schema": {
                    "source_node": {"type": "string", "label": "上游节点 ID", "required": True},
                    "min_content_length": {"type": "number", "label": "最小内容长度", "default": 0},
                    "must_contain": {"type": "string", "label": "必须包含关键词"}
                }
            },
            {
                "type": "save",
                "label": "保存素材库",
                "icon": "FolderAdd",
                "color": "#909399",
                "description": "将结果保存到素材库",
                "params_schema": {
                    "source_node": {"type": "string", "label": "上游节点 ID", "required": True},
                    "tags": {"type": "array", "label": "自动标签"}
                }
            },
            {
                "type": "publish",
                "label": "发布",
                "icon": "Promotion",
                "color": "#B37FEB",
                "description": "将内容发布到指定平台",
                "params_schema": {
                    "platforms": {"type": "array", "label": "目标平台", "required": True},
                    "source_node": {"type": "string", "label": "上游节点 ID"}
                }
            },
            {
                "type": "skill",
                "label": "AI Skill",
                "icon": "Cpu",
                "color": "#9C27B0",
                "description": "基于自然语言意图路由到最佳 Skill 执行",
                "params_schema": {
                    "intent": {"type": "string", "label": "自然语言任务描述", "required": True},
                    "source_node": {"type": "string", "label": "上游节点 ID"}
                }
            },
            {
                "type": "seo_analyze",
                "label": "SEO 分析",
                "icon": "DataAnalysis",
                "color": "#00BCD4",
                "description": "分析内容的 SEO 优化潜力",
                "params_schema": {
                    "source_node": {"type": "string", "label": "上游节点 ID"},
                    "content": {"type": "string", "label": "分析内容"},
                    "title": {"type": "string", "label": "页面标题"},
                    "keywords": {"type": "array", "label": "目标关键词"}
                }
            },
            {
                "type": "geo_optimize",
                "label": "GEO 优化",
                "icon": "TrendCharts",
                "color": "#FF9800",
                "description": "优化内容在 AI 搜索引擎中的表现",
                "params_schema": {
                    "source_node": {"type": "string", "label": "上游节点 ID"},
                    "content": {"type": "string", "label": "优化内容"},
                    "title": {"type": "string", "label": "内容标题"}
                }
            },
            {
                "type": "content_generate",
                "label": "内容生成",
                "icon": "Document",
                "color": "#4CAF50",
                "description": "基于提示词生成内容",
                "params_schema": {
                    "prompt": {"type": "string", "label": "生成提示词"},
                    "source_node": {"type": "string", "label": "上游节点 ID"},
                    "model_id": {"type": "string", "label": "AI 模型"},
                    "max_tokens": {"type": "number", "label": "最大 Token", "default": 2000}
                }
            },
            {
                "type": "multi_publish",
                "label": "多平台发布",
                "icon": "Grid",
                "color": "#E91E63",
                "description": "转换并发布内容到多个平台",
                "params_schema": {
                    "source_node": {"type": "string", "label": "上游节点 ID"},
                    "platforms": {"type": "array", "label": "目标平台", "required": True}
                }
            },
        ]
