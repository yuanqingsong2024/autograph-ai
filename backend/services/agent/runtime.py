"""
AgentRuntime - Agent 请求编排生命周期

组织一次 Agent 请求的完整生命周期：
1. 输入校验
2. 意图路由
3. 策略校验
4. 工具执行
5. 回复组装
6. 消息落库
"""
from __future__ import annotations

import json
import logging
import re
import time
import uuid
from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional

from .intent_router import IntentRouter, IntentResult, Intent
from .tool_registry import ToolRegistry, get_tool_registry, AgentToolContext, ToolResult
from .session_service import SessionService, ChatMessageData

logger = logging.getLogger(__name__)


@dataclass
class AgentRequest:
    """Agent 请求"""
    user_id: int
    organization_id: Optional[int] = None
    session_id: Optional[str] = None
    content: str = ""
    route_path: Optional[str] = None
    route_name: Optional[str] = None
    route_query: Optional[Dict[str, str]] = None
    property_url: Optional[str] = None
    timezone: str = "Asia/Shanghai"
    client_message_id: Optional[str] = None


@dataclass
class AgentResponse:
    """Agent 响应"""
    success: bool
    session_id: str
    user_message: Dict[str, Any]
    assistant_message: Dict[str, Any]
    route: Dict[str, Any]
    quota: Optional[Dict[str, Any]] = None
    error_code: Optional[str] = None
    error_message: Optional[str] = None


