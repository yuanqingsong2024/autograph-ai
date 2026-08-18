---
slug: geo-trusted-closed-loop
status: plan-written
intent: clear
review_required: false
pending-action: write .omo/plans/geo-trusted-closed-loop.md
approach: 以现有 GEO 分析、内容版本、发布适配器和引用追踪为基础，规划企业事实源、可追溯诊断、受事实约束的内容生产、审批资产链和发布后复测五个闭环组件；正式计划再驱动两份中文产品文档及后续分波开发。
---

# Draft: geo-trusted-closed-loop

## Components (topology ledger)
<!-- Lock the SHAPE before depth. One row per top-level component that can succeed or fail independently. -->
<!-- id | outcome (one line) | status: active|deferred | evidence path -->
| KB | 企业品牌知识库成为创作与诊断的唯一已审核事实源 | active | `docs/roadmap/implementation-tasks.md:251-259`、`backend/models/db_models.py` |
| DIAG | 基于问题集保存模型原始回答并输出品牌、竞品、引用和事实准确性诊断 | active | `backend/services/citation_tracker_service.py`、`backend/routers/geo.py` |
| GEN | 依据问题缺口与知识库版本生成 GEO 文章、FAQ、产品对比稿和短视频脚本 | active | `backend/routers/ai_generation.py`、`frontend/src/views/CreationCenter/` |
| ASSET | 内容按草稿、待审核、已批准、已发布、监测中流转且版本不可篡改 | active | `docs/architecture/geo-seo-detailed-design.md:93-125,157-196` |
| MON | 发布使用真实回执，按固定问题集复测并输出可证明的前后对比指标 | active | `backend/routers/publishing.py`、`frontend/src/services/dashboard-mock-service.js` |

## Open assumptions (announced defaults)
<!-- Record any default you adopt instead of asking, so the user can veto it at the gate. -->
<!-- assumption | adopted default | rationale | reversible? -->
| 技术架构 | 延续 Vue 3 + TypeScript、FastAPI、SQLAlchemy 2.0、Alembic 和主 API client | 仓库既有约束，避免新技术栈 | 是 |
| 领域边界 | 在现有 GEO Promotion 设计上扩展，不再另建平行 GEO 子系统 | 已有设计覆盖资产、审批、发布、观察的基础边界 | 是 |
| 事实可信度 | 未测量显示“未测量”；通用 Web 搜索不得标记为具体模型引用 | 防止当前模拟/误标风险扩散 | 否（产品诚信约束） |
| 测试策略 | 所有生产变更采用 TDD；文档先定义契约测试、集成测试和真实界面/API 场景 | 当前功能跨前后端和外部适配器，必须锁定行为契约 | 是 |
| 本期排除 | 不设计自动建站、AI 视频成片、爆文复刻、151 家媒体商业供应链、复杂组织 RBAC | 与上一轮确认的本期五功能一致 | 是 |
| 采样主次 | 官方/兼容 API 与人工导入为可信基线；浏览器自动化作为显式启用的受控适配器 | 双通道兼顾覆盖率与证据可信度，且避免自动化结果冒充官方 API 数据 | 是 |

## Findings (cited - path:lines)
- `docs/architecture/geo-seo-detailed-design.md:18-39` 已规定后端分层、认证、租户隔离、统一响应和前端请求规范，可直接作为新设计约束。
- `docs/architecture/geo-seo-detailed-design.md:93-155` 已定义内容资产版本、发布记录、引用观察和审计证据的基础模型，应复用而非重复建模。
- `docs/architecture/geo-seo-detailed-design.md:157-196` 已定义资产与观察状态机，但尚缺企业事实源、问题集、模型采样运行和复测批次。
- `docs/roadmap/implementation-tasks.md:251-259` 的通用知识库仍是远期任务，不具备品牌事实审核、来源证据和版本快照契约。
- `frontend/src/services/dashboard-mock-service.js:4-136` 使用随机指标，因此新监测设计必须明确真实聚合口径与空状态。
- `backend/services/citation_tracker_service.py` 当前以通用 Jina 搜索重复模拟多个平台，不能作为真实模型采样证据。

## Decisions (with rationale)
- 文档交付拆为“详细功能设计”和“开发任务”，但由一个决策完整的计划统一驱动，避免两个文档契约漂移。
- 企业事实条目必须带来源、审核状态、有效期和版本；生成任务固定绑定知识库快照。
- 诊断结果必须保存问题、原始回答、采集方法、模型/平台、时间和证据，不只保存聚合分数。
- 内容审批后不可原地修改；修改必须创建新版本并重新审批。
- 发布成功只认渠道真实回执；仅登记记录和人工确认使用独立状态。
- 模型采样采用双通道：优先官方/兼容 API；无稳定 API 时支持人工导入；浏览器自动化必须按平台独立配置、加密保存登录态、记录采集方法与失败原因，并可由管理员关闭。
- 三类采样结果使用不同 `source_type`，聚合指标保留来源分层；浏览器采样不得标记为官方接口数据，人工导入必须保存导入批次与证据附件。

## Scope IN
- 两份中文文档的结构、数据模型、API、页面、状态机、指标、安全、迁移、测试与验收设计。
- 五个组件的实施波次、文件级开发任务、依赖关系、TDD 场景、真实表面 QA 和回滚策略。

## Scope OUT (Must NOT have)
- 本轮不修改任何产品代码、数据库或运行配置。
- 正式设计不承诺 AI 推荐、平台收录或具体媒体数量。
- 不引入自动建站、AI 视频成片、爆文复刻、商业媒体采购、复杂组织 RBAC。

## Open questions
- 无。

## Approval gate
status: awaiting-approval
approach: 以五个业务组件组成可信 GEO 闭环；双通道模型采样统一进入可追溯 observation/run 模型；设计文档定义产品、数据、API、状态机、安全和验收，开发任务文档按基础契约、五个组件、集成闭环和最终验证分波拆解。
next_action: 用户明确批准后，生成正式 `.omo/plans/geo-trusted-closed-loop.md`；该批准仅授权写计划，不授权实施产品代码。

## Plan generation receipt
- approval: 用户已明确回复“批准”。
- plan_path: `.omo/plans/geo-trusted-closed-loop.md`
- plan_sha256: `c42e825f40a0b001be0eddfbbbca78b9c55f5c735f49bacda9abcee123dacf8a`
- structure_check: PASS，3 个实施任务，4 个最终验证任务。
- metis: 同一会话两次超时且无产出，已依据直接仓库证据完成缺口补全。
- momus: 初审与两次复审均提出可执行性问题；相关问题均已逐次修正。第二次复审后的最后问题是 F2 依赖未验证的 Oracle task，现已改为无子代理/无网络依赖的确定性 Python 契约审计。按复审次数上限未再次提交，因此不得声称 Momus 已批准。
<!-- When exploration is exhausted and unknowns are answered, set status: awaiting-approval. -->
<!-- That durable record is the loop guard: on a later turn read it and resume at the gate instead of re-running exploration. -->
