"""
网站 SEO/GEO 审计服务

提供网站发现、爬取、分析、报告生成的完整功能。
"""
import asyncio
import json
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
    from backend.core.database import get_db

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
                # B-S5：失败原因必须可读且可操作，不能只回「无法发现任何页面」
                raise WebsiteAuditError(
                    "无法从该网站发现任何可审计页面。可能原因："
                    "① 网站没有 sitemap.xml 且首页无法访问；"
                    "② 网站拦截了自动爬取（防火墙/反爬虫）；"
                    "③ 网址填写错误。"
                    "建议：先在浏览器确认能打开该网址，"
                    "再检查是否已公开 sitemap.xml（https://域名/sitemap.xml）。"
                )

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
                    page.seo_result = json.dumps(seo_result, ensure_ascii=False, default=str)
                    page.seo_score = seo_result.get('score', 0)
                    all_seo_scores.append(page.seo_score)

                    # GEO 分析
                    geo_result = self.geo_analyzer.analyze(
                        content=content.get('content', ''),
                        title=page.title
                    )
                    page.geo_result = json.dumps(geo_result, ensure_ascii=False, default=str)
                    page.geo_score = geo_result.get('score', 0)
                    all_geo_scores.append(page.geo_score)

                    # 收集问题
                    issues = self._extract_issues(seo_result, geo_result)
                    # QA-1016 BUG-003: issues 是 Text 列，需序列化为 JSON
                    page.issues = json.dumps(issues, ensure_ascii=False, default=str)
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
            report.completed_at = datetime.now()
            report.analyzed_pages = len([p for p in page_records if p.status == 'analyzed'])
            # QA R4 BUG-022: 0 页分析成功 -> failed；部分成功 -> partial；分数无样本时为 None 而非 0.0
            if report.analyzed_pages == 0:
                report.status = 'failed'
                report.error_message = report.error_message or '没有页面分析成功'
            elif report.analyzed_pages < len(page_records):
                report.status = 'partial'
            else:
                report.status = 'completed'
            report.seo_score_avg = float(sum(all_seo_scores) / len(all_seo_scores)) if all_seo_scores else None
            report.geo_score_avg = float(sum(all_geo_scores) / len(all_geo_scores)) if all_geo_scores else None

            # 统计问题
            report.issues_critical = len([i for i in all_issues if i.get('severity') == 'critical'])
            report.issues_warning = len([i for i in all_issues if i.get('severity') == 'warning'])
            report.issues_suggestion = len([i for i in all_issues if i.get('severity') == 'suggestion'])

            # 存储完整报告数据
            report_data = {
                "summary": {
                    "total_pages": report.total_pages,
                    "analyzed_pages": report.analyzed_pages,
                    "seo_score_avg": round(float(report.seo_score_avg), 1) if report.seo_score_avg is not None else None,
                    "geo_score_avg": round(float(report.geo_score_avg), 1) if report.geo_score_avg is not None else None,
                },
                "issues_by_type": self._group_issues_by_type(all_issues),
                # 修复排序：critical > warning > suggestion
                "top_issues": sorted(all_issues, key=lambda x: (
                    {"critical": 0, "warning": 1, "suggestion": 2}.get(x.get('severity', ''), 3),
                    -len(x.get('affected_pages', []))  # 影响页面多的排前面
                ))[:20],
                # 新增 fix_categories：按类别聚合的行动卡
                "fix_categories": self._generate_fix_categories(all_issues),
            }
            # QA-1016 BUG-003: report_data 是 Text 列（读取端 json.loads），需序列化
            report.report_data = json.dumps(report_data, ensure_ascii=False, default=str)

            db.commit()

            return {
                "report_id": report_id,
                "status": report.status,
                "total_pages": report.total_pages,
                "analyzed_pages": report.analyzed_pages,
                "seo_score_avg": report.seo_score_avg,
                "geo_score_avg": report.geo_score_avg,
                "issues": {
                    "critical": report.issues_critical,
                    "warning": report.issues_warning,
                    "suggestion": report.issues_suggestion
                }
            }

        except Exception as e:
            logger.error(f"网站审计失败: {e}")
            # QA-1016 BUG-003: 失效会话必须先 rollback，否则写 failed 会再抛 PendingRollbackError
            db.rollback()
            report = db.query(WebsiteAuditReport).filter(WebsiteAuditReport.id == report_id).first()
            if report:
                report.status = 'failed'
                report.error_message = str(e)[:2000]
                db.commit()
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

    def _generate_fix_categories(self, issues: List[Dict]) -> List[Dict]:
        """生成修复类别行动卡"""
        # 类别映射
        category_map = {
            'technical': {
                'label': '技术 SEO',
                'icon': 'Setting',
                'path': '/seo/technical',
                'keywords': ['meta', 'title', 'h1', 'alt', 'sitemap', 'robots', 'canonical', 'ssl', '速度']
            },
            'on_page_seo': {
                'label': '页面 SEO',
                'icon': 'Document',
                'path': '/seo/keywords',
                'keywords': ['keyword', 'content', 'length', 'readability']
            },
            'geo_structure': {
                'label': 'GEO 结构化',
                'icon': 'DataLine',
                'path': '/geo/optimize',
                'keywords': ['schema', 'faq', 'answer block', 'structure', 'list', 'table']
            },
            'eeat_authority': {
                'label': 'E-E-A-T 权威性',
                'icon': 'User',
                'path': '/geo/optimize',
                'keywords': ['author', 'date', 'source', 'citation', 'expertise']
            },
            'schema': {
                'label': 'Schema 结构',
                'icon': 'Connection',
                'path': '/geo/optimize',
                'keywords': ['json-ld', 'schema', 'structured']
            }
        }

        # 按类别聚合问题
        categories = {}
        for issue in issues:
            issue_type = issue.get('type', '')
            message = issue.get('message', '').lower()

            # 尝试匹配类别
            matched_category = 'technical'  # 默认类别

            # 从 type 字段判断
            if issue_type == 'seo':
                matched_category = 'on_page_seo'
            elif issue_type == 'geo':
                matched_category = 'geo_structure'

            # 从 message 关键词匹配
            for cat_key, cat_info in category_map.items():
                if any(kw in message for kw in cat_info['keywords']):
                    matched_category = cat_key
                    break

            if matched_category not in categories:
                categories[matched_category] = {
                    'category': matched_category,
                    'label': category_map.get(matched_category, {}).get('label', matched_category),
                    'icon': category_map.get(matched_category, {}).get('icon', 'Setting'),
                    'path': category_map.get(matched_category, {}).get('path', '/seo/technical'),
                    'issue_count': 0,
                    'severity_max': 'suggestion',
                    'affected_pages': set()
                }

            categories[matched_category]['issue_count'] += 1

            # 更新最高严重度
            severity_rank = {'critical': 0, 'warning': 1, 'suggestion': 2}
            current_rank = severity_rank.get(issue.get('severity', 'suggestion'), 2)
            max_rank = severity_rank.get(categories[matched_category]['severity_max'], 2)
            if current_rank < max_rank:
                categories[matched_category]['severity_max'] = issue.get('severity', 'suggestion')

            # 收集影响页面
            for page in issue.get('affected_pages', []):
                categories[matched_category]['affected_pages'].add(page)

        # 转换为列表并排序
        result = []
        for cat_key, cat_data in categories.items():
            result.append({
                'category': cat_data['category'],
                'label': cat_data['label'],
                'icon': cat_data['icon'],
                'path': cat_data['path'],
                'issue_count': cat_data['issue_count'],
                'severity_max': cat_data['severity_max'],
                'affected_pages_count': len(cat_data['affected_pages']),
                'deep_link': f"{cat_data['path']}?from=audit"
            })

        # 按严重度和问题数排序
        severity_rank = {'critical': 0, 'warning': 1, 'suggestion': 2}
        result.sort(key=lambda x: (
            severity_rank.get(x['severity_max'], 3),
            -x['issue_count']
        ))

        return result[:5]  # 最多返回 5 个类别
