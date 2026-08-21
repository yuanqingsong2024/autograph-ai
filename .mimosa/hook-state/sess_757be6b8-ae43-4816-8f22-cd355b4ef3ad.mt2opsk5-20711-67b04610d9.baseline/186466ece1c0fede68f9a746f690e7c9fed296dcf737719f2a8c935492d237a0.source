"""
GEO 增强模块使用示例

展示 E-E-A-T 评估器、Schema 生成器、主题集群分析器以及
GEOOptimizer 完整集成编排的使用方法。
"""
from autograph_content_sdk.analyzers.eeat_analyzer import EEATAnalyzer
from autograph_content_sdk.analyzers.schema_generator import SchemaGenerator
from autograph_content_sdk.analyzers.topic_cluster_analyzer import TopicClusterAnalyzer
from autograph_content_sdk.analyzers.authority_scorer import AuthorityScorer
from autograph_content_sdk.analyzers.timeliness_checker import TimelinessChecker
from autograph_content_sdk.analyzers.semantic_keyword_analyzer import SemanticKeywordAnalyzer
from autograph_content_sdk.analyzers.multimedia_adapter import MultimediaAdapter
from autograph_content_sdk.analyzers.competitor_analyzer import CompetitorGEOAnalyzer
from autograph_content_sdk.processors.geo_optimizer import GEOOptimizer


def demo_eeat_analyzer():
    """E-E-A-T 评估器演示"""
    print("=" * 60)
    print("E-E-A-T 评估器演示")
    print("=" * 60)

    analyzer = EEATAnalyzer()

    # 示例内容
    content = """
    我在2024年参与了多个AI项目的开发，积累了丰富的实践经验。

    通过实际测试，我发现使用GEO优化方法后，网站在AI搜索引擎中的引用率提升了35%。
    首先，我们进行了关键词研究，分析了目标用户的搜索意图。
    然后，针对性地优化了内容结构和数据引用。

    SEO是指搜索引擎优化，通过优化网站来提升搜索排名。
    根据IDC 2024年的研究报告，AI搜索市场正在快速增长。

    来源：IDC 2024年中国AI市场报告
    最后更新：2024年6月15日
    """

    # 元数据
    metadata = {
        "author": "张三",
        "organization": "阿里巴巴研究院",
        "publish_date": "2024-01-15",
        "update_date": "2024-06-15",
    }

    # 分析
    result = analyzer.analyze(content, metadata)

    # 输出结果
    print(f"\n📊 综合评分: {result['overall_score']}分 (等级: {result['grade']})")
    print(f"\n📈 四维度评分:")
    print(f"   经验性 (Experience): {result['experience']['score']}分")
    print(f"   专业性 (Expertise): {result['expertise']['score']}分")
    print(f"   权威性 (Authoritativeness): {result['authoritativeness']['score']}分")
    print(f"   可信度 (Trustworthiness): {result['trustworthiness']['score']}分")

    print(f"\n💡 优化建议:")
    for i, suggestion in enumerate(result['suggestions'][:3], 1):
        print(f"   {i}. [{suggestion['priority'].upper()}] {suggestion['title']}")
        print(f"      行动: {suggestion['action']}")

    print(f"\n📝 总结: {result['summary']}")

    return result


