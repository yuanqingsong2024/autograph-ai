"""
技术 SEO 审计服务

提供技术层面的 SEO 检测，包括：
- 页面速度分析
- Meta 标签检测
- 结构化数据验证
- 死链检测
- 重定向检测
- 移动端适配
"""
import asyncio
import re
from datetime import datetime
from typing import Any, Dict, List, Optional, Set
from urllib.parse import urljoin, urlparse
import logging

import httpx
from bs4 import BeautifulSoup

try:
    import sys
    from pathlib import Path
    project_root = Path(__file__).parent.parent.parent
    sdk_path = project_root / "autograph-content-sdk"
    if str(sdk_path) not in sys.path:
        sys.path.insert(0, str(sdk_path))
except ImportError:
    pass

logger = logging.getLogger(__name__)


class TechnicalSEOChecker:
    """技术 SEO 检查器"""

    # 关键 Meta 标签
    REQUIRED_META = [
        "description",
        "keywords",  # 传统 SEO，但仍有参考价值
        "viewport",  # 移动端必需
    ]

    # Open Graph 标签
    OG_TAGS = [
        "og:title",
        "og:description",
        "og:image",
        "og:url",
        "og:type",
    ]

    # Twitter Card 标签
    TWITTER_TAGS = [
        "twitter:card",
        "twitter:title",
        "twitter:description",
        "twitter:image",
    ]

    # 结构化数据类型
    SCHEMA_TYPES = [
        "Article",
        "NewsArticle",
        "BlogPosting",
        "Product",
        "Organization",
        "WebSite",
        "BreadcrumbList",
        "FAQPage",
    ]

    def __init__(self, timeout: int = 30):
        self.timeout = timeout
        self.jina_base_url = "https://r.jina.ai"

    async def analyze_page(self, url: str, html_content: Optional[str] = None) -> Dict[str, Any]:
        """
        对单个页面进行技术 SEO 分析

        Args:
            url: 页面 URL
            html_content: 可选的 HTML 内容（如果不提供则抓取）

        Returns:
            技术 SEO 分析结果
        """
        try:
            # 获取 HTML 内容
            if html_content is None:
                html_content = await self._fetch_html(url)

            if not html_content:
                return {
                    "url": url,
                    "error": "无法获取页面内容",
                    "score": 0,
                }

            # 解析 HTML
            soup = BeautifulSoup(html_content, 'html.parser')

            # 执行各项检查
            results = {
                "url": url,
                "checked_at": datetime.now().isoformat(),
                "meta_tags": self._check_meta_tags(soup, url),
                "open_graph": self._check_open_graph(soup),
                "twitter_cards": self._check_twitter_cards(soup),
                "structured_data": self._check_structured_data(soup),
                "mobile_friendly": self._check_mobile_friendly(soup),
                "page_speed_hints": self._analyze_page_speed_hints(soup, html_content),
                "canonical": self._check_canonical(soup, url),
                "robots_directives": self._check_robots_directives(soup),
                "hreflang": self._check_hreflang(soup),
                "score": 0,
                "issues": [],
            }

            # 计算总分
            results["score"] = self._calculate_score(results)
            results["grade"] = self._get_grade(results["score"])

            return results

        except Exception as e:
            logger.error(f"技术 SEO 分析失败 {url}: {e}")
            return {
                "url": url,
                "error": str(e),
                "score": 0,
            }

    async def analyze_batch(self, urls: List[str], concurrency: int = 5) -> List[Dict[str, Any]]:
        """批量分析多个页面的技术 SEO"""
        semaphore = asyncio.Semaphore(concurrency)

        async def analyze_one(url: str):
            async with semaphore:
                # 使用 Jina Reader 获取完整 HTML
                try:
                    jina_url = f"{self.jina_base_url}/{url}?full-content=true"
                    async with httpx.AsyncClient(timeout=self.timeout) as client:
                        response = await client.get(jina_url)
                        html_content = response.text if response.status_code == 200 else None
                except Exception:
                    html_content = None

                return await self.analyze_page(url, html_content)

        tasks = [analyze_one(url) for url in urls]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        return [
            r if isinstance(r, dict) else {"error": str(r)}
            for r in results
        ]

    async def _fetch_html(self, url: str) -> Optional[str]:
        """获取页面 HTML"""
        try:
            async with httpx.AsyncClient(timeout=self.timeout, follow_redirects=True) as client:
                response = await client.get(url)
                if response.status_code == 200:
                    return response.text
        except Exception as e:
            logger.warning(f"页面抓取失败 {url}: {e}")
        return None

    def _check_meta_tags(self, soup: BeautifulSoup, url: str) -> Dict[str, Any]:
        """检查 Meta 标签"""
        result = {
            "title": {"found": False, "value": "", "length": 0, "issues": []},
            "description": {"found": False, "value": "", "length": 0, "issues": []},
            "viewport": {"found": False, "issues": []},
            "charset": {"found": False, "value": ""},
        }

        # Title
        title_tag = soup.find('title')
        if title_tag and title_tag.string:
            result["title"]["found"] = True
            result["title"]["value"] = title_tag.string.strip()
            result["title"]["length"] = len(result["title"]["value"])

            if result["title"]["length"] < 30:
                result["title"]["issues"].append("标题过短（建议 30-60 字符）")
            elif result["title"]["length"] > 60:
                result["title"]["issues"].append("标题过长（建议不超过 60 字符）")
            if result["title"]["value"] != result["title"]["value"].lower():
                result["title"]["issues"].append("标题建议首字母大写")

        # Description
        desc_tag = soup.find('meta', attrs={'name': 'description'})
        if desc_tag and desc_tag.get('content'):
            result["description"]["found"] = True
            result["description"]["value"] = desc_tag['content'].strip()
            result["description"]["length"] = len(result["description"]["value"])

            if result["description"]["length"] < 120:
                result["description"]["issues"].append("描述过短（建议 120-160 字符）")
            elif result["description"]["length"] > 160:
                result["description"]["issues"].append("描述过长（建议不超过 160 字符）")
        else:
            result["description"]["issues"].append("缺少 Meta Description")

        # Viewport
        viewport_tag = soup.find('meta', attrs={'name': 'viewport'})
        if viewport_tag:
            result["viewport"]["found"] = True
        else:
            result["viewport"]["issues"].append("缺少 Viewport Meta 标签（影响移动端显示）")

        # Charset
        charset_tag = soup.find('meta', attrs={'charset': True})
        if charset_tag:
            result["charset"]["found"] = True
            result["charset"]["value"] = charset_tag.get('charset', '').lower()
        else:
            # 检查 http-equiv
            equiv_tag = soup.find('meta', attrs={'http-equiv': 'Content-Type'})
            if equiv_tag:
                result["charset"]["found"] = True
                content = equiv_tag.get('content', '')
                match = re.search(r'charset=([\w-]+)', content)
                if match:
                    result["charset"]["value"] = match.group(1)

        return result

    def _check_open_graph(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """检查 Open Graph 标签"""
        result = {tag: {"found": False, "value": ""} for tag in self.OG_TAGS}
        missing = []

        for tag in self.OG_TAGS:
            og_tag = soup.find('meta', attrs={'property': tag})
            if og_tag and og_tag.get('content'):
                result[tag]["found"] = True
                result[tag]["value"] = og_tag['content'][:100]  # 截断显示

        # 计算覆盖率
        found_count = sum(1 for v in result.values() if v["found"])
        result["coverage"] = found_count / len(self.OG_TAGS) * 100
        result["missing"] = [tag for tag in self.OG_TAGS if not result[tag]["found"]]

        return result

    def _check_twitter_cards(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """检查 Twitter Card 标签"""
        result = {tag: {"found": False, "value": ""} for tag in self.TWITTER_TAGS}

        for tag in self.TWITTER_TAGS:
            tw_tag = soup.find('meta', attrs={'name': tag})
            if tw_tag and tw_tag.get('content'):
                result[tag]["found"] = True
                result[tag]["value"] = tw_tag['content'][:100]

        found_count = sum(1 for v in result.values() if v["found"])
        result["coverage"] = found_count / len(self.TWITTER_TAGS) * 100
        result["missing"] = [tag for tag in self.TWITTER_TAGS if not result[tag]["found"]]

        return result

    def _check_structured_data(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """检查结构化数据"""
        result = {
            "found": False,
            "types": [],
            "valid": True,
            "issues": [],
            "data": [],
        }

        # 查找 JSON-LD 脚本
        jsonld_scripts = soup.find_all('script', attrs={'type': 'application/ld+json'})

        if not jsonld_scripts:
            result["issues"].append("未找到结构化数据（JSON-LD）")
            return result

        result["found"] = True

        import json
        for script in jsonld_scripts:
            try:
                data = json.loads(script.string)
                if isinstance(data, list):
                    items = data
                elif isinstance(data, dict) and "@graph" in data:
                    items = data["@graph"]
                else:
                    items = [data]

                for item in items:
                    item_type = item.get("@type", "")
                    if isinstance(item_type, list):
                        item_type = ", ".join(item_type)
                    result["types"].append(item_type)
                    result["data"].append({
                        "type": item_type,
                        "properties": list(item.keys())[:10],  # 只取前10个属性
                    })

                    # 验证必需属性
                    self._validate_schema_type(item, item_type, result)

            except json.JSONDecodeError:
                result["issues"].append("JSON-LD 格式错误")
                result["valid"] = False

        # 去重
        result["types"] = list(set(result["types"]))

        return result

    def _validate_schema_type(self, item: Dict, item_type: str, result: Dict):
        """验证结构化数据类型特定的必需属性"""
        required_by_type = {
            "Article": ["headline", "author", "datePublished"],
            "NewsArticle": ["headline", "author", "datePublished", "publisher"],
            "BlogPosting": ["headline", "author", "datePublished"],
            "Product": ["name", "image", "price"],
            "Organization": ["name", "url", "logo"],
            "WebSite": ["name", "url"],
        }

        if item_type in required_by_type:
            missing = [prop for prop in required_by_type[item_type] if prop not in item]
            if missing:
                result["issues"].append(f"{item_type} 缺少属性: {', '.join(missing)}")

    def _check_mobile_friendly(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """检查移动端适配"""
        result = {
            "viewport_found": False,
            "tap_highlight": None,
            "text_size_adjust": None,
            "issues": [],
        }

        # Viewport
        viewport = soup.find('meta', attrs={'name': 'viewport'})
        if viewport:
            result["viewport_found"] = True
            content = viewport.get('content', '')
            if 'width=device-width' not in content:
                result["issues"].append("Viewport 未设置 width=device-width")
            if 'initial-scale=1' not in content:
                result["issues"].append("Viewport 未设置 initial-scale=1")

        # 检查触控优化
        for tag in soup.find_all(attrs={'ontouchstart': True}):
            result["tap_highlight"] = "使用触控事件（需确保样式正确）"

        # 检查字体大小
        style_tags = soup.find_all('style')
        if any('font-size: 10px' in str(tag) or 'font-size: 11px' in str(tag) for tag in style_tags):
            result["issues"].append("存在过小的字体（可能影响移动端阅读）")

        return result

    def _analyze_page_speed_hints(self, soup: BeautifulSoup, html_content: str) -> Dict[str, Any]:
        """分析页面速度优化提示"""
        result = {
            "image_optimization": {"issues": [], "score": 100},
            "css_optimization": {"issues": [], "score": 100},
            "js_optimization": {"issues": [], "score": 100},
            "render_blocking": {"issues": [], "score": 100},
        }

        # 图片优化
        images = soup.find_all('img')
        for img in images:
            if not img.get('alt'):
                result["image_optimization"]["issues"].append("图片缺少 Alt 属性")
            if img.get('loading') != 'lazy' and not img.get('src', '').startswith('data:'):
                # 检查是否为 above-the-fold 图片
                parent = img.parent
                if parent and parent.name not in ['a', 'picture']:
                    result["image_optimization"]["issues"].append("非懒加载图片建议添加 loading=\"lazy\"")

        if len(images) == 0:
            result["image_optimization"]["score"] = 100
        elif result["image_optimization"]["issues"]:
            result["image_optimization"]["score"] = max(0, 100 - len(result["image_optimization"]["issues"]) * 10)

        # CSS 优化
        inline_styles = soup.find_all('style')
        if len(inline_styles) > 5:
            result["css_optimization"]["issues"].append(f"存在 {len(inline_styles)} 个内联样式块，建议合并或外部化")
            result["css_optimization"]["score"] = max(0, 100 - len(inline_styles) * 5)

        # JS 优化
        scripts = soup.find_all('script', attrs={'src': True})
        blocking_scripts = [s for s in scripts if not s.get('async') and not s.get('defer')]
        if len(blocking_scripts) > 3:
            result["js_optimization"]["issues"].append(f"存在 {len(blocking_scripts)} 个阻塞脚本，建议添加 async 或 defer")
            result["js_optimization"]["score"] = max(0, 100 - len(blocking_scripts) * 5)

        # 预加载提示
        preloads = soup.find_all('link', attrs={'rel': 'preload'})
        if not preloads:
            result["render_blocking"]["issues"].append("建议添加关键资源预加载（preload）")

        # DNS 预取
        prefetch = soup.find_all('link', attrs={'rel': 'prefetch'})
        if not prefetch:
            result["render_blocking"]["issues"].append("建议添加外部链接预取（prefetch）")

        return result

    def _check_canonical(self, soup: BeautifulSoup, url: str) -> Dict[str, Any]:
        """检查 Canonical 标签"""
        result = {
            "found": False,
            "value": "",
            "correct": True,
            "issues": [],
        }

        canonical = soup.find('link', attrs={'rel': 'canonical'})
        if canonical and canonical.get('href'):
            result["found"] = True
            result["value"] = canonical['href']

            # 检查是否指向正确的 URL
            parsed_canonical = urlparse(canonical['href'])
            parsed_url = urlparse(url)

            if parsed_canonical.netloc and parsed_canonical.netloc != parsed_url.netloc:
                result["correct"] = False
                result["issues"].append("Canonical 指向不同域名")

        return result

    def _check_robots_directives(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """检查 Robots Meta 指令"""
        result = {
            "index": None,
            "follow": None,
            "archive": None,
            "snippets": None,
            "issues": [],
        }

        robots_meta = soup.find_all('meta', attrs={'name': 'robots'})
        if robots_meta:
            for meta in robots_meta:
                content = meta.get('content', '').lower()
                if 'noindex' in content:
                    result["index"] = False
                if 'index' in content:
                    result["index"] = True
                if 'nofollow' in content:
                    result["follow"] = False
                if 'follow' in content:
                    result["follow"] = True
                if 'noarchive' in content:
                    result["archive"] = False
                if 'nosnippet' in content:
                    result["snippets"] = False
        else:
            result["issues"].append("未设置 Robots Meta（建议明确声明）")

        return result

    def _check_hreflang(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """检查 hreflang 标签"""
        result = {
            "found": False,
            "languages": [],
            "self_referential": False,
            "issues": [],
        }

        # 检查 link 标签
        hreflang_tags = soup.find_all('link', attrs={'rel': 'alternate', 'hreflang': True})
        if hreflang_tags:
            result["found"] = True
            for tag in hreflang_tags:
                result["languages"].append(tag.get('hreflang'))

        # 检查 HTML lang 属性
        html_tag = soup.find('html')
        if html_tag:
            lang = html_tag.get('lang', '')
            if lang:
                result["found"] = True
                if lang not in result["languages"]:
                    result["languages"].append(lang)

        return result

    def _calculate_score(self, results: Dict[str, Any]) -> int:
        """计算技术 SEO 总分"""
        scores = []

        # Meta 标签 (25%)
        meta_score = 100
        if not results["meta_tags"]["title"]["found"]:
            meta_score -= 20
        elif results["meta_tags"]["title"]["issues"]:
            meta_score -= len(results["meta_tags"]["title"]["issues"]) * 5

        if not results["meta_tags"]["description"]["found"]:
            meta_score -= 20
        elif results["meta_tags"]["description"]["issues"]:
            meta_score -= len(results["meta_tags"]["description"]["issues"]) * 5

        if not results["meta_tags"]["viewport"]["found"]:
            meta_score -= 10

        scores.append(("meta", max(0, meta_score), 0.25))

        # Open Graph (15%)
        og_coverage = results["open_graph"].get("coverage", 0)
        scores.append(("og", og_coverage, 0.15))

        # 结构化数据 (15%)
        schema_score = 0
        if results["structured_data"]["found"]:
            schema_score = 50
            if results["structured_data"]["valid"]:
                schema_score += 30
            if not results["structured_data"]["issues"]:
                schema_score += 20
        scores.append(("schema", schema_score, 0.15))

        # 移动端适配 (15%)
        mobile_score = 100
        if not results["mobile_friendly"]["viewport_found"]:
            mobile_score -= 30
        mobile_score -= len(results["mobile_friendly"].get("issues", [])) * 10
        scores.append(("mobile", max(0, mobile_score), 0.15))

        # 页面速度 (20%)
        speed_score = 100
        for key in ["image_optimization", "css_optimization", "js_optimization"]:
            speed_score -= (100 - results["page_speed_hints"].get(key, {}).get("score", 100))
        scores.append(("speed", max(0, speed_score), 0.20))

        # Canonical + hreflang (10%)
        canonical_score = 100
        if not results["canonical"]["found"]:
            canonical_score -= 30
        elif not results["canonical"]["correct"]:
            canonical_score -= 50
        scores.append(("canonical", max(0, canonical_score), 0.10))

        # 加权平均
        total = sum(score * weight for _, score, weight in scores)
        return int(total)

    def _get_grade(self, score: int) -> str:
        """获取等级"""
        if score >= 90:
            return "A"
        elif score >= 80:
            return "B"
        elif score >= 70:
            return "C"
        elif score >= 60:
            return "D"
        return "F"


class TechnicalSEOAuditService:
    """技术 SEO 审计服务"""

    def __init__(self):
        self.checker = TechnicalSEOChecker()

    async def audit_urls(self, urls: List[str], concurrency: int = 5) -> Dict[str, Any]:
        """
        批量审计多个 URL 的技术 SEO

        Args:
            urls: URL 列表
            concurrency: 并发数

        Returns:
            审计汇总结果
        """
        results = await self.checker.analyze_batch(urls, concurrency)

        # 汇总统计
        valid_results = [r for r in results if "error" not in r]
        scores = [r.get("score", 0) for r in valid_results]

        # 按类型分组问题
        issues_by_type = {
            "meta": [],
            "og": [],
            "schema": [],
            "mobile": [],
            "speed": [],
            "canonical": [],
        }

        for result in valid_results:
            url = result.get("url", "")

            # Meta 问题
            for issue in result.get("meta_tags", {}).get("title", {}).get("issues", []):
                issues_by_type["meta"].append({"url": url, "issue": issue})
            for issue in result.get("meta_tags", {}).get("description", {}).get("issues", []):
                issues_by_type["meta"].append({"url": url, "issue": issue})

            # OG 问题
            for tag in result.get("open_graph", {}).get("missing", []):
                issues_by_type["og"].append({"url": url, "issue": f"缺少 {tag}"})

            # Schema 问题
            for issue in result.get("structured_data", {}).get("issues", []):
                issues_by_type["schema"].append({"url": url, "issue": issue})

            # 移动端问题
            for issue in result.get("mobile_friendly", {}).get("issues", []):
                issues_by_type["mobile"].append({"url": url, "issue": issue})

            # 速度问题
            for key in ["image_optimization", "css_optimization", "js_optimization"]:
                for issue in result.get("page_speed_hints", {}).get(key, {}).get("issues", []):
                    issues_by_type["speed"].append({"url": url, "issue": issue})

            # Canonical 问题
            if not result.get("canonical", {}).get("found"):
                issues_by_type["canonical"].append({"url": url, "issue": "缺少 Canonical 标签"})

        return {
            "total_urls": len(urls),
            "analyzed_urls": len(valid_results),
            "failed_urls": len(urls) - len(valid_results),
            "average_score": sum(scores) / len(scores) if scores else 0,
            "scores": scores,
            "results": results,
            "issues_summary": {
                "meta": len(issues_by_type["meta"]),
                "og": len(issues_by_type["og"]),
                "schema": len(issues_by_type["schema"]),
                "mobile": len(issues_by_type["mobile"]),
                "speed": len(issues_by_type["speed"]),
                "canonical": len(issues_by_type["canonical"]),
            },
            "issues_by_type": issues_by_type,
        }
