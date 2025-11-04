# Autograph.ai 架构图集

本文档包含 Autograph.ai 系统的各类架构图和流程图。

## 1. 系统整体架构图

### 1.1 三层架构视图

```mermaid
graph TB
    subgraph "用户层"
        A[Web 浏览器]
        B[桌面应用]
    end
    
    subgraph "表现层 - 前端"
        C[Vue.js 应用]
        D[路由管理]
        E[状态管理]
        F[UI 组件]
    end
    
    subgraph "业务层 - 后端"
        G[FastAPI 应用]
        H[路由层]
        I[服务层]
        J[中间件]
    end
    
    subgraph "数据层"
        K[(SQLite)]
        L[(PostgreSQL)]
    end
    
    A --> C
    B --> C
    C --> D
    C --> E
    C --> F
    C -->|REST API| G
    G --> H
    H --> I
    G --> J
    I --> K
    I --> L
```

### 1.2 前后端分离架构

```mermaid
graph LR
    subgraph "前端 Frontend"
        A[Vue.js 3]
        B[Vite]
        C[Element Plus]
        D[Pinia]
        E[Vue Router]
    end
    
    subgraph "后端 Backend"
        F[FastAPI]
        G[Uvicorn]
        H[Pydantic]
        I[SQLAlchemy]
    end
    
    subgraph "数据库"
        J[(Database)]
    end
    
    A -->|HTTP/HTTPS| F
    F --> G
    F --> H
    F --> I
    I --> J
```

## 2. 前端架构图

### 2.1 前端组件层次

```mermaid
graph TD
    A[App.vue] --> B[MainLayout]
    B --> C[Navbar]
    B --> D[Sidebar]
    B --> E[RouterView]
    E --> F[Dashboard]
    E --> G[AIGeneration]
    E --> H[Publishing]
    E --> I[DataCollection]
    E --> J[Settings]
    
    F --> K[组件库]
    G --> K
    H --> K
    I --> K
    J --> K
    
    K --> L[ThemeSwitch]
    K --> M[ErrorBoundary]
    K --> N[MonitoringDashboard]
```

### 2.2 前端数据流

```mermaid
sequenceDiagram
    participant U as 用户
    participant C as 组件
    participant S as Store
    participant A as API
    participant B as 后端
    
    U->>C: 触发操作
    C->>S: 调用 Action
    S->>A: 发送 HTTP 请求
    A->>B: API 调用
    B-->>A: 返回数据
    A-->>S: 更新 State
    S-->>C: 响应式更新
    C-->>U: 更新 UI
```


## 3. 后端架构图

### 3.1 后端分层架构

```mermaid
graph TB
    subgraph "路由层 Router Layer"
        A[auth.py]
        B[ai_generation.py]
        C[publishing.py]
        D[data_collection.py]
        E[config.py]
    end
    
    subgraph "服务层 Service Layer"
        F[AuthService]
        G[AIService]
        H[PublishingService]
        I[DataService]
        J[ConfigService]
    end
    
    subgraph "数据访问层 Data Access Layer"
        K[DatabaseManager]
        L[SQLiteManager]
        M[PostgreSQLManager]
    end
    
    A --> F
    B --> G
    C --> H
    D --> I
    E --> J
    
    F --> K
    G --> K
    H --> K
    I --> K
    J --> K
    
    K --> L
    K --> M
```

### 3.2 请求处理流程

```mermaid
sequenceDiagram
    participant C as 客户端
    participant M as 中间件
    participant R as 路由层
    participant S as 服务层
    participant D as 数据层
    participant E as 外部服务
    
    C->>M: HTTP 请求
    M->>M: CORS 检查
    M->>M: JWT 验证
    M->>R: 转发请求
    R->>R: 参数验证
    R->>S: 调用服务
    S->>D: 数据库操作
    D-->>S: 返回数据
    S->>E: 调用外部 API
    E-->>S: 返回结果
    S-->>R: 返回处理结果
    R-->>M: 构建响应
    M-->>C: HTTP 响应
```

