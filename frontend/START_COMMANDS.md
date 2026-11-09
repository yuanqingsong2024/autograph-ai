# Autograph.ai 前端启动命令指南

## 🚀 快速启动

### 基本启动命令
```bash
# 进入前端目录
cd frontend

# 安装依赖（首次运行）
npm install

# 启动开发服务器
npm run dev
```

## 📋 启动命令详解

### 1. 开发环境启动

#### 标准开发模式
```bash
npm run dev
```
- 启动 Vite 开发服务器
- 默认端口：http://localhost:5173
- 支持热重载（HMR）
- 自动代理后端 API 请求

#### 自定义端口启动
```bash
# 使用指定端口
npm run dev -- --port 5174

# 允许外部访问（局域网）
npm run dev -- --host 0.0.0.0

# 组合使用
npm run dev -- --host 0.0.0.0 --port 5174
```

#### 调试模式启动
```bash
# 启用详细日志
npm run dev -- --debug

# 强制优化依赖
npm run dev -- --force
```

### 2. 生产环境构建

#### 构建生产版本
```bash
npm run build
```
- 输出目录：`dist/`
- 代码压缩和优化
- 资源文件处理
- 生成 source map（可配置）

#### 预览构建结果
```bash
npm run preview
```
- 本地预览生产构建
- 默认端口：http://localhost:4173
- 用于构建后测试

### 3. Electron 桌面应用

#### 开发模式
```bash
# 启动 Electron 开发环境
npm run electron-dev
```
- 同时启动 Web 开发服务器和 Electron
- 支持热重载
- 自动打开桌面应用窗口

#### 仅启动 Electron
```bash
npm run electron
```
- 直接启动 Electron 应用
- 需要先构建 Web 版本

#### 打包桌面应用
```bash
# 构建并打包
npm run electron-build

# 仅打包（不发布）
npm run dist
```

### 4. 代码质量检查

#### ESLint 检查
```bash
npm run lint
```
- 检查代码规范
- 自动修复可修复的问题
- 支持 Vue、JavaScript、TypeScript

#### 代码格式化
```bash
npm run format
```
- 使用 Prettier 格式化代码
- 统一代码风格
- 格式化 `src/` 目录下所有文件

## 🔧 启动前检查清单

### 1. 环境检查
```bash
# 检查 Node.js 版本
node --version

# 检查 npm 版本
npm --version

# 检查项目依赖
npm list --depth=0
```

### 2. 依赖安装检查
```bash
# 检查是否有未安装的依赖
npm audit

# 更新依赖（谨慎使用）
npm update

# 安装缺失的依赖
npm install
```

### 3. 后端服务检查
```bash
# 检查后端服务是否运行
curl http://localhost:8000

# 或在浏览器中访问
# http://localhost:8000
```

### 4. 端口检查
```bash
# 检查端口占用
netstat -ano | findstr :5173  # Windows
lsof -i :5173                 # Linux/macOS

# 杀死占用进程（如需要）
taskkill /PID <PID> /F        # Windows
kill -9 <PID>                 # Linux/macOS
```

## 📝 启动脚本

### Windows 批处理脚本 (start_frontend.bat)
```batch
@echo off
echo 启动 Autograph.ai 前端服务...

cd /d "%~dp0"

REM 检查 Node.js
node --version >nul 2>&1
if errorlevel 1 (
    echo 错误: Node.js 未安装或未添加到 PATH
    echo 请从 https://nodejs.org/ 下载并安装 Node.js
    pause
    exit /b 1
)

REM 检查依赖
if not exist "node_modules" (
    echo 正在安装依赖...
    npm install
    if errorlevel 1 (
        echo 错误: 依赖安装失败
        pause
        exit /b 1
    )
)

REM 检查后端服务
echo 检查后端服务连接...
curl -s http://localhost:8000 >nul 2>&1
if errorlevel 1 (
    echo 警告: 后端服务未运行，请先启动后端服务
    echo 后端服务地址: http://localhost:8000
)

REM 启动前端服务
echo 正在启动前端开发服务器...
npm run dev

pause
```

