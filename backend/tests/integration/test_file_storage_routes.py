#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
文件存储路由集成测试

覆盖 MinIO 文件上传、下载、删除、列表、信息、预签名 URL 和统计接口。
"""

import io

from fastapi import FastAPI
import httpx
import pytest

from backend.routers import file_storage


class TestFileStorageRoutesIntegration:
    """文件存储路由集成测试"""

    @pytest.fixture
    def test_client(self, monkeypatch):
        """创建隔离测试客户端并 mock MinIO、数据库和认证依赖"""
        app = FastAPI()
        app.include_router(file_storage.router, prefix="/api")

        async def mock_get_async_db():
            yield None

        def mock_get_current_user():
            return {"id": 1, "username": "testuser", "role": "user"}

        app.dependency_overrides[file_storage.get_async_db] = mock_get_async_db
        app.dependency_overrides[file_storage.get_current_user] = mock_get_current_user

        class MockMinioClient:
            def upload_file(self, file_data, object_name, content_type):
                if file_data == b"fail":
                    return {"success": False, "error": "模拟上传失败"}
                return {
                    "success": True,
                    "object_name": object_name,
                    "file_url": f"https://files.example.com/{object_name}",
                    "file_size": len(file_data),
                    "content_type": content_type,
                    "upload_time": "2025-01-01T00:00:00",
                }

            def download_file(self, object_name):
                if object_name == "users/1/uploads/missing.txt":
                    return {"success": False, "error": "not found"}
                return {
                    "success": True,
                    "file_data": b"hello file",
                    "content_type": "text/plain",
                    "file_size": 10,
                }

            def delete_file(self, object_name):
                if object_name == "users/1/uploads/missing.txt":
                    return {"success": False, "error": "not found"}
                return {
                    "success": True,
                    "object_name": object_name,
                    "delete_time": "2025-01-01T00:00:00",
                }

            def list_files(self, prefix="", max_keys=100):
                if prefix == "error":
                    return {"success": False, "error": "list failed"}
                return {
                    "success": True,
                    "files": [
                        {"object_name": "docs/a.txt", "size": 10, "content_type": "text/plain"},
                        {"object_name": "images/a.png", "size": 2048, "content_type": "image/png"},
                    ],
                    "total": 2,
                }

            def get_file_info(self, object_name):
                if object_name == "users/1/uploads/missing.txt":
                    return {"success": False, "error": "not found"}
                return {
                    "success": True,
                    "object_name": object_name,
                    "size": 10,
                    "content_type": "text/plain",
                }

            def generate_presigned_url(self, object_name, expires):
                if object_name == "users/1/uploads/missing.txt":
                    return {"success": False, "error": "not found"}
                return {
                    "success": True,
                    "object_name": object_name,
                    "url": f"https://files.example.com/presigned/{object_name}",
                }

        monkeypatch.setattr(file_storage, "minio_client", MockMinioClient())

        return httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://test",
        )

    @pytest.mark.asyncio
    async def test_upload_file_success(self, test_client):
        """测试单文件上传成功"""
        response = await test_client.post(
            "/api/file/upload",
            files={"file": ("hello.txt", io.BytesIO(b"hello"), "text/plain")},
            data={"folder": "docs"},
        )
        assert response.status_code == 200

        data = response.json()
        assert data["success"] is True
        assert data["message"] == "文件上传成功"
        assert data["data"]["original_filename"] == "hello.txt"
        assert data["data"]["object_name"].startswith("users/1/uploads/")

    @pytest.mark.asyncio
    async def test_upload_file_empty_content(self, test_client):
        """测试上传空文件失败"""
        response = await test_client.post(
            "/api/file/upload",
            files={"file": ("empty.txt", io.BytesIO(b""), "text/plain")},
        )
        assert response.status_code == 400
        assert "文件内容不能为空" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_upload_multiple_files_success(self, test_client):
        """测试批量上传成功"""
        response = await test_client.post(
            "/api/file/upload-multiple",
            files=[
                ("files", ("a.txt", io.BytesIO(b"aaa"), "text/plain")),
                ("files", ("b.txt", io.BytesIO(b"bbb"), "text/plain")),
            ],
            data={"folder": "batch"},
        )
        assert response.status_code == 200

        data = response.json()
        assert data["success"] is True
        assert data["data"]["total_files"] == 2
        assert data["data"]["success_count"] == 2
        assert data["data"]["failed_count"] == 0

    @pytest.mark.asyncio
    async def test_upload_multiple_files_partial_failure(self, test_client):
        """测试批量上传部分失败"""
        response = await test_client.post(
            "/api/file/upload-multiple",
            files=[
                ("files", ("ok.txt", io.BytesIO(b"ok"), "text/plain")),
                ("files", ("fail.txt", io.BytesIO(b"fail"), "text/plain")),
            ],
        )
        assert response.status_code == 200

        data = response.json()
        assert data["data"]["success_count"] == 1
        assert data["data"]["failed_count"] == 1

    @pytest.mark.asyncio
    async def test_download_file_success(self, test_client):
        """测试下载文件成功"""
        response = await test_client.get("/api/file/download/users/1/uploads/docs/a.txt")
        assert response.status_code == 200
        assert response.content == b"hello file"
        assert response.headers["content-length"] == "10"

    @pytest.mark.asyncio
    async def test_download_file_not_found(self, test_client):
        """测试下载不存在文件"""
        response = await test_client.get("/api/file/download/users/1/uploads/missing.txt")
        assert response.status_code == 404
        assert "文件不存在或下载失败" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_delete_file_success(self, test_client):
        """测试删除文件成功"""
        response = await test_client.delete("/api/file/delete/users/1/uploads/docs/a.txt")
        assert response.status_code == 200

        data = response.json()
        assert data["success"] is True
        assert data["message"] == "文件删除成功"
        assert data["data"]["object_name"] == "users/1/uploads/docs/a.txt"

    @pytest.mark.asyncio
    async def test_delete_file_not_found(self, test_client):
        """测试删除不存在文件"""
        response = await test_client.delete("/api/file/delete/users/1/uploads/missing.txt")
        assert response.status_code == 404
        assert "文件删除失败" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_list_files_success(self, test_client):
        """测试获取文件列表成功"""
        response = await test_client.get("/api/file/list?prefix=docs&max_keys=10")
        assert response.status_code == 200

        data = response.json()
        assert data["success"] is True
        assert data["message"] == "获取文件列表成功"
        assert data["data"]["total"] == 2

    @pytest.mark.asyncio
    async def test_get_file_info_success(self, test_client):
        """测试获取文件信息成功"""
        response = await test_client.get("/api/file/info/users/1/uploads/docs/a.txt")
        assert response.status_code == 200

        data = response.json()
        assert data["success"] is True
        assert data["data"]["object_name"] == "users/1/uploads/docs/a.txt"

    @pytest.mark.asyncio
    async def test_generate_presigned_url_success(self, test_client):
        """测试生成预签名 URL 成功"""
        response = await test_client.get("/api/file/presigned-url/users/1/uploads/docs/a.txt?expires_hours=2")
        assert response.status_code == 200

        data = response.json()
        assert data["success"] is True
        assert "presigned" in data["data"]["url"]

    @pytest.mark.asyncio
    async def test_get_file_stats_success(self, test_client):
        """测试获取文件统计成功"""
        response = await test_client.get("/api/file/stats")
        assert response.status_code == 200

        data = response.json()
        assert data["success"] is True
        assert data["data"]["total_count"] == 2
        assert data["data"]["total_size"] == 2058
        assert data["data"]["type_stats"]["text"]["count"] == 1

    @pytest.mark.asyncio
    @pytest.mark.parametrize("path", [
        "/api/file/download/users/2/uploads/other.txt",
        "/api/file/delete/users/2/uploads/other.txt",
        "/api/file/info/users/2/uploads/other.txt",
        "/api/file/presigned-url/users/2/uploads/other.txt",
    ])
    async def test_other_user_object_is_rejected(self, test_client, path):
        """测试不能访问其他用户的对象。"""
        response = await test_client.get(path) if "/download/" in path or "/info/" in path or "/presigned-url/" in path else await test_client.delete(path)
        assert response.status_code == 404
        assert response.json()["detail"] == "文件不存在或无权访问"

    @pytest.mark.asyncio
    async def test_upload_unsupported_type_rejected(self, test_client):
        """测试上传类型限制。"""
        response = await test_client.post(
            "/api/file/upload",
            files={"file": ("script.exe", io.BytesIO(b"not allowed"), "application/octet-stream")},
        )
        assert response.status_code == 400
        assert response.json()["detail"] == "不支持的文件类型"

    @pytest.mark.asyncio
    async def test_upload_size_limit_rejected(self, test_client, monkeypatch):
        """测试上传大小限制。"""
        monkeypatch.setenv("FILE_STORAGE_MAX_UPLOAD_BYTES", "4")
        response = await test_client.post(
            "/api/file/upload",
            files={"file": ("large.txt", io.BytesIO(b"12345"), "text/plain")},
        )
        assert response.status_code == 413
        assert response.json()["detail"] == "文件大小超过限制"
