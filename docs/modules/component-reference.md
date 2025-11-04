# 组件参考文档

## 概述

本文档提供 Autograph.ai 系统所有组件的快速参考，包括组件职责、接口定义、使用示例和依赖关系。

## 目录

- [前端组件](#前端组件)
- [后端组件](#后端组件)
- [组件依赖关系图](#组件依赖关系图)
- [组件通信模式](#组件通信模式)

## 前端组件

### 页面组件 (Views)

| 组件 | 路径 | 职责 | 主要依赖 |
|------|------|------|----------|
| Dashboard | `/views/Dashboard.vue` | 数据统计和快速操作 | ECharts, Element Plus |
| DataCollection | `/views/DataCollection.vue` | 数据采集界面 | Element Plus, API Client |
| AIGeneration | `/views/AIGeneration.vue` | AI 内容生成 | Element Plus, API Client |
| Publishing | `/views/Publishing.vue` | 内容发布管理 | Element Plus, API Client |
| Settings | `/views/Settings.vue` | 系统设置 | Element Plus, API Client |
| Messages | `/views/Messages.vue` | 消息通知中心 | Element Plus, API Client |
| Login | `/views/Login.vue` | 用户登录 | Element Plus, User Store |
| UserProfile | `/views/UserProfile.vue` | 用户资料 | Element Plus, User Store |

### 通用组件 (Components)

| 组件 | 路径 | 职责 | Props | Events |
|------|------|------|-------|--------|
| ThemeSwitch | `/components/ThemeSwitch.vue` | 主题切换 | `size` | `change` |
| ErrorBoundary | `/components/ErrorBoundary.vue` | 错误捕获 | - | `error` |
| MonitoringDashboard | `/components/MonitoringDashboard.vue` | 监控面板 | `showPerformance`, `showErrors` | - |

### 布局组件 (Layout)

| 组件 | 路径 | 职责 | 子组件 |
|------|------|------|--------|
| Layout | `/layout/Layout.vue` | 主布局 | Navbar, Sidebar |
| Navbar | `/layout/components/Navbar.vue` | 导航栏 | ThemeSwitch, UserMenu |
| OAuthLogin | `/layout/components/OAuthLogin.vue` | OAuth 登录 | - |

### 状态管理 (Stores)

| Store | 路径 | 职责 | 主要状态 |
|-------|------|------|----------|
| user | `/stores/user.js` | 用户状态管理 | `token`, `userInfo`, `loginTime` |
| app | `/stores/app.js` | 应用状态管理 | `loading`, `theme`, `sidebarCollapsed` |
| auth | `/stores/auth.js` | 认证状态管理 | `oauthState`, `oauthProvider` |

### 工具模块 (Utils)

| 模块 | 路径 | 职责 | 主要方法 |
|------|------|------|----------|
| API Client | `/api/index.js` | HTTP 请求封装 | `get`, `post`, `put`, `delete` |
| Theme System | `/utils/theme-system.js` | 主题管理 | `toggleTheme`, `setTheme` |
| Performance Optimizer | `/utils/performance-optimizer.js` | 性能优化 | `preloadResource`, `lazyLoadComponent` |
| Error Tracker | `/utils/error-tracker.js` | 错误追踪 | `captureError`, `captureApiError` |
| Monitoring System | `/utils/monitoring-system.js` | 监控系统 | `trackPageLoad`, `trackApiCall` |
| Cache Manager | `/utils/cache-manager.js` | 缓存管理 | `set`, `get`, `remove` |

## 后端组件

### 路由模块 (Routers)

| 路由 | 路径 | 职责 | 主要端点 |
|------|------|------|----------|
| auth_minimal | `/routers/auth_minimal.py` | 认证管理 | `/login`, `/logout`, `/verify-token` |
| config | `/routers/config.py` | 配置管理 | `/configs`, `/configs/test/{type}` |
| ai_generation_minimal | `/routers/ai_generation_minimal.py` | AI 生成 | `/generate`, `/list` |
| publishing_minimal | `/routers/publishing_minimal.py` | 内容发布 | `/publish`, `/batch-publish` |
| data_collection_minimal | `/routers/data_collection_minimal.py` | 数据采集 | `/collect`, `/list` |
| statistics_minimal | `/routers/statistics_minimal.py` | 统计分析 | `/user`, `/growth` |
| notification_minimal | `/routers/notification_minimal.py` | 通知管理 | `/notifications`, `/{id}/read` |

### 服务模块 (Services)

| 服务 | 路径 | 职责 | 主要方法 |
|------|------|------|----------|
| ContentService | `/services/content_service.py` | 内容管理 | `create_content`, `update_content`, `list_contents` |
| ContentAnalyzer | `/services/content_analyzer.py` | 内容分析 | `extract_keywords`, `analyze_sentiment`, `score_quality` |
| PlatformConfigService | `/services/platform_config_service.py` | 平台配置 | `save_platform_config`, `test_platform_connection` |

### 仓储模块 (Repositories)

| 仓储 | 路径 | 职责 | 主要方法 |
|------|------|------|----------|
| ContentRepository | `/repositories/content_repository.py` | 内容数据访问 | `create`, `get_by_id`, `list_by_user`, `update`, `delete` |
| SimpleContentRepository | `/repositories/simple_content_repository.py` | 简化数据访问 | `create`, `get`, `list`, `update`, `delete` |

### 核心模块 (Core)

| 模块 | 路径 | 职责 | 主要类/方法 |
|------|------|------|-------------|
| database_config | `/core/database_config.py` | 数据库管理 | `UnifiedDatabaseManager` |
| database | `/core/database.py` | 数据库连接 | `get_db` |
| minio_client | `/core/minio_client.py` | 对象存储 | `MinioClient` |

### 中间件模块 (Middleware)

| 中间件 | 路径 | 职责 | 使用场景 |
|--------|------|------|----------|
| auth_middleware | `/middleware/auth_middleware.py` | JWT 认证 | 生产环境 |
| no_auth_middleware | `/middleware/no_auth_middleware.py` | 跳过认证 | 开发环境 |

## 组件依赖关系图

### 前端组件依赖关系

```mermaid
graph TB
    subgraph "页面层"
        Dashboard[Dashboard]
        DataCollection[DataCollection]
        AIGeneration[AIGeneration]
        Publishing[Publishing]
        Settings[Settings]
    end
    
    subgraph "组件层"
        ThemeSwitch[ThemeSwitch]
        ErrorBoundary[ErrorBoundary]
        MonitoringDashboard[MonitoringDashboard]
    end
    
    subgraph "状态层"
        UserStore[User Store]
        AppStore[App Store]
        AuthStore[Auth Store]
    end
    
    subgraph "工具层"
        APIClient[API Client]
        ThemeSystem[Theme System]
        PerformanceOptimizer[Performance Optimizer]
        ErrorTracker[Error Tracker]
    end
    
    subgraph "布局层"
        Layout[Layout]
        Navbar[Navbar]
    end
    
    Dashboard --> UserStore
    Dashboard --> APIClient
    Dashboard --> ErrorBoundary
    
    DataCollection --> APIClient
    DataCollection --> UserStore
    
    AIGeneration --> APIClient
    AIGeneration --> UserStore
    
    Publishing --> APIClient
    Publishing --> UserStore
    
    Settings --> APIClient
    Settings --> UserStore
    
    Navbar --> ThemeSwitch
    Navbar --> UserStore
    
    ThemeSwitch --> ThemeSystem
    ThemeSwitch --> AppStore
    
    ErrorBoundary --> ErrorTracker
    
    MonitoringDashboard --> PerformanceOptimizer
    
    UserStore --> APIClient
    AppStore --> ThemeSystem
    
    APIClient --> ErrorTracker
    APIClient --> UserStore
```

### 后端组件依赖关系

```mermaid
graph TB
    subgraph "路由层"
        AuthRouter[Auth Router]
        ConfigRouter[Config Router]
        AIRouter[AI Router]
        PublishRouter[Publish Router]
        DataRouter[Data Router]
    end
    
    subgraph "中间件层"
        AuthMiddleware[Auth Middleware]
    end
    
    subgraph "服务层"
        ContentService[Content Service]
        ContentAnalyzer[Content Analyzer]
        PlatformService[Platform Service]
    end
    
    subgraph "仓储层"
        ContentRepo[Content Repository]
    end
    
    subgraph "核心层"
        DBManager[Database Manager]
        MinioClient[Minio Client]
    end
    
    subgraph "外部服务"
        OpenAI[OpenAI API]
        Claude[Claude API]
        Platforms[Platform APIs]
    end
    
    AuthRouter --> AuthMiddleware
    ConfigRouter --> AuthMiddleware
    AIRouter --> AuthMiddleware
    PublishRouter --> AuthMiddleware
    DataRouter --> AuthMiddleware
    
    AIRouter --> ContentService
    PublishRouter --> PlatformService
    ConfigRouter --> PlatformService
    
    ContentService --> ContentRepo
    ContentService --> ContentAnalyzer
    
    PlatformService --> ContentRepo
    
    ContentRepo --> DBManager
    
    ContentService --> OpenAI
    ContentService --> Claude
    
    PlatformService --> Platforms
    
    ContentService --> MinioClient
```


### 完整系统架构依赖关系

```mermaid
graph TB
    subgraph "前端应用"
        FE_Views[Views 页面]
        FE_Components[Components 组件]
        FE_Stores[Stores 状态]
        FE_Utils[Utils 工具]
        FE_Router[Router 路由]
    end
    
    subgraph "后端应用"
        BE_Routers[Routers 路由]
        BE_Middleware[Middleware 中间件]
        BE_Services[Services 服务]
        BE_Repos[Repositories 仓储]
        BE_Core[Core 核心]
    end
    
    subgraph "数据存储"
        Database[(Database)]
        MinIO[(MinIO)]
        Cache[(Cache)]
    end
    
    subgraph "外部服务"
        AI_APIs[AI APIs]
        Platform_APIs[Platform APIs]
    end
    
    FE_Views --> FE_Components
    FE_Views --> FE_Stores
    FE_Views --> FE_Utils
    FE_Router --> FE_Views
    
    FE_Stores --> FE_Utils
    FE_Utils --> BE_Routers
    
    BE_Routers --> BE_Middleware
    BE_Routers --> BE_Services
    BE_Services --> BE_Repos
    BE_Repos --> BE_Core
    
    BE_Core --> Database
    BE_Core --> MinIO
    BE_Services --> Cache
    
    BE_Services --> AI_APIs
    BE_Services --> Platform_APIs
    
    style FE_Views fill:#e1f5ff
    style FE_Components fill:#e1f5ff
    style FE_Stores fill:#e1f5ff
    style FE_Utils fill:#e1f5ff
    style FE_Router fill:#e1f5ff
    
    style BE_Routers fill:#fff4e6
    style BE_Middleware fill:#fff4e6
    style BE_Services fill:#fff4e6
    style BE_Repos fill:#fff4e6
    style BE_Core fill:#fff4e6
    
    style Database fill:#f3e5f5
    style MinIO fill:#f3e5f5
    style Cache fill:#f3e5f5
    
    style AI_APIs fill:#e8f5e9
    style Platform_APIs fill:#e8f5e9
```

## 组件通信模式

### 1. 前端组件通信

#### 1.1 父子组件通信

**Props Down, Events Up**

```vue
<!-- 父组件 -->
<template>
  <ChildComponent 
    :data="parentData"
    @update="handleUpdate"
  />
</template>

<script setup>
const parentData = ref({ ... })

const handleUpdate = (newData) => {
  parentData.value = newData
}
</script>

<!-- 子组件 -->
<template>
  <button @click="emitUpdate">Update</button>
</template>

<script setup>
const props = defineProps({
  data: Object
})

const emit = defineEmits(['update'])

const emitUpdate = () => {
  emit('update', newData)
}
</script>
```

#### 1.2 跨组件通信

**使用 Pinia Store**

```javascript
// 组件 A
import { useUserStore } from '@/stores/user'

const userStore = useUserStore()
userStore.updateUserInfo(newInfo)

// 组件 B
import { useUserStore } from '@/stores/user'

const userStore = useUserStore()
const userInfo = computed(() => userStore.userInfo)
```

#### 1.3 事件总线

**使用 mitt**

```javascript
// event-bus.js
import mitt from 'mitt'
export const emitter = mitt()

// 组件 A - 发送事件
import { emitter } from '@/utils/event-bus'
emitter.emit('data-updated', data)

// 组件 B - 监听事件
import { emitter } from '@/utils/event-bus'
emitter.on('data-updated', (data) => {
  console.log('Data updated:', data)
})
```

### 2. 前后端通信

#### 2.1 RESTful API

**请求流程**

```
前端组件
  ↓ 调用 API 方法
API Client (Axios)
  ↓ HTTP Request
请求拦截器
  ├─ 添加 Token
  ├─ 显示 Loading
  └─ 记录请求
  ↓
后端路由
  ↓ 验证 Token
认证中间件
  ↓
路由处理器
  ↓ 调用服务
服务层
  ↓ 数据访问
仓储层
  ↓ SQL 查询
数据库
  ↓ 返回数据
响应拦截器
  ├─ 隐藏 Loading
  ├─ 错误处理
  └─ 记录响应
  ↓
前端组件更新
```

#### 2.2 WebSocket 通信（可选）

**实时通知**

```javascript
// 前端
const ws = new WebSocket('ws://localhost:8888/ws')

ws.onmessage = (event) => {
  const notification = JSON.parse(event.data)
  showNotification(notification)
}

// 后端
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    while True:
        data = await websocket.receive_text()
        await websocket.send_text(f"Message: {data}")
```

### 3. 后端模块通信

#### 3.1 路由 → 服务

**依赖注入**

```python
# 路由层
@router.post("/content")
async def create_content(
    data: ContentRequest,
    current_user: dict = Depends(get_current_user)
):
    content_service = ContentService(db_manager)
    content_id = content_service.create_content(current_user["id"], data.dict())
    return {"success": True, "data": {"id": content_id}}
```

#### 3.2 服务 → 仓储

**直接调用**

```python
# 服务层
class ContentService:
    def __init__(self, db_manager):
        self.repository = ContentRepository(db_manager)
    
    def create_content(self, user_id: int, data: dict) -> int:
        # 业务逻辑
        validated_data = self.validate(data)
        
        # 调用仓储
        content_id = self.repository.create(user_id, validated_data)
        
        return content_id
```

#### 3.3 服务 → 外部 API

**异步调用**

```python
# 服务层
class AIService:
    async def generate_content(self, prompt: str) -> str:
        # 调用 OpenAI API
        response = await openai.ChatCompletion.acreate(
            model="gpt-4",
            messages=[{"role": "user", "content": prompt}]
        )
        return response.choices[0].message.content
```

## 组件接口规范

### 1. 前端组件接口

#### Props 定义

```typescript
interface ComponentProps {
  // 必需属性
  data: DataType
  
  // 可选属性
  title?: string
  
  // 带默认值
  size?: 'small' | 'medium' | 'large'
  
  // 回调函数
  onUpdate?: (data: DataType) => void
}
```

#### Events 定义

```typescript
interface ComponentEmits {
  // 事件名称和参数类型
  (e: 'update', data: DataType): void
  (e: 'delete', id: number): void
  (e: 'error', error: Error): void
}
```

### 2. 后端 API 接口

#### 请求格式

```json
{
  "method": "POST",
  "url": "/api/resource",
  "headers": {
    "Authorization": "Bearer <token>",
    "Content-Type": "application/json"
  },
  "body": {
    "field1": "value1",
    "field2": "value2"
  }
}
```

#### 响应格式

**成功响应**
```json
{
  "success": true,
  "data": {
    "id": 1,
    "field": "value"
  },
  "message": "操作成功"
}
```

**错误响应**
```json
{
  "success": false,
  "message": "错误描述",
  "code": 400,
  "detail": "详细错误信息"
}
```

## 组件使用示例

### 1. 完整的数据采集流程

```javascript
// 前端 - DataCollection.vue
<script setup>
import { ref } from 'vue'
import { collectData } from '@/api'
import { useUserStore } from '@/stores/user'

const userStore = useUserStore()

const form = ref({
  platforms: ['weibo', 'zhihu'],
  keywords: ['AI', '人工智能'],
  maxCount: 20
})

const handleCollect = async () => {
  try {
    // 调用 API
    const result = await collectData(form.value)
    
    // 显示结果
    ElMessage.success(`采集成功，共 ${result.data.collected_count} 条`)
    
    // 刷新列表
    await refreshList()
  } catch (error) {
    ElMessage.error('采集失败: ' + error.message)
  }
}
</script>
```

```python
# 后端 - data_collection_minimal.py
@router.post("/collect")
async def collect_data(
    request: CollectRequest,
    current_user: dict = Depends(get_current_user)
):
    # 验证参数
    if not request.platforms:
        raise HTTPException(400, "请选择至少一个平台")
    
    # 调用服务
    collection_service = DataCollectionService(db_manager)
    result = await collection_service.collect(
        user_id=current_user["id"],
        platforms=request.platforms,
        keywords=request.keywords,
        max_count=request.max_count
    )
    
    return {
        "success": True,
        "data": result
    }
```

### 2. 完整的 AI 生成流程

```javascript
// 前端 - AIGeneration.vue
<script setup>
import { ref } from 'vue'
import { generateContent } from '@/api'

const genForm = ref({
  title: '',
  contentType: 'article',
  style: 'professional',
  length: 'medium'
})

const generatedContent = ref(null)

const handleGenerate = async () => {
  try {
    // 显示加载状态
    loading.value = true
    
    // 调用 AI 生成 API（120 秒超时）
    const result = await generateContent(genForm.value)
    
    // 显示生成结果
    generatedContent.value = result.data
    
    ElMessage.success('内容生成成功')
  } catch (error) {
    ElMessage.error('生成失败: ' + error.message)
  } finally {
    loading.value = false
  }
}
</script>
```

```python
# 后端 - ai_generation_minimal.py
@router.post("/generate")
async def generate_content(
    request: GenerateRequest,
    current_user: dict = Depends(get_current_user)
):
    # 构建 Prompt
    prompt = build_prompt(
        title=request.title,
        content_type=request.content_type,
        style=request.style
    )
    
    # 调用 AI 服务
    ai_service = AIService()
    content = await ai_service.generate(prompt)
    
    # 保存到数据库
    content_service = ContentService(db_manager)
    content_id = content_service.create_content(
        user_id=current_user["id"],
        data={
            "title": request.title,
            "content": content,
            "content_type": request.content_type
        }
    )
    
    return {
        "success": True,
        "data": {
            "id": content_id,
            "content": content
        }
    }
```

## 组件扩展指南

### 1. 添加新的前端页面组件

```vue
<!-- 1. 创建组件文件 -->
<!-- src/views/NewFeature.vue -->
<template>
  <div class="new-feature">
    <h1>新功能</h1>
    <!-- 组件内容 -->
  </div>
</template>

<script setup>
import { ref } from 'vue'
// 组件逻辑
</script>

<style scoped>
/* 组件样式 */
</style>
```

```javascript
// 2. 添加路由
// src/router/index.js
{
  path: '/new-feature',
  name: 'NewFeature',
  component: () => import('@/views/NewFeature.vue'),
  meta: { requiresAuth: true, title: '新功能' }
}
```

### 2. 添加新的后端路由

```python
# 1. 创建路由文件
# backend/routers/new_feature.py
from fastapi import APIRouter, Depends

router = APIRouter(prefix="/api/new-feature", tags=["new-feature"])

@router.get("/")
async def get_feature(current_user: dict = Depends(get_current_user)):
    return {"success": True, "data": {}}
```

```python
# 2. 注册路由
# backend/main.py
from routers import new_feature

app.include_router(new_feature.router)
```

### 3. 添加新的服务模块

```python
# backend/services/new_service.py
class NewService:
    def __init__(self, db_manager):
        self.db = db_manager
    
    def process_data(self, data: dict) -> dict:
        # 业务逻辑
        return processed_data
```

## 总结

本文档提供了 Autograph.ai 系统所有组件的完整参考，包括：

1. **组件清单**: 前端和后端所有组件的列表和职责
2. **依赖关系**: 清晰的组件依赖关系图
3. **通信模式**: 组件间的通信方式和最佳实践
4. **接口规范**: 统一的接口定义和数据格式
5. **使用示例**: 完整的组件使用示例
6. **扩展指南**: 添加新组件的步骤

通过本文档，开发者可以快速了解系统架构，找到所需组件，理解组件间的关系，并按照规范进行开发和扩展。
