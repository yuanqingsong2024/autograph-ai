# 后端核心服务测试补充计划

## 📊 执行摘要

**当前测试覆盖**: 约 15%（仅 4 个测试文件）  
**目标测试覆盖**: 60%+  
**预计工作量**: 5 天  
**优先级**: 高（长期收益最大）

---

## 🔍 现有测试分析

### 当前测试文件

| 文件 | 大小 | 测试内容 |
|------|------|---------|
| `conftest.py` | 1.8 KB | 测试配置和 fixtures |
| `test_api_health.py` | 3.2 KB | API 健康检查 |
| `test_crud_integration.py` | 6.7 KB | CRUD 集成测试 |
| `test_exceptions.py` | 6.1 KB | 异常处理测试 |

**总计**: 4 个文件，约 17.8 KB

### 覆盖情况

**已覆盖**:
- ✅ API 健康检查
- ✅ 基础 CRUD 操作
- ✅ 异常处理机制

**未覆盖**（核心服务）:
- ❌ AI 适配器（10 个文件）
- ❌ 数据采集器（4 个文件）
- ❌ 爬虫（15 个文件）
- ❌ 发布器（11 个文件）
- ❌ JWT 认证流程
- ❌ 工作流引擎
- ❌ 配置管理系统

---

## 🎯 核心服务优先级

### P0 优先级（必须测试）

#### 1. AI 适配器（10 个文件）
**位置**: `backend/services/ai_adapters/`

**关键组件**:
- `openai_adapter.py` - OpenAI 接口
- `dashscope_adapter.py` - 通义千问
- `wenxin_adapter.py` - 文心一言
- `zhipu_adapter.py` - 智谱 AI
- `base_adapter.py` - 基础适配器类

**测试重点**:
- API 请求格式正确性
- 响应解析逻辑
- 错误处理和重试机制
- 速率限制处理
- Token 计数和成本计算

**测试文件**:
```python
tests/unit/test_ai_adapters.py
tests/integration/test_ai_adapters_integration.py
```

**预计工作量**: 1.5 天

---

#### 2. 发布器（11 个文件）
**位置**: `backend/services/publishers/`

**关键组件**:
- `playwright_base.py` - Playwright 基础类
- `wechat_publisher.py` - 微信公众号
- `xiaohongshu_publisher.py` - 小红书
- `toutiao_publisher.py` - 今日头条
- `zhihu_publisher.py` - 知乎
- 其他平台发布器

**测试重点**:
- 登录流程（模拟）
- 内容发布逻辑
- 图片上传处理
- 发布状态检查
- 错误处理和回滚

**测试文件**:
```python
tests/unit/test_publishers.py
tests/integration/test_publisher_flows.py
tests/e2e/test_playwright_publishers.py  # 可选
```

**预计工作量**: 1.5 天

---

#### 3. JWT 认证流程
**位置**: `backend/core/security.py`, `backend/routers/auth.py`

**测试重点**:
- Token 生成正确性
- Token 验证逻辑
- Token 过期处理
- 刷新 Token 机制
- 权限验证

**测试文件**:
```python
tests/unit/test_auth.py
tests/integration/test_auth_flow.py
```

**预计工作量**: 0.5 天

---

### P1 优先级（重要测试）

#### 4. 数据采集器（4 个文件）
**位置**: `backend/services/collectors/`

**测试重点**:
- RSS 解析正确性
- API 调用逻辑
- 数据清洗和转换
- 缓存机制
- 成本控制

**测试文件**:
```python
tests/unit/test_collectors.py
```

**预计工作量**: 0.5 天

---

#### 5. 爬虫（15 个文件）
**位置**: `backend/services/crawlers/`

**测试重点**:
- HTML 解析正确性
- 反爬虫机制应对
- 速率限制遵守
- 错误处理和重试

**测试文件**:
```python
tests/unit/test_crawlers.py
tests/integration/test_crawler_flows.py  # 可选
```

**预计工作量**: 1 天

---

### P2 优先级（可选测试）

#### 6. 工作流引擎
**位置**: `backend/services/workflow/`（如果存在）

**测试重点**:
- 工作流执行顺序
- 条件分支逻辑
- 错误处理和补偿
- 状态持久化

**预计工作量**: 0.5 天

---

## 📋 测试实施计划

### 阶段 1：单元测试（3 天）

