# AI模型配置API文档

## 概述

本文档描述了AI模型配置管理的RESTful API接口。所有接口都遵循统一的请求/响应格式，支持完整的CRUD操作。

## 基础信息

**Base URL**: `http://localhost:8000/api`

**认证方式**: Bearer Token（如果启用了认证）

**Content-Type**: `application/json`

## 通用响应格式

### 成功响应

```json
{
  "success": true,
  "message": "操作成功",
  "data": {
    // 响应数据
  }
}
```

### 错误响应

```json
{
  "success": false,
  "message": "错误描述",
  "error_code": "ERROR_CODE",
  "details": {
    "field": "具体错误信息"
  }
}
```

## API端点

### 1. 创建AI模型配置

创建新的AI模型配置。

**端点**: `POST /api/ai/models`

**请求头**:
```
Content-Type: application/json
```

**请求体**:
```json
{
  "model_name": "qwen-turbo",
  "display_name": "通义千问 Turbo",
  "provider": "qwen",
  "api_key": "sk-xxxxxxxxxxxxxxxx",
  "secret_key": null,
  "base_url": null,
  "model_type": "qwen-turbo",
  "max_tokens": 2000,
  "temperature": 0.7,
  "cost_per_1k_tokens": 0.002,
  "is_default": false,
  "is_enabled": true
}
```

**请求参数说明**:

| 参数 | 类型 | 必需 | 说明 |
|------|------|------|------|
| model_name | string | 是 | 模型唯一标识符，1-100字符 |
| display_name | string | 是 | 显示名称，1-200字符 |
| provider | string | 是 | 提供商：qwen/wenxin/zhipu/openai/custom |
| api_key | string | 是 | API密钥，将被加密存储 |
| secret_key | string | 否 | Secret密钥（文心一言需要） |
| base_url | string | 否 | 自定义API端点URL |
| model_type | string | 是 | 模型类型标识 |
| max_tokens | integer | 否 | 最大令牌数，默认2000，范围1-8000 |
| temperature | float | 否 | 温度参数，默认0.7，范围0-2 |
| cost_per_1k_tokens | float | 否 | 每1K令牌成本，默认0.0 |
| is_default | boolean | 否 | 是否设为默认，默认false |
| is_enabled | boolean | 否 | 是否启用，默认true |

**成功响应** (201 Created):
```json
{
  "success": true,
  "message": "AI模型配置创建成功",
  "data": {
    "id": 1,
    "model_name": "qwen-turbo",
    "display_name": "通义千问 Turbo",
    "provider": "qwen",
    "model_type": "qwen-turbo",
    "max_tokens": 2000,
    "temperature": 0.7,
    "cost_per_1k_tokens": 0.002,
    "is_default": false,
    "is_enabled": true,
    "is_available": true,
    "total_requests": 0,
    "total_tokens": 0,
    "total_cost": 0.0,
    "last_used_at": null,
    "created_at": "2024-12-15T10:30:00Z",
    "updated_at": "2024-12-15T10:30:00Z"
  }
}
```

**错误响应**:

- `400 Bad Request`: 参数验证失败
  ```json
  {
    "success": false,
    "message": "模型名称已存在",
    "error_code": "MODEL_NAME_EXISTS"
  }
  ```

- `401 Unauthorized`: API密钥无效
  ```json
  {
    "success": false,
    "message": "API密钥验证失败",
    "error_code": "INVALID_API_KEY"
  }
  ```

**示例**:

```bash
curl -X POST http://localhost:8000/api/ai/models \
  -H "Content-Type: application/json" \
  -d '{
    "model_name": "qwen-turbo",
    "display_name": "通义千问 Turbo",
    "provider": "qwen",
    "api_key": "sk-xxxxxxxxxxxxxxxx",
    "model_type": "qwen-turbo",
    "is_default": true
  }'
```

---

### 2. 获取所有AI模型配置

获取所有已配置的AI模型列表。

**端点**: `GET /api/ai/models`

**请求参数**: 无

