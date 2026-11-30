"""
Google Search Console API 客户端

提供 Google Search Console API 的封装，用于获取搜索分析数据。
"""
import logging
import os
import json
from datetime import datetime, timedelta
from typing import Optional, Any
import asyncio
from concurrent.futures import ThreadPoolExecutor

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

try:
    from backend.core.settings import get_settings
except ImportError:
    from backend.core.settings import get_settings

# GSC token 安全落盘（加密信封 + 0600 + client_secret 不落盘）
try:
    from backend.services.gsc_token_store import load_token_info, save_token_info
except ImportError:  # pragma: no cover - 兼容 `from services.xxx` 的旧布局
    from services.gsc_token_store import load_token_info, save_token_info


logger = logging.getLogger(__name__)

# Google Search Console API scopes
SCOPES = ['https://www.googleapis.com/auth/webmasters.readonly']

# 全局凭证存储
_cached_credentials: Optional[Credentials] = None
_cached_service = None

# GSC 客户端单例
_gsc_client: Optional["GoogleSearchConsoleClient"] = None


def gsc_token_file_path(user_id: int) -> str:
    """返回用户专属 GSC token **文件路径**（纯函数：不建目录、不落盘、不读文件）。

    供「只读判定」类调用方使用（如 Agent 判断 GSC 是否已绑定）——
    这类调用不应该因为要读一个状态而创建目录（在只读挂载/权限受限环境会抛 OSError）。
    写入/读取 token 的调用方仍应使用 `resolve_gsc_token_path`（确保父目录存在）。
    """
    settings = get_settings()
    base_dir = (getattr(settings, "gsc_token_path", "") or "").strip()
    base_dir = os.path.abspath(os.path.expanduser(base_dir or "~/.autograph/gsc_tokens"))
    return os.path.join(base_dir, f".gsc_token_{int(user_id)}.json")


def resolve_gsc_token_path(user_id: int) -> str:
    """返回用户专属 GSC token 路径，默认落在仓库外目录（并确保父目录存在）。"""
    path = gsc_token_file_path(user_id)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    return path


# =============================================================================
# 凭据落盘安全（GSC-TOKEN-SEC-01）
#
# 缺陷：回调端点原先 token 明文 json.dump 到 .gsc_token_{user_id}.json，
#       文件里含长期有效的 refresh_token 与服务器端 OAuth 的 client_secret，
#       且默认 umask 下是 644（同机其他用户可读）。
# 修法实现在 backend/services/gsc_token_store.py：
#       Fernet 加密信封 + 原子写 + 0600，且 client_secret 不再逐用户落盘
#       （读回时从服务器端凭据文件注入）。
# 这里只保留「按 user_id 定位路径」的薄封装——⛔ 路径约定不变，仍每用户一个文件。
# =============================================================================


def save_gsc_user_credentials(user_id: int, credentials) -> dict:
    """回调成功后按 user_id 加密落盘 GSC 凭据（⛔ 明文 refresh_token/client_secret 禁止落盘）。"""
    return save_token_info(
        resolve_gsc_token_path(user_id),
        {
            "token": credentials.token,
            "refresh_token": credentials.refresh_token,
            "token_uri": credentials.token_uri,
            "client_id": credentials.client_id,
            "scopes": credentials.scopes,
        },
    )


def load_gsc_user_token_info(user_id: int) -> Optional[dict]:
    """按 user_id 读回（解密后的）token 信息；未连接/不可用时返回 None。"""
    return load_token_info(resolve_gsc_token_path(user_id))


