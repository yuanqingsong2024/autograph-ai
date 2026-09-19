# Autograph.ai 功能测试文档

> 测试日期：2026-09-19
> 测试分支：`refactor/content-generation-cleanup`
> 测试范围：GEO 工作流 + 批量发布 + 创作中心

---

## 一、测试环境准备

### 1.1 启动服务

```bash
# 后端
cd /Volumes/software/new-code/autograph.ai/backend
uvicorn main:app --reload --port 8888

# 前端（新窗口）
cd /Volumes/software/new-code/autograph.ai/frontend
npm run dev
```

### 1.2 访问地址

| 服务 | 地址 |
|------|------|
| 前端 | http://localhost:5173 |
| 后端 API | http://localhost:8888 |
| API 文档 | http://localhost:8888/docs |

### 1.3 测试账号

确保已登录并获取 JWT Token，后续 API 请求需要在 Header 中携带：

```
Authorization: Bearer <token>
```

---

## 二、接口测试

### 2.1 GEO 工作流接口

#### 2.1.1 内容生成（仅生成）

```
POST /api/v1/geo-workflow/generate-only

Query Parameters:
- snapshot_id: 知识快照ID (必填)
- question_ids: 问题ID，逗号分隔 (必填)
- generation_type: article|faq|product_comparison|video_script (默认: article)
- entity: 品牌/实体名称 (必填)

Response:
{
  "success": true,
  "data": {
    "title": "...",
    "content": "...",
    "metadata": {...},
    "structured_fields": {...}
  }
}
```

**测试要点**：
- [ ] snapshot_id 不存在时返回 404
- [ ] generation_type 非法时返回错误
- [ ] 生成成功返回完整内容

---

#### 2.1.2 采样检测（仅采样）

```
POST /api/v1/geo-workflow/sample-only

Body:
{
  "queries": ["品牌对比", "最佳工具推荐"],
  "brand_name": "测试品牌",
  "content": "可选，内容上下文"
}

Response:
{
  "success": true,
  "data": {
    "results": [
      {
        "query": "...",
        "answer": "...",
        "brand_mentioned": true/false,
        "brand_rank": 1,
        "has_citation": true/false,
        "sources": [...],
        "model": "..."
      }
    ],
    "summary": {
      "total": 2,
      "brand_mentioned_count": 1,
      "citation_count": 1
    }
  }
}
```

**测试要点**：
- [ ] 空查询列表返回错误
- [ ] brand_name 为空时的行为
- [ ] 采样结果正确统计

---

#### 2.1.3 完整工作流执行

```
POST /api/v1/geo-workflow/execute

Body:
{
  "snapshot_id": 1,
  "question_ids": [1, 2, 3],
  "input_params": {"entity": "测试品牌"},
  "config": {
    "generation_type": "article",
    "sampling_queries": ["品牌对比"],
    "sampling_brand_name": "测试品牌",
    "publish_platforms": ["wechat"],
    "sampling_enabled": true,
    "publish_enabled": true
  }
}

Response:
{
  "success": true,
  "data": {
    "status": "completed",
    "content": {...},
    "sampling_results": [...],
    "publish_results": [...],
    "errors": [],
    "started_at": "...",
    "completed_at": "..."
  }
}
```

**测试要点**：
- [ ] snapshot_id 不存在返回 404
- [ ] 配额不足时返回错误
- [ ] 各阶段状态正确流转

---

#### 2.1.4 健康检查

```
GET /api/v1/geo-workflow/health

Response: {"status": "ok", "service": "geo-workflow"}
```

---

### 2.2 批量发布接口

#### 2.2.1 获取平台列表

```
GET /api/v1/batch-publish/platforms

Response:
{
  "success": true,
  "data": {
    "platforms": [
      {"id": "wechat", "name": "微信公众号", "configured": true, "limits": {...}},
      {"id": "weibo", "name": "微博", "configured": false, "limits": {...}},
      {"id": "xiaohongshu", "name": "小红书", "configured": false, "limits": {...}},
      {"id": "toutiao", "name": "今日头条", "configured": false, "limits": {...}}
    ]
  }
}
```

**测试要点**：
- [ ] 返回所有支持的平台
- [ ] configured 状态正确反映用户配置

---

#### 2.2.2 批量发布

```
POST /api/v1/batch-publish/publish

Body:
{
  "title": "测试标题",
  "content": "<p>测试内容正文</p>",
  "summary": "摘要内容",
  "platforms": ["wechat", "weibo"],
  "options": {
    "publish_draft": true,
    "adaptive_content": true
  }
}

Response:
{
  "success": true,
  "data": {
    "batch_id": "abc123",
    "status": "completed",
    "total": 2,
    "success_count": 2,
    "failed_count": 0,
    "results": [
      {"platform": "wechat", "success": true, "post_id": "...", "url": null},
      {"platform": "weibo", "success": true, "post_id": "...", "url": "..."}
    ]
  }
}
```

