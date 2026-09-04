"""Caveman 风格内容压缩器。

功能：
- 按类型智能压缩 (JSON/Log/Code/Diff)
- 保留关键信息，去除冗余
- 支持自定义压缩规则
- 可逆压缩（保留原始内容引用）
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any, Callable
from enum import Enum


class ContentType(Enum):
    """内容类型。"""
    JSON = "json"
    LOG = "log"
    CODE = "code"
    DIFF = "diff"
    SEARCH_RESULT = "search_result"
    TEXT = "text"
    HTML = "html"
    UNKNOWN = "unknown"


@dataclass
class CompressionResult:
    """压缩结果。"""
    original: str
    compressed: str
    content_type: ContentType
    original_size: int
    compressed_size: int
    compression_ratio: float
    preserved_count: int = 0


class ContentCompressor:
    """Caveman 风格内容压缩器。

    压缩规则：
    | 类型    | 保留          | 目标压缩率 |
    |--------|---------------|-----------|
    | JSON   | keys/结构/错误信息 | 70-90%   |
    | Log    | errors/stack traces | 85-95%  |
    | Code   | imports/signatures/types | 40-70% |
    | Diff   | headers/changed lines | 60-80%  |
    | Search | top/bottom hits | 80-95%   |
    """

    def __init__(self):
        self._compressors: dict[ContentType, Callable] = {
            ContentType.JSON: self._compress_json,
            ContentType.LOG: self._compress_log,
            ContentType.CODE: self._compress_code,
            ContentType.DIFF: self._compress_diff,
            ContentType.SEARCH_RESULT: self._compress_search,
            ContentType.TEXT: self._compress_text,
            ContentType.HTML: self._compress_html,
        }

    def compress(self, content: str, force_type: ContentType | None = None) -> CompressionResult:
        """压缩内容。

        Args:
            content: 原始内容
            force_type: 强制指定内容类型

        Returns:
            CompressionResult 压缩结果
        """
        if not content:
            return CompressionResult(
                original="",
                compressed="",
                content_type=ContentType.UNKNOWN,
                original_size=0,
                compressed_size=0,
                compression_ratio=0.0,
            )

        original_size = len(content)
        content_type = force_type or self._detect_type(content)
        compressor = self._compressors.get(content_type, self._compress_text)

        compressed = compressor(content)
        compressed_size = len(compressed)
        ratio = 1 - (compressed_size / original_size) if original_size > 0 else 0

        return CompressionResult(
            original=content,
            compressed=compressed,
            content_type=content_type,
            original_size=original_size,
            compressed_size=compressed_size,
            compression_ratio=ratio,
        )

    def _detect_type(self, content: str) -> ContentType:
        """检测内容类型。"""
        content = content.strip()

        if self._is_json(content):
            return ContentType.JSON

        if self._is_log(content):
            return ContentType.LOG

        if self._is_diff(content):
            return ContentType.DIFF

        if self._is_search_result(content):
            return ContentType.SEARCH_RESULT

        if self._is_code(content):
            return ContentType.CODE

        if self._is_html(content):
            return ContentType.HTML

        return ContentType.TEXT

    def _is_json(self, content: str) -> bool:
        """检测是否为 JSON。"""
        return content.startswith(("{", "["))

    def _is_log(self, content: str) -> bool:
        """检测是否为日志。"""
        log_patterns = [
            r"^\d{4}-\d{2}-\d{2}",
            r"^\[\d{2}:\d{2}:\d{2}\]",
            r"(ERROR|WARN|INFO|DEBUG|FATAL)",
            r"^\s*at\s+\w+\.",
            r"Traceback \(most recent call last\)",
        ]
        for pattern in log_patterns:
            if re.search(pattern, content, re.MULTILINE):
                return True
        return False

    def _is_diff(self, content: str) -> bool:
        """检测是否为 Diff。"""
        return (
            "diff --git" in content
            or content.startswith("---")
            or content.startswith("+++")
            or "@@ " in content
        )

    def _is_search_result(self, content: str) -> bool:
        """检测是否为搜索结果。"""
        patterns = [
            r"^\d+\.\s+https?://",
            r"搜索结果[:：]",
            r"Found\s+\d+\s+results",
        ]
        for pattern in patterns:
            if re.search(pattern, content, re.IGNORECASE):
                return True
        return False

    def _is_code(self, content: str) -> bool:
        """检测是否为代码。"""
        code_patterns = [
            r"^\s*import\s+\w+",
            r"^\s*from\s+\w+",
            r"^\s*(def|class|function|const|let|var|public|private|protected)\s+",
            r"^\s*(if|for|while|switch)\s*\(",
            r"\{\s*$",
            r"^\s*\}",
        ]
        count = sum(1 for p in code_patterns if re.search(p, content, re.MULTILINE))
        return count >= 1

    def _is_html(self, content: str) -> bool:
        """检测是否为 HTML。"""
        return "<html" in content.lower() or "<!doctype" in content.lower()

    def _compress_json(self, content: str) -> str:
        """压缩 JSON。"""
        try:
            data = json.loads(content)
            if isinstance(data, dict):
                return self._compress_json_dict(data)
            elif isinstance(data, list):
                return self._compress_json_array(data)
            return content
        except json.JSONDecodeError:
            return self._compress_text(content)

    def _compress_json_dict(self, data: dict) -> str:
        """压缩 JSON 对象。"""
        result = {}
        for key, value in data.items():
            if key in ("error", "message", "exception", "name", "type", "status", "code", "id"):
                result[key] = value
            elif isinstance(value, dict):
                result[key] = self._compress_json_dict(value)
            elif isinstance(value, list):
                result[key] = self._compress_json_array(value)
        return json.dumps(result, ensure_ascii=False, indent=0)

    def _compress_json_array(self, data: list) -> str:
        """压缩 JSON 数组。"""
        if len(data) <= 3:
            return json.dumps(data, ensure_ascii=False, indent=0)
        return json.dumps(
            [data[0], f"... ({len(data)} items) ...", data[-1]],
            ensure_ascii=False,
            indent=0
        )

    def _compress_log(self, content: str) -> str:
        """压缩日志。"""
        lines = content.split("\n")
        result_lines = []
        error_count = 0

        for line in lines:
            line = line.strip()
            if not line:
                continue

            is_error = re.search(r"\b(ERROR|FATAL|Exception|Traceback)\b", line, re.IGNORECASE)
            is_warning = re.search(r"\b(WARN|WARNING)\b", line, re.IGNORECASE)

            if is_error:
                result_lines.append(line[:120])
                error_count += 1
            elif is_warning and error_count < 3:
                result_lines.append(line[:120])
            elif len(result_lines) < 5:
                result_lines.append(line[:80] + "..." if len(line) > 80 else line)

        return "\n".join(result_lines[:15])

    def _compress_code(self, content: str) -> str:
        """压缩代码。"""
        lines = content.split("\n")
        result_lines = []

        for line in lines:
            stripped = line.strip()

            if stripped.startswith(("import ", "from ")):
                result_lines.append(stripped)
            elif re.match(r"^(def|class|function|const|let|var)\s+", stripped):
                result_lines.append(stripped)
            elif re.match(r"^#", stripped):
                continue
            elif stripped and not stripped.startswith("#"):
                indent = len(line) - len(line.lstrip())
                if len(stripped) > 80:
                    result_lines.append(" " * indent + stripped[:80] + "...")
                else:
                    result_lines.append(line)

        return "\n".join(result_lines)

    def _compress_diff(self, content: str) -> str:
        """压缩 Diff。"""
        lines = content.split("\n")
        result_lines = []

        for line in lines:
            if line.startswith(("diff --git", "index ", "---", "+++")):
                result_lines.append(line)
            elif line.startswith("@@"):
                result_lines.append(line)
            elif line.startswith(("+", "-")):
                result_lines.append(line[:100] + "..." if len(line) > 100 else line)

        return "\n".join(result_lines)

    def _compress_search(self, content: str) -> str:
        """压缩搜索结果。"""
        lines = content.split("\n")
        result_lines = []
        count = 0

        for line in lines:
            if re.match(r"^\d+\.\s+", line):
                count += 1
                if count <= 5:
                    result_lines.append(line[:150] + "..." if len(line) > 150 else line)

        if len(lines) > 5:
            result_lines.append(f"... ({len(lines) - 5} more results)")

        return "\n".join(result_lines)

    def _compress_text(self, content: str) -> str:
        """压缩纯文本。"""
        content = re.sub(r"\s+", " ", content)
        content = re.sub(r"(.)\1{3,}", r"\1\1", content)

        if len(content) > 500:
            content = content[:250] + "..." + content[-200:]

        return content

    def _compress_html(self, content: str) -> str:
        """压缩 HTML。"""
        content = re.sub(r"\s+", " ", content)
        content = re.sub(r"<!--.*?-->", "", content, flags=re.DOTALL)
        content = re.sub(r"\s+", " ", content)

        heading_pattern = r"<h[1-6][^>]*>(.*?)</h[1-6]>"
        headings = re.findall(heading_pattern, content, re.IGNORECASE)

        if headings:
            return " | ".join(headings[:5])

        return content[:300] + "..." if len(content) > 300 else content


class SmartCompressor:
    """智能压缩器 - 根据目标 token 预算压缩内容。"""

    def __init__(self):
        self._base_compressor = ContentCompressor()

    def compress_to_budget(
        self,
        content: str,
        target_tokens: int,
        token_ratio: float = 4.0,
    ) -> CompressionResult:
        """压缩内容以满足 token 预算。

        Args:
            content: 原始内容
            target_tokens: 目标 token 数
            token_ratio: 字符/token 比率 (默认 4)

        Returns:
            压缩结果
        """
        target_chars = int(target_tokens * token_ratio)

        result = self._base_compressor.compress(content)

        if result.compressed_size <= target_chars:
            return result

        if result.content_type == ContentType.JSON:
            content = result.original
            for ratio in [0.3, 0.5, 0.7]:
                try:
                    data = json.loads(content)
                    truncated = self._truncate_json(data, ratio)
                    compressed = json.dumps(truncated, ensure_ascii=False)
                    if len(compressed) <= target_chars:
                        return CompressionResult(
                            original=content,
                            compressed=compressed,
                            content_type=result.content_type,
                            original_size=len(content),
                            compressed_size=len(compressed),
                            compression_ratio=1 - len(compressed) / len(content),
                        )
                except json.JSONDecodeError:
                    continue

        return result

    def _truncate_json(self, data: Any, ratio: float) -> Any:
        """按比例截断 JSON。"""
        if isinstance(data, dict):
            keep_count = max(1, int(len(data) * ratio))
            keys = list(data.keys())[:keep_count]
            return {k: self._truncate_json(data[k], ratio) for k in keys}
        elif isinstance(data, list):
            keep_count = max(1, int(len(data) * ratio))
            return [self._truncate_json(item, ratio) for item in data[:keep_count]]
        return data
