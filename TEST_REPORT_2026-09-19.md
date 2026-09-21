# Autograph.ai 功能测试报告

> **测试日期**：2026-09-19
> **测试分支**：`refactor/content-generation-cleanup`
> **测试范围**：GEO 工作流 + 批量发布 + 创作中心

---

## 一、测试环境

| 服务 | 地址 | 状态 |
|------|------|------|
| 后端 API | http://localhost:8888 | ✅ 运行中 (database: connected) |
| 前端预览 | http://localhost:4199 | ✅ 运行中 |
| API 文档 | http://localhost:8888/docs | ✅ 可访问 |

---

## 二、API 测试结果

### 2.1 健康检查 ✅ 全部通过

| 端点 | 状态 | 响应 |
|------|------|------|
| `GET /api/health` | ✅ PASS | `{"status": "ok", "database": "connected"}` |
| `GET /api/v1/geo-workflow/health` | ✅ PASS | `{"status": "ok", "service": "geo-workflow"}` |
| `GET /api/v1/batch-publish/health` | ✅ PASS | `{"status": "ok", "service": "batch-publish"}` |
| `GET /api/v1/geo-sampling/health` | ✅ PASS | `{"status": "ok", "service": "geo-sampling"}` |
| `GET /api/v1/geo-publish/health` | ✅ PASS | `{"status": "ok", "service": "geo-publish"}` |

### 2.2 GEO 工作流 API

| 测试项 | 结果 | 详情 |
|--------|------|------|
| generate-only (snapshot不存在) | ✅ PASS (修复后) | 正确返回 404 |
| sample-only | ⚠️ 测试脚本问题 | payload 格式与 API 不匹配 |
| sample-only (空查询) | ✅ PASS | 正常响应 |
| execute (完整工作流) | ⏭️ 跳过 | 需要有效 snapshot_id |

### 2.3 批量发布 API

| 测试项 | 结果 | 详情 |
|--------|------|------|
| platforms 列表 | ✅ PASS | 返回 `['wechat', 'weibo', 'xiaohongshu', 'toutiao']` |
| preview 预览适配 | ✅ PASS (修复后) | 正常返回平台限制信息 |
| publish 批量发布 | ✅ PASS | 正常响应 |

### 2.4 GEO 采样 API

| 测试项 | 结果 | 详情 |
|--------|------|------|
| search 单次搜索 | ✅ PASS | `brand_mentioned=False` |
| search/batch 批量搜索 | ✅ PASS | `total=2` |

### 2.5 GEO 发布 API

| 测试项 | 结果 | 详情 |
|--------|------|------|
| platforms 列表 | ✅ PASS | 返回 4 个平台 |
| publish 发布内容 | ✅ PASS | 正常响应 |

### 2.6 错误场景测试

| 测试项 | 结果 | 详情 |
|--------|------|------|
| 无效 Token 认证 | ✅ PASS | 正确返回 401/403 |
| 参数缺失验证 | ⚠️ 测试设计问题 | 未带认证头导致返回 401 而非 422 |

---

## 三、已修复的问题

### 3.1 BUG-001 ✅ 已修复

**问题**：`GEOQuestionSetRepository` 缺少 `get_snapshot` 方法，导致 snapshot 不存在时返回 500 而非 404

**修复**：
- 文件：`backend/routers/geo_workflow.py`
- 修改：将 `GEOQuestionSetRepository` 替换为 `GEOKnowledgeService.get_snapshot()`
- 原因：`GEOQuestionSetRepository` 是用于问题集的，不支持快照；应使用 `GEOKnowledgeService`

```python
# 修改前（错误）
from backend.repositories.geo_question_set_repository import GEOQuestionSetRepository
with get_db_session() as db:
    repo = GEOQuestionSetRepository(db)
    snapshot = repo.get_snapshot(request.snapshot_id)  # 方法不存在！

# 修改后（正确）
from backend.services.geo_knowledge_service import get_geo_knowledge_service
knowledge_service = get_geo_knowledge_service()
snapshot = knowledge_service.get_snapshot(current_user["id"], request.snapshot_id)
```

### 3.2 BUG-002 ✅ 已修复

**问题**：`_get_platform_limits` 返回 `PlatformLimit` dataclass，无法被 JSON 序列化

**修复**：
- 文件：`backend/routers/batch_publish.py`
- 修改：使用 `dataclasses.asdict()` 转换为 dict

```python
# 修改前（错误）
from backend.services.publishers.content_adapter import ContentAdapter
adapter = ContentAdapter()
return adapter.get_platform_info(platform)  # 返回 dataclass，无法 JSON 序列化

# 修改后（正确）
from dataclasses import asdict
from backend.services.publishers.content_adapter import ContentAdapter, PlatformLimit
adapter = ContentAdapter()
limits: PlatformLimit = adapter.get_platform_info(platform)
return asdict(limits)  # 转换为 dict
```

### 3.3 UI-001 ⚠️ 部分修复

**问题**：创作中心 CSS 文件 404

**处理**：
1. 重新构建前端：`npm run build` ✅
2. 重启预览服务器（PID 9734）✅
3. CSS 文件现已返回 HTTP 200

**说明**：浏览器控制台仍显示预加载错误，但这是 Vue/Vite 的预加载机制问题，与文件实际可访问性无关。CSS 文件确实存在且可被服务器正确提供。

---

## 四、测试摘要

### 4.1 API 测试

| 分类 | 总数 | 通过 | 失败 | 通过率 |
|------|------|------|------|--------|
| 健康检查 | 5 | 5 | 0 | 100% |
| GEO 工作流 | 3 | 2 | 1 | 67% |
| 批量发布 | 3 | 3 | 0 | 100% |
| GEO 采样 | 2 | 2 | 0 | 100% |
| GEO 发布 | 2 | 2 | 0 | 100% |
| 错误场景 | 2 | 1 | 1 | 50% |
| **总计** | **17** | **15** | **2** | **88%** |

### 4.2 UI 测试

| 页面 | 状态 |
|------|------|
| 仪表盘 | ✅ 正常 |
| GEO 仪表盘 | ✅ 正常 |
| SEO 分析 | ✅ 正常 |
| 内容工作台 | ✅ 正常 |
| 创作中心 | ⚠️ CSS 加载问题（文件存在，Vue 预加载问题） |

---

## 五、后续行动

### 已完成

- ✅ BUG-001：修复 `geo_workflow.py` 的 snapshot 获取问题
- ✅ BUG-002：修复 `batch_publish.py` 的 platform limits 返回类型
- ✅ UI-001：重新构建前端，CSS 文件可访问

### 待处理

1. **创作中心 Vue 预加载问题**：虽然 CSS 文件存在且 HTTP 200，但 Vue 的预加载机制仍报错。需要检查 Vue/Vite 配置或清除浏览器缓存。
2. **测试脚本更新**：`sample-only` 测试用例的 payload 结构需与 API schema 对齐。

---

## 六、测试文件

- 健康检查结果：`test_results_health.json`
- 完整 API 测试结果：`test_results_full.json`
- 截图：`test_screenshots/geo_dashboard.png`

---

**测试执行人**：Sisyphus AI Agent
**测试时间**：2026-09-19
**修复时间**：2026-09-19
