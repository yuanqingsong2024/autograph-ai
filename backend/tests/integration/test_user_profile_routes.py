#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
用户资料路由集成测试

测试用户资料管理功能，包括头像上传、资料更新、偏好设置等。
"""

from fastapi import FastAPI
import httpx
import pytest
from unittest.mock import MagicMock
from datetime import datetime
import io

from backend.routers import user_profile


class TestUserProfileRoutesIntegration:
    """用户资料路由集成测试"""
    
    @pytest.fixture
    def mock_user(self):
        """Mock 当前用户"""
        return {
            "id": 1,
            "username": "testuser",
            "email": "test@example.com",
            "role": "user"
        }
    
    @pytest.fixture
    def test_client(self, monkeypatch, mock_user):
        """创建测试客户端，mock 依赖"""
        app = FastAPI()
        app.include_router(user_profile.router)
        
        # 使用 FastAPI 依赖覆写机制 mock get_current_user
        app.dependency_overrides[user_profile.get_current_user] = lambda: mock_user
        
        # Mock 数据库查询
        def mock_execute_query(query, params=None):
            # 获取用户资料
            if "FROM users" in query and "WHERE id = ?" in query:
                return [{
                    "id": 1,
                    "username": "testuser",
                    "email": "test@example.com",
                    "bio": "测试简介",
                    "full_name": "测试用户",
                    "avatar_url": "https://example.com/avatar.jpg",
                    "is_admin": "false",
                    "created_at": datetime(2025, 1, 1),
                    "updated_at": datetime(2025, 1, 2)
                }]
            
            # 更新资料时检查用户名/邮箱是否重复
            elif "SELECT id FROM users WHERE username = ? AND id != ?" in query:
                return []
            elif "SELECT id FROM users WHERE email = ? AND id != ?" in query:
                return []

            # 获取用户统计
            elif "COUNT(*) as count FROM generated_content" in query:
                return [{"count": 10}]
            elif "COUNT(*) as count FROM publish_records" in query:
                return [{"count": 4}]
            elif "COUNT(*) as count FROM collected_data" in query:
                return [{"count": 10}]
            
            # 获取用户偏好
            elif "FROM user_preferences" in query:
                return [{
                    "user_id": 1,
                    "theme": "light",
                    "language": "zh-CN",
                    "notifications_email": True,
                    "notifications_push": False,
                    "notifications_in_app": True
                }]
            
            return []
        
        # Mock 数据库更新
        def mock_execute_update(query, params=None):
            return 1
        
        monkeypatch.setattr(
            user_profile.db_manager,
            "execute_query",
            mock_execute_query
        )
        
        monkeypatch.setattr(
            user_profile.db_manager,
            "execute_update",
            mock_execute_update
        )
        
        # Mock 存储管理器
        class MockStorageManager:
            def upload_file(self, file_data, file_path, metadata=None):
                return {
                    "success": True,
                    "url": f"https://storage.example.com/{file_path}",
                    "storage_type": "minio",
                    "size": len(file_data)
                }
        
        monkeypatch.setattr(
            user_profile,
            "storage_manager",
            MockStorageManager()
        )
        
        return httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://test"
        )
    
    @pytest.mark.asyncio
    async def test_get_profile_success(self, test_client):
        """测试获取用户资料成功"""
        response = await test_client.get("/api/v1/user/profile")
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] is True
        assert data["data"]["username"] == "testuser"
        assert data["data"]["email"] == "test@example.com"
        assert "avatar" in data["data"]
    
    @pytest.mark.asyncio
    async def test_update_profile_success(self, test_client):
        """测试更新用户资料成功"""
        request_data = {
            "username": "newusername",
            "bio": "新的简介",
            "full_name": "新用户名"
        }
        
        response = await test_client.put(
            "/api/v1/user/profile",
            json=request_data
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] is True
        assert data["data"]["username"] == "testuser"
    
    @pytest.mark.asyncio
    async def test_upload_avatar_success(self, test_client):
        """测试上传头像成功"""
        # 创建测试图片文件
        file_content = b"fake image content"
        files = {
            "avatar": ("test.jpg", io.BytesIO(file_content), "image/jpeg")
        }
        
        response = await test_client.post(
            "/api/v1/user/avatar",
            files=files
        )
        assert response.status_code == 200
        
        data = response.json()
        assert "avatar_url" in data
        assert "storage.example.com" in data["avatar_url"]
    
    @pytest.mark.asyncio
    async def test_upload_avatar_invalid_format(self, test_client):
        """测试上传头像时格式无效"""
        # 创建非图片文件
        file_content = b"fake pdf content"
        files = {
            "avatar": ("test.pdf", io.BytesIO(file_content), "application/pdf")
        }
        
        response = await test_client.post(
            "/api/v1/user/avatar",
            files=files
        )
        assert response.status_code == 400
        assert "不支持的文件格式" in response.json()["detail"]
    
    @pytest.mark.asyncio
    async def test_get_user_stats_success(self, test_client):
        """测试获取用户统计成功"""
        response = await test_client.get("/api/v1/user/statistics")
        assert response.status_code == 200
        
        data = response.json()
        # 响应可能在 data 字段中
        assert data.get("success") or "data" in data
    
    @pytest.mark.asyncio
    async def test_get_preferences_success(self, test_client):
        """测试获取用户偏好成功"""
        response = await test_client.get("/api/v1/user/preferences")
        assert response.status_code == 200
        
        data = response.json()
        # 数据可能在 data 字段中
        prefs = data.get("data", data)
        assert "theme" in prefs or "language" in prefs
    
    @pytest.mark.asyncio
    async def test_update_preferences_success(self, test_client):
        """测试更新用户偏好成功"""
        request_data = {
            "theme": "dark",
            "language": "en-US",
            "notifications_email": False
        }
        
        response = await test_client.put(
            "/api/v1/user/preferences",
            json=request_data
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data.get("success") is True or "theme" in data.get("data", {})
    
    @pytest.mark.asyncio
    async def test_unauthorized_access(self, test_client):
        """测试未授权访问"""
        # 创建新的 app 不覆盖依赖
        app_no_auth = FastAPI()
        app_no_auth.include_router(user_profile.router)
        
        client_no_auth = httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app_no_auth),
            base_url="http://test"
        )
        
        response = await client_no_auth.get("/api/v1/user/profile")
        await client_no_auth.aclose()
        assert response.status_code == 401
