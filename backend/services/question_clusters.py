"""
问题意图簇分类服务（F10）

基于规则将用户问题按意图分类到不同簇。
簇规则 v1：纯函数实现，便于测试。
"""
from typing import List, Dict, Any, Optional
from pydantic import BaseModel


class QuestionCluster(BaseModel):
    """问题簇"""
    cluster: str  # cluster ID
    label: str    # 显示标签
    questions: List[Dict[str, Any]]  # 问题列表


# 簇定义（按展示优先级排序：用户最常用的先展示）
CLUSTERS_ORDER = [
    "howto",       # 怎么做 - 最常见
    "definition",  # 是什么 - 次常见
    "comparison",   # 对比 - 明确意图
    "reason",      # 为什么
    "cost",        # 价格
    "level",       # 入门
    "other",       # 其他
]

CLUSTERS = {
    "howto": {
        "label": "怎么做 / 步骤",
        "keywords": ["如何", "怎么", "怎样", "步骤", "教程", "方法", "技巧", "指南", "流程"],
    },
    "definition": {
        "label": "是什么 / 定义",
        "keywords": ["是什么", "什么是", "定义", "含义", "意思", "概念", "解释", "介绍"],
    },
    "comparison": {
        "label": "对比 / 选型",
        "keywords": ["哪个好", "哪家", "vs", "区别", "差异", "不同", "推荐", "选择", "对比", "比较"],
    },
    "reason": {
        "label": "原因 / 为什么",
        "keywords": ["为什么", "为何", "原因", "原理", "机制", "道理"],
    },
    "cost": {
        "label": "成本 / 价格",
        "keywords": ["多少钱", "价格", "费用", "收费", "成本", "预算", "贵不贵", "便宜"],
    },
    "level": {
        "label": "入门 / 进阶",
        "keywords": ["入门", "新手", "初学者", "进阶", "高级", "基础", "从零"],
    },
    "other": {
        "label": "其他",
        "keywords": [],
    },
}


def classify_question(text: str) -> str:
    """
    将单个问题分类到意图簇。

    规则：
    1. comparison 优先（对比词最明确）
    2. 按 CLUSTERS_ORDER 顺序检查关键词命中
    3. 未命中任何关键词则归入 other

    Args:
        text: 问题文本

    Returns:
        cluster ID
    """
    if not text:
        return "other"

    # 按 CLUSTERS_ORDER 顺序检查（comparison 优先）
    for cluster_id in CLUSTERS_ORDER:
        if cluster_id == "other":
            continue
        config = CLUSTERS[cluster_id]
        keywords = config["keywords"]
        for kw in keywords:
            if kw in text:
                return cluster_id

    return "other"


def cluster_questions(questions: List[Dict[str, Any]], text_field: str = "text") -> List[QuestionCluster]:
    """
    将问题列表按意图簇分组。

    Args:
        questions: 问题列表，每项需包含 text_field 字段
        text_field: 文本字段名，默认 "text"

    Returns:
        按簇分组的问题列表，只返回有问题的簇
    """
    # 初始化簇
    clusters: Dict[str, List[Dict[str, Any]]] = {k: [] for k in CLUSTERS_ORDER if k != "other"}
    other_questions: List[Dict[str, Any]] = []

    # 分类
    for q in questions:
        text = q.get(text_field, "")
        cluster_id = classify_question(text)
        if cluster_id == "other":
            other_questions.append(q)
        else:
            clusters[cluster_id].append(q)

    # 构建结果（按 CLUSTERS_ORDER 顺序，只返回有问题的簇）
    result = []
    for cluster_id in CLUSTERS_ORDER:
        config = CLUSTERS[cluster_id]
        if cluster_id == "other":
            if other_questions:
                result.append(QuestionCluster(
                    cluster=cluster_id,
                    label=config["label"],
                    questions=other_questions,
                ))
            continue
        questions_in_cluster = clusters.get(cluster_id, [])
        if questions_in_cluster:
            result.append(QuestionCluster(
                cluster=cluster_id,
                label=config["label"],
                questions=questions_in_cluster,
            ))

    return result


def cluster_questions_with_counts(questions: List[Dict[str, Any]], text_field: str = "text") -> Dict[str, Any]:
    """
    返回带统计的分组结果。

    Returns:
        {
            "question_clusters": [...],
            "total": 23,
            "rule_expansion_count": 19,
            "ai_inferred_count": 4,
            "cluster_rule_version": "v1"
        }
    """
    clusters = cluster_questions(questions, text_field)

    rule_count = sum(1 for c in clusters for q in c.questions if q.get("source") == "rule_expansion")
    ai_count = sum(1 for c in clusters for q in c.questions if q.get("source") == "ai_inferred")

    return {
        "question_clusters": [c.model_dump() for c in clusters],
        "total": len(questions),
        "rule_expansion_count": rule_count,
        "ai_inferred_count": ai_count,
        "cluster_rule_version": "v1",
    }
