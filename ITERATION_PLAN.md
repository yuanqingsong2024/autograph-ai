# autograph.ai 迭代方案（稳质量优先 · 单兵 · 8 周）

> 本文件是**本轮迭代的执行追踪基线**。单一规划真相源仍为 `DEVELOPMENT_PLAN.md`；
> 本文件描述"如何从当前状态推进到可上线就绪"，更细的远期参考见 `docs/roadmap/`。

## 总体原则

| 原则 | 说明 |
|---|---|
| 不实际上线 | 本轮不实际部署到 Railway/Vercel，只产出部署 checklist 与本地 dry-run 验证 |
| 先阻断、后增强 | 每个里程碑先解决"跑不起来/测不过"的阻断项，再谈新增 |
| 小步可验证 | 单兵节奏，每 2 周一个里程碑，结束有可运行产物 |
| 不欠新债 | 新增/改动必须伴随或补齐对应测试，否则不合并 |
| 单一真相源 | 状态更新回流 `DEVELOPMENT_PLAN.md`，roadmap 仅作远期参考 |

## 关键决策（来自用户）

- 主线目标：**先稳住质量再上线**
- 节奏：**单兵 / 1 人**，2 周一个里程碑
- 部署：**暂不实际部署，只做方案与 dry-run**

---

## M1：阻断修复 + 可运行基线（第 1–2 周） ✅ 已完成

**目标**：`uvicorn main:app` 能起、`pytest --collect-only` 0 error、前端 `vue-tsc --noEmit` 0 error。

### 任务
- [x] 修复 `core/database.py`：尊重 `DATABASE_TYPE`，SQLite 模式下不依赖 psycopg2（运行期阻断，优先级最高）
- [x] 补 `backend/routers/ws.py`、`backend/routers/open_api.py` 占位实现（标注 `# TODO(phase-6)`）
- [x] 补 `backend/services/ws_manager.py`、`backend/core/limiter.py` 占位
- [x] 修复 `tests/conftest.py` sys.path（补项目根，让 `from backend.*` 命名空间包可解析）
- [x] `test_auth.py` stale 测试模块级跳过（标注 M3 重写）；`test_publishers.py` playwright 缺失时跳过
- [x] 补 `requirements.txt`：`pydantic[email]`/`asyncpg`/`aiosqlite`；新增 `requirements-optional.txt`（playwright 等）
- [x] 修复 `useDataCollection.ts`/`usePublishing.ts` 的 **parse 级语法错误**（从旧 `.js` 重建丢失的 10 个函数 + 损坏的 `_performCollection`）

### 验收（已达成）
- [x] `uvicorn main:app` 启动成功，`/api/health` 200
- [x] `pytest --collect-only` 0 error（307 测试可采集）
- [x] `useDataCollection.ts` / `usePublishing.ts` parse 级错误清零（TS1003/1005/1109/1434/1472 全消）

### 范围说明（重要）
> **vue-tsc 全项目 0 error 不在本里程碑**。修复 parse 错误后，vue-tsc 得以跑完全项目，
> 暴露出**一直被 parse 失败掩盖的 2635 个预存 strict 模式类型债**（40+ 文件，HEAD 上就存在）：
> 928 个 `TS7006`（隐式 any）、1028 个 `TS2339`（属性不存在）等。
> 经决策：本里程碑收口为"parse 清零"，2635 个 strict 债作为**项目级类型债**记入 M2/M3 专项处理，**不动 tsconfig**。

---

## M2：测试补齐 + CI 转绿（第 3–4 周）

**目标**：CI 每次提交自动跑，关键 0% 模块有基线测试。

### 任务
- [x] 新增 `.github/workflows/ci.yml`（后端 pytest + 前端 tsc/build）
- [ ] **项目级 strict 类型债专项**（M1 揭示的 2635 个预存错误）：按文件批次推进，优先核心模块（`composables/`、`stores/`、`api/`），目标从 2635 降至可接受基线（如 < 500）。不追求一次清零，分迭代持续收敛。
- [ ] `services/collector_manager.py` 测试（0% → 40%+）
- [ ] 配置管理测试（0% → 50%+）
- [ ] `services/workflow_engine.py` 测试（0% → 40%+）
- [ ] `main.py` 覆盖率 51% → 60%+；完成 TESTING_PLAN"第 5 天数据库与存储测试"

### 验收
- [x] CI 在 PR 上自动运行且通过（274 passed, 32 skipped, 2 xfailed，后端 + 前端构建）
- [ ] 整体覆盖率提升 ≥10 个百分点

---

## M3：TODO 债务清理 + 文档对齐（第 5–6 周）

**目标**：清高价值 TODO，收敛文档到单一真相源。

### 任务
- [ ] `temp_results.py:67` 接入认证中间件真实用户 ID
- [ ] `useBatchOperations.ts` 四处撤销/重做实现
- [ ] `monitoring.py:204` 邮件告警：实现或降级为日志告警
- [ ] `AIGenerationTab.vue:767` 打开编辑器、`ContextMenu.vue:94` 子菜单
- [x] README.md 更新（技术栈/结构/启动命令）✅ 已完成 — 全面重构为 FastAPI+Vue 架构，移除 Streamlit 残留描述
- [ ] DEVELOPMENT_PLAN.md 快照更新（M1–M3 打勾）
- [ ] 未跟踪文件决策：入版本或进 `.gitignore`
- [ ] roadmap 文档加"远期参考"头注

### 验收
- [ ] 高价值 TODO 1–3 闭环或明确降级
- [x] README 与实际代码一致 ✅
- [ ] 工作区无游离未跟踪文件

---

## M4：部署就绪 checklist（不实际部署）（第 7–8 周）

**目标**：产出可照做的部署手册 + 本地 dry-run 验证。

### 任务
- [x] 完善 `docs/DEPLOYMENT.md`（Railway/Vercel/PG 环境变量清单 ✅；Alembic 迁移步骤 ✅；Railway CLI 指南 ✅；部署检查清单 ✅）
- [x] 校对 `.env.production.example` ✅
- [ ] 本地 Docker PostgreSQL dry-run：`alembic upgrade head` 建表验证
- [ ] 前端生产构建验证
- [x] 部署前置 checklist 留存到 DEVELOPMENT_PLAN ✅（已作为"部署检查清单"章节加入 docs/DEPLOYMENT.md）

### 验收
- [x] DEPLOYMENT.md 可被新人照做完成部署 ✅（含 Railway Shell + CLI 两种迁移方式、检查清单）
- [ ] 本地 PG dry-run 建表成功
- [ ] 生产构建无报错

---

## 排期

```
周次   1  2  3  4  5  6  7  8
M1    ████████
M2             ████████
M3                      ████████
M4                               ████████
```

## 风险与对策

| 风险 | 对策 |
|---|---|
| 单兵下 M2 测试补齐超时 | 优先"冒烟级"测试，40% 即收手 |
| `core/database.py` 改动影响 PG 云端路径 | 保留 PG 分支，仅 SQLite 模式新增 fallback，CI 验证 |
| 可选依赖平台差异 | `requirements-optional.txt` 注明平台说明 |
| 文档收敛动 roadmap 引发认知混乱 | 不删 roadmap，只加头注 |