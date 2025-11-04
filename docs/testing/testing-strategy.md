# Autograph.ai 测试策略文档

## 概述

本文档定义了 Autograph.ai 项目的测试策略、测试类型、测试覆盖率要求和最佳实践。我们采用多层次的测试方法，确保系统的质量、可靠性和可维护性。

## 测试金字塔

```
        /\
       /  \
      / E2E \          少量 - 关键业务流程
     /______\
    /        \
   /  集成测试 \       适量 - 模块间交互
  /____________\
 /              \
/    单元测试     \    大量 - 核心业务逻辑
/________________\
```

## 测试类型

### 1. 单元测试 (Unit Tests)

**目标**: 测试独立的函数、类和组件

**覆盖范围**:
- 工具函数
- 业务逻辑
- 数据处理
- 状态管理
- 组件逻辑

**覆盖率要求**: 
- 核心业务逻辑: ≥ 80%
- 工具函数: ≥ 90%
- 整体代码: ≥ 70%

### 2. 集成测试 (Integration Tests)

**目标**: 测试模块间的交互和数据流

**覆盖范围**:
- API 端点
- 数据库操作
- 服务层交互
- 外部 API 调用

**覆盖率要求**: 
- 关键 API: 100%
- 数据库操作: ≥ 80%

### 3. 端到端测试 (E2E Tests)

**目标**: 测试完整的用户场景和业务流程

**覆盖范围**:
- 用户认证流程
- 数据采集流程
- AI 内容生成流程
- 内容发布流程
- 系统配置流程

**覆盖率要求**: 
- 核心业务流程: 100%

### 4. 可访问性测试 (Accessibility Tests)

**目标**: 确保应用符合 WCAG 2.1 AA 标准

**覆盖范围**:
- 键盘导航
- 屏幕阅读器支持
- 颜色对比度
- ARIA 标签
- 焦点管理

### 5. 性能测试 (Performance Tests)

**目标**: 验证系统性能指标

**覆盖范围**:
- 页面加载时间
- API 响应时间
- 数据库查询性能
- 并发处理能力

## 测试工具栈

### 前端测试工具

| 工具 | 用途 | 版本 |
|------|------|------|
| Vitest | 单元测试框架 | ^1.1.0 |
| @vue/test-utils | Vue 组件测试 | ^2.4.0 |
| Playwright | E2E 测试 | ^1.40.0 |
| axe-playwright | 可访问性测试 | ^1.2.0 |
| @vitest/coverage-v8 | 代码覆盖率 | ^1.1.0 |

### 后端测试工具

| 工具 | 用途 | 版本 |
|------|------|------|
| pytest | 测试框架 | ^7.4.0 |
| pytest-asyncio | 异步测试 | ^0.21.0 |
| pytest-cov | 代码覆盖率 | ^4.1.0 |
| httpx | HTTP 客户端 | ^0.25.0 |
| faker | 测试数据生成 | ^20.0.0 |

## 测试环境配置

### 前端测试环境

**Vitest 配置** (`vitest.config.js`)
```javascript
import { defineConfig } from 'vitest/config'
import vue from '@vitejs/plugin-vue'
import path from 'path'

export default defineConfig({
  plugins: [vue()],
  test: {
    globals: true,
    environment: 'jsdom',
    setupFiles: ['./tests/setup.js'],
    coverage: {
      provider: 'v8',
      reporter: ['text', 'json', 'html'],
      exclude: [
        'node_modules/',
        'tests/',
        '**/*.spec.js',
        '**/*.test.js'
      ],
      thresholds: {
        lines: 70,
        functions: 70,
        branches: 70,
        statements: 70
      }
    }
  },
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src')
    }
  }
})
```

**Playwright 配置** (`playwright.config.js`)
```javascript
import { defineConfig, devices } from '@playwright/test'

export default defineConfig({
  testDir: './tests/e2e',
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  workers: process.env.CI ? 1 : undefined,
  reporter: 'html',
  use: {
    baseURL: 'http://localhost:5173',
    trace: 'on-first-retry',
    screenshot: 'only-on-failure'
  },
  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] }
    },
    {
      name: 'firefox',
      use: { ...devices['Desktop Firefox'] }
    },
    {
      name: 'webkit',
      use: { ...devices['Desktop Safari'] }
    }
  ],
  webServer: {
    command: 'npm run dev',
    url: 'http://localhost:5173',
    reuseExistingServer: !process.env.CI
  }
})
```

### 后端测试环境

**pytest 配置** (`pytest.ini`)
```ini
[pytest]
testpaths = tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*
asyncio_mode = auto
addopts = 
    --verbose
    --cov=backend
    --cov-report=html
    --cov-report=term
    --cov-fail-under=70
```

**测试数据库配置**
```python
# tests/conftest.py
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

TEST_DATABASE_URL = "sqlite:///./test.db"

@pytest.fixture(scope="function")
def test_db():
    engine = create_engine(TEST_DATABASE_URL)
    TestingSessionLocal = sessionmaker(bind=engine)
    
    # 创建测试表
    Base.metadata.create_all(bind=engine)
    
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        # 清理测试数据
        Base.metadata.drop_all(bind=engine)
```