**成功响应** (200 OK):
```json
{
  "success": true,
  "data": {
    "models": [
      {
        "id": 1,
        "model_name": "qwen-turbo",
        "display_name": "通义千问 Turbo",
        "provider": "qwen",
        "model_type": "qwen-turbo",
        "max_tokens": 2000,
        "temperature": 0.7,
        "cost_per_1k_tokens": 0.002,
        "is_default": true,
        "is_enabled": true,
        "is_available": true,
        "total_requests": 150,
        "total_tokens": 45000,
        "total_cost": 0.09,
        "last_used_at": "2024-12-15T09:45:00Z",
        "created_at": "2024-12-15T08:00:00Z",
        "updated_at": "2024-12-15T09:45:00Z"
      },
      {
        "id": 2,
        "model_name": "wenxin-ernie",
        "display_name": "文心一言",
        "provider": "wenxin",
        "model_type": "ernie-bot-turbo",
        "max_tokens": 2000,
        "temperature": 0.7,
        "cost_per_1k_tokens": 0.0015,
        "is_default": false,
        "is_enabled": true,
        "is_available": true,
        "total_requests": 80,
        "total_tokens": 24000,
        "total_cost": 0.036,
        "last_used_at": "2024-12-15T09:30:00Z",
        "created_at": "2024-12-15T08:15:00Z",
        "updated_at": "2024-12-15T09:30:00Z"
      }
    ],
    "total": 2,
    "default_model": "qwen-turbo"
  }
}
```

**示例**:

```bash
curl -X GET http://localhost:8000/api/ai/models
```

---

### 3. 获取单个AI模型配置

根据模型名称获取特定模型的配置信息。

**端点**: `GET /api/ai/models/{model_name}`

**路径参数**:

| 参数 | 类型 | 说明 |
|------|------|------|
| model_name | string | 模型唯一标识符 |

**成功响应** (200 OK):
```json
{
  "success": true,
  "data": {
    "id": 1,
    "model_name": "qwen-turbo",
    "display_name": "通义千问 Turbo",
    "provider": "qwen",
    "model_type": "qwen-turbo",
    "max_tokens": 2000,
    "temperature": 0.7,
    "cost_per_1k_tokens": 0.002,
    "is_default": true,
    "is_enabled": true,
    "is_available": true,
    "total_requests": 150,
    "total_tokens": 45000,
    "total_cost": 0.09,
    "last_used_at": "2024-12-15T09:45:00Z",
    "created_at": "2024-12-15T08:00:00Z",
    "updated_at": "2024-12-15T09:45:00Z"
  }
}
```

**错误响应**:

- `404 Not Found`: 模型不存在
  ```json
  {
    "success": false,
    "message": "模型不存在",
    "error_code": "MODEL_NOT_FOUND"
  }
  ```

**示例**:

```bash
curl -X GET http://localhost:8000/api/ai/models/qwen-turbo
```

---

### 4. 更新AI模型配置

更新现有AI模型的配置信息。

**端点**: `PUT /api/ai/models/{model_name}`

**路径参数**:

| 参数 | 类型 | 说明 |
|------|------|------|
| model_name | string | 模型唯一标识符 |

**请求体**:
```json
{
  "display_name": "通义千问 Turbo (更新)",
  "api_key": "sk-new-key-xxxxxxxx",
  "max_tokens": 3000,
  "temperature": 0.8,
  "is_enabled": true
}
```

**请求参数说明**:

| 参数 | 类型 | 必需 | 说明 |
|------|------|------|------|
| display_name | string | 否 | 显示名称，1-200字符 |
| api_key | string | 否 | 新的API密钥 |
| secret_key | string | 否 | 新的Secret密钥 |
| base_url | string | 否 | 自定义API端点URL |
| max_tokens | integer | 否 | 最大令牌数，范围1-8000 |
| temperature | float | 否 | 温度参数，范围0-2 |
| cost_per_1k_tokens | float | 否 | 每1K令牌成本 |
| is_default | boolean | 否 | 是否设为默认 |
| is_enabled | boolean | 否 | 是否启用 |

**注意**: 所有参数都是可选的，只需提供要更新的字段。