**目标**: 测试独立组件的业务逻辑

**重点模块**:
1. AI 适配器单元测试（1.5 天）
2. 发布器单元测试（1 天）
3. JWT 认证单元测试（0.5 天）

**测试策略**:
- 使用 `pytest` + `pytest-asyncio`
- Mock 外部 API 调用（httpx, aiohttp）
- Mock 数据库操作（使用 SQLite 内存数据库）
- 使用 `pytest-mock` 进行依赖注入

**示例测试结构**:
```python
# tests/unit/test_ai_adapters.py

import pytest
from unittest.mock import AsyncMock, MagicMock
from services.ai_adapters.openai_adapter import OpenAIAdapter

@pytest.fixture
def openai_adapter():
    return OpenAIAdapter(api_key="test_key")

@pytest.mark.asyncio
async def test_openai_generate_content(openai_adapter, mocker):
    """测试 OpenAI 内容生成"""
    # Mock httpx.AsyncClient
    mock_response = {
        "choices": [{"message": {"content": "Generated content"}}],
        "usage": {"total_tokens": 100}
    }
    mocker.patch.object(
        openai_adapter.client, 
        'post', 
        return_value=AsyncMock(json=lambda: mock_response)
    )
    
    result = await openai_adapter.generate_content("Test prompt")
    
    assert result["content"] == "Generated content"
    assert result["tokens"] == 100

@pytest.mark.asyncio
async def test_openai_rate_limit_error(openai_adapter, mocker):
    """测试 OpenAI 速率限制错误处理"""
    mocker.patch.object(
        openai_adapter.client,
        'post',
        side_effect=Exception("Rate limit exceeded")
    )
    
    with pytest.raises(Exception, match="Rate limit"):
        await openai_adapter.generate_content("Test prompt")
```

---

### 阶段 2：集成测试（1.5 天）

**目标**: 测试组件间交互和端到端流程

**重点模块**:
1. AI 适配器集成测试（0.5 天）
2. 发布器集成测试（0.5 天）
3. JWT 认证流程测试（0.5 天）

**测试策略**:
- 使用真实数据库（SQLite for dev）
- Mock 外部 API（避免实际调用）
- 测试完整业务流程

**示例测试结构**:
```python
# tests/integration/test_auth_flow.py

import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_full_auth_flow():
    """测试完整认证流程"""
    # 1. 用户注册
    response = client.post("/api/auth/register", json={
        "username": "testuser",
        "email": "test@example.com",
        "password": "Test123456"
    })
    assert response.status_code == 201
    
    # 2. 用户登录
    response = client.post("/api/auth/login", json={
        "username": "testuser",
        "password": "Test123456"
    })
    assert response.status_code == 200
    token = response.json()["access_token"]
    
    # 3. 访问受保护资源
    response = client.get(
        "/api/users/me",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    assert response.json()["username"] == "testuser"
    
    # 4. 刷新 Token
    response = client.post(
        "/api/auth/refresh",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    new_token = response.json()["access_token"]
    assert new_token != token
```

---

### 阶段 3：E2E 测试（0.5 天，可选）

**目标**: 测试用户完整使用流程

**重点场景**:
1. 数据采集 → AI 生成 → 发布流程
2. 工作流自动化执行

**测试策略**:
- 使用 Playwright（前后端联调）
- Mock 第三方平台（避免实际发布）

---

## 🛠️ 测试环境配置

### 依赖安装

```bash
cd backend
pip install pytest pytest-asyncio pytest-cov pytest-mock httpx
```

### pytest 配置

创建 `backend/pytest.ini`:
```ini
[pytest]
asyncio_mode = auto
testpaths = tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*
addopts = 
    -v
    --tb=short
    --cov=services
    --cov=routers
    --cov=core
    --cov-report=term-missing
    --cov-report=html
```

### conftest.py 增强

```python
# tests/conftest.py

import pytest
import asyncio
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from core.database import Base, get_db
from main import app

# 测试数据库配置
TEST_DATABASE_URL = "sqlite:///./test.db"

@pytest.fixture(scope="session")
def event_loop():
    """创建事件循环"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()

@pytest.fixture(scope="function")
def test_db():
    """创建测试数据库"""
    engine = create_engine(TEST_DATABASE_URL)
    Base.metadata.create_all(bind=engine)
    
    TestingSessionLocal = sessionmaker(bind=engine)
    db = TestingSessionLocal()
    
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)

@pytest.fixture
def mock_ai_adapter(mocker):
    """Mock AI 适配器"""
    mock = mocker.MagicMock()
    mock.generate_content = AsyncMock(return_value={
        "content": "Generated content",
        "tokens": 100
    })
    return mock
```