def demo_schema_generator():
    """Schema 生成器演示"""
    print("\n" + "=" * 60)
    print("Schema 生成器演示")
    print("=" * 60)

    generator = SchemaGenerator()

    # 1. 生成文章 Schema
    print("\n📄 1. Article Schema:")
    article_schema = generator.generate_article_schema(
        title="2024年AI搜索引擎优化完全指南",
        author="张三",
        date_published="2024-01-15",
        date_modified="2024-06-15",
        publisher={"name": "科技日报"},
        keywords=["AI", "SEO", "GEO", "内容优化"],
        word_count=3500,
    )
    print(f"   @type: {article_schema['@type']}")
    print(f"   headline: {article_schema['headline']}")
    print(f"   author: {article_schema['author']['name']}")
    print(f"   keywords: {article_schema['keywords']}")

    # 2. 生成 FAQ Schema
    print("\n❓ 2. FAQ Schema:")
    faq_schema = generator.generate_faq_schema([
        {
            "question": "什么是GEO?",
            "answer": "GEO（Generative Engine Optimization）是生成式引擎优化的缩写，是一种优化内容以提高在AI搜索引擎中引用率的策略。"
        },
        {
            "question": "GEO和SEO有什么区别?",
            "answer": "SEO针对传统搜索引擎优化，而GEO针对ChatGPT、Claude等AI助手的内容生成和引用机制。GEO更强调内容的语义深度和权威性。"
        },
        {
            "question": "如何提升内容的AI引用率?",
            "answer": "1. 增加E-E-A-T要素；2. 添加FAQ结构；3. 使用Schema标记；4. 构建主题集群；5. 引用权威数据源。"
        },
    ])
    print(f"   @type: {faq_schema['@type']}")
    print(f"   问题数量: {len(faq_schema['mainEntity'])}")
    for q in faq_schema['mainEntity']:
        print(f"   - {q['name']}")

    # 3. 生成 HowTo Schema
    print("\n📖 3. HowTo Schema:")
    howto_schema = generator.generate_howto_schema(
        title="如何优化内容以提高AI引用率",
        steps=[
            {"name": "研究关键词", "text": "分析目标AI平台常用的查询词汇，理解用户搜索意图。"},
            {"name": "结构化内容", "text": "使用标题、列表、代码块等结构化格式，提高内容可读性。"},
            {"name": "添加数据引用", "text": "引用权威数据源，添加具体数字和百分比，增强可信度。"},
            {"name": "构建FAQ结构", "text": "在内容中添加常见问题解答，这是AI最喜欢的引用格式。"},
        ],
        total_time="PT1H",
        tools=["内容分析工具", "关键词研究工具"],
        description="本指南将帮助您优化内容，提高在AI搜索引擎中的引用率。",
    )
    print(f"   @type: {howto_schema['@type']}")
    print(f"   name: {howto_schema['name']}")
    print(f"   totalTime: {howto_schema['totalTime']}")
    print(f"   步骤数量: {len(howto_schema['step'])}")

    # 4. 嵌入 HTML
    print("\n🌐 4. HTML 嵌入:")
    html = """
    <html>
    <head><title>AI SEO 指南</title></head>
    <body>
        <h1>2024年AI搜索引擎优化完全指南</h1>
        <p>本文介绍GEO和SEO的优化方法...</p>
    </body>
    </html>
    """
    result_html = generator.embed_in_html(html, [article_schema, faq_schema])
    script_count = result_html.count('application/ld+json')
    print(f"   嵌入的 Schema 数量: {script_count}")

    # 5. 验证 Schema
    print("\n✅ 5. Schema 验证:")
    valid_result = generator.validate_schema(article_schema)
    print(f"   Article Schema 验证: {'通过' if valid_result['valid'] else '失败'}")
    if valid_result['warnings']:
        print(f"   警告: {valid_result['warnings']}")

    return article_schema, faq_schema, howto_schema


def demo_topic_cluster_analyzer():
    """主题集群分析器演示"""
    print("\n" + "=" * 60)
    print("主题集群分析器演示")
    print("=" * 60)

    analyzer = TopicClusterAnalyzer()

    # 支柱内容
    pillar_content = """
    SEO（搜索引擎优化）是网站推广的核心策略。主要包括以下几个方面：

    1. 关键词优化：选择合适的关键词并合理布局
    2. 内容优化：创建高质量、原创性的内容
    3. 技术SEO：优化网站速度、移动端适配等技术因素
    4. 外链建设：获取高质量的外部链接

    通过系统性的SEO优化，可以提升网站在搜索引擎中的排名，获得更多有机流量。
    """

    # 待评估内容
    content = """
    关键词研究是SEO的第一步。需要分析目标关键词的搜索量、竞争度和相关性。
    使用专业的关键词研究工具，如Ahrefs、SEMrush等，可以高效完成关键词分析。

    内容质量是SEO的核心。高质量内容应该具备以下特点：
    - 原创性强，避免抄袭
    - 信息丰富，有实际价值
    - 结构清晰，易于阅读
    - 包含相关关键词，自然融入
    """

    # 已有集群
    existing_clusters = [
        "外链建设完全指南：如何获取高质量外链",
        "技术SEO优化清单：网站速度与性能优化",
    ]

    # 1. 分析集群契合度
    print("\n📊 1. 集群契合度分析:")
    fit_result = analyzer.analyze_content_cluster_fit(
        content=content,
        pillar_content=pillar_content,
        cluster_contents=existing_clusters,
    )
    print(f"   覆盖度: {fit_result['cluster_coverage']:.1%}")
    print(f"   集群得分: {fit_result['cluster_score']}分 (等级: {fit_result['cluster_grade']})")
    print(f"   是否契合: {'是' if fit_result['is_good_fit'] else '否'}")

    if fit_result['semantic_gaps']:
        print(f"   语义空白 ({len(fit_result['semantic_gaps'])}):")
        for gap in fit_result['semantic_gaps'][:3]:
            print(f"   - {gap['topic']} ({gap['gap_type']})")

    # 2. 提取核心主题
    print("\n🏷️ 2. 核心主题提取:")
    topics = analyzer.extract_core_topics(content, top_n=5)
    print(f"   提取到 {len(topics)} 个主题:")
    for t in topics[:5]:
        print(f"   - {t['topic']}: 重要性 {t['importance']:.2f}, 提及 {t['mentions']} 次")

    # 3. 计算语义覆盖度
    print("\n📈 3. 语义覆盖度计算:")
    coverage = analyzer.calculate_semantic_coverage(
        content=content,
        seed_topics=["SEO", "内容营销"],
    )
    print(f"   总体覆盖度: {coverage['overall_coverage']:.1%}")
    print(f"   总体得分: {coverage['overall_score']}分")
    print(f"   缺失方面: {', '.join(coverage['missing_aspects']) if coverage['missing_aspects'] else '无'}")

    # 4. 建议扩展方向
    print("\n💡 4. 集群扩展建议:")
    suggestions = analyzer.suggest_cluster_expansion(
        pillar_content=pillar_content,
        existing_clusters=existing_clusters,
        max_suggestions=3,
    )
    for i, s in enumerate(suggestions, 1):
        print(f"   {i}. [{s['priority'].upper()}] {s['suggested_topic']}")
        print(f"      理由: {s['rationale']}")
        print(f"      预估流量: {s['potential_traffic']}")

    return fit_result, topics, coverage, suggestions


