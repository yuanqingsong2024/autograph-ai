# Autograph.ai 前端环境安装指南

## 📋 系统要求

- Node.js 16.0+ (推荐 18.0+)
- npm 8.0+ 或 yarn 1.22+
- Git
- Windows/Linux/macOS

## 🚀 快速安装

### 1. 克隆项目
```bash
git clone <repository-url>
cd Autograph.ai/frontend
```

### 2. 安装 Node.js
如果尚未安装 Node.js，请从 [官网](https://nodejs.org/) 下载并安装。

验证安装：
```bash
node --version
npm --version
```

### 3. 安装项目依赖
```bash
# 使用 npm
npm install

# 或使用 yarn
yarn install

# 或使用 pnpm (推荐，更快)
pnpm install
```

### 4. 环境配置

#### 4.1 开发环境配置
前端项目通过 Vite 代理连接后端 API，默认配置：
- 前端开发服务器：http://localhost:5173
- 后端 API 代理：http://localhost:8000

#### 4.2 修改代理配置（如需要）
编辑 `vite.config.js` 文件：
```javascript
server: {
  port: 5173,
  host: true,
  open: false,
  proxy: {
    '/api': {
      target: 'http://localhost:8000',  // 后端服务地址
      changeOrigin: true,
      rewrite: (path) => path.replace(/^\/api/, '')
    }
  }
}
```

## 📦 技术栈和依赖

### 核心框架
- **Vue 3** - 渐进式 JavaScript 框架
- **Vite** - 现代化构建工具
- **Vue Router 4** - 官方路由管理器
- **Pinia** - 状态管理库

### UI 组件库
- **Element Plus** - Vue 3 UI 组件库
- **@element-plus/icons-vue** - Element Plus 图标库

### 工具库
- **Axios** - HTTP 客户端
- **Day.js** - 轻量级日期处理库
- **ECharts** - 数据可视化图表库
- **Vue-ECharts** - ECharts 的 Vue 3 封装
- **@vueuse/core** - Vue 3 组合式 API 工具集
- **js-cookie** - Cookie 操作库
- **nprogress** - 页面加载进度条

### 认证相关
- **jsonwebtoken** - JWT 令牌处理
- **vue3-google-login** - Google 登录组件
- **@octokit/oauth-app** - GitHub OAuth 集成

### Electron 桌面应用
- **Electron** - 跨平台桌面应用框架
- **electron-builder** - Electron 应用打包工具
- **electron-updater** - 自动更新功能
- **electron-window-state** - 窗口状态管理

### 开发工具
- **ESLint** - 代码质量检查
- **Prettier** - 代码格式化
- **Sass** - CSS 预处理器
- **unplugin-auto-import** - 自动导入
- **unplugin-vue-components** - 组件自动导入

## 🔧 开发环境配置

### IDE 推荐配置

#### VS Code 扩展
```json
{
  "recommendations": [
    "Vue.volar",
    "Vue.vscode-typescript-vue-plugin",
    "bradlc.vscode-tailwindcss",
    "esbenp.prettier-vscode",
    "dbaeumer.vscode-eslint"
  ]
}
```

#### VS Code 设置
```json
{
  "editor.formatOnSave": true,
  "editor.defaultFormatter": "esbenp.prettier-vscode",
  "eslint.validate": ["javascript", "javascriptreact", "vue"],
  "vetur.validation.template": false
}
```

### 代码规范配置

#### ESLint 配置
项目已配置 ESLint，支持：
- Vue 3 语法检查
- JavaScript/TypeScript 规范
- Prettier 集成

#### Prettier 配置
```json
{
  "semi": false,
  "singleQuote": true,
  "tabWidth": 2,
  "trailingComma": "none",
  "printWidth": 100
}
```

## 🌐 API 集成配置

### 后端 API 连接
前端通过 Axios 与后端 FastAPI 服务通信：

```javascript
// src/api/request.js
import axios from 'axios'

const request = axios.create({
  baseURL: '/api',  // 通过 Vite 代理转发到后端
  timeout: 10000
})
```

### 环境变量配置
创建 `.env` 文件（可选）：
```env
# 开发环境
VITE_API_BASE_URL=http://localhost:8000
VITE_APP_TITLE=Autograph.ai

# 生产环境
VITE_BUILD_MODE=production
```

## 🔍 故障排除

### 常见问题

#### 1. Node.js 版本不兼容
```bash
# 检查 Node.js 版本
node --version

# 使用 nvm 管理 Node.js 版本
nvm install 18
nvm use 18
```

#### 2. 依赖安装失败
```bash
# 清除缓存
npm cache clean --force

# 删除 node_modules 重新安装
rm -rf node_modules package-lock.json
npm install

# 或使用 yarn
rm -rf node_modules yarn.lock
yarn install
```

#### 3. 端口占用
```bash
# 查看端口占用
netstat -ano | findstr :5173  # Windows
lsof -i :5173                 # Linux/macOS

# 使用不同端口启动
npm run dev -- --port 5174
```

#### 4. 代理连接失败
- 确认后端服务已启动（http://localhost:8000）
- 检查 `vite.config.js` 中的代理配置
- 查看浏览器开发者工具网络面板

#### 5. Electron 相关问题
```bash
# 重新安装 Electron
npm uninstall electron
npm install electron --save-dev

# 清除 Electron 缓存
npx electron-builder install-app-deps
```

## 📱 移动端适配

### 响应式设计
项目使用 Element Plus 的响应式栅格系统：
```vue
<el-row :gutter="20">
  <el-col :xs="24" :sm="12" :md="8" :lg="6" :xl="4">
    <!-- 内容 -->
  </el-col>
</el-row>
```

### 移动端调试
```bash
# 启动开发服务器，允许外部访问
npm run dev -- --host 0.0.0.0

# 通过手机浏览器访问
# http://你的电脑IP:5173
```

## 🎨 主题定制

### Element Plus 主题
```scss
// src/styles/element-variables.scss
@forward 'element-plus/theme-chalk/src/common/var.scss' with (
  $colors: (
    'primary': (
      'base': #409eff,
    ),
  ),
);
```

### 自定义样式
```scss
// src/styles/global.scss
:root {
  --primary-color: #409eff;
  --success-color: #67c23a;
  --warning-color: #e6a23c;
  --danger-color: #f56c6c;
}
```

## 🔐 安全配置

### CSP 配置
```html
<!-- public/index.html -->
<meta http-equiv="Content-Security-Policy" 
      content="default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline';">
```

### 环境变量安全
- 不要在前端代码中存储敏感信息
- 使用 `VITE_` 前缀的环境变量才会暴露给客户端
- API 密钥等敏感信息应存储在后端

## 📊 性能优化

### 构建优化
```javascript
// vite.config.js
export default defineConfig({
  build: {
    rollupOptions: {
      output: {
        manualChunks: {
          vendor: ['vue', 'vue-router', 'pinia'],
          elementPlus: ['element-plus'],
          echarts: ['echarts', 'vue-echarts']
        }
      }
    }
  }
})
```

### 代码分割
```javascript
// 路由懒加载
const Home = () => import('@/views/Home.vue')
const About = () => import('@/views/About.vue')
```

## 🚀 部署准备

### 构建生产版本
```bash
npm run build
```

### 预览构建结果
```bash
npm run preview
```

### 静态文件部署
构建后的文件在 `dist` 目录中，可以部署到：
- Nginx
- Apache
- CDN
- 静态托管服务（Vercel、Netlify 等）

## 📞 技术支持

如遇到问题，请检查：
1. Node.js 版本是否符合要求
2. 所有依赖是否正确安装
3. 后端服务是否正常运行
4. 网络代理配置是否正确
5. 浏览器控制台是否有错误信息