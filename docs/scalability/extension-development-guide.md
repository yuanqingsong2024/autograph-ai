# Autograph.ai 扩展开发指南

## 概述

本指南为开发者提供详细的扩展开发说明，包括开发环境搭建、开发流程、测试方法、发布流程和最佳实践。

## 1. 开发环境搭建

### 1.1 前置要求

**系统要求**
- Python 3.9+
- Node.js 18+
- Git

**开发工具**
- VS Code 或 PyCharm
- Postman 或类似 API 测试工具
- Docker (可选)

### 1.2 克隆项目

```bash
# 克隆主项目
git clone https://github.com/your-org/autograph-ai.git
cd autograph-ai

# 安装依赖
cd backend && pip install -r requirements.txt
cd ../frontend && npm install
```

### 1.3 配置开发环境

**后端配置** (`.env`)
```bash
DATABASE_TYPE=sqlite
DATABASE_URL=sqlite:///database/autograph_ai.db
OPENAI_API_KEY=your_key_here
DEBUG=True
```

**前端配置** (`.env.local`)
```bash
VITE_API_BASE_URL=http://localhost:8888/api
VITE_DEBUG=true
```

### 1.4 启动开发服务器

```bash
# 启动后端
cd backend
python main.py

# 启动前端（新终端）
cd frontend
npm run dev
```

## 2. 插件开发

### 2.1 创建插件项目

```bash
# 创建插件目录
mkdir -p backend/plugins/my_plugin
cd backend/plugins/my_plugin

# 创建必要文件
touch __init__.py
touch config.json
touch README.md
```

### 2.2 插件结构

```
my_plugin/
├── __init__.py          # 插件主文件
├── config.json          # 插件配置
├── README.md            # 插件文档
├── requirements.txt     # 依赖列表（可选）
├── tests/               # 测试文件
│   └── test_plugin.py
└── assets/              # 资源文件（可选）
    └── icon.png
```

### 2.3 实现插件

**__init__.py**
```python
from core.plugin_interface import PluginInterface
from typing import Dict, Any, Optional

class Plugin(PluginInterface):
    """我的插件"""
    
    @property
    def name(self) -> str:
        return "my_plugin"
    
    @property
    def version(self) -> str:
        return "1.0.0"
    
    @property
    def description(self) -> str:
        return "这是一个示例插件"
    
    def initialize(self, config: Dict[str, Any]) -> bool:
        """初始化插件"""
        self.config = config
        self.enabled = config.get("enabled", True)
        
        # 初始化逻辑
        print(f"Plugin {self.name} initialized")
        return True
    
    def shutdown(self) -> bool:
        """关闭插件"""
        # 清理资源
        print(f"Plugin {self.name} shutdown")
        return True
    
    def on_content_generated(self, content: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """内容生成后钩子"""
        if not self.enabled:
            return None
        
        # 处理内容
        processed_content = self.process_content(content)
        return processed_content
    
    def process_content(self, content: Dict[str, Any]) -> Dict[str, Any]:
        """处理内容的具体逻辑"""
        # 实现你的逻辑
        return content
```

**config.json**
```json
{
  "name": "my_plugin",
  "version": "1.0.0",
  "author": "Your Name",
  "description": "这是一个示例插件",
  "homepage": "https://github.com/your-org/my-plugin",
  "license": "MIT",
  "dependencies": [],
  "config_schema": {
    "type": "object",
    "properties": {
      "enabled": {
        "type": "boolean",
        "default": true,
        "description": "是否启用插件"
      },
      "api_key": {
        "type": "string",
        "description": "API 密钥"
      }
    },
    "required": ["api_key"]
  }
}
```

### 2.4 测试插件

**tests/test_plugin.py**
```python
import pytest
from plugins.my_plugin import Plugin

def test_plugin_initialization():
    """测试插件初始化"""
    plugin = Plugin()
    config = {"enabled": True, "api_key": "test_key"}
    
    assert plugin.initialize(config) == True
    assert plugin.name == "my_plugin"
    assert plugin.version == "1.0.0"

def test_content_processing():
    """测试内容处理"""
    plugin = Plugin()
    plugin.initialize({"enabled": True})
    
    content = {
        "title": "Test Title",
        "content": "Test Content"
    }
    
    result = plugin.on_content_generated(content)
    assert result is not None
    assert "title" in result

def test_plugin_shutdown():
    """测试插件关闭"""
    plugin = Plugin()
    plugin.initialize({"enabled": True})
    
    assert plugin.shutdown() == True
```