class AgentRuntime:
    """Agent 运行时"""

    def __init__(self):
        self.intent_router = IntentRouter()
        self.session_service = SessionService()
        self._tool_registry: Optional[ToolRegistry] = None

    @property
    def tool_registry(self) -> ToolRegistry:
        """获取工具注册表（延迟初始化）"""
        if self._tool_registry is None:
            self._tool_registry = get_tool_registry()
        return self._tool_registry

    async def run(self, request: AgentRequest) -> AgentResponse:
        """
        执行 Agent 请求

        Args:
            request: Agent 请求

        Returns:
            Agent 响应
        """
        start_time = time.time()
        request_id = str(uuid.uuid4())

        try:
            # 1. 输入校验
            if not request.content.strip():
                return self._error_response(
                    session_id=request.session_id or "",
                    error_code="AGENT_INPUT_TOO_SHORT",
                    error_message="消息不能为空"
                )

            if len(request.content) > 2000:
                return self._error_response(
                    session_id=request.session_id or "",
                    error_code="AGENT_INPUT_TOO_LONG",
                    error_message="消息过长，请控制在 2000 字符以内"
                )

            # 2. 确保会话存在
            if request.session_id:
                session = await self.session_service.get_session(
                    request.session_id,
                    request.user_id
                )
                if not session:
                    return self._error_response(
                        session_id=request.session_id,
                        error_code="AGENT_SESSION_NOT_FOUND",
                        error_message="会话不存在或已过期"
                    )
            else:
                # 创建新会话
                session = await self.session_service.create_session(
                    user_id=request.user_id,
                    organization_id=request.organization_id,
                    title=request.content[:50] + "..." if len(request.content) > 50 else request.content,
                    route_context={"path": request.route_path} if request.route_path else {}
                )
                request.session_id = session.id

            # 3. 保存用户消息
            user_message = await self.session_service.create_message(
                session_id=request.session_id,
                user_id=request.user_id,
                role="user",
                content=request.content,
                message_type="text",
                status="completed"
            )

            # 4. 意图路由
            route_context = {"path": request.route_path} if request.route_path else {}
            intent_result = await self.intent_router.route(
                request.content,
                route_context
            )

            # 5. 执行工具或生成回复
            assistant_content = ""
            tool_calls = []
            attachments = []
            suggestions = []
            citations = []
            model = None
            provider = None
            prompt_tokens = None
            completion_tokens = None

            if intent_result.intent == Intent.UNSUPPORTED:
                # 未支持意图
                if intent_result.requires_confirmation:
                    assistant_content = f"您请求的操作「{request.content}」需要二次确认才能执行。请明确您的意图，或使用其他功能。"
                    suggestions = [
                        {"id": "help", "label": "查看可用功能", "action": "send_message", "payload": {"content": "你能做什么？"}},
                        {"id": "cancel", "label": "取消操作", "action": "send_message", "payload": {"content": "算了，我换个问题"}},
                    ]
                else:
                    assistant_content = "抱歉，我无法理解您的请求。您可以尝试以下方式：\n\n" + \
                                      "• 告诉我您想做什么，如「帮我写一篇关于 XX 的文章」\n" + \
                                      "• 询问 SEO 数据，如「本周流量多少」\n" + \
                                      "• 导航到功能页面，如「打开 SEO 分析」\n\n" + \
                                      "或者直接告诉我您想使用的功能名称！"
                    suggestions = [
                        {"id": "help", "label": "查看所有功能", "action": "send_message", "payload": {"content": "你能做什么？"}},
                        {"id": "nav_seo", "label": "SEO 分析", "action": "navigate", "payload": {"path": "/seo"}},
                        {"id": "nav_geo", "label": "GEO 增长", "action": "navigate", "payload": {"path": "/geo"}},
                    ]
            elif intent_result.requires_confirmation and intent_result.intent.value.startswith(("content.save_draft", "citation.start_tracking", "brand.create", "schema.generate_and_save", "content.publish")):
                # P1 写意图：生成确认卡（不直接执行）
                from .confirmation_service import get_confirmation_service
                from .feature_flags import FeatureFlag
                from .error_codes import AgentErrorCode, get_http_status, get_default_message

                # 工具映射
                tool_id_map = {
                    "content.save_draft": "content.save_draft@v1",
                    "citation.start_tracking": "citation.start_tracking@v1",
                    "brand.create": "brand.create@v1",
                    "schema.generate_and_save": "schema.generate_and_save@v1",
                    "content.publish": "content.publish@v1",
                }
                tool_id = tool_id_map.get(intent_result.intent.value)

                # 特殊处理：content.publish 默认 fail-closed
                if tool_id == "content.publish@v1" and not FeatureFlag.publish_enabled():
                    from .tools.write.publish_disabled import handle_publish_disabled
                    ctx = AgentToolContext(
                        user_id=request.user_id,
                        organization_id=request.organization_id,
                        session_id=request.session_id,
                        request_id=str(uuid.uuid4()),
                        timezone=request.timezone,
                    )
                    publish_result = await handle_publish_disabled(None, ctx, {})
                    assistant_content = (
                        "**一键发布**\n\n"
                        f"**风险等级**: 🔴 极高\n\n"
                        f"⚠️ {publish_result.error}\n\n"
                        f"**建议**:\n"
                        f"• 内容暂存为草稿，再去内容库手动发布\n"
                        f"• 或者请管理员开启 `agent.content.publish.enabled` flag\n\n"
                        f"flag 开启前需完成：角色权限校验、平台授权、发布摘要确认、3 秒倒计时、部分成功重试方案"
                    )
                    suggestions = [
                        {"id": "save_draft", "label": "保存为草稿", "action": "send_message", "payload": {"content": "保存为草稿"}},
                        {"id": "nav_content", "label": "去内容库", "action": "navigate", "payload": {"path": "/content"}},
                    ]
                else:
                    # 检查 feature flag
                    flag_check_map = {
                        "content.save_draft@v1": FeatureFlag.save_draft_enabled(),
                        "citation.start_tracking@v1": FeatureFlag.citation_tracking_enabled(),
                        "brand.create@v1": FeatureFlag.brand_create_enabled(),
                        "schema.generate_and_save@v1": FeatureFlag.schema_generate_enabled(),
                        "content.publish@v1": FeatureFlag.publish_enabled(),
                    }
                    is_enabled = flag_check_map.get(tool_id, True)

                    if not is_enabled:
                        assistant_content = (
                            f"该功能（{intent_result.intent.value}）当前未开启。\n\n"
                            f"**提示**：请先在环境变量中开启 `AGENT_ACTIONS_ENABLED=true` 和对应的工具 flag"
                        )
                        suggestions = []
                    else:
                        tool_input = self._extract_tool_input(intent_result, tool_id, request)

                        risk_map = {
                            "content.save_draft@v1": "medium",
                            "citation.start_tracking@v1": "high",
                            "brand.create@v1": "high",
                            "schema.generate_and_save@v1": "high",
                            "content.publish@v1": "critical",
                        }
                        risk_level = risk_map.get(tool_id, "medium")

                        confirmation_service = get_confirmation_service()
                        confirmation = confirmation_service.create_confirmation(
                            user_id=request.user_id,
                            session_id=request.session_id,
                            tool_id=tool_id,
                            tool_input=tool_input,
                            risk_level=risk_level,
                            message_id=None,
                            tool_version="v1",
                            display_summary=self._summarize_params(tool_id, tool_input),
                            ttl_seconds=FeatureFlag.confirmation_ttl_seconds(),
                        )

                        tool_name_map = {
                            "content.save_draft@v1": "保存内容草稿",
                            "citation.start_tracking@v1": "创建引用追踪",
                            "brand.create@v1": "创建品牌档案",
                            "schema.generate_and_save@v1": "生成并保存 Schema",
                            "content.publish@v1": "一键发布",
                        }
                        tool_name = tool_name_map.get(tool_id, tool_id)
                        params_summary = self._summarize_params(tool_id, tool_input)

                        assistant_content = f"**{tool_name}**\n\n"
                        assistant_content += f"**风险等级**: {'🟡 中' if risk_level == 'medium' else '🟠 高' if risk_level == 'high' else '🔴 极高'}\n\n"
                        assistant_content += f"**参数摘要**:\n{params_summary}\n\n"
                        assistant_content += "⚠️ 该操作将产生实际副作用，请确认后再执行。\n"
                        assistant_content += "\n确认有效期: 5 分钟（自生成起）"

                        suggestions = [
                            {
                                "id": f"confirm_{confirmation.id}",
                                "type": "confirmation_card",
                                "label": f"确认执行：{tool_name}",
                                "action": "confirm",
                                "tool_id": tool_id,
                                "confirmation_id": confirmation.id,
                                "risk_level": risk_level,
                                "input_hash": confirmation.input_hash,
                                "expires_at": confirmation.expires_at.isoformat(),
                            },
                            {
                                "id": f"cancel_{confirmation.id}",
                                "type": "confirmation_cancel",
                                "label": "取消",
                                "action": "cancel",
                                "confirmation_id": confirmation.id,
                            },
                        ]
                        tool_calls.append({
                            "id": tool_id,
                            "name": tool_name,
                            "input": tool_input,
                            "status": "pending_confirmation",
                            "confirmation_id": confirmation.id,
                        })
            elif intent_result.tool_ids:
                # 执行工具
                context = AgentToolContext(
                    user_id=request.user_id,
                    organization_id=request.organization_id,
                    session_id=request.session_id,
                    route_path=request.route_path,
                    request_id=request_id,
                    timezone=request.timezone
                )

                tool_results = []
                for tool_id in intent_result.tool_ids:
                    tool = self.tool_registry.get_tool(tool_id)
                    handler = self.tool_registry.get_handler(tool_id)

                    if not tool or not handler:
                        logger.warning(f"工具不存在: {tool_id}")
                        continue

                    try:
                        # 提取工具输入参数
                        tool_input = self._extract_tool_input(intent_result, tool_id, request)

                        # 执行工具
                        result: ToolResult = await handler(tool, context, tool_input)
                        tool_results.append((tool_id, result))

                        # 记录工具调用
                        tool_calls.append({
                            "id": tool_id,
                            "name": tool.name,
                            "input": tool_input,
                            "success": result.success,
                            "execution_time_ms": result.execution_time_ms
                        })

                        # 如果工具返回了数据，处理它
                        if result.success and result.data:
                            # 导航类型结果
                            if result.data.get("type") == "navigation":
                                suggestions.append({
                                    "id": f"nav_{tool_id}",
                                    "label": result.data.get("name", "打开"),
                                    "action": "navigate",
                                    "payload": {"path": result.data.get("path")}
                                })

                            # 导航建议类型结果
                            if result.data.get("type") == "navigation_suggestions":
                                for s in result.data.get("suggestions", []):
                                    suggestions.append({
                                        "id": s.get("id", f"nav_{s.get('path')}"),
                                        "label": s.get("label", ""),
                                        "action": "navigate",
                                        "payload": {"path": s.get("path")}
                                    })

                    except Exception as e:
                        logger.error(f"工具执行失败 {tool_id}: {e}")

                # 汇总工具结果
                assistant_content = self._compose_tool_results(tool_results)

            else:
                # 无工具调用，使用 LLM 生成回复
                try:
                    from backend.services.ai_model_manager import AIModelManager

                    model_manager = AIModelManager()
                    await model_manager.initialize()

                    if model_manager.adapters:
                        # 获取历史消息用于上下文
                        history = await self.session_service.list_messages(
                            request.session_id,
                            request.user_id,
                            limit=10
                        )

                        messages = [
                            {"role": "user", "content": request.content}
                        ]

                        response = await model_manager.chat(
                            messages=messages,
                            user_id=request.user_id,
                            temperature=0.7,
                        )

                        if isinstance(response, dict):
                            assistant_content = response.get("content", "")
                            model = response.get("model")
                            provider = response.get("provider")
                            prompt_tokens = response.get("prompt_tokens")
                            completion_tokens = response.get("completion_tokens")
                        else:
                            assistant_content = str(response)

                        # 添加建议
                        suggestions = [
                            {"id": "help", "label": "了解更多功能", "action": "send_message", "payload": {"content": "你还能做什么？"}},
                        ]
                    else:
                        assistant_content = "AI 模型暂未配置，无法生成回复。请前往「设置 > AI 模型」配置后再试。\n\n" + \
                                          "您可以先尝试以下功能：\n" + \
                                          "• 产品导航：「打开 SEO 分析」\n" + \
                                          "• 数据查询：「本周流量多少」"
                        suggestions = [
                            {"id": "nav_models", "label": "前往 AI 模型设置", "action": "navigate", "payload": {"path": "/settings/models"}},
                        ]

                except Exception as e:
                    logger.error(f"LLM 回复生成失败: {e}")
                    assistant_content = "抱歉，AI 服务暂时不可用。请稍后再试，或联系管理员检查 AI 模型配置。"
                    suggestions = [
                        {"id": "retry", "label": "重试", "action": "send_message", "payload": {"content": request.content}},
                    ]

            # 6. 保存助手消息
            assistant_message = await self.session_service.create_message(
                session_id=request.session_id,
                user_id=request.user_id,
                role="assistant",
                content=assistant_content,
                message_type="text",
                intent=intent_result.intent.value,
                model=model,
                provider=provider,
                tool_calls=tool_calls,
                attachments=attachments,
                suggestions=suggestions,
                citations=citations,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                status="completed"
            )

            # 7. 返回响应
            return AgentResponse(
                success=True,
                session_id=request.session_id,
                user_message=user_message.to_dict(),
                assistant_message=assistant_message.to_dict(),
                route={
                    "intent": intent_result.intent.value,
                    "confidence": intent_result.confidence,
                    "requiresClarification": intent_result.requires_clarification,
                }
            )

        except Exception as e:
            logger.error(f"Agent 运行时错误: {e}")
            return self._error_response(
                session_id=request.session_id or "",
                error_code="AGENT_UNAVAILABLE",
                error_message=f"处理请求时发生错误: {str(e)}"
            )

    def _extract_tool_input(
        self,
        intent_result: IntentResult,
        tool_id: str,
        request: AgentRequest
    ) -> Dict[str, Any]:
        """从意图结果中提取工具输入参数"""
        input_data = {}

        # 提取 entities 中的相关参数
        entities = intent_result.entities

        if "property_url" in entities:
            input_data["property_url"] = entities["property_url"]
        elif request.property_url:
            input_data["property_url"] = request.property_url

        if "time_range" in entities:
            input_data["time_range"] = entities["time_range"]

        if "content_topic" in entities:
            input_data["topic"] = entities["content_topic"]

        if "platform" in entities:
            input_data["platform"] = entities["platform"]

        if "keyword" in entities:
            input_data["keyword"] = entities["keyword"]

        # 导航工具需要目标参数
        if "navigate" in tool_id and "target" not in input_data:
            input_data["target"] = request.content

        # 写工具：从原始消息推断参数
        if tool_id == "content.save_draft@v1":
            if "title" not in input_data:
                # 用消息前 50 字符作为标题
                input_data["title"] = request.content[:50] + ("..." if len(request.content) > 50 else "")
            if "content" not in input_data:
                # 草稿需要内容，这里用占位符（实际应来自 preview）
                input_data["content"] = f"[Agent 占位] 用户请求: {request.content}"

        if tool_id == "citation.start_tracking@v1":
            if "target_name" not in input_data:
                # 从消息中提取品牌/URL
                # 简单启发式：如果包含"X 的引用"，则 X 是目标
                m = re.search(r"为(.+?)(创建|发起|添加|开始)?(引用)?(追踪|跟踪|监控)?", request.content)
                if m:
                    input_data["target_name"] = m.group(1).strip()
                else:
                    input_data["target_name"] = request.content[:50]
            if "platforms" not in input_data:
                input_data["platforms"] = ["chatgpt", "perplexity"]

        return input_data

    def _summarize_params(self, tool_id: str, tool_input: Dict[str, Any]) -> str:
        """生成工具参数的友好摘要"""
        if tool_id == "content.save_draft@v1":
            title = tool_input.get("title", "未指定")
            platform = tool_input.get("platform", "wechat")
            return f"标题: {title}\n平台: {platform}\n内容类型: {tool_input.get('content_type', 'article')}"
        elif tool_id == "citation.start_tracking@v1":
            target = tool_input.get("target_name", tool_input.get("target_url", "未指定"))
            platforms = ", ".join(tool_input.get("platforms", []))
            keywords = ", ".join(tool_input.get("keywords", []))
            summary = f"目标: {target}\n平台: {platforms or '默认'}"
            if keywords:
                summary += f"\n关键词: {keywords}"
            return summary
        elif tool_id == "content.publish@v1":
            return f"内容: {tool_input.get('content_id', '未指定')}\n平台: {', '.join(tool_input.get('platforms', []))}"
        else:
            # 默认：键值对
            return "\n".join(f"{k}: {v}" for k, v in tool_input.items())

    def _compose_tool_results(self, tool_results: List[tuple]) -> str:
        """组合工具结果为回复文本"""
        if not tool_results:
            return "抱歉，暂时无法处理您的请求。"

        parts = []

        for tool_id, result in tool_results:
            if result.success and result.data:
                data = result.data

                # 根据数据类型生成回复
                if "message" in data:
                    parts.append(data["message"])

                # 添加数据摘要
                if data.get("type") == "seo_performance" and data.get("summary"):
                    summary = data["summary"]
                    parts.append(
                        f"\n📊 性能摘要：\n"
                        f"• 点击: {summary.get('clicks', 0):,}\n"
                        f"• 曝光: {summary.get('impressions', 0):,}\n"
                        f"• 平均排名: {summary.get('position', 0):.1f}\n"
                        f"• 点击率: {summary.get('ctr', 0):.2%}"
                    )

                elif data.get("type") == "geo_audit" and data.get("overall_score"):
                    parts.append(f"\n🏆 GEO 评分: {data['overall_score']}/100")

                elif data.get("type") == "content_preview" and data.get("content"):
                    parts.append(f"\n\n{data['content']}")
                    if data.get("disclaimer"):
                        parts.append(f"\n\n_{data['disclaimer']}_")

                elif data.get("type") == "capabilities":
                    pass  # message 已在上方追加（QA-1016 R1 BUG-017）

                # 导航结果
                elif data.get("type") == "navigation":
                    # QA-1016 R1 BUG-017: message 已在上方统一追加，这里只补默认文案
                    if "message" not in data:
                        parts.append("好的，正在打开...")

                elif data.get("type") == "navigation_suggestions":
                    if "message" not in data:
                        parts.append("以下是可用的功能：")

            elif result.error:
                parts.append(f"⚠️ {result.error}")

        return "\n".join(parts) if parts else "已处理您的请求。"

    def _error_response(
        self,
        session_id: str,
        error_code: str,
        error_message: str
    ) -> AgentResponse:
        """生成错误响应"""
        return AgentResponse(
            success=False,
            session_id=session_id,
            user_message={},
            assistant_message={},
            route={},
            error_code=error_code,
            error_message=error_message
        )
