#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
增强AI系统演示脚本

展示新架构的完整功能：
- 多AI模型管理
- 多智能体协作
- 增强数据收集
- 内容质量评估
- 模板管理系统
- 平台适配
- 批量处理
"""

import asyncio
import json
import time
from pathlib import Path
from typing import List, Dict, Any

# 导入增强AI系统
from modules.core.enhanced_ai_system import (
    EnhancedAISystem, 
    ContentGenerationRequest, 
    ContentGenerationResult,
    create_enhanced_ai_system
)
from modules.quality_evaluation.content_quality_evaluator import ContentType
from modules.template_management.template_manager import Platform, ContentStyle, TemplateCategory

class EnhancedSystemDemo:
    """增强AI系统演示类"""
    
    def __init__(self):
        self.system: EnhancedAISystem = None
        self.demo_results: List[Dict[str, Any]] = []
    
    async def initialize_system(self):
        """初始化系统"""
        print("🚀 正在初始化增强AI系统...")
        
        config_path = "config/enhanced_ai_config.json"
        self.system = await create_enhanced_ai_system(config_path)
        
        if self.system.is_initialized:
            print("✅ 系统初始化成功！")
            
            # 显示系统状态
            status = self.system.get_system_status()
            print(f"📊 系统状态:")
            print(f"   - 可用AI模型: {status['available_ai_models']}")
            print(f"   - 模板数量: {status['total_templates']}")
            print(f"   - 历史记录: {status['generation_history_count']}")
        else:
            print("❌ 系统初始化失败！")
            return False
        
        return True
    
    async def demo_single_content_generation(self):
        """演示单个内容生成"""
        print("\n" + "="*60)
        print("📝 演示1: 单个内容生成")
        print("="*60)
        
        # 创建生成请求
        request = ContentGenerationRequest(
            topic="人工智能在医疗诊断中的革命性应用",
            content_type=ContentType.ARTICLE,
            target_platforms=[Platform.ZHIHU, Platform.WECHAT],
            style=ContentStyle.PROFESSIONAL,
            research_depth="medium",
            quality_threshold=0.75,
            use_multi_agent=True,
            custom_requirements={
                "include_statistics": True,
                "target_audience": "医疗专业人士和技术爱好者",
                "tone": "专业但易懂",
                "length": "1500-2000字"
            }
        )
        
        print(f"📋 生成请求:")
        print(f"   - 主题: {request.topic}")
        print(f"   - 内容类型: {request.content_type.value}")
        print(f"   - 目标平台: {[p.value for p in request.target_platforms]}")
        print(f"   - 风格: {request.style.value}")
        print(f"   - 使用多智能体: {request.use_multi_agent}")
        
        # 开始生成
        print("\n⏳ 开始生成内容...")
        start_time = time.time()
        
        result = await self.system.generate_content(request)
        
        end_time = time.time()
        
        # 显示结果
        print(f"\n📊 生成结果:")
        print(f"   - 请求ID: {result.request_id}")
        print(f"   - 成功: {'✅' if result.success else '❌'}")
        print(f"   - 处理时间: {result.processing_time:.2f}秒")
        print(f"   - 质量分数: {result.quality_evaluation.overall_score:.2f}/1.0")
        print(f"   - 研究数据: {len(result.research_data)}条")
        print(f"   - 使用模板: {result.template_used.name if result.template_used else '无'}")
        
        if result.success:
            print(f"\n📄 质量评估详情:")
            eval_result = result.quality_evaluation
            print(f"   - 可读性: {eval_result.readability_score:.2f}")
            print(f"   - 原创性: {eval_result.originality_score:.2f}")
            print(f"   - 相关性: {eval_result.relevance_score:.2f}")
            print(f"   - 吸引力: {eval_result.engagement_score:.2f}")
            print(f"   - SEO优化: {eval_result.seo_score:.2f}")
            
            print(f"\n📱 生成的内容:")
            for platform, content in result.generated_content.items():
                print(f"\n--- {platform.value}平台 ---")
                preview = content[:300] + "..." if len(content) > 300 else content
                print(preview)
            
            # 保存结果
            self.demo_results.append({
                'demo_type': 'single_generation',
                'request_id': result.request_id,
                'topic': result.topic,
                'success': result.success,
                'quality_score': result.quality_evaluation.overall_score,
                'processing_time': result.processing_time,
                'platforms': list(result.generated_content.keys())
            })
        
        else:
            print(f"❌ 生成失败: {result.error_message}")
    
    async def demo_batch_content_generation(self):
        """演示批量内容生成"""
        print("\n" + "="*60)
        print("📦 演示2: 批量内容生成")
        print("="*60)
        
        # 创建多个生成请求
        batch_requests = [
            ContentGenerationRequest(
                topic="区块链技术在供应链管理中的应用",
                content_type=ContentType.ARTICLE,
                target_platforms=[Platform.ZHIHU],
                style=ContentStyle.TECHNICAL,
                research_depth="light",
                use_multi_agent=False
            ),
            ContentGenerationRequest(
                topic="今日科技新闻：AI芯片市场最新动态",
                content_type=ContentType.NEWS,
                target_platforms=[Platform.WECHAT, Platform.TOUTIAO],
                style=ContentStyle.PROFESSIONAL,
                research_depth="medium",
                use_multi_agent=True
            ),
            ContentGenerationRequest(
                topic="周末放松小贴士：如何平衡工作与生活",
                content_type=ContentType.SOCIAL_POST,
                target_platforms=[Platform.WEIBO, Platform.XIAOHONGSHU],
                style=ContentStyle.CASUAL,
                research_depth="light",
                use_multi_agent=False
            )
        ]
        
        print(f"📋 批量请求数量: {len(batch_requests)}")
        for i, req in enumerate(batch_requests, 1):
            print(f"   {i}. {req.topic} ({req.content_type.value})")
        
        # 开始批量生成
        print("\n⏳ 开始批量生成...")
        start_time = time.time()
        
        batch_results = await self.system.batch_generate_content(batch_requests)
        
        end_time = time.time()
        total_time = end_time - start_time
        
        # 统计结果
        successful_count = sum(1 for r in batch_results if r.success)
        avg_quality = sum(r.quality_evaluation.overall_score for r in batch_results if r.success) / max(successful_count, 1)
        
        print(f"\n📊 批量生成结果:")
        print(f"   - 总请求数: {len(batch_requests)}")
        print(f"   - 成功数量: {successful_count}")
        print(f"   - 成功率: {successful_count/len(batch_requests)*100:.1f}%")
        print(f"   - 总处理时间: {total_time:.2f}秒")
        print(f"   - 平均质量分数: {avg_quality:.2f}")
        
        print(f"\n📄 详细结果:")
        for i, result in enumerate(batch_results, 1):
            status = "✅" if result.success else "❌"
            quality = result.quality_evaluation.overall_score if result.success else 0
            print(f"   {i}. {status} {result.topic[:40]}... (质量: {quality:.2f}, 时间: {result.processing_time:.1f}s)")
        
        # 保存批量结果
        self.demo_results.append({
            'demo_type': 'batch_generation',
            'total_requests': len(batch_requests),
            'successful_count': successful_count,
            'success_rate': successful_count/len(batch_requests),
            'total_time': total_time,
            'average_quality': avg_quality
        })
    
    async def demo_template_management(self):
        """演示模板管理功能"""
        print("\n" + "="*60)
        print("📋 演示3: 模板管理系统")
        print("="*60)
        
        template_manager = self.system.template_manager
        
        # 显示现有模板
        print(f"📚 当前模板数量: {len(template_manager.templates)}")
        
        # 搜索模板
        print(f"\n🔍 搜索技术相关模板:")
        tech_templates = template_manager.search_templates(
            query="技术",
            category=TemplateCategory.ARTICLE,
            sort_by="rating"
        )
        
        for template in tech_templates[:3]:
            print(f"   - {template.name} (评分: {template.rating:.1f}, 使用: {template.usage_count}次)")
        
        # 获取推荐模板
        print(f"\n⭐ 推荐的社交媒体模板:")
        recommended = template_manager.get_recommended_templates(
            category=TemplateCategory.SOCIAL_MEDIA,
            limit=3
        )
        
        for template in recommended:
            print(f"   - {template.name} (评分: {template.rating:.1f})")
        
        # 模板统计
        print(f"\n📊 模板统计信息:")
        stats = template_manager.get_statistics()
        if 'summary' in stats:
            summary = stats['summary']
            print(f"   - 总模板数: {summary['total_templates']}")
            print(f"   - 总使用次数: {summary['total_usage']}")
            print(f"   - 平均评分: {summary['average_rating']:.2f}")
            
            if 'category_distribution' in stats:
                print(f"   - 分类分布: {stats['category_distribution']}")
    
    async def demo_quality_evaluation(self):
        """演示内容质量评估"""
        print("\n" + "="*60)
        print("🎯 演示4: 内容质量评估系统")
        print("="*60)
        
        # 测试不同质量的内容
        test_contents = [
            {
                "title": "高质量技术文章",
                "content": """
