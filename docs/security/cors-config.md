# CORS 配置文档

## 概述

跨源资源共享（CORS）是一种安全机制，用于控制不同源之间的资源访问。Autograph.ai 根据不同环境配置了相应的 CORS 策略，在开发环境提供便利性，在生产环境确保安全性。

## 1. CORS 基础

### 1.1 什么是 CORS

CORS（Cross-Origin Resource Sharing）是一种基于 HTTP 头的机制，允许服务器声明哪些源可以访问其资源。

**同源策略**
- 协议相同（http/https）
- 域名相同
- 端口相同

**跨源请求示例**
- 前端：`http://localhost:5173`
- 后端：`http://localhost:8888`
- 结果：跨源（端口不同）

### 1.2 CORS 工作原理

```mermaid
sequenceDiagram
    participant B as 浏览器
    participant S as 服务器
    
    B->>S: OPTIONS 预检请求
    Note over B,S: 包含 Origin, Method, Headers
    S->>B: 预检响应
    Note over B,S: Access-Control-Allow-*
    B->>S: 实际请求
    S->>B: 响应数据
```

## 2. 开发环境配置

### 2.1 后端 CORS 配置

**当前配置（backend/main.py）**
```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],           # 允许所有源
    allow_credentials=False,        # 不允许携带凭证
    allow_methods=["*"],           # 允许所有方法
    allow_headers=["*"],           # 允许所有头
)
```

**配置说明**
- `allow_origins=["*"]`: 允许任何源访问（仅开发环境）
- `allow_credentials=False`: 不允许携带 Cookie 和认证信息
- `allow_methods=["*"]`: 允许所有 HTTP 方法
- `allow_headers=["*"]`: 允许所有请求头

### 2.2 前端配置

**Vite 开发服务器（frontend/vite.config.js）**
```javascript
export default defineConfig({
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://localhost:8888',
        changeOrigin: true,
        secure: false
      }
    }
  }
})
```

**API 配置（frontend/src/api/index.js）**
```javascript
const service = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api',
  timeout: 30000,
  withCredentials: false  // 开发环境不携带凭证
})
```

## 3. 生产环境配置

### 3.1 推荐的后端配置

**安全的 CORS 配置**
```python
# backend/main.py
import os

# 从环境变量获取允许的源
ALLOWED_ORIGINS = os.getenv(
    "ALLOWED_ORIGINS",
    "https://autograph.ai,https://www.autograph.ai"
).split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,      # 白名单
    allow_credentials=True,             # 允许携带凭证
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=[
        "Content-Type",
        "Authorization",
        "Accept",
        "Origin",
        "User-Agent",
        "DNT",
        "Cache-Control",
        "X-Requested-With"
    ],
    expose_headers=["Content-Length", "X-Request-ID"],
    max_age=3600  # 预检请求缓存时间（秒）
)
```

**环境变量配置**
```bash
# .env.production
ALLOWED_ORIGINS=https://autograph.ai,https://www.autograph.ai
```

### 3.2 Nginx 配置

**反向代理配置**
```nginx
server {
    listen 443 ssl http2;
    server_name autograph.ai;
    
    # SSL配置
    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;
    
    # 前端静态文件
    location / {
        root /var/www/autograph-ai/dist;
        try_files $uri $uri/ /index.html;
        
        # 安全头
        add_header X-Frame-Options "SAMEORIGIN" always;
        add_header X-Content-Type-Options "nosniff" always;
        add_header X-XSS-Protection "1; mode=block" always;
    }
    
    # API代理
    location /api {
        proxy_pass http://localhost:8888;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # CORS头（如果后端未设置）
        add_header Access-Control-Allow-Origin "https://autograph.ai" always;
        add_header Access-Control-Allow-Methods "GET, POST, PUT, DELETE, OPTIONS" always;
        add_header Access-Control-Allow-Headers "Authorization, Content-Type" always;
        add_header Access-Control-Allow-Credentials "true" always;
        
        # 处理预检请求
        if ($request_method = 'OPTIONS') {
            return 204;
        }
    }
}
```

### 3.3 前端生产配置

**API 配置**
```javascript
// frontend/src/api/index.js
const service = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api',
  timeout: 30000,
  withCredentials: true,  // 生产环境携带凭证
  headers: {
    'Content-Type': 'application/json'
  }
})
```

**环境变量**
```bash
# .env.production
VITE_API_BASE_URL=https://autograph.ai/api
```

## 4. 不同场景的配置

### 4.1 同域部署

**场景**：前后端部署在同一域名下
- 前端：`https://autograph.ai`
- 后端：`https://autograph.ai/api`

**配置**
```python
# 不需要特殊CORS配置，因为是同源
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://autograph.ai"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)
```

### 4.2 子域名部署

**场景**：前后端使用不同子域名
- 前端：`https://app.autograph.ai`
- 后端：`https://api.autograph.ai`

**配置**
```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://app.autograph.ai",
        "https://www.autograph.ai"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)
```

### 4.3 多域名部署

**场景**：支持多个前端域名
- 主站：`https://autograph.ai`
- 国际站：`https://autograph.com`
- 移动端：`https://m.autograph.ai`

