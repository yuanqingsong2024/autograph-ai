"""
网站 SEO/GEO 审计服务

提供网站发现、爬取、分析、报告生成的完整功能。
"""
import asyncio
import re
import xml.etree.ElementTree as ET
from datetime import datetime
from typing import Any, Dict, List, Optional, Set
from urllib.parse import urljoin, urlparse
import logging

import httpx
from sqlalchemy.orm import Session

try:
    from autograph_content_sdk.analyzers.seo import SEOAnalyzer
    from autograph_content_sdk.analyzers.geo_analyzer import GEOAnalyzer
except ImportError:
    import sys
    from pathlib import Path
    project_root = Path(__file__).parent.parent.parent
    sdk_path = project_root / "autograph-content-sdk"
    if str(sdk_path) not in sys.path:
        sys.path.insert(0, str(sdk_path))
    from autograph_content_sdk.analyzers.seo import SEOAnalyzer
    from autograph_content_sdk.analyzers.geo_analyzer import GEOAnalyzer

from backend.models.db_models import WebsiteAuditReport, AuditPage, User

try:
    from backend.core.database import get_db
except ImportError:
    from core.database import get_db

logger = logging.getLogger(__name__)


class WebsiteDiscovery:
    """网站 URL 发现器"""

    def __init__(self, base_url: str, max_pages: int = 100):
        self.base_url = base_url
        self.max_pages = max_pages
        self.parsed_base = urlparse(base_url)
        self.domain = self.parsed_base.netloc

    async def discover_from_sitemap(self) -> List[str]:
        """从 Sitemap 发现 URL"""
        urls = []
        sitemap_url = urljoin(self.base_url, "/sitemap.xml")

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(sitemap_url)
                if response.status_code == 200:
                    urls = self._parse_sitemap(response.text)
                    logger.info(f"从 Sitemap 发现 {len(urls)} 个 URL")
        except Exception as e:
            logger.warning(f"Sitemap 解析失败: {e}")

        return urls[:self.max_pages]

    async def discover_from_robots(self) -> List[str]:
        """从 robots.txt 发现 sitemap 位置"""
        sitemaps = []
        robots_url = urljoin(self.base_url, "/robots.txt")

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(robots_url)
                if response.status_code == 200:
                    # 提取 sitemap 位置
                    for line in response.text.split('\n'):
                        if line.lower().startswith('sitemap:'):
                            sitemap_url = line.split(':', 1)[1].strip()
                            sitemaps.append(sitemap_url)
        except Exception as e:
            logger.warning(f"robots.txt 解析失败: {e}")

        return sitemaps

    async def discover_from_homepage(self) -> List[str]:
        """从首页爬取发现内链"""
        urls = [self.base_url]

        try:
            async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
                response = await client.get(self.base_url)
                if response.status_code == 200:
                    # 提取所有链接
                    link_pattern = r'href=["\']([^"\']+)["\']'
                    for match in re.findall(link_pattern, response.text):
                        full_url = urljoin(self.base_url, match)
                        parsed = urlparse(full_url)

                        # 只保留同域名的页面链接
                        if parsed.netloc == self.domain and not self._is_media_file(parsed.path):
                            if full_url not in urls and len(urls) < self.max_pages:
                                urls.append(full_url)

                    logger.info(f"从首页发现 {len(urls)} 个 URL")
        except Exception as e:
            logger.warning(f"首页爬取失败: {e}")

        return urls

    def _parse_sitemap(self, xml_content: str) -> List[str]:
        """解析 Sitemap XML"""
        urls = []
        try:
            root = ET.fromstring(xml_content)
            # 处理标准 sitemap
            for url in root.iter('url'):
                loc = url.find('loc')
                if loc is not None and loc.text:
                    urls.append(loc.text)
            # 处理 sitemap index
            for sitemap in root.iter('sitemap'):
                loc = sitemap.find('loc')
                if loc is not None and loc.text:
                    # 递归解析子 sitemap
                    child_urls = self._parse_child_sitemap(loc.text)
                    urls.extend(child_urls)
        except ET.ParseError as e:
            logger.error(f"Sitemap XML 解析错误: {e}")

        return list(set(urls))

    def _parse_child_sitemap(self, sitemap_url: str) -> List[str]:
        """解析子 Sitemap"""
        try:
            import urllib.request
            with urllib.request.urlopen(sitemap_url, timeout=30) as response:
                content = response.read().decode('utf-8')
                return self._parse_sitemap(content)
        except Exception as e:
            logger.warning(f"子 Sitemap 解析失败: {e}")
            return []

    def _is_media_file(self, path: str) -> bool:
        """检查是否为媒体文件"""
        media_extensions = {'.jpg', '.jpeg', '.png', '.gif', '.webp', '.svg',
                           '.css', '.js', '.ico', '.woff', '.woff2', '.ttf',
                           '.mp4', '.mp3', '.pdf', '.zip', '.rar'}
        return any(path.lower().endswith(ext) for ext in media_extensions)


