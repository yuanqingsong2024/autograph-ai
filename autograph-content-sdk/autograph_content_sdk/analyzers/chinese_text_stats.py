"""
中文文本统计工具 - 全站唯一统计口径（Shared Chinese Text Stats）

背景（QA 走查 BE-4 / B-S3 / B-S8 / C-S7 / C-G5）：
    此前 readability / geo_analyzer / geo_citability / seo_scorer 各自用
    ``content.split()`` 按空格分词。中文无空格 => 整段算 1 个"词"，导致：
      - 字数 13（实为约 110 字）
      - 平均句长 0.3（1 词 / 3 句）
      - 平均词长 76（85 字符 / 1 词）
    本模块提供**唯一**的中英混排统计口径，全站后端一律调用它，
    ⛔ 禁止任何地方再用 ``content.split()`` 充当中文分词。

计数规则（可复核，写入 BE-4-report.md）：
    字数 word_count        = 汉字数 chinese_chars + 英文单词数 english_words
                             - 汉字：逐字计（[\\u4e00-\\u9fff]）
                             - 英文：连续字母串算 1 词（[A-Za-z]+，含 Autograph/ChatGPT）
                             - 阿拉伯数字串算 1 个数字词（\\d+）
    字符数 char_count      = 去掉空白（空格/换行/制表）后的字符数（含标点）
    句数 sentence_count    = 按 [。！？!?] 切分后的非空句数
    平均句长 avg_sentence_length = char_count / sentence_count   （字符口径）
    平均词长 avg_word_length     = char_count / word_count       （字符/词口径）

实体识别 extract_entities：
    同时支持中文规则（人名/地名/机构/事件/技术）与英文实体
    （品牌/产品/AI 平台名如 Autograph.ai / ChatGPT / Perplexity / 年份 2026），
    保证含英文品牌/平台的文本识别结果不为 0，且各页面同源一致。
"""
from __future__ import annotations

import re
from typing import Any, Dict, List

__all__ = [
    "count_words_cn",
    "split_sentences",
    "char_count",
    "readability_metrics",
    "extract_entities_mixed",
]

# ---------------------------------------------------------------------------
# 基础计数
# ---------------------------------------------------------------------------

_CHINESE_RE = re.compile(r"[\u4e00-\u9fff]")
_ENGLISH_WORD_RE = re.compile(r"[A-Za-z]+")
_DIGIT_RE = re.compile(r"\d+")
# 句末标点：中文 。！？ + 英文 ! ? 以及「. 后跟空白/串尾」（避免切断小数 3.14 / 域名 a.com）
_SENTENCE_SPLIT_RE = re.compile(r"(?:[。！？!?]|\.(?=\s|$))+")


def char_count(content: str) -> int:
    """字符数（字符口径）：去掉空白后的字符总数，含标点。"""
    if not content:
        return 0
    return len(re.sub(r"\s+", "", content))


def split_sentences(content: str) -> List[str]:
    """按中英句末标点切句，返回非空句列表。"""
    if not content or not content.strip():
        return []
    return [s.strip() for s in _SENTENCE_SPLIT_RE.split(content) if s.strip()]


def count_words_cn(content: str) -> Dict[str, int]:
    """
    中英混排字数统计（全站唯一口径）。

    Returns:
        {
          "chinese_chars": 汉字数,
          "english_words": 英文单词数,
          "digit_words":   数字串个数,
          "total_words":   汉字数 + 英文词数 + 数字词数,   # 字数
          "char_count":    去空白字符数,
          "sentence_count":句数,
        }
    """
    if not content or not content.strip():
        return {
            "chinese_chars": 0,
            "english_words": 0,
            "digit_words": 0,
            "total_words": 0,
            "char_count": 0,
            "sentence_count": 0,
        }
    chinese_chars = len(_CHINESE_RE.findall(content))
    english_words = len(_ENGLISH_WORD_RE.findall(content))
    digit_words = len(_DIGIT_RE.findall(content))
    total_words = chinese_chars + english_words + digit_words
    return {
        "chinese_chars": chinese_chars,
        "english_words": english_words,
        "digit_words": digit_words,
        "total_words": total_words,
        "char_count": char_count(content),
        "sentence_count": len(split_sentences(content)),
    }