### Linux/macOS Shell脚本 (start_frontend.sh)
```bash
#!/bin/bash

echo "启动 Autograph.ai 前端服务..."

# 进入脚本所在目录
cd "$(dirname "$0")"

# 检查 Node.js
if ! command -v node &> /dev/null; then
    echo "错误: Node.js 未安装"
    echo "请从 https://nodejs.org/ 下载并安装 Node.js"
    exit 1
fi

echo "Node.js 版本: $(node --version)"
echo "npm 版本: $(npm --version)"

# 检查依赖
if [ ! -d "node_modules" ]; then
    echo "正在安装依赖..."
    npm install
    if [ $? -ne 0 ]; then
        echo "错误: 依赖安装失败"
        exit 1
    fi
fi

# 检查后端服务
echo "检查后端服务连接..."
if ! curl -s http://localhost:8000 > /dev/null; then
    echo "警告: 后端服务未运行，请先启动后端服务"
    echo "后端服务地址: http://localhost:8000"
fi

# 启动前端服务
echo "正在启动前端开发服务器..."
npm run dev
```

### 赋予执行权限（Linux/macOS）
```bash
chmod +x start_frontend.sh
```

## 🐳 Docker（仅依赖服务）

> ⛔ **前端应用本身不在 Docker 中运行。**
> 仓库中**没有任何 Dockerfile**，`docker-compose.yml` 只编排**依赖服务**（`redis` + `minio` + `minio-init`），
> 没有 `frontend` / `backend` 服务，也没有任何 `build:` 段——所以 `docker compose up --build` 不会构建前端镜像，
> 也不会启动前端进程（它只会拉起 Redis / MinIO 三个服务）。想用 Docker 跑前端，本仓库**不提供**该能力。

### 启动依赖服务（可选）

需要 Redis（配额引擎）或 MinIO（对象存储）时，在**仓库根目录**执行：

```bash
# 1) 准备 .env（compose 的 3 个必填变量来源）
cp .env.example .env

# 2) 启动 Redis + MinIO + minio-init
docker compose -f docker-compose.yml up -d

# 3) 查看状态
docker compose -f docker-compose.yml ps
docker compose -f docker-compose.yml config --services   # minio / minio-init / redis

# 4) 查看日志 / 停止
docker compose -f docker-compose.yml logs -f minio
docker compose -f docker-compose.yml down
```

> 端口：`redis` → `8479`（可用 `REDIS_PORT` 覆盖）、`minio` API → `8400`、控制台 → `8401`。
> 详见 [本地依赖服务部署指南](../docs/deployment/docker-deployment.md)。

### 启动前端进程（真实启动方式）

```bash
cd frontend
npm install --legacy-peer-deps
npm run dev
```

| 服务 | 地址 |
|------|------|
| 前端 dev（Vite） | http://localhost:5173 |
| 前端 preview（构建后预览） | http://localhost:4173 |
| 后端 API | http://localhost:8000（需另行启动后端） |

> 完整流程见 [使用说明（docs/使用说明.md）](../docs/使用说明.md)。
> 生产前端部署走 **Vercel**，见 [部署指南（docs/DEPLOYMENT.md）](../docs/DEPLOYMENT.md)。

## 🌐 部署方案

### 1. 静态文件部署

#### Nginx 配置
```nginx
server {
    listen 80;
    server_name your-domain.com;
    root /var/www/autograph-ai/dist;
    index index.html;

    # 处理 Vue Router 的 history 模式
    location / {
        try_files $uri $uri/ /index.html;
    }

    # API 代理
    location /api/ {
        proxy_pass http://localhost:8000/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    # 静态资源缓存
    location ~* \.(js|css|png|jpg|jpeg|gif|ico|svg)$ {
        expires 1y;
        add_header Cache-Control "public, immutable";
    }
}
```

#### Apache 配置
```apache
<VirtualHost *:80>
    ServerName your-domain.com
    DocumentRoot /var/www/autograph-ai/dist

    # 处理 Vue Router 的 history 模式
    <Directory "/var/www/autograph-ai/dist">
        RewriteEngine On
        RewriteBase /
        RewriteRule ^index\.html$ - [L]
        RewriteCond %{REQUEST_FILENAME} !-f
        RewriteCond %{REQUEST_FILENAME} !-d
        RewriteRule . /index.html [L]
    </Directory>

    # API 代理
    ProxyPass /api/ http://localhost:8000/
    ProxyPassReverse /api/ http://localhost:8000/
</VirtualHost>
```