---

## 📈 预期测试覆盖率

### 当前覆盖率
- **整体**: ~15%
- **核心服务**: ~0%

### 目标覆盖率（完成所有测试后）

| 模块 | 当前 | 目标 | 优先级 |
|------|------|------|--------|
| AI 适配器 | 0% | 80% | P0 |
| 发布器 | 0% | 70% | P0 |
| JWT 认证 | 0% | 90% | P0 |
| 数据采集器 | 0% | 70% | P1 |
| 爬虫 | 0% | 60% | P1 |
| 工作流引擎 | 0% | 60% | P2 |
| **整体** | **15%** | **60%+** | - |

---

## 🎯 测试编写指南

### 单元测试最佳实践

1. **一个测试只测试一件事**
```python
# 好的例子
def test_openai_successful_response():
    # 只测试成功响应

def test_openai_rate_limit_error():
    # 只测试速率限制错误

# 坏的例子
def test_openai_all_cases():
    # 测试所有情况（太复杂）
```

2. **使用描述性的测试名称**
```python
# 好的例子
def test_openai_adapter_retries_on_network_error():
    pass

# 坏的例子
def test_1():
    pass
```

3. **AAA 模式（Arrange-Act-Assert）**
```python
def test_example():
    # Arrange: 准备测试数据
    adapter = OpenAIAdapter(api_key="test")
    
    # Act: 执行被测试的操作
    result = adapter.parse_response(mock_response)
    
    # Assert: 验证结果
    assert result["content"] == "Expected content"
```

4. **Mock 外部依赖**
```python
@pytest.mark.asyncio
async def test_with_mock(mocker):
    mock_http = mocker.patch('httpx.AsyncClient')
    # 测试逻辑
```

---

## 🚀 执行时间表

### 第 1 天：AI 适配器测试
- [ ] 设置测试环境和 fixtures
- [ ] 编写 OpenAI 适配器测试
- [ ] 编写 DashScope 适配器测试
- [ ] 编写文心一言适配器测试

### 第 2 天：AI 适配器测试（续）+ 发布器测试
- [ ] 编写智谱 AI 适配器测试
- [ ] 编写基础适配器测试
- [ ] 开始发布器测试（Playwright 基类）

### 第 3 天：发布器测试
- [ ] 微信公众号发布器测试
- [ ] 小红书发布器测试
- [ ] 今日头条发布器测试
- [ ] 知乎发布器测试

### 第 4 天：JWT 认证 + 数据采集器
- [ ] JWT 生成和验证测试
- [ ] 认证流程集成测试
- [ ] 数据采集器单元测试
- [ ] 爬虫测试（开始）

### 第 5 天：爬虫测试 + 整体验证
- [ ] 爬虫测试（完成）
- [ ] 运行完整测试套件
- [ ] 生成覆盖率报告
- [ ] 修复发现的问题
- [ ] 更新文档

---

## 💡 后续改进建议

### 短期（1 个月内）
1. 补充缺失的单元测试
2. 达到 60% 测试覆盖率
3. 建立 CI/CD 自动测试流程

### 中期（3 个月内）
1. 补充集成测试
2. 达到 70% 测试覆盖率
3. 引入性能测试

### 长期（6 个月内）
1. 补充 E2E 测试
2. 达到 80% 测试覆盖率
3. 建立自动化测试报告系统

---

## 📝 相关文档

- **pytest 官方文档**: https://docs.pytest.org/
- **pytest-asyncio 文档**: https://pytest-asyncio.readthedocs.io/
- **FastAPI 测试文档**: https://fastapi.tiangolo.com/tutorial/testing/
- **SQLAlchemy 测试**: https://docs.sqlalchemy.org/en/14/orm/session_basics.html#using-thread-local-scope-with-web-applications

---

**文档生成**: 2026-06-03  
**预计工作量**: 5 天  
**目标覆盖率**: 60%+  
**优先级**: P0（长期收益最大）
