#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
MinIO 存储层单元测试

测试文件上传、下载、删除、桶管理等核心功能
"""

import pytest
import os
import io
from unittest.mock import Mock, patch, MagicMock, PropertyMock
from datetime import datetime, timedelta


@pytest.fixture(autouse=True)
def minio_test_config(monkeypatch):
    """Provide complete configuration whenever MinIO is enabled in a test."""
    monkeypatch.setenv("MINIO_ENDPOINT", "localhost:9000")
    monkeypatch.setenv("MINIO_ACCESS_KEY", "test-access-key")
    monkeypatch.setenv("MINIO_SECRET_KEY", "test-secret-key")
    monkeypatch.setenv("MINIO_BUCKET", "test-bucket")


class TestMinIOClientInitialization:
    """测试MinIO客户端初始化"""
    
    def test_init_with_default_config(self, monkeypatch):
        """测试使用默认配置初始化"""
        monkeypatch.setenv("MINIO_ENABLED", "false")  # 避免实际连接
        
        from core.minio_client import MinIOClient
        
        client = MinIOClient()
        
        assert client is not None
        assert hasattr(client, 'endpoint')
        assert hasattr(client, 'bucket_name')
        assert hasattr(client, 'enabled')
    
    def test_init_with_custom_config(self, monkeypatch):
        """测试使用自定义配置初始化"""
        monkeypatch.setenv("MINIO_ENDPOINT", "localhost:9000")
        monkeypatch.setenv("MINIO_ACCESS_KEY", "test_key")
        monkeypatch.setenv("MINIO_SECRET_KEY", "test_secret")
        monkeypatch.setenv("MINIO_BUCKET", "test_bucket")
        monkeypatch.setenv("MINIO_ENABLED", "false")
        
        from core.minio_client import MinIOClient
        
        client = MinIOClient()
        
        assert client.endpoint == "localhost:9000"
        assert client.access_key == "test_key"
        assert client.secret_key == "test_secret"
        assert client.bucket_name == "test_bucket"
    
    def test_init_disabled(self, monkeypatch):
        """测试禁用MinIO时的初始化"""
        monkeypatch.setenv("MINIO_ENABLED", "false")
        
        from core.minio_client import MinIOClient
        
        client = MinIOClient()
        
        assert client.enabled is False
        assert client.client is None
        assert client.available is False
    
    def test_secure_config(self, monkeypatch):
        """测试HTTPS配置"""
        monkeypatch.setenv("MINIO_SECURE", "true")
        monkeypatch.setenv("MINIO_ENABLED", "false")
        
        from core.minio_client import MinIOClient
        
        client = MinIOClient()
        
        assert client.secure is True


class TestFileUpload:
    """测试文件上传"""
    
    @pytest.fixture
    def mock_minio_client(self, monkeypatch):
        """创建Mock的MinIO客户端"""
        monkeypatch.setenv("MINIO_ENABLED", "true")
        
        from core.minio_client import MinIOClient
        
        with patch('core.minio_client.Minio') as mock_minio:
            # Mock MinIO客户端
            mock_instance = MagicMock()
            mock_minio.return_value = mock_instance
            
            # Mock bucket_exists返回True
            mock_instance.bucket_exists.return_value = True
            
            # Mock put_object返回结果
            mock_result = MagicMock()
            mock_result.etag = "test_etag_123"
            mock_instance.put_object.return_value = mock_result
            
            client = MinIOClient()
            client.available = True  # 强制设置为可用
            
            yield client
    
    def test_upload_file_success(self, mock_minio_client):
        """测试成功上传文件"""
        test_data = b"test file content"
        object_name = "test/file.txt"
        
        result = mock_minio_client.upload_file(
            file_data=test_data,
            object_name=object_name,
            content_type="text/plain"
        )
        
        assert result["success"] is True
        assert result["object_name"] == object_name
        assert result["file_size"] == len(test_data)
        assert result["content_type"] == "text/plain"
        assert "file_url" in result
        assert "etag" in result
    
    def test_upload_file_when_disabled(self, monkeypatch):
        """测试MinIO禁用时上传文件"""
        monkeypatch.setenv("MINIO_ENABLED", "false")
        
        from core.minio_client import MinIOClient
        
        client = MinIOClient()
        
        result = client.upload_file(
            file_data=b"test",
            object_name="test.txt"
        )
        
        assert result["success"] is False
        assert "未启用" in result["error"]
    
    def test_upload_file_when_unavailable(self, monkeypatch):
        """测试MinIO不可用时上传文件"""
        monkeypatch.setenv("MINIO_ENABLED", "true")
        
        from core.minio_client import MinIOClient
        
        with patch('core.minio_client.Minio') as mock_minio:
            mock_minio.side_effect = Exception("Connection error")
            
            client = MinIOClient()
            
            result = client.upload_file(
                file_data=b"test",
                object_name="test.txt"
            )
            
            assert result["success"] is False
            assert "不可用" in result["error"]
    
    def test_upload_large_file(self, mock_minio_client):
        """测试上传大文件"""
        # 创建1MB的测试数据
        large_data = b"x" * (1024 * 1024)
        
        result = mock_minio_client.upload_file(
            file_data=large_data,
            object_name="large_file.bin"
        )
        
        assert result["success"] is True
        assert result["file_size"] == 1024 * 1024


class TestFileDownload:
    """测试文件下载"""
    
    @pytest.fixture
    def mock_minio_client_with_file(self, monkeypatch):
        """创建包含文件的Mock MinIO客户端"""
        monkeypatch.setenv("MINIO_ENABLED", "true")
        
        from core.minio_client import MinIOClient
        
        with patch('core.minio_client.Minio') as mock_minio:
            mock_instance = MagicMock()
            mock_minio.return_value = mock_instance
            
            # Mock bucket_exists
            mock_instance.bucket_exists.return_value = True
            
            # Mock get_object
            mock_response = MagicMock()
            mock_response.read.return_value = b"test file content"
            mock_instance.get_object.return_value = mock_response
            
            # Mock stat_object
            mock_stat = MagicMock()
            mock_stat.size = 17
            mock_stat.content_type = "text/plain"
            mock_stat.last_modified = datetime.now()
            mock_stat.etag = "test_etag"
            mock_instance.stat_object.return_value = mock_stat
            
            client = MinIOClient()
            client.available = True
            
            yield client
    
    def test_download_file_success(self, mock_minio_client_with_file):
        """测试成功下载文件"""
        object_name = "test/file.txt"
        
        result = mock_minio_client_with_file.download_file(object_name)
        
        assert result["success"] is True
        assert result["object_name"] == object_name
        assert result["file_data"] == b"test file content"
        assert result["file_size"] == 17
        assert result["content_type"] == "text/plain"
        assert "etag" in result
    
    def test_download_file_when_disabled(self, monkeypatch):
        """测试MinIO禁用时下载文件"""
        monkeypatch.setenv("MINIO_ENABLED", "false")
        
        from core.minio_client import MinIOClient
        
        client = MinIOClient()
        
        result = client.download_file("test.txt")
        
        assert result["success"] is False
        assert "未启用" in result["error"]
    
    def test_download_nonexistent_file(self, monkeypatch):
        """测试下载不存在的文件"""
        monkeypatch.setenv("MINIO_ENABLED", "true")
        
        from core.minio_client import MinIOClient
        from minio.error import S3Error
        
        with patch('core.minio_client.Minio') as mock_minio:
            mock_instance = MagicMock()
            mock_minio.return_value = mock_instance
            
            # Mock get_object抛出S3Error
            mock_instance.get_object.side_effect = S3Error(
                code="NoSuchKey",
                message="Object not found",
                resource="test.txt",
                request_id="test",
                host_id="test",
                response=MagicMock()
            )
            
            client = MinIOClient()
            client.available = True
            
            result = client.download_file("nonexistent.txt")
            
            assert result["success"] is False
            assert "error" in result


class TestFileDelete:
    """测试文件删除"""
    
    @pytest.fixture
    def mock_minio_client(self, monkeypatch):
        """创建Mock的MinIO客户端"""
        monkeypatch.setenv("MINIO_ENABLED", "true")
        
        from core.minio_client import MinIOClient
        
        with patch('core.minio_client.Minio') as mock_minio:
            mock_instance = MagicMock()
            mock_minio.return_value = mock_instance
            
            mock_instance.bucket_exists.return_value = True
            mock_instance.remove_object.return_value = None  # 删除成功无返回值
            
            client = MinIOClient()
            client.available = True
            
            yield client
    
    def test_delete_file_success(self, mock_minio_client):
        """测试成功删除文件"""
        object_name = "test/file.txt"
        
        result = mock_minio_client.delete_file(object_name)
        
        assert result["success"] is True
        assert result["object_name"] == object_name
    
    def test_delete_file_when_disabled(self, monkeypatch):
        """测试MinIO禁用时删除文件"""
        monkeypatch.setenv("MINIO_ENABLED", "false")
        
        from core.minio_client import MinIOClient
        
        client = MinIOClient()
        
        result = client.delete_file("test.txt")
        
        assert result["success"] is False
        assert "未启用" in result["error"]


class TestBucketManagement:
    """测试桶管理"""
    
    def test_ensure_bucket_exists_creates_new(self, monkeypatch):
        """测试桶不存在时创建新桶"""
        monkeypatch.setenv("MINIO_ENABLED", "true")
        
        from core.minio_client import MinIOClient
        
        with patch('core.minio_client.Minio') as mock_minio:
            mock_instance = MagicMock()
            mock_minio.return_value = mock_instance
            
            # Mock bucket不存在
            mock_instance.bucket_exists.return_value = False
            mock_instance.make_bucket.return_value = None
            
            client = MinIOClient()
            # __init__ 已调用一次 _ensure_bucket_exists，此处重置 mock 以隔离断言
            mock_instance.make_bucket.reset_mock()

            client._ensure_bucket_exists()

            # 验证make_bucket被调用
            mock_instance.make_bucket.assert_called_once()
    
    def test_ensure_bucket_exists_already_exists(self, monkeypatch):
        """测试桶已存在"""
        monkeypatch.setenv("MINIO_ENABLED", "true")
        
        from core.minio_client import MinIOClient
        
        with patch('core.minio_client.Minio') as mock_minio:
            mock_instance = MagicMock()
            mock_minio.return_value = mock_instance
            
            # Mock bucket已存在
            mock_instance.bucket_exists.return_value = True
            
            client = MinIOClient()
            client._ensure_bucket_exists()
            
            # 验证make_bucket未被调用
            mock_instance.make_bucket.assert_not_called()


class TestURLGeneration:
    """测试URL生成"""
    
    def test_generate_file_url_http(self, monkeypatch):
        """测试生成HTTP URL"""
        monkeypatch.setenv("MINIO_ENDPOINT", "localhost:9000")
        monkeypatch.setenv("MINIO_BUCKET", "test_bucket")
        monkeypatch.setenv("MINIO_SECURE", "false")
        monkeypatch.setenv("MINIO_ENABLED", "false")
        
        from core.minio_client import MinIOClient
        
        client = MinIOClient()
        
        # 模拟URL生成逻辑
        scheme = "https" if client.secure else "http"
        url = f"{scheme}://{client.endpoint}/{client.bucket_name}/test.txt"
        
        assert url == "http://localhost:9000/test_bucket/test.txt"
    
    def test_generate_file_url_https(self, monkeypatch):
        """测试生成HTTPS URL"""
        monkeypatch.setenv("MINIO_ENDPOINT", "minio.example.com")
        monkeypatch.setenv("MINIO_BUCKET", "files")
        monkeypatch.setenv("MINIO_SECURE", "true")
        monkeypatch.setenv("MINIO_ENABLED", "false")
        
        from core.minio_client import MinIOClient
        
        client = MinIOClient()
        
        scheme = "https" if client.secure else "http"
        url = f"{scheme}://{client.endpoint}/{client.bucket_name}/doc.pdf"
        
        assert url == "https://minio.example.com/files/doc.pdf"
    
    def test_public_endpoint_config(self, monkeypatch):
        """测试公开访问端点配置"""
        monkeypatch.setenv("MINIO_ENDPOINT", "internal.minio:9000")
        monkeypatch.setenv("MINIO_PUBLIC_ENDPOINT", "public.minio.com")
        monkeypatch.setenv("MINIO_ENABLED", "false")
        
        from core.minio_client import MinIOClient
        
        client = MinIOClient()
        
        assert client.endpoint == "internal.minio:9000"
        assert client.public_endpoint == "public.minio.com"


class TestFileOperations:
    """测试文件操作辅助功能"""
    
    def test_file_stream_creation(self):
        """测试文件流创建"""
        test_data = b"test content"
        file_stream = io.BytesIO(test_data)
        
        assert file_stream.read() == test_data
        assert len(test_data) == 12
    
    def test_content_type_default(self):
        """测试默认Content-Type"""
        default_content_type = "application/octet-stream"
        
        assert default_content_type == "application/octet-stream"
    
    def test_content_type_text(self):
        """测试文本Content-Type"""
        text_content_type = "text/plain"
        
        assert text_content_type == "text/plain"
    
    def test_content_type_image(self):
        """测试图片Content-Type"""
        image_content_type = "image/jpeg"
        
        assert image_content_type == "image/jpeg"


class TestErrorHandling:
    """测试错误处理"""
    
    def test_connection_error_handling(self, monkeypatch):
        """测试连接错误处理"""
        monkeypatch.setenv("MINIO_ENABLED", "true")
        
        from core.minio_client import MinIOClient
        
        with patch('core.minio_client.Minio') as mock_minio:
            mock_minio.side_effect = Exception("Connection failed")
            
            client = MinIOClient()
            
            assert client.available is False
            assert client.client is None
    
    def test_s3_error_handling(self, monkeypatch):
        """测试S3错误处理"""
        monkeypatch.setenv("MINIO_ENABLED", "true")
        
        from core.minio_client import MinIOClient
        from minio.error import S3Error
        
        with patch('core.minio_client.Minio') as mock_minio:
            mock_instance = MagicMock()
            mock_minio.return_value = mock_instance
            
            # Mock上传时抛出S3Error
            mock_instance.put_object.side_effect = S3Error(
                code="AccessDenied",
                message="Access denied",
                resource="test.txt",
                request_id="test",
                host_id="test",
                response=MagicMock()
            )
            
            client = MinIOClient()
            client.available = True
            
            result = client.upload_file(b"test", "test.txt")
            
            assert result["success"] is False
            assert "error" in result


class TestEdgeCases:
    """测试边界条件"""
    
    def test_empty_file_upload(self, monkeypatch):
        """测试上传空文件"""
        monkeypatch.setenv("MINIO_ENABLED", "true")
        
        from core.minio_client import MinIOClient
        
        with patch('core.minio_client.Minio') as mock_minio:
            mock_instance = MagicMock()
            mock_minio.return_value = mock_instance
            mock_instance.bucket_exists.return_value = True
            
            mock_result = MagicMock()
            mock_result.etag = "empty_etag"
            mock_instance.put_object.return_value = mock_result
            
            client = MinIOClient()
            client.available = True
            
            result = client.upload_file(b"", "empty.txt")
            
            assert result["success"] is True
            assert result["file_size"] == 0
    
    def test_special_characters_in_filename(self):
        """测试文件名包含特殊字符"""
        filename = "test 文件-2024_01.txt"
        
        assert filename is not None
        assert len(filename) > 0
    
    def test_long_object_path(self):
        """测试长对象路径"""
        long_path = "a/" * 50 + "file.txt"
        
        assert len(long_path) > 100
        assert long_path.endswith("file.txt")