**成功响应** (200 OK):
```json
{
  "success": true,
  "message": "AI模型配置更新成功",
  "data": {
    "id": 1,
    "model_name": "qwen-turbo",
    "display_name": "通义千问 Turbo (更新)",
    "provider": "qwen",
    "model_type": "qwen-turbo",
    "max_tokens": 3000,
    "temperature": 0.8,
    "cost_per_1k_tokens": 0.002,
    "is_default": true,
    "is_enabled": true,
    "is_available": true,
    "total_requests": 150,
    "total_tokens": 45000,
    "total_cost": 0.09,
    "last_used_at": "2024-12-15T09:45:00Z",
    "created_at": "2024-12-15T08:00:00Z",
    "updated_at": "2024-12-15T10:30:00Z"
  }
}
```

**错误响应**:

- `404 Not Found`: 模型不存在
- `400 Bad Request`: 参数验证失败

**示例**:

```bash
curl -X PUT http://localhost:8000/api/ai/models/qwen-turbo \
  -H "Content-Type: application/json" \
  -d '{
    "display_name": "通义千问 Turbo (更新)",
    "max_tokens": 3000
  }'
```

---

### 5. 删除AI模型配置

删除指定的AI模型配置。

**端点**: `DELETE /api/ai/models/{model_name}`

**路径参数**:

| 参数 | 类型 | 说明 |
|------|------|------|
| model_name | string | 模型唯一标识符 |

**成功响应** (200 OK):
```json
{
  "success": true,
  "message": "AI模型配置删除成功"
}
```

**错误响应**:

- `404 Not Found`: 模型不存在
  ```json
  {
    "success": false,
    "message": "模型不存在",
    "error_code": "MODEL_NOT_FOUND"
  }
  ```

- `400 Bad Request`: 无法删除默认模型
  ```json
  {
    "success": false,
    "message": "无法删除默认模型，请先设置其他模型为默认",
    "error_code": "CANNOT_DELETE_DEFAULT_MODEL"
  }
  ```

**示例**:

```bash
curl -X DELETE http://localhost:8000/api/ai/models/qwen-turbo
```

---

### 6. 设置默认模型

将指定模型设置为默认模型。

**端点**: `POST /api/ai/models/{model_name}/set-default`

**路径参数**:

| 参数 | 类型 | 说明 |
|------|------|------|
| model_name | string | 模型唯一标识符 |

**成功响应** (200 OK):
```json
{
  "success": true,
  "message": "默认模型设置成功",
  "data": {
    "default_model": "qwen-turbo"
  }
}
```

**错误响应**:

- `404 Not Found`: 模型不存在
- `400 Bad Request`: 模型未启用或不可用
  ```json
  {
    "success": false,
    "message": "无法设置未启用的模型为默认",
    "error_code": "MODEL_NOT_ENABLED"
  }
  ```

**示例**:

```bash
curl -X POST http://localhost:8000/api/ai/models/qwen-turbo/set-default
```

---

### 7. 测试模型连接

测试指定模型的API连接是否正常。

**端点**: `POST /api/ai/models/{model_name}/test`

**路径参数**:

| 参数 | 类型 | 说明 |
|------|------|------|
| model_name | string | 模型唯一标识符 |

**成功响应** (200 OK):
```json
{
  "success": true,
  "data": {
    "model_name": "qwen-turbo",
    "is_available": true,
    "message": "连接成功",
    "response_time": 1.234,
    "test_response": "测试响应内容"
  }
}
```

**失败响应** (200 OK，但连接失败):
```json
{
  "success": true,
  "data": {
    "model_name": "qwen-turbo",
    "is_available": false,
    "message": "连接失败",
    "error": "API密钥无效",
    "response_time": 0.5
  }
}
```

**错误响应**:

- `404 Not Found`: 模型不存在

**示例**:

```bash
curl -X POST http://localhost:8000/api/ai/models/qwen-turbo/test
```

---

## 错误代码

