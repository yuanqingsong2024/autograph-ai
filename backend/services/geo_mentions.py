"""品牌识别仅处理采样完成后的回答，不向供应商传入匹配规则。"""
import re
import unicodedata
from typing import Optional

_URL_RE = re.compile(r"https?://[^\s\)\"'<>]+", re.IGNORECASE)
_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")


def _normalize_text(value: str) -> str:
    """NFD 归一 + 小写（§4.6 / §6.5：匹配前把 URL/email 视为非正文）。"""
    text = unicodedata.normalize("NFD", value).lower()
    text = _URL_RE.sub(" ", text)
    text = _EMAIL_RE.sub(" ", text)
    return text


def find_mention_spans(
    answer_text: str,
    canonical_name: str,
    aliases: Optional[list] = None,
) -> list[dict[str, int]]:
    """匹配正文中的品牌名和别名，供提及判定与展示复用。

    对 answer_text 做 NFD 归一 + 词边界匹配 canonical_name + aliases，
    排除 URL/email；输出 [{start, end}]（原文本偏移）。
    """
    if not answer_text:
        return []
    norm_text = _normalize_text(answer_text)
    spans: list[dict[str, int]] = []
    candidates: list[str] = []
    name = (canonical_name or "").strip()
    if name:
        candidates.append(name)
    for alias in aliases or []:
        if isinstance(alias, str) and alias.strip():
            candidates.append(alias)
    seen_spans: set[tuple[int, int]] = set()
    for candidate in candidates:
        norm = _normalize_text(candidate).strip()
        if not norm:
            continue
        for match in re.finditer(rf"(?<![a-z0-9]){re.escape(norm)}(?![a-z0-9])", norm_text):
            start, end = match.span()
            key = (start, end)
            if key not in seen_spans:
                seen_spans.add(key)
                spans.append({"start": start, "end": end})
    return sorted(spans, key=lambda s: s["start"])