def demo_geo_optimizer_integration():
    """GEOOptimizer 完整集成演示"""
    print("\n" + "=" * 60)
    print("GEOOptimizer 完整集成演示（增强分析器编排）")
    print("=" * 60)

    # 示例内容：包含丰富 GEO 要素
    content = """
    我在2024年参与了多个AI项目的开发，积累了丰富的实践经验。

    通过实际测试，我发现使用GEO优化方法后，网站在AI搜索引擎中的引用率提升了35%。
    首先，我们进行了关键词研究，分析了目标用户的搜索意图。
    然后，针对性地优化了内容结构和数据引用。

    SEO是指搜索引擎优化，通过优化网站来提升搜索排名。
    根据IDC 2024年的研究报告，AI搜索市场正在快速增长。
    Gartner预测，到2025年将有60%的企业使用AI搜索优化。

    来源：IDC 2024年中国AI市场报告
    最后更新：2024年6月15日

    <h2>什么是GEO?</h2>
    <p>GEO（Generative Engine Optimization）是生成式引擎优化的缩写...</p>

    <h2>GEO优化技巧</h2>
    <p>以下是一些关键的GEO优化技巧：</p>
    <ul>
        <li>使用FAQ结构</li>
        <li>添加Schema标记</li>
        <li>引用权威数据源</li>
    </ul>

    <img src="seo-chart.png" alt="SEO优化效果图表" />
    """

    title = "2024年GEO完全指南：AI搜索引擎优化实战"
    target_platform = "doubao"

    # 1. 纯本地优化（启用增强分析器）
    print("\n🔍 纯本地优化（enable_enhancement=True）...")
    optimizer = GEOOptimizer(enable_enhancement=True)
    result = optimizer.optimize(content, title=title, target_platform=target_platform)

    print(f"\n📊 得分变化: {result['original_score']} → {result['optimized_score']} (+{result['improvement']})")
    print(f"   增强分析模块:")
    enhancement = result.get("enhancement", {})
    if enhancement.get("eeat"):
        e = enhancement["eeat"]
        print(f"   - E-E-A-T: {e.get('overall_score', 'N/A')}分 (等级 {e.get('grade', 'N/A')})")
    if enhancement.get("schema"):
        s = enhancement["schema"]
        print(f"   - Schema: {s.get('suggestions', []) and len(s.get('suggestions', []))} 条建议")
    if enhancement.get("authority"):
        a = enhancement["authority"]
        print(f"   - 权威性: {a.get('overall_score', 'N/A')}分 (等级 {a.get('grade', 'N/A')})")
    if enhancement.get("timeliness"):
        t = enhancement["timeliness"]
        print(f"   - 时效性: {t.get('status', 'N/A')} ({t.get('score', 'N/A')}分)")
    if enhancement.get("multimedia"):
        m = enhancement["multimedia"]
        print(f"   - 多媒体: {m.get('overall_score', 'N/A')}分")

    print(f"\n📋 优化建议（共 {len(result['suggestions'])} 条，前 5 条）:")
    for i, s in enumerate(result["suggestions"][:5], 1):
        print(f"   {i}. [{s['priority'].upper()}] {s['category']} - {s['title']}")

    # 2. 关闭增强分析器（性能优先场景）
    print("\n⚡ 关闭增强分析器（enable_enhancement=False）...")
    optimizer_fast = GEOOptimizer(enable_enhancement=False)
    result_fast = optimizer_fast.optimize(content, title=title)
    print(f"   得分: {result_fast['original_score']} → {result_fast['optimized_score']} (+{result_fast['improvement']})")
    print(f"   建议条数: {len(result_fast['suggestions'])}")
    print(f"   enhancement: {result_fast.get('enhancement', '（空）')}")

    # 3. 带 HTML 内容（多媒体分析）
    html_content = """
    <html><body>
        <h1>SEO优化指南</h1>
        <img src="chart.png" alt="效果对比图" />
        <img src="photo.jpg" alt="" />
        <video src="tutorial.mp4"></video>
        <p>内容正文...</p>
    </body></html>
    """
    optimizer_html = GEOOptimizer(enable_enhancement=True)
    result_html = optimizer_html.optimize(html_content)
    mm = result_html.get("enhancement", {}).get("multimedia", {})
    if mm:
        print(f"\n🖼️  HTML 多媒体分析:")
        print(f"   图片得分: {mm.get('image_score', 'N/A')}")
        print(f"   视频得分: {mm.get('video_score', 'N/A')}")
        print(f"   结构得分: {mm.get('structure_score', 'N/A')}")
        print(f"   综合得分: {mm.get('overall_score', 'N/A')}")

    return result


