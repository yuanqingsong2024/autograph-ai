"""
GEO 站点审计修复清单构建器（F9）

从页面级真实分析结果聚合修复建议，按公开规则排序，附证据页面。
"""
from typing import Dict, List, Any, Optional
from collections import defaultdict


# =============================================================================
# 常量：type → dimension 映射
# =============================================================================

TYPE_TO_DIMENSION: Dict[str, str] = {
    # 结构化数据
    "structured_data": "structure",
    "missing_schema": "structure",
    "invalid_schema": "structure",
    "schema_missing": "structure",
    
    # 可引用性
    "answerability": "answerability",
    "low_answerability": "answerability",
    "no_clear_answer": "answerability",
    "vague_intro": "answerability",
    
    # E-E-A-T
    "eeat": "eeat",
    "low_eeat": "eeat",
    "missing_author": "eeat",
    "no_expertise": "eeat",
    "weak_author": "eeat",
    
    # 可引用性/实体
    "entity": "answerability",
    "low_entity_density": "answerability",
    "missing_entities": "answerability",
    
    # 引用
    "citation": "answerability",
    "missing_citations": "answerability",
    "no_data_support": "answerability",
    
    # 可读性
    "readability": "readability",
    "poor_readability": "readability",
    "low_readability": "readability",
    
    # 结构
    "structure": "structure",
    "weak_structure": "structure",
    "poor_structure": "structure",
    "no_faq": "structure",
    "missing_faq": "structure",
    "generic_content": "structure",
    
    # 内容质量
    "content": "answerability",
    "thin_content": "answerability",
    "duplicate_content": "answerability",
}


# =============================================================================
# 常量：dimension → 修复入口路由
# =============================================================================

DIMENSION_TO_FIX_ROUTE: Dict[str, str] = {
    "structure": "/geo/schema",
    "answerability": "/geo/citability",
    "eeat": "/geo/eeat",
    "readability": "/geo/optimize",
}


# =============================================================================
# 常量：dimension 中文标签
# =============================================================================

DIMENSION_LABELS: Dict[str, str] = {
    "structure": "结构",
    "answerability": "可答性",
    "eeat": "E-E-A-T",
    "readability": "可读性",
}


# =============================================================================
# 常量：优先级排序
# =============================================================================

PRIORITY_ORDER = {"high": 0, "medium": 1, "low": 2}


# =============================================================================
# 纯函数：规范化 issue message
# =============================================================================

def _normalize_issue_message(message: str) -> str:
    """
    归一化 issue message 用于聚合。
    去除数字、括号内容、空白。
    """
    import re
    # 去除数字（包括中文数字）
    text = re.sub(r'\d+', '', message)
    text = re.sub(r'[一二三四五六七八九十百千]+', '', text)
    # 去除括号内容
    text = re.sub(r'[（(].*?[）)]', '', text)
    # 去除多余空白
    text = ' '.join(text.split())
    return text.strip()


def _build_issue_key(issue_type: str, message: str) -> str:
    """构建 issue key"""
    normalized_msg = _normalize_issue_message(message)
    return f"{issue_type}:{normalized_msg}"


# =============================================================================
# 纯函数：获取 dimension 和 fix_target
# =============================================================================

def get_dimension(issue_type: str) -> Optional[str]:
    """获取 issue type 对应的 dimension"""
    return TYPE_TO_DIMENSION.get(issue_type)


def get_fix_target(issue_type: str, page_url: str) -> Dict[str, Any]:
    """获取修复入口"""
    dimension = get_dimension(issue_type)
    route = DIMENSION_TO_FIX_ROUTE.get(dimension, "/geo/optimize")
    return {
        "route": route,
        "query": {"url": page_url}
    }


# =============================================================================
# 核心函数：build_fix_list
# =============================================================================