运行测试:
```bash
pytest tests/test_plugin.py -v
```

## 3. 平台适配器开发

### 3.1 创建适配器

```bash
# 创建适配器文件
touch backend/adapters/my_platform_adapter.py
```

### 3.2 实现适配器

```python
# backend/adapters/my_platform_adapter.py
from core.platform_adapter import PlatformAdapter
from typing import Dict, Any
import requests

class MyPlatformAdapter(PlatformAdapter):
    """我的平台适配器"""
    
    @property
    def platform_name(self) -> str:
        return "我的平台"
    
    @property
    def platform_id(self) -> str:
        return "my_platform"
    
    def verify_config(self, config: Dict[str, Any]) -> bool:
        """验证配置"""
        required_fields = ["api_key", "api_secret"]
        return all(field in config for field in required_fields)
    
    def publish(self, content: Dict[str, Any], config: Dict[str, Any]) -> Dict[str, Any]:
        """发布内容"""
        # 格式化内容
        formatted = self.format_content(content)
        
        # 调用平台 API
        api_url = "https://api.myplatform.com/publish"
        headers = {
            "Authorization": f"Bearer {config['api_key']}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "title": formatted["title"],
            "content": formatted["content"],
            "tags": formatted.get("tags", [])
        }
        
        try:
            response = requests.post(api_url, headers=headers, json=payload, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                return {
                    "success": True,
                    "publish_id": data["id"],
                    "publish_url": data["url"]
                }
            else:
                return {
                    "success": False,
                    "error": f"API error: {response.status_code}"
                }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def get_publish_status(self, publish_id: str) -> str:
        """获取发布状态"""
        # 实现状态查询逻辑
        return "published"
    
    def format_content(self, content: Dict[str, Any]) -> Dict[str, Any]:
        """格式化内容"""
        # 平台特定的格式化逻辑
        return {
            "title": content["title"][:100],  # 标题限制
            "content": content["content"],
            "tags": content.get("tags", [])
        }
    
    def get_config_schema(self) -> Dict[str, Any]:
        """获取配置模式"""
        return {
            "type": "object",
            "properties": {
                "api_key": {
                    "type": "string",
                    "title": "API Key",
                    "description": "平台 API 密钥"
                },
                "api_secret": {
                    "type": "string",
                    "title": "API Secret",
                    "description": "平台 API 密钥"
                }
            },
            "required": ["api_key", "api_secret"]
        }
```

### 3.3 注册适配器

```python
# backend/main.py
from core.platform_registry import platform_registry
from adapters.my_platform_adapter import MyPlatformAdapter

# 注册适配器
platform_registry.register(MyPlatformAdapter)
```

### 3.4 测试适配器

```python
# tests/test_my_platform_adapter.py
import pytest
from adapters.my_platform_adapter import MyPlatformAdapter

def test_adapter_properties():
    """测试适配器属性"""
    adapter = MyPlatformAdapter()
    
    assert adapter.platform_name == "我的平台"
    assert adapter.platform_id == "my_platform"

def test_config_validation():
    """测试配置验证"""
    adapter = MyPlatformAdapter()
    
    valid_config = {
        "api_key": "test_key",
        "api_secret": "test_secret"
    }
    assert adapter.verify_config(valid_config) == True
    
    invalid_config = {"api_key": "test_key"}
    assert adapter.verify_config(invalid_config) == False

def test_content_formatting():
    """测试内容格式化"""
    adapter = MyPlatformAdapter()
    
    content = {
        "title": "Test Title",
        "content": "Test Content",
        "tags": ["tag1", "tag2"]
    }
    
    formatted = adapter.format_content(content)
    assert "title" in formatted
    assert "content" in formatted
    assert "tags" in formatted
```

## 4. AI 模型适配器开发

### 4.1 创建模型适配器