class GoogleSearchConsoleClient:
    """Google Search Console API 客户端"""

    def __init__(
        self,
        credentials_path: Optional[str] = None,
        token_path: Optional[str] = None
    ):
        """
        初始化 GSC 客户端

        Args:
            credentials_path: OAuth 客户端 JSON 文件路径
            token_path: token 存储路径
        """
        settings = get_settings()
        self.credentials_path = credentials_path or getattr(
            settings, 'gsc_credentials_path', None
        )
        configured_dir = os.path.expanduser(
            (getattr(settings, 'gsc_token_path', '') or '~/.autograph/gsc_tokens').strip()
        )
        self.token_path = token_path or os.path.join(configured_dir, '.gsc_token.json')
        self._credentials: Optional[Credentials] = None
        self._service = None
        self._executor = ThreadPoolExecutor(max_workers=4)

    # ========================================================================
    # 认证相关
    # ========================================================================

    def get_credentials(self) -> Optional[Credentials]:
        """
        获取 OAuth 凭证

        Returns:
            Credentials 对象或 None
        """
        if self._credentials and self._credentials.valid:
            return self._credentials

        # 尝试从 token 文件加载
        try:
            self._credentials = Credentials.from_authorized_user_info(
                self._load_token_info(),
                scopes=SCOPES
            ) if self._has_token() else None
        except Exception as e:
            logger.warning(f"加载 GSC token 失败: {e}")
            self._credentials = None

        # 如果凭证无效或不存在，尝试刷新
        if self._credentials and not self._credentials.valid:
            try:
                self._credentials.refresh(Request())
                self._save_token_info()
                logger.info("GSC 凭证刷新成功")
            except Exception as e:
                logger.error(f"GSC 凭证刷新失败: {e}")
                self._credentials = None

        return self._credentials

    def authorize(self) -> bool:
        """
        启动 OAuth 授权流程

        Returns:
            授权是否成功
        """
        if not self.credentials_path:
            logger.error("未配置 GSC credentials_path")
            return False

        try:
            flow = InstalledAppFlow.from_client_secrets_file(
                self.credentials_path,
                scopes=SCOPES
            )
            self._credentials = flow.run_local_server(port=0)
            self._save_token_info()
            logger.info("GSC OAuth 授权成功")
            return True
        except Exception as e:
            logger.error(f"GSC OAuth 授权失败: {e}")
            return False

    def _has_token(self) -> bool:
        """检查是否存在 token 文件"""
        import os
        return os.path.exists(self.token_path)

    def _load_token_info(self) -> dict:
        """加载 token 信息（解密 + 注入 client_id/client_secret，兼容旧明文并迁移）"""
        return load_token_info(self.token_path) or {}

    def _save_token_info(self):
        """保存 token 信息（加密落盘 0600，⛔ 不存 client_secret）"""
        if self._credentials:
            try:
                os.makedirs(os.path.dirname(self.token_path) or '.', exist_ok=True)
                save_token_info(
                    self.token_path,
                    {
                        "token": self._credentials.token,
                        "refresh_token": self._credentials.refresh_token,
                        "token_uri": self._credentials.token_uri,
                        "client_id": self._credentials.client_id,
                        "scopes": self._credentials.scopes,
                    },
                )
            except Exception as e:
                logger.error(f"保存 GSC token 失败: {e}")

    # ========================================================================
    # 服务相关
    # ========================================================================

    def get_service(self):
        """获取 GSC API 服务"""
        if self._service:
            return self._service

        credentials = self.get_credentials()
        if not credentials:
            raise ValueError("未授权 Google Search Console，请先调用 authorize()")

        self._service = build(
            'searchconsole', 'v1',
            credentials=credentials,
            cache_discovery=False
        )
        return self._service

    def close(self):
        """关闭客户端"""
        self._executor.shutdown(wait=True)

    # ========================================================================
    # API 方法
    # ========================================================================

    async def list_sites(self) -> list[dict]:
        """
        列出已验证的网站

        Returns:
            网站列表
        """
        def _sync_list():
            service = self.get_service()
            request = service.sites().list()
            response = request.execute()
            return response.get('siteEntry', [])

        try:
            loop = asyncio.get_event_loop()
            sites = await loop.run_in_executor(self._executor, _sync_list)

            return [
                {
                    "site_url": site.get('siteUrl', ''),
                    "permission_level": site.get('permissionLevel', ''),
                }
                for site in sites
            ]
        except Exception as e:
            logger.error(f"列出 GSC 网站失败: {e}")
            raise

    async def get_searchanalytics(
        self,
        site_url: str,
        start_date: str,
        end_date: str,
        dimensions: list[str] = None,
        row_limit: int = 1000,
        aggregation_type: str = "byPage"
    ) -> list[dict]:
        """
        获取搜索分析数据

        Args:
            site_url: 网站 URL
            start_date: 开始日期 (YYYY-MM-DD)
            end_date: 结束日期 (YYYY-MM-DD)
            dimensions: 维度列表 (query, page, country, device, date)
            row_limit: 返回行数限制
            aggregation_type: 聚合类型 (byPage, byProperty, byDate)

        Returns:
            搜索分析数据
        """
        if dimensions is None:
            dimensions = ['query', 'page']

        def _sync_get():
            service = self.get_service()

            body = {
                'startDate': start_date,
                'endDate': end_date,
                'dimensions': dimensions,
                'rowLimit': row_limit,
                'aggregationType': aggregation_type,
            }

            request = service.searchanalytics().query(
                siteUrl=site_url,
                body=body
            )
            return request.execute()

        try:
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(self._executor, _sync_get)
            return result.get('rows', [])
        except HttpError as e:
            logger.error(f"GSC API 请求失败: {e}")
            raise
        except Exception as e:
            logger.error(f"获取搜索分析数据失败: {e}")
            raise

    async def get_page_metadata(
        self,
        site_url: str,
        page_url: str
    ) -> dict:
        """
        获取页面元数据（移动可用性、索引状态等）

        Args:
            site_url: 网站 URL
            page_url: 页面 URL

        Returns:
            页面元数据
        """
        def _sync_get():
            service = self.get_service()
            request = service.urlcrawlerrorssamples().get(
                siteUrl=site_url,
                url=page_url
            )
            return request.execute()

        try:
            loop = asyncio.get_event_loop()
            return await loop.run_in_executor(self._executor, _sync_get)
        except HttpError as e:
            # 如果是 404，可能是页面不存在或未爬取
            if e.resp.status == 404:
                return {"status": "not_found", "page": page_url}
            raise
        except Exception as e:
            logger.error(f"获取页面元数据失败: {e}")
            raise

    async def get_sitemap(self, site_url: str) -> list[dict]:
        """
        获取网站 sitemap 列表

        Args:
            site_url: 网站 URL

        Returns:
            sitemap 列表
        """
        def _sync_get():
            service = self.get_service()
            request = service.sitemaps().list(siteUrl=site_url)
            return request.execute()

        try:
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(self._executor, _sync_get)
            return result.get('sitemap', [])
        except Exception as e:
            logger.error(f"获取 sitemap 失败: {e}")
            raise

    async def get_url_analysis(
        self,
        site_url: str,
        page_url: str
    ) -> dict:
        """
        获取 URL 的完整分析数据

        Args:
            site_url: 网站 URL
            page_url: 页面 URL

        Returns:
            URL 分析结果
        """
        # 获取最近 28 天的数据
        end_date = datetime.now().strftime('%Y-%m-%d')
        start_date = (datetime.now() - timedelta(days=28)).strftime('%Y-%m-%d')

        try:
            # 获取页面级别的数据
            data = await self.get_searchanalytics(
                site_url=site_url,
                start_date=start_date,
                end_date=end_date,
                dimensions=['query', 'date'],
                row_limit=1000,
                aggregation_type='byPage'
            )

            # 筛选该页面的数据
            page_data = [row for row in data if row.get('keys', [''])[0] == page_url]

            # 汇总统计
            total_impressions = sum(row.get('impressions', 0) for row in page_data)
            total_clicks = sum(row.get('clicks', 0) for row in page_data)

            # 计算平均排名
            positions = [row.get('position', 0) for row in page_data]
            avg_position = sum(positions) / len(positions) if positions else 0

            # 提取查询词
            queries = list(set(
                row.get('keys', [''])[0]
                for row in data
                if row.get('keys', [''])[0] != page_url and len(row.get('keys', [])) > 0
            ))

            return {
                "page_url": page_url,
                "period": f"{start_date} to {end_date}",
                "total_impressions": total_impressions,
                "total_clicks": total_clicks,
                "average_ctr": total_clicks / total_impressions if total_impressions > 0 else 0,
                "average_position": round(avg_position, 1),
                "top_queries": queries[:10],
                "daily_data": [
                    {
                        "date": row.get('keys', [''])[-1] if len(row.get('keys', [])) > 1 else '',
                        "clicks": row.get('clicks', 0),
                        "impressions": row.get('impressions', 0),
                        "position": row.get('position', 0),
                    }
                    for row in page_data
                ]
            }

        except Exception as e:
            logger.error(f"URL 分析失败: {e}")
            raise

    async def get_trends(
        self,
        site_url: str,
        dimensions: list[str] = None,
        since_days: int = 28
    ) -> dict:
        """
        获取搜索趋势数据

        Args:
            site_url: 网站 URL
            dimensions: 维度列表
            since_days: 历史天数

        Returns:
            趋势数据
        """
        if dimensions is None:
            dimensions = ['date']

        end_date = datetime.now().strftime('%Y-%m-%d')
        start_date = (datetime.now() - timedelta(days=since_days)).strftime('%Y-%m-%d')

        try:
            data = await self.get_searchanalytics(
                site_url=site_url,
                start_date=start_date,
                end_date=end_date,
                dimensions=dimensions,
                row_limit=1000,
                aggregation_type='byProperty'
            )

            # 汇总每日数据
            daily_summary = {}
            for row in data:
                if len(row.get('keys', [])) > 0:
                    date_key = row['keys'][0]
                    if date_key not in daily_summary:
                        daily_summary[date_key] = {
                            'clicks': 0,
                            'impressions': 0,
                            'position': 0,
                            'count': 0
                        }
                    daily_summary[date_key]['clicks'] += row.get('clicks', 0)
                    daily_summary[date_key]['impressions'] += row.get('impressions', 0)
                    daily_summary[date_key]['position'] += row.get('position', 0)
                    daily_summary[date_key]['count'] += 1

            # 计算平均排名
            trends = []
            for date, summary in sorted(daily_summary.items()):
                avg_pos = summary['position'] / summary['count'] if summary['count'] > 0 else 0
                trends.append({
                    'date': date,
                    'clicks': summary['clicks'],
                    'impressions': summary['impressions'],
                    'position': round(avg_pos, 1),
                    'ctr': summary['clicks'] / summary['impressions'] if summary['impressions'] > 0 else 0
                })

            # 汇总统计
            total_clicks = sum(t['clicks'] for t in trends)
            total_impressions = sum(t['impressions'] for t in trends)

            return {
                "site_url": site_url,
                "period": f"{start_date} to {end_date}",
                "total_clicks": total_clicks,
                "total_impressions": total_impressions,
                "overall_ctr": total_clicks / total_impressions if total_impressions > 0 else 0,
                "average_position": sum(t['position'] for t in trends) / len(trends) if trends else 0,
                "trends": trends,
                "comparison": self._calculate_comparison(trends, since_days)
            }

        except Exception as e:
            logger.error(f"获取趋势数据失败: {e}")
            raise

    def _calculate_comparison(self, trends: list, since_days: int) -> dict:
        """计算与上一周期的对比"""
        if len(trends) < 2 or since_days < 7:
            return {}

        mid_point = len(trends) // 2

        # 前半周期
        first_half = trends[:mid_point]
        # 后半周期
        second_half = trends[mid_point:]

        def sum_period(data):
            return {
                'clicks': sum(d['clicks'] for d in data),
                'impressions': sum(d['impressions'] for d in data),
                'position': sum(d['position'] for d in data) / len(data) if data else 0
            }

        first_sum = sum_period(first_half)
        second_sum = sum_period(second_half)

        def change(current, previous):
            if previous == 0:
                return 0
            return ((current - previous) / previous) * 100

        return {
            "clicks_change": round(change(second_sum['clicks'], first_sum['clicks']), 1),
            "impressions_change": round(change(second_sum['impressions'], first_sum['impressions']), 1),
            "position_change": round(first_sum['position'] - second_sum['position'], 1)
        }