def build_fix_list(
    pages: List[Dict[str, Any]],
    dimension_avgs: Optional[Dict[str, float]] = None
) -> List[Dict[str, Any]]:
    """
    从页面级真实建议构建修复清单。

    Args:
        pages: 页面分析结果列表，每项包含 suggestions
        dimension_avgs: 各维度平均分 {dimension: avg_score}

    Returns:
        修复清单，按公开规则排序
    """
    if dimension_avgs is None:
        dimension_avgs = {}

    # 第一步：从所有页面收集真实建议
    issue_groups: Dict[str, Dict[str, Any]] = {}

    for page in pages:
        page_url = page.get("url", "")
        page_suggestions = page.get("suggestions", [])

        for suggestion in page_suggestions:
            issue_type = suggestion.get("type", "unknown")
            message = suggestion.get("message", suggestion.get("issue", ""))
            priority = suggestion.get("priority", "medium")

            if not message:
                continue

            # 构建 issue key（用于聚合）
            issue_key = _build_issue_key(issue_type, message)

            # 获取 dimension
            dimension = get_dimension(issue_type)
            dimension_avg = dimension_avgs.get(dimension, 50.0) if dimension else 50.0

            if issue_key not in issue_groups:
                issue_groups[issue_key] = {
                    "issue_key": issue_key,
                    "type": issue_type,
                    "priority": priority,
                    "message": message,
                    "action": suggestion.get("action", ""),
                    "dimension": dimension,
                    "dimension_avg": dimension_avg,
                    "affected_pages": [],
                    "evidence_pages": [],
                    "rank_reason": [
                        f"priority={priority}",
                    ],
                }

            # 记录受影响的页面
            if page_url and page_url not in issue_groups[issue_key]["affected_pages"]:
                issue_groups[issue_key]["affected_pages"].append(page_url)

    # 第二步：转换为列表并计算统计
    fix_list = []
    total_pages = len(pages)

    for issue_key, group in issue_groups.items():
        affected_count = len(group["affected_pages"])
        if affected_count == 0:
            continue

        # 证据页面取前5个
        evidence = group["affected_pages"][:5]

        # 计算维度差距（gap = 100 - dimension_avg）
        dimension_gap = 0
        dim_avg = group["dimension_avg"]
        if dim_avg:
            dimension_gap = 100 - dim_avg

        # 更新 rank_reason
        group["rank_reason"].append(f"affected={affected_count}/{total_pages}")
        group["rank_reason"].append(f"dimension_gap={dimension_gap:.1f}")

        # 构建 fix_list 条目
        _dim = group["dimension"]
        fix_item = {
            "issue_key": issue_key,
            "type": group["type"],
            "priority": group["priority"],
            "message": group["message"],
            "action": group["action"],
            "dimension": _dim,
            # 中文标签取自现成 DIMENSION_LABELS，未知维度回退到原始键（不新造标签）
            "dimension_label": DIMENSION_LABELS.get(_dim, _dim) if _dim else "",
            "dimension_avg": group["dimension_avg"],
            "affected_pages": affected_count,
            "pages_analyzed": total_pages,
            "evidence_pages": evidence,
            "fix_target": get_fix_target(group["type"], evidence[0] if evidence else ""),
            "rank_reason": group["rank_reason"],
        }

        fix_list.append(fix_item)

    # 第三步：按公开规则排序
    fix_list = _sort_fix_list(fix_list)

    return fix_list


def _sort_fix_list(fix_list: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    按公开规则排序：
    priority(high>medium>low) → affected_pages desc → (100 - dimension_avg) desc → issue_key asc
    """
    def sort_key(item: Dict[str, Any]) -> tuple:
        priority_rank = PRIORITY_ORDER.get(item["priority"], 2)
        affected = item["affected_pages"]
        dimension_gap = 100 - (item["dimension_avg"] or 50)
        issue_key = item["issue_key"]
        return (priority_rank, -affected, -dimension_gap, issue_key)

    return sorted(fix_list, key=sort_key)


# =============================================================================
# 辅助函数：统计问题数
# =============================================================================

def count_issues_by_priority(fix_list: List[Dict[str, Any]]) -> Dict[str, int]:
    """按优先级统计问题数"""
    counts = {"high": 0, "medium": 0, "low": 0}
    for item in fix_list:
        priority = item.get("priority", "medium")
        if priority in counts:
            counts[priority] += 1
    return counts


# =============================================================================
# 辅助函数：生成排序说明
# =============================================================================

def get_ranking_rule_description() -> str:
    """返回排序规则说明"""
    return "priority(high>medium>low) → affected_pages desc → (100 - dimension_avg) desc → issue_key asc"


# =============================================================================
# 辅助函数：生成维度平均分
# =============================================================================

def compute_dimension_avgs(pages: List[Dict[str, Any]]) -> Dict[str, float]:
    """从页面结果计算各维度平均分"""
    dimension_scores: Dict[str, List[int]] = defaultdict(list)

    for page in pages:
        if page.get("status") != "completed":
            continue

        # 收集各维度分数
        for dim_key, page_key in [
            ("structure", "structure_score"),
            ("answerability", "citation_score"),  # 可引用性用引用分代理
            ("eeat", "entity_score"),  # E-E-A-T 用实体分代理
            ("readability", "readability_score"),
        ]:
            score = page.get(page_key, 0)
            if score is not None and score > 0:
                dimension_scores[dim_key].append(score)

    # 计算平均
    avgs = {}
    for dim, scores in dimension_scores.items():
        if scores:
            avgs[dim] = sum(scores) / len(scores)

    return avgs
