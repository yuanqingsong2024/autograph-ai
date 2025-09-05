#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
增强AI系统 - 架构升级整合模块

整合所有新功能模块，提供统一的AI内容生成系统：
- 多AI模型管理
- 多智能体协作
- 增强数据收集
- 内容质量评估
- 模板管理系统
- 统一工作流程
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from pathlib import Path

# 导入新模块
from ..ai_models.ai_models import AIModelManager, AIProvider, GenerationRequest, GenerationResponse
from ..content_generation.content_crew import ContentCreationCrew, AgentRole, Task
from ..data_collection.enhanced_data_collector import EnhancedDataCollector, DataItem
from ..quality_evaluation.content_quality_evaluator import ContentQualityEvaluator, ContentEvaluation, ContentType
from ..template_management.template_manager import TemplateManager, ContentTemplate, TemplateCategory, Platform, ContentStyle

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class ContentGenerationRequest:
    """内容生成请求"""
    topic: str
    content_type: ContentType
    target_platforms: List[Platform]
    style: ContentStyle = ContentStyle.PROFESSIONAL
    template_id: Optional[str] = None
    custom_requirements: Dict[str, Any] = field(default_factory=dict)
    research_depth: str = "medium"  # light, medium, deep
    quality_threshold: float = 0.7
    max_iterations: int = 3
    use_multi_agent: bool = True
    preferred_ai_models: List[AIProvider] = field(default_factory=list)
    
@dataclass
class ContentGenerationResult:
    """内容生成结果"""
    request_id: str
    topic: str
    generated_content: Dict[Platform, str]  # 每个平台的内容
    quality_evaluation: ContentEvaluation
    research_data: List[DataItem]
    template_used: Optional[ContentTemplate]
    generation_metadata: Dict[str, Any]
    processing_time: float
    iterations_used: int
    success: bool
    error_message: Optional[str] = None
    