## 测试命令

### 前端测试命令

```bash
# 运行所有单元测试
npm run test

# 运行测试并生成覆盖率报告
npm run test:coverage

# 监听模式运行测试
npm run test:watch

# 运行 E2E 测试
npm run test:e2e

# 运行可访问性测试
npm run test:a11y

# 运行所有测试
npm run test:all
```

### 后端测试命令

```bash
# 运行所有测试
pytest

# 运行特定测试文件
pytest tests/test_auth.py

# 运行特定测试函数
pytest tests/test_auth.py::test_login

# 生成覆盖率报告
pytest --cov=backend --cov-report=html

# 运行标记的测试
pytest -m "unit"
pytest -m "integration"

# 详细输出
pytest -v

# 显示打印输出
pytest -s
```

## 测试最佳实践

### 通用原则

1. **测试独立性**: 每个测试应该独立运行，不依赖其他测试
2. **测试可重复性**: 测试结果应该一致，不受运行顺序影响
3. **测试清晰性**: 测试名称应该清楚描述测试内容
4. **测试完整性**: 包含 Arrange、Act、Assert 三个阶段
5. **避免测试实现细节**: 测试行为而非实现

### 命名规范

**测试文件命名**:
- 单元测试: `*.spec.js` 或 `test_*.py`
- E2E 测试: `*.e2e.spec.js`
- 集成测试: `*.integration.spec.js`

**测试函数命名**:
- 描述性命名: `test_user_can_login_with_valid_credentials`
- 使用 should/can 模式: `should_return_error_when_password_is_invalid`

### 测试数据管理

**使用 Fixtures**:
```python
@pytest.fixture
def sample_user():
    return {
        "username": "testuser",
        "email": "test@example.com",
        "password": "password123"
    }

def test_create_user(sample_user):
    result = create_user(sample_user)
    assert result["success"] == True
```

**使用 Factory**:
```javascript
// tests/factories/user.factory.js
export function createUser(overrides = {}) {
  return {
    id: 1,
    username: 'testuser',
    email: 'test@example.com',
    role: 'user',
    ...overrides
  }
}
```

### Mock 和 Stub

**前端 Mock 示例**:
```javascript
import { vi } from 'vitest'

// Mock API 调用
vi.mock('@/api', () => ({
  login: vi.fn(() => Promise.resolve({ token: 'fake-token' }))
}))

// Mock localStorage
const localStorageMock = {
  getItem: vi.fn(),
  setItem: vi.fn(),
  clear: vi.fn()
}
global.localStorage = localStorageMock
```

**后端 Mock 示例**:
```python
from unittest.mock import Mock, patch

@patch('services.ai_service.call_openai_api')
def test_generate_content(mock_api):
    mock_api.return_value = {"content": "Generated text"}
    
    result = generate_content({"title": "Test"})
    assert result["content"] == "Generated text"
    mock_api.assert_called_once()
```

## 持续集成 (CI)

### GitHub Actions 配置

```yaml
name: Tests

on:
  push:
    branches: [ main, develop ]
  pull_request:
    branches: [ main, develop ]

jobs:
  frontend-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-node@v3
        with:
          node-version: '18'
      - name: Install dependencies
        run: cd frontend && npm ci
      - name: Run unit tests
        run: cd frontend && npm run test:coverage
      - name: Run E2E tests
        run: cd frontend && npm run test:e2e
      - name: Upload coverage
        uses: codecov/codecov-action@v3

  backend-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.9'
      - name: Install dependencies
        run: cd backend && pip install -r requirements.txt
      - name: Run tests
        run: cd backend && pytest --cov=. --cov-report=xml
      - name: Upload coverage
        uses: codecov/codecov-action@v3
```

## 测试报告

### 覆盖率报告

测试完成后，查看覆盖率报告：

**前端**:
- HTML 报告: `frontend/coverage/index.html`
- 终端输出: 运行 `npm run test:coverage`

**后端**:
- HTML 报告: `backend/htmlcov/index.html`
- 终端输出: 运行 `pytest --cov`

### 测试结果分析

**关键指标**:
- 测试通过率: 应保持 100%
- 代码覆盖率: 核心模块 ≥ 80%
- 测试执行时间: 单元测试 < 5 分钟，E2E 测试 < 15 分钟
- 失败测试数: 0

## 测试维护

### 定期审查

- 每月审查测试覆盖率
- 删除过时的测试
- 更新测试数据
- 优化慢速测试

### 测试重构

当代码重构时，同步更新测试：
1. 保持测试通过
2. 更新测试用例
3. 验证覆盖率不降低
4. 更新测试文档

## 参考资源

- [Vitest 文档](https://vitest.dev/)
- [Playwright 文档](https://playwright.dev/)
- [pytest 文档](https://docs.pytest.org/)
- [Vue Test Utils 文档](https://test-utils.vuejs.org/)
- [WCAG 2.1 标准](https://www.w3.org/WAI/WCAG21/quickref/)
