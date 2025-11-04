# Autograph.ai 系统架构文档

## 文档概述

本文档详细描述了 Autograph.ai 系统的整体架构设计，包括前后端架构、系统分层、核心组件、数据流转和架构决策记录。

**版本**: 1.0  
**最后更新**: 2024-11  
**维护者**: Autograph.ai 开发团队

## 目录

1. [系统整体架构](#1-系统整体架构)
2. [前端架构设计](#2-前端架构设计)
3. [后端架构设计](#3-后端架构设计)
4. [数据库架构](#4-数据库架构)
5. [API 设计](#5-api-设计)
6. [安全架构](#6-安全架构)
7. [部署架构](#7-部署架构)
8. [架构决策记录 (ADR)](#8-架构决策记录-adr)

---

## 1. 系统整体架构

### 1.1 架构概览

Autograph.ai 采用**前后端分离**的现代化架构，基于**三层架构**模式设计：

```
┌─────────────────────────────────────────────────────────────┐
│                        用户层 (User Layer)                    │
│                    Web Browser / Desktop App                 │
└─────────────────────────────────────────────────────────────┘
                              ↓ HTTPS
┌─────────────────────────────────────────────────────────────┐
│                    表现层 (Presentation Layer)                │
│                                                               │
│  ┌─────────────────────────────────────────────────────┐   │
│  │           前端应用 (Vue.js 3 + Vite)                 │   │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐          │   │
│  │  │  视图层   │  │  组件库   │  │  状态管理 │          │   │
│  │  │  Views   │  │Components│  │  Pinia   │          │   │
│  │  └──────────┘  └──────────┘  └──────────┘          │   │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐          │   │
│  │  │  路由     │  │  工具库   │  │  API客户端│          │   │
│  │  │  Router  │  │  Utils   │  │  Axios   │          │   │
│  │  └──────────┘  └──────────┘  └──────────┘          │   │
│  └─────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
                              ↓ REST API
┌─────────────────────────────────────────────────────────────┐
│                    业务层 (Business Layer)                    │
│                                                               │
│  ┌─────────────────────────────────────────────────────┐   │
│  │          后端应用 (FastAPI + Python)                 │   │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐          │   │
│  │  │  路由层   │  │  服务层   │  │  中间件   │          │   │
│  │  │  Routers │  │ Services │  │Middleware│          │   │
│  │  └──────────┘  └──────────┘  └──────────┘          │   │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐          │   │
│  │  │  模型层   │  │  工具层   │  │  配置层   │          │   │
│  │  │  Models  │  │  Utils   │  │  Config  │          │   │
│  │  └──────────┘  └──────────┘  └──────────┘          │   │
│  └─────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
                              ↓ SQL
┌─────────────────────────────────────────────────────────────┐
│                    数据层 (Data Layer)                        │
│                                                               │
│  ┌──────────────┐              ┌──────────────┐            │
│  │   SQLite     │      或      │  PostgreSQL  │            │
│  │   Database   │              │   Database   │            │
│  └──────────────┘              └──────────────┘            │
└─────────────────────────────────────────────────────────────┘
```


### 1.2 核心特性

- **前后端分离**: 前端和后端完全解耦，独立开发、测试和部署
- **RESTful API**: 标准化的 API 接口设计，易于集成和扩展
- **响应式设计**: 支持桌面、平板和移动设备
- **模块化架构**: 高内聚低耦合的模块设计
- **可扩展性**: 支持水平扩展和功能插件化
- **安全性**: JWT 认证、HTTPS 加密、输入验证

### 1.3 技术栈总览

| 层级 | 技术选型 | 说明 |
|------|---------|------|
| 前端框架 | Vue.js 3 | 渐进式 JavaScript 框架 |
| 构建工具 | Vite | 快速的前端构建工具 |
| UI 组件库 | Element Plus | 企业级 UI 组件库 |
| 状态管理 | Pinia | Vue 3 官方推荐状态管理 |
| 路由管理 | Vue Router 4 | Vue 官方路由管理器 |
| HTTP 客户端 | Axios | Promise 基础的 HTTP 库 |
| 后端框架 | FastAPI | 现代高性能 Python Web 框架 |
| 数据库 | SQLite / PostgreSQL | 轻量级 / 企业级数据库 |
| 认证方式 | JWT | JSON Web Token |
| API 文档 | OpenAPI (Swagger) | 自动生成 API 文档 |

### 1.4 系统边界

**系统内部**:
- 用户认证与授权
- 内容生成与管理
- 多平台发布
- 数据采集与分析
- 配置管理

**外部依赖**:
- AI 模型服务 (OpenAI, Claude 等)
- 社交媒体平台 API (微博、小红书等)
- OAuth 认证服务
- 文件存储服务

---

## 2. 前端架构设计

### 2.1 目录结构

```
frontend/
├── public/                    # 静态资源
│   ├── favicon.ico
│   └── app-logo.png
├── src/
│   ├── assets/               # 资源文件
│   │   ├── images/          # 图片资源
│   │   ├── icons/           # 图标资源
│   │   └── fonts/           # 字体资源
│   ├── components/          # 公共组件
│   │   ├── ThemeSwitch.vue  # 主题切换
│   │   ├── ErrorBoundary.vue # 错误边界
│   │   └── MonitoringDashboard.vue # 监控面板
│   ├── views/               # 页面视图
│   │   ├── Login.vue        # 登录页
│   │   ├── Dashboard.vue    # 仪表盘
│   │   ├── AIGeneration.vue # AI 生成
│   │   ├── Publishing.vue   # 内容发布
│   │   ├── DataCollection.vue # 数据采集
│   │   └── Settings.vue     # 系统设置
│   ├── layout/              # 布局组件
│   │   ├── components/
│   │   │   ├── Navbar.vue   # 导航栏
│   │   │   ├── Sidebar.vue  # 侧边栏
│   │   │   └── OAuthLogin.vue # OAuth 登录
│   │   └── index.vue        # 主布局
│   ├── router/              # 路由配置
│   │   └── index.js
│   ├── stores/              # 状态管理
│   │   ├── user.js          # 用户状态
│   │   ├── theme.js         # 主题状态
│   │   └── content.js       # 内容状态
│   ├── api/                 # API 接口
│   │   ├── auth.js          # 认证接口
│   │   ├── content.js       # 内容接口
│   │   └── config.js        # 配置接口
│   ├── utils/               # 工具函数
│   │   ├── request.js       # HTTP 请求封装
│   │   ├── storage.js       # 本地存储
│   │   ├── theme-system.js  # 主题系统
│   │   ├── performance-monitor.js # 性能监控
│   │   └── error-tracker.js # 错误追踪
│   ├── config/              # 配置文件
│   │   ├── theme.js         # 主题配置
│   │   ├── animation.js     # 动画配置
│   │   └── design-tokens.js # 设计令牌
│   ├── styles/              # 样式文件
│   │   ├── design-system.css # 设计系统
│   │   ├── global-theme.css  # 全局主题
│   │   └── dark-theme-global.css # 暗色主题
│   ├── design-system/       # 设计系统
│   │   ├── README.md
│   │   └── index.js
│   ├── App.vue              # 根组件
│   └── main.js              # 入口文件
├── vite.config.js           # Vite 配置
├── package.json             # 依赖配置
└── .env                     # 环境变量
```


### 2.2 设计模式

#### 2.2.1 组件化设计

**原子设计原则**:
- **原子 (Atoms)**: 基础 UI 元素 (按钮、输入框、图标)
- **分子 (Molecules)**: 简单组件组合 (搜索框、表单项)
- **有机体 (Organisms)**: 复杂组件 (导航栏、卡片列表)
- **模板 (Templates)**: 页面布局结构
- **页面 (Pages)**: 具体页面实现

**组件分类**:
```javascript
// 1. 基础组件 (Base Components)
components/base/
  ├── Button.vue
  ├── Input.vue
  └── Icon.vue

// 2. 业务组件 (Business Components)
components/business/
  ├── ContentCard.vue
  ├── PublishForm.vue
  └── PlatformSelector.vue

// 3. 布局组件 (Layout Components)
layout/
  ├── MainLayout.vue
  ├── Navbar.vue
  └── Sidebar.vue
```

#### 2.2.2 状态管理模式

使用 **Pinia** 进行集中式状态管理:

```javascript
// stores/user.js
import { defineStore } from 'pinia'

export const useUserStore = defineStore('user', {
  state: () => ({
    userInfo: null,
    token: null,
    isAuthenticated: false
  }),
  
  getters: {
    username: (state) => state.userInfo?.username,
    isAdmin: (state) => state.userInfo?.role === 'admin'
  },
  
  actions: {
    async login(credentials) {
      const response = await authAPI.login(credentials)
      this.token = response.access_token
      this.userInfo = response.user
      this.isAuthenticated = true
    },
    
    logout() {
      this.token = null
      this.userInfo = null
      this.isAuthenticated = false
    }
  }
})
```

#### 2.2.3 路由设计模式

**路由守卫**:
```javascript
// router/index.js
router.beforeEach((to, from, next) => {
  const userStore = useUserStore()
  
  // 需要认证的路由
  if (to.meta.requiresAuth && !userStore.isAuthenticated) {
    next('/login')
  } else {
    next()
  }
})
```

**懒加载**:
```javascript
const routes = [
  {
    path: '/dashboard',
    component: () => import('@/views/Dashboard.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/ai-generation',
    component: () => import('@/views/AIGeneration.vue'),
    meta: { requiresAuth: true }
  }
]
```

### 2.3 核心组件说明

#### 2.3.1 主题系统 (Theme System)

**功能**: 支持亮色/暗色主题切换，主题持久化

**实现**:
```javascript
// utils/theme-system.js
class ThemeSystem {
  constructor() {
    this.currentTheme = this.loadTheme()
    this.applyTheme(this.currentTheme)
  }
  
  toggleTheme() {
    this.currentTheme = this.currentTheme === 'light' ? 'dark' : 'light'
    this.applyTheme(this.currentTheme)
    this.saveTheme(this.currentTheme)
  }
  
  applyTheme(theme) {
    document.documentElement.setAttribute('data-theme', theme)
  }
}
```

#### 2.3.2 性能监控 (Performance Monitor)

**功能**: 监控页面性能、API 响应时间、组件渲染时间

**实现**:
```javascript
// utils/performance-monitor.js
class PerformanceMonitor {
  measurePageLoad() {
    const perfData = performance.timing
    return {
      dns: perfData.domainLookupEnd - perfData.domainLookupStart,
      tcp: perfData.connectEnd - perfData.connectStart,
      total: perfData.loadEventEnd - perfData.navigationStart
    }
  }
  
  measureApiCall(url, duration) {
    console.log(`API ${url} took ${duration}ms`)
  }
}
```

#### 2.3.3 错误边界 (Error Boundary)

**功能**: 捕获组件错误，防止整个应用崩溃

**实现**:
```vue
<!-- components/ErrorBoundary.vue -->
<template>
  <div v-if="error" class="error-boundary">
    <h2>出错了</h2>
    <p>{{ error.message }}</p>
    <button @click="reset">重试</button>
  </div>
  <slot v-else />
</template>

<script setup>
import { ref, onErrorCaptured } from 'vue'

const error = ref(null)

onErrorCaptured((err) => {
  error.value = err
  return false
})

const reset = () => {
  error.value = null
}
</script>
```

### 2.4 数据流转

```
用户操作 → 组件事件 → Action 调用 → API 请求 → 后端处理
                                              ↓
用户界面 ← 组件更新 ← State 变更 ← API 响应 ← 数据返回
```

**示例流程**:
1. 用户点击"生成内容"按钮
2. 组件触发 `handleGenerate` 事件
3. 调用 Store 的 `generateContent` action
4. Action 通过 Axios 发送 POST 请求到 `/api/ai-generation/generate`
5. 后端处理请求并返回生成的内容
6. Action 更新 Store 中的 state
7. 组件响应 state 变化，更新 UI 显示

---


## 3. 后端架构设计

### 3.1 目录结构

```
backend/
├── routers/                  # 路由层
│   ├── auth.py              # 认证路由
│   ├── ai_generation.py     # AI 生成路由
│   ├── publishing.py        # 发布路由
│   ├── data_collection.py   # 数据采集路由
│   └── config.py            # 配置路由
├── services/                # 服务层
│   ├── auth_service.py      # 认证服务
│   ├── ai_service.py        # AI 服务
│   ├── publishing_service.py # 发布服务
│   └── data_service.py      # 数据服务
├── models/                  # 数据模型
│   ├── user.py              # 用户模型
│   ├── content.py           # 内容模型
│   ├── publish_record.py    # 发布记录模型
│   └── platform_config.py   # 平台配置模型
├── database/                # 数据库管理
│   ├── db_manager.py        # 数据库管理器
│   ├── sqlite_manager.py    # SQLite 管理器
│   └── postgresql_manager.py # PostgreSQL 管理器
├── middleware/              # 中间件
│   ├── auth_middleware.py   # 认证中间件
│   ├── cors_middleware.py   # CORS 中间件
│   └── logging_middleware.py # 日志中间件
├── utils/                   # 工具函数
│   ├── jwt_utils.py         # JWT 工具
│   ├── password_utils.py    # 密码工具
│   └── response_utils.py    # 响应工具
├── config/                  # 配置文件
│   ├── settings.py          # 应用配置
│   └── database.py          # 数据库配置
├── main.py                  # 应用入口
└── requirements.txt         # 依赖配置
```

### 3.2 分层设计

#### 3.2.1 路由层 (Router Layer)

**职责**: 
- 接收 HTTP 请求
- 参数验证
- 调用服务层
- 返回响应

**示例**:
```python
# routers/ai_generation.py
from fastapi import APIRouter, Depends, HTTPException
from services.ai_service import AIService
from middleware.auth_middleware import get_current_user

router = APIRouter(prefix="/api/ai-generation", tags=["AI Generation"])

@router.post("/generate")
async def generate_content(
    request: GenerateRequest,
    current_user: dict = Depends(get_current_user),
    ai_service: AIService = Depends()
):
    """生成 AI 内容"""
    try:
        result = await ai_service.generate_content(
            user_id=current_user["id"],
            title=request.title,
            content_type=request.content_type,
            params=request.params
        )
        return {"success": True, "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
```

#### 3.2.2 服务层 (Service Layer)

**职责**:
- 业务逻辑处理
- 数据验证
- 调用数据库
- 调用外部 API

**示例**:
```python
# services/ai_service.py
class AIService:
    def __init__(self, db_manager):
        self.db = db_manager
        self.ai_client = OpenAIClient()
    
    async def generate_content(self, user_id, title, content_type, params):
        """生成内容的核心业务逻辑"""
        # 1. 验证用户权限
        user = self.db.get_user(user_id)
        if not user:
            raise ValueError("用户不存在")
        
        # 2. 构建提示词
        prompt = self._build_prompt(title, content_type, params)
        
        # 3. 调用 AI 模型
        generated_text = await self.ai_client.generate(prompt)
        
        # 4. 保存到数据库
        content = self.db.create_content({
            "user_id": user_id,
            "title": title,
            "content": generated_text,
            "type": content_type,
            "status": "draft"
        })
        
        return content
    
    def _build_prompt(self, title, content_type, params):
        """构建 AI 提示词"""
        # 提示词构建逻辑
        pass
```

#### 3.2.3 数据访问层 (Data Access Layer)

**职责**:
- 数据库操作
- SQL 查询
- 事务管理

**示例**:
```python
# database/db_manager.py
class DatabaseManager:
    def __init__(self, db_type, db_url):
        self.db_type = db_type
        self.connection = self._create_connection(db_url)
    
    def create_content(self, data):
        """创建内容记录"""
        query = """
            INSERT INTO contents (user_id, title, content, type, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """
        cursor = self.connection.execute(query, (
            data["user_id"],
            data["title"],
            data["content"],
            data["type"],
            data["status"],
            datetime.now()
        ))
        self.connection.commit()
        return {"id": cursor.lastrowid, **data}
    
    def get_content(self, content_id):
        """获取内容记录"""
        query = "SELECT * FROM contents WHERE id = ?"
        result = self.connection.execute(query, (content_id,)).fetchone()
        return dict(result) if result else None
```

### 3.3 模块职责

| 模块 | 职责 | 依赖 |
|------|------|------|
| **auth** | 用户认证、JWT 生成、密码验证 | jwt_utils, password_utils |
| **ai_generation** | AI 内容生成、提示词管理 | ai_service, OpenAI API |
| **publishing** | 多平台发布、发布记录管理 | publishing_service, 平台 API |
| **data_collection** | 数据采集、数据分析 | data_service |
| **config** | 配置管理、平台配置 | db_manager |

### 3.4 中间件设计

#### 3.4.1 认证中间件

```python
# middleware/auth_middleware.py
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

security = HTTPBearer()

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    """验证 JWT Token 并返回当前用户"""
    token = credentials.credentials
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
        user_id = payload.get("user_id")
        if not user_id:
            raise HTTPException(status_code=401, detail="无效的令牌")
        return {"id": user_id, "username": payload.get("username")}
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="令牌已过期")
    except jwt.JWTError:
        raise HTTPException(status_code=401, detail="无效的令牌")
```

#### 3.4.2 日志中间件

```python
# middleware/logging_middleware.py
import time
import logging

@app.middleware("http")
async def log_requests(request: Request, call_next):
    """记录所有请求"""
    start_time = time.time()
    
    # 记录请求信息
    logger.info(f"Request: {request.method} {request.url}")
    
    response = await call_next(request)
    
    # 记录响应时间
    process_time = time.time() - start_time
    logger.info(f"Response: {response.status_code} - {process_time:.3f}s")
    
    return response
```

#### 3.4.3 CORS 中间件

```python
# middleware/cors_middleware.py
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # 前端地址
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

---


## 4. 数据库架构

### 4.1 数据库选型

系统支持两种数据库：

| 数据库 | 适用场景 | 优势 | 劣势 |
|--------|---------|------|------|
| **SQLite** | 单机部署、小规模应用 | 零配置、轻量级、易部署 | 并发性能有限 |
| **PostgreSQL** | 生产环境、大规模应用 | 高性能、高并发、功能丰富 | 需要独立部署 |

### 4.2 数据模型设计

#### 4.2.1 用户表 (users)

```sql
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) DEFAULT 'user',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

#### 4.2.2 内容表 (contents)

```sql
CREATE TABLE contents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    title VARCHAR(200) NOT NULL,
    content TEXT NOT NULL,
    type VARCHAR(50) NOT NULL,
    status VARCHAR(20) DEFAULT 'draft',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);
```

#### 4.2.3 发布记录表 (publish_records)

```sql
CREATE TABLE publish_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    content_id INTEGER NOT NULL,
    platform VARCHAR(50) NOT NULL,
    platform_post_id VARCHAR(100),
    status VARCHAR(20) DEFAULT 'pending',
    published_at TIMESTAMP,
    error_message TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (content_id) REFERENCES contents(id)
);
```

#### 4.2.4 平台配置表 (platform_configs)

```sql
CREATE TABLE platform_configs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    platform VARCHAR(50) NOT NULL,
    config_data TEXT NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id),
    UNIQUE(user_id, platform)
);
```

### 4.3 实体关系图 (ERD)

```
┌─────────────┐
│    users    │
├─────────────┤
│ id (PK)     │
│ username    │
│ email       │
│ password    │
│ role        │
└─────────────┘
       │
       │ 1:N
       ↓
┌─────────────┐         ┌──────────────────┐
│  contents   │ 1:N     │ publish_records  │
├─────────────┤────────→├──────────────────┤
│ id (PK)     │         │ id (PK)          │
│ user_id(FK) │         │ content_id (FK)  │
│ title       │         │ platform         │
│ content     │         │ status           │
│ type        │         │ published_at     │
│ status      │         └──────────────────┘
└─────────────┘
       │
       │ 1:N
       ↓
┌──────────────────┐
│ platform_configs │
├──────────────────┤
│ id (PK)          │
│ user_id (FK)     │
│ platform         │
│ config_data      │
│ is_active        │
└──────────────────┘
```

### 4.4 索引设计

```sql
-- 用户表索引
CREATE INDEX idx_users_username ON users(username);
CREATE INDEX idx_users_email ON users(email);

-- 内容表索引
CREATE INDEX idx_contents_user_id ON contents(user_id);
CREATE INDEX idx_contents_status ON contents(status);
CREATE INDEX idx_contents_created_at ON contents(created_at);

-- 发布记录表索引
CREATE INDEX idx_publish_records_content_id ON publish_records(content_id);
CREATE INDEX idx_publish_records_platform ON publish_records(platform);
CREATE INDEX idx_publish_records_status ON publish_records(status);

-- 平台配置表索引
CREATE INDEX idx_platform_configs_user_id ON platform_configs(user_id);
CREATE UNIQUE INDEX idx_platform_configs_user_platform 
    ON platform_configs(user_id, platform);
```

---

## 5. API 设计

### 5.1 API 规范

**基础 URL**: `http://localhost:8888/api`

**请求格式**: JSON  
**响应格式**: JSON  
**认证方式**: JWT Bearer Token

**统一响应格式**:
```json
{
  "success": true,
  "data": {},
  "message": "操作成功",
  "timestamp": "2024-11-04T10:30:00Z"
}
```

**错误响应格式**:
```json
{
  "success": false,
  "error": {
    "code": "ERROR_CODE",
    "message": "错误描述",
    "details": {}
  },
  "timestamp": "2024-11-04T10:30:00Z"
}
```

### 5.2 API 端点

#### 5.2.1 认证模块

| 方法 | 端点 | 描述 | 认证 |
|------|------|------|------|
| POST | `/api/auth/register` | 用户注册 | ❌ |
| POST | `/api/auth/login` | 用户登录 | ❌ |
| POST | `/api/auth/logout` | 用户登出 | ✅ |
| GET | `/api/auth/me` | 获取当前用户信息 | ✅ |
| PUT | `/api/auth/password` | 修改密码 | ✅ |

**示例 - 用户登录**:
```http
POST /api/auth/login
Content-Type: application/json

{
  "username": "user@example.com",
  "password": "password123"
}

Response:
{
  "success": true,
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIs...",
    "token_type": "bearer",
    "expires_in": 3600,
    "user": {
      "id": 1,
      "username": "user@example.com",
      "role": "user"
    }
  }
}
```

#### 5.2.2 AI 生成模块

| 方法 | 端点 | 描述 | 认证 |
|------|------|------|------|
| POST | `/api/ai-generation/generate` | 生成内容 | ✅ |
| GET | `/api/ai-generation/contents` | 获取内容列表 | ✅ |
| GET | `/api/ai-generation/contents/{id}` | 获取内容详情 | ✅ |
| PUT | `/api/ai-generation/contents/{id}` | 更新内容 | ✅ |
| DELETE | `/api/ai-generation/contents/{id}` | 删除内容 | ✅ |

**示例 - 生成内容**:
```http
POST /api/ai-generation/generate
Authorization: Bearer eyJhbGciOiJIUzI1NiIs...
Content-Type: application/json

{
  "title": "如何提高工作效率",
  "content_type": "article",
  "params": {
    "tone": "professional",
    "length": "medium"
  }
}

Response:
{
  "success": true,
  "data": {
    "id": 123,
    "title": "如何提高工作效率",
    "content": "提高工作效率的关键在于...",
    "type": "article",
    "status": "draft",
    "created_at": "2024-11-04T10:30:00Z"
  }
}
```

#### 5.2.3 发布模块

| 方法 | 端点 | 描述 | 认证 |
|------|------|------|------|
| POST | `/api/publishing/publish` | 发布内容 | ✅ |
| GET | `/api/publishing/records` | 获取发布记录 | ✅ |
| GET | `/api/publishing/records/{id}` | 获取发布详情 | ✅ |
| DELETE | `/api/publishing/records/{id}` | 删除发布记录 | ✅ |

#### 5.2.4 配置模块

| 方法 | 端点 | 描述 | 认证 |
|------|------|------|------|
| GET | `/api/config/platforms` | 获取平台配置列表 | ✅ |
| POST | `/api/config/platforms` | 创建平台配置 | ✅ |
| PUT | `/api/config/platforms/{id}` | 更新平台配置 | ✅ |
| DELETE | `/api/config/platforms/{id}` | 删除平台配置 | ✅ |

### 5.3 API 版本控制

采用 URL 路径版本控制:
```
/api/v1/auth/login
/api/v2/auth/login
```

当前版本: `v1` (默认)

---


## 6. 安全架构

### 6.1 认证与授权

#### 6.1.1 JWT 认证流程

```
1. 用户登录
   ↓
2. 验证用户名密码
   ↓
3. 生成 JWT Token (包含 user_id, username, role, exp)
   ↓
4. 返回 Token 给客户端
   ↓
5. 客户端存储 Token (localStorage)
   ↓
6. 后续请求携带 Token (Authorization: Bearer <token>)
   ↓
7. 服务器验证 Token
   ↓
8. 提取用户信息，执行业务逻辑
```

**JWT Payload 结构**:
```json
{
  "user_id": 1,
  "username": "user@example.com",
  "role": "user",
  "exp": 1699104000,
  "iat": 1699100400
}
```

#### 6.1.2 密码安全

- 使用 **bcrypt** 进行密码哈希
- 密码强度要求: 最少 8 位，包含字母和数字
- 密码重置需要邮箱验证

```python
# utils/password_utils.py
import bcrypt

def hash_password(password: str) -> str:
    """哈希密码"""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode(), salt).decode()

def verify_password(password: str, hashed: str) -> bool:
    """验证密码"""
    return bcrypt.checkpw(password.encode(), hashed.encode())
```

### 6.2 数据安全

#### 6.2.1 输入验证

使用 **Pydantic** 进行请求数据验证:

```python
from pydantic import BaseModel, EmailStr, validator

class RegisterRequest(BaseModel):
    username: EmailStr
    password: str
    
    @validator('password')
    def validate_password(cls, v):
        if len(v) < 8:
            raise ValueError('密码至少 8 位')
        if not any(c.isdigit() for c in v):
            raise ValueError('密码必须包含数字')
        if not any(c.isalpha() for c in v):
            raise ValueError('密码必须包含字母')
        return v
```

#### 6.2.2 SQL 注入防护

使用参数化查询:

```python
# ❌ 不安全
query = f"SELECT * FROM users WHERE username = '{username}'"

# ✅ 安全
query = "SELECT * FROM users WHERE username = ?"
cursor.execute(query, (username,))
```

#### 6.2.3 XSS 防护

- 前端使用 Vue.js 自动转义
- 后端对用户输入进行 HTML 转义
- 设置 CSP (Content Security Policy) 头

```python
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["Content-Security-Policy"] = "default-src 'self'"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    return response
```

### 6.3 API 安全

#### 6.3.1 HTTPS

生产环境强制使用 HTTPS:

```python
if settings.ENVIRONMENT == "production":
    @app.middleware("http")
    async def force_https(request: Request, call_next):
        if request.url.scheme != "https":
            url = request.url.replace(scheme="https")
            return RedirectResponse(url)
        return await call_next(request)
```

#### 6.3.2 CORS 配置

```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",  # 开发环境
        "https://yourdomain.com"  # 生产环境
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)
```

#### 6.3.3 速率限制

防止 API 滥用:

```python
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

@app.post("/api/auth/login")
@limiter.limit("5/minute")  # 每分钟最多 5 次
async def login(request: Request, data: LoginRequest):
    # 登录逻辑
    pass
```

### 6.4 敏感数据保护

#### 6.4.1 环境变量

敏感配置存储在环境变量中:

```bash
# .env
DATABASE_URL=postgresql://user:password@localhost:5432/db
JWT_SECRET_KEY=your-secret-key-here
OPENAI_API_KEY=sk-...
```

#### 6.4.2 配置加密

平台配置数据加密存储:

```python
from cryptography.fernet import Fernet

class ConfigEncryption:
    def __init__(self, key):
        self.cipher = Fernet(key)
    
    def encrypt(self, data: str) -> str:
        return self.cipher.encrypt(data.encode()).decode()
    
    def decrypt(self, encrypted: str) -> str:
        return self.cipher.decrypt(encrypted.encode()).decode()
```

---

## 7. 部署架构

### 7.1 开发环境

```
┌─────────────────┐         ┌─────────────────┐
│   前端开发服务器   │         │   后端开发服务器   │
│  localhost:5173 │ ←────→ │  localhost:8888 │
│   (Vite Dev)    │  HTTP  │   (Uvicorn)     │
└─────────────────┘         └─────────────────┘
                                    ↓
                            ┌─────────────────┐
                            │  SQLite 数据库   │
                            │  (本地文件)      │
                            └─────────────────┘
```

**启动命令**:
```bash
# 前端
cd frontend
npm run dev

# 后端
cd backend
python main.py
```

### 7.2 生产环境

```
                    ┌─────────────────┐
                    │   负载均衡器      │
                    │   (Nginx)       │
                    └─────────────────┘
                            │
            ┌───────────────┴───────────────┐
            ↓                               ↓
    ┌─────────────┐                 ┌─────────────┐
    │  静态文件服务  │                 │  API 服务器   │
    │  (Nginx)    │                 │  (Gunicorn) │
    │  /dist      │                 │  :8888      │
    └─────────────┘                 └─────────────┘
                                            ↓
                                    ┌─────────────┐
                                    │ PostgreSQL  │
                                    │  Database   │
                                    └─────────────┘
```

**Nginx 配置**:
```nginx
server {
    listen 80;
    server_name yourdomain.com;
    
    # 前端静态文件
    location / {
        root /var/www/autograph-ai/dist;
        try_files $uri $uri/ /index.html;
    }
    
    # API 代理
    location /api {
        proxy_pass http://localhost:8888;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
    
    # 静态资源缓存
    location ~* \.(js|css|png|jpg|jpeg|gif|ico|svg)$ {
        expires 1y;
        add_header Cache-Control "public, immutable";
    }
}
```

**后端部署 (Gunicorn + Uvicorn)**:
```bash
gunicorn main:app \
  --workers 4 \
  --worker-class uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8888 \
  --access-logfile - \
  --error-logfile -
```

### 7.3 Docker 部署

**docker-compose.yml**:
```yaml
version: '3.8'

services:
  backend:
    build: ./backend
    ports:
      - "8888:8888"
    environment:
      - DATABASE_TYPE=postgresql
      - DATABASE_URL=postgresql://user:pass@db:5432/autograph
    depends_on:
      - db

  frontend:
    build: ./frontend
    ports:
      - "80:80"
    depends_on:
      - backend

  db:
    image: postgres:14-alpine
    environment:
      - POSTGRES_DB=autograph
      - POSTGRES_USER=autograph_user
      - POSTGRES_PASSWORD=secure_password
    volumes:
      - postgres_data:/var/lib/postgresql/data

volumes:
  postgres_data:
```

---


## 8. 架构决策记录 (ADR)

### ADR-001: 采用前后端分离架构

**日期**: 2024-11  
**状态**: 已采纳

**背景**:
需要选择系统的整体架构模式，考虑开发效率、可维护性和扩展性。

**决策**:
采用前后端分离架构，前端使用 Vue.js 3，后端使用 FastAPI。

**理由**:
1. **开发独立性**: 前后端可以并行开发，互不阻塞
2. **技术栈灵活**: 前后端可以独立选择最适合的技术
3. **易于扩展**: 可以独立扩展前端或后端
4. **团队协作**: 前后端开发人员可以专注各自领域
5. **多端支持**: 同一套 API 可以支持 Web、移动端、桌面端

**后果**:
- ✅ 提高开发效率和代码质量
- ✅ 便于维护和扩展
- ⚠️ 需要处理跨域问题
- ⚠️ 部署相对复杂

---

### ADR-002: 选择 Vue.js 3 作为前端框架

**日期**: 2024-11  
**状态**: 已采纳

**背景**:
需要选择前端框架，候选方案包括 React、Vue.js、Angular。

**决策**:
选择 Vue.js 3 作为前端框架。

**理由**:
1. **学习曲线平缓**: 易于上手，文档完善
2. **性能优秀**: Composition API 和响应式系统性能出色
3. **生态成熟**: Element Plus、Vite 等工具链完善
4. **开发体验好**: 单文件组件、热重载、TypeScript 支持
5. **社区活跃**: 大量第三方库和插件

**替代方案**:
- **React**: 生态更大，但学习曲线较陡
- **Angular**: 功能全面，但过于重量级

**后果**:
- ✅ 开发效率高
- ✅ 代码可读性好
- ✅ 社区支持充分

---

### ADR-003: 选择 FastAPI 作为后端框架

**日期**: 2024-11  
**状态**: 已采纳

**背景**:
需要选择 Python Web 框架，候选方案包括 Django、Flask、FastAPI。

**决策**:
选择 FastAPI 作为后端框架。

**理由**:
1. **高性能**: 基于 Starlette 和 Pydantic，性能接近 Node.js
2. **自动文档**: 自动生成 OpenAPI (Swagger) 文档
3. **类型提示**: 原生支持 Python 类型提示，减少 bug
4. **异步支持**: 原生支持 async/await，适合 I/O 密集型应用
5. **现代化**: 采用最新的 Python 特性和最佳实践

**替代方案**:
- **Django**: 功能全面但过于重量级，不适合纯 API 服务
- **Flask**: 轻量但缺少现代特性，需要大量扩展

**后果**:
- ✅ 开发效率高
- ✅ API 文档自动生成
- ✅ 性能优秀
- ⚠️ 相对较新，部分场景缺少最佳实践

---

### ADR-004: 支持 SQLite 和 PostgreSQL 双数据库

**日期**: 2024-11  
**状态**: 已采纳

**背景**:
需要选择数据库方案，考虑开发便利性和生产环境需求。

**决策**:
同时支持 SQLite 和 PostgreSQL，通过配置切换。

**理由**:
1. **开发便利**: SQLite 零配置，适合本地开发和测试
2. **生产可靠**: PostgreSQL 高性能，适合生产环境
3. **灵活部署**: 小规模可用 SQLite，大规模可用 PostgreSQL
4. **降低门槛**: 新用户可以快速上手，无需配置数据库

**实现方式**:
```python
# 通过环境变量切换
DATABASE_TYPE=sqlite  # 或 postgresql
DATABASE_URL=sqlite:///database/autograph.db
```

**后果**:
- ✅ 开发体验好
- ✅ 部署灵活
- ⚠️ 需要维护两套数据库适配代码
- ⚠️ SQL 语法需要保持兼容

---

### ADR-005: 使用 JWT 进行身份认证

**日期**: 2024-11  
**状态**: 已采纳

**背景**:
需要选择身份认证方案，候选方案包括 Session、JWT、OAuth。

**决策**:
使用 JWT (JSON Web Token) 进行身份认证。

**理由**:
1. **无状态**: 服务器不需要存储 session，易于扩展
2. **跨域友好**: 适合前后端分离架构
3. **标准化**: 业界标准，工具链完善
4. **自包含**: Token 包含用户信息，减少数据库查询
5. **移动端友好**: 适合多端应用

**实现细节**:
- Token 有效期: 1 小时
- 刷新机制: 使用 refresh token
- 存储位置: 前端 localStorage

**后果**:
- ✅ 扩展性好
- ✅ 性能优秀
- ⚠️ Token 无法主动失效（需要黑名单机制）
- ⚠️ Token 泄露风险（需要 HTTPS）

---

### ADR-006: 采用三层架构模式

**日期**: 2024-11  
**状态**: 已采纳

**背景**:
需要设计后端代码结构，确保代码可维护性和可测试性。

**决策**:
采用三层架构模式：路由层 (Router) → 服务层 (Service) → 数据访问层 (Data Access)。

**理由**:
1. **职责分离**: 每层职责明确，易于理解和维护
2. **可测试性**: 各层可以独立测试
3. **可复用性**: 服务层逻辑可以被多个路由复用
4. **易于扩展**: 新增功能只需在对应层添加代码

**层级职责**:
- **路由层**: 接收请求、参数验证、返回响应
- **服务层**: 业务逻辑、数据处理、调用外部服务
- **数据访问层**: 数据库操作、SQL 查询

**后果**:
- ✅ 代码结构清晰
- ✅ 易于维护和测试
- ⚠️ 简单功能可能显得冗余

---

### ADR-007: 使用 Pinia 进行状态管理

**日期**: 2024-11  
**状态**: 已采纳

**背景**:
需要选择前端状态管理方案，候选方案包括 Vuex、Pinia。

**决策**:
使用 Pinia 作为状态管理库。

**理由**:
1. **Vue 3 官方推荐**: Vuex 的继任者
2. **TypeScript 支持**: 原生 TypeScript 支持，类型推断完善
3. **API 简洁**: 相比 Vuex 更简洁直观
4. **模块化**: 天然支持模块化，无需命名空间
5. **DevTools 支持**: 完整的开发工具支持

**后果**:
- ✅ 开发体验好
- ✅ 类型安全
- ✅ 代码简洁

---

### ADR-008: 使用 Vite 作为构建工具

**日期**: 2024-11  
**状态**: 已采纳

**背景**:
需要选择前端构建工具，候选方案包括 Webpack、Vite、Rollup。

**决策**:
使用 Vite 作为构建工具。

**理由**:
1. **开发速度快**: 基于 ESM，冷启动极快
2. **热更新快**: HMR 速度远超 Webpack
3. **配置简单**: 开箱即用，配置少
4. **Vue 官方推荐**: Vue 团队开发，与 Vue 3 深度集成
5. **生产优化**: 使用 Rollup 打包，产物优化

**后果**:
- ✅ 开发体验极佳
- ✅ 构建速度快
- ✅ 配置简单

---

### ADR-009: 实现主题系统支持亮色/暗色模式

**日期**: 2024-11  
**状态**: 已采纳

**背景**:
用户对界面主题有不同偏好，需要支持主题切换。

**决策**:
实现完整的主题系统，支持亮色和暗色模式。

**理由**:
1. **用户体验**: 满足不同用户偏好
2. **现代标准**: 现代应用的标配功能
3. **可访问性**: 暗色模式减少眼睛疲劳
4. **品牌一致性**: 统一的设计语言

**实现方式**:
- CSS 变量定义主题色
- JavaScript 控制主题切换
- localStorage 持久化用户选择
- 支持系统主题自动切换

**后果**:
- ✅ 提升用户体验
- ✅ 增强可访问性
- ⚠️ 增加样式维护成本

---

### ADR-010: 采用设计系统和设计令牌

**日期**: 2024-11  
**状态**: 已采纳

**背景**:
需要确保 UI 一致性和可维护性。

**决策**:
建立设计系统，使用设计令牌 (Design Tokens) 管理设计变量。

**理由**:
1. **一致性**: 统一的设计语言和视觉风格
2. **可维护性**: 集中管理设计变量，易于修改
3. **可扩展性**: 便于添加新主题和样式
4. **协作效率**: 设计师和开发者使用统一的设计语言

**设计令牌包括**:
- 颜色 (Colors)
- 字体 (Typography)
- 间距 (Spacing)
- 圆角 (Border Radius)
- 阴影 (Shadows)
- 动画 (Animations)

**后果**:
- ✅ UI 一致性高
- ✅ 维护成本低
- ✅ 设计开发协作顺畅

---

## 9. 总结

### 9.1 架构优势

1. **现代化技术栈**: Vue 3 + FastAPI，性能优秀，开发体验好
2. **清晰的分层**: 前后端分离 + 三层架构，职责明确
3. **高可维护性**: 模块化设计，代码结构清晰
4. **良好的扩展性**: 支持水平扩展和功能插件化
5. **完善的安全性**: JWT 认证、HTTPS、输入验证
6. **灵活的部署**: 支持多种部署方式和数据库

### 9.2 技术亮点

- **响应式设计**: 支持多端适配
- **主题系统**: 亮色/暗色模式切换
- **性能优化**: 代码分割、懒加载、缓存策略
- **监控系统**: 性能监控、错误追踪
- **自动化文档**: OpenAPI 自动生成 API 文档

### 9.3 未来规划

1. **微服务化**: 将单体应用拆分为微服务
2. **容器化**: 完善 Docker 和 Kubernetes 部署
3. **CI/CD**: 建立自动化测试和部署流程
4. **监控告警**: 完善监控和告警系统
5. **国际化**: 支持多语言
6. **插件系统**: 支持第三方插件扩展

---

**文档维护**:
- 本文档应随系统演进持续更新
- 重大架构变更需要添加新的 ADR
- 定期审查和优化架构设计

**参考资料**:
- [技术栈文档](./tech-stack.md)
- [API 文档](http://localhost:8888/docs)
- [Vue.js 官方文档](https://vuejs.org/)
- [FastAPI 官方文档](https://fastapi.tiangolo.com/)
