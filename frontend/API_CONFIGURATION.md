# API 配置说明

## 问题：网络连接失败

如果打包后的应用提示"网络连接失败"，通常是因为前端无法连接到后端 API。

## 解决方案

### 1. 确认后端服务已启动

首先确保后端服务正在运行：

```bash
# 进入后端目录
cd backend

# 启动后端服务
python main.py
```

后端默认运行在 `http://localhost:8888`

### 2. 检查后端地址配置

前端的 API 地址配置在 `.env.production` 文件中：

```env
VITE_API_BASE_URL=http://localhost:8888
```

### 3. 修改 API 地址（如果需要）

如果后端运行在不同的地址或端口，需要修改配置：

**方法 1：修改环境变量文件**

编辑 `frontend/.env.production`：

```env
# 如果后端运行在不同端口
VITE_API_BASE_URL=http://localhost:9000

# 如果后端运行在远程服务器
VITE_API_BASE_URL=http://192.168.1.100:8888

# 如果使用域名
VITE_API_BASE_URL=https://api.example.com
```

**方法 2：在打包时指定**

```bash
# 打包时指定 API 地址
VITE_API_BASE_URL=http://localhost:9000 npm run build
```

### 4. 重新打包

修改配置后需要重新打包：

```bash
cd frontend
npm run build
```

### 5. 测试连接

打包完成后，可以测试 API 连接：

1. 启动后端服务
2. 在浏览器中访问：`http://localhost:8888/api/health`
3. 应该看到类似 `{"status": "ok"}` 的响应

## 常见问题

### Q1: 为什么开发环境正常，打包后出错？

A: 开发环境使用 Vite 代理，会自动转发 API 请求。打包后需要直接连接后端地址。

### Q2: 如何查看当前使用的 API 地址？

A: 打开浏览器开发者工具（F12），在 Console 中输入：

```javascript
console.log(import.meta.env.VITE_API_BASE_URL)
```

### Q3: CORS 跨域错误怎么办？

A: 确保后端配置了正确的 CORS 设置。在 `backend/main.py` 中应该有：

```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境应该限制具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

### Q4: 如何在桌面应用中使用远程后端？

A: 修改 `.env.production` 中的 `VITE_API_BASE_URL` 为远程服务器地址，然后重新打包。

## 配置文件说明

### 开发环境 (`.env`)

```env
VITE_API_BASE_URL=http://localhost:8888/api
NODE_ENV=development
```

- 使用 Vite 代理
- 请求路径：`/api/xxx` → `http://localhost:8888/api/xxx`

### 生产环境 (`.env.production`)

```env
VITE_API_BASE_URL=http://localhost:8888
NODE_ENV=production
```

- 直接连接后端
- 请求路径：`http://localhost:8888/api/xxx`

## 调试技巧

### 1. 查看网络请求

打开浏览器开发者工具（F12）→ Network 标签页，查看：
- 请求的完整 URL
- 响应状态码
- 错误信息

### 2. 检查后端日志

查看后端控制台输出，确认：
- 后端是否收到请求
- 是否有错误日志
- CORS 配置是否正确

### 3. 测试 API 连接

使用 curl 或 Postman 测试：

```bash
# 测试健康检查接口
curl http://localhost:8888/api/health

# 测试登录接口
curl -X POST http://localhost:8888/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"password"}'
```

## 快速修复步骤

1. **确认后端运行**
   ```bash
   cd backend
   python main.py
   ```

2. **检查配置**
   ```bash
   cat frontend/.env.production
   ```

3. **重新打包**
   ```bash
   cd frontend
   npm run build
   ```

4. **重新安装应用**

5. **测试登录**

## 联系支持

如果问题仍然存在：
1. 检查防火墙设置
2. 确认端口没有被占用
3. 查看完整的错误日志
4. 联系技术支持

## 日期
2024-11-03
