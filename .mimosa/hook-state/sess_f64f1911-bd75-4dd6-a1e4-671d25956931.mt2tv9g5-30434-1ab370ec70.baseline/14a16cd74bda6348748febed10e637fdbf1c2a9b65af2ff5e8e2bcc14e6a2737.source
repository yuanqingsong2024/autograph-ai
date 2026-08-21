#!/usr/bin/env python3
"""
SDK 使用示例

展示 SDK 的各种用法：
1. 纯本地分析（不调用 AI）
2. 内容优化（需要 AI 适配器）
3. 内容改写（需要 AI 适配器）
4. 可选历史记录回调
"""
import asyncio
from typing import Any, Dict


def demo_local_analysis():
    """演示 1：纯本地分析（零外部依赖，不调用 AI）"""
    from autograph_content_sdk import (
        ContentAnalyzer,
        ReadabilityAnalyzer,
        SentimentAnalyzer,
        SensitiveWordDetector,
        SEOScorer,
        ContentStatsCalculator,
    )

    content = """
人工智能正在改变内容创作的方式。通过自然语言处理技术，
AI 可以生成高质量的文章、社交媒体帖子和产品描述。

然而，AI 生成的内容仍需要人工审核和修改，
才能确保准确性和适当性。

因此，最佳实践是结合 AI 的高效和人类的判断力。
"""

    # 基础统计
    analyzer = ContentAnalyzer()
    stats = analyzer.count_words(content)
    print(f"=== 字数统计 ===")
    print(f"  中文字符: {stats['chinese_chars']}")
    print(f"  英文单词: {stats['english_words']}")
    print(f"  总词数: {stats['total_words']}")
    print(f"  句子数: {stats['sentences']}")
    print(f"  段落数: {stats['paragraphs']}")
    print()

    # 可读性分析
    readability = ReadabilityAnalyzer()
    result = readability.analyze(content)
    print(f"=== 可读性分析 ===")
    print(f"  评分: {result['score']}/100")
    print(f"  难度: {result['level']}")
    if result["issues"]:
        for issue in result["issues"]:
            print(f"  问题: {issue}")
    print()

    # 情感分析
    sentiment = SentimentAnalyzer()
    result = sentiment.analyze(content)
    print(f"=== 情感分析 ===")
    print(f"  倾向: {result['sentiment']}")
    print(f"  分数: {result['score']}")
    print()

    # 敏感词检测
    detector = SensitiveWordDetector()
    result = detector.detect(content)
    print(f"=== 敏感词检测 ===")
    print(f"  结果: {result['risk_level']}")
    print(f"  数量: {result['count']}")
    print()

    # SEO 评分
    scorer = SEOScorer()
    result = scorer.calculate_seo_score(
        content,
        title="人工智能如何改变内容创作",
        keywords=["人工智能", "内容创作", "AI"],
    )
    print(f"=== SEO 评分 ===")
    print(f"  综合评分: {result['overall_score']}")
    print(f"  关键词密度: {result['keyword_density']}")
    print(f"  标题优化: {result['title_optimization']}")
    print(f"  内容结构: {result['content_structure']}")
    print()

    # 综合统计
    calc = ContentStatsCalculator()
    stats = calc.calculate_all_stats(
        content,
        title="人工智能如何改变内容创作",
        keywords=["人工智能", "内容创作"],
    )
    print(f"=== 综合统计 ===")
    print(f"  字数: {stats['word_count']}")
    print(f"  质量评分: {stats['quality_score']}")
    print(f"  SEO 评分: {stats['seo_score']}")


def demo_mock_adapter():
    """演示 2：使用 Mock 适配器进行离线测试"""
    from autograph_content_sdk import ContentOptimizer

    class MockAIAdapter:
        """模拟 AI 适配器，用于测试"""

        async def generate_text(self, prompt, max_tokens=2000, temperature=0.7, **kwargs):
            return {
                "content": "[AI优化后的内容]\n\n人工智能正以前所未有的方式改变着内容创作领域。通过先进的自然语言处理技术，AI能够生成高质量的长文、社交媒体帖子和产品描述。\n\n然而，AI生成的内容仍需人工审核和修改，才能确保信息的准确性和语境的恰当性。因此，最佳实践是充分发挥AI的高效性，同时结合人类的专业判断力，实现人机协作的良性循环。",
                "tokens_used": 150,
                "model": "mock",
                "provider": "mock",
                "cost": 0.0,
            }

    optimizer = ContentOptimizer(ai_adapter=MockAIAdapter())
    result = asyncio.get_event_loop().run_until_complete(
        optimizer.optimize_content(
            "人工智能改变内容创作，但仍需人工审核，因为AI可能产生错误。所以最好结合人类的判断力。",
            optimization_type="comprehensive",
        )
    )

    print(f"=== Mock 适配器测试 ===")
    print(f"  成功: {result['success']}")
    if result.get('optimized_content'):
        print(f"  优化后: {result['optimized_content'][:80]}...")
    if 'improvement' in result:
        print(f"  改进分: +{result['improvement']}")


async def demo_history_callback():
    """演示 3：使用历史记录回调"""
    from autograph_content_sdk import ContentOptimizer
    from autograph_content_sdk.adapters import QwenAdapter

    # 定义一个回调函数
    async def save_to_file(record: Dict[str, Any]) -> None:
        import json
        import os

        history_file = "optimization_history.json"
        try:
            # 读取现有记录
            if os.path.exists(history_file):
                with open(history_file, "r") as f:
                    history = json.load(f)
            else:
                history = []

            history.append(record)

            # 写回
            with open(history_file, "w") as f:
                json.dump(history, f, indent=2, ensure_ascii=False)

            print(f"  已保存到 {history_file}")
        except Exception as e:
            print(f"  保存失败: {e}")

    # 使用回调（如果配置了 API 密钥）
    qwen_key = "your_key_here"
    try:
        adapter = QwenAdapter(api_key=qwen_key, model="qwen-turbo")
        optimizer = ContentOptimizer(
            ai_adapter=adapter,
            history=save_to_file,
        )
        result = await optimizer.optimize_content(
            "这是一段测试内容",
            save_history=True,
        )
        print(f"  优化结果: {result['success']}")
    except Exception as e:
        print(f"  跳过（API 未配置）: {e}")


if __name__ == "__main__":
    print("=" * 60)
    print("Autograph Content SDK — 使用示例")
    print("=" * 60)
    print()

    demo_local_analysis()
    print()

    demo_mock_adapter()
    print()

    print("=== 历史记录回调示例 ===")
    asyncio.get_event_loop().run_until_complete(demo_history_callback())