### 2. CDN 部署

#### Vercel 部署
```json
{
  "version": 2,
  "builds": [
    {
      "src": "package.json",
      "use": "@vercel/static-build",
      "config": {
        "distDir": "dist"
      }
    }
  ],
  "routes": [
    {
      "src": "/api/(.*)",
      "dest": "https://your-backend-api.com/$1"
    },
    {
      "src": "/(.*)",
      "dest": "/index.html"
    }
  ]
}
```

#### Netlify 部署
```toml
# netlify.toml
[build]
  command = "npm run build"
  publish = "dist"

[[redirects]]
  from = "/api/*"
  to = "https://your-backend-api.com/:splat"
  status = 200

[[redirects]]
  from = "/*"
  to = "/index.html"
  status = 200
```

### 3. Electron 桌面应用部署

#### 构建配置
```json
{
  "build": {
    "appId": "com.autograph.ai",
    "productName": "Autograph.ai",
    "directories": {
      "output": "dist-electron"
    },
    "files": [
      "dist/**/*",
      "electron/**/*"
    ],
    "win": {
      "target": "nsis",
      "icon": "build/icon.ico"
    },
    "mac": {
      "target": "dmg",
      "icon": "build/icon.icns"
    },
    "linux": {
      "target": "AppImage",
      "icon": "build/icon.png"
    }
  }
}
```

#### 自动更新配置
```javascript
// electron/main.js
const { autoUpdater } = require('electron-updater')

autoUpdater.checkForUpdatesAndNotify()
```

## 🔍 启动状态检查

### 服务健康检查
```bash
# 检查前端服务
curl http://localhost:5173/

# 检查构建结果
curl http://localhost:4173/

# 检查 API 代理
curl http://localhost:5173/api/health
```

### 性能监控
```bash
# 使用 lighthouse 检查性能
npx lighthouse http://localhost:5173 --view

# 使用 webpack-bundle-analyzer 分析包大小
npm install -g webpack-bundle-analyzer
npx vite-bundle-analyzer
```

## ⚠️ 常见启动问题

### 1. 端口被占用
```bash
# 解决方案1: 更换端口
npm run dev -- --port 5174

# 解决方案2: 杀死占用进程
netstat -ano | findstr :5173
taskkill /PID <PID> /F
```

### 2. 依赖版本冲突
```bash
# 清除缓存
npm cache clean --force

# 删除 node_modules 重新安装
rm -rf node_modules package-lock.json
npm install

# 使用 npm ci 进行干净安装
npm ci
```

### 3. 代理连接失败
- 检查后端服务是否启动
- 验证 `vite.config.js` 中的代理配置
- 查看浏览器网络面板的错误信息

### 4. 构建失败
```bash
# 检查 TypeScript 错误
npx vue-tsc --noEmit

# 检查 ESLint 错误
npm run lint

# 清除构建缓存
rm -rf dist .vite
```

### 5. Electron 启动失败
```bash
# 重新安装 Electron
npm uninstall electron
npm install electron --save-dev

# 清除 Electron 缓存
npx electron-builder install-app-deps
```

## 📊 性能优化建议

### 开发环境优化
```javascript
// vite.config.js
export default defineConfig({
  server: {
    hmr: {
      overlay: false  // 禁用错误覆盖层
    }
  },
  optimizeDeps: {
    include: ['vue', 'vue-router', 'pinia', 'element-plus']
  }
})
```

### 生产环境优化
```javascript
export default defineConfig({
  build: {
    rollupOptions: {
      output: {
        manualChunks: {
          vendor: ['vue', 'vue-router', 'pinia'],
          elementPlus: ['element-plus'],
          utils: ['axios', 'dayjs', 'js-cookie']
        }
      }
    },
    chunkSizeWarningLimit: 1000
  }
})
```

## 🎯 最佳实践

1. **开发环境**: 使用 `npm run dev` 进行开发
2. **生产构建**: 使用 `npm run build` 构建生产版本
3. **代码质量**: 定期运行 `npm run lint` 检查代码
4. **依赖管理**: 使用 `package-lock.json` 锁定依赖版本
5. **性能监控**: 使用浏览器开发者工具监控性能
6. **安全**: 不在前端代码中存储敏感信息
7. **缓存**: 合理配置静态资源缓存策略