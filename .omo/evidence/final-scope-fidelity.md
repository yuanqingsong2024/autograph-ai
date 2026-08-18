# F4 范围忠实度审计

## 执行命令

```bash
git diff --name-only -- docs .omo/plans/geo-trusted-closed-loop.md
python3 -c "扫描两份新文档，断言五功能/三来源在范围内、范围外功能不在、禁止表达不存在、完成条件可执行"
```

## git diff 结果

### `git diff --name-only`（全部变更）
工作树中存在 36 个已修改文件（`docs/README.md` 为 tracked 修改）和 13 个未跟踪文档。

### `git diff --name-only -- docs .omo/plans/geo-trusted-closed-loop.md`
```
docs/README.md
```

### 本次计划产出的产品文档路径
| 路径 | 状态 |
|------|------|
| `docs/README.md` | ✅ tracked 修改 |
| `docs/architecture/geo-trusted-closed-loop-design.md` | ✅ 未跟踪新文件 |
| `docs/roadmap/geo-trusted-closed-loop-development-tasks.md` | ✅ 未跟踪新文件 |

### 其他既有改动（仅记录，不归因、不修改）
以下文件存在于工作树但非本次计划产物，属于既有改动：
- `docs/API_CONTRACT_SYNC.md`、`docs/DATA_ACCESS_MIGRATION.md`、`docs/GEO_SEO_PROMOTION_PLAN.md`、`docs/GEO功能增强开发文档.md`、`docs/GSC_INTEGRATION.md`、`docs/architecture/geo-seo-detailed-design.md`、`docs/frontend/neon-design-system.md`、`docs/geo-enhancement/`、`docs/guides/geo-seo-development-guide.md`、`docs/open-seo-analysis.md`
- 以及 `backend/`、`frontend/`、`autograph-content-sdk/`、`.github/` 等目录下的 36 个已修改文件

## 范围断言结果

### ✅ Scope IN（五项功能）
| 功能 | 设计文档 | 任务文档 |
|------|---------|---------|
| 企业品牌知识库 | ✅ 存在 | ✅ 存在 |
| 真实模型可见度诊断 | ✅ 存在 | ✅ 存在 |
| GEO 内容生产 | ✅ 存在 | ✅ 存在 |
| 审核与资产管理 | ✅ 存在 | ✅ 存在 |
| 发布后监测 | ✅ 存在 | ✅ 存在 |

### ✅ Scope IN（三种采样来源）
| 来源 | 设计文档 | 任务文档 |
|------|---------|---------|
| `model_api` | ✅ 存在 | ✅ 存在 |
| `manual_import` | ✅ 存在 | ✅ 存在 |
| `browser_automation` | ✅ 存在 | ✅ 存在 |

### ✅ Scope OUT（范围外功能）
| 功能 | 设计文档非目标 | 任务文档执行边界 |
|------|---------------|-----------------|
| 自动建站 | ✅ 列入非目标 | ✅ 列入禁止 |
| 第一方公开内容页 | ✅ 列入非目标 | ✅ 列入禁止 |
| AI 视频成片 | ✅ 列入非目标 | ✅ 列入禁止 |
| 爆文复刻 | ✅ 列入非目标 | ✅ 列入禁止 |
| 151 家媒体供应链 | ✅ 列入非目标 | ✅ 列入禁止 |
| 复杂组织级 RBAC | ✅ 列入非目标 | ✅ 列入禁止 |

### ✅ 禁止表达不存在
| 表达 | 结果 |
|------|------|
| "保证推荐" | ✅ 未出现 |
| "保证排名" | ✅ 未出现 |
| "保证引用" | ✅ 未出现 |
| "保证收录" | ✅ 未出现 |
| "绕过验证码" | ✅ 未出现 |
| "反检测" | ✅ 仅出现在否定/禁止语境 |
| "stealth" | ✅ 仅出现在否定/禁止语境 |
| "已上线"（正面声称） | ✅ 未出现 |
| "已完成"（正面声称） | ✅ 未出现 |

### ✅ 完成条件可执行性
- 30 个任务均含 `**完成条件**` 字段
- 所有完成条件由 agent 可执行命令（`pytest`、`npm run test`、`lsp_diagnostics`、`alembic`）或浏览器操作验证
- 第 15 行明确禁止"把人工判断作为通过条件"
- 第 500 行声明"不依赖人工验收"
- ❌ 未发现"人工确认后视为通过"等人工验收要求

## 逐条件布尔表

| 条件 | PASS/FAIL |
|------|-----------|
| 产品文档路径恰为 docs/README.md + 两份新文档 | ✅ PASS（其他未跟踪文档为既有改动，仅记录） |
| 五项功能均在 Scope IN | ✅ PASS |
| model_api/manual_import/browser_automation 均在 Scope IN | ✅ PASS |
| 自动建站/第一方公开页/视频成片/爆文复刻/151家媒体/复杂RBAC 均在 Scope OUT | ✅ PASS |
| 不存在"保证推荐/排名/引用/收录" | ✅ PASS |
| 不存在"绕过验证码/反检测/stealth"（正面） | ✅ PASS |
| 不存在"已上线/已完成"（正面声称） | ✅ PASS |
| 完成条件均由 agent 可执行命令或浏览器操作验证 | ✅ PASS |
| 不含"人工确认后视为通过" | ✅ PASS |

## 结论

所有范围忠实度断言通过。git diff 中其他既有改动已记录但不归因、不修改。

VERDICT: APPROVE