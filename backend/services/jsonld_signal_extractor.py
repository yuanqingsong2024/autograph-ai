"""
JSON-LD 机构/作者信号提取器

从页面 HTML 的 <script type="application/ld+json"> 中解析 Organization / Person，
作为「机构/作者信号」**展示**用（signal），不折算进任何 E-E-A-T 评分维度。

设计约束（P1-7 交接卡裁定）：
- 仅作信号展示，不参与 overall_score / dimensions[].score 计算
- 任何解析失败（非法 JSON / 非 JSON-LD / 抓取失败 / 无外网）都降级为
  {"status": "not_found", "reason": "..."}，绝不抛出异常让整个检测失败
- 只取 Organization / Person 两类；不读 JSON-LD 里的分数/评级
- 绝不编造机构名/作者名（没有就是「未检出」）
"""
import json
import logging
import re
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

# 允许的 @type（大小写不敏感匹配）
_ALLOWED_TYPES = {"organization", "person"}

# 仅从 JSON-LD 对象里读这几个字段（白名单，避免读入过多不相关数据）
_ORG_FIELDS = ["name", "url", "logo", "sameAs"]
_PERSON_FIELDS = ["name", "url", "jobTitle", "sameAs", "worksFor"]


def _iter_jsonld_blocks(html: str) -> List[str]:
    """
    从 HTML 中提取所有 <script type="application/ld+json"> 的 JSON 文本块。

    用正则（不依赖 BeautifulSoup，保持零新增依赖），
    不区分 type 属性的大小写与引号形式。
    """
    if not html:
        return []
    pattern = re.compile(
        r'<script\b[^>]*type\s*=\s*["\']application/ld\+json["\'][^>]*>(.*?)</script\s*>',
        re.IGNORECASE | re.DOTALL,
    )
    return [m.group(1) for m in pattern.finditer(html)]


def _unwrap_graph(data: Any) -> List[Dict[str, Any]]:
    """
    把 JSON-LD 的多种合法形态归一为「对象列表」：
    - 单个对象 {"@type": "Organization", ...} → [obj]
    - 数组 [obj1, obj2] → [obj1, obj2]
    - @graph 容器 {"@graph": [obj1, obj2]} → [obj1, obj2]
    - 上述形态嵌套组合也递归展开一层
    """
    if isinstance(data, list):
        out: List[Dict[str, Any]] = []
        for item in data:
            out.extend(_unwrap_graph(item))
        return out
    if isinstance(data, dict):
        if "@graph" in data and isinstance(data["@graph"], list):
            out = []
            for item in data["@graph"]:
                out.extend(_unwrap_graph(item))
            return out
        return [data]
    return []


def _pick_type(obj: Dict[str, Any]) -> Optional[str]:
    """
    取 @type 并归一为小写；只接受 organization / person，其他返回 None。
    支持 @type 为字符串或数组（["Person", "Author"] 这种）。
    """
    t = obj.get("@type")
    if isinstance(t, str):
        candidates = [t]
    elif isinstance(t, list):
        candidates = [x for x in t if isinstance(x, str)]
    else:
        return None
    for c in candidates:
        cl = c.strip().lower()
        if cl in _ALLOWED_TYPES:
            return cl
    return None


def _read_fields(obj: Dict[str, Any], fields: List[str]) -> Dict[str, Any]:
    """
    白名单读字段；值必须是标量（str/int/float）或字符串列表，
    否则跳过。避免把嵌套对象直接暴露给前端。
    """
    out: Dict[str, Any] = {}
    for f in fields:
        v = obj.get(f)
        if isinstance(v, str):
            s = v.strip()
            if s:
                out[f] = s
        elif isinstance(v, (int, float)) and not isinstance(v, bool):
            out[f] = v
        elif isinstance(v, list):
            strs = [x.strip() for x in v if isinstance(x, str) and x.strip()]
            if strs:
                out[f] = strs
    return out


def extract_signals_from_html(html: str) -> Dict[str, Any]:
    """
    从 HTML 字符串解析 Organization / Person 信号。

    Returns:
        成功:
            {
                "status": "ok",
                "organizations": [ {"name": ..., "url": ..., ...}, ... ],
                "persons":       [ {"name": ..., "jobTitle": ..., ...}, ... ],
            }
        失败（无 script / 非法 JSON / 无 Organization/Person）:
            {"status": "not_found", "reason": "<中文说明>"}

    本函数**绝不抛异常**；任何意外都归为 not_found。
    """
    try:
        blocks = _iter_jsonld_blocks(html or "")
        if not blocks:
            return {"status": "not_found", "reason": "页面未包含 JSON-LD 结构化数据"}

        orgs: List[Dict[str, Any]] = []
        persons: List[Dict[str, Any]] = []
        parse_errors = 0

        for block in blocks:
            try:
                data = json.loads(block)
            except (json.JSONDecodeError, ValueError):
                parse_errors += 1
                continue

            for obj in _unwrap_graph(data):
                if not isinstance(obj, dict):
                    continue
                t = _pick_type(obj)
                if t == "organization":
                    fields = _read_fields(obj, _ORG_FIELDS)
                    if fields:
                        orgs.append(fields)
                elif t == "person":
                    fields = _read_fields(obj, _PERSON_FIELDS)
                    if fields:
                        persons.append(fields)

        if not orgs and not persons:
            if parse_errors and parse_errors == len(blocks):
                return {"status": "not_found", "reason": "JSON-LD 内容无法解析（非法 JSON）"}
            return {"status": "not_found", "reason": "未检出 Organization 或 Person 结构化信息"}

        return {
            "status": "ok",
            "organizations": orgs,
            "persons": persons,
        }
    except Exception as e:  # 兜底：任何异常都降级
        logger.warning(f"JSON-LD 提取失败: {e}")
        return {"status": "not_found", "reason": f"解析异常: {e}"}


async def _fetch_html(url: str, timeout_seconds: float = 10.0) -> str:
    """
    用 httpx 抓取 URL 的 HTML 文本（仅限 text/html）。

    抛出异常由调用方捕获并降级；这里不吞异常，让上层能区分原因。
    """
    import httpx

    async with httpx.AsyncClient(
        timeout=timeout_seconds,
        follow_redirects=True,
        headers={"User-Agent": "Mozilla/5.0 (compatible; AutographEEATBot/1.0)"},
    ) as client:
        response = await client.get(url)
        if response.status_code != 200:
            raise ValueError(f"HTTP {response.status_code}")
        content_type = response.headers.get("content-type", "")
        if "text/html" not in content_type and "application/xhtml" not in content_type:
            raise ValueError(f"非 HTML 内容: {content_type}")
        return response.text


async def extract_signals_from_url(url: str) -> Dict[str, Any]:
    """
    抓取 URL 并提取 JSON-LD 信号。

    抓取失败（超时 / 非 HTML / 无外网 / DNS 失败）一律降级为 not_found。
    """
    if not url or not isinstance(url, str):
        return {"status": "not_found", "reason": "未提供 URL"}

    url = url.strip()
    if not (url.startswith("http://") or url.startswith("https://")):
        return {"status": "not_found", "reason": "URL 格式无效（需 http/https）"}

    try:
        html = await _fetch_html(url)
    except Exception as e:
        logger.info(f"抓取 URL 失败（降级为未检出）: {url}: {e}")
        return {"status": "not_found", "reason": f"抓取失败: {e}"}

    return extract_signals_from_html(html)
