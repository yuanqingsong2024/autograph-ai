#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
多智能体协作内容生成系统

实现基于CrewAI思想的多智能体协作框架，包括：
- 研究员智能体：负责信息收集和分析
- 写作者智能体：负责内容创作
- 编辑者智能体：负责内容优化和质量控制
- 任务协调器：管理智能体间的协作流程
"""

import asyncio
import json
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime

from ..ai_models.ai_models import AIModelManager, GenerationRequest, GenerationResponse
from ..data_collection.data_collector import DataCollector

class AgentRole(Enum):
    """智能体角色"""
    RESEARCHER = "researcher"  # 研究员
    WRITER = "writer"         # 写作者
    EDITOR = "editor"         # 编辑者
    REVIEWER = "reviewer"     # 审核者
    SEO_SPECIALIST = "seo_specialist"  # SEO专家

class TaskStatus(Enum):
    """任务状态"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class TaskPriority(Enum):
    """任务优先级"""
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    URGENT = 4

@dataclass
class Task:
    """任务定义"""
    id: str
    title: str
    description: str
    agent_role: AgentRole
    priority: TaskPriority = TaskPriority.MEDIUM
    status: TaskStatus = TaskStatus.PENDING
    input_data: Dict[str, Any] = field(default_factory=dict)
    output_data: Dict[str, Any] = field(default_factory=dict)
    dependencies: List[str] = field(default_factory=list)  # 依赖的任务ID
    created_at: datetime = field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    retry_count: int = 0
    max_retries: int = 3

@dataclass
class AgentConfig:
    """智能体配置"""
    role: AgentRole
    name: str
    description: str
    system_prompt: str
    capabilities: List[str]
    preferred_model: Optional[str] = None
    max_concurrent_tasks: int = 3
    timeout: int = 300  # 5分钟
    temperature: float = 0.7
    max_tokens: int = 2000

