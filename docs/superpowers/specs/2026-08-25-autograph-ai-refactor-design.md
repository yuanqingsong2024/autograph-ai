# Autograph.ai 功能重构与扩展规格文档

**版本**: v2.0
**日期**: 2026-08-25
**状态**: 草稿

---

## 一、项目概述

### 1.1 背景

Autograph.ai 是一款智能内容生成与发布系统，当前存在以下问题：
- UI 设计不够统一，部分功能碎片化
- SEO、GEO、内容发布三者相互独立，缺乏串联
- 内容发布功能过于简单，缺少平台适配、AI 审核等能力
- 供应商模型配置界面复杂，不够直观

### 1.2 目标

1. **统一内容工作台**：整合手动输入、文件上传、SEO 分析、GEO 分析等多种内容来源
2. **智能发布流程**：支持平台提示词配置、AI 审核（三种模式）、内容变形、查封规避
3. **功能串联**：SEO↔GEO↔发布工作台无缝衔接，一键将分析结果导入发布流程
4. **简洁配置**：重新设计供应商模型配置，参考 LiteLLM 等成熟方案

---

## 二、系统架构

### 2.1 整体架构图

```
┌─────────────────────────────────────────────────────────────────┐
│                         前端 (Vue 3 + Element Plus)              │
├─────────────────────────────────────────────────────────────────┤
│  仪表盘 │ 内容工作台 │ SEO │ GEO │ 内容库 │ 设置 │ 用户 │ 消息 │
└─────────────────────────────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────┐
│                      后端 (FastAPI + SQLAlchemy)                 │
├─────────────────────────────────────────────────────────────────┤
│  AI服务层 │ SEO服务 │ GEO服务 │ 发布服务 │ 供应商管理 │ 存储服务 │
└─────────────────────────────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────┐
│                         数据层 (PostgreSQL + Redis)              │
└─────────────────────────────────────────────────────────────────┘
```

### 2.2 核心模块职责

| 模块 | 职责 |
|------|------|
| **AI 服务层** | 统一封装多供应商调用，支持智能路由 |
| **SEO 服务** | 内容分析、优化、关键词研究 |
| **GEO 服务** | 实体识别、引用分析、E-E-A-T 评估 |
| **发布服务** | 多平台适配、AI 审核、发布执行 |
| **供应商管理** | 供应商配置、模型管理、成本追踪 |
| **存储服务** | 文件上传、内容存储 |

---

## 三、导航结构重构

### 3.1 新导航结构

```
📊 仪表盘
   └── 概览 / 深入分析

🎯 内容工作台 (新核心入口)
   ├── 内容来源 (手动/文件/SEO导入/GEO导入)
   ├── 内容编辑与审核
   ├── 品牌配置
   ├── 平台提示词配置
   └── 发布执行

📈 SEO 分析
   ├── SEO 分析
   ├── SEO 优化
   ├── 关键词研究
   └── 竞争对手分析

🤖 GEO 分析
   ├── GEO 分析
   ├── GEO 优化
   ├── 品牌监控
   └── 引用追踪

📦 内容库
   └── 统一内容管理

⚙️ 系统设置
   ├── AI 供应商配置 (重构)
   ├── 平台配置
   ├── 品牌管理
   ├── API 密钥
   └── 系统配置

👤 个人资料
📬 消息中心
```

### 3.2 路由映射

