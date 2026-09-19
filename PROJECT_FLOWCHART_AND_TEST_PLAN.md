# Autograph.ai 项目功能流程与测试方案

> 文档版本: v1.0.0  
> 生成日期: 2026-08-30  
> 项目: 智能内容生成与发布系统

---

## 目录

1. [项目概述](#1-项目概述)
2. [技术架构](#2-技术架构)
3. [核心功能流程图](#3-核心功能流程图)
4. [模块依赖关系](#4-模块依赖关系)
5. [完整测试方案](#5-完整测试方案)
6. [测试用例矩阵](#6-测试用例矩阵)

---

## 1. 项目概述

### 1.1 项目简介

**Autograph.ai** 是一个智能内容生成与发布系统，基于 Vue 3 + Electron 构建，支持 SEO/GEO 优化、内容创作、多平台发布等功能。

### 1.2 技术栈

```mermaid
graph TB
    subgraph 前端技术栈
        FE_VUE["Vue 3.4+"]
        FE_VITE["Vite 8"]
        FE_PINIA["Pinia"]
        FE_ROUTER["Vue Router 4"]
        FE_ELEMENT["Element Plus 2.6"]
        FE_TIPTAP["Tiptap Editor"]
        FE_ECHARTS["ECharts 6"]
        FE_AXIOS["Axios"]
    end
    
    subgraph 桌面端
        ELECTRON["Electron 44"]
        ELEC_BUILDER["electron-builder 26"]
    end
    
    subgraph 测试工具
        VITEST["Vitest 4"]
        PLAYWRIGHT["Playwright 1.58"]
        JSDOM["JSDOM 24"]
    end
    
    FE_VUE --> FE_VITE
    FE_VUE --> FE_PINIA
    FE_VUE --> FE_ROUTER
    FE_VUE --> FE_ELEMENT
    FE_VUE --> FE_TIPTAP
    FE_VUE --> FE_ECHARTS
    FE_VUE --> FE_AXIOS
    FE_VITE --> ELECTRON
    VITEST --> JSDOM
    PLAYWRIGHT --> ELECTRON
```

### 1.3 页面路由结构

```mermaid
graph TB
    ROOT["/ (Layout)"]
    
    ROOT --> DASH["/dashboard<br/>仪表盘"]
    ROOT --> CREATION["/creation-center<br/>创作中心"]
    ROOT --> CONTENT["/content-library<br/>内容库"]
    ROOT --> WORKSPACE["/workspace<br/>内容工作台"]
    ROOT --> MESSAGES["/messages<br/>消息中心"]
    ROOT --> SETTINGS["/settings<br/>系统设置"]
    ROOT --> PROFILE["/profile<br/>个人资料"]
    ROOT --> WORKFLOWS["/workflows<br/>工作流"]
    
    ROOT --> SEO_ANALYZE["/seo/analyze<br/>SEO分析"]
    ROOT --> SEO_OPTIMIZE["/seo/optimize<br/>SEO优化"]
    ROOT --> SEO_COMPETITORS["/seo/competitors<br/>竞品分析"]
    ROOT --> SEO_KEYWORDS["/seo/keywords<br/>关键词研究"]
    
    ROOT --> GEO_ANALYZE["/geo/analyze<br/>GEO分析"]
    ROOT --> GEO_OPTIMIZE["/geo/optimize<br/>GEO优化"]
    ROOT --> GEO_DASHBOARD["/geo/dashboard<br/>GEO仪表盘"]
    ROOT --> GEO_MONITOR["/geo/monitor<br/>AI搜索监控"]
    ROOT --> GEO_BRANDS["/geo/brands<br/>品牌追踪"]
```

---

## 2. 技术架构

### 2.1 整体架构图

```mermaid
graph TB
    subgraph 前端应用
        UI["UI Layer<br/>Vue Components"]
        COMPOSABLES["Composables<br/>业务逻辑"]
        STORES["Pinia Stores<br/>状态管理"]
        API["API Client<br/>数据交互"]
    end
    
    subgraph Electron
        MAIN["Main Process<br/>主进程"]
        RENDERER["Renderer Process<br/>渲染进程"]
        IPC["IPC Bridge<br/>进程通信"]
    end
    
    subgraph 后端服务
        BACKEND["Backend API<br/>后端接口"]
        DB["Database<br/>数据库"]
        AI["AI Services<br/>AI服务"]
    end
    
    UI --> COMPOSABLES
    COMPOSABLES --> STORES
    STORES --> API
    API --> IPC
    IPC --> MAIN
    MAIN --> BACKEND
    BACKEND --> DB
    BACKEND --> AI
    RENDERER --> IPC
```

### 2.2 状态管理架构

```mermaid
graph TB
    subgraph Stores
        WORKFLOW["workflow.ts<br/>工作流状态"]
        HOT_TOPICS["hotTopics.ts<br/>热点话题"]
        SEO["seo.ts<br/>SEO状态"]
        GEO["geo.ts<br/>GEO状态"]
        USER["user.ts<br/>用户状态"]
        AUTH["auth.ts<br/>认证状态"]
        APP["app.ts<br/>应用状态"]
        SELECTION["selection.ts<br/>选择状态"]
        EVENT_BUS["eventBus.ts<br/>事件总线"]
        RANK["rankTracking.ts<br/>排名追踪"]
    end
    
    subgraph 工作流Store核心
        WORKFLOW --> TAB["currentTab<br/>标签页状态"]
        WORKFLOW --> COLLECTION["collectionState<br/>采集状态"]
        WORKFLOW --> GENERATION["generationState<br/>生成状态"]
        WORKFLOW --> PUBLISHING["publishingState<br/>发布状态"]
        WORKFLOW --> CONTEXT["workflowContext<br/>工作流上下文"]
        WORKFLOW --> NAV["navigationContext<br/>导航上下文"]
    end
    
    WORKFLOW --> SELECTION
    WORKFLOW --> EVENT_BUS
```

---

## 3. 核心功能流程图

### 3.1 内容创作完整流程

```mermaid
flowchart TB
    subgraph 创作中心流程
        A[开始] --> B[/热点话题采集/]
        B --> C{选择平台}
        C --> D["微博"]
        C --> E["知乎"]
        C --> F["百度"]
        C --> G["36Kr"]
        C --> H["IT之家"]
        
        D --> I[数据采集]
        E --> I
        F --> I
        G --> I
        H --> I
        
        I --> J{数据有效性}
        J -->|有效| K[保存到数据源]
        J -->|无效| L[丢弃]
        
        K --> M[/AI内容生成/]
        M --> N{选择数据源}
        N --> O[设置生成参数]
        O --> P[内容类型]
        O --> Q[写作风格]
        O --> R[目标平台]
        O --> S[关键词]
        
        P --> T[调用AI生成]
        Q --> T
        R --> T
        S --> T
        
        T --> U{生成成功}
        U -->|成功| V[显示生成内容]
        U -->|失败| W[使用模拟内容]
        
        V --> X{用户操作}
        W --> X
        X -->|优化| Y[AI内容优化]
        X -->|编辑| Z[富文本编辑]
        X -->|保存| AA[保存到历史]
        
        Y --> Z
        Z --> AB[/内容发布/]
        AA --> AB
        
        AB --> AC{选择平台}
        AC --> AD["微信公众号"]
        AC --> AE["微博"]
        AC --> AF["知乎"]
        AC --> AG[更多...]
        
        AD --> AH[单平台发布]
        AE --> AH
        AF --> AH
        AG --> AH
        
        AH --> AI{发布成功}
        AI -->|成功| AJ[更新发布记录]
        AI -->|失败| AK[标记失败状态]
        AK --> AL[可重试]
        
        AJ --> AM[结束]
        AK --> AM
    end
```

### 3.2 热点话题采集流程

```mermaid
sequenceDiagram
    participant User as 用户
    participant Store as HotTopicsStore
    participant API as api.trending
    participant Cache as localStorage
    
    User->>Store: fetchTopics(forceRefresh)
    
    alt 缓存有效
        Store->>Cache: loadFromCache()
        Cache-->>Store: 返回缓存数据
        Store-->>User: 显示缓存话题
    else 缓存无效/强制刷新
        Store->>API: getTopics(platform, limit)
        
        alt API成功
            API-->>Store: {status: "success", topics: [...]}
            Store->>Cache: saveToCache(topics)
            Store-->>User: 显示实时话题
        else API降级
            API-->>Store: {status: "degraded", is_stale: true}
            Store->>Cache: loadFromCacheIgnoreTTL()
            Store-->>User: 显示过期缓存
        else API失败
            Store->>Cache: loadFromCacheIgnoreTTL()
            alt 缓存存在
                Store-->>User: 显示缓存 + 警告
            else 无缓存
                Store->>Store: generateMockTopics()
                Store-->>User: 显示模拟数据
            end
        end
    end
    
    User->>Store: analyzeTopic(topic)
    Store->>API: analyze(topics)
    API-->>Store: {seo_keywords, geo_suggestions}
    Store-->>User: 显示分析结果
```

### 3.3 SEO 分析优化流程

```mermaid
flowchart TB
    subgraph SEO分析优化
        START[开始] --> INPUT[输入内容]
        INPUT --> ANALYZE{SEO分析}
        
        ANALYZE -->|本地计算| LOCAL[关键词密度]
        ANALYZE -->|本地计算| STRUCTURE[文章结构]
        ANALYZE -->|本地计算| READABILITY[可读性]
        
        LOCAL --> RESULT_ANALYZE[分析结果]
        STRUCTURE --> RESULT_ANALYZE
        READABILITY --> RESULT_ANALYZE
        
        RESULT_ANALYZE --> SCORE[SEO评分]
        SCORE --> TIPS[改进建议]
        
        TIPS --> USER_CHOICE{用户选择}
        
        USER_CHOICE -->|优化| OPTIMIZE[AI内容优化]
        USER_CHOICE -->|保存| SAVE_HISTORY[保存历史]
        USER_CHOICE -->|导出| EXPORT[导出报告]
        
        OPTIMIZE -->|扣配额| QUOTA[检查配额]
        QUOTA -->|充足| OPTIMIZE_API[调用优化API]
        QUOTA -->|不足| WARN[提示升级]
        
        OPTIMIZE_API --> RESULT_OPT[优化结果]
        RESULT_OPT --> SAVE_HISTORY
        
        SAVE_HISTORY --> VIEW_HISTORY[查看历史]
        VIEW_HISTORY --> END[结束]
    end
```

### 3.4 GEO 分析流程

```mermaid
flowchart TB
    subgraph GEO生成式引擎优化
        A[输入内容] --> B[选择AI平台]
        B --> C["豆包"]
        B --> D["ChatGPT"]
        B --> E["Claude"]
        B --> F["Gemini"]
        B --> G["DeepSeek"]
        B --> H["Kimi"]
        B --> I["文心一言"]
        
        C --> J[多平台对比分析]
        D --> J
        E --> J
        F --> J
        G --> J
        H --> J
        I --> J
        
        J --> K[各平台评分]
        K --> L["适配度分析"]
        L --> M["改进建议"]
        
        M --> N[生成报告]
        N --> O["PDF报告"]
        N --> P["JSON报告"]
        
        O --> Q[下载报告]
        P --> R[查看详情]
        
        Q --> S[品牌监控]
        R --> S
    end
```

### 3.5 发布管理流程

```mermaid
flowchart TB
    subgraph 发布管理
        START[选择内容] --> SELECT{内容选择}
        
        SELECT -->|单个| SINGLE[单内容发布]
        SELECT -->|批量| BATCH[批量发布]
        
        SINGLE --> PLATFORMS[选择目标平台]
        BATCH --> PLATFORMS
        
        PLATFORMS --> P1[微信公众号]
        PLATFORMS --> P2[微博]
        PLATFORMS --> P3[知乎]
        PLATFORMS --> P4[...]
        
        P1 --> CONFIRM[确认发布]
        P2 --> CONFIRM
        P3 --> CONFIRM
        P4 --> CONFIRM
        
        CONFIRM --> PUBLISH[执行发布]
        
        PUBLISH --> LOOP{遍历平台}
        LOOP -->|平台1| PUB1[调用平台1 API]
        LOOP -->|平台2| PUB2[调用平台2 API]
        LOOP -->|平台3| PUB3[调用平台3 API]
        
        PUB1 --> R1{成功?}
        PUB2 --> R2{成功?}
        PUB3 --> R3{成功?}
        
        R1 -->|成功| MARK1[标记成功]
        R1 -->|失败| MARK1F[标记失败]
        R2 -->|成功| MARK2[标记成功]
        R2 -->|失败| MARK2F[标记失败]
        R3 -->|成功| MARK3[标记成功]
        R3 -->|失败| MARK3F[标记失败]
        
        MARK1 --> MERGE[汇总结果]
        MARK1F --> MERGE
        MARK2 --> MERGE
        MARK2F --> MERGE
        MARK3 --> MERGE
        MARK3F --> MERGE
        
        MERGE --> ALL_SUCCESS{全部成功?}
        ALL_SUCCESS -->|是| SUCCESS_MSG[显示成功]
        ALL_SUCCESS -->|否| PARTIAL_MSG[显示部分成功]
        
        SUCCESS_MSG --> END[完成]
        PARTIAL_MSG --> RETRY[可重试失败项]
        RETRY --> END
    end
```

### 3.6 工作流状态机

```mermaid
stateDiagram-v2
    [*] --> Idle: 系统启动
    
    Idle --> Collecting: 开始采集
    Collecting --> Collected: 采集完成
    Collected --> Generating: 开始生成
    Generating --> Generated: 生成完成
    Generated --> Editing: 用户编辑
    Editing --> Generated: 保存修改
    Generated --> Optimizing: 开始优化
    Optimizing --> Optimized: 优化完成
    Optimized --> Publishing: 开始发布
    Publishing --> Published: 发布完成
    
    Generated --> Publishing: 直接发布
    Collecting --> Idle: 取消采集
    Generating --> Idle: 取消生成
    Publishing --> Published: 部分成功
    
    Published --> [*]: 流程结束
    Idle --> [*]: 流程取消
```

---

## 4. 模块依赖关系

### 4.1 前端模块依赖图

```mermaid
graph TB
    subgraph 视图层
        DASHBOARD["views/Dashboard"]
        CREATION["views/CreationCenter"]
        CONTENT_LIB["views/ContentLibrary"]
        WORKSPACE["views/Workspace"]
        SEO["views/SEO/*"]
        GEO["views/GEO/*"]
        SETTINGS["views/Settings"]
    end
    
    subgraph 组合式函数
        AI_GEN["useAIGeneration"]
        PUBLISH["usePublishing"]
        DATA_COL["useDataCollection"]
        HOT_TOPICS["useHotTopics"]
    end
    
    subgraph 状态管理
        WF_STORE["useWorkflowStore"]
        SEO_STORE["useSeoStore"]
        GEO_STORE["useGeoStore"]
        HT_STORE["useHotTopicsStore"]
        USER_STORE["useUserStore"]
        AUTH_STORE["useAuthStore"]
    end
    
    subgraph API层
        API_CLIENT["api/client.ts"]
        SEO_API["api/modules/seo.ts"]
        GEO_API["api/modules/geo.ts"]
        CONTENT_API["api/modules/content.ts"]
        AI_API["api/modules/ai.ts"]
        PUBLISH_API["api/modules/publishing.ts"]
        TRENDING_API["api/modules/trending.ts"]
    end
    
    subgraph 工具层
        REQUEST["utils/request.ts"]
        ERROR["utils/error-handler.ts"]
        LOGGER["utils/logger.ts"]
        VALIDATE["utils/validation.ts"]
    end
    
    DASHBOARD --> WF_STORE
    CREATION --> AI_GEN
    CREATION --> PUBLISH
    CREATION --> DATA_COL
    CREATION --> WF_STORE
    
    SEO --> SEO_STORE
    GEO --> GEO_STORE
    
    AI_GEN --> API_CLIENT
    PUBLISH --> API_CLIENT
    DATA_COL --> API_CLIENT
    HOT_TOPICS --> HT_STORE
    
    WF_STORE --> SEO_STORE
    WF_STORE --> HT_STORE
    
    SEO_STORE --> SEO_API
    GEO_STORE --> GEO_API
    HT_STORE --> TRENDING_API
    
    SEO_API --> REQUEST
    GEO_API --> REQUEST
    CONTENT_API --> REQUEST
    AI_API --> REQUEST
    PUBLISH_API --> REQUEST
    TRENDING_API --> REQUEST
    
    REQUEST --> ERROR
    REQUEST --> LOGGER
    API_CLIENT --> ERROR
    API_CLIENT --> LOGGER
```

### 4.2 Store 依赖关系

```mermaid
graph TB
    WORKFLOW_STORE["workflow.ts"]
    SELECTION_STORE["selection.ts"]
    EVENT_BUS_STORE["eventBus.ts"]
    HOT_TOPICS_STORE["hotTopics.ts"]
    SEO_STORE["seo.ts"]
    GEO_STORE["geo.ts"]
    USER_STORE["user.ts"]
    AUTH_STORE["auth.ts"]
    APP_STORE["app.ts"]
    RANK_STORE["rankTracking.ts"]
    
    WORKFLOW_STORE --> SELECTION_STORE
    WORKFLOW_STORE --> EVENT_BUS_STORE
    
    HOT_TOPICS_STORE --> EVENT_BUS_STORE
    SEO_STORE --> EVENT_BUS_STORE
    GEO_STORE --> EVENT_BUS_STORE
    
    USER_STORE --> AUTH_STORE
    AUTH_STORE --> API["api/*"]
```

---

## 5. 完整测试方案

### 5.1 测试策略概览

```mermaid
graph TB
    subgraph 测试金字塔
        E2E["E2E测试<br/>Playwright<br/>端到端流程"]
        INTEGRATION["集成测试<br/>Vitest<br/>组件交互"]
        UNIT["单元测试<br/>Vitest<br/>函数/Store"]
    end
    
    subgraph 测试范围
        COVERAGE["覆盖率目标"]
        PERFORMANCE["性能测试"]
        ACCESSIBILITY["可访问性测试"]
    end
    
    E2E --> COVERAGE
    INTEGRATION --> COVERAGE
    UNIT --> COVERAGE
    
    COVERAGE --> GOAL[目标: 80%+]
```

### 5.2 测试文件结构

```
frontend/src/
├── test/
│   ├── setup.ts                 # 测试全局配置
│   ├── smoke.spec.ts            # 冒烟测试
│   ├── workflow.spec.ts        # 工作流测试
│   └── hotTopics.spec.ts        # 热点话题测试
├── views/
│   └── CreationCenter/
│       └── components/
│           └── topic-content-workflow.spec.ts  # 话题内容工作流
└── utils/
    └── *.test.ts                # 工具函数测试
```

### 5.3 测试配置

```typescript
// vitest.config.ts
export default mergeConfig(
  viteConfig,
  defineConfig({
    test: {
      environment: 'jsdom',        // DOM 环境
      globals: true,               // 全局测试函数
      setupFiles: './src/test/setup.ts',
      exclude: ['e2e/**', 'node_modules/**'],
      coverage: {
        provider: 'v8',
        reporter: ['text', 'json', 'html'],
        exclude: [
          'node_modules/**',
          '**/*.d.ts',
          '**/*.config.*',
          '**/dist/**',
        ],
      },
    },
  }),
)
```

### 5.4 测试场景矩阵

| 模块 | 功能点 | 测试类型 | 测试工具 | 优先级 |
|------|--------|----------|----------|--------|
| **工作流** | 标签页切换 | 单元 | Vitest | P0 |
| **工作流** | 数据跨标签传递 | 单元 | Vitest | P0 |
| **工作流** | 状态持久化 | 单元 | Vitest | P1 |
| **工作流** | 工作流引导 | 单元 | Vitest | P1 |
| **热点话题** | 数据获取 | 单元 | Vitest | P0 |
| **热点话题** | 缓存策略 | 单元 | Vitest | P0 |
| **热点话题** | 降级处理 | 单元 | Vitest | P0 |
| **热点话题** | AI分析 | 单元 | Vitest | P1 |
| **SEO** | 内容分析 | 单元 | Vitest | P1 |
| **SEO** | 内容优化 | 单元 | Vitest | P1 |
| **SEO** | 配额管理 | 单元 | Vitest | P1 |
| **GEO** | 平台分析 | 单元 | Vitest | P1 |
| **GEO** | 多平台对比 | 单元 | Vitest | P1 |
| **GEO** | 品牌监控 | 单元 | Vitest | P2 |
| **发布** | 单平台发布 | 集成 | Vitest | P0 |
| **发布** | 多平台发布 | 集成 | Vitest | P1 |
| **发布** | 发布重试 | 单元 | Vitest | P1 |
| **创作中心** | 完整流程 | E2E | Playwright | P0 |
| **Dashboard** | 页面加载 | E2E | Playwright | P1 |
| **SEO** | 完整流程 | E2E | Playwright | P1 |

---

## 6. 测试用例矩阵

### 6.1 工作流 Store 测试用例

| 用例ID | 描述 | 前置条件 | 测试步骤 | 预期结果 | 优先级 |
|--------|------|----------|----------|----------|--------|
| WF-001 | 标签页切换 | 无 | 调用 switchTab('generation') | currentTab 变为 'generation' | P0 |
| WF-002 | 数据传递到生成 | 采集数据已选择 | 调用 passDataToGeneration([1,2]) | selectedCollectionIds 设置为 [1,2]，切换到 generation | P0 |
| WF-003 | 数据传递到发布 | 生成内容已选择 | 调用 passContentToPublishing(123) | selectedGenerationId 设置为 123，切换到 publishing | P0 |
| WF-004 | 步骤完成标记 | 无 | 调用 markStepCompleted('collection') | lastCompletedStep = 'collection'，completedSteps 包含 'collection' | P1 |
| WF-005 | 工作流状态持久化 | 工作流进行中 | 调用 persistWorkflowState() | localStorage 保存工作流状态 | P1 |
| WF-006 | 工作流状态恢复 | localStorage 有数据 | 调用 restoreWorkflowState() | 工作流状态从 localStorage 恢复 | P1 |
| WF-007 | 快捷操作注册 | 无 | 调用 setQuickActions([{id: 'test'}]) | quickActions 设置为 [{id: 'test'}] | P2 |
| WF-008 | 事件广播 | 无 | 调用 broadcastDataChange('test', data) | 订阅者收到事件 | P2 |

### 6.2 热点话题 Store 测试用例

| 用例ID | 描述 | 前置条件 | 测试步骤 | 预期结果 | 优先级 |
|--------|------|----------|----------|----------|--------|
| HT-001 | 实时数据获取 | API正常 | 调用 fetchTopics() | status = 'live', dataSource = 'rsshub' | P0 |
| HT-002 | 缓存读取 | 缓存存在且未过期 | 调用 fetchTopics() | 从 localStorage 读取数据 | P0 |
| HT-003 | 缓存过期降级 | 缓存过期，API失败 | 调用 fetchTopics(true) | status = 'degraded', 保留过期数据 | P0 |
| HT-004 | 无数据模拟 | API失败，无缓存 | 调用 fetchTopics(true) | status = 'mock', 生成模拟数据 | P0 |
| HT-005 | 话题AI分析 | 有话题数据 | 调用 analyzeTopic(topic) | analysisStatus 变化，设置分析结果 | P1 |
| HT-006 | 分析失败处理 | API不可用 | 调用 analyzeTopic(topic) | topics 保留，analysisStatus = 'unavailable' | P1 |
| HT-007 | 平台过滤 | 有话题数据 | 调用 filterByPlatform('weibo') | 只返回微博话题 | P2 |
| HT-008 | 话题预加载 | 无 | 调用 preload() | 静默加载话题到缓存 | P2 |

### 6.3 SEO Store 测试用例

| 用例ID | 描述 | 前置条件 | 测试步骤 | 预期结果 | 优先级 |
|--------|------|----------|----------|----------|--------|
| SEO-001 | 内容分析 | 有内容 | 调用 runAnalyze({content: '...'}) | analyzeResult 设置，loadingAnalyze = false | P0 |
| SEO-002 | 内容优化 | 有内容 | 调用 runOptimize({content: '...'}) | optimizeResult 设置，调用 fetchQuota() | P0 |
| SEO-003 | 配额获取 | 无 | 调用 fetchQuota() | quota 设置，loadingQuota = false | P1 |
| SEO-004 | 配额不足处理 | 配额为0 | 调用 runOptimize() | 403错误，显示警告消息 | P1 |
| SEO-005 | 优化历史获取 | 无 | 调用 fetchHistory() | history 列表更新 | P1 |
| SEO-006 | 历史详情获取 | 有历史ID | 调用 fetchHistoryDetail(1) | historyDetail 设置 | P2 |
| SEO-007 | 历史删除 | 有历史记录 | 调用 deleteHistoryById(1) | 确认后删除，本地列表更新 | P2 |

### 6.4 GEO Store 测试用例

| 用例ID | 描述 | 前置条件 | 测试步骤 | 预期结果 | 优先级 |
|--------|------|----------|----------|----------|--------|
| GEO-001 | 平台列表获取 | 无 | 调用 fetchPlatforms() | platforms 列表填充 | P0 |
| GEO-002 | 内容分析 | 有内容 | 调用 runAnalyze({content: '...'}) | analyzeResult 设置 | P0 |
| GEO-003 | 多平台对比 | 有内容 | 调用 runCompare(content, ['chatgpt', 'claude']) | compareResults 多平台评分 | P1 |
| GEO-004 | 平台切换 | 有平台列表 | 调用 togglePlatform('kimi') | selectedPlatforms 更新 | P1 |
| GEO-005 | PDF报告生成 | 有内容 | 调用 generatePdfReport({...}) | 触发下载 | P2 |
| GEO-006 | 品牌监控列表 | 无 | 调用 fetchMonitoredBrands() | monitoredBrands 列表 | P2 |
| GEO-007 | 品牌提及获取 | 有品牌名 | 调用 fetchBrandMentions('xxx') | currentBrandMentions 列表 | P2 |
| GEO-008 | 品牌提及添加 | 无 | 调用 addBrandMention({...}) | 新记录添加到列表 | P2 |

### 6.5 发布模块测试用例

| 用例ID | 描述 | 前置条件 | 测试步骤 | 预期结果 | 优先级 |
|--------|------|----------|----------|----------|--------|
| PUB-001 | 单平台发布 | 有内容和平台 | 调用 publishContent() | 发布进度更新，成功消息 | P0 |
| PUB-002 | 多平台发布 | 有内容和多平台 | 调用 publishContent() | 各平台独立进度，部分成功提示 | P1 |
| PUB-003 | 发布失败处理 | API失败 | 调用 publishContent() | 失败平台标记，不阻塞其他 | P1 |
| PUB-004 | 发布重试 | 有失败记录 | 调用 retryPublish(record) | 重新设置表单并发布 | P1 |
| PUB-005 | 发布记录删除 | 有历史记录 | 调用 deleteRecord(record) | 确认后从列表移除 | P2 |
| PUB-006 | 发布统计获取 | 无 | 调用 loadInitialData() | stats.todayPublished 等更新 | P2 |
| PUB-007 | 发布历史刷新 | 无 | 调用 refreshHistory() | historyData 更新 | P2 |

### 6.6 AI生成模块测试用例

| 用例ID | 描述 | 前置条件 | 测试步骤 | 预期结果 | 优先级 |
|--------|------|----------|----------|----------|--------|
| AI-001 | 内容生成 | 有数据源 | 调用 generateContent() | generating 状态变化，生成内容 | P0 |
| AI-002 | 数据源刷新 | 无 | 调用 refreshDataSources() | availableDataSources 更新 | P0 |
| AI-003 | 历史记录刷新 | 无 | 调用 refreshHistory() | historyData 更新 | P1 |
| AI-004 | 内容优化 | 有生成内容 | 调用 optimizeContent() | qualityScore 和 seoScore 提升 | P1 |
| AI-005 | 内容保存 | 有生成内容 | 调用 saveContent() | 添加到 historyData | P2 |
| AI-006 | 内容复制 | 有生成内容 | 调用 copyContent() | 复制到剪贴板 | P2 |
| AI-007 | 表单重置 | 有表单数据 | 调用 resetForm() | generateForm 恢复默认值 | P2 |

### 6.7 端到端测试用例

| 用例ID | 描述 | 测试路径 | 预期结果 | 优先级 |
|--------|------|----------|----------|--------|
| E2E-001 | 完整创作流程 | 登录 → 采集 → 生成 → 发布 | 内容成功发布到平台 | P0 |
| E2E-002 | 登录流程 | 未登录 → 登录页 → 登录 → 首页 | 成功跳转首页 | P0 |
| E2E-003 | SEO分析流程 | 仪表盘 → SEO分析 → 输入内容 → 分析 | 显示分析结果 | P1 |
| E2E-004 | GEO多平台对比 | GEO → 对比分析 → 选择平台 → 对比 | 显示多平台评分 | P1 |
| E2E-005 | 内容库浏览 | 内容库 → 筛选 → 分页 | 正确显示内容列表 | P2 |
| E2E-006 | 设置保存 | 设置 → 修改配置 → 保存 | 配置持久化 | P2 |

---

## 附录

### A. 测试运行命令

```bash
# 运行所有测试
npm test

# 运行带覆盖率
npm test -- --coverage

# 运行特定文件
npm test -- workflow.spec.ts

# 运行 E2E 测试
npx playwright test

# 运行类型检查
npm run typecheck

# 运行 lint
npm run lint:ci
```

### B. Mock 策略

```typescript
// 统一 API Mock
vi.mock("@/api", () => ({
  default: {
    trending: {
      getTopics: vi.fn(),
      refresh: vi.fn(),
      analyze: vi.fn()
    },
    seo: {
      analyze: vi.fn(),
      optimize: vi.fn(),
      getQuota: vi.fn()
    },
    geo: {
      analyze: vi.fn(),
      compare: vi.fn()
    },
    publishing: {
      publish: vi.fn(),
      getList: vi.fn()
    }
  }
}))
```

### C. 测试数据构建

```typescript
// 模拟话题数据
const mockTopic = {
  id: "1",
  title: "测试话题",
  platform: "weibo",
  heatIndex: 1000,
  trend: "up" as const,
  url: "https://example.com/topic/1",
  rank: 1
}

// 模拟生成内容
const mockGeneratedContent = {
  title: "测试标题",
  content: "<p>测试内容</p>",
  wordCount: 100,
  qualityScore: 85,
  seoScore: 78,
  tags: ["测试", "标签"]
}
```

---

*文档结束*
