"""
竞争对手分析服务

提供竞争对手发现、差距分析、内容差距识别等功能。
"""
import asyncio
import re
from datetime import datetime
from typing import Any, Dict, List, Optional, Set
from urllib.parse import urlparse
import logging

import httpx

try:
    import sys
    from pathlib import Path
    project_root = Path(__file__).parent.parent.parent
    sdk_path = project_root / "autograph-content-sdk"
    if str(sdk_path) not in sys.path:
        sys.path.insert(0, str(sdk_path))
except ImportError:
    pass

# 全站唯一中文统计口径（BE-4）：字数/字符数一律走共享工具，⛔ 禁止 len(content.split())
try:
    from autograph_content_sdk.analyzers.chinese_text_stats import count_words_cn
except Exception:  # pragma: no cover - SDK 不可用时退化为空实现，避免导入期崩溃
    def count_words_cn(content: str) -> Dict[str, int]:
        return {"chinese_chars": 0, "english_words": 0, "digit_words": 0,
                "total_words": 0, "char_count": 0, "sentence_count": 0}

logger = logging.getLogger(__name__)


class CompetitorAnalysisService:
    """竞争对手分析服务"""

    def __init__(self, timeout: int = 30):
        self.timeout = timeout
        self.jina_base_url = "https://r.jina.ai"

    async def discover_competitors(
        self,
        url: str,
        keywords: List[str],
        max_competitors: int = 10
    ) -> Dict[str, Any]:
        """
        发现竞争对手

        基于关键词搜索结果发现竞争对手网站。

        Args:
            url: 目标网站 URL
            keywords: 核心关键词列表
            max_competitors: 最大竞争对手数量

        Returns:
            竞争对手列表及分析
        """
        target_domain = urlparse(url).netloc
        competitors = {}
        seen_domains = set()

        # 添加目标域名避免重复
        seen_domains.add(target_domain)

        # 对每个关键词搜索并提取竞争对手
        for keyword in keywords[:5]:  # 限制搜索次数
            try:
                results = await self._search_keyword(keyword)
                for result in results[:10]:
                    domain = result.get("domain", "")
                    if domain and domain not in seen_domains:
                        seen_domains.add(domain)
                        if len(competitors) < max_competitors:
                            competitors[domain] = {
                                "domain": domain,
                                "titles": [result.get("title", "")],
                                "keywords_ranking": [keyword],
                                "authority_score": result.get("authority", 50),
                                "url": result.get("url", ""),
                            }
                        else:
                            # 更新关键词关联
                            if domain in competitors:
                                competitors[domain]["keywords_ranking"].append(keyword)
            except Exception as e:
                logger.warning(f"关键词搜索失败 {keyword}: {e}")

        # 计算综合评分
        for domain, comp in competitors.items():
            comp["keyword_count"] = len(comp["keywords_ranking"])
            comp["overall_score"] = min(100, comp["authority_score"] + comp["keyword_count"] * 5)

        # 按评分排序
        sorted_competitors = sorted(
            competitors.values(),
            key=lambda x: x["overall_score"],
            reverse=True
        )

        return {
            "target_domain": target_domain,
            "target_url": url,
            "competitors_found": len(sorted_competitors),
            "competitors": sorted_competitors,
            "analyzed_at": datetime.now().isoformat(),
        }

    async def _search_keyword(self, keyword: str) -> List[Dict[str, Any]]:
        """搜索关键词并返回结果"""
        results = []

        try:
            # 简化处理，实际应该调用搜索 API
            search_url = f"https://www.google.com/search?q={keyword}"

            async with httpx.AsyncClient(timeout=self.timeout, follow_redirects=True) as client:
                response = await client.get(search_url)
                if response.status_code == 200:
                    content = response.text
                    # 简化解析
                    urls = re.findall(r'href="(/url\?q=([^"]+))"', content)
                    for url, _ in urls[:10]:
                        parsed = urlparse(url)
                        results.append({
                            "url": url,
                            "domain": parsed.netloc,
                            "title": "",
                            "authority": 50,  # 简化估算
                        })
        except Exception as e:
            logger.warning(f"搜索失败: {e}")

        return results

    async def compare_sites(
        self,
        target_url: str,
        competitor_urls: List[str]
    ) -> Dict[str, Any]:
        """
        网站对比分析

        对比目标网站与竞争对手的各项 SEO/GEO 指标。

        Args:
            target_url: 目标网站 URL
            competitor_urls: 竞争对手 URL 列表

        Returns:
            对比分析结果
        """
        all_urls = [target_url] + competitor_urls

        # 并行分析所有网站
        analysis_tasks = [
            self._analyze_single_site(url)
            for url in all_urls
        ]
        analyses = await asyncio.gather(*analysis_tasks, return_exceptions=True)

        # 整理结果
        results = {
            "target_url": target_url,
            "competitors": [],
            "comparison": {},
            "gaps": [],
            "analyzed_at": datetime.now().isoformat(),
        }

        target_analysis = None
        competitor_analyses = []

        for url, analysis in zip(all_urls, analyses):
            if isinstance(analysis, dict):
                if url == target_url:
                    target_analysis = analysis
                else:
                    competitor_analyses.append(analysis)

        if not target_analysis:
            return {"error": "无法分析目标网站"}

        results["target"] = target_analysis

        # 对比分析
        for comp in competitor_analyses:
            if isinstance(comp, dict):
                comparison = self._compare_two_sites(target_analysis, comp)
                results["competitors"].append({
                    "url": comp["url"],
                    "analysis": comp,
                    "comparison": comparison,
                })

        # 计算平均分
        if competitor_analyses:
            avg_seo = sum(c.get("seo_score", 0) for c in competitor_analyses) / len(competitor_analyses)
            avg_geo = sum(c.get("geo_score", 0) for c in competitor_analyses) / len(competitor_analyses)

            results["comparison"] = {
                "avg_competitor_seo": avg_seo,
                "avg_competitor_geo": avg_geo,
                "target_vs_competitors": {
                    "seo_gap": target_analysis.get("seo_score", 0) - avg_seo,
                    "geo_gap": target_analysis.get("geo_score", 0) - avg_geo,
                }
            }

            # 识别差距
            if target_analysis.get("seo_score", 0) < avg_seo:
                results["gaps"].append({
                    "type": "seo",
                    "severity": "high",
                    "message": f"SEO 得分低于竞争对手平均水平（{avg_seo:.1f} vs {target_analysis.get('seo_score', 0):.1f}）",
                    "recommendation": "优化页面内容质量和结构化数据",
                })

            if target_analysis.get("geo_score", 0) < avg_geo:
                results["gaps"].append({
                    "type": "geo",
                    "severity": "high",
                    "message": f"GEO 得分低于竞争对手平均水平（{avg_geo:.1f} vs {target_analysis.get('geo_score', 0):.1f}）",
                    "recommendation": "增加实体引用和数据支撑内容",
                })

        return results

    async def _analyze_single_site(self, url: str) -> Dict[str, Any]:
        """分析单个网站的 SEO/GEO 指标"""
        result = {
            "url": url,
            "domain": urlparse(url).netloc,
            "accessible": False,
            "seo_score": 0,
            "geo_score": 0,
            "factors": {},
        }

        try:
            async with httpx.AsyncClient(timeout=self.timeout, follow_redirects=True) as client:
                response = await client.get(url)
                if response.status_code == 200:
                    result["accessible"] = True
                    content = response.text

                    # 简化的 SEO 分析
                    result["seo_score"] = self._calculate_basic_seo_score(content, url)
                    result["geo_score"] = self._calculate_basic_geo_score(content)

                    # 提取关键因素（word_count 走全站共享中文统计口径：先剥 HTML 标签再统计）
                    visible_text = re.sub(r"<[^>]+>", " ", content)
                    visible_text = re.sub(r"\s+", " ", visible_text)
                    result["factors"] = {
                        "has_title": "<title" in content.lower(),
                        "has_meta_description": 'name="description"' in content.lower(),
                        "has_viewport": 'name="viewport"' in content.lower(),
                        "has_schema": "application/ld+json" in content,
                        "has_og_tags": 'property="og:' in content,
                        "word_count": count_words_cn(visible_text)["total_words"],
                    }

        except Exception as e:
            logger.warning(f"网站分析失败 {url}: {e}")
            result["error"] = str(e)

        return result

    def _calculate_basic_seo_score(self, content: str, url: str) -> float:
        """计算基本 SEO 得分"""
        score = 0

        # Title
        if "<title" in content.lower():
            score += 20

        # Meta description
        if 'name="description"' in content.lower():
            score += 15

        # Viewport
        if 'name="viewport"' in content.lower():
            score += 10

        # H1 标签
        if content.lower().count("<h1") > 0:
            score += 10

        # 图片 Alt
        if 'alt="' in content.lower():
            score += 10

        # 结构化数据
        if "application/ld+json" in content:
            score += 15

        # HTTPS
        if url.startswith("https"):
            score += 10

        # URL 结构
        if len(url) < 100:
            score += 10

        return min(100, score)

    def _calculate_basic_geo_score(self, content: str) -> float:
        """计算基本 GEO 得分"""
        score = 50  # 基础分

        # 实体识别（简化）
        entity_patterns = [
            r"[\u4e00-\u9fa5]{2,4}(公司|集团|机构|组织)",  # 机构名
            r"\d+%|\d+万|\d+亿",  # 数据
            r"[\u4e00-\u9fa5]{2,}(认为|指出|表示|说道)",  # 引用
        ]

        for pattern in entity_patterns:
            if re.search(pattern, content):
                score += 5

        # FAQ 结构
        if re.search(r"Q[：:]|问题[：:]", content):
            score += 10

        # 列表结构
        if re.search(r"^\s*[-*\d]+\s+", content, re.MULTILINE):
            score += 10

        # 代码块
        if "<code" in content.lower() or "```" in content:
            score += 5

        return min(100, score)

    def _compare_two_sites(self, site_a: Dict, site_b: Dict) -> Dict[str, Any]:
        """对比两个网站"""
        comparison = {
            "seo_comparison": {
                "site_a_score": site_a.get("seo_score", 0),
                "site_b_score": site_b.get("seo_score", 0),
                "winner": "a" if site_a.get("seo_score", 0) > site_b.get("seo_score", 0) else "b",
                "gap": abs(site_a.get("seo_score", 0) - site_b.get("seo_score", 0)),
            },
            "geo_comparison": {
                "site_a_score": site_a.get("geo_score", 0),
                "site_b_score": site_b.get("geo_score", 0),
                "winner": "a" if site_a.get("geo_score", 0) > site_b.get("geo_score", 0) else "b",
                "gap": abs(site_a.get("geo_score", 0) - site_b.get("geo_score", 0)),
            },
            "factors_comparison": {},
        }

        # 因素对比
        factors_a = site_a.get("factors", {})
        factors_b = site_b.get("factors", {})

        for factor in ["has_title", "has_meta_description", "has_viewport", "has_schema", "has_og_tags"]:
            a_val = factors_a.get(factor, False)
            b_val = factors_b.get(factor, False)
            if a_val != b_val:
                comparison["factors_comparison"][factor] = {
                    "site_a": a_val,
                    "site_b": b_val,
                    "winner": "a" if a_val else "b",
                }

        return comparison

    async def find_content_gaps(
        self,
        target_url: str,
        competitor_urls: List[str]
    ) -> Dict[str, Any]:
        """
        识别内容差距

        发现竞争对手有但目标网站没有覆盖的关键词/主题。

        Args:
            target_url: 目标网站 URL
            competitor_urls: 竞争对手 URL 列表

        Returns:
            内容差距分析结果
        """
        # 获取目标网站内容
        target_content = await self._fetch_content(target_url)
        target_keywords = self._extract_keywords_from_content(target_content)

        # 获取竞争对手内容
        competitor_keywords_sets = []
        for comp_url in competitor_urls:
            content = await self._fetch_content(comp_url)
            if content:
                keywords = self._extract_keywords_from_content(content)
                competitor_keywords_sets.append(set(keywords))

        # 计算差距
        target_keyword_set = set(target_keywords)
        all_competitor_keywords = set()
        for kw_set in competitor_keywords_sets:
            all_competitor_keywords.update(kw_set)

        # 找出竞争对手有而目标没有的关键词
        gaps = all_competitor_keywords - target_keyword_set

        # 优先显示多个竞争对手都有的关键词
        keyword_competitor_count = {}
        for kw_set in competitor_keywords_sets:
            for kw in kw_set:
                if kw in gaps:
                    keyword_competitor_count[kw] = keyword_competitor_count.get(kw, 0) + 1

        # 按出现频率排序
        sorted_gaps = sorted(
            keyword_competitor_count.items(),
            key=lambda x: x[1],
            reverse=True
        )

        return {
            "target_url": target_url,
            "competitors_analyzed": len(competitor_urls),
            "target_keyword_count": len(target_keywords),
            "total_gap_keywords": len(gaps),
            "priority_gaps": [
                {
                    "keyword": kw,
                    "competitor_count": count,
                    "priority": "high" if count >= len(competitor_urls) * 0.5 else "medium",
                }
                for kw, count in sorted_gaps[:50]
            ],
            "all_gaps": list(gaps)[:100],
            "recommendations": self._generate_gap_recommendations(sorted_gaps[:10]),
            "analyzed_at": datetime.now().isoformat(),
        }

    async def _fetch_content(self, url: str) -> Optional[str]:
        """获取页面内容"""
        try:
            async with httpx.AsyncClient(timeout=self.timeout, follow_redirects=True) as client:
                response = await client.get(url)
                if response.status_code == 200:
                    return response.text
        except Exception as e:
            logger.warning(f"内容获取失败 {url}: {e}")
        return None

    def _extract_keywords_from_content(self, content: str) -> List[str]:
        """从内容中提取关键词"""
        keywords = []

        if not content:
            return keywords

        # 提取标题
        title_match = re.search(r'<title>([^<]+)</title>', content, re.IGNORECASE)
        if title_match:
            keywords.append(title_match.group(1).strip())

        # 提取 meta keywords
        meta_match = re.search(
            r'<meta\s+name="keywords"\s+content="([^"]+)"',
            content,
            re.IGNORECASE
        )
        if meta_match:
            keywords.extend([k.strip() for k in meta_match.group(1).split(",")])

        # 提取 H1-H3 标题
        headings = re.findall(r'<h[1-3][^>]*>([^<]+)</h[1-3]>', content, re.IGNORECASE)
        keywords.extend(headings)

        return list(set(keywords))

    def _generate_gap_recommendations(self, gaps: List[tuple]) -> List[Dict[str, str]]:
        """生成差距优化建议"""
        recommendations = []

        for keyword, count in gaps:
            recommendations.append({
                "keyword": keyword,
                "reason": f"该关键词被 {count} 个竞争对手使用",
                "suggestion": f"建议创建以「{keyword}」为主题的内容页面",
                "priority": "high" if count >= 3 else "medium",
            })

        return recommendations

    async def analyze_backlinks(
        self,
        url: str
    ) -> Dict[str, Any]:
        """
        分析反向链接（简化版）

        注意：完整的反向链接分析需要第三方 API（如 Ahrefs、Moz）

        Args:
            url: 要分析的 URL

        Returns:
            简化的反向链接分析结果
        """
        domain = urlparse(url).netloc

        return {
            "url": url,
            "domain": domain,
            "note": "完整的反向链接分析需要接入第三方 SEO API（如 Ahrefs、Moz、SEMrush）",
            "estimated_metrics": {
                "domain_authority": 30,  # 估算值
                "backlink_count": 0,
                "referring_domains": 0,
            },
            "recommendations": [
                "接入 Ahrefs 或 Moz API 获取准确数据",
                "使用 Google Search Console 获取网站自身的外链数据",
                "定期监控竞争对手的外链变化",
            ],
            "analyzed_at": datetime.now().isoformat(),
        }