```python
# backend/adapters/my_model_adapter.py
from core.ai_model_adapter import AIModelAdapter, ModelCapability
from typing import Dict, Any, List, Optional
import requests

class MyModelAdapter(AIModelAdapter):
    """我的 AI 模型适配器"""
    
    @property
    def model_id(self) -> str:
        return "my_model"
    
    @property
    def model_name(self) -> str:
        return "My AI Model"
    
    @property
    def provider(self) -> str:
        return "My Company"
    
    @property
    def capabilities(self) -> List[ModelCapability]:
        return [
            ModelCapability.TEXT_GENERATION,
            ModelCapability.SUMMARIZATION
        ]
    
    def validate_config(self, config: Dict[str, Any]) -> bool:
        """验证配置"""
        return "api_endpoint" in config and "api_key" in config
    
    async def generate(
        self,
        prompt: str,
        params: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """生成内容"""
        params = params or self.get_default_params()
        
        try:
            response = requests.post(
                self.api_endpoint,
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={
                    "prompt": prompt,
                    "temperature": params.get("temperature", 0.7),
                    "max_length": params.get("max_tokens", 2000)
                },
                timeout=120
            )
            
            if response.status_code == 200:
                data = response.json()
                return {
                    "success": True,
                    "content": data["generated_text"],
                    "model": self.model_id
                }
            else:
                return {
                    "success": False,
                    "error": f"API error: {response.status_code}"
                }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    async def generate_stream(
        self,
        prompt: str,
        params: Optional[Dict[str, Any]] = None
    ):
        """流式生成"""
        # 实现流式生成逻辑
        pass
    
    def get_param_schema(self) -> Dict[str, Any]:
        """获取参数模式"""
        return {
            "type": "object",
            "properties": {
                "temperature": {
                    "type": "number",
                    "minimum": 0,
                    "maximum": 1,
                    "default": 0.7
                },
                "max_tokens": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 4000,
                    "default": 2000
                }
            }
        }
```

### 4.2 注册模型

```python
# backend/main.py
from core.model_manager import model_manager
from adapters.my_model_adapter import MyModelAdapter

# 注册模型
model_manager.register_model(
    MyModelAdapter(),
    weight=0.8
)
```

## 5. 前端扩展开发

### 5.1 创建前端插件

```javascript
// frontend/src/plugins/my-plugin/index.js
export default {
  name: 'my-plugin',
  version: '1.0.0',
  description: '我的前端插件',
  
  initialize() {
    console.log('My plugin initialized')
    
    // 注册钩子
    this.registerHooks()
    
    // 注册组件
    this.registerComponents()
  },
  
  registerHooks() {
    // 注册生命周期钩子
    pluginSystem.registerHook('before-publish', this.beforePublish.bind(this))
    pluginSystem.registerHook('after-generate', this.afterGenerate.bind(this))
  },
  
  registerComponents() {
    // 注册自定义组件
    // app.component('MyComponent', MyComponent)
  },
  
  async beforePublish(content) {
    // 发布前处理
    console.log('Before publish:', content)
    return content
  },
  
  async afterGenerate(content) {
    // 生成后处理
    console.log('After generate:', content)
    return content
  }
}
```

### 5.2 注册前端插件

```javascript
// frontend/src/main.js
import { pluginSystem } from '@/core/plugin-system'
import myPlugin from '@/plugins/my-plugin'

// 注册插件
pluginSystem.registerPlugin(myPlugin)
```

## 6. 文档编写

### 6.1 README 模板

```markdown
# My Plugin

简短描述你的插件功能。

## 功能特性

- 特性 1
- 特性 2
- 特性 3

## 安装

\`\`\`bash
# 安装依赖
pip install -r requirements.txt
\`\`\`

## 配置

\`\`\`json
{
  "enabled": true,
  "api_key": "your_api_key"
}
\`\`\`

## 使用方法

\`\`\`python
from plugins.my_plugin import Plugin

plugin = Plugin()
plugin.initialize(config)
\`\`\`

## API 文档

### initialize(config)

初始化插件。

**参数:**
- `config` (dict): 配置字典

**返回:**
- `bool`: 初始化是否成功

## 示例

\`\`\`python
# 示例代码
\`\`\`

## 许可证

MIT
```