class WebsiteCrawler:
    """网站内容爬取器"""

    def __init__(self, concurrency: int = 5):
        self.concurrency = concurrency
        self.jina_base_url = "https://r.jina.ai"

    async def extract_content(self, url: str) -> Dict[str, Any]:
        """使用 Jina Reader 提取页面内容"""
        try:
            jina_url = f"{self.jina_base_url}/{url}"
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.get(jina_url)

                if response.status_code == 200:
                    markdown = response.text
                    return self._parse_markdown(markdown, url)
                else:
                    return {"error": f"HTTP {response.status_code}", "url": url}
        except Exception as e:
            logger.error(f"内容提取失败 {url}: {e}")
            return {"error": str(e), "url": url}

    async def extract_batch(self, urls: List[str],
                           progress_callback: Optional[callable] = None) -> List[Dict[str, Any]]:
        """批量提取内容"""
        results = []
        semaphore = asyncio.Semaphore(self.concurrency)

        async def extract_with_semaphore(url: str, index: int):
            async with semaphore:
                result = await self.extract_content(url)
                if progress_callback:
                    progress_callback(index + 1, len(urls))
                return result

        tasks = [extract_with_semaphore(url, i) for i, url in enumerate(urls)]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        return [r if isinstance(r, dict) else {"error": str(r)} for r in results]

    def _parse_markdown(self, markdown: str, url: str) -> Dict[str, Any]:
        """解析 Markdown 内容"""
        lines = markdown.split('\n')
        title = ""
        content_lines = []

        for line in lines:
            if line.startswith('# ') and not title:
                title = line[2:].strip()
            else:
                content_lines.append(line)

        content = '\n'.join(content_lines).strip()

        # 提取图片
        images = re.findall(r'!\[.*?\]\((.*?)\)', markdown)
        images = [img for img in images if img.startswith('http')]

        # 提取链接
        links = re.findall(r'\[.*?\]\((.*?)\)', markdown)
        links = [link for link in links if link.startswith('http') and
                not any(link.endswith(ext) for ext in ['.jpg', '.png', '.gif'])]

        return {
            "url": url,
            "title": title or url,
            "content": content,
            "markdown": markdown,
            "images": images,
            "links": links,
            "word_count": len(content.split()),
            "error": None
        }