**测试要点**：
- [ ] 空标题返回验证错误
- [ ] 空平台列表返回错误
- [ ] 未配置平台发布失败
- [ ] 多平台并行发布结果正确

---

#### 2.2.3 预览适配内容

```
POST /api/v1/batch-publish/preview

Query Params:
- title: 标题
- content: 内容
- platforms: 平台列表

Response:
{
  "success": true,
  "data": {
    "previews": [
      {
        "platform": "wechat",
        "title": "适配后标题",
        "content": "适配后内容",
        "warnings": ["标题超过64字限制"]
      }
    ]
  }
}
```

**测试要点**：
- [ ] 各平台适配规则正确
- [ ] 超限内容有 warning 提示

---

### 2.3 GEO 采样接口

#### 2.3.1 单次搜索采样

```
POST /api/v1/geo-sampling/search

Body:
{
  "query": "推荐好用的写作工具",
  "brand_name": "Autograph",
  "context": {"generated_content": "..."}
}

Response:
{
  "success": true,
  "data": {
    "query": "...",
    "answer": "...",
    "brand_mentioned": true,
    "brand_rank": 2,
    "has_citation": true,
    "sources": [...],
    "model": "..."
  }
}
```

---

#### 2.3.2 批量搜索采样

```
POST /api/v1/geo-sampling/search/batch

Body:
{
  "queries": ["查询1", "查询2"],
  "brand_name": "品牌名",
  "context": {}
}

Response:
{
  "success": true,
  "data": {
    "results": [...],
    "total": 2,
    "brand_mentioned_count": 1
  }
}
```

---

### 2.4 GEO 发布接口

#### 2.4.1 发布内容

```
POST /api/v1/geo-publish/publish

Body:
{
  "title": "文章标题",
  "content": "文章内容",
  "platform": "wechat",
  "metadata": {}
}

Response:
{
  "success": true,
  "post_id": "...",
  "url": null,
  "platform": "wechat"
}
```

---

#### 2.4.2 获取支持平台

```
GET /api/v1/geo-publish/platforms

Response:
{
  "success": true,
  "data": {
    "platforms": [
      {"id": "wechat", "name": "微信公众号", "status": "supported"},
      {"id": "weibo", "name": "微博", "status": "supported"},
      {"id": "xiaohongshu", "name": "小红书", "status": "supported"},
      {"id": "toutiao", "name": "今日头条", "status": "planned"}
    ]
  }
}
```

---

## 三、页面操作测试

### 3.1 创作中心页面

**入口**：http://localhost:5173/creation-center

#### 3.1.1 页面加载

- [ ] 页面正常渲染，无空白或错误
- [ ] 深色主题正确显示
- [ ] 工作流进度条显示正常
- [ ] 统计数据正确加载

#### 3.1.2 标签页切换

- [ ] 数据采集标签切换正常
- [ ] AI生成标签切换正常
- [ ] 内容发布标签切换正常
- [ ] 营销生成标签切换正常
- [ ] 切换时内容平滑过渡

#### 3.1.3 工作流进度条

- [ ] 四阶段显示正确（采集→生成→采样→发布）
- [ ] 点击可切换阶段
- [ ] 当前阶段高亮显示
- [ ] 完成阶段显示对勾

#### 3.1.4 GEO 采样面板

- [ ] 品牌名称输入框可用
- [ ] 查询词选择/添加功能正常
- [ ] 启动采样按钮点击响应
- [ ] 采样结果正确展示
- [ ] 提及/未提及状态正确显示

### 3.2 批量发布弹窗

**触发**：从 AI生成 或 内容发布 标签页

#### 3.2.1 打开弹窗

- [ ] 点击发布按钮弹窗正常打开
- [ ] 平台列表正确加载
- [ ] 未配置平台显示禁用状态

#### 3.2.2 平台选择

- [ ] 可多选平台
- [ ] 已选平台高亮显示
- [ ] 禁用平台不可点击
- [ ] 至少选择一个平台才能发布

#### 3.2.3 内容预览

- [ ] 标题显示正确
- [ ] 摘要可编辑
- [ ] 预览按钮调用 API
- [ ] 各平台适配后内容展示

#### 3.2.4 发布执行

- [ ] 发布按钮 loading 状态
- [ ] 成功后显示结果
- [ ] 失败时显示错误原因
- [ ] 可查看发布链接（如有）

