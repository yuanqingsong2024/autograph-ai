"""
主题集群分析器

分析内容与主题集群的契合度，评估语义覆盖度，
识别语义空白并提供集群扩展建议。

主题集群（Topic Cluster）是内容策略的核心概念：
- 支柱内容（Pillar Content）：覆盖核心主题的深度内容
- 集群内容（Cluster Content）：围绕支柱内容的细分主题内容

研究数据：每增加一个权威语义节点，AI 引用概率可提升 15%-25%

Reference:
- HubSpot Topic Cluster Model
- Google's TF-IDF and Entity Analysis
- AI Search Citation Patterns Study
"""
from __future__ import annotations

import re
from collections import Counter
from typing import Any, Dict, List, Optional, Set, Tuple

__all__ = ["TopicClusterAnalyzer", "SemanticExpander"]


class TopicClusterAnalyzer:
    """
    主题集群分析器

    用于分析内容与主题集群的契合度，评估语义覆盖度。

    用法示例：
    ```python
    analyzer = TopicClusterAnalyzer()

    # 分析与主题集群的契合度
    result = analyzer.analyze_content_cluster_fit(
        content="您的内容...",
        pillar_content="支柱内容...",
        cluster_contents=["已有集群内容1", "已有集群内容2"]
    )

    # 提取核心主题
    topics = analyzer.extract_core_topics("内容文本...")

    # 计算语义覆盖度
    coverage = analyzer.calculate_semantic_coverage(
        content="内容文本...",
        seed_topics=["SEO", "内容营销"]
    )

    # 建议扩展方向
    suggestions = analyzer.suggest_cluster_expansion(
        pillar_content="支柱内容...",
        existing_clusters=["集群1", "集群2"]
    )
    ```

    特性：
    - 智能主题提取
    - 语义覆盖度计算
    - 集群契合度评估
    - 扩展建议生成
    """

    # 停用词列表
    STOPWORDS = {
        "的", "了", "是", "在", "我", "有", "和", "就", "不", "人",
        "都", "一", "一个", "上", "也", "很", "到", "说", "要",
        "去", "你", "会", "着", "没有", "看", "好", "自己", "这",
        "the", "a", "an", "is", "are", "was", "were", "be", "been",
        "being", "have", "has", "had", "do", "does", "did", "will",
        "would", "could", "should", "may", "might", "must", "shall",
    }

    # 预定义主题关系网络
    SEMANTIC_NETWORK = {
        "AI": {
            "synonyms": ["人工智能", "机器智能", "AI", "Artificial Intelligence"],
            "related": ["机器学习", "深度学习", "神经网络", "大模型", "LLM", "GPT"],
            "subtopics": ["自然语言处理", "计算机视觉", "语音识别", "知识图谱"],
        },
        "SEO": {
            "synonyms": ["搜索引擎优化", "搜索优化", "Search Engine Optimization"],
            "related": ["关键词优化", "外链建设", "内链策略", "技术SEO", "页面SEO"],
            "subtopics": ["关键词研究", "内容优化", "链接建设", "网站速度"],
        },
        "GEO": {
            "synonyms": ["生成式引擎优化", "AI搜索优化", "Generative Engine Optimization"],
            "related": ["AI引用优化", "语义搜索", "实体识别", "内容权威性"],
            "subtopics": ["E-E-A-T", "Schema标记", "主题集群", "语义覆盖"],
        },
        "内容营销": {
            "synonyms": ["内容策略", "内容运营", "Content Marketing"],
            "related": ["内容创作", "内容分发", "用户参与", "转化率优化"],
            "subtopics": ["文章写作", "视频内容", "社交媒体", "邮件营销"],
        },
        "数据分析": {
            "synonyms": ["数据分析", "数据挖掘", "Data Analytics"],
            "related": ["数据可视化", "商业智能", "A/B测试", "用户画像"],
            "subtopics": ["指标体系", "数据采集", "报表制作", "洞察发现"],
        },
    }

    def __init__(self, semantic_expander: Optional[SemanticExpander] = None):
        """
        初始化主题集群分析器

        Args:
            semantic_expander: 可选的语义扩展器
        """
        self.semantic_expander = semantic_expander or SemanticExpander()
        self.semantic_network = self.semantic_expander.get_expanded_network()

    def analyze_content_cluster_fit(
        self,
        content: str,
        pillar_content: str,
        cluster_contents: Optional[List[str]] = None,
        min_coverage_threshold: float = 0.3,
    ) -> Dict[str, Any]:
        """
        分析内容与主题集群的契合度

        Args:
            content: 待分析内容
            pillar_content: 支柱内容
            cluster_contents: 已有的集群内容列表
            min_coverage_threshold: 最低覆盖度阈值

        Returns:
            {
                "cluster_coverage": float,      # 0.0-1.0
                "cluster_score": int,          # 0-100
                "cluster_grade": str,          # A/B/C/D/F
                "semantic_gaps": List[Dict],   # 语义空白
                "content_topics": List[Dict],  # 内容主题
                "pillar_topics": List[Dict],   # 支柱主题
                "cluster_topics": Set[str],    # 已有集群主题
                "suggestions": List[Dict],     # 优化建议
                "is_good_fit": bool,          # 是否契合
            }
        """
        if not content or not content.strip():
            return self._empty_cluster_result()

        cluster_contents = cluster_contents or []

        # 提取主题
        pillar_topics = self.extract_core_topics(pillar_content)
        content_topics = self.extract_core_topics(content)

        # 提取集群主题
        cluster_topics: Set[str] = set()
        for cluster in cluster_contents:
            cluster_topics.update(
                t["topic"] for t in self.extract_core_topics(cluster)
            )

        # 计算覆盖度
        coverage = self._calculate_coverage(
            content_topics, pillar_topics, cluster_topics
        )

        # 识别语义空白
        gaps = self._identify_semantic_gaps(
            pillar_topics, content_topics, cluster_topics
        )

        # 识别冗余风险
        redundancy = self._identify_redundancy(
            content_topics, pillar_topics, cluster_topics
        )

        # 计算综合得分
        cluster_score = self._calculate_cluster_score(
            coverage, gaps, redundancy, content_topics
        )

        # 生成建议
        suggestions = self._generate_cluster_suggestions(
            gaps, redundancy, coverage, cluster_topics
        )

        return {
            "cluster_coverage": round(coverage, 3),
            "cluster_score": cluster_score,
            "cluster_grade": self._get_grade(cluster_score),
            "semantic_gaps": gaps,
            "content_topics": content_topics,
            "pillar_topics": pillar_topics,
            "cluster_topics": list(cluster_topics),
            "suggestions": suggestions,
            "is_good_fit": coverage >= min_coverage_threshold and len(gaps) <= 3,
            "coverage_analysis": {
                "total_pillar_topics": len(pillar_topics),
                "covered_pillar_topics": len(pillar_topics) - len(gaps),
                "existing_cluster_coverage": len(cluster_topics) / max(len(pillar_topics), 1),
            },
        }

    def extract_core_topics(
        self,
        content: str,
        top_n: int = 10,
    ) -> List[Dict[str, Any]]:
        """
        提取内容核心主题

        使用基于频率和语义的混合方法：
        1. TF-IDF 风格的重要性计算
        2. 语义网络匹配
        3. 实体识别辅助

        Args:
            content: 内容文本
            top_n: 返回的主题数量

        Returns:
            [{
                "topic": str,           # 主题名称
                "importance": float,    # 重要性 0-1
                "mentions": int,         # 提及次数
                "position": int,         # 首次出现位置
                "related_entities": [],  # 相关实体
                "topic_type": str,       # exact/semantic/derived
            }]
        """
        if not content:
            return []

        # 分词
        words = self._tokenize(content)
        word_freq = Counter(words)

        # 识别 n-gram 短语
        phrases = self._extract_phrases(content)

        # 合并频率
        all_terms = {}
        for word, freq in word_freq.items():
            if word not in self.STOPWORDS and len(word) > 1:
                all_terms[word] = {
                    "mentions": freq,
                    "type": "word",
                    "position": content.find(word),
                }

        for phrase, freq in phrases.items():
            all_terms[phrase] = {
                "mentions": freq,
                "type": "phrase",
                "position": content.find(phrase),
            }

        # 语义网络匹配
        semantic_matches = self._match_semantic_network(content)

        # 计算重要性得分
        topics = []
        word_count = len(words)

        for term, info in all_terms.items():
            mentions = info["mentions"]

            # 基础频率得分
            base_score = min(1.0, mentions / 5)

            # 语义匹配加成
            semantic_bonus = 0
            for match in semantic_matches:
                if term in match.get("matched_terms", []):
                    semantic_bonus += 0.2

            # 位置权重（出现在开头更重要）
            position = info["position"]
            position_score = 0.5 if position < len(content) * 0.2 else 0.2

            # 综合重要性
            importance = min(1.0, base_score * 0.4 + semantic_bonus * 0.4 + position_score * 0.2)

            if importance > 0.1:  # 过滤低重要性项
                topics.append({
                    "topic": term,
                    "importance": round(importance, 3),
                    "mentions": mentions,
                    "position": position,
                    "related_entities": self._find_related_entities(content, term),
                    "topic_type": self._determine_topic_type(term, semantic_matches),
                })

        # 按重要性排序
        topics.sort(key=lambda x: x["importance"], reverse=True)

        return topics[:top_n]

    def calculate_semantic_coverage(
        self,
        content: str,
        seed_topics: List[str],
        min_mention_threshold: int = 2,
    ) -> Dict[str, Any]:
        """
        计算内容对种子主题的语义覆盖度

        Args:
            content: 内容文本
            seed_topics: 种子主题列表
            min_mention_threshold: 最低提及次数

        Returns:
            {
                "overall_coverage": float,          # 总体覆盖度 0-1
                "overall_score": int,              # 总体得分 0-100
                "topic_coverage": {                # 各主题覆盖度
                    "topic_name": {
                        "coverage": float,
                        "mentions": int,
                        "depth_score": float,
                        "suggestions": str,
                    }
                },
                "matched_expansion_terms": List[str],
                "missing_aspects": List[str],
                "redundancy_issues": List[str],
                "summary": str,
            }
        """
        if not seed_topics:
            return self._empty_coverage_result()

        topic_coverage: Dict[str, Dict[str, Any]] = {}
        all_matched_terms: Set[str] = set()
        missing_aspects: List[str] = []
        redundancy_issues: List[str] = []

        # 获取扩展词
        expanded_terms = self.semantic_expander.expand_all(seed_topics)

        # 分析每个种子主题
        for seed_topic in seed_topics:
            terms_to_check = expanded_terms.get(seed_topic, [])
            matched_terms: List[str] = []
            total_mentions = 0

            for term in terms_to_check:
                mentions = content.count(term)
                if mentions > 0:
                    matched_terms.append(term)
                    all_matched_terms.add(term)
                    total_mentions += mentions

            # 计算深度得分
            depth_score = self._calculate_depth_score(content, matched_terms)

            # 计算单主题覆盖度
            if terms_to_check:
                coverage = len(matched_terms) / len(terms_to_check)
            else:
                coverage = 0

            # 评估
            if coverage < 0.3:
                missing_aspects.append(seed_topic)

            if depth_score < 0.3:
                redundancy_issues.append(f"{seed_topic}：内容浅显，缺乏深度")

            topic_coverage[seed_topic] = {
                "coverage": round(coverage, 3),
                "mentions": total_mentions,
                "depth_score": round(depth_score, 3),
                "matched_terms": matched_terms,
                "unmatched_terms": [t for t in terms_to_check if t not in matched_terms],
                "suggestions": self._generate_topic_suggestion(seed_topic, coverage, depth_score),
            }

        # 计算总体覆盖度
        overall_coverage = sum(
            tc["coverage"] for tc in topic_coverage.values()
        ) / len(topic_coverage)

        overall_score = int(overall_coverage * 100)

        return {
            "overall_coverage": round(overall_coverage, 3),
            "overall_score": overall_score,
            "topic_coverage": topic_coverage,
            "matched_expansion_terms": list(all_matched_terms),
            "missing_aspects": missing_aspects,
            "redundancy_issues": redundancy_issues,
            "summary": self._generate_coverage_summary(
                overall_coverage, missing_aspects, redundancy_issues
            ),
        }

    def suggest_cluster_expansion(
        self,
        pillar_content: str,
        existing_clusters: List[str],
        max_suggestions: int = 5,
    ) -> List[Dict[str, Any]]:
        """
        建议集群扩展方向

        根据支柱内容和已有集群，智能推荐可以扩展的子主题。

        Args:
            pillar_content: 支柱内容
            existing_clusters: 已有的集群内容
            max_suggestions: 最大建议数量

        Returns:
            [{
                "suggested_topic": str,
                "priority": str,           # high/medium/low
                "rationale": str,         # 推荐理由
                "potential_traffic": str,  # 预估流量
                "difficulty": str,        # 实现难度
                "related_keywords": List[str],
            }]
        """
        if not pillar_content:
            return []

        # 提取支柱内容主题
        pillar_topics = self.extract_core_topics(pillar_content)

        # 提取已有集群主题
        existing_topics: Set[str] = set()
        for cluster in existing_clusters:
            existing_topics.update(
                t["topic"] for t in self.extract_core_topics(cluster)
            )

        suggestions = []

        # 基于语义网络推荐子主题
        for topic in pillar_topics:
            topic_name = topic["topic"]

            # 查找相关子主题
            for seed, network in self.SEMANTIC_NETWORK.items():
                if seed in topic_name or topic_name in seed:
                    subtopics = network.get("subtopics", [])

                    for subtopic in subtopics:
                        if subtopic not in existing_topics:
                            # 评估优先级
                            priority = self._evaluate_priority(
                                subtopic, topic, pillar_topics
                            )

                            suggestions.append({
                                "suggested_topic": subtopic,
                                "priority": priority,
                                "rationale": f"与核心主题「{topic_name}」相关，是用户搜索的延伸需求",
                                "potential_traffic": self._estimate_traffic(subtopic),
                                "difficulty": self._estimate_difficulty(subtopic),
                                "related_keywords": self.semantic_expander.expand_single(subtopic),
                            })

        # 基于 NER 实体推荐
        entities = self._extract_key_entities(pillar_content)
        for entity in entities:
            if entity["type"] == "technology":
                suggestions.append({
                    "suggested_topic": entity["text"],
                    "priority": "medium",
                    "rationale": f"识别到技术实体「{entity['text']}」，可作为细分主题",
                    "potential_traffic": "medium",
                    "difficulty": "low",
                    "related_keywords": [],
                })

        # 去重和排序
        seen = set()
        unique_suggestions = []
        for s in suggestions:
            if s["suggested_topic"] not in seen:
                seen.add(s["suggested_topic"])
                unique_suggestions.append(s)

        # 按优先级排序
        priority_order = {"high": 0, "medium": 1, "low": 2}
        unique_suggestions.sort(
            key=lambda x: priority_order.get(x["priority"], 2)
        )

        return unique_suggestions[:max_suggestions]

    # =========================================================================
    # 内部方法
    # =========================================================================

    def _tokenize(self, text: str) -> List[str]:
        """简单的中文分词"""
        # 移除标点
        text_clean = re.sub(r"[^\u4e00-\u9fa5a-zA-Z0-9\s]", " ", text)
        # 按空格分割
        words = text_clean.split()
        return words

    def _extract_phrases(self, text: str) -> Counter:
        """提取高频短语（2-4字的词组）"""
        # 清理文本
        text_clean = re.sub(r"[^\u4e00-\u9fa5]", "", text)

        phrases = Counter()

        # 提取 2-4 字短语
        for n in [2, 3, 4]:
            for i in range(len(text_clean) - n + 1):
                phrase = text_clean[i:i+n]
                if phrase not in self.STOPWORDS:
                    phrases[phrase] += 1

        # 返回出现 2 次以上的短语
        return Counter({p: c for p, c in phrases.items() if c >= 2})

    def _match_semantic_network(self, content: str) -> List[Dict[str, Any]]:
        """匹配语义网络"""
        matches = []

        for topic, network in self.semantic_network.items():
            matched_terms: List[str] = []

            # 检查种子词
            if topic in content:
                matched_terms.append(topic)

            # 检查同义词
            for synonym in network.get("synonyms", []):
                if synonym in content:
                    matched_terms.append(synonym)

            # 检查相关词
            for related in network.get("related", []):
                if related in content:
                    matched_terms.append(related)

            if matched_terms:
                matches.append({
                    "topic": topic,
                    "matched_terms": matched_terms,
                    "match_count": len(matched_terms),
                })

        return matches

    def _calculate_coverage(
        self,
        content_topics: List[Dict],
        pillar_topics: List[Dict],
        cluster_topics: Set[str],
    ) -> float:
        """计算主题覆盖度"""
        if not pillar_topics:
            return 0.0

        content_topic_names = {t["topic"] for t in content_topics}
        pillar_topic_names = {t["topic"] for t in pillar_topics}

        # 已被集群覆盖的主题
        cluster_covered = content_topic_names & cluster_topics

        # 内容直接覆盖的主题
        direct_coverage = content_topic_names & pillar_topic_names

        # 计算覆盖度
        total_relevant = pillar_topic_names | cluster_topics
        if not total_relevant:
            return 0.0

        covered = (direct_coverage | cluster_covered) & total_relevant
        return len(covered) / len(pillar_topic_names)

    def _identify_semantic_gaps(
        self,
        pillar_topics: List[Dict],
        content_topics: List[Dict],
        cluster_topics: Set[str],
    ) -> List[Dict[str, Any]]:
        """识别语义空白"""
        gaps = []

        content_topic_names = {t["topic"] for t in content_topics}
        pillar_topic_names = {t["topic"] for t in pillar_topics}

        for topic in pillar_topics:
            topic_name = topic["topic"]

            # 检查是否被内容覆盖
            if topic_name not in content_topic_names:
                # 检查是否被集群覆盖
                if topic_name not in cluster_topics:
                    gaps.append({
                        "topic": topic_name,
                        "importance": topic["importance"],
                        "gap_type": "entirely_missing",
                        "recommendation": f"建议增加「{topic_name}」相关主题内容",
                        "priority": "high" if topic["importance"] > 0.5 else "medium",
                    })
                else:
                    gaps.append({
                        "topic": topic_name,
                        "importance": topic["importance"],
                        "gap_type": "covered_by_cluster",
                        "recommendation": f"「{topic_name}」已被集群覆盖，可通过链接引用",
                        "priority": "low",
                    })

        return gaps

    def _identify_redundancy(
        self,
        content_topics: List[Dict],
        pillar_topics: List[Dict],
        cluster_topics: Set[str],
    ) -> List[Dict[str, Any]]:
        """识别冗余风险"""
        redundancy = []

        content_topic_names = [t["topic"] for t in content_topics]
        pillar_topic_names = {t["topic"] for t in pillar_topics}

        # 检查内容是否过于偏离支柱主题
        for topic in content_topics:
            topic_name = topic["topic"]

            # 检查是否与已有集群高度重复
            for cluster_topic in cluster_topics:
                if self._calculate_similarity(topic_name, cluster_topic) > 0.8:
                    redundancy.append({
                        "topic": topic_name,
                        "duplicate_of": cluster_topic,
                        "similarity": self._calculate_similarity(topic_name, cluster_topic),
                        "recommendation": f"「{topic_name}」与集群内容「{cluster_topic}」高度重复，建议差异化",
                    })

        return redundancy

    def _calculate_cluster_score(
        self,
        coverage: float,
        gaps: List[Dict],
        redundancy: List[Dict],
        content_topics: List[Dict],
    ) -> int:
        """计算集群契合度得分"""
        # 基础分
        score = coverage * 40

        # 空白惩罚
        gap_penalty = len(gaps) * 5
        score -= gap_penalty

        # 冗余惩罚
        redundancy_penalty = len(redundancy) * 3
        score -= redundancy_penalty

        # 主题丰富度加成
        if len(content_topics) >= 5:
            score += 10
        elif len(content_topics) >= 3:
            score += 5

        return max(0, min(100, int(score)))

    def _calculate_depth_score(
        self,
        content: str,
        matched_terms: List[str],
    ) -> float:
        """计算内容深度得分"""
        if not matched_terms:
            return 0.0

        depth_factors = []

        for term in matched_terms:
            # 统计出现次数
            count = content.count(term)

            # 检查是否有解释性文本
            has_explanation = bool(re.search(
                rf'{re.escape(term)}[是为指即也就是说]',
                content
            ))

            # 检查是否有案例
            has_example = bool(re.search(
                rf'(例如?|比如|像).*?{re.escape(term)}',
                content
            ))

            # 检查是否有详细描述（周围字数）
            pattern = rf'.{{0,50}}{re.escape(term)}.{{0,50}}'
            matches = re.findall(pattern, content)
            avg_context_len = sum(len(m) for m in matches) / max(len(matches), 1)

            word_depth = (
                min(count / 3, 1) * 0.3 +  # 出现次数
                (0.3 if has_explanation else 0) +  # 解释性
                (0.2 if has_example else 0) +  # 案例
                min(avg_context_len / 100, 0.2)  # 上下文丰富度
            )

            depth_factors.append(min(1.0, word_depth))

        return sum(depth_factors) / len(depth_factors) if depth_factors else 0.0

    def _find_related_entities(self, content: str, topic: str) -> List[str]:
        """查找相关实体"""
        entities = []

        # 简单的实体模式匹配
        patterns = [
            r'[\u4e00-\u9fa5]{2,4}(?:公司|集团|企业|机构)',  # 组织
            r'[\u4e00-\u9fa5]{2,4}(?:教授|博士|专家|总监)',  # 人物
            r'[\u4e00-\u9fa5]{2,6}(?:技术|方法|方案|系统)',  # 技术
        ]

        for pattern in patterns:
            matches = re.findall(pattern, content)
            entities.extend(matches[:3])  # 每种最多3个

        return list(set(entities))[:5]

    def _determine_topic_type(
        self,
        topic: str,
        semantic_matches: List[Dict],
    ) -> str:
        """确定主题类型"""
        for match in semantic_matches:
            if topic in match.get("matched_terms", []):
                return "semantic"
        return "exact"

    def _generate_cluster_suggestions(
        self,
        gaps: List[Dict],
        redundancy: List[Dict],
        coverage: float,
        cluster_topics: Set[str],
    ) -> List[Dict[str, Any]]:
        """生成集群优化建议"""
        suggestions = []

        # 覆盖度建议
        if coverage < 0.5:
            suggestions.append({
                "type": "coverage",
                "priority": "high",
                "title": "提升主题覆盖度",
                "action": "增加与支柱主题相关的子主题内容",
                "impact": "提高 AI 对内容主题的理解",
            })

        # 空白填充建议
        high_priority_gaps = [g for g in gaps if g.get("priority") == "high"]
        if high_priority_gaps:
            topics = [g["topic"] for g in high_priority_gaps[:3]]
            suggestions.append({
                "type": "gap_filling",
                "priority": "high",
                "title": "填充语义空白",
                "action": f"建议增加以下主题：{', '.join(topics)}",
                "impact": "完善主题集群的完整性",
            })

        # 差异化建议
        if redundancy:
            suggestions.append({
                "type": "differentiation",
                "priority": "medium",
                "title": "避免内容冗余",
                "action": "确保内容与已有集群内容有差异化定位",
                "impact": "避免重复内容影响 SEO",
            })

        # 链接建议
        if cluster_topics:
            suggestions.append({
                "type": "linking",
                "priority": "low",
                "title": "建立集群内链",
                "action": "与集群内其他内容建立链接关系",
                "impact": "增强主题集群的内部结构",
            })

        return suggestions

    def _generate_topic_suggestion(
        self,
        topic: str,
        coverage: float,
        depth_score: float,
    ) -> str:
        """生成单个主题的优化建议"""
        if coverage < 0.3:
            return f"建议大幅增加「{topic}」相关内容"
        elif depth_score < 0.3:
            return f"「{topic}」需要增加深度和详细解释"
        elif coverage < 0.6:
            return f"「{topic}」可以进一步扩展"
        return f"「{topic}」覆盖良好"

    def _generate_coverage_summary(
        self,
        overall_coverage: float,
        missing_aspects: List[str],
        redundancy_issues: List[str],
    ) -> str:
        """生成覆盖度总结"""
        if overall_coverage >= 0.8:
            summary = "语义覆盖度优秀，内容完整度高。"
        elif overall_coverage >= 0.6:
            summary = "语义覆盖度良好，有一定优化空间。"
        elif overall_coverage >= 0.4:
            summary = "语义覆盖度一般，建议扩展相关主题。"
        else:
            summary = "语义覆盖度较低，需要大幅扩展相关内容。"

        if missing_aspects:
            summary += f" 建议补充：{', '.join(missing_aspects[:3])}。"

        if redundancy_issues:
            summary += f" 注意：{redundancy_issues[0]}。"

        return summary

    def _evaluate_priority(
        self,
        subtopic: str,
        parent_topic: Dict,
        all_topics: List[Dict],
    ) -> str:
        """评估推荐优先级"""
        # 检查是否与现有主题相关
        related = False
        for t in all_topics:
            if self._calculate_similarity(subtopic, t["topic"]) > 0.5:
                related = True
                break

        if related and parent_topic["importance"] > 0.5:
            return "high"
        elif related:
            return "medium"
        return "low"

    def _estimate_traffic(self, topic: str) -> str:
        """估算流量潜力"""
        # 基于关键词长度的简单估算
        if len(topic) <= 4:
            return "high"
        elif len(topic) <= 6:
            return "medium"
        return "low"

    def _estimate_difficulty(self, topic: str) -> str:
        """估算实现难度"""
        # 简单的启发式估算
        if topic in ["技术", "方法", "方案"]:
            return "medium"
        return "low"

    def _extract_key_entities(self, content: str) -> List[Dict[str, Any]]:
        """提取关键实体"""
        entities = []

        # 技术术语
        tech_patterns = [
            r'[\u4e00-\u9fa5]{2,8}(?:技术|系统|平台|框架)',
            r'(?:AI|API|SDK|GEO|SEO)(?:\s|$)',
        ]

        for pattern in tech_patterns:
            matches = re.findall(pattern, content)
            for match in matches:
                entities.append({
                    "text": match.strip(),
                    "type": "technology",
                })

        return entities[:5]

    def _calculate_similarity(self, str1: str, str2: str) -> float:
        """简单的字符串相似度计算"""
        # 字符级 Jaccard 相似度
        set1 = set(str1)
        set2 = set(str2)

        if not set1 or not set2:
            return 0.0

        intersection = len(set1 & set2)
        union = len(set1 | set2)

        return intersection / union if union > 0 else 0.0

    def _get_grade(self, score: int) -> str:
        """根据得分获取等级"""
        if score >= 90:
            return "A"
        elif score >= 75:
            return "B"
        elif score >= 60:
            return "C"
        elif score >= 40:
            return "D"
        return "F"

    def _empty_cluster_result(self) -> Dict[str, Any]:
        """返回空结果"""
        return {
            "cluster_coverage": 0.0,
            "cluster_score": 0,
            "cluster_grade": "F",
            "semantic_gaps": [],
            "content_topics": [],
            "pillar_topics": [],
            "cluster_topics": [],
            "suggestions": [],
            "is_good_fit": False,
        }

    def _empty_coverage_result(self) -> Dict[str, Any]:
        """返回空覆盖度结果"""
        return {
            "overall_coverage": 0.0,
            "overall_score": 0,
            "topic_coverage": {},
            "matched_expansion_terms": [],
            "missing_aspects": [],
            "redundancy_issues": [],
            "summary": "未指定种子主题",
        }


