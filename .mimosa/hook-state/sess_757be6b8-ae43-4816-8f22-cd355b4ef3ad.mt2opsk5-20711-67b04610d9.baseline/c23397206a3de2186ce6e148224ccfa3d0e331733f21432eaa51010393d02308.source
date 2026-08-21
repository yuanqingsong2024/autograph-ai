"""
E-E-A-T 评估器

评估内容的 Experience（经验性）、Expertise（专业性）、
Authoritativeness（权威性）、Trustworthiness（可信度）。

E-E-A-T 是 Google 搜索质量评估的核心框架，也是 AI 搜索引擎
评估内容价值的重要指标。

Reference:
- Google Search Quality Rater Guidelines
- https://developers.google.com/search/docs/fundamentals/creating-helpful-content
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Set, Tuple

__all__ = ["EEATAnalyzer"]


class EEATAnalyzer:
    """
    E-E-A-T 评估器

    用于评估内容在 Experience、Expertise、Authoritativeness、
    Trustworthiness 四个维度的表现。

    用法示例：
    ```python
    analyzer = EEATAnalyzer()

    # 基础分析
    result = analyzer.analyze("内容文本...")

    # 带元数据分析（更准确）
    result = analyzer.analyze(
        content="内容文本...",
        metadata={
            "author": "张三",
            "publish_date": "2024-01-15",
            "organization": "XX公司",
        }
    )
    ```

    评分维度：
    - Experience（经验性）：内容是否包含真实实践经验
    - Expertise（专业性）：内容是否展现领域专业知识
    - Authoritativeness（权威性）：内容是否有权威来源支持
    - Trustworthiness（可信度）：内容是否值得信赖
    """

    # E-E-A-T 各维度权重
    DIMENSION_WEIGHTS = {
        "experience": 0.25,
        "expertise": 0.25,
        "authoritativeness": 0.25,
        "trustworthiness": 0.25,
    }

    # 最低评分阈值
    MIN_SCORE_THRESHOLD = 60

    def __init__(self):
        """初始化 E-E-A-T 分析器"""
        self.patterns = self._init_detection_patterns()
        self.authority_sources = self._init_authority_sources()

    def analyze(
        self,
        content: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        综合 E-E-A-T 分析

        Args:
            content: 内容文本
            metadata: 可选元数据 {
                "author": str,           # 作者姓名
                "author_bio": str,       # 作者简介
                "publish_date": str,     # 发布日期 (YYYY-MM-DD)
                "update_date": str,      # 更新日期 (YYYY-MM-DD)
                "organization": str,     # 所属机构
                "organization_info": str,# 机构信息
                "url": str,              # 内容链接
                "content_type": str,     # 内容类型
            }

        Returns:
            {
                "experience": {
                    "score": int,        # 0-100
                    "level": str,        # excellent/good/moderate/poor
                    "evidence": List[Dict],
                    "suggestions": List[Dict],
                },
                "expertise": {...},
                "authoritativeness": {...},
                "trustworthiness": {...},
                "overall_score": int,
                "grade": str,
                "summary": str,
            }
        """
        if not content or not content.strip():
            return self._empty_result()

        metadata = metadata or {}

        # 分维度分析
        experience = self.analyze_experience(content)
        expertise = self.analyze_expertise(content)
        authoritativeness = self.analyze_authoritativeness(content, metadata)
        trustworthiness = self.analyze_trustworthiness(content, metadata)

        # 计算综合得分
        overall_score = int(
            experience["score"] * self.DIMENSION_WEIGHTS["experience"]
            + expertise["score"] * self.DIMENSION_WEIGHTS["expertise"]
            + authoritativeness["score"] * self.DIMENSION_WEIGHTS["authoritativeness"]
            + trustworthiness["score"] * self.DIMENSION_WEIGHTS["trustworthiness"]
        )

        # 生成总体建议
        suggestions = self._generate_combined_suggestions({
            "experience": experience,
            "expertise": expertise,
            "authoritativeness": authoritativeness,
            "trustworthiness": trustworthiness,
        })

        # 生成总结
        summary = self._generate_summary(
            overall_score,
            experience,
            expertise,
            authoritativeness,
            trustworthiness
        )

        return {
            "experience": experience,
            "expertise": expertise,
            "authoritativeness": authoritativeness,
            "trustworthiness": trustworthiness,
            "overall_score": overall_score,
            "grade": self._get_grade(overall_score),
            "suggestions": suggestions,
            "summary": summary,
        }

    # -------------------------------------------------------------------------
    # Experience（经验性）分析
    # -------------------------------------------------------------------------

    def analyze_experience(self, content: str) -> Dict[str, Any]:
        """
        分析内容的经验性（Experience）

        经验性指标评估内容是否包含真实的实践经验、个人经历、
        具体场景描述等。

        评估规则：
        - 第一人称实践描述（25%）
        - 具体场景细节（25%）
        - 结果数据呈现（25%）
        - 过程细节描述（25%）
        """
        score = 0
        evidence: List[Dict[str, Any]] = []
        issues: List[str] = []

        # 1. 第一人称实践描述检测
        first_person_score, first_person_evidence = self._detect_first_person_experience(content)
        score += first_person_score * 0.25
        evidence.extend(first_person_evidence)

        # 2. 具体场景细节检测
        scene_score, scene_evidence = self._detect_specific_scenes(content)
        score += scene_score * 0.25
        evidence.extend(scene_evidence)

        # 3. 结果数据呈现检测
        result_score, result_evidence = self._detect_result_data(content)
        score += result_score * 0.25
        evidence.extend(result_evidence)

        # 4. 过程细节描述检测
        process_score, process_evidence = self._detect_process_details(content)
        score += process_score * 0.25
        evidence.extend(process_evidence)

        # 生成问题列表
        if first_person_score < 30:
            issues.append("缺少第一人称实践经验描述")
        if scene_score < 30:
            issues.append("缺少具体的时间、地点、人物等场景细节")
        if result_score < 30:
            issues.append("缺少具体的数值结果或数据")
        if process_score < 30:
            issues.append("缺少详细的操作步骤或过程描述")

        # 确定等级
        level = self._get_level(score)

        return {
            "score": min(100, int(score)),
            "level": level,
            "evidence": evidence,
            "issues": issues,
            "suggestions": self._generate_experience_suggestions(
                first_person_score, scene_score, result_score, process_score
            ),
            "breakdown": {
                "first_person": {"score": first_person_score, "weight": 0.25},
                "scene_details": {"score": scene_score, "weight": 0.25},
                "result_data": {"score": result_score, "weight": 0.25},
                "process_details": {"score": process_score, "weight": 0.25},
            },
        }

    def _detect_first_person_experience(self, content: str) -> Tuple[int, List[Dict]]:
        """检测第一人称实践经验"""
        patterns = [
            (r"我(曾经|曾|经|在|做|使用|尝试|实践|测试|调研|分析)", "personal_practice"),
            (r"我们(曾经|曾|经|在|做|使用|尝试|实践|测试)", "team_practice"),
            (r"亲自(体验|实践|操作|尝试|验证)", "direct_experience"),
            (r"亲身体验", "direct_experience"),
            (r"实际操作", "practical_operation"),
            (r"亲手(制作|实践|测试)", "hands_on"),
            (r"经过.*?次(测试|尝试|实践|实验)", "repeated_practice"),
            (r"从.*?年到.*?年", "time_span"),
            (r"参与(了)?(过)?", "participation"),
            (r"负责(了)?(过)?", "responsibility"),
            (r"独立(完成|制作|开发)", "independent_work"),
            (r"团队(合作|协作|完成)", "teamwork"),
        ]

        evidence = []
        matched_count = 0

        for pattern, experience_type in patterns:
            matches = list(re.finditer(pattern, content))
            for match in matches:
                matched_count += 1
                start = max(0, match.start() - 20)
                end = min(len(content), match.end() + 30)
                context = content[start:end]

                evidence.append({
                    "type": experience_type,
                    "text": context.strip(),
                    "position": match.start(),
                    "matched": match.group(0),
                })

        # 计算得分
        if matched_count == 0:
            score = 20
        elif matched_count <= 2:
            score = 50
        elif matched_count <= 5:
            score = 75
        else:
            score = 100

        return score, evidence

    def _detect_specific_scenes(self, content: str) -> Tuple[int, List[Dict]]:
        """检测具体场景细节"""
        patterns = [
            # 时间细节
            (r"\d{4}年\d{1,2}月\d{0,2}日?", "date_specific"),
            (r"(去年|今年|明年|上半年|下半年|\d{4})", "time_reference"),
            (r"(周一|周二|周三|周四|周五|周六|周日)", "weekday"),
            # 地点细节
            (r"在(北京|上海|深圳|广州|杭州|成都|武汉|西安)", "city_location"),
            (r"(公司|企业|总部|分部|办公室|实验室|工厂)", "workplace"),
            (r"(会议室|教室|工厂|车间|门店)", "specific_location"),
            # 人物细节
            (r"(CEO|CTO|CFO|总监|经理|工程师|设计师|研究员)", "role_reference"),
            (r"(张总|李总|王工|陈经理)", "named_person"),
            # 数字细节
            (r"\d+(人|个|家|名)", "quantity_detail"),
            (r"(第一次|第二次|第三次|首次|末次)", "sequence_detail"),
        ]

        evidence = []
        matched_types: Set[str] = set()

        for pattern, detail_type in patterns:
            matches = list(re.finditer(pattern, content))
            for match in matches:
                evidence.append({
                    "type": detail_type,
                    "text": match.group(0),
                    "position": match.start(),
                })
                matched_types.add(detail_type)

        # 计算得分（基于类型覆盖）
        type_coverage = len(matched_types) / len(patterns) if patterns else 0
        evidence_bonus = min(30, len(evidence) * 3)
        score = int(type_coverage * 70 + evidence_bonus)

        return min(100, score), evidence

    def _detect_result_data(self, content: str) -> Tuple[int, List[Dict]]:
        """检测结果数据呈现"""
        patterns = [
            # 百分比数据
            (r"\d+(\.\d+)?%", "percentage"),
            # 大数字
            (r"\d+(万|亿|千)", "large_number"),
            # 增长/下降
            (r"(增长|下降|提升|减少|提高|降低)\d+", "change_data"),
            # 效果描述
            (r"(效率|效果|质量|性能|满意度)(提升|提高|改善)", "improvement"),
            # 前后对比
            (r"从.*?到.*?", "before_after"),
        ]

        evidence = []
        matched_count = 0

        for pattern, data_type in patterns:
            matches = list(re.finditer(pattern, content))
            for match in matches:
                matched_count += 1
                start = max(0, match.start() - 10)
                end = min(len(content), match.end() + 20)
                context = content[start:end]

                evidence.append({
                    "type": data_type,
                    "text": context.strip(),
                    "position": match.start(),
                })

        # 计算得分
        if matched_count == 0:
            score = 20
        elif matched_count <= 2:
            score = 50
        elif matched_count <= 5:
            score = 75
        else:
            score = 100

        return score, evidence

    def _detect_process_details(self, content: str) -> Tuple[int, List[Dict]]:
        """检测过程细节描述"""
        patterns = [
            # 步骤描述
            (r"(首先|第一步|第一步是)", "step_start"),
            (r"(然后|接下来|第二步|第二步是)", "step_middle"),
            (r"(最后|最终|第三步|第三步是)", "step_end"),
            # 过程关键词
            (r"(经过|通过|采用|使用|运用)", "process_method"),
            # 注意事项
            (r"(注意|需要|必须|应当)", "requirement"),
            # 具体参数
            (r"(温度|时间|速度|频率|次数)", "technical_param"),
        ]

        evidence = []
        matched_count = 0

        for pattern, detail_type in patterns:
            matches = list(re.finditer(pattern, content))
            for match in matches:
                matched_count += 1
                evidence.append({
                    "type": detail_type,
                    "text": match.group(0),
                    "position": match.start(),
                })

        # 计算得分
        if matched_count == 0:
            score = 20
        elif matched_count <= 3:
            score = 50
        elif matched_count <= 7:
            score = 75
        else:
            score = 100

        return score, evidence

    def _generate_experience_suggestions(
        self,
        first_person_score: int,
        scene_score: int,
        result_score: int,
        process_score: int
    ) -> List[Dict[str, Any]]:
        """生成经验性优化建议"""
        suggestions = []

        if first_person_score < 50:
            suggestions.append({
                "dimension": "experience",
                "priority": "high",
                "title": "增加第一人称实践经验",
                "action": "在内容中加入您的亲身经历或实践经验",
                "example": "我在2024年对10家企业进行了调研，发现...",
                "impact": "提升内容的真实感和可信度",
            })

        if scene_score < 50:
            suggestions.append({
                "dimension": "experience",
                "priority": "high",
                "title": "丰富场景细节",
                "action": "添加具体的时间、地点、人物等细节",
                "example": "在杭州阿里巴巴总部的技术大会上，我注意到...",
                "impact": "帮助 AI 更准确地理解和引用内容",
            })

        if result_score < 50:
            suggestions.append({
                "dimension": "experience",
                "priority": "medium",
                "title": "添加具体数据",
                "action": "用具体数字展示实践结果",
                "example": "通过这种方法，效率提升了 35%，成本降低了 20%",
                "impact": "数据能让 AI 更倾向于引用您的内容",
            })

        if process_score < 50:
            suggestions.append({
                "dimension": "experience",
                "priority": "medium",
                "title": "详细描述操作过程",
                "action": "说明具体的步骤、方法和注意事项",
                "example": "首先，打开设置菜单；然后，找到高级选项；最后，勾选启用",
                "impact": "详细步骤是 AI 最常引用的内容类型",
            })

        return suggestions

    # -------------------------------------------------------------------------
    # Expertise（专业性）分析
    # -------------------------------------------------------------------------

    def analyze_expertise(self, content: str) -> Dict[str, Any]:
        """
        分析内容的专业性（Expertise）

        专业性指标评估内容是否展现领域专业知识。

        评估规则：
        - 专业术语密度（30%）
        - 概念解释完整性（25%）
        - 逻辑推理深度（25%）
        - 引用学术来源（20%）
        """
        score = 0
        evidence: List[Dict[str, Any]] = []

        # 1. 专业术语密度检测
        term_score, term_evidence = self._detect_technical_terms(content)
        score += term_score * 0.30
        evidence.extend(term_evidence)

        # 2. 概念解释完整性检测
        definition_score, definition_evidence = self._detect_definitions(content)
        score += definition_score * 0.25
        evidence.extend(definition_evidence)

        # 3. 逻辑推理深度检测
        logic_score, logic_evidence = self._detect_logical_reasoning(content)
        score += logic_score * 0.25
        evidence.extend(logic_evidence)

        # 4. 学术来源引用检测
        academic_score, academic_evidence = self._detect_academic_references(content)
        score += academic_score * 0.20
        evidence.extend(academic_evidence)

        # 生成问题列表
        issues = []
        if term_score < 40:
            issues.append("专业术语密度不足")
        if definition_score < 40:
            issues.append("缺少专业概念的定义和解释")
        if logic_score < 40:
            issues.append("逻辑推理过程不够完整")
        if academic_score < 30:
            issues.append("缺少学术研究引用")

        return {
            "score": min(100, int(score)),
            "level": self._get_level(score),
            "evidence": evidence,
            "issues": issues,
            "suggestions": self._generate_expertise_suggestions(
                term_score, definition_score, logic_score, academic_score
            ),
            "breakdown": {
                "technical_terms": {"score": term_score, "weight": 0.30},
                "definitions": {"score": definition_score, "weight": 0.25},
                "logical_reasoning": {"score": logic_score, "weight": 0.25},
                "academic_references": {"score": academic_score, "weight": 0.20},
            },
        }

    def _detect_technical_terms(self, content: str) -> Tuple[int, List[Dict]]:
        """检测专业术语"""
        # 常见专业术语模式（中文不使用 \b 词边界）
        term_patterns = [
            # 技术领域
            r"(API|SDK|JSON|XML|RESTful)",
            r"(微服务|容器化|Kubernetes|Docker|容器)",
            r"(算法|模型|神经网络|深度学习|机器学习|人工智能)",
            r"(数据库|索引|缓存|负载均衡|分布式|并发)",
            # 商业领域
            r"(KPI|OKR|ROI|DAU|MAU|GMV|ARPU)",
            r"(商业模式|价值主张|用户画像|痛点|解决方案)",
            # 营销领域
            r"(SEO|SEM|GEO|内容营销|增长黑客|AARRR)",
            r"(关键词|搜索量|竞争度|外链|内链|锚文本)",
            # 通用专业词
            r"(优化|策略|框架|方法论|流程|机制|体系)",
        ]

        evidence = []
        all_terms: Set[str] = set()

        for pattern in term_patterns:
            matches = list(re.finditer(pattern, content, re.IGNORECASE))
            for match in matches:
                term = match.group(0)
                if term not in all_terms:
                    all_terms.add(term)
                    evidence.append({
                        "type": "technical_term",
                        "text": term,
                        "position": match.start(),
                    })

        # 计算术语密度得分
        word_count = len(content)
        term_density = len(all_terms) / word_count * 100 if word_count > 0 else 0

        if len(all_terms) == 0:
            score = 20
        elif term_density < 2:
            score = 40
        elif term_density < 5:
            score = 70
        else:
            score = 100

        return score, evidence

    def _detect_definitions(self, content: str) -> Tuple[int, List[Dict]]:
        """检测概念定义"""
        # 中文定义模式（不使用 \b）
        patterns = [
            (r"是指", "definition_indicator"),  # X是指Y
            (r"定义为", "definition_indicator"),  # X定义为Y
            (r"即", "definition_indicator"),  # X，即Y
            (r"也就是", "definition_indicator"),  # X，也就是Y
            # 英文定义模式
            (r"means\s+(?:that\s+)?", "definition_en"),
            (r"refers\s+to", "definition_en"),
        ]

        evidence = []
        definition_count = 0

        for pattern, def_type in patterns:
            matches = list(re.finditer(pattern, content, re.IGNORECASE))
            for match in matches:
                definition_count += 1
                start = max(0, match.start() - 15)
                end = min(len(content), match.end() + 30)
                context = content[start:end]

                evidence.append({
                    "type": def_type,
                    "text": context.strip(),
                    "position": match.start(),
                })

        # 计算得分
        if definition_count == 0:
            score = 20
        elif definition_count <= 2:
            score = 50
        elif definition_count <= 5:
            score = 75
        else:
            score = 100

        return score, evidence

    def _detect_logical_reasoning(self, content: str) -> Tuple[int, List[Dict]]:
        """检测逻辑推理"""
        patterns = [
            # 因果关系
            (r"(?<!\w)\u56e0\u4e3a(?!\w)", "causal"),  # 因为
            (r"(?<!\w)\u6240\u4ee5(?!\w)", "causal"),  # 所以
            (r"(?<!\w)\u7531\u6b64(?!\w)", "causal"),  # 由此
            (r"(?<!\w)\u5bfc\u81f4(?!\w)", "causal"),  # 导致
            (r"(?<!\w)\u4ece\u800c(?!\w)", "causal"),  # 从而
            # 转折关系
            (r"(?<!\w)\u4f46\u662f(?!\w)", "contrast"),  # 但是
            (r"(?<!\w)\u7136\u800c(?!\w)", "contrast"),  # 然而
            (r"(?<!\w)\u867d\u7136(?!\w)", "contrast"),  # 虽然
            # 递进关系
            (r"(?<!\w)\u66f4\u91cd\u8981\u7684\u662f(?!\w)", "progressive"),
            (r"(?<!\w)\u9664\u6b64\u4e4b\u5916(?!\w)", "progressive"),
            # 总结关系
            (r"(?<!\w)\u603b\u4e4b(?!\w)", "conclusion"),  # 总之
            (r"(?<!\w)\u53ef\u89c1(?!\w)", "conclusion"),  # 可见
        ]

        evidence = []
        logic_count = 0

        for pattern, logic_type in patterns:
            matches = list(re.finditer(pattern, content, re.IGNORECASE))
            for match in matches:
                logic_count += 1
                evidence.append({
                    "type": logic_type,
                    "text": match.group(0),
                    "position": match.start(),
                })

        # 计算得分
        if logic_count == 0:
            score = 20
        elif logic_count <= 3:
            score = 50
        elif logic_count <= 7:
            score = 75
        else:
            score = 100

        return score, evidence

    def _detect_academic_references(self, content: str) -> Tuple[int, List[Dict]]:
        """检测学术引用"""
        patterns = [
            # 学术机构
            (r"(?<!\w)(MIT|Stanford|Harvard|Princeton|Yale)(?!\w)", "university"),
            (r"(?<!\w)(Nature|Science|Cell)(?!\w)", "journal"),
            (r"(?<!\w)(arXiv|IEEE|ACM)(?!\w)", "academic_db"),
            # 研究报告
            (r"(?<!\w)(研究院|研究所|研究中心)(?!\w)", "research_org"),
            (r"(?<!\w)(\u8bba\u6587|\u62a5\u544a|white paper)(?!\w)", "research_report"),
            # 学术表达
            (r"(?<!\w)(\u8f6c\u5f15|\u7814\u7a76\u8868\u660e|\u8bc1\u660e)(?!\w)", "research_expression"),
            (r"(?<!\w)(according to|research shows|studies indicate)(?!\w)", "research_expression_en"),
        ]

        evidence = []
        ref_count = 0

        for pattern, ref_type in patterns:
            matches = list(re.finditer(pattern, content, re.IGNORECASE))
            for match in matches:
                ref_count += 1
                start = max(0, match.start() - 20)
                end = min(len(content), match.end() + 30)
                context = content[start:end]

                evidence.append({
                    "type": ref_type,
                    "text": context.strip(),
                    "position": match.start(),
                })

        # 计算得分
        if ref_count == 0:
            score = 15
        elif ref_count <= 2:
            score = 40
        elif ref_count <= 5:
            score = 70
        else:
            score = 100

        return score, evidence

    def _generate_expertise_suggestions(
        self,
        term_score: int,
        definition_score: int,
        logic_score: int,
        academic_score: int
    ) -> List[Dict[str, Any]]:
        """生成专业性优化建议"""
        suggestions = []

        if term_score < 50:
            suggestions.append({
                "dimension": "expertise",
                "priority": "high",
                "title": "增加专业术语使用",
                "action": "在内容中适当使用领域相关的专业术语",
                "example": "使用 API、SDK、容器化等技术术语",
                "impact": "专业术语能提升内容的权威性感知",
            })

        if definition_score < 50:
            suggestions.append({
                "dimension": "expertise",
                "priority": "high",
                "title": "添加概念定义",
                "action": "对重要专业概念进行定义和解释",
                "example": "SEO（搜索引擎优化）是指...",
                "impact": "定义性内容是 AI 理解和引用的重点",
            })

        if logic_score < 50:
            suggestions.append({
                "dimension": "expertise",
                "priority": "medium",
                "title": "强化逻辑推理",
                "action": "使用因果、转折、递进等逻辑连接词",
                "example": "因为...所以...；然而...；更重要的是...",
                "impact": "清晰的逻辑结构帮助 AI 理解论证过程",
            })

        if academic_score < 50:
            suggestions.append({
                "dimension": "expertise",
                "priority": "medium",
                "title": "引用学术研究",
                "action": "引用相关领域的学术论文或研究报告",
                "example": "根据 MIT 2024 年的研究《AI 搜索引擎发展趋势》...",
                "impact": "学术引用能显著提升内容权威性",
            })

        return suggestions

    # -------------------------------------------------------------------------
    # Authoritativeness（权威性）分析
    # -------------------------------------------------------------------------

    def analyze_authoritativeness(
        self,
        content: str,
        metadata: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        分析内容的权威性（Authoritativeness）

        权威性指标评估内容是否有权威来源支持。

        评估规则：
        - 机构背书（30%）
        - 专家引用（25%）
        - 历史积累（20%）
        - 外部引用（25%）
        """
        score = 0
        evidence: List[Dict[str, Any]] = []

        # 1. 机构背书检测
        org_score, org_evidence = self._detect_organization_endorsement(content, metadata)
        score += org_score * 0.30
        evidence.extend(org_evidence)

        # 2. 专家引用检测
        expert_score, expert_evidence = self._detect_expert_quotes(content)
        score += expert_score * 0.25
        evidence.extend(expert_evidence)

        # 3. 历史积累检测（基于元数据）
        history_score, history_evidence = self._detect_historical_evidence(content, metadata)
        score += history_score * 0.20
        evidence.extend(history_evidence)

        # 4. 外部引用检测
        citation_score, citation_evidence = self._detect_external_citations(content)
        score += citation_score * 0.25
        evidence.extend(citation_evidence)

        # 生成问题列表
        issues = []
        if org_score < 40:
            issues.append("缺少权威机构背书")
        if expert_score < 30:
            issues.append("缺少领域专家引用")
        if history_score < 30:
            issues.append("缺乏历史数据或版本积累")
        if citation_score < 40:
            issues.append("外部引用不足")

        return {
            "score": min(100, int(score)),
            "level": self._get_level(score),
            "evidence": evidence,
            "issues": issues,
            "suggestions": self._generate_authoritativeness_suggestions(
                org_score, expert_score, history_score, citation_score
            ),
            "breakdown": {
                "organization": {"score": org_score, "weight": 0.30},
                "expert_quotes": {"score": expert_score, "weight": 0.25},
                "historical": {"score": history_score, "weight": 0.20},
                "external_citations": {"score": citation_score, "weight": 0.25},
            },
        }

    def _detect_organization_endorsement(
        self,
        content: str,
        metadata: Dict[str, Any]
    ) -> Tuple[int, List[Dict]]:
        """检测机构背书"""
        # 高权威机构列表
        high_authority_orgs = {
            # 政府机构
            "government": [
                "国务院", "发改委", "教育部", "科技部", "工信部",
                "卫健委", "人民银行", "银保监会", "证监会",
            ],
            # 官方机构
            "official": [
                "中国科学院", "中国社会科学院", "国家标准委",
                "CDC", "WHO", "UN", "W3C",
            ],
            # 权威媒体
            "media": [
                "新华社", "人民日报", "央视", "BBC", "NYT",
                "FT", "WSJ", "Bloomberg",
            ],
            # 权威研究机构
            "research": [
                "麦肯锡", "贝恩", "波士顿", "Gartner", "Forrester",
                "IDC", "艾瑞", "易观", "36kr",
            ],
        }

        evidence = []
        org_types: Set[str] = set()

        # 检查元数据中的机构
        if metadata.get("organization"):
            org_name = metadata["organization"]
            for org_type, orgs in high_authority_orgs.items():
                for org in orgs:
                    if org in org_name:
                        org_types.add(org_type)
                        evidence.append({
                            "type": "metadata_organization",
                            "text": org_name,
                            "org_type": org_type,
                            "authority_level": 1 if org_type in ["government", "official"] else 2,
                        })
                        break

        # 检查内容中的机构引用
        for org_type, orgs in high_authority_orgs.items():
            for org in orgs:
                if org in content:
                    org_types.add(org_type)
                    # 查找上下文
                    pattern = rf".{{0,30}}{re.escape(org)}.{{0,30}}"
                    matches = re.findall(pattern, content)
                    for match in matches:
                        evidence.append({
                            "type": "content_organization",
                            "text": match.strip(),
                            "org_type": org_type,
                            "authority_level": 1 if org_type in ["government", "official"] else 2,
                        })

        # 计算得分
        if not org_types:
            score = 20
        elif len(org_types) == 1:
            score = 50
        elif len(org_types) >= 2:
            score = 80
        else:
            score = 100

        # 元数据中有机构信息额外加分
        if metadata.get("organization"):
            score = min(100, score + 10)

        return score, evidence

    def _detect_expert_quotes(self, content: str) -> Tuple[int, List[Dict]]:
        """检测专家引用"""
        patterns = [
            # 直接引用
            (r"\u201c[^\u201d]{10,100}\u201d", "direct_quote"),  # 中文引号
            (r'"[^"]{10,100}"', "direct_quote_en"),  # 英文引号
            # 间接引用
            (r"(?<!\w)(\u5b66\u8005|\u4e13\u5bb6|\u9886\u8896|\u6559\u6388)(?!\w)", "expert_title"),
            (r"(?<!\w)(CEO|CTO|CFO|VP|Director|Professor|Dr\.)(?!\w)", "expert_title_en"),
            # 引用表达
            (r"(?<!\w)(\u5f15\u7528|\u5f15\u8bc1|\u6362\u5f15|\u6362\u8bc1)(?!\w)", "citation_expression"),
            (r"(?<!\w)(as stated by|quoted by|according to)(?!\w)", "citation_expression_en"),
        ]

        evidence = []
        quote_count = 0

        for pattern, quote_type in patterns:
            matches = list(re.finditer(pattern, content, re.IGNORECASE))
            for match in matches:
                quote_count += 1
                text = match.group(0)
                if len(text) > 100:
                    text = text[:100] + "..."

                evidence.append({
                    "type": quote_type,
                    "text": text,
                    "position": match.start(),
                })

        # 计算得分
        if quote_count == 0:
            score = 15
        elif quote_count <= 2:
            score = 40
        elif quote_count <= 5:
            score = 70
        else:
            score = 100

        return score, evidence

    def _detect_historical_evidence(
        self,
        content: str,
        metadata: Dict[str, Any]
    ) -> Tuple[int, List[Dict]]:
        """检测历史积累证据"""
        evidence = []
        score = 30  # 基础分

        # 检查更新日期
        if metadata.get("update_date"):
            evidence.append({
                "type": "update_date",
                "text": f"更新时间: {metadata['update_date']}",
                "has_update": True,
            })
            score += 20

        # 检查发布日期
        if metadata.get("publish_date"):
            evidence.append({
                "type": "publish_date",
                "text": f"发布时间: {metadata['publish_date']}",
                "has_publish": True,
            })

        # 检查内容中是否提及版本/历史
        history_patterns = [
            r"(?<!\w)(\u7248\u672c|\u5386\u53f2|\u66f4\u65b0|\u66f4\u65b0\u8bb0\u5f55)(?!\w)",  # 版本/历史/更新
            r"(?<!\w)(updated|revised|modified|edition)(?!\w)",
            r"(?<!\w)(\u7b2c\d+\u7248|\u7b2c\u4e00\u7248|\u539f\u7248|\u4fee\u8ba2\u7248)(?!\w)",  # 第一版/修订版
        ]

        for pattern in history_patterns:
            matches = list(re.finditer(pattern, content, re.IGNORECASE))
            for match in matches:
                evidence.append({
                    "type": "historical_mention",
                    "text": match.group(0),
                    "position": match.start(),
                })
                score = min(100, score + 10)

        return min(100, score), evidence

    def _detect_external_citations(self, content: str) -> Tuple[int, List[Dict]]:
        """检测外部引用"""
        patterns = [
            # 来源标注
            (r"(?<!\w)\u6765\u6e90[：:][^\n]{5,50}", "source_citation"),  # 来源：
            (r"(?<!\w)\u6362\u81ea[^\n]{5,50}", "citation_from"),  # 换自
            (r"(?<!\w)(according to|based on|cited from)(?!\w)", "citation_en"),
            # 数据来源
            (r"(?<!\w)(\u6570\u636e\u6765\u6e90|\u6765\u81ea|\u638c\u63e1\u7684\u6570\u636e)(?!\w)", "data_source"),
            (r"(?<!\w)(data from|source:)(?!\w)", "data_source_en"),
            # 引用标注
            (r"\[\d+\]", "citation_bracket"),  # [1]
            (r"\(\d+\)", "citation_parenthesis"),  # (1)
        ]

        evidence = []
        citation_count = 0

        for pattern, citation_type in patterns:
            matches = list(re.finditer(pattern, content, re.IGNORECASE))
            for match in matches:
                citation_count += 1
                evidence.append({
                    "type": citation_type,
                    "text": match.group(0),
                    "position": match.start(),
                })

        # 计算得分
        if citation_count == 0:
            score = 20
        elif citation_count <= 3:
            score = 50
        elif citation_count <= 7:
            score = 75
        else:
            score = 100

        return score, evidence

    def _generate_authoritativeness_suggestions(
        self,
        org_score: int,
        expert_score: int,
        history_score: int,
        citation_score: int
    ) -> List[Dict[str, Any]]:
        """生成权威性优化建议"""
        suggestions = []

        if org_score < 50:
            suggestions.append({
                "dimension": "authoritativeness",
                "priority": "high",
                "title": "增加权威机构背书",
                "action": "在内容中引用权威机构的研究结论或数据",
                "example": "根据 Gartner 2024 年的报告...",
                "impact": "权威机构背书能显著提升内容的可信度",
            })

        if expert_score < 50:
            suggestions.append({
                "dimension": "authoritativeness",
                "priority": "high",
                "title": "添加专家引用",
                "action": "引用领域专家的观点或名言",
                "example": "正如管理大师彼得·德鲁克所说：...",
                "impact": "专家引用能增强内容的权威性感知",
            })

        if history_score < 50:
            suggestions.append({
                "dimension": "authoritativeness",
                "priority": "medium",
                "title": "展示内容的历史积累",
                "action": "标注内容的发布时间和更新历史",
                "example": "本文首次发布于 2024 年 1 月，最近更新于 2024 年 6 月",
                "impact": "持续更新的内容更容易获得 AI 的信任",
            })

        if citation_score < 50:
            suggestions.append({
                "dimension": "authoritativeness",
                "priority": "medium",
                "title": "完善引用标注",
                "action": "明确标注数据来源和参考资料",
                "example": "来源：IDC 2024年中国云计算市场报告",
                "impact": "清晰的引用标注是 AI 评估可信度的重要依据",
            })

        return suggestions

    # -------------------------------------------------------------------------
    # Trustworthiness（可信度）分析
    # -------------------------------------------------------------------------

    def analyze_trustworthiness(
        self,
        content: str,
        metadata: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        分析内容的可信度（Trustworthiness）

        可信度指标评估内容是否值得信赖。

        评估规则：
        - 来源透明度（30%）
        - 更新时间标注（20%）
        - 利益声明（20%）
        - 事实核查标记（30%）
        """
        score = 0
        evidence: List[Dict[str, Any]] = []

        # 1. 来源透明度检测
        source_score, source_evidence = self._detect_source_transparency(content)
        score += source_score * 0.30
        evidence.extend(source_evidence)

        # 2. 更新时间标注检测
        update_score, update_evidence = self._detect_update_time(content, metadata)
        score += update_score * 0.20
        evidence.extend(update_evidence)

        # 3. 利益声明检测
        disclosure_score, disclosure_evidence = self._detect_disclosures(content)
        score += disclosure_score * 0.20
        evidence.extend(disclosure_evidence)

        # 4. 事实核查标记检测
        factcheck_score, factcheck_evidence = self._detect_fact_checks(content)
        score += factcheck_score * 0.30
        evidence.extend(factcheck_evidence)

        # 生成问题列表
        issues = []
        if source_score < 40:
            issues.append("数据来源不够透明")
        if update_score < 40:
            issues.append("缺少明确的更新时间标注")
        if disclosure_score < 40:
            issues.append("缺少利益相关声明")
        if factcheck_score < 40:
            issues.append("缺少事实核查相关标记")

        return {
            "score": min(100, int(score)),
            "level": self._get_level(score),
            "evidence": evidence,
            "issues": issues,
            "suggestions": self._generate_trustworthiness_suggestions(
                source_score, update_score, disclosure_score, factcheck_score
            ),
            "breakdown": {
                "source_transparency": {"score": source_score, "weight": 0.30},
                "update_time": {"score": update_score, "weight": 0.20},
                "disclosures": {"score": disclosure_score, "weight": 0.20},
                "fact_checks": {"score": factcheck_score, "weight": 0.30},
            },
        }

    def _detect_source_transparency(self, content: str) -> Tuple[int, List[Dict]]:
        """检测来源透明度"""
        patterns = [
            # 明确来源标注
            (r"(?<!\w)\u6765\u6e90[：:]\s*[^\n]{3,100}", "explicit_source"),
            (r"(?<!\w)\u6362\u81ea[：:]\s*[^\n]{3,100}", "citation_source"),
            (r"(?<!\w)data source[：:]\s*[^\n]{3,100}", "explicit_source_en"),
            (r"(?<!\w)source[：:]\s*[^\n]{3,100}", "explicit_source_en"),
            # 研究/调查来源
            (r"(?<!\w)(\u8bba\u6587|\u62a5\u544a|\u8c03\u67e5|\u7814\u7a76)\u663e\u793a(?!\w)", "research_source"),
            (r"(?<!\w)(survey|study|research|report|analysis)(?!\w)", "research_source_en"),
            # 机构来源
            (r"(?<!\w)\u6362\u81ea[^\n]{2,20}\uff08[^\u3010-\u3011]{2,20}\uff09", "org_source"),
        ]

        evidence = []
        source_count = 0

        for pattern, source_type in patterns:
            matches = list(re.finditer(pattern, content, re.IGNORECASE))
            for match in matches:
                source_count += 1
                evidence.append({
                    "type": source_type,
                    "text": match.group(0)[:100],
                    "position": match.start(),
                })

        # 计算得分
        if source_count == 0:
            score = 15
        elif source_count <= 2:
            score = 45
        elif source_count <= 5:
            score = 75
        else:
            score = 100

        return score, evidence

    def _detect_update_time(
        self,
        content: str,
        metadata: Dict[str, Any]
    ) -> Tuple[int, List[Dict]]:
        """检测更新时间标注"""
        evidence = []
        score = 30  # 基础分

        # 检查元数据中的日期
        if metadata.get("update_date"):
            evidence.append({
                "type": "metadata_update_date",
                "text": f"更新日期: {metadata['update_date']}",
                "date": metadata["update_date"],
            })
            score += 30
        elif metadata.get("publish_date"):
            evidence.append({
                "type": "metadata_publish_date",
                "text": f"发布日期: {metadata['publish_date']}",
                "date": metadata["publish_date"],
            })
            score += 15

        # 检查内容中的时间标注
        time_patterns = [
            (r"(?<!\w)(\u6700\u8fd1\u66f4\u65b0|\u4e0a\u6b21\u66f4\u65b0|\u672c\u6587\u66f4\u65b0)(?!\w)", "update_mention"),
            (r"(?<!\w)(last updated|updated on|modified on|revised)(?!\w)", "update_mention_en"),
            (r"\d{4}-\d{2}-\d{2}", "date_format"),  # YYYY-MM-DD 格式
            (r"\d{4}\u5e74\d{1,2}\u6708\d{0,2}\u65e5?", "chinese_date"),  # 2024年1月15日
        ]

        for pattern, time_type in time_patterns:
            matches = list(re.finditer(pattern, content, re.IGNORECASE))
            for match in matches:
                if time_type not in [e["type"] for e in evidence]:  # 避免重复
                    evidence.append({
                        "type": time_type,
                        "text": match.group(0),
                        "position": match.start(),
                    })
                    score = min(100, score + 10)

        return min(100, score), evidence

    def _detect_disclosures(self, content: str) -> Tuple[int, List[Dict]]:
        """检测利益声明"""
        patterns = [
            # 利益相关声明
            (r"(?<!\w)(\u5229\u76ca\u76f8\u5173|\u672c\u6587\u6ca1\u6709\u5229\u76ca\u76f8\u5173|\u672c\u6587\u4ec5\u4f5c\u800c\u5b66\u4e60\u4e4b\u7528)(?!\w)", "disclosure_no_interest"),
            (r"(?<!\w)(no conflict of interest|disclaimer|sponsor)(?!\w)", "disclosure_en"),
            # 广告声明
            (r"(?<!\w)(\u5546\u5bb6\u63d0\u4f9b|\u5e7f\u544a|\u63a8\u5e7f\u94fe\u63a5)(?!\w)", "advertisement"),
            (r"(?<!\w)(advertisement|sponsored|affiliate link)(?!\w)", "advertisement_en"),
            # 版权声明
            (r"(?<!\w)(\u7248\u6743\u6240\u6709|\u6388\u6743\u8f6c\u8f7d|\u8f6c\u8f7d\u8bf7\u8054\u7cfb)(?!\w)", "copyright"),
            (r"(?<!\w)(copyright|all rights reserved)(?!\w)", "copyright_en"),
        ]

        evidence = []
        disclosure_count = 0

        for pattern, disclosure_type in patterns:
            matches = list(re.finditer(pattern, content, re.IGNORECASE))
            for match in matches:
                disclosure_count += 1
                evidence.append({
                    "type": disclosure_type,
                    "text": match.group(0),
                    "position": match.start(),
                })

        # 计算得分：有声明或无利益冲突声明都是好的
        if disclosure_count == 0:
            score = 40  # 没有声明，但也没有利益冲突
        elif disclosure_count <= 2:
            score = 70
        else:
            score = 100

        return score, evidence

    def _detect_fact_checks(self, content: str) -> Tuple[int, List[Dict]]:
        """检测事实核查标记"""
        patterns = [
            # 事实核查相关
            (r"(?<!\w)(\u5b9e\u9645\u60c5\u51b5|\u6839\u636e|\u8bf4\u660e)(?!\w)", "fact_statement"),
            (r"(?<!\w)(verified|confirmed|checked|fact-checked)(?!\w)", "fact_check_en"),
            # 数据验证
            (r"(?<!\w)(\u6570\u636e\u7ecf\u8fc7\u9a8c\u8bc1|\u6570\u636e\u53ef\u9760)(?!\w)", "data_verified"),
            # 引用权威
            (r"(?<!\w)(\u5b9e\u9645\u4e0a|\u5982\u679c\u60a8\u67e5\u95ee)(?!\w)", "reality_check"),
        ]

        evidence = []
        factcheck_count = 0

        for pattern, fact_type in patterns:
            matches = list(re.finditer(pattern, content, re.IGNORECASE))
            for match in matches:
                factcheck_count += 1
                evidence.append({
                    "type": fact_type,
                    "text": match.group(0),
                    "position": match.start(),
                })

        # 计算得分
        if factcheck_count == 0:
            score = 25
        elif factcheck_count <= 2:
            score = 55
        elif factcheck_count <= 5:
            score = 80
        else:
            score = 100

        return score, evidence

    def _generate_trustworthiness_suggestions(
        self,
        source_score: int,
        update_score: int,
        disclosure_score: int,
        factcheck_score: int
    ) -> List[Dict[str, Any]]:
        """生成可信度优化建议"""
        suggestions = []

        if source_score < 50:
            suggestions.append({
                "dimension": "trustworthiness",
                "priority": "high",
                "title": "提高来源透明度",
                "action": "明确标注所有数据的来源",
                "example": "来源：IDC 2024年中国云计算市场报告",
                "impact": "透明的来源标注能显著提升可信度",
            })

        if update_score < 50:
            suggestions.append({
                "dimension": "trustworthiness",
                "priority": "high",
                "title": "标注更新时间",
                "action": "在内容中明确标注发布日期和更新时间",
                "example": "最后更新：2024年6月15日",
                "impact": "时效性标注让 AI 知道内容的有效性",
            })

        if disclosure_score < 50:
            suggestions.append({
                "dimension": "trustworthiness",
                "priority": "medium",
                "title": "添加利益声明",
                "action": "如果存在利益相关，明确进行声明",
                "example": "本文仅供学习参考，作者与文中提及产品无利益相关",
                "impact": "透明的利益声明反而能提升可信度",
            })

        if factcheck_score < 50:
            suggestions.append({
                "dimension": "trustworthiness",
                "priority": "medium",
                "title": "增加事实核查信息",
                "action": "添加数据验证或事实核查相关说明",
                "example": "以上数据均经过官方渠道核实",
                "impact": "事实核查标记能增强内容的可信度",
            })

        return suggestions

    # -------------------------------------------------------------------------
    # 辅助方法
    # -------------------------------------------------------------------------

    def _get_grade(self, score: int) -> str:
        """根据得分获取等级"""
        if score >= 90:
            return "A"
        elif score >= 80:
            return "B"
        elif score >= 70:
            return "C"
        elif score >= 60:
            return "D"
        return "F"

    def _get_level(self, score: int) -> str:
        """根据得分获取等级描述"""
        if score >= 90:
            return "excellent"
        elif score >= 75:
            return "good"
        elif score >= 60:
            return "moderate"
        return "poor"

    def _empty_result(self) -> Dict[str, Any]:
        """返回空结果"""
        empty_dim = {
            "score": 0,
            "level": "unknown",
            "evidence": [],
            "issues": ["内容为空"],
            "suggestions": [],
        }

        return {
            "experience": empty_dim.copy(),
            "expertise": empty_dim.copy(),
            "authoritativeness": empty_dim.copy(),
            "trustworthiness": empty_dim.copy(),
            "overall_score": 0,
            "grade": "F",
            "suggestions": [],
            "summary": "内容为空，无法进行 E-E-A-T 评估",
        }

    def _generate_combined_suggestions(
        self,
        analyses: Dict[str, Dict]
    ) -> List[Dict[str, Any]]:
        """生成综合优化建议"""
        all_suggestions = []

        for dimension, analysis in analyses.items():
            if analysis.get("score", 0) < self.MIN_SCORE_THRESHOLD:
                all_suggestions.extend(analysis.get("suggestions", []))

        # 按优先级排序
        priority_order = {"high": 0, "medium": 1, "low": 2}
        all_suggestions.sort(
            key=lambda x: priority_order.get(x.get("priority", "low"), 2)
        )

        # 去重（基于 title）
        seen_titles = set()
        unique_suggestions = []
        for s in all_suggestions:
            if s.get("title") not in seen_titles:
                seen_titles.add(s["title"])
                unique_suggestions.append(s)

        return unique_suggestions[:10]  # 最多返回10条

    def _generate_summary(
        self,
        overall_score: int,
        experience: Dict,
        expertise: Dict,
        authoritativeness: Dict,
        trustworthiness: Dict
    ) -> str:
        """生成评估总结"""
        scores = {
            "经验性": experience["score"],
            "专业性": expertise["score"],
            "权威性": authoritativeness["score"],
            "可信度": trustworthiness["score"],
        }

        # 找出最高和最低分
        sorted_scores = sorted(scores.items(), key=lambda x: x[1])
        lowest = sorted_scores[0]
        highest = sorted_scores[-1]

        # 生成总结
        if overall_score >= 85:
            summary = "内容在 E-E-A-T 方面表现优秀，具有很高的 AI 引用潜力。"
        elif overall_score >= 70:
            summary = "内容在 E-E-A-T 方面表现良好，但仍有优化空间。"
        elif overall_score >= 60:
            summary = "内容在 E-E-A-T 方面表现一般，需要进行针对性优化。"
        else:
            summary = "内容在 E-E-A-T 方面表现较差，建议从多个维度进行全面优化。"

        # 添加具体建议
        if lowest[1] < 60:
            summary += f" {lowest[0]}（{lowest[1]}分）是主要短板，建议优先优化。"

        if highest[1] >= 85:
            summary += f" {highest[0]}（{highest[1]}分）表现突出，可以作为亮点进行强调。"

        return summary

    @staticmethod
    def _init_detection_patterns() -> Dict[str, List[str]]:
        """初始化检测模式（预留扩展）"""
        return {}

    @staticmethod
    def _init_authority_sources() -> Dict[str, List[str]]:
        """初始化权威来源列表"""
        return {
            "government": [
                "国务院", "发改委", "教育部", "科技部", "工信部",
                "卫健委", "人民银行", "银保监会", "证监会",
            ],
            "official": [
                "中国科学院", "中国社会科学院", "国家标准委",
            ],
            "research": [
                "麦肯锡", "贝恩", "波士顿", "Gartner", "Forrester",
                "IDC", "艾瑞", "易观",
            ],
        }


# ============================================================================
# 模块级便捷函数
# ============================================================================

_eeat_analyzer: Optional[EEATAnalyzer] = None


def get_eeat_analyzer() -> EEATAnalyzer:
    """获取 E-E-A-T 分析器单例"""
    global _eeat_analyzer
    if _eeat_analyzer is None:
        _eeat_analyzer = EEATAnalyzer()
    return _eeat_analyzer


def analyze_eeat(
    content: str,
    metadata: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    便捷函数：分析内容的 E-E-A-T

    Args:
        content: 内容文本
        metadata: 可选元数据

    Returns:
        E-E-A-T 分析结果
    """
    return get_eeat_analyzer().analyze(content, metadata)
