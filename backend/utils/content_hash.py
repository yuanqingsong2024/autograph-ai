"""
Content Hash 工具（F11）

统一正文 hash 算法，确保 F1 (E-E-A-T) 和 F5 (Citability) 使用同一 hash。

算法：sha256(' '.join(content.split()))
- 归一化：多空格/换行压缩为单空格
- 确保前后端一致
"""
import hashlib


def compute_content_hash(content: str) -> str:
    """
    计算正文 SHA256 哈希

    归一化处理：
    1. 去除首尾空白
    2. 连续空白（空格/换行/tab）压缩为单空格

    Args:
        content: 正文文本

    Returns:
        SHA256 十六进制字符串
    """
    if not content:
        return hashlib.sha256(b"").hexdigest()

    # 归一化：压缩空白
    normalized = " ".join(content.split())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def verify_hash(content: str, expected_hash: str) -> bool:
    """
    验证正文 hash

    Args:
        content: 正文文本
        expected_hash: 期望的 hash 值

    Returns:
        是否匹配
    """
    return compute_content_hash(content) == expected_hash
