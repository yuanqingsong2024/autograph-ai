"""
网站级 GEO 批量审计服务

对整个网站进行系统化的 GEO 分析，生成完整的审计报告和优化建议。
"""
import asyncio
import json
import re
from datetime import datetime
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from urllib.parse import urlparse, urljoin
import logging

logger = logging.getLogger(__name__)

# 尝试导入 SDK
try:
    from autograph_content_sdk.analyzers.geo_analyzer import GEOAnalyzer
    from autograph_content_sdk.analyzers.geo_config import ContentTypeConfig
except ImportError:
    import sys
    from pathlib import Path
    project_root = Path(__file__).parent.parent.parent
    sdk_path = project_root / "autograph-content-sdk"
    if str(sdk_path) not in sys.path:
        sys.path.insert(0, str(sdk_path))
    from autograph_content_sdk.analyzers.geo_analyzer import GEOAnalyzer
    from autograph_content_sdk.analyzers.geo_config import ContentTypeConfig


@dataclass
class PageGEOAnalysis:
    """单页 GEO 分析结果"""
    url: str
    title: str
    word_count: int
    geo_score: int
    grade: str
    entity_score: int
    citation_score: int
    structure_score: int
    readability_score: int
    entities: List[Dict[str, Any]] = field(default_factory=list)
    issues: List[Dict[str, Any]] = field(default_factory=list)
    suggestions: List[Dict[str, Any]] = field(default_factory=list)
    platform_scores: Dict[str, int] = field(default_factory=dict)
    status: str = "pending"  # pending/analyzing/completed/failed
    error: str = ""


@dataclass
class GEOAuditReport:
    """GEO 审计报告"""
    url: str
    domain: str
    audit_time: str
    total_pages: int
    analyzed_pages: int
    
    # 总体评分
    overall_geo_score: int
    overall_grade: str
    
    # 各维度平均分
    avg_entity_score: int
    avg_citation_score: int
    avg_structure_score: int
    avg_readability_score: int
    
    # 问题统计
    pages_with_issues: int
    critical_issues_count: int
    warning_issues_count: int
    suggestion_issues_count: int
    
    # 详细数据
    page_results: List[PageGEOAnalysis] = field(default_factory=list)
    
    # 问题汇总
    common_issues: List[Dict[str, Any]] = field(default_factory=list)
    top_issues: List[Dict[str, Any]] = field(default_factory=list)
    
    # 优化建议
    prioritized_suggestions: List[Dict[str, Any]] = field(default_factory=list)
    
    # 平台适配建议
    platform_recommendations: Dict[str, Any] = field(default_factory=dict)


