# 后端测试文档

## 概述

本文档详细说明 Autograph.ai 后端 API 的测试策略、测试用例和测试实践。

## 测试框架

### pytest - Python 测试框架

pytest 是 Python 最流行的测试框架，功能强大且易于使用。

**特点**:
- 简洁的测试语法
- 强大的 fixture 系统
- 丰富的插件生态
- 详细的错误报告
- 参数化测试支持

### 相关插件

| 插件 | 用途 | 版本 |
|------|------|------|
| pytest-asyncio | 异步测试支持 | ^0.21.0 |
| pytest-cov | 代码覆盖率 | ^4.1.0 |
| pytest-mock | Mock 支持 | ^3.12.0 |
| httpx | 异步 HTTP 客户端 | ^0.25.0 |
| faker | 测试数据生成 | ^20.0.0 |

## 测试环境配置

### 项目结构

```
backend/
├── tests/
│   ├── __init__.py
│   ├── conftest.py              # pytest 配置和 fixtures
│   ├── test_auth.py             # 认证测试
│   ├── test_config.py           # 配置测试
│   ├── test_ai_generation.py   # AI 生成测试
│   ├── test_publishing.py      # 发布测试
│   ├── test_data_collection.py # 数据采集测试
│   ├── test_database.py        # 数据库测试
│   └── fixtures/
│       ├── user.py              # 用户测试数据
│       └── content.py           # 内容测试数据
├── main.py
└── pytest.ini
```

### pytest 配置

**pytest.ini**
```ini
[pytest]
testpaths = tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*
asyncio_mode = auto