**配置**
```python
ALLOWED_ORIGINS = [
    "https://autograph.ai",
    "https://www.autograph.ai",
    "https://autograph.com",
    "https://www.autograph.com",
    "https://m.autograph.ai"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)
```

## 5. 安全最佳实践

### 5.1 生产环境配置

✅ **推荐做法**
- 使用白名单限制允许的源
- 明确指定允许的 HTTP 方法
- 限制允许的请求头
- 设置合理的预检缓存时间
- 启用凭证携带（如需要）

❌ **避免做法**
- 不要在生产环境使用 `allow_origins=["*"]`
- 不要允许所有方法和头（除非必要）
- 不要忽略预检请求
- 不要在不需要时启用凭证

### 5.2 开发环境配置

✅ **推荐做法**
- 使用宽松的 CORS 配置便于开发
- 使用代理避免 CORS 问题
- 明确标注开发环境配置
- 提供切换到生产配置的说明

**开发环境标注**
```python
# backend/main.py
"""
测试阶段放开跨域限制，允许所有来源访问。
注意：生产环境请恢复为白名单以确保安全。
"""
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

### 5.3 凭证处理

**需要携带凭证的场景**
- Cookie 认证
- HTTP 认证
- 客户端证书

**配置要求**
```python
# 后端
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://autograph.ai"],  # 不能使用 "*"
    allow_credentials=True,  # 必须为 True
    allow_methods=["*"],
    allow_headers=["*"]
)
```

```javascript
// 前端
const service = axios.create({
  withCredentials: true  // 必须为 true
})
```

## 6. 常见问题

### 6.1 CORS 错误

**错误信息**
```
Access to XMLHttpRequest at 'http://localhost:8888/api/...' 
from origin 'http://localhost:5173' has been blocked by CORS policy
```

**解决方案**
1. 检查后端 CORS 配置
2. 确认源地址在白名单中
3. 检查是否需要携带凭证
4. 验证预检请求是否正确处理

### 6.2 预检请求失败

**问题**：OPTIONS 请求返回 404 或 405

**解决方案**
```python
# 确保 FastAPI 自动处理 OPTIONS 请求
# 或手动添加 OPTIONS 路由
@app.options("/{path:path}")
async def options_handler(path: str):
    return {"message": "OK"}
```

### 6.3 凭证携带失败

**问题**：Cookie 或 Authorization 头未发送

**解决方案**
```javascript
// 前端配置
axios.defaults.withCredentials = true

// 或在请求中指定
axios.get('/api/data', {
  withCredentials: true
})
```

```python
# 后端配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://autograph.ai"],  # 不能是 "*"
    allow_credentials=True
)
```

## 7. 测试 CORS 配置

### 7.1 浏览器测试

**开发者工具**
1. 打开浏览器开发者工具
2. 切换到 Network 标签
3. 查看请求头和响应头
4. 检查 CORS 相关头

**关键响应头**
```
Access-Control-Allow-Origin: https://autograph.ai
Access-Control-Allow-Methods: GET, POST, PUT, DELETE
Access-Control-Allow-Headers: Content-Type, Authorization
Access-Control-Allow-Credentials: true
```

### 7.2 命令行测试

**使用 curl 测试预检请求**
```bash
curl -X OPTIONS http://localhost:8888/api/health \
  -H "Origin: http://localhost:5173" \
  -H "Access-Control-Request-Method: POST" \
  -H "Access-Control-Request-Headers: Content-Type" \
  -v
```

**使用 curl 测试实际请求**
```bash
curl -X GET http://localhost:8888/api/health \
  -H "Origin: http://localhost:5173" \
  -v
```

## 8. 迁移到生产环境

### 8.1 配置检查清单

- [ ] 将 `allow_origins` 从 `["*"]` 改为具体域名
- [ ] 根据需要设置 `allow_credentials`
- [ ] 限制 `allow_methods` 到实际使用的方法
- [ ] 限制 `allow_headers` 到必要的头
- [ ] 配置环境变量
- [ ] 更新前端 API 地址
- [ ] 测试所有 API 端点
- [ ] 验证认证流程

### 8.2 渐进式迁移

**步骤 1：添加白名单**
```python
ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "*").split(",")
```

**步骤 2：测试环境验证**
```python
if os.getenv("ENVIRONMENT") == "production":
    allow_origins = ALLOWED_ORIGINS
else:
    allow_origins = ["*"]
```

**步骤 3：生产环境部署**
```bash
ENVIRONMENT=production
ALLOWED_ORIGINS=https://autograph.ai,https://www.autograph.ai
```

## 9. 总结

Autograph.ai 的 CORS 配置策略：

**开发环境**
- 宽松的 CORS 配置
- 允许所有源访问
- 便于本地开发和测试

**生产环境**
- 严格的白名单控制
- 明确的方法和头限制
- 安全的凭证处理
- 完整的错误处理

**最佳实践**
- 环境隔离配置
- 使用环境变量
- 完整的测试覆盖
- 清晰的文档说明

通过正确配置 CORS，系统既能保证开发效率，又能确保生产环境的安全性。