| 新路由 | 组件 | 说明 |
|--------|------|------|
| `/dashboard` | Dashboard | 仪表盘 |
| `/workspace` | ContentWorkspace | **新内容工作台** |
| `/seo/analyze` | SEO/Analyze | SEO 分析 |
| `/seo/optimize` | SEO/Optimize | SEO 优化 |
| `/seo/keywords` | KeywordResearch | 关键词研究 |
| `/seo/competitor` | CompetitorAnalysis | 竞争对手分析 |
| `/geo/analyze` | GEO/GEOAnalyze | GEO 分析 |
| `/geo/optimize` | GEO/GEOOptimize | GEO 优化 |
| `/geo/monitor` | GEO/BrandMonitor | 品牌监控 |
| `/geo/citations` | GEO/CitationTracker | 引用追踪 |
| `/content-library` | ContentLibrary | 内容库 |
| `/settings/providers` | ProviderConfig | **重构后的供应商配置** |
| `/settings/brands` | BrandConfig | 品牌配置 |
| `/settings/platforms` | PlatformConfig | 平台配置 |
| `/settings/api-keys` | ApiKeys | API 密钥 |
| `/profile` | UserProfile | 个人资料 |
| `/messages` | Messages | 消息中心 |

---

## 四、内容工作台详细设计

### 4.1 功能概述

内容工作台是重构的核心，支持多种内容来源，通过统一流程完成内容生成、审核、适配和发布。

### 4.2 内容来源

| 来源类型 | 输入方式 | 处理流程 |
|----------|----------|----------|
| **手动输入** | 富文本编辑器 | 直接进入工作流 |
| **文件上传** | DOCX/PDF/TXT/MD | AI 提取关键信息 |
| **SEO 分析** | 一键导入 | 自动带入关键词、标题建议 |
| **GEO 分析** | 一键导入 | 自动带入优化建议、实体信息 |

**交互设计**：
- 顶部标签页切换来源类型
- 切换时保留已填内容
- SEO/GEO 导入显示「来源标记」

### 4.3 品牌配置

**配置层级**：

```
品牌 (Brand)
  ├── 品牌名称、Logo、口号
  ├── 品牌调性 (专业/活泼/简约/高端)
  ├── 目标受众
  └── 禁止词/敏感词列表

平台提示词 (Platform Prompt)
  ├── 风格指南
  │   ├── 语气 (正式/轻松/专业)
  │   ├── 句式 (长句/短句/混合)
  │   ├── emoji 使用规则
  │   └── 字数范围
  └── 结构模板
      ├── 标题格式
      ├── 正文分段
      └── 标签要求
```

### 4.4 AI 审核

三种审核模式：

| 模式 | 适用场景 | 检测内容 |
|------|----------|----------|
| **严格模式** 🔴 | 官方账号、企业品牌 | AI 痕迹、敏感词、品牌调性、原创性 |
| **标准模式** 🟡 | 常规运营 | AI 痕迹 + 基础敏感词 |
| **宽松模式** 🟢 | 个人账号、测试 | 仅高风险敏感词 |

**审核输出**：
- 风险评分 (0-100)
- 问题标注 (高亮显示)
- 一键修复建议

### 4.5 平台查封规避

| 策略 | 实现方式 |
|------|----------|
| **内容变形** | 句式重组、同义词替换、结构打乱 |
| **时间错峰** | 模拟真实发布时间间隔 |
| **差异化发布** | 各平台内容微调 |
| **原创标识** | 自动添加原创声明 |
| **内容指纹** | 生成唯一签名避免重复检测 |

---

## 五、供应商模型配置重构

### 5.1 数据模型

```python
# 供应商配置
class AIProvider(Base):
    id: int
    name: str                      # 显示名称
    provider_type: str              # openai | anthropic | google | azure | custom
    base_url: Optional[str]        # 自定义 API 地址
    api_key_encrypted: str         # 加密存储
    enabled: bool
    is_default: bool
    routing_strategy: str          # simple-shuffle | latency | cost
    fallback_enabled: bool
    max_retries: int = 3
    created_at: datetime
    updated_at: datetime

# 模型配置
class AIModel(Base):
    id: int
    provider_id: int
    name: str                       # 模型标识符 (如 gpt-4o)
    display_name: str               # 显示名称
    model_type: str                 # chat | embedding | image
    context_window: int            # 上下文窗口 tokens
    input_price: float             # 输入价格 per 1M tokens
    output_price: float            # 输出价格 per 1M tokens
    enabled: bool
    is_default: bool              # 供应商默认模型
    created_at: datetime
    updated_at: datetime

# 使用统计
class ProviderUsage(Base):
    id: int
    user_id: int
    provider_id: int
    model_id: int
    input_tokens: int
    output_tokens: int
    cost: float
    created_at: datetime
```

