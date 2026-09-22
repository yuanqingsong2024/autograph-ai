# autograph.ai 产品化验收报告

- 项目：autograph.ai
- 验收人：瑾瑜（QA）
- 日期：2026-09-22
- 后端：http://127.0.0.1:8000（478 个 OpenAPI 端点）
- 前端：http://127.0.0.1:6655
- 测试基线：develop `283b51d3`
- 测试账号：qatest / Test@123456（登录成功，user-info id=9）

## 一、后端 API 功能测试

### 核心读端点（10/11 通过）
| 端点 | 结果 |
|------|------|
| /api/v1/auth/login（qatest）| ✅ 200 |
| /api/v1/auth/user-info | ✅ 200 |
| /api/v1/ai-generation/health | ✅ 200 |
| /api/v1/ai-generation/models | ✅ 200 |
| /api/v1/ai-generation/getList | ✅ 200 |
| /api/v1/content/list | ✅ 200 |
| /api/v1/content-optimization/history | ✅ 200 |
| /api/v1/geo-audit/platforms | ✅ 200 |
| /api/v1/geo-audit/content-types | ✅ 200 |
| /api/v1/billing/plans | ✅ 200 |
| /api/v1/batch-publish/platforms | ❌ **500 P1** |

### 核心业务链路（用 OpenAPI 真实路径）
| 功能 | 结果 |
|------|------|
| GET /api/v1/keywords/suggest | ✅ 200 返回建议 |
| POST /api/v1/geo-score/analyze（url）| ✅ 200 score=7.0 grade=poor |
| POST /api/v1/content-optimization/analyze | ✅ 200 overall_score=76 grade=C |
| GET /api/v1/geo/dashboard/overview | ✅ 200 total_content=156 |
| POST /api/v1/geo-audit/website | ✅ 200 |
| POST /api/v1/rank-tracking/check | ⚠️ 422（需 config_id，校验生效非bug）|
| POST /api/v1/data-collection/collect | ❌ **500 P1** |
| POST /api/v1/ai/generate | ⚠️ 500「未配置AI模型」错误语义待改进 |

### 认证/权限
- 未认证访问关键端点 | ✅ 正确 401
- qatest 访问 admin 端点 | ✅ 正确 403（权限控制生效）

## 二、已确认 2 个 P1 Bug

### Bug AG-P1-001：批量发布平台列表 500
- 端点：`GET /api/v1/batch-publish/platforms`
- 错误：`asdict() should be called on dataclass instances`
- 根因：`content_adapter.py:253` `get_platform_info()` 返回 `dict[str,Any]`（构造 dict），但 `batch_publish.py:249` 对返回结果调用 `dataclasses.asdict(limits)` → 崩
- 修复建议：`batch_publish.py:249` 改 `return limits`（已是 dict）

### Bug AG-P1-002：数据采集核心功能 500
- 端点：`POST /api/v1/data-collection/collect`
- 错误：`CollectionResult.__init__() got an unexpected keyword argument 'collected_count'`
- 根因：`collector_types.py:30` `CollectionResult` 将 `collected_count` 改为 `@property`（`len(items)` 派生），但 `collector_manager.py` 多处（L401/437/822/860/871/905/920/930）仍以 `collected_count=` 关键字构造 → dataclass `__init__` 报 Unexpected kwarg
- 影响：数据采集核心流程（创作中心第一步「采集」）不可用
- 修复建议：`collector_manager.py` 移除各处 `collected_count=` 传参（依赖 property 自动派生）

### 观察项（P3）
- `POST /api/v1/ai/generate`：未配置 AI 模型时返回 500 INTERNAL_ERROR，建议按 skill 规范返回明确错误码（如 503 配置缺失）而非 500
- 前端 `Settings/SEOQuotaAdmin.vue`：普通用户访问设置页即触发 admin 端点调用并 console 报 403，应做权限判断隐藏/静默

## 三、前端功能测试（10/11 通过）

| 首页可达 | 状态 |
|---------|------|
| 登录跳转 dashboard | ✅ |
| /dashboard | ✅ |
| /creation-center | ✅ |
| /content-library | ✅ |
| /workspace | ✅ |
| /seo/analyze | ✅ |
| /geo/dashboard | ✅ |
| /geo/analyze | ✅ |
| /settings | ✅ |
| 创作中心四步（采集/生成/采样/发布）| ✅ |
| 无严重 console error | ❌ 1 个 P3（SEOQuotaAdmin 403）|

注：QE 前端功能页全部可达，创作中心 GEO 工作流四步齐全。令 one console error 为 P3 归属（见上）。

## 四、质量结论

- **前端功能**：✅ 核心页面、创作中心、登录全部可用
- **后端核心链路（GEO/SEO/关键词/内容优化）**：✅ 正常
- **后端 2 个 P1 阻断项**：
  1. **批量发布平台列表 500**（AG-P1-001）
  2. **数据采集核心功能 500**（AG-P1-002，影响创作中心采集步骤）

**结论：⚠️ 需修复后发布。** 数据采集是创作中心工作流第一步，当前不可用，会阻断核心用户「采集→生成→采样→发布」的完整链路，不满足「可小范围试用」的产品成型标准。修复 AG-P1-001/002 + 清理 P3 后需回归再确认。

## 五、验收证据
- 后端 Python/curl 脚本：/tmp/autograph_api_overview.py, account.py, core_read.py, core_v2.py, collect_diag.py, bug_repro.py
- 前端 Playwright 脚本：frontend/e2e-qa-product-frontend.cjs