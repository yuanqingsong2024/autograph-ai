"""
AI 爬虫可达性检查服务（F12）

检查站点 robots.txt 对常见 AI 爬虫 UA 的允许/禁止状态。
支持 llms.txt 草稿生成。
"""
import re
from typing import List, Dict, Any, Optional, Tuple
from urllib.robotparser import RobotFileParser
from pydantic import BaseModel


# =============================================================================
# AI 爬虫 UA 列表（2026-10）
# 实施前已逐个核对各厂商官方文档
# =============================================================================

class AICrawlerAgent(BaseModel):
    """AI 爬虫代理"""
    token: str          # User-Agent token
    vendor: str         # 厂商名称
    documentation: str   # 官方文档 URL（注释用）


# AI 爬虫 UA 列表
AI_CRAWLER_AGENTS: List[AICrawlerAgent] = [
    AICrawlerAgent(
        token="GPTBot",
        vendor="OpenAI",
        documentation="https://platform.openai.com/docs/gptbot"
    ),
    AICrawlerAgent(
        token="ChatGPT-User",
        vendor="OpenAI",
        documentation="https://platform.openai.com/docs/gptbot"
    ),
    AICrawlerAgent(
        token="ClaudeBot",
        vendor="Anthropic",
        documentation="https://docs.anthropic.com/en/docs/about-claude/web-search"
    ),
    AICrawlerAgent(
        token="anthropic-ai",
        vendor="Anthropic",
        documentation="https://docs.anthropic.com/en/docs/about-claude/web-search"
    ),
    AICrawlerAgent(
        token="PerplexityBot",
        vendor="Perplexity",
        documentation="https://docs.perplexity.ai/getting-started"
    ),
    AICrawlerAgent(
        token="Google-Extended",
        vendor="Google",
        documentation="https://developers.google.com/search/docs/crawling-indexing/overview-google-crawlers"
    ),
    AICrawlerAgent(
        token="CCBot",
        vendor="Common Crawl",
        documentation="https://commoncrawl.org/ccbot"
    ),
    AICrawlerAgent(
        token="Bytespider",
        vendor="字节跳动",
        documentation="https://www.baike.com/wikiid/7850872262855106560"
    ),
    AICrawlerAgent(
        token="Diffbot",
        vendor="Diffbot",
        documentation="https://docs.diffbot.com/docs/crawling"
    ),
    AICrawlerAgent(
        token="DuckDuckBot",
        vendor="DuckDuckGo",
        documentation="https://duckduckgo.com/duckduckbot"
    ),
    AICrawlerAgent(
        token="FacebookBot",
        vendor="Meta",
        documentation="https://developers.facebook.com/docs/sharing/webmaster/crawlers"
    ),
    AICrawlerAgent(
        token="Applebot",
        vendor="Apple",
        documentation="https://support.apple.com/en-us/119829"
    ),
]

# 版本信息
UA_LIST_VERSION = "2026-10"


# =============================================================================
# robots.txt 解析
# =============================================================================

class RobotsTxtResult(BaseModel):
    """robots.txt 解析结果"""
    status: int
    found: bool
    fetched_url: str
    raw_content: Optional[str] = None


class AgentResult(BaseModel):
    """单个代理检查结果"""
    token: str
    vendor: str
    allowed_root: bool  # 是否允许抓取根路径
    matched_rule: Optional[str] = None  # 匹配的规则
    matched_group: Optional[str] = None  # 匹配的 User-Agent 组


class LlmsTxtResult(BaseModel):
    """llms.txt 检查结果"""
    status: int
    found: bool
    fetched_url: str


def fetch_url(url: str, timeout: float = 10.0) -> Tuple[int, str]:
    """
    获取 URL 内容

    Returns:
        (status_code, content)
    """
    import httpx

    try:
        with httpx.Client(timeout=timeout) as client:
            resp = client.get(url, follow_redirects=True)
            return resp.status_code, resp.text
    except httpx.TimeoutException:
        return 0, ""
    except httpx.RequestError:
        return 0, ""


def parse_robots_txt(robots_url: str, timeout: float = 10.0) -> RobotsTxtResult:
    """
    解析 robots.txt

    Returns:
        RobotsTxtResult
    """
    status, content = fetch_url(robots_url, timeout)

    return RobotsTxtResult(
        status=status,
        found=status == 200,
        fetched_url=robots_url,
        raw_content=content if status == 200 else None
    )


