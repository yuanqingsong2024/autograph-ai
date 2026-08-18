# API 契约同步方案评估

> 本文档评估前后端 API 类型同步的各种方案，并给出推荐实施路径。

## 一、当前状态

### 1.1 后端 FastAPI 现状

| 方面 | 状态 | 说明 |
|------|------|------|
| 请求模型 | ✅ Pydantic | 大部分端点使用 `BaseModel` |
| 响应模型 | ✅ Pydantic | 使用 `response_model` 装饰器 |
| OpenAPI 自动生成 | ✅ 支持 | FastAPI 内置 `/docs` 和 `/openapi.json` |
| 版本化 | ❌ 缺失 | 无 API 版本控制 |

### 1.2 前端 API 模块现状

```
frontend/src/api/
├── client.ts              # Axios 实例 + 拦截器
├── index.ts               # API 聚合层
└── modules/
    ├── ai.ts             # ✅ 有类型定义
    ├── content.ts        # ✅ 有类型定义
    ├── dataCollection.ts  # ✅ 有类型定义
    ├── seo.ts           # ✅ 有类型定义
    ├── geo.ts           # ✅ 有类型定义
    ├── rankTracking.ts   # ✅ 有类型定义
    ├── seoApiConfig.ts   # ⚠️ 部分类型
    └── system.ts        # ✅ 有类型定义
```

### 1.3 类型同步问题

| 问题 | 影响 | 示例 |
|------|------|------|
| 后端改 Pydantic 模型 | 前端类型过期 | 添加字段后前端不知道 |
| 响应结构变化 | 运行时错误 | `res.data.xxx` 找不到 |
| 枚举值变更 | 类型不安全 | `status: 'active' | 'pending'` 变化 |

---

## 二、方案对比

### 2.1 方案矩阵

| 方案 | 工作量 | 类型安全 | 运行时开销 | 推荐度 |
|------|--------|----------|------------|---------|
| **OpenAPI 生成** | 中 | 编译时 | 无 | ⭐⭐⭐⭐⭐ |
| tRPC | 高 | 编译时 | 无 | ⭐⭐⭐ |
| Zod 运行时验证 | 低 | 运行时 | 中 | ⭐⭐⭐ |
| 手动同步 | 低 | 无 | 无 | ⭐ |

### 2.2 OpenAPI 自动生成 (推荐)

**优点**：
- FastAPI 自动生成 OpenAPI schema
- 多种工具可以从 OpenAPI 生成 TypeScript 类型
- 零运行时开销
- 与现有架构兼容

**缺点**：
- 需要配置和 CI 集成
- 部分复杂类型需要额外处理

**工具选择**：
- `openapi-typescript` - 轻量、活跃维护
- `@openapitools/openapi-generator-cli` - 功能全面

### 2.3 tRPC

**优点**：
- 端到端类型安全
- 无需代码生成

**缺点**：
- 需要重构 API 层为 tRPC 风格
- 与现有 FastAPI 架构不兼容
- 迁移成本高

**结论**：不适合当前项目

### 2.4 Zod 运行时验证

**优点**：
- 渐进式采用
- 运行时类型检查

**缺点**：
- 只能捕获运行时错误
- 需要在前端重复定义类型

**结论**：作为补充工具，不作为主要方案

---

## 三、推荐方案：OpenAPI 自动生成

### 3.1 实施步骤

#### 步骤 1：验证 OpenAPI schema 生成

```bash
# 启动后端（开发模式）
cd backend
uvicorn main:app --reload --port 8888

# 获取 OpenAPI schema
curl http://localhost:8888/openapi.json | jq '.components.schemas | keys'
```

#### 步骤 2：安装类型生成工具

```bash
cd frontend
npm install -D openapi-typescript
```

#### 步骤 3：生成类型

```bash
# 生成类型到指定目录
npx openapi-typescript http://localhost:8888/openapi.json \
  -o src/api/generated/types.ts
```

#### 步骤 4：配置 package.json scripts

```json
{
  "scripts": {
    "generate:api-types": "openapi-typescript http://localhost:8888/openapi.json -o src/api/generated/types.ts",
    "generate:api-types:local": "openapi-typescript http://localhost:8000/openapi.json -o src/api/generated/types.ts"
  }
}
```