class EnhancedAISystem:
    """增强AI系统 - 主控制器"""
    
    def __init__(self, config_path: str = None):
        self.config = self._load_config(config_path)
        
        # 初始化各个模块
        self.ai_manager = AIModelManager()
        self.data_collector = EnhancedDataCollector()
        self.content_crew = ContentCreationCrew()
        self.quality_evaluator = ContentQualityEvaluator()
        self.template_manager = TemplateManager(self.config.get('template_storage_path', 'templates'))
        
        # 系统状态
        self.is_initialized = False
        self.generation_history: List[ContentGenerationResult] = []
        self.performance_metrics = {
            'total_requests': 0,
            'successful_generations': 0,
            'average_quality_score': 0.0,
            'average_processing_time': 0.0,
            'model_usage_stats': {},
            'platform_distribution': {},
            'content_type_distribution': {}
        }
        
        logger.info("增强AI系统初始化完成")
    
    async def initialize(self) -> bool:
        """初始化系统"""
        try:
            logger.info("开始初始化增强AI系统...")
            
            # 初始化AI模型管理器
            await self.ai_manager.initialize_models()
            
            # 检查模型健康状态
            healthy_models = await self.ai_manager.check_all_models_health()
            if not healthy_models:
                logger.warning("没有可用的AI模型")
                return False
            
            # 初始化数据收集器
            await self.data_collector.initialize()
            
            # 加载默认模板（如果没有的话）
            if len(self.template_manager.templates) == 0:
                self._load_default_templates()
            
            self.is_initialized = True
            logger.info(f"系统初始化成功，可用AI模型: {len(healthy_models)}")
            return True
            
        except Exception as e:
            logger.error(f"系统初始化失败: {e}")
            return False
    
    async def generate_content(self, request: ContentGenerationRequest) -> ContentGenerationResult:
        """生成内容 - 主要接口"""
        start_time = datetime.now()
        request_id = f"req_{int(start_time.timestamp())}_{hash(request.topic) % 10000}"
        
        logger.info(f"开始处理内容生成请求: {request_id}")
        
        try:
            # 更新统计
            self.performance_metrics['total_requests'] += 1
            
            # 第一步：数据收集和研究
            logger.info("步骤1: 数据收集和研究")
            research_data = await self._collect_research_data(request)
            
            # 第二步：选择或创建模板
            logger.info("步骤2: 模板选择")
            template = self._select_template(request)
            
            # 第三步：内容生成（多智能体协作或单模型）
            logger.info("步骤3: 内容生成")
            if request.use_multi_agent:
                generated_content = await self._generate_with_multi_agent(request, research_data, template)
            else:
                generated_content = await self._generate_with_single_model(request, research_data, template)
            
            # 第四步：质量评估和优化
            logger.info("步骤4: 质量评估")
            quality_evaluation = await self._evaluate_and_optimize_content(
                generated_content, request, research_data
            )
            
            # 第五步：平台适配
            logger.info("步骤5: 平台适配")
            platform_content = self._adapt_content_for_platforms(
                generated_content, request.target_platforms, template
            )
            
            # 计算处理时间
            processing_time = (datetime.now() - start_time).total_seconds()
            
            # 创建结果
            result = ContentGenerationResult(
                request_id=request_id,
                topic=request.topic,
                generated_content=platform_content,
                quality_evaluation=quality_evaluation,
                research_data=research_data,
                template_used=template,
                generation_metadata={
                    'ai_models_used': self.ai_manager.get_usage_stats(),
                    'research_sources': len(research_data),
                    'template_id': template.id if template else None,
                    'multi_agent_used': request.use_multi_agent
                },
                processing_time=processing_time,
                iterations_used=1,  # 简化版本，实际可能需要多次迭代
                success=True
            )
            
            # 更新统计和历史
            self._update_performance_metrics(result)
            self.generation_history.append(result)
            
            logger.info(f"内容生成完成: {request_id}, 质量分数: {quality_evaluation.overall_score:.2f}")
            return result
            
        except Exception as e:
            processing_time = (datetime.now() - start_time).total_seconds()
            error_result = ContentGenerationResult(
                request_id=request_id,
                topic=request.topic,
                generated_content={},
                quality_evaluation=ContentEvaluation(
                    content="", content_type=request.content_type,
                    readability_score=0, originality_score=0,
                    relevance_score=0, engagement_score=0,
                    seo_score=0, overall_score=0
                ),
                research_data=[],
                template_used=None,
                generation_metadata={},
                processing_time=processing_time,
                iterations_used=0,
                success=False,
                error_message=str(e)
            )
            
            logger.error(f"内容生成失败: {request_id}, 错误: {e}")
            return error_result
    
    async def _collect_research_data(self, request: ContentGenerationRequest) -> List[DataItem]:
        """收集研究数据"""
        try:
            # 根据研究深度设置参数
            if request.research_depth == "light":
                max_items = 10
                sources = ["news"]
            elif request.research_depth == "medium":
                max_items = 20
                sources = ["news", "weibo"]
            else:  # deep
                max_items = 50
                sources = ["news", "weibo", "zhihu"]
            
            # 收集数据
            data_items = await self.data_collector.collect_data(
                query=request.topic,
                sources=sources,
                max_items=max_items
            )
            
            # 过滤和排序
            filtered_data = self.data_collector.filter_by_quality(data_items, min_score=0.6)
            return filtered_data[:max_items//2]  # 取质量最好的一半
            
        except Exception as e:
            logger.warning(f"数据收集失败: {e}")
            return []
    
    def _select_template(self, request: ContentGenerationRequest) -> Optional[ContentTemplate]:
        """选择合适的模板"""
        try:
            if request.template_id:
                # 使用指定模板
                return self.template_manager.get_template(request.template_id)
            
            # 根据内容类型和平台推荐模板
            category_mapping = {
                ContentType.ARTICLE: TemplateCategory.ARTICLE,
                ContentType.SOCIAL_POST: TemplateCategory.SOCIAL_MEDIA,
                ContentType.BLOG_POST: TemplateCategory.BLOG,
                ContentType.NEWS: TemplateCategory.NEWS,
                ContentType.PRODUCT_DESCRIPTION: TemplateCategory.PRODUCT,
                ContentType.EMAIL: TemplateCategory.EMAIL
            }
            
            category = category_mapping.get(request.content_type, TemplateCategory.ARTICLE)
            primary_platform = request.target_platforms[0] if request.target_platforms else Platform.GENERIC
            
            # 搜索合适的模板
            suitable_templates = self.template_manager.search_templates(
                category=category,
                platform=primary_platform,
                style=request.style,
                sort_by="rating"
            )
            
            return suitable_templates[0] if suitable_templates else None
            
        except Exception as e:
            logger.warning(f"模板选择失败: {e}")
            return None
    
    async def _generate_with_multi_agent(self, request: ContentGenerationRequest, 
                                       research_data: List[DataItem],
                                       template: Optional[ContentTemplate]) -> str:
        """使用多智能体协作生成内容"""
        try:
            # 准备研究任务
            research_task = Task(
                id="research",
                description=f"研究主题: {request.topic}",
                agent_role=AgentRole.RESEARCHER,
                input_data={
                    "topic": request.topic,
                    "research_data": [item.to_dict() for item in research_data],
                    "requirements": request.custom_requirements
                },
                expected_output="研究报告和关键信息"
            )
            
            # 准备写作任务
            writing_task = Task(
                id="writing",
                description=f"创作{request.content_type.value}内容",
                agent_role=AgentRole.WRITER,
                input_data={
                    "topic": request.topic,
                    "content_type": request.content_type.value,
                    "style": request.style.value,
                    "template": template.to_dict() if template else None,
                    "requirements": request.custom_requirements
                },
                expected_output="原始内容草稿",
                dependencies=["research"]
            )
            
            # 准备编辑任务
            editing_task = Task(
                id="editing",
                description="内容编辑和优化",
                agent_role=AgentRole.EDITOR,
                input_data={
                    "quality_threshold": request.quality_threshold,
                    "target_platforms": [p.value for p in request.target_platforms]
                },
                expected_output="最终优化内容",
                dependencies=["writing"]
            )
            
            # 执行工作流
            workflow_result = await self.content_crew.execute_workflow(
                [research_task, writing_task, editing_task]
            )
            
            # 提取最终内容
            if workflow_result and "editing" in workflow_result:
                return workflow_result["editing"].get("content", "")
            else:
                raise Exception("多智能体工作流执行失败")
                
        except Exception as e:
            logger.error(f"多智能体内容生成失败: {e}")
            # 降级到单模型生成
            return await self._generate_with_single_model(request, research_data, template)
    
    async def _generate_with_single_model(self, request: ContentGenerationRequest,
                                        research_data: List[DataItem],
                                        template: Optional[ContentTemplate]) -> str:
        """使用单个AI模型生成内容"""
        try:
            # 准备提示词
            research_summary = "\n".join([f"- {item.title}: {item.content[:100]}..." 
                                        for item in research_data[:5]])
            
            prompt = f"""
请根据以下信息创作{request.content_type.value}内容：

主题：{request.topic}
风格：{request.style.value}
目标平台：{', '.join([p.value for p in request.target_platforms])}

研究资料：
{research_summary}

要求：
- 内容要原创且有价值
- 符合指定的风格和平台特点
- 结构清晰，逻辑性强
- 适合目标受众

{f'请使用以下模板结构：\n{template.template_content}' if template else ''}

请生成高质量的内容：
"""
            
            # 选择AI模型
            preferred_models = request.preferred_ai_models or [AIProvider.OPENAI, AIProvider.CLAUDE]
            
            generation_request = GenerationRequest(
                prompt=prompt,
                max_tokens=2000,
                temperature=0.7,
                model_params={"content_type": request.content_type.value}
            )
            
            # 尝试生成内容
            for provider in preferred_models:
                try:
                    response = await self.ai_manager.generate_content(provider, generation_request)
                    if response and response.success:
                        return response.content
                except Exception as e:
                    logger.warning(f"模型 {provider.value} 生成失败: {e}")
                    continue
            
            # 如果所有首选模型都失败，使用备用模型
            response = await self.ai_manager.generate_with_fallback(generation_request)
            if response and response.success:
                return response.content
            else:
                raise Exception("所有AI模型都无法生成内容")
                
        except Exception as e:
            logger.error(f"单模型内容生成失败: {e}")
            return f"抱歉，无法生成关于'{request.topic}'的内容。请稍后重试。"
    
    async def _evaluate_and_optimize_content(self, content: str, 
                                           request: ContentGenerationRequest,
                                           research_data: List[DataItem]) -> ContentEvaluation:
        """评估和优化内容质量"""
        try:
            # 评估内容质量
            evaluation = self.quality_evaluator.evaluate_content(content, request.content_type)
            
            # 如果质量不达标，尝试优化
            if evaluation.overall_score < request.quality_threshold and request.max_iterations > 1:
                logger.info(f"内容质量 {evaluation.overall_score:.2f} 低于阈值 {request.quality_threshold}，尝试优化")
                
                # 生成优化建议
                optimization_prompt = f"""
请优化以下内容，提高其质量：

原内容：
{content}

质量评估：
- 可读性: {evaluation.readability_score:.2f}
- 原创性: {evaluation.originality_score:.2f}
- 相关性: {evaluation.relevance_score:.2f}
- 吸引力: {evaluation.engagement_score:.2f}
- SEO: {evaluation.seo_score:.2f}

请重写内容，重点改进评分较低的方面：
"""
                
                optimization_request = GenerationRequest(
                    prompt=optimization_prompt,
                    max_tokens=2000,
                    temperature=0.5
                )
                
                optimized_response = await self.ai_manager.generate_with_fallback(optimization_request)
                if optimized_response and optimized_response.success:
                    # 重新评估优化后的内容
                    new_evaluation = self.quality_evaluator.evaluate_content(
                        optimized_response.content, request.content_type
                    )
                    
                    # 如果优化后质量更好，使用优化后的内容
                    if new_evaluation.overall_score > evaluation.overall_score:
                        evaluation = new_evaluation
            
            return evaluation
            
        except Exception as e:
            logger.error(f"内容质量评估失败: {e}")
            # 返回默认评估
            return ContentEvaluation(
                content=content,
                content_type=request.content_type,
                readability_score=0.5,
                originality_score=0.5,
                relevance_score=0.5,
                engagement_score=0.5,
                seo_score=0.5,
                overall_score=0.5
            )
    
    def _adapt_content_for_platforms(self, content: str, platforms: List[Platform],
                                   template: Optional[ContentTemplate]) -> Dict[Platform, str]:
        """为不同平台适配内容"""
        adapted_content = {}
        
        for platform in platforms:
            try:
                if template:
                    # 使用模板的平台适配功能
                    adapted = template._apply_platform_formatting(content, platform)
                else:
                    # 基本的平台适配
                    adapted = self._basic_platform_adaptation(content, platform)
                
                adapted_content[platform] = adapted
                
            except Exception as e:
                logger.warning(f"平台 {platform.value} 内容适配失败: {e}")
                adapted_content[platform] = content  # 使用原始内容
        
        return adapted_content
    
    def _basic_platform_adaptation(self, content: str, platform: Platform) -> str:
        """基本的平台内容适配"""
        if platform == Platform.WEIBO:
            # 微博字数限制
            if len(content) > 140:
                content = content[:137] + "..."
        
        elif platform == Platform.XIAOHONGSHU:
            # 小红书添加表情
            if not any(emoji in content for emoji in ['✨', '💕', '🌟']):
                content = '✨ ' + content
        
        elif platform == Platform.WECHAT:
            # 微信优化段落
            import re
            content = re.sub(r'\n{3,}', '\n\n', content)
        
        return content
    
    def _update_performance_metrics(self, result: ContentGenerationResult):
        """更新性能指标"""
        if result.success:
            self.performance_metrics['successful_generations'] += 1
            
            # 更新平均质量分数
            current_avg = self.performance_metrics['average_quality_score']
            total_successful = self.performance_metrics['successful_generations']
            new_avg = (current_avg * (total_successful - 1) + result.quality_evaluation.overall_score) / total_successful
            self.performance_metrics['average_quality_score'] = new_avg
            
            # 更新平均处理时间
            current_time_avg = self.performance_metrics['average_processing_time']
            new_time_avg = (current_time_avg * (total_successful - 1) + result.processing_time) / total_successful
            self.performance_metrics['average_processing_time'] = new_time_avg
            
            # 更新平台分布
            for platform in result.generated_content.keys():
                platform_name = platform.value
                self.performance_metrics['platform_distribution'][platform_name] = \
                    self.performance_metrics['platform_distribution'].get(platform_name, 0) + 1
    
    def _load_default_templates(self):
        """加载默认模板"""
        try:
            from .template_manager import create_default_templates
            default_templates = create_default_templates()
            
            for template in default_templates:
                self.template_manager.register_template(template)
            
            logger.info(f"加载了 {len(default_templates)} 个默认模板")
            
        except Exception as e:
            logger.warning(f"加载默认模板失败: {e}")
    
    def _load_config(self, config_path: str = None) -> Dict[str, Any]:
        """加载配置文件"""
        default_config = {
            'template_storage_path': 'templates',
            'data_storage_path': 'data',
            'log_level': 'INFO',
            'max_concurrent_requests': 5,
            'default_quality_threshold': 0.7,
            'cache_enabled': True,
            'cache_ttl': 3600
        }
        
        if config_path and Path(config_path).exists():
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    user_config = json.load(f)
                default_config.update(user_config)
            except Exception as e:
                logger.warning(f"加载配置文件失败: {e}，使用默认配置")
        
        return default_config
    
    def get_system_status(self) -> Dict[str, Any]:
        """获取系统状态"""
        return {
            'initialized': self.is_initialized,
            'available_ai_models': len(self.ai_manager.models),
            'total_templates': len(self.template_manager.templates),
            'generation_history_count': len(self.generation_history),
            'performance_metrics': self.performance_metrics,
            'last_generation_time': self.generation_history[-1].processing_time if self.generation_history else 0
        }
    
    def get_generation_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """获取生成历史"""
        recent_history = self.generation_history[-limit:]
        return [
            {
                'request_id': result.request_id,
                'topic': result.topic,
                'success': result.success,
                'quality_score': result.quality_evaluation.overall_score,
                'processing_time': result.processing_time,
                'platforms': list(result.generated_content.keys()),
                'timestamp': result.generation_metadata.get('timestamp', 'unknown')
            }
            for result in recent_history
        ]
    
    async def batch_generate_content(self, requests: List[ContentGenerationRequest]) -> List[ContentGenerationResult]:
        """批量生成内容"""
        logger.info(f"开始批量生成 {len(requests)} 个内容请求")
        
        # 限制并发数量
        max_concurrent = self.config.get('max_concurrent_requests', 5)
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def generate_with_semaphore(request):
            async with semaphore:
                return await self.generate_content(request)
        
        # 并发执行
        tasks = [generate_with_semaphore(request) for request in requests]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 处理异常结果
        processed_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                error_result = ContentGenerationResult(
                    request_id=f"batch_error_{i}",
                    topic=requests[i].topic,
                    generated_content={},
                    quality_evaluation=ContentEvaluation(
                        content="", content_type=requests[i].content_type,
                        readability_score=0, originality_score=0,
                        relevance_score=0, engagement_score=0,
                        seo_score=0, overall_score=0
                    ),
                    research_data=[],
                    template_used=None,
                    generation_metadata={},
                    processing_time=0,
                    iterations_used=0,
                    success=False,
                    error_message=str(result)
                )
                processed_results.append(error_result)
            else:
                processed_results.append(result)
        
        successful_count = sum(1 for r in processed_results if r.success)
        logger.info(f"批量生成完成: {successful_count}/{len(requests)} 成功")
        
        return processed_results

# 便捷函数
async def create_enhanced_ai_system(config_path: str = None) -> EnhancedAISystem:
    """创建并初始化增强AI系统"""
    system = EnhancedAISystem(config_path)
    await system.initialize()
    return system

# 测试函数
async def test_enhanced_ai_system():
    """测试增强AI系统"""
    print("=== 增强AI系统测试 ===")
    
    try:
        # 创建系统
        system = await create_enhanced_ai_system()
        
        # 检查系统状态
        status = system.get_system_status()
        print(f"系统状态: {status}")
        
        # 创建测试请求
        test_request = ContentGenerationRequest(
            topic="人工智能在教育领域的应用前景",
            content_type=ContentType.ARTICLE,
            target_platforms=[Platform.ZHIHU, Platform.WECHAT],
            style=ContentStyle.PROFESSIONAL,
            research_depth="medium",
            quality_threshold=0.7,
            use_multi_agent=True
        )
        
        print(f"\n开始生成内容: {test_request.topic}")
        
        # 生成内容
        result = await system.generate_content(test_request)
        
        # 显示结果
        print(f"\n生成结果:")
        print(f"- 请求ID: {result.request_id}")
        print(f"- 成功: {result.success}")
        print(f"- 质量分数: {result.quality_evaluation.overall_score:.2f}")
        print(f"- 处理时间: {result.processing_time:.2f}秒")
        print(f"- 研究数据: {len(result.research_data)}条")
        print(f"- 使用模板: {result.template_used.name if result.template_used else '无'}")
        
        if result.success:
            print(f"\n生成的内容平台数: {len(result.generated_content)}")
            for platform, content in result.generated_content.items():
                print(f"\n{platform.value}平台内容预览:")
                print(content[:200] + "..." if len(content) > 200 else content)
        
        # 显示系统性能指标
        print(f"\n系统性能指标:")
        metrics = system.performance_metrics
        print(f"- 总请求数: {metrics['total_requests']}")
        print(f"- 成功生成数: {metrics['successful_generations']}")
        print(f"- 平均质量分数: {metrics['average_quality_score']:.2f}")
        print(f"- 平均处理时间: {metrics['average_processing_time']:.2f}秒")
        
        print("\n增强AI系统测试完成！")
        
    except Exception as e:
        print(f"测试失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_enhanced_ai_system())