def check_agent_access(
    robots_content: Optional[str],
    origin: str,
    agent_token: str
) -> AgentResult:
    """
    检查单个代理对站点的访问权限

    Args:
        robots_content: robots.txt 内容
        origin: 站点 origin（如 https://example.com）
        agent_token: 代理 token

    Returns:
        AgentResult
    """
    rp = RobotFileParser()

    if robots_content:
        lines = robots_content.split('\n')
        rp.parse(lines)

    root_path = origin + "/"

    # 无 robots.txt 或解析失败时默认允许
    allowed = True
    if robots_content:
        allowed = rp.can_fetch(agent_token, root_path)

    # 找出匹配的规则
    matched_rule = None
    matched_group = None

    if robots_content:
        lines = robots_content.split('\n')
        current_group = None
        for line in lines:
            line = line.strip()
            if not line or line.startswith('#'):
                continue

            # 检查 User-agent 行
            if line.lower().startswith('user-agent:'):
                current_group = line.split(':', 1)[1].strip().lower()
                # 检查是否匹配
                if agent_token.lower() == current_group or current_group == '*':
                    matched_group = current_group

            # 检查 Allow/Disallow 行
            if matched_group and (line.lower().startswith('disallow:') or line.lower().startswith('allow:')):
                rule_path = line.split(':', 1)[1].strip()
                if rule_path == '/' or rule_path.startswith('/'):
                    if current_group == agent_token.lower() or current_group == '*':
                        matched_rule = line

    return AgentResult(
        token=agent_token,
        vendor=_get_vendor(agent_token),
        allowed_root=allowed,
        matched_rule=matched_rule,
        matched_group=matched_group
    )


def _get_vendor(token: str) -> str:
    """获取代理厂商"""
    for agent in AI_CRAWLER_AGENTS:
        if agent.token == token:
            return agent.vendor
    return "未知"


def check_llms_txt(origin: str, timeout: float = 10.0) -> LlmsTxtResult:
    """
    检查 llms.txt 是否存在

    Returns:
        LlmsTxtResult
    """
    llms_url = origin.rstrip('/') + '/llms.txt'
    status, _ = fetch_url(llms_url, timeout)

    return LlmsTxtResult(
        status=status,
        found=status == 200,
        fetched_url=llms_url
    )


# =============================================================================
# llms.txt 草稿生成
# =============================================================================

def generate_llms_txt_draft(
    origin: str,
    site_name: str,
    summary: str,
    max_links: int = 30
) -> Dict[str, Any]:
    """
    生成 llms.txt 草稿

    基于 sitemap.xml 提取链接，不抓取页面内容。

    Returns:
        {"draft": str, "source": str, "links_used": int}
    """
    # 获取 sitemap
    sitemap_url = origin.rstrip('/') + '/sitemap.xml'
    status, content = fetch_url(sitemap_url, timeout=15.0)

    links = []
    if status == 200 and content:
        # 解析 sitemap
        urls = re.findall(r'<loc>([^<]+)</loc>', content)
        for url in urls[:max_links]:
            # 提取路径作为标题
            path = url.replace(origin.rstrip('/'), '')
            if not path or path == '/':
                continue
            # 简单标题：从路径提取
            title = path.strip('/').split('/')[-1].replace('-', ' ').replace('_', ' ')
            links.append(f"- [{title}]({url})")

    source = "sitemap" if links else "none"
    links_used = len(links)

    # 生成草稿
    draft = f"""# {site_name}

> {summary}

## Pages
{chr(10).join(links)}

---
*本文件由 AutoGraph AI 生成，基于 sitemap.xml，格式遵循 llmstxt.org 社区提案*
"""

    return {
        "draft": draft,
        "source": source,
        "links_used": links_used
    }


# =============================================================================
# 主检查函数
# =============================================================================

def check_ai_crawler_access(url: str) -> Dict[str, Any]:
    """
    检查站点 AI 爬虫可达性

    Args:
        url: 要检查的 URL

    Returns:
        检查结果字典
    """
    from urllib.parse import urlparse

    parsed = urlparse(url)
    origin = f"{parsed.scheme}://{parsed.netloc}"
    robots_url = origin + "/robots.txt"

    # 获取 robots.txt
    robots_result = parse_robots_txt(robots_url)
    robots_content = robots_result.raw_content

    # 检查各代理
    agents: List[AgentResult] = []
    for agent in AI_CRAWLER_AGENTS:
        result = check_agent_access(robots_content, origin, agent.token)
        agents.append(result)

    # 检查 llms.txt
    llms_result = check_llms_txt(origin)

    return {
        "origin": origin,
        "robots_txt": robots_result.model_dump(exclude={'raw_content'}),
        "agents": [a.model_dump() for a in agents],
        "llms_txt": llms_result.model_dump(),
        "ua_list_version": UA_LIST_VERSION,
        "disclaimer": "仅反映 robots.txt 配置，不代表爬虫实际行为或 AI 引用情况"
    }