#### 步骤 5：集成到 CI

```yaml
# .github/workflows/ci.yml
- name: Generate API types
  run: |
    cd backend && uvicorn main:app &
    BACKEND_PID=$!
    sleep 5
    cd frontend && npm run generate:api-types
    kill $BACKEND_PID
```

---

## 四、API 模块命名规范

### 4.1 当前命名不一致问题

| 后端 Pydantic 模型 | 前端 API 函数 | 建议统一 |
|--------------------|---------------|----------|
| `ContentRequest` | `createContent` | `ContentCreateRequest` |
| `UserProfile` | `getUserProfile` | 保持一致 |
| `SEOScore` | `calculateSEO` | `SEOScoreResponse` |

### 4.2 命名规范

```
# 请求类型
{Resource}{Action}Request
例：ContentCreateRequest, UserUpdateRequest

# 响应类型
{Resource}{Action}Response
例：ContentCreateResponse, SEOAnalyzeResponse

# 列表响应
{Resource}ListResponse
例：ContentListResponse, UserListResponse
```

---

## 五、迁移计划

### 5.1 Phase 1：基础设施 (1 天)

- [ ] 验证 OpenAPI schema 生成
- [ ] 安装 `openapi-typescript`
- [ ] 生成基础类型到 `src/api/generated/`
- [ ] 配置 `generate:api-types` npm script

### 5.2 Phase 2：试点模块 (2 天)

选择 1-2 个核心 API 模块进行试点：

- [ ] `seo.ts` - SEO 分析 API
- [ ] `content.ts` - 内容管理 API

验证：
```typescript
// 之前
const res = await api.seo.analyze({ content, keywords })
const score = res.data.score  // any 类型

// 之后
import type { SEOAnalyzeResponse } from '@/api/generated/types'
const res = await api.seo.analyze({ content, keywords }) as SEOAnalyzeResponse
const score = res.score  // 正确类型
```

### 5.3 Phase 3：全面推广 (1 周)

- [ ] 覆盖所有 API 模块
- [ ] 更新 API 函数签名
- [ ] 移除手写的类型定义（可选）

### 5.4 Phase 4：CI 集成 (1 天)

- [ ] 添加类型生成到 CI pipeline
- [ ] 设置类型检查为 PR 阻断项
- [ ] 文档更新

---

## 六、PoC 验证

### 6.1 快速验证命令

```bash
# 1. 启动后端
cd backend && uvicorn main:app --reload --port 8888 &

# 2. 生成类型（需要单独启动后端）
cd frontend
npx openapi-typescript http://localhost:8888/openapi.json \
  -o src/api/generated/types.ts

# 3. 检查生成的文件
cat src/api/generated/types.ts | head -100
```

### 6.2 预期输出示例

```typescript
// src/api/generated/types.ts
export interface SEOAnalyzeRequest {
  content: string;
  title?: string;
  keywords?: string[];
}

export interface SEOAnalyzeResponse {
  overall_score: number;
  seo: {
    score: number;
    suggestions: Array<{
      type: string;
      message: string;
    }>;
  };
}
```

---

## 七、注意事项

### 7.1 OpenAPI 限制

以下情况需要手动处理：

| 场景 | 解决方案 |
|------|----------|
| 嵌套泛型 | 使用 `additionalProperties` 或手动类型 |
| 文件上传 | `multipart/form-data` 类型 |
| 自定义序列化 | 自定义类型守卫 |
| 循环引用 | 使用 `$ref` 或展平 |

### 7.2 缓存问题

OpenAPI schema 可能被缓存。解决方案：

```typescript
// 在 API 请求中添加时间戳
const fetchWithCache = async () => {
  const response = await fetch(`/openapi.json?t=${Date.now()}`);
  // 处理缓存...
};
```

---

## 八、参考资源

- [openapi-typescript](https://openapi-ts.pages.dev/)
- [FastAPI OpenAPI 生成](https://fastapi.tiangolo.com/features/openapi/)
- [TypeScript 泛型指南](https://www.typescriptlang.org/docs/handbook/2/generics.html)

---

**最后更新**：2026-08-06