### 5.2 路由策略

| 策略 | 说明 | 适用场景 |
|------|------|----------|
| **轮询** (simple-shuffle) | 均匀分配请求 | 生产环境默认 ⭐ |
| **延迟优先** | 选择响应最快 | 实时交互场景 |
| **成本优先** | 选择最低成本 | 成本敏感场景 |
| **故障转移** | 主模型失败自动切换 | 高可用场景 |

### 5.3 UI 设计

#### 5.3.1 供应商卡片列表

```
┌─────────────────────────────────────────────────────────────┐
│  AI 供应商配置                                               │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐          │
│  │  🟢 OpenAI │  │ 🟡 Anthropic│  │ 🔵 Google   │          │
│  │   已启用    │  │   已启用     │  │   已禁用    │          │
│  │  [默认]     │  │             │  │             │          │
│  │  ¥8.20/月   │  │  ¥4.25/月   │  │  ¥0.00/月   │          │
│  └─────────────┘  └─────────────┘  └─────────────┘          │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐    │
│  │  + 添加自定义供应商                                    │    │
│  └─────────────────────────────────────────────────────┘    │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

#### 5.3.2 供应商详情配置

```
┌─────────────────────────────────────────────────────────────┐
│  OpenAI 配置                                               │
│  ─────────────────────────────────────────────────────────│
│                                                             │
│  基础配置                                                   │
│  ├─ API Key: [••••••••••••••••••••••••••••••••] [测试]   │
│  ├─ Base URL: [https://api.openai.com/v1]    (可选)        │
│  └─ 状态: ● 启用  ○ 禁用                                   │
│                                                             │
│  模型列表                                        [+ 添加模型] │
│  ┌─────────────────────────────────────────────────────┐  │
│  │ 模型          │ 状态      │ 上下文   │ 输入价  │ 输出 │  │
│  ├─────────────────────────────────────────────────────┤  │
│  │ gpt-4o       │ 默认 ✓    │ 128K    │ ¥15   │ ¥60  │  │
│  │ gpt-4-turbo  │ 可用      │ 128K    │ ¥30   │ ¥90  │  │
│  │ gpt-3.5-turbo│ 禁用      │ 16K     │ ¥0.5  │ ¥1.5 │  │
│  └─────────────────────────────────────────────────────┘  │
│                                                             │
│  路由策略                                                   │
│  (●) 轮询  (○) 延迟优先  (○) 成本优先                      │
│  ☑ 启用故障转移  最大重试: [3]                              │
│                                                             │
│                          [保存配置]  [取消]                  │
└─────────────────────────────────────────────────────────────┘
```

#### 5.3.3 成本监控面板

```
┌─────────────────────────────────────────────────────────────┐
│  本月消耗                                                    │
│  ─────────────────────────────────────────────────────────│
│                                                             │
│  ¥ 12.45 / ¥ 100.00                                        │
│  [████████████░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░] 12.5%  │
│                                                             │
│  按供应商分布:                                               │
│  OpenAI     ████████████░░░░░░░░░░░░  ¥8.20 (66%)        │
│  Anthropic  █████░░░░░░░░░░░░░░░░░░░░  ¥4.25 (34%)        │
│                                                             │
│  [查看详细报表]  [设置预算上限]  [重置计数器]                 │
└─────────────────────────────────────────────────────────────┘
```

---

## 六、SEO↔GEO↔发布工作流串联

### 6.1 串联流程图

```
┌─────────────────────────────────────────────────────────────────┐
│                                                                 │
│   SEO 分析 ──▶ 发现问题 ──────────────────┐                    │
│       │        (关键词密度低、标题弱)       │                    │
│       │                                   ▼                    │
│       │         ┌─────────────────────────────────┐            │
│       │         │         内容工作台               │            │
│       │         │  ┌───────────────────────────┐  │            │
│       │         │  │  内容来源: SEO 分析导入   │  │            │
│       │         │  │  • 关键词建议已加载      │  │            │
│       │         │  │  • 标题优化建议已加载    │  │            │
│       │         │  └───────────────────────────┘  │            │
│       │         │              │                    │            │
│       │         │              ▼                    │            │
│       │         │  ┌───────────────────────────┐  │            │
│       │         │  │  AI 审核 + 内容变形      │  │            │
│       │         │  └───────────────────────────┘  │            │
│       │         │              │                    │            │
│       │         │              ▼                    │            │
│       │         │  ┌───────────────────────────┐  │            │
│       │         │  │  多平台发布              │  │            │
│       │         │  │  (查封规避策略)          │  │            │
│       │         │  └───────────────────────────┘  │            │
│       │         └─────────────────────────────────┘            │
│       │                                                             │
│       │                                                             │
│   GEO 分析 ──▶ 发现机会 ──────────────────┐                    │
│       │        (缺少 FAQ、数据引用)       │                    │
│       │                                   ▼                    │
│       │         ┌─────────────────────────────────┐            │
│       │         │         内容工作台               │            │
│       │         │  ┌───────────────────────────┐  │            │
│       │         │  │  内容来源: GEO 分析导入   │  │            │
│       │         │  │  • 实体信息已加载        │  │            │
│       │         │  │  • 引用建议已加载        │  │            │
│       │         │  └───────────────────────────┘  │            │
│       │         └─────────────────────────────────┘            │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 6.2 交互设计

**SEO 分析页面**：

```
┌─────────────────────────────────────────────────────────────┐
│  SEO 内容分析                                               │
│  ─────────────────────────────────────────────────────────│
│                                                             │
│  [分析结果展示区]                                            │
│                                                             │
│                              ┌─────────────────────────┐   │
│                              │  📤 加入内容工作台       │   │
│                              │     一键将分析结果导入   │   │
│                              │     发布工作流           │   │
│                              └─────────────────────────┘   │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**GEO 分析页面**：

```
┌─────────────────────────────────────────────────────────────┐
│  GEO 内容分析                                               │
│  ─────────────────────────────────────────────────────────│
│                                                             │
│  [分析结果展示区]                                            │
│                                                             │
│                              ┌─────────────────────────┐   │
│                              │  📤 加入内容工作台       │   │
│                              │     一键将 GEO 优化建议  │   │
│                              │     导入发布工作流       │   │
│                              └─────────────────────────┘   │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**内容工作台**：

```
┌─────────────────────────────────────────────────────────────┐
│  内容工作台                                                │
│  ─────────────────────────────────────────────────────────│
│                                                             │
│  内容来源:                                                   │
│  [手动输入] [文件上传] [SEO导入] [GEO导入]                   │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │  📋 来源信息                                         │   │
│  │  ─────────────────────────────────────────────────│   │
│  │  类型: SEO 分析导入                                   │   │
│  │  导入时间: 2026-08-25 14:30                          │   │
│  │  ─────────────────────────────────────────────────│   │
│  │  建议加载:                                           │   │
│  │  ☑ 关键词建议                                       │   │
│  │  ☑ 标题优化建议                                     │   │
│  │  ☑ 可读性建议                                       │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  品牌: [请选择品牌 ▼]                                       │
│  审核模式: (🔴严格) (🟡标准) (🟢宽松)                        │
│                                                             │
│  发布平台: [微博] [知乎] [小红书] [抖音] [微信公众号]        │
│                                                             │
│  [开始处理]                                                  │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## 七、数据库模型变更

### 7.1 新增表

```sql
-- 品牌配置表
CREATE TABLE brands (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    name VARCHAR(100) NOT NULL,
    logo_url VARCHAR(500),
    slogan VARCHAR(200),
    tone VARCHAR(50),                    -- professional | casual | formal | premium
    target_audience TEXT,
    forbidden_words TEXT[],              -- 禁止词列表
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- 平台提示词配置表
CREATE TABLE platform_prompts (
    id SERIAL PRIMARY KEY,
    brand_id INTEGER REFERENCES brands(id),
    platform VARCHAR(50) NOT NULL,       -- weibo | zhihu | xiaohongshu | douyin | wechat
    style_guide JSONB,                   -- 风格指南
    structure_template JSONB,            -- 结构模板
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(brand_id, platform)
);

-- 内容工作台任务表
CREATE TABLE workspace_tasks (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    source_type VARCHAR(50) NOT NULL,    -- manual | file | seo | geo
    source_id VARCHAR(100),              -- 关联的分析记录ID
    brand_id INTEGER REFERENCES brands(id),
    content TEXT,
    status VARCHAR(50) DEFAULT 'pending', -- pending | processing | completed | failed
    audit_mode VARCHAR(20),               -- strict | standard | lenient
    audit_result JSONB,                   -- 审核结果
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- 供应商使用统计表
CREATE TABLE provider_usage (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    provider_id INTEGER NOT NULL REFERENCES ai_providers(id),
    model_id INTEGER NOT NULL REFERENCES ai_models(id),
    input_tokens INTEGER DEFAULT 0,
    output_tokens INTEGER DEFAULT 0,
    cost DECIMAL(10, 6) DEFAULT 0,
    created_at TIMESTAMP DEFAULT NOW()
);

-- 平台发布记录表 (扩展)
ALTER TABLE publish_records ADD COLUMN brand_id INTEGER REFERENCES brands(id);
ALTER TABLE publish_records ADD COLUMN audit_score INTEGER;
ALTER TABLE publish_records ADD COLUMN anti_duplicate_hash VARCHAR(64);
```

### 7.2 修改现有表

```sql
-- AI 供应商表新增字段
ALTER TABLE ai_providers ADD COLUMN routing_strategy VARCHAR(50) DEFAULT 'simple-shuffle';
ALTER TABLE ai_providers ADD COLUMN fallback_enabled BOOLEAN DEFAULT TRUE;
ALTER TABLE ai_providers ADD COLUMN max_retries INTEGER DEFAULT 3;

-- AI 模型表新增字段
ALTER TABLE ai_models ADD COLUMN context_window INTEGER DEFAULT 4096;
ALTER TABLE ai_models ADD COLUMN input_price DECIMAL(10, 6) DEFAULT 0;
ALTER TABLE ai_models ADD COLUMN output_price DECIMAL(10, 6) DEFAULT 0;
```

---

## 八、API 设计

### 8.1 内容工作台 API

```
POST   /api/v1/workspace/tasks              # 创建工作台任务
GET    /api/v1/workspace/tasks             # 获取任务列表
GET    /api/v1/workspace/tasks/{id}        # 获取任务详情
PUT    /api/v1/workspace/tasks/{id}        # 更新任务
DELETE /api/v1/workspace/tasks/{id}         # 删除任务
POST   /api/v1/workspace/tasks/{id}/audit  # 执行 AI 审核
POST   /api/v1/workspace/tasks/{id}/adapt  # 适配多平台
POST   /api/v1/workspace/tasks/{id}/publish # 发布到平台
```

### 8.2 品牌配置 API

```
GET    /api/v1/brands                        # 获取品牌列表
POST   /api/v1/brands                        # 创建品牌
GET    /api/v1/brands/{id}                   # 获取品牌详情
PUT    /api/v1/brands/{id}                    # 更新品牌
DELETE /api/v1/brands/{id}                    # 删除品牌
GET    /api/v1/brands/{id}/prompts            # 获取提示词配置
PUT    /api/v1/brands/{id}/prompts            # 更新提示词配置
```

### 8.3 供应商管理 API

```
GET    /api/v1/providers                     # 获取供应商列表
POST   /api/v1/providers                     # 创建供应商
GET    /api/v1/providers/{id}                # 获取供应商详情
PUT    /api/v1/providers/{id}                # 更新供应商
DELETE /api/v1/providers/{id}                 # 删除供应商
POST   /api/v1/providers/{id}/test            # 测试连接
GET    /api/v1/providers/{id}/models          # 获取模型列表
POST   /api/v1/providers/{id}/models          # 添加模型
PUT    /api/v1/providers/{id}/models/{mid}   # 更新模型
DELETE /api/v1/providers/{id}/models/{mid}    # 删除模型
POST   /api/v1/providers/{id}/models/discover # 自动发现模型
GET    /api/v1/providers/usage                # 获取使用统计
GET    /api/v1/providers/usage/daily          # 获取日统计
GET    /api/v1/providers/usage/monthly        # 获取月统计
```

---

## 九、实施计划

### 9.1 Phase 1: 供应商配置重构

| 任务 | 优先级 | 工作量 |
|------|--------|--------|
| 数据库模型变更 | P0 | 1天 |
| 后端 API 实现 | P0 | 2天 |
| 前端组件开发 | P0 | 3天 |
| 连接测试功能 | P1 | 1天 |
| 成本统计面板 | P1 | 1天 |

### 9.2 Phase 2: 内容工作台

| 任务 | 优先级 | 工作量 |
|------|--------|--------|
| 数据库模型变更 | P0 | 1天 |
| 品牌配置模块 | P0 | 2天 |
| 平台提示词配置 | P0 | 2天 |
| 内容工作台主界面 | P0 | 3天 |
| AI 审核功能 | P0 | 3天 |
| 多平台适配引擎 | P1 | 3天 |
| 发布执行功能 | P0 | 2天 |

### 9.3 Phase 3: SEO/GEO 串联

| 任务 | 优先级 | 工作量 |
|------|--------|--------|
| SEO 导入接口 | P0 | 1天 |
| GEO 导入接口 | P0 | 1天 |
| 工作台来源显示 | P0 | 1天 |
| 「加入工作台」按钮 | P0 | 1天 |

### 9.4 Phase 4: 高级功能

| 任务 | 优先级 | 工作量 |
|------|--------|--------|
| 查封规避策略 | P2 | 3天 |
| 内容指纹系统 | P2 | 2天 |
| 智能路由完善 | P2 | 2天 |

---

## 十、风险与依赖

### 10.1 技术风险

| 风险 | 影响 | 缓解措施 |
|------|------|----------|
| 多供应商兼容 | 高 | 使用 OpenAI 兼容接口封装 |
| AI 审核误报 | 中 | 提供宽松模式供用户选择 |
| 平台 API 变更 | 中 | 抽象平台适配层，便于扩展 |

### 10.2 依赖项

| 依赖 | 说明 |
|------|------|
| 数据库迁移 | 需要 Alembic 或 Flyway |
| AI API | 需要稳定的 API 密钥 |
| 存储服务 | MinIO 配置正确 |

---

## 附录

### A. 术语表

| 术语 | 说明 |
|------|------|
| GEO | Generative Engine Optimization，生成式引擎优化 |
| E-E-A-T | Experience, Expertise, Authoritativeness, Trustworthiness |
| 查封规避 | 避免内容被平台识别为批量/机器生成 |
| 内容指纹 | 内容唯一标识，用于去重检测 |

### B. 参考资料

- LiteLLM 文档: https://docs.litellm.ai
- Element Plus 组件库
- Vue 3 Composition API 最佳实践