class WebsiteAuditService:
    """网站审计服务"""

    def __init__(self):
        self.seo_analyzer = SEOAnalyzer()
        self.geo_analyzer = GEOAnalyzer()
        self.discovery = None
        self.crawler = WebsiteCrawler()

    async def start_audit(self, db: Session, report_id: int,
                         max_pages: int = 50,
                         progress_callback: Optional[callable] = None) -> Dict[str, Any]:
        """开始网站审计"""
        # 获取报告
        report = db.query(WebsiteAuditReport).filter(WebsiteAuditReport.id == report_id).first()
        if not report:
            return {"error": "报告不存在"}

        try:
            report.status = 'running'
            report.started_at = datetime.now()
            db.commit()

            # URL 发现
            discovery = WebsiteDiscovery(report.url, max_pages)
            urls = await discovery.discover_from_sitemap()

            if not urls:
                # 如果 sitemap 没有内容，尝试从首页发现
                urls = await discovery.discover_from_homepage()

            if not urls:
                raise Exception("无法发现任何页面")

            report.total_pages = len(urls)
            db.commit()

            # 创建页面记录
            page_records = []
            for url in urls:
                page = AuditPage(
                    report_id=report_id,
                    url=url,
                    status='pending'
                )
                db.add(page)
                page_records.append(page)
            db.commit()

            # 批量爬取
            contents = await self.crawler.extract_batch(
                urls,
                progress_callback=lambda current, total: report.analyzed_pages != total and setattr(report, 'analyzed_pages', current) or True
            )

            # 分析每个页面
            all_seo_scores = []
            all_geo_scores = []
            all_issues = []

            for i, (page, content) in enumerate(zip(page_records, contents)):
                try:
                    page.status = 'crawled'
                    page.crawled_at = datetime.now()

                    if content.get('error'):
                        page.status = 'failed'
                        page.error_message = content['error']
                        continue

                    page.title = content.get('title', '')
                    page.word_count = content.get('word_count', 0)

                    # SEO 分析
                    seo_result = self.seo_analyzer.analyze(
                        content=content.get('content', ''),
                        title=page.title
                    )
                    page.seo_result = seo_result
                    page.seo_score = seo_result.get('score', 0)
                    all_seo_scores.append(page.seo_score)

                    # GEO 分析
                    geo_result = self.geo_analyzer.analyze(
                        content=content.get('content', ''),
                        title=page.title
                    )
                    page.geo_result = geo_result
                    page.geo_score = geo_result.get('score', 0)
                    all_geo_scores.append(page.geo_score)

                    # 收集问题
                    issues = self._extract_issues(seo_result, geo_result)
                    page.issues = issues
                    all_issues.extend([{**issue, "url": page.url} for issue in issues])

                    page.status = 'analyzed'
                    page.analyzed_at = datetime.now()

                    if progress_callback:
                        progress_callback(i + 1, len(urls))

                except Exception as e:
                    page.status = 'failed'
                    page.error_message = str(e)
                    logger.error(f"页面分析失败 {page.url}: {e}")

                db.commit()

            # 更新报告
            report.status = 'completed'
            report.completed_at = datetime.now()
            report.analyzed_pages = len([p for p in page_records if p.status == 'analyzed'])
            report.seo_score_avg = str(sum(all_seo_scores) / len(all_seo_scores) if all_seo_scores else 0)
            report.geo_score_avg = str(sum(all_geo_scores) / len(all_geo_scores) if all_geo_scores else 0)

            # 统计问题
            report.issues_critical = len([i for i in all_issues if i.get('severity') == 'critical'])
            report.issues_warning = len([i for i in all_issues if i.get('severity') == 'warning'])
            report.issues_suggestion = len([i for i in all_issues if i.get('severity') == 'suggestion'])

            # 存储完整报告数据
            report.report_data = {
                "summary": {
                    "total_pages": report.total_pages,
                    "analyzed_pages": report.analyzed_pages,
                    "seo_score_avg": round(float(report.seo_score_avg), 1),
                    "geo_score_avg": round(float(report.geo_score_avg), 1),
                },
                "issues_by_type": self._group_issues_by_type(all_issues),
                "top_issues": sorted(all_issues, key=lambda x: x.get('severity', ''))[:20]
            }

            db.commit()

            return {
                "report_id": report_id,
                "status": "completed",
                "total_pages": report.total_pages,
                "analyzed_pages": report.analyzed_pages,
                "seo_score_avg": float(report.seo_score_avg),
                "geo_score_avg": float(report.geo_score_avg),
                "issues": {
                    "critical": report.issues_critical,
                    "warning": report.issues_warning,
                    "suggestion": report.issues_suggestion
                }
            }

        except Exception as e:
            report.status = 'failed'
            report.error_message = str(e)
            db.commit()
            logger.error(f"网站审计失败: {e}")
            return {"error": str(e)}

    def _extract_issues(self, seo_result: Dict, geo_result: Dict) -> List[Dict]:
        """从分析结果中提取问题"""
        issues = []

        # SEO 问题
        for suggestion in seo_result.get('suggestions', []):
            issues.append({
                "type": "seo",
                "severity": self._map_priority_to_severity(suggestion.get('priority', 'medium')),
                "message": suggestion.get('message', ''),
                "action": suggestion.get('action', ''),
                "url": ""
            })

        # GEO 问题
        for suggestion in geo_result.get('suggestions', []):
            issues.append({
                "type": "geo",
                "severity": self._map_priority_to_severity(suggestion.get('priority', 'medium')),
                "message": suggestion.get('message', ''),
                "action": suggestion.get('action', ''),
                "url": ""
            })

        return issues

    def _map_priority_to_severity(self, priority: str) -> str:
        """映射优先级到严重程度"""
        mapping = {
            "high": "critical",
            "medium": "warning",
            "low": "suggestion"
        }
        return mapping.get(priority.lower(), "suggestion")

    def _group_issues_by_type(self, issues: List[Dict]) -> Dict[str, int]:
        """按类型分组问题"""
        grouped = {}
        for issue in issues:
            issue_type = issue.get('type', 'unknown')
            grouped[issue_type] = grouped.get(issue_type, 0) + 1
        return grouped