### 6.2 API 文档

使用 Sphinx 或类似工具生成 API 文档:

```bash
# 安装 Sphinx
pip install sphinx

# 初始化文档
sphinx-quickstart docs

# 生成文档
cd docs
make html
```

## 7. 发布流程

### 7.1 版本管理

使用语义化版本号 (Semantic Versioning):
- MAJOR.MINOR.PATCH
- 例如: 1.0.0, 1.1.0, 1.1.1

### 7.2 打包

**Python 插件打包**

```bash
# 创建 setup.py
cat > setup.py << EOF
from setuptools import setup, find_packages

setup(
    name='autograph-my-plugin',
    version='1.0.0',
    packages=find_packages(),
    install_requires=[
        # 依赖列表
    ],
)
EOF

# 打包
python setup.py sdist bdist_wheel
```

**前端插件打包**

```bash
# 使用 npm 打包
npm pack
```

### 7.3 发布到插件市场

1. 创建插件仓库
2. 编写完整文档
3. 添加示例代码
4. 提交到插件市场

## 8. 最佳实践

### 8.1 代码质量

- 遵循 PEP 8 (Python) 和 ESLint (JavaScript)
- 使用类型注解
- 编写清晰的注释
- 保持函数简短

### 8.2 错误处理

```python
try:
    # 可能出错的代码
    result = risky_operation()
except SpecificException as e:
    # 处理特定异常
    logger.error(f"Error: {e}")
    return {"success": False, "error": str(e)}
except Exception as e:
    # 处理通用异常
    logger.exception("Unexpected error")
    return {"success": False, "error": "Internal error"}
```

### 8.3 日志记录

```python
import logging

logger = logging.getLogger(__name__)

def my_function():
    logger.info("Function started")
    try:
        # 业务逻辑
        logger.debug("Processing data")
    except Exception as e:
        logger.error(f"Error occurred: {e}", exc_info=True)
```

### 8.4 性能优化

- 使用异步操作
- 实现缓存机制
- 避免阻塞操作
- 批量处理数据

### 8.5 安全考虑

- 验证所有输入
- 使用参数化查询
- 加密敏感数据
- 实施访问控制

## 9. 调试技巧

### 9.1 使用调试器

**Python 调试**
```python
import pdb

def my_function():
    pdb.set_trace()  # 设置断点
    # 代码
```

**JavaScript 调试**
```javascript
function myFunction() {
  debugger;  // 设置断点
  // 代码
}
```

### 9.2 日志调试

```python
# 启用详细日志
logging.basicConfig(level=logging.DEBUG)
```

### 9.3 单元测试

```bash
# 运行特定测试
pytest tests/test_my_plugin.py::test_specific_function -v

# 运行并显示输出
pytest tests/ -s

# 生成覆盖率报告
pytest --cov=plugins/my_plugin tests/
```

## 10. 常见问题

### Q: 如何调试插件加载失败？

A: 检查以下几点:
1. 插件目录结构是否正确
2. `__init__.py` 是否存在
3. 插件类名是否为 `Plugin`
4. 查看错误日志

### Q: 如何处理插件依赖冲突？

A: 使用虚拟环境隔离依赖:
```bash
python -m venv plugin_env
source plugin_env/bin/activate
pip install -r requirements.txt
```

### Q: 如何测试与主系统的集成？

A: 编写集成测试:
```python
def test_plugin_integration():
    # 加载插件
    plugin_manager.load_plugin("my_plugin")
    
    # 触发事件
    result = plugin_manager.trigger_event("on_content_generated", content)
    
    # 验证结果
    assert result is not None
```

## 11. 资源链接

- [官方文档](https://docs.autograph.ai)
- [API 参考](https://api.autograph.ai/docs)
- [示例插件](https://github.com/autograph-ai/example-plugins)
- [社区论坛](https://community.autograph.ai)
- [问题追踪](https://github.com/autograph-ai/autograph/issues)

## 总结

本指南涵盖了 Autograph.ai 扩展开发的各个方面。遵循这些指南和最佳实践，你可以开发出高质量、可维护的扩展。如有问题，欢迎在社区论坛提问或提交 Issue。
