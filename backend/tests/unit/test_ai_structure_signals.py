"""
F11: AI 可读结构提示测试

测试 content_hash 统一算法。
"""
import pytest
from backend.utils.content_hash import compute_content_hash


class TestContentHash:
    """content_hash 统一算法测试"""

    def test_same_content_same_hash(self):
        """相同内容产生相同 hash"""
        content = "这是测试内容"
        h1 = compute_content_hash(content)
        h2 = compute_content_hash(content)
        assert h1 == h2

    def test_whitespace_normalized(self):
        """空白归一化"""
        content1 = "这是  测试  内容"
        content2 = "这是 测试 内容"
        h1 = compute_content_hash(content1)
        h2 = compute_content_hash(content2)
        assert h1 == h2

    def test_leading_trailing_whitespace_normalized(self):
        """首尾空白归一化"""
        content1 = "  测试内容  "
        content2 = "测试内容"
        h1 = compute_content_hash(content1)
        h2 = compute_content_hash(content2)
        assert h1 == h2

    def test_empty_content(self):
        """空内容"""
        h = compute_content_hash("")
        assert h == compute_content_hash("")
        assert h == "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"  # SHA256 of empty

    def test_newline_normalized(self):
        """换行归一化"""
        content1 = "内容\n换行\n测试"
        content2 = "内容 换行 测试"
        h1 = compute_content_hash(content1)
        h2 = compute_content_hash(content2)
        assert h1 == h2

    def test_tab_normalized(self):
        """Tab 归一化"""
        content1 = "内容\t制表符\t测试"
        content2 = "内容 制表符 测试"
        h1 = compute_content_hash(content1)
        h2 = compute_content_hash(content2)
        assert h1 == h2

    def test_different_content_different_hash(self):
        """不同内容产生不同 hash"""
        h1 = compute_content_hash("内容 A")
        h2 = compute_content_hash("内容 B")
        assert h1 != h2

    def test_hash_length_sha256(self):
        """Hash 长度为 64（SHA256 hex）"""
        h = compute_content_hash("测试")
        assert len(h) == 64
        assert h.isalnum()  # 只包含字母数字

    def test_chinese_content(self):
        """中文内容"""
        content = "GEO（生成式引擎优化）是一种优化内容在 AI 搜索引擎中表现的技术。"
        h = compute_content_hash(content)
        assert len(h) == 64

    def test_consistency_with_citability(self):
        """与 CitabilityHistoryService 算法一致"""
        # F5 citability_history_service 使用 sha256(' '.join(content.split()))
        # 验证我们的实现一致
        content = "测试 GEO 内容 优化"
        expected = __import__('hashlib').sha256(
            " ".join(content.split()).encode("utf-8")
        ).hexdigest()
        actual = compute_content_hash(content)
        assert actual == expected


class TestEeatChecklistServiceHash:
    """E-E-A-T 服务使用统一 hash"""

    def test_service_uses_unified_hash(self):
        """服务层使用统一的 content_hash"""
        from backend.services.eeat_checklist_service import compute_content_hash as eeat_hash

        content = "E-E-A-T 测试内容"
        unified = compute_content_hash(content)
        service = eeat_hash(content)

        assert unified == service