# 人工智能在现代医疗中的应用与挑战

## 引言

人工智能（AI）技术正在革命性地改变医疗行业的面貌。从诊断辅助到个性化治疗，AI正在为医疗专业人士提供前所未有的工具和洞察力。本文将深入探讨AI在医疗领域的主要应用、面临的挑战以及未来的发展前景。

## 主要应用领域

### 1. 医学影像诊断

AI在医学影像分析方面表现出色，特别是在以下领域：
- **放射学诊断**：深度学习算法能够识别X光、CT和MRI扫描中的异常
- **病理学分析**：AI可以协助病理学家分析组织样本
- **眼科检查**：自动检测糖尿病视网膜病变等眼部疾病

### 2. 药物发现与开发

传统的药物开发过程耗时长、成本高。AI技术正在加速这一过程：
- 分子设计优化
- 临床试验患者筛选
- 副作用预测

## 面临的挑战

尽管AI在医疗领域前景广阔，但仍面临诸多挑战：

1. **数据隐私与安全**：医疗数据的敏感性要求严格的隐私保护
2. **监管合规**：需要符合严格的医疗器械监管要求
3. **算法透明度**：医生需要理解AI决策的依据
4. **技术整合**：与现有医疗系统的集成复杂性

## 未来展望

AI在医疗领域的未来发展将聚焦于：
- 个性化医疗的进一步发展
- 预防性医疗的普及
- 远程医疗服务的增强
- 医疗资源的优化配置