def demo_authority_scorer():
    """权威性评分器演示"""
    print("\n" + "=" * 60)
    print("权威性评分器演示")
    print("=" * 60)

    scorer = AuthorityScorer()

    content = """
    根据Gartner的研究报告，AI市场将持续增长。
    麦肯锡的分析表明，数字化转型已成为企业核心竞争力。
    中国信通院数据显示，2024年中国云计算市场规模达4800亿元。
    IDC预测，到2025年将有60%的企业使用AI技术。
    """

    metadata = {"organization": "阿里巴巴研究院"}
    result = scorer.analyze_authority(content, metadata)

    print(f"\n📊 权威性评分: {result['overall_score']}分 (等级: {result['grade']})")
    print(f"\n📚 检测到的来源 ({len(result['sources'])}):")
    for s in result["sources"][:5]:
        print(f"   - [{s['source_type']}] {s['text'][:40]}... (权威级别: {s['authority_level']})")

    print(f"\n📈 来源分布:")
    for t, cnt in result.get("source_distribution", {}).items():
        print(f"   {t}: {cnt} 个")

    print(f"\n💡 建议:")
    for r in result["recommendations"][:3]:
        print(f"   - {r.get('action', r)}")


def demo_timeliness_checker():
    """时效性检测器演示"""
    print("\n" + "=" * 60)
    print("时效性检测器演示")
    print("=" * 60)

    checker = TimelinessChecker()

    # 示例内容：包含时间敏感信息
    content = """
    2023年ChatGPT发布后，AI搜索市场格局发生了巨大变化。
    2024年6月，Google发布了最新的搜索算法更新。
    根据2024年Q1的数据，AI搜索使用率同比增长了40%。
    SEO最佳实践在过去5年中没有本质变化。
    """

    result = checker.check_timeliness(content)

    print(f"\n⏰ 时效性状态: {result['status']}")
    print(f"   得分: {result['score']}分")
    print(f"\n📅 检测到的时间引用:")
    for d in result.get("dated_references", [])[:5]:
        print(f"   - {d.get('date', d.get('text', str(d))[:20])} (年龄: {d.get('age_years', 'N/A')}年, 问题级别: {d.get('issue_level', 'N/A')})")

    print(f"\n💡 更新建议:")
    for s in result.get("update_suggestions", [])[:3]:
        print(f"   - {s.get('suggestion', s) if isinstance(s, dict) else s}")