## 4. 数据库架构图

### 4.1 实体关系图 (ERD)

```mermaid
erDiagram
    USERS ||--o{ CONTENTS : creates
    USERS ||--o{ PLATFORM_CONFIGS : configures
    CONTENTS ||--o{ PUBLISH_RECORDS : has
    
    USERS {
        int id PK
        string username
        string email
        string password_hash
        string role
        datetime created_at
    }
    
    CONTENTS {
        int id PK
        int user_id FK
        string title
        text content
        string type
        string status
        datetime created_at
    }
    
    PUBLISH_RECORDS {
        int id PK
        int content_id FK
        string platform
        string platform_post_id
        string status
        datetime published_at
    }
    
    PLATFORM_CONFIGS {
        int id PK
        int user_id FK
        string platform
        text config_data
        boolean is_active
        datetime created_at
    }
```

### 4.2 数据库选择流程

```mermaid
graph TD
    A[启动应用] --> B{检查环境变量}
    B -->|DATABASE_TYPE=sqlite| C[使用 SQLite]
    B -->|DATABASE_TYPE=postgresql| D[使用 PostgreSQL]
    C --> E[连接本地文件数据库]
    D --> F[连接远程数据库]
    E --> G[初始化表结构]
    F --> G
    G --> H[应用就绪]
```

## 5. 认证与授权流程

### 5.1 JWT 认证流程

```mermaid
sequenceDiagram
    participant U as 用户
    participant F as 前端
    participant B as 后端
    participant D as 数据库
    
    U->>F: 输入用户名密码
    F->>B: POST /api/auth/login
    B->>D: 查询用户
    D-->>B: 返回用户信息
    B->>B: 验证密码
    B->>B: 生成 JWT Token
    B-->>F: 返回 Token
    F->>F: 存储 Token
    
    Note over F,B: 后续请求
    
    F->>B: 请求 + Authorization Header
    B->>B: 验证 Token
    B->>B: 提取用户信息
    B-->>F: 返回数据
```

### 5.2 用户注册流程

```mermaid
graph TD
    A[用户填写注册表单] --> B{前端验证}
    B -->|失败| C[显示错误提示]
    B -->|成功| D[发送注册请求]
    D --> E{后端验证}
    E -->|用户名已存在| F[返回错误]
    E -->|邮箱已存在| F
    E -->|验证通过| G[密码哈希]
    G --> H[创建用户记录]
    H --> I[返回成功]
    I --> J[自动登录]
    F --> C
```

## 6. 业务流程图

### 6.1 AI 内容生成流程

```mermaid
graph TD
    A[用户输入标题和参数] --> B[前端验证]
    B --> C[发送生成请求]
    C --> D[后端接收请求]
    D --> E[验证用户权限]
    E --> F[构建 AI 提示词]
    F --> G[调用 AI 模型 API]
    G --> H{生成成功?}
    H -->|是| I[保存内容到数据库]
    H -->|否| J[返回错误信息]
    I --> K[返回生成的内容]
    K --> L[前端显示内容]
    J --> M[前端显示错误]
```

### 6.2 内容发布流程

```mermaid
graph TD
    A[选择要发布的内容] --> B[选择目标平台]
    B --> C{平台已配置?}
    C -->|否| D[跳转到配置页面]
    C -->|是| E[发送发布请求]
    E --> F[后端验证权限]
    F --> G[获取平台配置]
    G --> H[调用平台 API]
    H --> I{发布成功?}
    I -->|是| J[创建发布记录]
    I -->|否| K[记录错误信息]
    J --> L[返回成功状态]
    K --> M[返回失败状态]
    L --> N[前端显示成功]
    M --> O[前端显示错误]
```

### 6.3 平台配置流程