## 结论

人工智能正在为医疗行业带来前所未有的机遇。虽然挑战依然存在，但随着技术的不断进步和监管框架的完善，AI将在提高医疗质量、降低成本、改善患者体验方面发挥越来越重要的作用。医疗专业人士应积极拥抱这一技术变革，为患者提供更好的医疗服务。
""",
                "type": ContentType.ARTICLE
            },
            {
                "title": "低质量内容",
                "content": "AI很好用。医生喜欢。病人也喜欢。未来会更好。",
                "type": ContentType.ARTICLE
            },
            {
                "title": "社交媒体帖子",
                "content": "今天学习了人工智能在医疗中的应用，真的太神奇了！🤖✨ 未来的医疗会变得更加精准和个性化。#人工智能 #医疗科技 #未来医疗",
                "type": ContentType.SOCIAL_POST
            }
        ]
        
        evaluator = self.system.quality_evaluator
        
        print(f"📝 评估 {len(test_contents)} 个测试内容:")
        
        for i, test_content in enumerate(test_contents, 1):
            print(f"\n--- 内容 {i}: {test_content['title']} ---")
            
            evaluation = evaluator.evaluate_content(
                test_content['content'], 
                test_content['type']
            )
            
            print(f"📊 质量评估结果:")
            print(f"   - 总分: {evaluation.overall_score:.2f}/1.0")
            print(f"   - 可读性: {evaluation.readability_score:.2f}")
            print(f"   - 原创性: {evaluation.originality_score:.2f}")
            print(f"   - 相关性: {evaluation.relevance_score:.2f}")
            print(f"   - 吸引力: {evaluation.engagement_score:.2f}")
            print(f"   - SEO优化: {evaluation.seo_score:.2f}")
            
            # 质量等级
            if evaluation.overall_score >= 0.8:
                grade = "🏆 优秀"
            elif evaluation.overall_score >= 0.6:
                grade = "👍 良好"
            elif evaluation.overall_score >= 0.4:
                grade = "⚠️ 一般"
            else:
                grade = "❌ 较差"
            
            print(f"   - 质量等级: {grade}")
    
    async def demo_system_performance(self):
        """演示系统性能监控"""
        print("\n" + "="*60)
        print("⚡ 演示5: 系统性能监控")
        print("="*60)
        
        # 获取系统状态
        status = self.system.get_system_status()
        print(f"📊 系统状态:")
        print(f"   - 初始化状态: {'✅' if status['initialized'] else '❌'}")
        print(f"   - 可用AI模型: {status['available_ai_models']}")
        print(f"   - 模板数量: {status['total_templates']}")
        print(f"   - 历史记录: {status['generation_history_count']}")
        
        # 性能指标
        metrics = self.system.performance_metrics
        print(f"\n📈 性能指标:")
        print(f"   - 总请求数: {metrics['total_requests']}")
        print(f"   - 成功生成数: {metrics['successful_generations']}")
        print(f"   - 成功率: {metrics['successful_generations']/max(metrics['total_requests'], 1)*100:.1f}%")
        print(f"   - 平均质量分数: {metrics['average_quality_score']:.2f}")
        print(f"   - 平均处理时间: {metrics['average_processing_time']:.2f}秒")
        
        if metrics['platform_distribution']:
            print(f"   - 平台分布: {metrics['platform_distribution']}")
        
        # 生成历史
        history = self.system.get_generation_history(limit=5)
        if history:
            print(f"\n📚 最近生成历史:")
            for record in history:
                status_icon = "✅" if record['success'] else "❌"
                print(f"   {status_icon} {record['topic'][:40]}... (质量: {record['quality_score']:.2f})")
    
    def save_demo_results(self):
        """保存演示结果"""
        results_file = "demo_results.json"
        
        demo_summary = {
            "demo_timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "system_info": {
                "version": "2.0.0",
                "features_tested": [
                    "single_content_generation",
                    "batch_content_generation", 
                    "template_management",
                    "quality_evaluation",
                    "performance_monitoring"
                ]
            },
            "results": self.demo_results,
            "system_metrics": self.system.performance_metrics if self.system else {}
        }
        
        with open(results_file, 'w', encoding='utf-8') as f:
            json.dump(demo_summary, f, ensure_ascii=False, indent=2, default=str)
        
        print(f"\n💾 演示结果已保存到: {results_file}")
    
    async def run_full_demo(self):
        """运行完整演示"""
        print("🎬 开始增强AI系统完整演示")
        print("="*80)
        
        try:
            # 初始化系统
            if not await self.initialize_system():
                return
            
            # 运行各个演示
            await self.demo_single_content_generation()
            await self.demo_batch_content_generation()
            await self.demo_template_management()
            await self.demo_quality_evaluation()
            await self.demo_system_performance()
            
            # 保存结果
            self.save_demo_results()
            
            print("\n" + "="*80)
            print("🎉 增强AI系统演示完成！")
            print("\n📋 演示总结:")
            print("   ✅ 单个内容生成 - 展示了完整的AI内容创作流程")
            print("   ✅ 批量内容生成 - 验证了系统的并发处理能力")
            print("   ✅ 模板管理 - 演示了智能模板系统的功能")
            print("   ✅ 质量评估 - 展示了多维度内容质量分析")
            print("   ✅ 性能监控 - 提供了系统运行状态的全面视图")
            
            print("\n🚀 系统已准备好投入生产使用！")
            
        except Exception as e:
            print(f"❌ 演示过程中发生错误: {e}")
            import traceback
            traceback.print_exc()

async def main():
    """主函数"""
    demo = EnhancedSystemDemo()
    await demo.run_full_demo()

if __name__ == "__main__":
    # 运行演示
    asyncio.run(main())