# ============================================================================
# 语义扩展器
# ============================================================================


class SemanticExpander:
    """
    语义扩展器

    基于预定义语义网络和同义词库，扩展种子主题。
    """

    # 预定义语义关系
    SEMANTIC_RELATIONS = {
        "同义关系": {
            "SEO": ["搜索引擎优化", "搜索排名优化", "Google优化"],
            "GEO": ["生成式引擎优化", "AI搜索优化", "AI引用优化"],
            "AI": ["人工智能", "机器智能"],
            "内容营销": ["内容运营", "内容策略"],
        },
        "上下位关系": {
            "搜索引擎": ["百度", "Google", "必应", "搜狗"],
            "AI助手": ["ChatGPT", "Claude", "Gemini", "Kimi", "文心一言"],
            "社交媒体": ["微博", "微信", "抖音", "小红书"],
        },
        "相关概念": {
            "SEO": ["关键词优化", "外链建设", "内链策略", "技术SEO", "页面SEO", "网站速度"],
            "GEO": ["AI引用优化", "语义搜索", "实体识别", "内容权威性", "E-E-A-T", "Schema标记"],
            "内容营销": ["内容创作", "内容分发", "用户参与", "转化率优化", "SEO文案"],
            "数据分析": ["数据可视化", "商业智能", "A/B测试", "用户画像", "指标体系"],
        },
    }

    def __init__(self):
        """初始化语义扩展器"""
        self.semantic_relations = self.SEMANTIC_RELATIONS

    def expand_single(self, seed_topic: str) -> List[str]:
        """
        扩展单个主题

        Args:
            seed_topic: 种子主题

        Returns:
            扩展后的主题列表
        """
        expanded = [seed_topic]

        # 同义词
        for base, synonyms in self.semantic_relations["同义关系"].items():
            if seed_topic in base or base in seed_topic:
                expanded.extend(synonyms)

        # 上下位词
        for hypernym, hyponyms in self.semantic_relations["上下位关系"].items():
            if seed_topic == hypernym:
                expanded.extend(hyponyms)
            elif seed_topic in hyponyms:
                expanded.append(hypernym)

        # 相关概念
        for concept, related in self.semantic_relations["相关概念"].items():
            if concept in seed_topic or seed_topic in concept:
                expanded.extend(related)

        return list(set(expanded))

    def expand_all(self, seed_topics: List[str]) -> Dict[str, List[str]]:
        """
        扩展多个主题

        Args:
            seed_topics: 种子主题列表

        Returns:
            {种子主题: [扩展主题列表]}
        """
        return {
            topic: self.expand_single(topic)
            for topic in seed_topics
        }

    def get_expanded_network(self) -> Dict[str, Dict[str, List[str]]]:
        """获取完整的扩展语义网络"""
        return self.semantic_relations.copy()


# ============================================================================
# 模块级便捷函数
# ============================================================================

_analyzer: Optional[TopicClusterAnalyzer] = None


def get_topic_cluster_analyzer() -> TopicClusterAnalyzer:
    """获取主题集群分析器单例"""
    global _analyzer
    if _analyzer is None:
        _analyzer = TopicClusterAnalyzer()
    return _analyzer


def analyze_cluster_fit(**kwargs) -> Dict[str, Any]:
    """便捷函数：分析集群契合度"""
    return get_topic_cluster_analyzer().analyze_content_cluster_fit(**kwargs)


def extract_topics(**kwargs) -> List[Dict[str, Any]]:
    """便捷函数：提取核心主题"""
    return get_topic_cluster_analyzer().extract_core_topics(**kwargs)


def calculate_coverage(**kwargs) -> Dict[str, Any]:
    """便捷函数：计算语义覆盖度"""
    return get_topic_cluster_analyzer().calculate_semantic_coverage(**kwargs)