| 错误代码 | HTTP状态码 | 说明 |
|---------|-----------|------|
| MODEL_NAME_EXISTS | 400 | 模型名称已存在 |
| MODEL_NOT_FOUND | 404 | 模型不存在 |
| CANNOT_DELETE_DEFAULT_MODEL | 400 | 无法删除默认模型 |
| INVALID_API_KEY | 401 | API密钥无效 |
| MODEL_NOT_ENABLED | 400 | 模型未启用 |
| VALIDATION_ERROR | 400 | 参数验证失败 |
| DATABASE_ERROR | 500 | 数据库操作失败 |
| ENCRYPTION_ERROR | 500 | 加密/解密失败 |
| CONNECTION_TEST_FAILED | 200 | 连接测试失败（非错误响应） |

## 数据模型

### AIModelConfig

完整的AI模型配置对象结构：

```typescript
interface AIModelConfig {
  id: number;                      // 数据库ID
  model_name: string;              // 模型唯一标识符
  display_name: string;            // 显示名称
  provider: string;                // 提供商：qwen/wenxin/zhipu/openai/custom
  model_type: string;              // 模型类型
  max_tokens: number;              // 最大令牌数
  temperature: number;             // 温度参数
  cost_per_1k_tokens: number;      // 每1K令牌成本
  is_default: boolean;             // 是否为默认模型
  is_enabled: boolean;             // 是否启用
  is_available: boolean;           // 是否可用
  total_requests: number;          // 总请求数
  total_tokens: number;            // 总令牌数
  total_cost: number;              // 总成本
  last_used_at: string | null;    // 最后使用时间（ISO 8601格式）
  created_at: string;              // 创建时间（ISO 8601格式）
  updated_at: string;              // 更新时间（ISO 8601格式）
}
```

## 使用示例

### JavaScript/TypeScript

```javascript
// 创建模型
async function createModel() {
  const response = await fetch('http://localhost:8000/api/ai/models', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      model_name: 'qwen-turbo',
      display_name: '通义千问 Turbo',
      provider: 'qwen',
      api_key: 'sk-xxxxxxxxxxxxxxxx',
      model_type: 'qwen-turbo',
      is_default: true
    })
  });
  
  const data = await response.json();
  console.log(data);
}

// 获取所有模型
async function getAllModels() {
  const response = await fetch('http://localhost:8000/api/ai/models');
  const data = await response.json();
  return data.data.models;
}

// 删除模型
async function deleteModel(modelName) {
  const response = await fetch(`http://localhost:8000/api/ai/models/${modelName}`, {
    method: 'DELETE'
  });
  
  const data = await response.json();
  if (data.success) {
    console.log('模型删除成功');
  } else {
    console.error('删除失败:', data.message);
  }
}
```

### Python

```python
import requests

BASE_URL = 'http://localhost:8000/api'

# 创建模型
def create_model():
    response = requests.post(
        f'{BASE_URL}/ai/models',
        json={
            'model_name': 'qwen-turbo',
            'display_name': '通义千问 Turbo',
            'provider': 'qwen',
            'api_key': 'sk-xxxxxxxxxxxxxxxx',
            'model_type': 'qwen-turbo',
            'is_default': True
        }
    )
    return response.json()

# 获取所有模型
def get_all_models():
    response = requests.get(f'{BASE_URL}/ai/models')
    return response.json()['data']['models']

# 删除模型
def delete_model(model_name):
    response = requests.delete(f'{BASE_URL}/ai/models/{model_name}')
    data = response.json()
    if data['success']:
        print('模型删除成功')
    else:
        print(f'删除失败: {data["message"]}')
```

## 速率限制

当前版本暂无速率限制。建议在生产环境中实施适当的速率限制策略。

## 版本控制

API版本通过URL路径管理。当前版本为 v1（隐式）。

未来版本将使用 `/api/v2/ai/models` 格式。

## 相关文档

- [用户使用指南](./ai-model-configuration-guide.md)
- [常见问题](./ai-model-faq.md)
- [迁移指南](../backend/migrations/AI_MODEL_MIGRATION_GUIDE.md)

---

**文档版本**: 1.0  
**最后更新**: 2024-12-15  
**API版本**: v1