# =============================================================================
# 多用户支持
# =============================================================================

def get_gsc_client_for_user(user_id: int) -> GoogleSearchConsoleClient:
    """获取指定用户的 GSC 客户端"""
    token_path = resolve_gsc_token_path(user_id)
    return GoogleSearchConsoleClient(token_path=token_path)


def get_default_gsc_client() -> GoogleSearchConsoleClient:
    """获取默认 GSC 客户端"""
    global _gsc_client
    if _gsc_client is None:
        _gsc_client = GoogleSearchConsoleClient()
    return _gsc_client


def get_gsc_client() -> GoogleSearchConsoleClient:
    """获取 GSC 客户端单例（向后兼容）"""
    return get_default_gsc_client()


def init_gsc_client(
    credentials_path: Optional[str] = None,
    token_path: Optional[str] = None
) -> GoogleSearchConsoleClient:
    """初始化 GSC 客户端"""
    global _gsc_client
    _gsc_client = GoogleSearchConsoleClient(credentials_path, token_path)
    return _gsc_client


def get_gsc_client_safe(user_id: int) -> Optional[GoogleSearchConsoleClient]:
    """安全获取 GSC 客户端（用户未连接时返回 None）"""
    import os
    token_path = resolve_gsc_token_path(user_id)
    
    if not os.path.exists(token_path):
        return None
    
    try:
        return GoogleSearchConsoleClient(token_path=token_path)
    except Exception:
        return None