def readability_metrics(content: str) -> Dict[str, Any]:
    """
    可读性统计（字符口径，修复 avg_sentence_length=0.3 / avg_word_length=76）。

    算式：
        avg_sentence_length = char_count / sentence_count
        avg_word_length     = char_count / total_words
    """
    stats = count_words_cn(content)
    sentences = stats["sentence_count"]
    words = stats["total_words"]
    chars = stats["char_count"]

    if words == 0:
        return {
            "score": 0,
            "level": "unknown",
            "issues": ["内容为空"],
            "word_count": 0,
            "char_count": 0,
            "sentence_count": 0,
            "avg_sentence_length": 0.0,
            "avg_word_length": 0.0,
            "long_sentences_count": 0,
        }

    avg_sentence_length = chars / sentences if sentences else 0.0
    avg_word_length = chars / words

    # 长句判定：按字符口径（>50 字符/句 视为长句），中文不再用 split() 永不触发
    long_sentences = [s for s in split_sentences(content) if char_count(s) > 50]

    return {
        "word_count": words,
        "char_count": chars,
        "sentence_count": sentences,
        "avg_sentence_length": round(avg_sentence_length, 1),
        "avg_word_length": round(avg_word_length, 1),
        "long_sentences_count": len(long_sentences),
        # 供上层评分器直接使用的中间量
        "long_sentences": long_sentences,
        "stats": stats,
    }


# ---------------------------------------------------------------------------
# 中英混排实体识别
# ---------------------------------------------------------------------------

# 已知 AI 平台 / 科技品牌（大小写不敏感匹配，输出保留原文）
_KNOWN_BRANDS = [
    "Autograph.ai", "ChatGPT", "Perplexity", "Claude", "Gemini", "DeepSeek",
    "OpenAI", "Google", "Bing", "Copilot", "Midjourney", "Stable Diffusion",
    "Qwen", "Doubao", "Kimi", "Wenxin", "Ernie", "Meta", "Llama", "Grok",
]

_BRAND_RE = re.compile(
    r"(?<![A-Za-z])(" + "|".join(re.escape(b) for b in _KNOWN_BRANDS) + r")(?![A-Za-z])",
    re.IGNORECASE,
)
_YEAR_RE = re.compile(r"(?<!\d)(20\d{2})(?!\d)")
# 通用英文专名：首字母大写连续词（如 "Generative Engine Optimization"）
_ENGLISH_PROPER_RE = re.compile(r"(?<![A-Za-z])([A-Z][A-Za-z]+(?:\s+[A-Z][A-Za-z]+)*)")


def extract_entities_mixed(text: str) -> List[Dict[str, Any]]:
    """
    中英混排实体识别（修复 C-G5：英文品牌/AI 平台/年份全漏 = 0 个）。

    中文规则沿用 _EntityRecognizer（人名/地名/机构/事件/技术），
    新增英文实体：已知品牌/AI 平台、年份、英文专名短语。
    返回 [{text, type, start, end}]，按文本去重，保证各页同源。
    """
    from autograph_content_sdk.analyzers.geo_analyzer import _EntityRecognizer

    entities: List[Dict[str, Any]] = []

    # 中文实体
    cn = _EntityRecognizer().extract_entities(text)
    entities.extend(cn)

    # 已知品牌 / AI 平台（含 Autograph.ai / ChatGPT / Perplexity）
    seen_spans: set = set()
    for m in _BRAND_RE.finditer(text):
        span = (m.start(), m.end())
        if span in seen_spans:
            continue
        seen_spans.add(span)
        entities.append({
            "text": m.group(0),
            "type": "brand",
            "start": m.start(),
            "end": m.end(),
        })

    # 年份（2026 等）
    for m in _YEAR_RE.finditer(text):
        span = (m.start(), m.end())
        if span in seen_spans:
            continue
        seen_spans.add(span)
        entities.append({
            "text": m.group(0),
            "type": "date",
            "start": m.start(),
            "end": m.end(),
        })

    # 通用英文专名（排除已被品牌匹配覆盖的）
    for m in _ENGLISH_PROPER_RE.finditer(text):
        raw = m.group(0)
        if _BRAND_RE.fullmatch(raw):
            continue
        span = (m.start(), m.end())
        if span in seen_spans:
            continue
        seen_spans.add(span)
        entities.append({
            "text": raw,
            "type": "product",
            "start": m.start(),
            "end": m.end(),
        })

    # 按文本去重（保留首次出现），与中文规则保持一致行为
    seen_text = set()
    unique: List[Dict[str, Any]] = []
    for e in entities:
        if e["text"] in seen_text or len(e["text"]) < 2:
            continue
        seen_text.add(e["text"])
        unique.append(e)

    return unique