class WebsiteGEOAuditService:
    """网站 GEO 批量审计服务"""

    def __init__(self):
        self.analyzer = GEOAnalyzer()
        self.crawler = None

    async def audit_website(
        self,
        url: str,
        max_pages: int = 100,
        content_type: str = "article",
        target_platforms: List[str] = None
    ) -> GEOAuditReport:
        """
        对网站进行完整的 GEO 审计

        Args:
            url: 网站 URL
            max_pages: 最大审计页面数
            content_type: 内容类型
            target_platforms: 目标平台列表

        Returns:
            GEOAuditReport: 完整的审计报告
        """
        from urllib.parse import urlparse
        import httpx

        parsed = urlparse(url)
        domain = parsed.netloc or parsed.path

        logger.info(f"Starting GEO audit for {domain}, max {max_pages} pages")

        # 1. 发现网站页面
        pages = await self._discover_pages(url, max_pages)

        if not pages:
            logger.warning(f"No pages discovered for {url}")
            return self._create_empty_report(url, domain)

        # 2. 并行分析每个页面
        page_results = await self._analyze_pages(
            pages,
            content_type,
            target_platforms
        )

        # 3. 生成报告
        report = self._generate_report(
            url=url,
            domain=domain,
            page_results=page_results,
            target_platforms=target_platforms
        )

        logger.info(f"GEO audit completed for {domain}: {report.overall_geo_score} pts")
        return report

    async def _discover_pages(self, url: str, max_pages: int) -> List[Dict[str, str]]:
        """发现网站的所有页面"""
        import httpx

        discovered = []
        visited = set()
        to_visit = [url]

        async with httpx.AsyncClient(
            timeout=30.0,
            follow_redirects=True,
            headers={"User-Agent": "Mozilla/5.0 (compatible; GEOAuditBot/1.0)"}
        ) as client:
            while to_visit and len(discovered) < max_pages:
                current_url = to_visit.pop(0)

                if current_url in visited:
                    continue

                visited.add(current_url)

                try:
                    response = await client.get(current_url)
                    
                    if response.status_code != 200:
                        continue

                    # 检查是否为 HTML 页面
                    content_type = response.headers.get("content-type", "")
                    if "text/html" not in content_type:
                        continue

                    # 提取标题
                    title = self._extract_title(response.text)

                    discovered.append({
                        "url": current_url,
                        "title": title,
                        "html": response.text
                    })

                    # 从 HTML 中提取更多链接
                    if len(discovered) < max_pages:
                        links = self._extract_links(response.text, url)
                        for link in links:
                            if link not in visited and link not in to_visit:
                                to_visit.append(link)

                except Exception as e:
                    logger.debug(f"Failed to fetch {current_url}: {e}")
                    continue

        logger.info(f"Discovered {len(discovered)} pages from {url}")
        return discovered

    async def _analyze_pages(
        self,
        pages: List[Dict[str, str]],
        content_type: str,
        target_platforms: List[str] = None
    ) -> List[PageGEOAnalysis]:
        """并行分析所有页面"""
        
        async def analyze_single(page: Dict[str, str]) -> PageGEOAnalysis:
            try:
                # 提取正文内容
                content = self._extract_main_content(page["html"])

                if len(content) < 100:  # 内容太短，跳过
                    return PageGEOAnalysis(
                        url=page["url"],
                        title=page["title"],
                        word_count=0,
                        geo_score=0,
                        grade="F",
                        entity_score=0,
                        citation_score=0,
                        structure_score=0,
                        readability_score=0,
                        status="failed",
                        error="Content too short"
                    )

                # 调用 GEO 分析
                result = self.analyzer.analyze(
                    content=content,
                    title=page["title"],
                    content_type=content_type
                )

                # 提取平台得分
                platform_scores = {}
                if target_platforms:
                    for platform in target_platforms:
                        ps = result.get("platform_scores", {}).get(platform, {})
                        platform_scores[platform] = ps.get("score", 0)

                return PageGEOAnalysis(
                    url=page["url"],
                    title=page["title"],
                    word_count=len(content),
                    geo_score=result.get("score", 0),
                    grade=result.get("grade", "F"),
                    entity_score=result.get("entity_score", {}).get("score", 0),
                    citation_score=result.get("citation_score", {}).get("score", 0),
                    structure_score=result.get("structure_score", {}).get("score", 0),
                    readability_score=result.get("readability_score", {}).get("score", 0),
                    entities=result.get("entity_score", {}).get("entities", []),
                    issues=result.get("issues", []),
                    suggestions=result.get("suggestions", []),
                    platform_scores=platform_scores,
                    status="completed"
                )

            except Exception as e:
                logger.error(f"Failed to analyze {page['url']}: {e}")
                return PageGEOAnalysis(
                    url=page["url"],
                    title=page["title"],
                    word_count=0,
                    geo_score=0,
                    grade="F",
                    entity_score=0,
                    citation_score=0,
                    structure_score=0,
                    readability_score=0,
                    status="failed",
                    error=str(e)
                )

        # 并发分析（限制并发数）
        semaphore = asyncio.Semaphore(5)
        
        async def analyze_with_limit(page):
            async with semaphore:
                return await analyze_single(page)
        
        results = await asyncio.gather(*[analyze_with_limit(p) for p in pages])
        return list(results)

    def _generate_report(
        self,
        url: str,
        domain: str,
        page_results: List[PageGEOAnalysis],
        target_platforms: List[str] = None
    ) -> GEOAuditReport:
        """生成完整的 GEO 审计报告"""

        # 过滤成功的分析
        successful_results = [r for r in page_results if r.status == "completed"]
        analyzed_pages = len(successful_results)

        if not successful_results:
            return self._create_empty_report(url, domain)

        # 计算平均分
        avg_geo = sum(r.geo_score for r in successful_results) / len(successful_results)
        avg_entity = sum(r.entity_score for r in successful_results) / len(successful_results)
        avg_citation = sum(r.citation_score for r in successful_results) / len(successful_results)
        avg_structure = sum(r.structure_score for r in successful_results) / len(successful_results)
        avg_readability = sum(r.readability_score for r in successful_results) / len(successful_results)

        # 问题统计
        all_issues = []
        for r in successful_results:
            all_issues.extend(r.issues)

        pages_with_issues = len([r for r in successful_results if r.issues])
        critical_count = len([i for i in all_issues if i.get("severity") == "critical"])
        warning_count = len([i for i in all_issues if i.get("severity") == "warning"])
        suggestion_count = len([i for i in all_issues if i.get("severity") == "suggestion"])

        # 汇总常见问题
        common_issues = self._aggregate_common_issues(all_issues)

        # 最需要优化的页面
        top_issues = self._get_top_problem_pages(successful_results)

        # 优先级优化建议
        prioritized = self._prioritize_suggestions(successful_results, common_issues)

        # 平台推荐
        platform_recs = self._generate_platform_recommendations(successful_results, target_platforms)

        # 计算等级
        grade = self._score_to_grade(avg_geo)

        return GEOAuditReport(
            url=url,
            domain=domain,
            audit_time=datetime.now().isoformat(),
            total_pages=len(page_results),
            analyzed_pages=analyzed_pages,
            overall_geo_score=int(avg_geo),
            overall_grade=grade,
            avg_entity_score=int(avg_entity),
            avg_citation_score=int(avg_citation),
            avg_structure_score=int(avg_structure),
            avg_readability_score=int(avg_readability),
            pages_with_issues=pages_with_issues,
            critical_issues_count=critical_count,
            warning_issues_count=warning_count,
            suggestion_issues_count=suggestion_count,
            page_results=successful_results,
            common_issues=common_issues,
            top_issues=top_issues,
            prioritized_suggestions=prioritized,
            platform_recommendations=platform_recs
        )

    def _extract_title(self, html: str) -> str:
        """从 HTML 中提取标题"""
        match = re.search(r'<title[^>]*>([^<]+)</title>', html, re.IGNORECASE)
        if match:
            return match.group(1).strip()
        
        match = re.search(r'<h1[^>]*>([^<]+)</h1>', html, re.IGNORECASE)
        if match:
            return match.group(1).strip()
        
        return "Untitled"

    def _extract_main_content(self, html: str) -> str:
        """提取页面主要内容"""
        # 移除脚本和样式
        html = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.DOTALL | re.IGNORECASE)
        html = re.sub(r'<style[^>]*>.*?</style>', '', html, flags=re.DOTALL | re.IGNORECASE)
        html = re.sub(r'<!--.*?-->', '', html, flags=re.DOTALL)
        
        # 移除导航和页脚
        html = re.sub(r'<nav[^>]*>.*?</nav>', '', html, flags=re.DOTALL | re.IGNORECASE)
        html = re.sub(r'<footer[^>]*>.*?</footer>', '', html, flags=re.DOTALL | re.IGNORECASE)
        html = re.sub(r'<header[^>]*>.*?</header>', '', html, flags=re.DOTALL | re.IGNORECASE)
        
        # 提取 article 或 main 标签内容
        main_content = re.search(r'<article[^>]*>(.*?)</article>', html, re.DOTALL | re.IGNORECASE)
        if main_content:
            html = main_content.group(1)
        
        main_content = re.search(r'<main[^>]*>(.*?)</main>', html, re.DOTALL | re.IGNORECASE)
        if main_content:
            html = main_content.group(1)
        
        # 移除所有 HTML 标签
        content = re.sub(r'<[^>]+>', ' ', html)
        
        # 清理空白
        content = re.sub(r'\s+', ' ', content).strip()
        
        return content

    def _extract_links(self, html: str, base_url: str) -> List[str]:
        """从 HTML 中提取内部链接"""
        from urllib.parse import urlparse
        
        parsed_base = urlparse(base_url)
        base_domain = parsed_base.netloc
        
        links = []
        for match in re.finditer(r'href=["\']([^"\']+)["\']', html):
            href = match.group(1)
            
            # 跳过外部链接和特殊链接
            if href.startswith(('#', 'mailto:', 'tel:', 'javascript:')):
                continue
            
            # 转换为完整 URL
            full_url = urljoin(base_url, href)
            parsed = urlparse(full_url)
            
            # 只保留同域名的内部链接
            if parsed.netloc == base_domain and parsed.scheme in ('http', 'https'):
                links.append(full_url)
        
        return list(set(links))

    def _aggregate_common_issues(self, issues: List[Dict]) -> List[Dict]:
        """汇总常见问题"""
        issue_counts = {}
        
        for issue in issues:
            issue_type = issue.get("type", "unknown")
            if issue_type not in issue_counts:
                issue_counts[issue_type] = {
                    "type": issue_type,
                    "count": 0,
                    "severity": issue.get("severity", "suggestion"),
                    "description": issue.get("message", ""),
                    "affected_pages": []
                }
            
            issue_counts[issue_type]["count"] += 1
            if issue.get("url"):
                issue_counts[issue_type]["affected_pages"].append(issue["url"])
        
        # 按数量排序
        sorted_issues = sorted(
            issue_counts.values(),
            key=lambda x: x["count"],
            reverse=True
        )
        
        return sorted_issues[:10]

    def _get_top_problem_pages(self, results: List[PageGEOAnalysis]) -> List[Dict]:
        """获取问题最多的页面"""
        sorted_results = sorted(
            results,
            key=lambda x: len(x.issues),
            reverse=True
        )
        
        return [
            {
                "url": r.url,
                "title": r.title,
                "geo_score": r.geo_score,
                "issues_count": len(r.issues),
                "top_issues": r.issues[:3]
            }
            for r in sorted_results[:5]
        ]

    def _prioritize_suggestions(
        self,
        results: List[PageGEOAnalysis],
        common_issues: List[Dict]
    ) -> List[Dict]:
        """生成优先级排序的优化建议"""
        suggestions = []
        
        # 基于常见问题生成建议
        for issue in common_issues:
            if issue["severity"] == "critical":
                suggestions.append({
                    "priority": "high",
                    "category": issue["type"],
                    "issue": issue["description"],
                    "action": self._get_fix_action(issue["type"]),
                    "impact": f"影响 {issue['count']} 个页面",
                    "affected_pages": issue["affected_pages"][:5]
                })
            elif issue["severity"] == "warning":
                suggestions.append({
                    "priority": "medium",
                    "category": issue["type"],
                    "issue": issue["description"],
                    "action": self._get_fix_action(issue["type"]),
                    "impact": f"影响 {issue['count']} 个页面",
                    "affected_pages": issue["affected_pages"][:3]
                })
        
        # 添加一般性建议
        suggestions.extend([
            {
                "priority": "medium",
                "category": "entity",
                "issue": "内容实体密度不足",
                "action": "增加品牌名、产品名、地理位置等实体的提及",
                "impact": "提升 AI 引用机会",
                "affected_pages": []
            },
            {
                "priority": "medium",
                "category": "citation",
                "issue": "缺少数据引用和来源标注",
                "action": "添加具体数据、统计数字和权威来源链接",
                "impact": "增强内容可信度",
                "affected_pages": []
            },
            {
                "priority": "low",
                "category": "structure",
                "issue": "结构化程度可提升",
                "action": "使用多级标题、列表、表格等结构化元素",
                "impact": "改善 AI 内容解析",
                "affected_pages": []
            }
        ])
        
        return suggestions

    def _get_fix_action(self, issue_type: str) -> str:
        """获取问题类型的修复建议"""
        actions = {
            "low_entity_density": "增加实体关键词的提及，包括品牌名、产品名、人物名等",
            "missing_faq": "添加 FAQ 常见问题部分，增加被引用的机会",
            "weak_structure": "使用 h2/h3 标题组织内容，添加项目符号列表",
            "poor_readability": "缩短句子长度，增加段落分隔，使用简单词汇",
            "missing_citations": "添加数据引用、统计数字和权威来源链接",
            "no_data_support": "在内容中增加具体数据和分析结果",
            "generic_content": "增加独特的观点和深度分析，避免泛泛而谈",
        }
        return actions.get(issue_type, "根据内容进行针对性优化")

    def _generate_platform_recommendations(
        self,
        results: List[PageGEOAnalysis],
        target_platforms: List[str] = None
    ) -> Dict[str, Any]:
        """生成平台适配建议"""
        if not target_platforms:
            target_platforms = ["doubao", "chatgpt", "claude", "gemini", "perplexity"]
        
        platform_scores = {}
        for r in results:
            for platform, score in r.platform_scores.items():
                if platform not in platform_scores:
                    platform_scores[platform] = []
                platform_scores[platform].append(score)
        
        avg_scores = {
            platform: sum(scores) / len(scores) if scores else 0
            for platform, scores in platform_scores.items()
        }
        
        sorted_platforms = sorted(
            avg_scores.items(),
            key=lambda x: x[1],
            reverse=True
        )
        
        return {
            "rankings": [
                {"platform": p, "score": int(s)} for p, s in sorted_platforms
            ],
            "best_platform": sorted_platforms[0][0] if sorted_platforms else None,
            "recommendation": self._get_platform_recommendation(sorted_platforms)
        }

    def _get_platform_recommendation(self, rankings: List[tuple]) -> str:
        """获取平台推荐说明"""
        if not rankings:
            return "建议优化内容以提升整体 GEO 得分"
        
        best = rankings[0]
        recommendations = {
            "doubao": "适合列表式、结构清晰的内容",
            "chatgpt": "适合段落式、有数据引用的专业内容",
            "claude": "适合长文本、深度分析的内容",
            "gemini": "适合多媒体、多结构的综合内容",
            "perplexity": "适合实时性强、有明确来源的内容",
            "kimi": "适合超长文本、详细分析的内容",
            "wenxin": "适合中文语境、结构化的内容",
            "qwen": "适合技术内容、逻辑清晰的内容",
        }
        
        return recommendations.get(
            best[0],
            f"建议针对 {best[0]} 平台进行优化，当前得分 {best[1]} 分"
        )

    def _score_to_grade(self, score: float) -> str:
        """分数转等级"""
        if score >= 90:
            return "A"
        elif score >= 80:
            return "B"
        elif score >= 70:
            return "C"
        elif score >= 60:
            return "D"
        else:
            return "F"

    def _create_empty_report(self, url: str, domain: str) -> GEOAuditReport:
        """创建空报告"""
        return GEOAuditReport(
            url=url,
            domain=domain,
            audit_time=datetime.now().isoformat(),
            total_pages=0,
            analyzed_pages=0,
            overall_geo_score=0,
            overall_grade="F",
            avg_entity_score=0,
            avg_citation_score=0,
            avg_structure_score=0,
            avg_readability_score=0,
            pages_with_issues=0,
            critical_issues_count=0,
            warning_issues_count=0,
            suggestion_issues_count=0
        )

    def report_to_dict(self, report: GEOAuditReport) -> Dict[str, Any]:
        """将报告转换为字典（用于 JSON 序列化）"""
        return {
            "url": report.url,
            "domain": report.domain,
            "audit_time": report.audit_time,
            "summary": {
                "total_pages": report.total_pages,
                "analyzed_pages": report.analyzed_pages,
                "overall_geo_score": report.overall_geo_score,
                "overall_grade": report.overall_grade,
                "dimension_scores": {
                    "entity": report.avg_entity_score,
                    "citation": report.avg_citation_score,
                    "structure": report.avg_structure_score,
                    "readability": report.avg_readability_score,
                },
                "issues_summary": {
                    "pages_with_issues": report.pages_with_issues,
                    "critical": report.critical_issues_count,
                    "warning": report.warning_issues_count,
                    "suggestion": report.suggestion_issues_count,
                }
            },
            "common_issues": report.common_issues,
            "top_issues": report.top_issues,
            "prioritized_suggestions": report.prioritized_suggestions,
            "platform_recommendations": report.platform_recommendations,
            "pages": [
                {
                    "url": p.url,
                    "title": p.title,
                    "word_count": p.word_count,
                    "geo_score": p.geo_score,
                    "grade": p.grade,
                    "dimension_scores": {
                        "entity": p.entity_score,
                        "citation": p.citation_score,
                        "structure": p.structure_score,
                        "readability": p.readability_score,
                    },
                    "issues": p.issues,
                    "suggestions": p.suggestions,
                    "platform_scores": p.platform_scores,
                }
                for p in report.page_results
            ]
        }