def demo_semantic_keyword_analyzer():
    """语义关键词分析器演示"""
    print("\n" + "=" * 60)
    print("语义关键词分析器演示")
    print("=" * 60)

    analyzer = SemanticKeywordAnalyzer()

    content = """
    SEO优化是提升网站排名的核心策略。通过关键词研究和内容优化，
    可以提高搜索引擎收录效果。内容营销和社交媒体推广也是重要的流量来源。
    数据分析帮助我们了解用户行为和转化路径。
    """

    result = analyzer.analyze_semantic_coverage(
        content=content,
        seed_keyword="SEO",
        target_platform="doubao",
    )

    print(f"\n🔍 种子关键词: {result['seed_keyword']}")
    print(f"   语义覆盖度: {result['semantic_coverage']:.1%}")
    print(f"   总体得分: {result['overall_score']}分")

    print(f"\n✅ 已覆盖的语义方面:")
    for a in result.get("covered_aspects", [])[:5]:
        aspect = a if isinstance(a, str) else a.get("aspect", str(a))
        print(f"   - {aspect}")

    print(f"\n⚠️  语义空白:")
    for g in result.get("semantic_gaps", [])[:5]:
        gap = g if isinstance(g, str) else g.get("aspect", str(g))
        print(f"   - {gap}")

    print(f"\n⚡ 过度优化风险:")
    for r in result.get("over_optimization_risks", []):
        msg = r.get("message", str(r)) if isinstance(r, dict) else r
        print(f"   - {msg}")


def demo_multimedia_adapter():
    """多媒体适配分析器演示"""
    print("\n" + "=" * 60)
    print("多媒体适配分析器演示")
    print("=" * 60)

    adapter = MultimediaAdapter()

    html_content = """
    <html>
    <body>
        <h1>SEO优化完整指南</h1>
        <p>这是文章正文内容...</p>

        <h2>效果数据</h2>
        <img src="chart.jpg" alt="2024年SEO效果对比图" />
        <img src="graph.png" alt="流量增长趋势" />
        <img src="decorative.jpg" alt="" />
        <img src="logo.png" />

        <h2>视频教程</h2>
        <video src="seo-tutorial.mp4">
            <track kind="captions" src="captions.vtt" />
        </video>
    </body>
    </html>
    """

    result = adapter.analyze_html_multimedia(html_content)

    print(f"\n🖼️  图片分析:")
    img = result.get("image_analysis", {})
    print(f"   图片得分: {img.get('score', 'N/A')}/100")
    print(f"   有描述图片: {img.get('described_images', 0)}/{img.get('total_images', 0)}")
    print(f"   Alt 文本质量: {img.get('alt_quality_score', 'N/A')}/100")

    if img.get("images"):
        print(f"   图片详情:")
        for im in img.get("images", [])[:3]:
            print(f"     - src={im['src'][:30]}... | alt='{im['alt']}' | quality={im['quality_score']}")

    print(f"\n🎬 视频分析:")
    vid = result.get("video_analysis", {})
    print(f"   视频得分: {vid.get('score', 'N/A')}/100")
    print(f"   有字幕: {'是' if vid.get('has_captions') else '否'}")
    print(f"   有描述: {'是' if vid.get('has_description') else '否'}")

    print(f"\n📊 综合得分: {result.get('overall_score', 'N/A')}/100")

    print(f"\n💡 优化建议:")
    for s in result.get("suggestions", [])[:5]:
        print(f"   [{s['priority'].upper()}] {s['title']}: {s['action']}")