class BaseAgent(ABC):
    """智能体基类"""
    
    def __init__(self, config: AgentConfig, model_manager: AIModelManager):
        self.config = config
        self.model_manager = model_manager
        self.role = config.role
        self.name = config.name
        self.active_tasks: Dict[str, Task] = {}
        self.completed_tasks: List[Task] = []
        self.stats = {
            "tasks_completed": 0,
            "tasks_failed": 0,
            "total_processing_time": 0.0,
            "average_processing_time": 0.0
        }
    
    @abstractmethod
    async def execute_task(self, task: Task) -> Dict[str, Any]:
        """执行任务"""
        pass
    
    async def process_task(self, task: Task) -> Task:
        """处理任务（包含错误处理和重试逻辑）"""
        if len(self.active_tasks) >= self.config.max_concurrent_tasks:
            raise Exception(f"智能体 {self.name} 已达到最大并发任务数")
        
        task.status = TaskStatus.IN_PROGRESS
        task.started_at = datetime.now()
        self.active_tasks[task.id] = task
        
        start_time = time.time()
        
        try:
            print(f"[{self.name}] 开始执行任务: {task.title}")
            
            # 执行任务
            result = await asyncio.wait_for(
                self.execute_task(task),
                timeout=self.config.timeout
            )
            
            # 更新任务状态
            task.output_data = result
            task.status = TaskStatus.COMPLETED
            task.completed_at = datetime.now()
            
            # 更新统计信息
            processing_time = time.time() - start_time
            self.stats["tasks_completed"] += 1
            self.stats["total_processing_time"] += processing_time
            self.stats["average_processing_time"] = (
                self.stats["total_processing_time"] / self.stats["tasks_completed"]
            )
            
            print(f"[{self.name}] 任务完成: {task.title} ({processing_time:.2f}秒)")
            
        except asyncio.TimeoutError:
            task.status = TaskStatus.FAILED
            task.error_message = "任务执行超时"
            self.stats["tasks_failed"] += 1
            print(f"[{self.name}] 任务超时: {task.title}")
            
        except Exception as e:
            task.status = TaskStatus.FAILED
            task.error_message = str(e)
            self.stats["tasks_failed"] += 1
            print(f"[{self.name}] 任务失败: {task.title} - {e}")
        
        finally:
            # 移除活跃任务
            if task.id in self.active_tasks:
                del self.active_tasks[task.id]
            
            # 添加到完成列表
            self.completed_tasks.append(task)
        
        return task
    
    async def generate_content(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """使用AI模型生成内容"""
        request = GenerationRequest(
            prompt=prompt,
            system_prompt=system_prompt or self.config.system_prompt,
            max_tokens=self.config.max_tokens,
            temperature=self.config.temperature
        )
        
        response = await self.model_manager.generate_with_fallback(
            request, 
            preferred_model=self.config.preferred_model
        )
        
        return response.content
    
    def get_stats(self) -> Dict[str, Any]:
        """获取智能体统计信息"""
        return {
            "name": self.name,
            "role": self.role.value,
            "active_tasks": len(self.active_tasks),
            "completed_tasks": len(self.completed_tasks),
            **self.stats
        }

class ResearcherAgent(BaseAgent):
    """研究员智能体"""
    
    def __init__(self, model_manager: AIModelManager, data_collector: Optional[DataCollector] = None):
        config = AgentConfig(
            role=AgentRole.RESEARCHER,
            name="研究员",
            description="负责信息收集、数据分析和趋势研究",
            system_prompt="""你是一个专业的研究员，擅长：
1. 信息收集和整理
2. 数据分析和趋势识别
3. 竞品分析和市场调研
4. 用户需求分析
5. 内容主题研究

请始终保持客观、准确、深入的研究态度。""",
            capabilities=["信息收集", "数据分析", "趋势研究", "竞品分析"],
            max_tokens=3000
        )
        super().__init__(config, model_manager)
        self.data_collector = data_collector
    
    async def execute_task(self, task: Task) -> Dict[str, Any]:
        """执行研究任务"""
        task_type = task.input_data.get("type", "general_research")
        
        if task_type == "topic_research":
            return await self._research_topic(task)
        elif task_type == "trend_analysis":
            return await self._analyze_trends(task)
        elif task_type == "competitor_analysis":
            return await self._analyze_competitors(task)
        elif task_type == "keyword_research":
            return await self._research_keywords(task)
        else:
            return await self._general_research(task)
    
    async def _research_topic(self, task: Task) -> Dict[str, Any]:
        """主题研究"""
        topic = task.input_data.get("topic", "")
        target_audience = task.input_data.get("target_audience", "通用用户")
        
        # 收集相关数据
        collected_data = []
        if self.data_collector:
            try:
                data = await asyncio.to_thread(
                    self.data_collector.collect_data,
                    keywords=[topic],
                    platforms=["weibo", "zhihu"],
                    limit=20
                )
                collected_data = data
            except Exception as e:
                print(f"数据收集失败: {e}")
        
        # 生成研究报告
        prompt = f"""
请对主题「{topic}」进行深入研究，目标受众是{target_audience}。

请从以下角度进行分析：
1. 主题背景和重要性
2. 当前趋势和发展方向
3. 目标受众的关注点和需求
4. 相关热点话题和关键词
5. 内容创作建议和角度

{f'参考数据：{json.dumps(collected_data[:5], ensure_ascii=False, indent=2)}' if collected_data else ''}

请提供结构化的研究报告。
"""
        
        research_report = await self.generate_content(prompt)
        
        return {
            "topic": topic,
            "target_audience": target_audience,
            "research_report": research_report,
            "collected_data": collected_data,
            "keywords": self._extract_keywords(research_report),
            "content_angles": self._extract_content_angles(research_report)
        }
    
    async def _analyze_trends(self, task: Task) -> Dict[str, Any]:
        """趋势分析"""
        industry = task.input_data.get("industry", "科技")
        time_period = task.input_data.get("time_period", "近期")
        
        prompt = f"""
请分析{industry}行业在{time_period}的发展趋势。

分析要点：
1. 主要趋势和变化
2. 影响因素分析
3. 未来发展预测
4. 机会和挑战
5. 对内容创作的启示

请提供专业、深入的趋势分析报告。
"""
        
        trend_analysis = await self.generate_content(prompt)
        
        return {
            "industry": industry,
            "time_period": time_period,
            "trend_analysis": trend_analysis,
            "key_trends": self._extract_key_trends(trend_analysis),
            "opportunities": self._extract_opportunities(trend_analysis)
        }
    
    async def _analyze_competitors(self, task: Task) -> Dict[str, Any]:
        """竞品分析"""
        competitors = task.input_data.get("competitors", [])
        analysis_focus = task.input_data.get("focus", "内容策略")
        
        prompt = f"""
请对以下竞品进行{analysis_focus}分析：
{', '.join(competitors)}

分析维度：
1. 内容定位和策略
2. 目标受众分析
3. 内容形式和风格
4. 发布频率和时机
5. 用户互动和反馈
6. 优势和不足
7. 可借鉴的经验

请提供详细的竞品分析报告。
"""
        
        competitor_analysis = await self.generate_content(prompt)
        
        return {
            "competitors": competitors,
            "analysis_focus": analysis_focus,
            "competitor_analysis": competitor_analysis,
            "best_practices": self._extract_best_practices(competitor_analysis),
            "differentiation_opportunities": self._extract_differentiation_opportunities(competitor_analysis)
        }
    
    async def _research_keywords(self, task: Task) -> Dict[str, Any]:
        """关键词研究"""
        topic = task.input_data.get("topic", "")
        platform = task.input_data.get("platform", "通用")
        
        prompt = f"""
请为主题「{topic}」在{platform}平台进行关键词研究。

研究内容：
1. 核心关键词识别
2. 长尾关键词挖掘
3. 相关热门标签
4. 搜索趋势分析
5. 竞争度评估
6. 关键词使用建议

请提供完整的关键词研究报告。
"""
        
        keyword_research = await self.generate_content(prompt)
        
        return {
            "topic": topic,
            "platform": platform,
            "keyword_research": keyword_research,
            "primary_keywords": self._extract_primary_keywords(keyword_research),
            "long_tail_keywords": self._extract_long_tail_keywords(keyword_research),
            "trending_tags": self._extract_trending_tags(keyword_research)
        }
    
    async def _general_research(self, task: Task) -> Dict[str, Any]:
        """通用研究"""
        research_query = task.input_data.get("query", task.description)
        
        prompt = f"""
请对以下研究问题进行深入分析：
{research_query}

请提供：
1. 问题背景分析
2. 相关信息收集
3. 多角度分析
4. 结论和建议
5. 后续研究方向
"""
        
        research_result = await self.generate_content(prompt)
        
        return {
            "query": research_query,
            "research_result": research_result,
            "key_findings": self._extract_key_findings(research_result),
            "recommendations": self._extract_recommendations(research_result)
        }
    
    def _extract_keywords(self, text: str) -> List[str]:
        """从文本中提取关键词"""
        # 简单的关键词提取逻辑
        import re
        keywords = re.findall(r'[\u4e00-\u9fff]+', text)
        return list(set([kw for kw in keywords if len(kw) >= 2]))[:20]
    
    def _extract_content_angles(self, text: str) -> List[str]:
        """提取内容角度"""
        # 简化实现
        angles = []
        lines = text.split('\n')
        for line in lines:
            if '角度' in line or '方向' in line or '建议' in line:
                angles.append(line.strip())
        return angles[:10]
    
    def _extract_key_trends(self, text: str) -> List[str]:
        """提取关键趋势"""
        trends = []
        lines = text.split('\n')
        for line in lines:
            if '趋势' in line or '发展' in line or '变化' in line:
                trends.append(line.strip())
        return trends[:10]
    
    def _extract_opportunities(self, text: str) -> List[str]:
        """提取机会点"""
        opportunities = []
        lines = text.split('\n')
        for line in lines:
            if '机会' in line or '潜力' in line or '空间' in line:
                opportunities.append(line.strip())
        return opportunities[:10]
    
    def _extract_best_practices(self, text: str) -> List[str]:
        """提取最佳实践"""
        practices = []
        lines = text.split('\n')
        for line in lines:
            if '实践' in line or '经验' in line or '做法' in line:
                practices.append(line.strip())
        return practices[:10]
    
    def _extract_differentiation_opportunities(self, text: str) -> List[str]:
        """提取差异化机会"""
        opportunities = []
        lines = text.split('\n')
        for line in lines:
            if '差异' in line or '独特' in line or '创新' in line:
                opportunities.append(line.strip())
        return opportunities[:10]
    
    def _extract_primary_keywords(self, text: str) -> List[str]:
        """提取主要关键词"""
        keywords = []
        lines = text.split('\n')
        for line in lines:
            if '核心' in line or '主要' in line or '关键词' in line:
                keywords.append(line.strip())
        return keywords[:10]
    
    def _extract_long_tail_keywords(self, text: str) -> List[str]:
        """提取长尾关键词"""
        keywords = []
        lines = text.split('\n')
        for line in lines:
            if '长尾' in line or '具体' in line:
                keywords.append(line.strip())
        return keywords[:15]
    
    def _extract_trending_tags(self, text: str) -> List[str]:
        """提取热门标签"""
        tags = []
        lines = text.split('\n')
        for line in lines:
            if '标签' in line or '热门' in line or '#' in line:
                tags.append(line.strip())
        return tags[:10]
    
    def _extract_key_findings(self, text: str) -> List[str]:
        """提取关键发现"""
        findings = []
        lines = text.split('\n')
        for line in lines:
            if '发现' in line or '结论' in line or '要点' in line:
                findings.append(line.strip())
        return findings[:10]
    
    def _extract_recommendations(self, text: str) -> List[str]:
        """提取建议"""
        recommendations = []
        lines = text.split('\n')
        for line in lines:
            if '建议' in line or '推荐' in line or '应该' in line:
                recommendations.append(line.strip())
        return recommendations[:10]

class WriterAgent(BaseAgent):
    """写作者智能体"""
    
    def __init__(self, model_manager: AIModelManager):
        config = AgentConfig(
            role=AgentRole.WRITER,
            name="写作者",
            description="负责内容创作、文案撰写和创意表达",
            system_prompt="""你是一个专业的内容写作者，擅长：
1. 各种类型的内容创作
2. 不同风格和语调的文案撰写
3. 创意表达和故事叙述
4. 结构化内容组织
5. 针对不同平台的内容适配

请始终保持创意、准确、吸引人的写作风格。""",
            capabilities=["内容创作", "文案撰写", "创意表达", "多平台适配"],
            max_tokens=4000,
            temperature=0.8
        )
        super().__init__(config, model_manager)
    
    async def execute_task(self, task: Task) -> Dict[str, Any]:
        """执行写作任务"""
        task_type = task.input_data.get("type", "general_writing")
        
        if task_type == "article_writing":
            return await self._write_article(task)
        elif task_type == "social_media_post":
            return await self._write_social_media_post(task)
        elif task_type == "product_description":
            return await self._write_product_description(task)
        elif task_type == "email_content":
            return await self._write_email_content(task)
        elif task_type == "creative_content":
            return await self._write_creative_content(task)
        else:
            return await self._general_writing(task)
    
    async def _write_article(self, task: Task) -> Dict[str, Any]:
        """撰写文章"""
        topic = task.input_data.get("topic", "")
        style = task.input_data.get("style", "专业")
        target_audience = task.input_data.get("target_audience", "通用读者")
        word_count = task.input_data.get("word_count", 1000)
        research_data = task.input_data.get("research_data", {})
        
        # 构建写作提示
        prompt = f"""
请撰写一篇关于「{topic}」的{style}风格文章，目标读者是{target_audience}，字数约{word_count}字。

文章要求：
1. 标题吸引人且准确
2. 结构清晰，逻辑性强
3. 内容有价值，观点明确
4. 语言流畅，易于理解
5. 适合目标读者群体

{f'参考研究资料：{json.dumps(research_data, ensure_ascii=False, indent=2)}' if research_data else ''}

请提供完整的文章内容，包括标题、正文和结语。
"""
        
        article_content = await self.generate_content(prompt)
        
        return {
            "topic": topic,
            "style": style,
            "target_audience": target_audience,
            "word_count": word_count,
            "article_content": article_content,
            "title": self._extract_title(article_content),
            "summary": self._generate_summary(article_content),
            "key_points": self._extract_key_points(article_content)
        }
    
    async def _write_social_media_post(self, task: Task) -> Dict[str, Any]:
        """撰写社交媒体内容"""
        platform = task.input_data.get("platform", "微博")
        topic = task.input_data.get("topic", "")
        tone = task.input_data.get("tone", "友好")
        include_hashtags = task.input_data.get("include_hashtags", True)
        
        prompt = f"""
请为{platform}平台撰写关于「{topic}」的社交媒体内容，语调要{tone}。

内容要求：
1. 符合{platform}平台特点
2. 吸引用户注意和互动
3. 长度适中，易于阅读
4. 语言生动有趣
{f'5. 包含相关话题标签' if include_hashtags else ''}

请提供完整的社交媒体内容。
"""
        
        social_content = await self.generate_content(prompt)
        
        return {
            "platform": platform,
            "topic": topic,
            "tone": tone,
            "social_content": social_content,
            "hashtags": self._extract_hashtags(social_content) if include_hashtags else [],
            "engagement_elements": self._identify_engagement_elements(social_content)
        }
    
    async def _write_product_description(self, task: Task) -> Dict[str, Any]:
        """撰写产品描述"""
        product_name = task.input_data.get("product_name", "")
        features = task.input_data.get("features", [])
        target_market = task.input_data.get("target_market", "通用市场")
        
        prompt = f"""
请为产品「{product_name}」撰写吸引人的产品描述，目标市场是{target_market}。

产品特点：
{chr(10).join([f'- {feature}' for feature in features])}

描述要求：
1. 突出产品核心价值
2. 强调用户利益
3. 语言有说服力
4. 结构清晰易读
5. 包含行动号召

请提供完整的产品描述。
"""
        
        product_description = await self.generate_content(prompt)
        
        return {
            "product_name": product_name,
            "features": features,
            "target_market": target_market,
            "product_description": product_description,
            "selling_points": self._extract_selling_points(product_description),
            "call_to_action": self._extract_call_to_action(product_description)
        }
    
    async def _write_email_content(self, task: Task) -> Dict[str, Any]:
        """撰写邮件内容"""
        email_type = task.input_data.get("email_type", "营销邮件")
        subject = task.input_data.get("subject", "")
        target_audience = task.input_data.get("target_audience", "客户")
        
        prompt = f"""
请撰写一封{email_type}，主题是「{subject}」，目标受众是{target_audience}。

邮件要求：
1. 主题行吸引人
2. 开头引人入胜
3. 内容有价值
4. 结构清晰
5. 结尾有明确的行动指引

请提供完整的邮件内容。
"""
        
        email_content = await self.generate_content(prompt)
        
        return {
            "email_type": email_type,
            "subject": subject,
            "target_audience": target_audience,
            "email_content": email_content,
            "subject_line": self._extract_subject_line(email_content),
            "key_messages": self._extract_key_messages(email_content)
        }
    
    async def _write_creative_content(self, task: Task) -> Dict[str, Any]:
        """撰写创意内容"""
        content_type = task.input_data.get("content_type", "故事")
        theme = task.input_data.get("theme", "")
        style = task.input_data.get("style", "有趣")
        
        prompt = f"""
请创作一个{style}的{content_type}，主题是「{theme}」。

创作要求：
1. 富有创意和想象力
2. 情节引人入胜
3. 语言生动有趣
4. 符合主题要求
5. 具有感染力

请提供完整的创意内容。
"""
        
        creative_content = await self.generate_content(prompt)
        
        return {
            "content_type": content_type,
            "theme": theme,
            "style": style,
            "creative_content": creative_content,
            "creative_elements": self._identify_creative_elements(creative_content),
            "emotional_appeal": self._analyze_emotional_appeal(creative_content)
        }
    
    async def _general_writing(self, task: Task) -> Dict[str, Any]:
        """通用写作"""
        writing_request = task.input_data.get("request", task.description)
        
        prompt = f"""
请根据以下要求进行写作：
{writing_request}

请提供高质量的内容，确保：
1. 内容准确有价值
2. 结构清晰合理
3. 语言流畅自然
4. 符合要求规范
"""
        
        writing_result = await self.generate_content(prompt)
        
        return {
            "request": writing_request,
            "writing_result": writing_result,
            "content_analysis": self._analyze_content(writing_result)
        }
    
    def _extract_title(self, content: str) -> str:
        """提取标题"""
        lines = content.split('\n')
        for line in lines:
            if line.strip() and not line.startswith(' '):
                return line.strip()
        return "未找到标题"
    
    def _generate_summary(self, content: str) -> str:
        """生成摘要"""
        # 简化实现：取前200字符
        return content[:200] + "..." if len(content) > 200 else content
    
    def _extract_key_points(self, content: str) -> List[str]:
        """提取要点"""
        points = []
        lines = content.split('\n')
        for line in lines:
            if line.strip().startswith(('1.', '2.', '3.', '•', '-')):
                points.append(line.strip())
        return points[:10]
    
    def _extract_hashtags(self, content: str) -> List[str]:
        """提取话题标签"""
        import re
        hashtags = re.findall(r'#[\w\u4e00-\u9fff]+', content)
        return hashtags
    
    def _identify_engagement_elements(self, content: str) -> List[str]:
        """识别互动元素"""
        elements = []
        if '?' in content or '？' in content:
            elements.append('问题互动')
        if '@' in content:
            elements.append('用户提及')
        if any(word in content for word in ['点赞', '转发', '评论', '分享']):
            elements.append('行动号召')
        return elements
    
    def _extract_selling_points(self, content: str) -> List[str]:
        """提取卖点"""
        points = []
        lines = content.split('\n')
        for line in lines:
            if any(word in line for word in ['优势', '特点', '好处', '价值']):
                points.append(line.strip())
        return points[:5]
    
    def _extract_call_to_action(self, content: str) -> str:
        """提取行动号召"""
        lines = content.split('\n')
        for line in lines:
            if any(word in line for word in ['立即', '马上', '现在', '购买', '联系']):
                return line.strip()
        return "未找到明确的行动号召"
    
    def _extract_subject_line(self, content: str) -> str:
        """提取邮件主题行"""
        lines = content.split('\n')
        for line in lines:
            if '主题' in line or 'Subject' in line:
                return line.split(':', 1)[-1].strip()
        return lines[0].strip() if lines else "未找到主题行"
    
    def _extract_key_messages(self, content: str) -> List[str]:
        """提取关键信息"""
        messages = []
        lines = content.split('\n')
        for line in lines:
            if len(line.strip()) > 20 and not line.startswith(' '):
                messages.append(line.strip())
        return messages[:5]
    
    def _identify_creative_elements(self, content: str) -> List[str]:
        """识别创意元素"""
        elements = []
        if any(word in content for word in ['比喻', '拟人', '夸张']):
            elements.append('修辞手法')
        if any(word in content for word in ['情节', '转折', '悬念']):
            elements.append('叙事技巧')
        if any(word in content for word in ['对话', '独白']):
            elements.append('表达方式')
        return elements
    
    def _analyze_emotional_appeal(self, content: str) -> str:
        """分析情感诉求"""
        if any(word in content for word in ['感动', '温暖', '爱']):
            return '温情感人'
        elif any(word in content for word in ['激动', '兴奋', '热血']):
            return '激励振奋'
        elif any(word in content for word in ['幽默', '搞笑', '有趣']):
            return '轻松幽默'
        else:
            return '理性平和'
    
    def _analyze_content(self, content: str) -> Dict[str, Any]:
        """分析内容"""
        return {
            "word_count": len(content),
            "paragraph_count": len([p for p in content.split('\n\n') if p.strip()]),
            "readability": "良好" if len(content) > 100 else "较短",
            "structure": "结构化" if any(marker in content for marker in ['1.', '2.', '•', '-']) else "自由格式"
        }

class EditorAgent(BaseAgent):
    """编辑者智能体"""
    
    def __init__(self, model_manager: AIModelManager):
        config = AgentConfig(
            role=AgentRole.EDITOR,
            name="编辑者",
            description="负责内容编辑、质量控制和优化改进",
            system_prompt="""你是一个专业的内容编辑，擅长：
1. 内容质量评估和改进
2. 语言文字润色和优化
3. 结构逻辑梳理
4. 风格统一和规范
5. 错误检查和修正

请始终保持严谨、细致、专业的编辑态度。""",
            capabilities=["内容编辑", "质量控制", "语言润色", "结构优化"],
            max_tokens=3000,
            temperature=0.5
        )
        super().__init__(config, model_manager)
    
    async def execute_task(self, task: Task) -> Dict[str, Any]:
        """执行编辑任务"""
        task_type = task.input_data.get("type", "content_editing")
        
        if task_type == "content_editing":
            return await self._edit_content(task)
        elif task_type == "quality_review":
            return await self._review_quality(task)
        elif task_type == "style_optimization":
            return await self._optimize_style(task)
        elif task_type == "fact_checking":
            return await self._check_facts(task)
        else:
            return await self._general_editing(task)
    
    async def _edit_content(self, task: Task) -> Dict[str, Any]:
        """编辑内容"""
        original_content = task.input_data.get("content", "")
        editing_focus = task.input_data.get("focus", "全面编辑")
        target_audience = task.input_data.get("target_audience", "通用读者")
        
        prompt = f"""
请对以下内容进行{editing_focus}，目标读者是{target_audience}：

原始内容：
{original_content}

编辑要求：
1. 改进语言表达和流畅度
2. 优化结构和逻辑
3. 确保内容准确性
4. 提升可读性
5. 保持原意不变

请提供编辑后的内容，并说明主要修改点。
"""
        
        editing_result = await self.generate_content(prompt)
        
        return {
            "original_content": original_content,
            "editing_focus": editing_focus,
            "target_audience": target_audience,
            "edited_content": editing_result,
            "improvements": self._identify_improvements(editing_result),
            "editing_summary": self._generate_editing_summary(original_content, editing_result)
        }
    
    async def _review_quality(self, task: Task) -> Dict[str, Any]:
        """质量审核"""
        content = task.input_data.get("content", "")
        quality_criteria = task.input_data.get("criteria", ["准确性", "可读性", "完整性"])
        
        prompt = f"""
请对以下内容进行质量审核，评估标准包括：{', '.join(quality_criteria)}

内容：
{content}

请提供：
1. 各项标准的评分（1-10分）
2. 具体问题和建议
3. 总体质量评估
4. 改进建议
"""
        
        quality_review = await self.generate_content(prompt)
        
        return {
            "content": content,
            "quality_criteria": quality_criteria,
            "quality_review": quality_review,
            "quality_scores": self._extract_quality_scores(quality_review),
            "issues_found": self._extract_issues(quality_review),
            "improvement_suggestions": self._extract_improvement_suggestions(quality_review)
        }
    
    async def _optimize_style(self, task: Task) -> Dict[str, Any]:
        """风格优化"""
        content = task.input_data.get("content", "")
        target_style = task.input_data.get("target_style", "专业")
        platform = task.input_data.get("platform", "通用")
        
        prompt = f"""
请将以下内容优化为{target_style}风格，适合{platform}平台：

原始内容：
{content}

优化要求：
1. 调整语言风格和语调
2. 适配平台特点
3. 保持内容核心不变
4. 提升表达效果

请提供优化后的内容。
"""
        
        style_optimization = await self.generate_content(prompt)
        
        return {
            "original_content": content,
            "target_style": target_style,
            "platform": platform,
            "optimized_content": style_optimization,
            "style_changes": self._identify_style_changes(content, style_optimization)
        }
    
    async def _check_facts(self, task: Task) -> Dict[str, Any]:
        """事实核查"""
        content = task.input_data.get("content", "")
        
        prompt = f"""
请对以下内容进行事实核查：

{content}

请检查：
1. 事实陈述的准确性
2. 数据和统计信息
3. 引用和来源
4. 逻辑一致性
5. 可能的错误或疏漏

请提供详细的核查报告。
"""
        
        fact_check = await self.generate_content(prompt)
        
        return {
            "content": content,
            "fact_check_report": fact_check,
            "verified_facts": self._extract_verified_facts(fact_check),
            "questionable_claims": self._extract_questionable_claims(fact_check),
            "accuracy_rating": self._assess_accuracy(fact_check)
        }
    
    async def _general_editing(self, task: Task) -> Dict[str, Any]:
        """通用编辑"""
        content = task.input_data.get("content", "")
        editing_request = task.input_data.get("request", "请进行全面编辑")
        
        prompt = f"""
{editing_request}

内容：
{content}

请提供编辑后的内容和修改说明。
"""
        
        editing_result = await self.generate_content(prompt)
        
        return {
            "original_content": content,
            "editing_request": editing_request,
            "editing_result": editing_result
        }
    
    def _identify_improvements(self, edited_content: str) -> List[str]:
        """识别改进点"""
        improvements = []
        if '修改' in edited_content:
            improvements.append('语言表达优化')
        if '结构' in edited_content:
            improvements.append('结构调整')
        if '逻辑' in edited_content:
            improvements.append('逻辑梳理')
        return improvements
    
    def _generate_editing_summary(self, original: str, edited: str) -> str:
        """生成编辑摘要"""
        original_length = len(original)
        edited_length = len(edited)
        length_change = edited_length - original_length
        
        return f"编辑完成，原文{original_length}字，编辑后{edited_length}字，变化{length_change:+d}字"
    
    def _extract_quality_scores(self, review: str) -> Dict[str, int]:
        """提取质量评分"""
        import re
        scores = {}
        score_matches = re.findall(r'(\w+)[:：]\s*(\d+)分', review)
        for criterion, score in score_matches:
            scores[criterion] = int(score)
        return scores
    
    def _extract_issues(self, review: str) -> List[str]:
        """提取问题"""
        issues = []
        lines = review.split('\n')
        for line in lines:
            if any(word in line for word in ['问题', '错误', '不足', '缺陷']):
                issues.append(line.strip())
        return issues[:10]
    
    def _extract_improvement_suggestions(self, review: str) -> List[str]:
        """提取改进建议"""
        suggestions = []
        lines = review.split('\n')
        for line in lines:
            if any(word in line for word in ['建议', '改进', '优化', '提升']):
                suggestions.append(line.strip())
        return suggestions[:10]
    
    def _identify_style_changes(self, original: str, optimized: str) -> List[str]:
        """识别风格变化"""
        changes = []
        if len(optimized) > len(original) * 1.2:
            changes.append('内容扩展')
        elif len(optimized) < len(original) * 0.8:
            changes.append('内容精简')
        
        if '。' in optimized and '。' not in original:
            changes.append('句式调整')
        
        return changes
    
    def _extract_verified_facts(self, fact_check: str) -> List[str]:
        """提取已验证事实"""
        facts = []
        lines = fact_check.split('\n')
        for line in lines:
            if any(word in line for word in ['正确', '准确', '验证']):
                facts.append(line.strip())
        return facts[:10]
    
    def _extract_questionable_claims(self, fact_check: str) -> List[str]:
        """提取可疑声明"""
        claims = []
        lines = fact_check.split('\n')
        for line in lines:
            if any(word in line for word in ['可疑', '不确定', '需要', '疑问']):
                claims.append(line.strip())
        return claims[:10]
    
    def _assess_accuracy(self, fact_check: str) -> str:
        """评估准确性"""
        if '高度准确' in fact_check or '完全正确' in fact_check:
            return '高'
        elif '基本准确' in fact_check or '大部分正确' in fact_check:
            return '中'
        elif '存在错误' in fact_check or '不够准确' in fact_check:
            return '低'
        else:
            return '待评估'

class ContentCreationCrew:
    """内容创作团队协调器"""
    
    def __init__(self, model_manager: AIModelManager, data_collector: Optional[DataCollector] = None):
        self.model_manager = model_manager
        self.data_collector = data_collector
        
        # 初始化智能体
        self.researcher = ResearcherAgent(model_manager, data_collector)
        self.writer = WriterAgent(model_manager)
        self.editor = EditorAgent(model_manager)
        
        self.agents = {
            AgentRole.RESEARCHER: self.researcher,
            AgentRole.WRITER: self.writer,
            AgentRole.EDITOR: self.editor
        }
        
        self.task_queue: List[Task] = []
        self.completed_tasks: List[Task] = []
        self.active_workflows: Dict[str, List[Task]] = {}
    
    async def create_content_workflow(self, topic: str, content_type: str = "article", 
                                    target_audience: str = "通用读者", 
                                    style: str = "专业") -> Dict[str, Any]:
        """创建完整的内容创作工作流"""
        workflow_id = f"workflow_{int(time.time())}"
        
        # 创建任务序列
        tasks = []
        
        # 1. 研究任务
        research_task = Task(
            id=f"{workflow_id}_research",
            title=f"研究主题：{topic}",
            description=f"对主题'{topic}'进行深入研究",
            agent_role=AgentRole.RESEARCHER,
            priority=TaskPriority.HIGH,
            input_data={
                "type": "topic_research",
                "topic": topic,
                "target_audience": target_audience
            }
        )
        tasks.append(research_task)
        
        # 2. 写作任务
        writing_task = Task(
            id=f"{workflow_id}_writing",
            title=f"撰写{content_type}：{topic}",
            description=f"基于研究结果撰写{content_type}",
            agent_role=AgentRole.WRITER,
            priority=TaskPriority.HIGH,
            dependencies=[research_task.id],
            input_data={
                "type": "article_writing" if content_type == "article" else "general_writing",
                "topic": topic,
                "style": style,
                "target_audience": target_audience
            }
        )
        tasks.append(writing_task)
        
        # 3. 编辑任务
        editing_task = Task(
            id=f"{workflow_id}_editing",
            title=f"编辑{content_type}：{topic}",
            description=f"对{content_type}进行编辑和优化",
            agent_role=AgentRole.EDITOR,
            priority=TaskPriority.MEDIUM,
            dependencies=[writing_task.id],
            input_data={
                "type": "content_editing",
                "focus": "全面编辑",
                "target_audience": target_audience
            }
        )
        tasks.append(editing_task)
        
        # 4. 质量审核任务
        review_task = Task(
            id=f"{workflow_id}_review",
            title=f"质量审核：{topic}",
            description=f"对最终{content_type}进行质量审核",
            agent_role=AgentRole.EDITOR,
            priority=TaskPriority.MEDIUM,
            dependencies=[editing_task.id],
            input_data={
                "type": "quality_review",
                "criteria": ["准确性", "可读性", "完整性", "吸引力"]
            }
        )
        tasks.append(review_task)
        
        # 注册工作流
        self.active_workflows[workflow_id] = tasks
        self.task_queue.extend(tasks)
        
        print(f"创建内容创作工作流: {workflow_id}，包含{len(tasks)}个任务")
        
        # 执行工作流
        result = await self.execute_workflow(workflow_id)
        
        return {
            "workflow_id": workflow_id,
            "topic": topic,
            "content_type": content_type,
            "target_audience": target_audience,
            "style": style,
            "tasks": len(tasks),
            "result": result
        }
    
    async def execute_workflow(self, workflow_id: str) -> Dict[str, Any]:
        """执行工作流"""
        if workflow_id not in self.active_workflows:
            raise ValueError(f"工作流 {workflow_id} 不存在")
        
        tasks = self.active_workflows[workflow_id]
        results = {}
        
        print(f"开始执行工作流: {workflow_id}")
        
        # 按依赖关系执行任务
        while tasks:
            # 找到可以执行的任务（没有未完成的依赖）
            ready_tasks = []
            for task in tasks:
                if all(dep_id in results for dep_id in task.dependencies):
                    ready_tasks.append(task)
            
            if not ready_tasks:
                print("检测到循环依赖或无法执行的任务")
                break
            
            # 并行执行就绪的任务
            task_coroutines = []
            for task in ready_tasks:
                # 传递依赖任务的结果
                for dep_id in task.dependencies:
                    if dep_id in results:
                        task.input_data.update(results[dep_id])
                
                agent = self.agents[task.agent_role]
                task_coroutines.append(agent.process_task(task))
            
            # 等待任务完成
            completed_tasks = await asyncio.gather(*task_coroutines, return_exceptions=True)
            
            # 处理结果
            for i, completed_task in enumerate(completed_tasks):
                if isinstance(completed_task, Exception):
                    print(f"任务执行失败: {ready_tasks[i].title} - {completed_task}")
                    continue
                
                if completed_task.status == TaskStatus.COMPLETED:
                    results[completed_task.id] = completed_task.output_data
                    self.completed_tasks.append(completed_task)
                    print(f"任务完成: {completed_task.title}")
                else:
                    print(f"任务失败: {completed_task.title} - {completed_task.error_message}")
            
            # 移除已处理的任务
            for task in ready_tasks:
                if task in tasks:
                    tasks.remove(task)
        
        # 清理工作流
        del self.active_workflows[workflow_id]
        
        print(f"工作流 {workflow_id} 执行完成")
        
        return results
    
    async def add_task(self, task: Task) -> str:
        """添加单个任务"""
        self.task_queue.append(task)
        
        # 立即执行任务
        agent = self.agents[task.agent_role]
        completed_task = await agent.process_task(task)
        
        if completed_task.status == TaskStatus.COMPLETED:
            self.completed_tasks.append(completed_task)
            return completed_task.id
        else:
            raise Exception(f"任务执行失败: {completed_task.error_message}")
    
    def get_workflow_status(self, workflow_id: str) -> Dict[str, Any]:
        """获取工作流状态"""
        if workflow_id in self.active_workflows:
            tasks = self.active_workflows[workflow_id]
            return {
                "workflow_id": workflow_id,
                "status": "running",
                "total_tasks": len(tasks),
                "pending_tasks": len([t for t in tasks if t.status == TaskStatus.PENDING]),
                "in_progress_tasks": len([t for t in tasks if t.status == TaskStatus.IN_PROGRESS]),
                "completed_tasks": len([t for t in tasks if t.status == TaskStatus.COMPLETED])
            }
        else:
            return {
                "workflow_id": workflow_id,
                "status": "completed or not found"
            }
    
    def get_agent_stats(self) -> Dict[str, Any]:
        """获取所有智能体的统计信息"""
        stats = {}
        for role, agent in self.agents.items():
            stats[role.value] = agent.get_stats()
        
        return {
            "agents": stats,
            "total_completed_tasks": len(self.completed_tasks),
            "active_workflows": len(self.active_workflows)
        }

# 测试函数
async def test_content_crew():
    """测试内容创作团队"""
    print("=== 内容创作团队测试 ===")
    
    # 创建AI模型管理器
    from .ai_models import load_models_from_env
    model_manager = load_models_from_env()
    
    # 创建内容创作团队
    crew = ContentCreationCrew(model_manager)
    
    # 测试完整的内容创作工作流
    try:
        result = await crew.create_content_workflow(
            topic="人工智能在教育领域的应用",
            content_type="article",
            target_audience="教育工作者",
            style="专业且易懂"
        )
        
        print(f"\n工作流执行结果:")
        print(f"工作流ID: {result['workflow_id']}")
        print(f"主题: {result['topic']}")
        print(f"任务数: {result['tasks']}")
        
        # 显示最终结果
        if result['result']:
            final_tasks = list(result['result'].keys())
            print(f"完成的任务: {final_tasks}")
            
            # 显示最终内容
            for task_id, task_result in result['result'].items():
                if 'editing' in task_id and 'edited_content' in task_result:
                    print(f"\n最终编辑内容预览:")
                    content = task_result['edited_content']
                    print(content[:300] + "..." if len(content) > 300 else content)
                elif 'review' in task_id and 'quality_review' in task_result:
                    print(f"\n质量审核结果:")
                    review = task_result['quality_review']
                    print(review[:200] + "..." if len(review) > 200 else review)
    
    except Exception as e:
        print(f"工作流执行失败: {e}")
    
    # 显示智能体统计信息
    stats = crew.get_agent_stats()
    print(f"\n=== 智能体统计信息 ===")
    for agent_name, agent_stats in stats['agents'].items():
        print(f"\n{agent_name}:")
        print(f"  完成任务: {agent_stats['completed_tasks']}")
        print(f"  活跃任务: {agent_stats['active_tasks']}")
        print(f"  平均处理时间: {agent_stats.get('average_processing_time', 0):.2f}秒")
    
    print(f"\n总完成任务数: {stats['total_completed_tasks']}")
    print(f"活跃工作流数: {stats['active_workflows']}")

if __name__ == "__main__":
    asyncio.run(test_content_crew())