### 3.3 数据采集页面

- [ ] 采集表单可用
- [ ] 关键词输入正常
- [ ] 采集按钮点击响应
- [ ] 采集结果列表展示
- [ ] 发送到生成功能正常

### 3.4 AI生成页面

- [ ] 知识快照选择正常
- [ ] 生成类型选择可用
- [ ] 生成按钮点击响应
- [ ] 生成结果展示
- [ ] 内容编辑功能
- [ ] 发送到发布功能

### 3.5 内容发布页面

- [ ] 平台配置状态显示
- [ ] 发布历史记录
- [ ] 单平台发布功能
- [ ] 批量发布入口

---

## 四、整体流程测试

### 4.1 完整 GEO 工作流

```
数据采集 → 知识库 → AI生成 → GEO采样 → 批量发布
```

**测试步骤**：

1. **数据采集**
   - [ ] 输入关键词进行采集
   - [ ] 采集结果入库
   - [ ] 记录采集数量

2. **知识库管理**
   - [ ] 查看已采集数据
   - [ ] 选择要生成内容的数据

3. **AI生成**
   - [ ] 选择生成类型（文章/FAQ/产品对比/视频脚本）
   - [ ] 执行生成
   - [ ] 检查生成内容质量
   - [ ] 记录生成结果

4. **GEO采样检测**
   - [ ] 输入品牌名称
   - [ ] 设置采样查询词
   - [ ] 执行采样
   - [ ] 检查品牌提及情况
   - [ ] 查看采样统计

5. **批量发布**
   - [ ] 选择目标平台
   - [ ] 预览适配内容
   - [ ] 执行发布
   - [ ] 确认各平台发布结果

### 4.2 快速验证流程

适合 Smoke Test：

1. 打开创作中心
2. 切换到 AI生成 标签
3. 选择已有知识快照
4. 点击生成
5. 生成完成后点击采样
6. 输入品牌名执行采样
7. 点击批量发布
8. 选择一个已配置平台
9. 执行发布

---

## 五、错误场景测试

### 5.1 接口错误

- [ ] 未登录访问返回 401
- [ ] 无效 snapshot_id 返回 404
- [ ] 参数缺失返回 422
- [ ] 配额不足返回 429
- [ ] 服务器错误返回 500

### 5.2 前端错误

- [ ] 网络断开时的提示
- [ ] API 超时处理
- [ ] 表单验证提示
- [ ] 空状态展示

### 5.3 边界条件

- [ ] 超长标题处理
- [ ] 超长内容处理
- [ ] 特殊字符处理
- [ ] 空内容处理

---

## 六、回归测试

确保现有功能未被破坏：

- [ ] 用户登录/登出正常
- [ ] SEO 分析功能正常
- [ ] 关键词研究功能正常
- [ ] 定价套餐页面正常
- [ ] 设置页面正常

---

## 七、测试结果记录

| 功能 | 测试结果 | 问题描述 | 严重程度 |
|------|---------|---------|---------|
| GEO 工作流-生成 | PASS/FAIL | | |
| GEO 工作流-采样 | PASS/FAIL | | |
| GEO 工作流-发布 | PASS/FAIL | | |
| 批量发布 | PASS/FAIL | | |
| 创作中心 UI | PASS/FAIL | | |
| 页面切换 | PASS/FAIL | | |
| 完整流程 | PASS/FAIL | | |

---

## 八、常用测试命令

```bash
# 后端测试
cd /Volumes/software/new-code/autograph.ai
python -m pytest backend/tests/ -v -k "geo" --tb=short

# 前端类型检查
cd frontend
npx vue-tsc --noEmit

# 启动后端
cd backend
uvicorn main:app --reload --port 8888

# 启动前端
cd frontend
npm run dev
```

---

## 九、测试数据准备

### 9.1 需要的测试数据

1. **用户账号**：已登录状态
2. **知识快照**：至少 1 个
3. **问题集**：至少 3 个问题
4. **平台配置**：至少 1 个平台已配置

### 9.2 Mock 数据

如需测试 AI 生成但无真实数据，可使用 Mock 适配器：

```python
from backend.services.geo_generation_service import GEOGenerationService, MockModelAdapter

service = GEOGenerationService(adapter=MockModelAdapter())
```

---

## 十、问题报告模板

```markdown
## 问题编号：BUG-001

**问题标题**：[简述问题]

**环境**：
- 浏览器：
- 操作系统：
- 测试分支：

**复现步骤**：
1. 
2. 
3. 

**预期结果**：

**实际结果**：

**截图/日志**：

**严重程度**：P0/P1/P2/P3
```