def demo_competitor_analyzer():
    """竞品 GEO 对比分析器演示"""
    print("\n" + "=" * 60)
    print("竞品 GEO 对比分析器演示")
    print("=" * 60)

    analyzer = CompetitorGEOAnalyzer()

    # 我方内容
    my_content = """
    我在2024年参与了AI项目开发，积累了丰富经验。
    根据IDC报告，AI市场将持续增长。
    SEO优化需要持续投入和优化。
    """

    # 竞品内容
    competitors = {
        "竞品A": """
        2024年AI市场研究报告显示，AI搜索优化已成为企业核心竞争力。
        根据Gartner、IDC、麦肯锡等权威机构的数据，数字化转型市场年增长率达35%。
        麦肯锡分析表明，SEO与GEO的结合是未来趋势。
        """,
        "竞品B": """
        SEO优化技巧分享。本指南介绍如何提升网站排名。
        包括关键词研究、内容优化、技术SEO等方面。
        """,
    }

    result = analyzer.compare_with_competitors(
        content=my_content,
        competitor_contents=competitors,
        target_platform="doubao",
    )

    print(f"\n🏆 总体对比结果:")
    comp = result.get("overall_comparison", {})
    print(f"   排名: {comp.get('ranking', 'N/A')}/{comp.get('total_competitors', 0) + 1}")
    print(f"   自身得分: {comp.get('your_score', 'N/A')}")
    print(f"   竞品平均: {comp.get('avg_competitor_score', 'N/A')}")

    print(f"\n📊 各维度对比:")
    for metric, data in result.get("metric_comparisons", {}).items():
        my_score = data.get("my_score", 0) if isinstance(data, dict) else 0
        best_score = 0
        if isinstance(data, dict):
            best_comp = data.get("best_competitor", {})
            best_score = best_comp.get("score", 0) if isinstance(best_comp, dict) else 0
        winner = data.get("winner", "unknown") if isinstance(data, dict) else "unknown"
        print(f"   {metric}: {my_score} vs {best_score} (胜者: {winner})")

    print(f"\n✅ 我方优势:")
    for adv in result.get("advantages", [])[:3]:
        if isinstance(adv, dict):
            print(f"   - {adv.get('metric', adv)}: +{adv.get('gap', 0)}分")
        else:
            print(f"   - {adv}")

    print(f"\n⚠️  改进优先级:")
    for p in result.get("improvement_priorities", [])[:3]:
        if isinstance(p, dict):
            print(f"   {p.get('metric', '?')}: {p.get('priority', '').upper()} - {p.get('title', '')}")
        else:
            print(f"   - {p}")


def demo_integration():
    """集成演示"""
    print("\n" + "=" * 60)
    print("集成演示：完整 GEO 优化分析")
    print("=" * 60)

    eeat = EEATAnalyzer()
    schema_gen = SchemaGenerator()
    cluster = TopicClusterAnalyzer()

    # 示例内容
    content = """
    我在2024年参与了多个AI项目的开发，积累了丰富的实践经验。

    通过实际测试，我发现使用GEO优化方法后，网站在AI搜索引擎中的引用率提升了35%。
    首先，我们进行了关键词研究，分析了目标用户的搜索意图。

    SEO是指搜索引擎优化，通过优化网站来提升搜索排名。
    根据IDC 2024年的研究报告，AI搜索市场正在快速增长。

    来源：IDC 2024年中国AI市场报告
    """

    pillar = """
    SEO搜索引擎优化是网站推广的核心策略。
    主要包括关键词优化、内容优化、技术SEO等方面。
    """

    print("\n📝 内容分析...")

    # 1. E-E-A-T 分析
    eeat_result = eeat.analyze(content, {"author": "张三"})
    print(f"\n✅ E-E-A-T 评分: {eeat_result['overall_score']}分 ({eeat_result['grade']})")

    # 2. Schema 建议
    article_schema = schema_gen.generate_article_schema(
        title="GEO优化指南",
        author="张三",
        date_published="2024-01-15",
    )
    faq_schema = schema_gen.generate_faq_schema([
        {"question": "什么是GEO?", "answer": "GEO是生成式引擎优化..."},
    ])
    print(f"✅ Schema 生成: Article + FAQ")

    # 3. 主题集群分析
    cluster_result = cluster.analyze_content_cluster_fit(
        content=content,
        pillar_content=pillar,
    )
    print(f"✅ 集群分析: 覆盖度 {cluster_result['cluster_coverage']:.1%}")

    # 4. 综合建议
    print("\n" + "-" * 40)
    print("📋 优化建议汇总:")
    print("-" * 40)

    all_suggestions = []

    # E-E-A-T 建议
    for s in eeat_result['suggestions'][:2]:
        all_suggestions.append(s)

    # 集群建议
    for s in cluster_result['suggestions'][:2]:
        all_suggestions.append(s)

    for i, s in enumerate(all_suggestions[:5], 1):
        print(f"{i}. [{s.get('priority', 'medium').upper()}] {s.get('title', '建议')}")
        print(f"   {s.get('action', s.get('message', ''))}")

    print("\n" + "=" * 60)
    print("演示完成！")
    print("=" * 60)


if __name__ == "__main__":
    # 运行所有演示
    demo_eeat_analyzer()
    demo_schema_generator()
    demo_topic_cluster_analyzer()
    demo_geo_optimizer_integration()
    demo_authority_scorer()
    demo_timeliness_checker()
    demo_semantic_keyword_analyzer()
    demo_multimedia_adapter()
    demo_competitor_analyzer()
    demo_integration()