```mermaid
sequenceDiagram
    participant U as 用户
    participant F as 前端
    participant B as 后端
    participant P as 平台 API
    participant D as 数据库
    
    U->>F: 选择平台类型
    F->>U: 显示配置表单
    U->>F: 填写配置信息
    F->>B: 提交配置
    B->>P: 验证配置有效性
    P-->>B: 返回验证结果
    alt 验证成功
        B->>B: 加密敏感信息
        B->>D: 保存配置
        D-->>B: 保存成功
        B-->>F: 返回成功
        F-->>U: 显示成功提示
    else 验证失败
        B-->>F: 返回错误
        F-->>U: 显示错误提示
    end
```

## 7. 部署架构图

### 7.1 开发环境架构

```mermaid
graph TB
    subgraph "开发机器"
        A[前端开发服务器<br/>Vite Dev Server<br/>localhost:5173]
        B[后端开发服务器<br/>Uvicorn<br/>localhost:8888]
        C[SQLite 数据库<br/>本地文件]
    end
    
    A -->|HTTP 请求| B
    B --> C
```

### 7.2 生产环境架构

```mermaid
graph TB
    A[用户] --> B[负载均衡器<br/>Nginx]
    
    subgraph "Web 服务器"
        B --> C[静态文件服务<br/>Nginx]
        B --> D[API 服务器<br/>Gunicorn + Uvicorn]
    end
    
    D --> E[(PostgreSQL<br/>数据库)]
    
    subgraph "外部服务"
        F[AI 模型 API<br/>OpenAI/Claude]
        G[社交平台 API<br/>微博/小红书]
    end
    
    D --> F
    D --> G
```

### 7.3 Docker 容器架构

```mermaid
graph TB
    subgraph "Docker Compose"
        A[Frontend Container<br/>Nginx + Vue Build]
        B[Backend Container<br/>FastAPI + Uvicorn]
        C[Database Container<br/>PostgreSQL]
    end
    
    D[用户] --> A
    A --> B
    B --> C
    
    E[Volume: postgres_data] --> C
```

## 8. 性能优化架构

### 8.1 前端性能优化

```mermaid
graph TD
    A[用户请求] --> B{资源类型}
    B -->|HTML| C[服务端渲染/预渲染]
    B -->|JS/CSS| D[代码分割 + 懒加载]
    B -->|图片| E[图片压缩 + CDN]
    B -->|API| F[请求缓存]
    
    C --> G[浏览器缓存]
    D --> G
    E --> G
    F --> H[内存缓存]
    
    G --> I[快速加载]
    H --> I
```

### 8.2 后端性能优化

```mermaid
graph TD
    A[API 请求] --> B[负载均衡]
    B --> C{缓存检查}
    C -->|命中| D[返回缓存数据]
    C -->|未命中| E[数据库查询]
    E --> F{查询优化}
    F -->|索引优化| G[快速查询]
    F -->|连接池| G
    G --> H[更新缓存]
    H --> I[返回数据]
    D --> I
```

## 9. 监控架构

### 9.1 监控系统架构

```mermaid
graph TB
    subgraph "前端监控"
        A[性能监控]
        B[错误追踪]
        C[用户行为分析]
    end
    
    subgraph "后端监控"
        D[API 监控]
        E[数据库监控]
        F[系统资源监控]
    end
    
    subgraph "监控平台"
        G[日志聚合]
        H[指标收集]
        I[告警系统]
    end
    
    A --> G
    B --> G
    C --> H
    D --> G
    E --> H
    F --> H
    
    G --> I
    H --> I
```

## 10. 安全架构

### 10.1 安全防护层次

```mermaid
graph TB
    A[用户请求] --> B[HTTPS 加密]
    B --> C[CORS 验证]
    C --> D[JWT 认证]
    D --> E[权限检查]
    E --> F[输入验证]
    F --> G[SQL 注入防护]
    G --> H[XSS 防护]
    H --> I[业务逻辑处理]
    I --> J[数据加密存储]
```

---

**说明**:
- 本文档使用 Mermaid 语法绘制图表
- 在支持 Mermaid 的 Markdown 查看器中可以看到渲染后的图表
- 建议使用 VS Code + Mermaid 插件或 GitHub 查看
