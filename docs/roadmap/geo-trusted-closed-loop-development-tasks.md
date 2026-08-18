# 可信 GEO 闭环开发任务

> 唯一契约源：[可信 GEO 闭环详细设计](../architecture/geo-trusted-closed-loop-design.md)
> 文档导航：[Autograph.ai 项目文档](../README.md)
> 状态：本文所有任务、测试、迁移、界面和验收均为“待开发”，不得据此声明能力已经交付或上线。

## 1. 执行边界

本文只把唯一契约源拆成文件级开发任务。实现范围固定为企业品牌知识库、真实模型可见度诊断、GEO 内容生产、审核与资产管理、发布后监测。不得加入自动建站、第一方公开页、视频成片、爆文复刻、151 家媒体、复杂 RBAC、计费或市场能力；`video_script` 只产出脚本、分镜和素材建议。

所有执行者遵守以下基线：

1. 每项任务开工前先用 CodeGraph 定位当前符号、调用链、测试和影响面；配置、迁移或未索引文件再直接读取。简单单文件修改不得委派。
2. Python/TypeScript 生产改动加载 `programming`；UI 使用 `visual-engineering` 并加载 `frontend`、`frontend-design`、`ui-ux-pro-max`；浏览器验证加载 `playwright`；UI 完成后加载 `visual-qa`。
3. 同一行为严格执行 RED -> 实现 -> GREEN -> 真实表面 QA；不得删除或弱化失败测试，不得使用 TypeScript 忽略诊断指令或任意类型断言，也不得把人工判断作为通过条件。
4. 后端完整回归命令固定为 `python -m pytest backend/tests/ -v`，SDK 回归固定为 `python -m pytest autograph-content-sdk/tests/ -v`。前端测试门禁建立后固定使用 `npm run test -- --run`，构建使用 `npm run build`。
5. 所有新增或修改的 Python/TypeScript/Vue 文件逐文件运行 `lsp_diagnostics`，新增错误数必须为 0；历史 `vue-tsc || true` 不得作为新增文件类型正确性的证据。
6. API、worker、迁移和前端测试只使用固定 fixture、测试账号、契约桩或平台允许的测试环境；CI 禁止真实模型、浏览器或发布账号，不写入真实凭据。

## 2. 依赖图与并行边界

```text
Wave 0: W0-01 契约/ORM 所有权 ─┬─> W0-02 响应/认证/DTO 契约
                               └─> W0-03 Vitest/CI 门禁
                                            │
Wave 1:                         W1-01 Schema/迁移
                                      │
                     W1-02 Repository -> W1-03 审核/快照 -> W1-04 API -> W1-05 知识 UI
                                                        │
Wave 2: W2-01 问题集 ─┬─> W2-02 Run/Result/Evidence ─┬─> W2-03 model_api
                      │                              ├─> W2-04 manual_import
                      │                              └─> W2-05 浏览器凭据 -> W2-06 browser_automation
                      └──────────────────────────────────────────────> W2-07 诊断聚合
                                                        │
Wave 3: W1-03 Snapshot + W2-01 Question ─> W3-01 Job ─> W3-02 生成编排 ─> W3-03 质量门
                                                                                     │
                                                              W3-04 资产审批 <────────┘
                                                                      └─> W3-05 API
                                                        │
Wave 4: W3-04 审批 ─> W4-01 发布 ─> W4-02 监测计划
          W2-07 基线 ───────────────┴─> W4-03 同题集复测 ─> W4-04 指标 ─> W4-05 报告
                                                        │
Wave 5: W0-02 + 各域 API ─> W5-01 API/Store/路由 ─> W5-02 五视图
        各域写操作 ─> W5-03 审计/限流
        W1-01 + W4-01 ─> W5-04 迁移回填
        W5-02 + W5-03 + W5-04 ─> W5-05 E2E/视觉/最终验收
```

契约和测试门禁先于 schema，schema 先于 repository/service/API，API 先于前端。`W1-03` 的 Snapshot 先于生成；`W2-01`、`W2-02` 先于三类采样；`W3-04` 审批先于发布；`W4-01` 发布与 `W2-07` 基线先于 `W4-03` 复测。只有契约冻结且文件所有权不重叠的任务可并行；同一测试的 RED 与 GREEN 不并行。

## 3. Wave 0：可信基线

### W0-01 冻结契约枚举与 ORM 所有权

- **目标**：建立表名、状态、四类 `source_type`、五个指标和单一 SQLAlchemy `Base.metadata` 的机器可检验契约，阻止重复 ORM/Table 定义。
- **修改/新增路径**：`backend/models/db_models.py`（现有）、`backend/models/geo_trusted_models.py`（拟新增）、`backend/alembic/env.py`（现有）、`backend/tests/contracts/test_geo_schema_contract.py`（拟新增）。
- **依赖**：无；阻塞 W0-02、W1-01。
- **不得做**：不得创建平行 metadata，不得修改唯一契约源中的枚举，不得在 JSON 中藏可筛选状态或凭据。
- **TDD RED**：测试 ID：`GEO-BASE-001`；先断言所有闭环表只注册一次、均使用同一 metadata、枚举和表名与设计第 6、7、13 节完全一致，此时因模型模块缺失而失败。
- **实现要点**：`geo_trusted_models.py` 复用现有 Base；集中可共享枚举/约束常量；Alembic 显式导入模型模块后再取 `target_metadata`。
- **GREEN 命令**：`python -m pytest backend/tests/contracts/test_geo_schema_contract.py -v`，随后对三个变更 Python 文件逐文件执行 `lsp_diagnostics`。
- **真实表面 QA**：执行 `alembic current` 和 `alembic heads`，脚本检查只有一个可达 head，打印 metadata 中设计规定的表名且无重复键。
- **证据路径**：`.omo/evidence/geo-trusted/W0-01/schema-contract.txt`（拟新增运行证据）。
- **回滚**：移除尚未被迁移引用的模型注册和契约测试；若已写入业务数据，只关闭功能开关并前向修复，不删除表。
- **完成条件**：契约测试、head 检查和 changed-file diagnostics 全部退出 0，输出表名/枚举与设计逐项一致。

### W0-02 固定响应、认证与 GEO DTO 契约

- **目标**：为 `/api/v1/geo-promotion` 固定 `BaseResponse`、JWT 用户隔离、列表分页、稳定错误码、幂等和 `If-Match` DTO 边界。
- **修改/新增路径**：`backend/routers/geo.py`（现有）、`backend/middleware/auth_middleware.py`（现有）、`backend/models/api_response.py`（现有）、`backend/models/schemas.py`（现有）、`backend/schemas/geo_trusted.py`（拟新增）、`backend/tests/api/test_geo_trusted_contract.py`（拟新增）、`frontend/src/api/modules/geo.ts`（现有）。
- **依赖**：W0-01；阻塞所有新 API 和 W5-01。
- **不得做**：不得信任客户端 `user_id`，不得回传凭据，不得新增直接 axios 调用，不得用 HTTP 200 包装业务失败。
- **TDD RED**：测试 ID：`GEO-CTR-001`；先对成功、404 防枚举、409 幂等冲突、412 前置条件和 429 响应做 OpenAPI/DTO 契约断言，并验证前端 snake_case 类型，此时因 schema 缺失而失败。
- **实现要点**：统一 `success/message/data/error_code/request_id`；写 DTO 不含 `user_id` 或明文 credential；repository 所有私有调用都接收 `current_user["id"]`。
- **GREEN 命令**：`python -m pytest backend/tests/api/test_geo_trusted_contract.py -v`；前端门禁建立后在 `frontend/` 执行 `npm run test -- --run`。
- **真实表面 QA**：启动 FastAPI 后用两个测试 JWT 请求同一资源 ID，断言 owner 为 2xx、non-owner 为 404，错误响应含稳定 error_code/request_id 且响应正文无敏感字段。
- **证据路径**：`.omo/evidence/geo-trusted/W0-02/http-contract.json`（拟新增运行证据）。
- **回滚**：移除新 DTO 和路由挂载，保留现有 API；不得改写已持久业务状态。
- **完成条件**：OpenAPI、Python DTO、TypeScript DTO 和真实 HTTP 响应字段一致，跨用户访问无法枚举资源。

### W0-03 建立 Vitest 与完整 CI 门禁

- **目标**：加入 Vitest/Vue Testing Library 测试入口，并让 CI 明确运行完整 backend、SDK、前端测试和构建。
- **修改/新增路径**：`frontend/package.json`（现有）、`frontend/package-lock.json`（现有）、`frontend/vitest.config.ts`（拟新增）、`frontend/src/test/setup.ts`（拟新增）、`frontend/src/test/smoke.spec.ts`（拟新增）、`.github/workflows/ci.yml`（现有）。
- **依赖**：W0-01；阻塞所有前端任务。
- **不得做**：不得保留测试失败也成功的管道，不得用 `vue-tsc || true` 证明新文件正确，不得删除现有 CI 测试或降低收集阈值。
- **TDD RED**：测试 ID：`GEO-TST-001`；先在 CI 校验脚本中断言存在 `test` script、Vitest 配置、SDK 全测试和前端 test step，此时当前 package 无 test script 而失败。
- **实现要点**：安装与现有 Vue/Vite 兼容的 Vitest、jsdom、Vue Testing Library；CI 从仓库根运行设计规定的全量命令，并保留 build artifact。
- **GREEN 命令**：根目录执行 `python -m pytest backend/tests/ -v`、`python -m pytest autograph-content-sdk/tests/ -v`；`frontend/` 执行 `npm run test -- --run` 和 `npm run build`。
- **真实表面 QA**：本地以与 CI 相同环境变量顺序执行四个命令，解析退出码并确认 smoke 测试不是 skipped/todo，构建产物存在。
- **证据路径**：`.omo/evidence/geo-trusted/W0-03/ci-baseline.txt`（拟新增运行证据）。
- **回滚**：回退新增前端测试依赖、配置和 CI step；不修改或删除业务测试。
- **完成条件**：四个基线命令均退出 0，所有新增 TS 配置/测试 diagnostics 为 0，CI 无允许失败分支。

## 4. Wave 1：企业品牌知识库

### W1-01 创建闭环 ORM 与单一 Alembic 迁移

- **目标**：一次性落地设计第 6 节全部品牌、知识、采样、生成、资产、发布、监测、审计表及约束，兼容 PostgreSQL/SQLite。
- **修改/新增路径**：`backend/models/geo_trusted_models.py`（拟新增）、`backend/models/db_models.py`（现有）、`backend/alembic/versions/*_geo_trusted_closed_loop.py`（拟新增）、`backend/tests/migrations/test_geo_trusted_migration.py`（拟新增）。
- **依赖**：W0-01、W0-03；阻塞 W1-02、W2-01、W2-02、W3-01、W4-01。
- **不得做**：不得拆出第二套 Campaign/asset/version，不得让 downgrade 删除事实、原始回答、Evidence、审批版本或审计，不得用 SQLite 特例绕过用户隔离。
- **TDD RED**：测试 ID：`GEO-DB-001`；先在 PostgreSQL 与 SQLite fixture 上断言全部表、FK、唯一/检查约束、索引、UTC/JSON 边界和单 head，此时迁移缺失而失败。
- **实现要点**：按设计先加 nullable 关联再约束；PostgreSQL 部分唯一索引和 SQLite service 条件更新均有测试；不可变表无 `updated_at`，FK 删除策略为 restrict。
- **GREEN 命令**：`python -m pytest backend/tests/migrations/test_geo_trusted_migration.py -v`，再执行 `python -m pytest backend/tests/ -v`。
- **真实表面 QA**：分别对空库和含旧 fixture 的 PostgreSQL/SQLite 执行 `alembic upgrade head`，比较反射出的 schema；仅在无业务数据 fixture 执行 downgrade/upgrade 往返。
- **证据路径**：`.omo/evidence/geo-trusted/W1-01/postgres-sqlite-schema.json`（拟新增运行证据）。
- **回滚**：无业务数据环境允许对称 downgrade；有业务数据环境关闭 feature flag、停止 worker，使用前向修复迁移且保留全部事实和证据。
- **完成条件**：双数据库 upgrade 和约束测试退出 0，生产数据保护断言证明 downgrade 不执行破坏性删除。

### W1-02 实现品牌与知识 Repository

- **目标**：实现 Campaign/Brand 一对一、知识 Base/Entry/Revision/Source/Snapshot 的用户隔离持久化操作。
- **修改/新增路径**：`backend/repositories/base.py`（现有）、`backend/repositories/geo_knowledge_repository.py`（拟新增）、`backend/tests/repositories/test_geo_knowledge_repository.py`（拟新增）。
- **依赖**：W1-01；阻塞 W1-03。
- **不得做**：不得先按资源 ID 查询后在 service 判断归属，不得 UPDATE/DELETE Revision、Source、Snapshot，不得跨用户复用 Profile。
- **TDD RED**：测试 ID：`GEO-REP-001`；先覆盖 owner/non-owner、唯一冲突、同 Entry 修订号并发及不可变记录拒绝修改，此时 repository 缺失而失败。
- **实现要点**：每个私有查询同时绑定资源 ID 与 `user_id`；使用事务和条件更新；不存在与越权统一映射为 not found。
- **GREEN 命令**：`python -m pytest backend/tests/repositories/test_geo_knowledge_repository.py -v`，并对 repository 逐文件执行 `lsp_diagnostics`。
- **真实表面 QA**：在 SQLite 和 PostgreSQL 各用两个用户写入同名 Entry，直接查询数据库断言只返回 owner 行且不可变表没有更新路径。
- **证据路径**：`.omo/evidence/geo-trusted/W1-02/repository-isolation.txt`（拟新增运行证据）。
- **回滚**：下线 repository 注入和调用；保留已写入记录，前向修复错误索引或关联。
- **完成条件**：双数据库隔离/并发测试通过，所有 repository 公共方法要求 `user_id`。

### W1-03 实现知识审核、到期与不可变 Snapshot

- **目标**：实现 Revision 提交/批准/驳回/过期状态机及只含 approved 且未过期修订的确定性 Snapshot。
- **修改/新增路径**：`backend/services/geo_knowledge_service.py`（拟新增）、`backend/tests/services/test_geo_knowledge_service.py`（拟新增）、`backend/tests/fixtures/geo/knowledge_revisions.json`（拟新增）。
- **依赖**：W1-02；阻塞 W1-04、W3-01、W3-02。
- **不得做**：不得修改已批准/驳回/过期修订，不得让待审或过期修订进入 Snapshot，不得漏掉 `prohibited_claim`。
- **TDD RED**：测试 ID：`GEO-KB-001`；先构造 draft、pending_review、approved、expired 和将到期修订，断言 Snapshot 只选每个 Entry 的一个有效 approved Revision 且重复输入哈希稳定，此时服务缺失而失败。
- **实现要点**：规范化 canonical JSON 后计算 SHA-256；状态条件更新记录审核人、时间、理由；Snapshot 单事务写成员 manifest/hash，创建后禁止改删。
- **GREEN 命令**：`python -m pytest backend/tests/services/test_geo_knowledge_service.py -v`。
- **真实表面 QA**：用固定时钟创建含待审/过期数据的知识库并调用 service，解析 Snapshot manifest，断言成员、source hashes、数量与预期 fixture 完全相等。
- **证据路径**：`.omo/evidence/geo-trusted/W1-03/snapshot-manifest.json`（拟新增运行证据）。
- **回滚**：关闭 knowledge/snapshot feature flag；保留 Revision、Source 和已创建 Snapshot，不执行清理删除。
- **完成条件**：状态机、到期边界、哈希确定性、并发审批和不可变测试全部通过。

### W1-04 暴露品牌与知识 API

- **目标**：实现设计第 9.3 节 brands、knowledge bases、entries、revisions、sources、snapshots 全部端点。
- **修改/新增路径**：`backend/routers/geo_promotion.py`（拟新增）、`backend/schemas/geo_trusted.py`（拟新增）、`backend/main.py`（现有）、`backend/tests/api/test_geo_knowledge_routes.py`（拟新增）。
- **依赖**：W0-02、W1-03；阻塞 W1-05、W5-01。
- **不得做**：不得从 DTO 接收 owner ID，不得泄露附件 storage key，不得把跨用户访问返回 403 暴露资源存在性。
- **TDD RED**：测试 ID：`GEO-SEC-001`；先用两用户测试品牌详情、修订、附件下载，断言 non-owner 为 404 且不签发 URL，此时路由缺失而失败。
- **实现要点**：所有写端点实现 Idempotency-Key/request_hash，条件迁移要求 If-Match；multipart 来源校验 URL/附件二选一；成功使用 BaseResponse。
- **GREEN 命令**：`python -m pytest backend/tests/api/test_geo_knowledge_routes.py -v`，再执行 `python -m pytest backend/tests/ -v`。
- **真实表面 QA**：以两个测试账号通过 HTTP 创建品牌、来源、修订、审批和 Snapshot；账号 B 访问账号 A 的品牌与附件均为 404，日志无正文和凭据。
- **证据路径**：`.omo/evidence/geo-trusted/W1-04/knowledge-api-session.json`（拟新增运行证据）。
- **回滚**：卸载新 router 并关闭 feature flag；保留所有已写数据和审计。
- **完成条件**：端点表逐项有集成测试，鉴权、幂等、错误码、附件隔离和响应契约全部通过。

### W1-05 实现品牌知识视图

- **目标**：提供 Profile、七类 Entry、不可变 Revision、Source、审核和 Snapshot 的可恢复知识工作台。
- **修改/新增路径**：`frontend/src/views/GEO/GeoPromotion.vue`（拟新增）、`frontend/src/views/GEO/components/KnowledgeWorkspace.vue`（拟新增）、`frontend/src/views/GEO/components/RevisionReviewDrawer.vue`（拟新增）、`frontend/src/views/GEO/__tests__/KnowledgeWorkspace.spec.ts`（拟新增）。
- **依赖**：W0-03、W1-04；阻塞 W5-02 完整工作台。
- **不得做**：不得把审核状态存在 localStorage，不得允许选择待审/过期 Revision 创建 Snapshot，不得在卡片嵌套卡片。
- **TDD RED**：测试 ID：`GEO-KUI-001`；先渲染包含五种审核状态的 fixture，断言不合格修订禁选、审核理由必填、刷新后重新拉取服务端事实，此时组件缺失而失败。
- **实现要点**：使用现有 Element Plus 和 API client；状态、来源、到期和 Snapshot hash 可扫描；控件具备 label/aria 和键盘焦点。
- **GREEN 命令**：在 `frontend/` 执行 `npm run test -- --run src/views/GEO/__tests__/KnowledgeWorkspace.spec.ts` 和 `npm run build`。
- **真实表面 QA**：Playwright 在 1440x900、1024x768、390x844 执行新建修订、提交、审批、创建 Snapshot、刷新恢复；断言禁选项、焦点、中文无裁切且 console 无 error。
- **证据路径**：`.omo/evidence/geo-trusted/W1-05/knowledge-workspace/`（拟新增运行证据）。
- **回滚**：关闭前端 knowledge feature flag 并移除视图入口；后端数据不变。
- **完成条件**：组件测试、build、changed-file diagnostics、三视口 Playwright 和 visual-qa 全部通过。

## 5. Wave 2：诊断采样

### W2-01 实现版本化问题集

- **目标**：实现 Question Set/Question CRUD、排序、freeze、archive 和冻结后不可变规则。
- **修改/新增路径**：`backend/repositories/geo_sampling_repository.py`（拟新增）、`backend/services/geo_question_service.py`（拟新增）、`backend/routers/geo_promotion.py`（拟新增）、`backend/tests/api/test_geo_question_sets.py`（拟新增）。
- **依赖**：W0-02、W1-01、W1-04 的品牌边界；阻塞 W2-02、W2-03、W2-04、W2-06、W3-01。
- **不得做**：不得编辑 frozen/archived 集合，不得冻结空集合，不得跨 Campaign 使用问题。
- **TDD RED**：测试 ID：`GEO-QST-001`；先断言 draft 可改、freeze 生成稳定 set_hash、冻结后写入返回 `GEO_QUESTION_SET_IMMUTABLE`，此时服务/API 缺失而失败。
- **实现要点**：hash 包含 locale 和有序问题；首次 Run 前强制 frozen；If-Match 保护排序和 freeze；所有查询绑定 user_id。
- **GREEN 命令**：`python -m pytest backend/tests/api/test_geo_question_sets.py -v`。
- **真实表面 QA**：通过 HTTP 新建并排序问题、冻结、刷新详情，再尝试修改；断言详情顺序/hash 稳定且修改为 409。
- **证据路径**：`.omo/evidence/geo-trusted/W2-01/question-set-flow.json`（拟新增运行证据）。
- **回滚**：关闭 question-set flag；保留 frozen 集合及问题，不改写 hash。
- **完成条件**：状态机、稳定 hash、用户隔离和冻结不可变集成测试通过。

### W2-02 实现持久 Run、Result 与 Evidence

- **目标**：提供可租约恢复的 GEOSamplingRun、不可变 Result/Evidence repository 和有效结果判定基础。
- **修改/新增路径**：`backend/repositories/geo_sampling_repository.py`（拟新增）、`backend/services/geo_sampling_service.py`（拟新增）、`backend/services/geo_evidence_service.py`（拟新增）、`backend/tests/services/test_geo_sampling_persistence.py`（拟新增）。
- **依赖**：W1-01、W2-01；阻塞三类采样和 W2-07。
- **不得做**：不得用 BackgroundTasks 承载任务，不得把 failed/cancelled/needs_user_action/unparseable 算有效，不得返回 storage_key。
- **TDD RED**：测试 ID：`GEO-RUN-001`；先覆盖先持久化后领取、租约过期重领、已有 Result 不重复、Evidence 短期签名隔离，此时服务缺失而失败。
- **实现要点**：条件更新 queued->running；每结果立即事务落库并更新计数；Result/Evidence 不可修改；证据保存 SHA-256、MIME、大小、保留期和 encryption_key_ref。
- **GREEN 命令**：`python -m pytest backend/tests/services/test_geo_sampling_persistence.py -v`。
- **真实表面 QA**：启动测试 worker，运行中强制终止再恢复；查询 Run/Result/Evidence，断言结果无重复、计数一致、非 owner 下载为 404。
- **证据路径**：`.omo/evidence/geo-trusted/W2-02/worker-recovery.json`（拟新增运行证据）。
- **回滚**：停止 worker 领取并关闭 sampling flag；保留 Run、原始回答、Evidence 和状态，恢复后重领过期租约。
- **完成条件**：中断恢复、幂等落库、证据隔离和有效结果规则测试全部通过。

### W2-03 实现统一 Adapter Registry 与 model_api

- **目标**：实现 `validate_config/capabilities/sample/health` 契约及真实供应商 API 模型样本适配器。
- **修改/新增路径**：`backend/services/sampling/adapters/base.py`（拟新增）、`backend/services/sampling/registry.py`（拟新增）、`backend/services/sampling/adapters/model_api.py`（拟新增）、`backend/tests/services/sampling/test_model_api_adapter.py`（拟新增）。
- **依赖**：W2-01、W2-02；阻塞 W2-07。
- **不得做**：不得把 API 输出标为消费者 App 实测，不得在 config_snapshot/日志保存 API Key，不得把空回答写成成功。
- **TDD RED**：测试 ID：`GEO-SRC-001`；先用供应商契约桩断言 source_type=`model_api`、标签“API 模型样本”、精确 provider/model 和原始 Evidence，且响应/日志不含密钥，此时 adapter 缺失而失败。
- **实现要点**：外部 429、timeout、5xx、内容拒绝映射稳定错误码；health 只返回 configured/enabled/last_verified；CI 仅使用桩。
- **GREEN 命令**：`python -m pytest backend/tests/services/sampling/test_model_api_adapter.py -v`。
- **真实表面 QA**：对本地供应商 stub 发起持久 Run，读取 API 详情与捕获日志，断言标签、模型、回答 Evidence 和失败映射准确，无消费者 App 文案。
- **证据路径**：`.omo/evidence/geo-trusted/W2-03/model-api-envelope.json`（拟新增运行证据）。
- **回滚**：从 registry 注销 model_api 并关闭 provider flag；保留已采样 Result/Evidence 的原 source_type。
- **完成条件**：契约、错误映射、密钥脱敏和来源语义测试通过，真实表面只显示 API 模型样本。

### W2-04 实现人工导入批次

- **目标**：实现带原文件、操作者、批次、行号和幂等语义的 manual_import Run。
- **修改/新增路径**：`backend/services/sampling/adapters/manual_import.py`（拟新增）、`backend/routers/geo_promotion.py`（拟新增）、`backend/tests/fixtures/geo/manual-sampling.csv`（拟新增）、`backend/tests/api/test_geo_manual_import.py`（拟新增）。
- **依赖**：W2-01、W2-02；阻塞 W2-07。
- **不得做**：不得猜测缺失平台/模型，不得丢弃 rejected 行，不得把上传材料自动认定真实平台回答。
- **TDD RED**：测试 ID：`GEO-IMP-001`；先将同文件/同题集/同 key 上传两次，断言返回同 Run、结果不重复；同 key 不同文件返回 409，此时端点缺失而失败。
- **实现要点**：文件 hash + question_set + user 参与 request_hash；逐行校验 Question、状态和错误；原附件与 accepted/rejected 统计持久化。
- **GREEN 命令**：`python -m pytest backend/tests/api/test_geo_manual_import.py -v`。
- **真实表面 QA**：用 `curl -F` 连续上传固定 CSV 两次，再查询批次；断言 run_id、统计和 Result 数一致，详情显示“人工导入样本”及附件入口。
- **证据路径**：`.omo/evidence/geo-trusted/W2-04/manual-import-http.json`（拟新增运行证据）。
- **回滚**：关闭 manual_import 入口；保留导入附件、行级结果和批次审计，不删除原始材料。
- **完成条件**：幂等、行级错误、来源标签、附件隔离和冲突测试全部通过。

### W2-05 实现浏览器凭据状态与合规开关

- **目标**：实现默认关闭的全局/平台管理员开关、用户授权、allowlist 和加密 credential_ref 状态 API。
- **修改/新增路径**：`backend/core/settings.py`（现有）、`backend/services/sampling/browser_policy.py`（拟新增）、`backend/services/sampling/browser_credentials.py`（拟新增）、`backend/routers/geo_promotion.py`（拟新增）、`backend/tests/security/test_geo_browser_credentials.py`（拟新增）、`docs/compliance/geo-browser-platform-checklist.md`（拟新增）。
- **依赖**：W0-02、W1-01、W2-02；阻塞 W2-06。
- **不得做**：不得回显 Cookie/Token/密码/session/local storage，不得接受任意 URL，不得在未完成 ToS 清单时启用平台。
- **TDD RED**：测试 ID：`GEO-BRW-001`；先断言 API/日志/审计只出现 configured/enabled/last_verified 和 credential_ref，重定向到非 allowlist/内网被拒，此时策略/凭据服务缺失而失败。
- **实现要点**：每平台 ToS、保留期、允许环境清单为启用前置；KMS/应用主密钥 envelope encryption，DB 仅 ciphertext/key version/metadata；逐跳校验域名和 SSRF。
- **GREEN 命令**：`python -m pytest backend/tests/security/test_geo_browser_credentials.py -v`。
- **真实表面 QA**：使用虚假测试凭据和允许域名 stub 调用配置/verify API，扫描响应、日志、审计和数据库导出，断言无明文且管理员/用户双开关缺一不可。
- **证据路径**：`.omo/evidence/geo-trusted/W2-05/browser-credential-scan.txt`（拟新增运行证据）。
- **回滚**：立即关闭全局及平台开关、撤销 credential_ref 并轮换测试 key；保留开关审计，不导出会话。
- **完成条件**：ToS checklist、双开关、授权、allowlist、加密、SSRF 和脱敏测试全部通过。

### W2-06 实现受控 browser_automation 采样

- **目标**：在独立 worker 中实现每账号串行、常规速率、退避和用户操作中止的浏览器采样。
- **修改/新增路径**：`backend/services/sampling/adapters/browser_automation.py`（拟新增）、`backend/workers/geo_sampling_worker.py`（拟新增）、`backend/tests/services/sampling/test_browser_adapter.py`（拟新增）、`frontend/e2e/fixtures/browser-platform-stub.ts`（拟新增）。
- **依赖**：W2-01、W2-02、W2-05；阻塞 W2-07。
- **不得做**：不得使用 stealth、反检测、指纹伪装或验证码/二次验证/风控规避；CI 不得使用真实账号；不得并行同账号。
- **TDD RED**：测试 ID：`GEO-BRW-002`；先让平台 stub 返回 CAPTCHA、二次验证、登录过期和风险提示，断言 Run/Result=`needs_user_action`、停止且无自动重试，此时 adapter 缺失而失败。
- **实现要点**：`user_id+platform+credential_ref` 分布式锁并发 1；指数退避加抖动；页面变化、选择器和超时显式错误；截图/回答作为隔离 Evidence。
- **GREEN 命令**：`python -m pytest backend/tests/services/sampling/test_browser_adapter.py -v`。
- **真实表面 QA**：加载 `playwright` 对本地平台 stub 运行正常、CAPTCHA、超时三条流程；断言账号最大并发 1、状态/截图正确、失败无成功结果且 CI 配置不含真实账号。
- **证据路径**：`.omo/evidence/geo-trusted/W2-06/browser-sampling/`（拟新增运行证据）。
- **回滚**：关闭平台开关并停止 worker 领取；保留 needs_user_action、截图、原始回答和审计，不自动恢复。
- **完成条件**：串行锁、allowlist、退避、明确失败、needs_user_action 和禁止规避测试全部通过。

### W2-07 实现诊断聚合与结果 API

- **目标**：提供 run 创建/取消/恢复、结果/evidence 查询和 API/人工/浏览器同题集分层聚合。
- **修改/新增路径**：`backend/services/geo_diagnosis_service.py`（拟新增）、`backend/routers/geo_promotion.py`（拟新增）、`backend/tests/api/test_geo_diagnosis_routes.py`（拟新增）。
- **依赖**：W2-01、W2-02、W2-03、W2-04、W2-06；阻塞 W4-03、W4-04、W5-01。
- **不得做**：不得跨来源合并成单一“真实模型”值，不得将 generic_web_search 纳入默认模型指标，不得将 needs_user_action 算成功。
- **TDD RED**：测试 ID：`GEO-DIA-001`；先用同 set_hash 的 model_api/manual_import/browser_automation fixture，断言按来源分别给出计数和 Evidence，切换来源不改变题集，此时聚合服务缺失而失败。
- **实现要点**：Run 创建返回 202 只表示已持久化；详情保留 provider/platform/model/label/method；结果分页支持状态/问题筛选。
- **GREEN 命令**：`python -m pytest backend/tests/api/test_geo_diagnosis_routes.py -v`。
- **真实表面 QA**：通过三个测试来源创建 baseline Run，轮询终态并切换 API filter；断言 question_set_id/version/hash 相同、分层计数和排除数与数据库一致。
- **证据路径**：`.omo/evidence/geo-trusted/W2-07/layered-diagnosis.json`（拟新增运行证据）。
- **回滚**：关闭 diagnosis API/worker；保留所有 Run/Result/Evidence，不改变 source_type。
- **完成条件**：三类来源分层、恢复、取消、附件授权和 generic_web_search 排除测试通过。

## 6. Wave 3：生成、审核与资产

### W3-01 实现 Generation Job 持久编排骨架

- **目标**：持久化绑定 campaign、Snapshot、同一 frozen Question Set 非空 question_ids 的生成任务和租约恢复。
- **修改/新增路径**：`backend/repositories/geo_generation_repository.py`（拟新增）、`backend/services/geo_generation_job_service.py`（拟新增）、`backend/workers/geo_generation_worker.py`（拟新增）、`backend/tests/services/test_geo_generation_jobs.py`（拟新增）。
- **依赖**：W1-01、W1-03、W2-01；阻塞 W3-02。
- **不得做**：不得使用 BackgroundTasks，不得接受空/跨集合 question_ids，不得在 Job 中建立第二套内容库。
- **TDD RED**：测试 ID：`GEO-GJB-001`；先断言 Snapshot/hash、question_ids 顺序和参数生成 request_hash，重复请求复用 Job、worker 中断可重领，此时服务缺失而失败。
- **实现要点**：创建 Job 同事务冻结输入；唯一 request_hash；成功后同事务创建既有 asset/version 并回写 asset_version_id。
- **GREEN 命令**：`python -m pytest backend/tests/services/test_geo_generation_jobs.py -v`。
- **真实表面 QA**：创建 Job 后终止并恢复 worker，查询状态和 DB；断言只有一个资产版本、Snapshot/hash 与问题 ID 可复现。
- **证据路径**：`.omo/evidence/geo-trusted/W3-01/generation-recovery.json`（拟新增运行证据）。
- **回滚**：停止 worker 并关闭 generation flag；保留 Job 和已创建不可变版本，过期租约待恢复。
- **完成条件**：输入校验、幂等、租约恢复和单版本事务测试通过。

### W3-02 编排四种问题导向生成

- **目标**：基于 Snapshot 与问题实现 `article/faq/product_comparison/video_script`，输出到既有资产版本。
- **修改/新增路径**：`backend/services/geo_generation_service.py`（拟新增）、`backend/services/geo_generation_prompts.py`（拟新增）、`backend/tests/services/test_geo_generation_service.py`（拟新增）。
- **依赖**：W3-01；阻塞 W3-03。
- **不得做**：不得生成视频文件或启动渲染，不得修改知识事实，不得把完整提示词/密钥写入报告或日志。
- **TDD RED**：测试 ID：`GEO-GEN-002`；先用固定模型桩逐类断言 schema、问题覆盖、Snapshot/hash 溯源及 video_script 仅含脚本/分镜/素材建议，此时编排器缺失而失败。
- **实现要点**：生成输入只取 Snapshot 成员和用户参数；输出内容/标题/结构化字段创建不可变版本；保存模型/规则版本和脱敏成本摘要。
- **GREEN 命令**：`python -m pytest backend/tests/services/test_geo_generation_service.py -v`，再执行 `python -m pytest autograph-content-sdk/tests/ -v`。
- **真实表面 QA**：对固定 Snapshot 各生成一次，解析四种资产版本；断言问题引用完整、禁止项可追溯、无媒体文件和渲染任务。
- **证据路径**：`.omo/evidence/geo-trusted/W3-02/generation-types.json`（拟新增运行证据）。
- **回滚**：关闭各 generation_type feature flag 并停止新 Job；保留生成版本和成本/溯源记录。
- **完成条件**：四种输出、SDK 回归、溯源和 video_script 边界测试通过。

### W3-03 实现四类事实质量门

- **目标**：实现事实一致性、来源覆盖、品牌禁用表述和 GEO 结构四门，并保存版本化报告。
- **修改/新增路径**：`backend/services/geo_quality_gate_service.py`（拟新增）、`backend/tests/services/test_geo_quality_gates.py`（拟新增）、`backend/tests/fixtures/geo/quality-gate-cases.json`（拟新增）。
- **依赖**：W1-03、W3-02；阻塞 W3-04、W3-05。
- **不得做**：不得让 unsupported_fact 或 prohibited_claim 进入审核，不得只返回总分掩盖命中段落，不得保存完整提示词。
- **TDD RED**：测试 ID：`GEO-GEN-001`；先生成含无来源外部事实的版本，断言 `GEO_UNSUPPORTED_FACT`、命中段落/source/revision 和 `quality_failed`，提交审核被拒，此时质量门缺失而失败。
- **实现要点**：报告含 rule version、检测时间、四门状态和命中 ID；结构失败允许保留草稿但不允许提交；编辑后新版本重跑全部门。
- **GREEN 命令**：`python -m pytest backend/tests/services/test_geo_quality_gates.py -v`。
- **真实表面 QA**：对固定失败/通过资产运行 service 并查询版本详情，断言每个失败可定位且修正创建新版本后四门全通过。
- **证据路径**：`.omo/evidence/geo-trusted/W3-03/quality-report.json`（拟新增运行证据）。
- **回滚**：关闭 generation 提交入口而非跳过质量门；保留所有报告、失败版本和命中证据。
- **完成条件**：四门正反例、重跑、报告不可变和审核阻断测试通过。

### W3-04 实现资产版本与审批状态机

- **目标**：收敛资产状态为 draft/pending_review/approved/published/monitoring，保证版本不可变和审批可审计。
- **修改/新增路径**：`backend/repositories/geo_asset_repository.py`（拟新增）、`backend/services/geo_asset_review_service.py`（拟新增）、`backend/tests/services/test_geo_asset_review.py`（拟新增）、`backend/tests/integration/test_publishing_routes.py`（现有）。
- **依赖**：W1-01、W3-03；阻塞 W3-05、W4-01。
- **不得做**：不得修改批准版本，不得删除现有 xfail 以制造通过，不得让未通过质量门版本进入 pending_review。
- **TDD RED**：测试 ID：`GEO-AST-001`；先断言批准后更新返回 `GEO_VERSION_IMMUTABLE`、驳回创建新 draft 版本并保留理由，现有审批 xfail 在实现后改为严格通过而非删除。
- **实现要点**：If-Match 条件迁移；批准记录 approved_by/at/reason 并冻结；发布失败不改变 approved；原审批版本和审计永久保留。
- **GREEN 命令**：`python -m pytest backend/tests/services/test_geo_asset_review.py backend/tests/integration/test_publishing_routes.py -v`。
- **真实表面 QA**：通过 API 审批版本 1，再提交编辑；断言版本 1 hash 不变、产生版本 2 draft，发布候选仍明确指向最后批准版本。
- **证据路径**：`.omo/evidence/geo-trusted/W3-04/asset-version-history.json`（拟新增运行证据）。
- **回滚**：关闭审核写入口；保留批准/驳回版本和审计，不把状态降级回旧 success。
- **完成条件**：合法/非法状态、并发审批、版本不可变和相邻发布测试通过，失败测试未被删除或弱化。

### W3-05 暴露生成与资产审核 API

- **目标**：实现 generation jobs、review submissions、version reviews 和含 versions/publications/monitoring 的资产详情。
- **修改/新增路径**：`backend/routers/geo_promotion.py`（拟新增）、`backend/schemas/geo_trusted.py`（拟新增）、`backend/tests/api/test_geo_generation_asset_routes.py`（拟新增）。
- **依赖**：W0-02、W3-03、W3-04；阻塞 W5-01。
- **不得做**：不得让 202 表示生成成功，不得让客户端提交 quality_report 或 approval 字段，不得遗漏 Snapshot/hash/question IDs。
- **TDD RED**：测试 ID：`GEO-API-001`；先覆盖创建/轮询 Job、质量失败、提交/审批、资产详情恢复和跨用户 404，此时端点缺失而失败。
- **实现要点**：写端点具备 Idempotency-Key/If-Match；详情同时返回当前草稿、最后批准版本、来源覆盖、问题引用、发布和监测摘要。
- **GREEN 命令**：`python -m pytest backend/tests/api/test_geo_generation_asset_routes.py -v`。
- **真实表面 QA**：用 HTTP 完成 Snapshot -> Job -> quality report -> submit -> approve，刷新资产详情后比较 ID/hash/status 与数据库事实。
- **证据路径**：`.omo/evidence/geo-trusted/W3-05/generation-asset-http.json`（拟新增运行证据）。
- **回滚**：卸载端点并关闭 generation/asset-review flags；保留 Job、版本、报告和审批。
- **完成条件**：端点表、恢复语义、状态码、幂等、隔离和详情溯源测试通过。

## 7. Wave 4：发布与监测

### W4-01 纠正发布执行真实状态

- **目标**：只允许 approved 版本创建 Publication Execution，并仅在有可核验回执时进入 published。
- **修改/新增路径**：`backend/services/publishers/`（现有）、`backend/routers/publishing.py`（现有）、`backend/services/geo_publication_service.py`（拟新增）、`backend/tests/services/test_geo_publication_service.py`（拟新增）、`backend/tests/integration/test_publishing_routes.py`（现有）。
- **依赖**：W1-01、W3-04；阻塞 W4-02、W4-03、W5-04。
- **不得做**：不得把未配置、未启用、缺 Adapter、仅本地记录或 `recorded_only` 算成功；不得在外部调用期间持有数据库事务。
- **TDD RED**：测试 ID：`GEO-PUB-001`；先让 publisher 未配置/缺 Adapter，断言状态为 failed 或 recorded_only、成功率不增加，此时旧记录模式会误报成功而测试失败。
- **实现要点**：状态 queued/publishing/published/failed/awaiting_manual_confirmation/recorded_only；自动渠道需 post ID/URL/receipt，人工渠道需 Evidence 后确认；幂等和退避持久化。
- **GREEN 命令**：`python -m pytest backend/tests/services/test_geo_publication_service.py backend/tests/integration/test_publishing_routes.py -v`。
- **真实表面 QA**：对未配置、自动回执、人工确认、仅记录四种 stub 渠道发起 HTTP；断言只有可核验执行为 published，资产状态和成功率同步准确。
- **证据路径**：`.omo/evidence/geo-trusted/W4-01/publication-state-matrix.json`（拟新增运行证据）。
- **回滚**：关闭新发布端点，旧记录只读；保留执行/回执/审批，未知结果转 awaiting_manual_confirmation 而非成功。
- **完成条件**：六状态、批准前置、幂等、重试和真实成功率测试通过，recorded_only 不进成功分子。

### W4-02 实现监测计划与持久调度

- **目标**：实现绑定已发布版本、baseline Run、同一 frozen Question Set、来源集合、时区和 UTC next_run_at 的 Schedule。
- **修改/新增路径**：`backend/repositories/geo_monitoring_repository.py`（拟新增）、`backend/services/geo_monitoring_scheduler.py`（拟新增）、`backend/workers/geo_monitoring_worker.py`（拟新增）、`backend/tests/services/test_geo_monitoring_scheduler.py`（拟新增）。
- **依赖**：W2-07、W4-01；阻塞 W4-03。
- **不得做**：不得调度未发布版本，不得用进程内 BackgroundTasks，不得让重叠窗口并行执行。
- **TDD RED**：测试 ID：`GEO-SCH-001`；先用冻结时钟断言时区转换、到期领取、租约恢复和唯一 asset_version+baseline 组合，此时 scheduler 缺失而失败。
- **实现要点**：状态 active/paused/completed 独立列；next_run_at 保存 UTC；interval_rule 版本化解析；条件领取和 request_hash 防重复。
- **GREEN 命令**：`python -m pytest backend/tests/services/test_geo_monitoring_scheduler.py -v`。
- **真实表面 QA**：以非 UTC 时区创建计划，推进固定时钟并重启 worker；查询 schedule/run，断言只创建一个到期 Run 且窗口不重叠。
- **证据路径**：`.omo/evidence/geo-trusted/W4-02/scheduler-clock.json`（拟新增运行证据）。
- **回滚**：暂停所有计划并停止 worker；保留 next_run_at、last_run_id 和租约，恢复后重新计算下一次 UTC 时间。
- **完成条件**：时区、唯一性、暂停/恢复、租约和非重叠窗口测试通过。

### W4-03 实现发布后同题集复测

- **目标**：从 Schedule 创建 purpose=retest 的持久 Run，并拒绝与 baseline 不兼容的题集、来源和窗口。
- **修改/新增路径**：`backend/services/geo_monitoring_service.py`（拟新增）、`backend/routers/geo_promotion.py`（拟新增）、`backend/tests/api/test_geo_monitoring_retest.py`（拟新增）。
- **依赖**：W2-07 的 baseline、W4-01、W4-02；阻塞 W4-04。
- **不得做**：不得换题仍计算 delta，不得重叠统计窗口，不得把未发布资产纳入发布后复测。
- **TDD RED**：测试 ID：`GEO-MON-001`；先创建不同 set_hash/重叠窗口，断言 `GEO_COMPARISON_INCOMPATIBLE`；相同集合创建新 retest Run，此时服务缺失而失败。
- **实现要点**：复制 baseline 的 question_set_id/version/hash 与一致有效结果规则；来源过滤冻结到 config_hash；重复触发返回原 Run。
- **GREEN 命令**：`python -m pytest backend/tests/api/test_geo_monitoring_retest.py -v`。
- **真实表面 QA**：发布测试资产后通过 HTTP 创建并触发 Schedule，轮询复测；断言 baseline/retest 的 set 三元组一致、窗口不重叠、结果仍按来源分层。
- **证据路径**：`.omo/evidence/geo-trusted/W4-03/baseline-retest.json`（拟新增运行证据）。
- **回滚**：暂停计划并停止新复测；保留 baseline/retest Run 和结果，不改写已结束窗口。
- **完成条件**：兼容性拒绝、同题集复测、幂等和发布前置测试全部通过。

### W4-04 实现五指标 API

- **目标**：按有效结果计算 mention_rate、first_recommend_rate、average_rank、citation_rate、fact_accuracy，并返回分子、分母、排除数和 measured。
- **修改/新增路径**：`backend/services/geo_metrics_service.py`（拟新增）、`backend/routers/geo_promotion.py`（拟新增）、`backend/tests/services/test_geo_metrics.py`（拟新增）、`backend/tests/api/test_geo_metrics_routes.py`（拟新增）。
- **依赖**：W2-07、W4-03；阻塞 W4-05、W5-01。
- **不得做**：不得把失败/取消/needs_user_action/unparseable 纳入分母，不得用 0 替代未测量，不得默认混合来源。
- **TDD RED**：测试 ID：`GEO-MET-001`；先用成功/失败/无证据/无排名/未核验 fixture 断言五公式，零有效分母返回 value=null、measured=false，此时服务缺失而失败。
- **实现要点**：API 支持 source_type/provider/platform/model/window 分层；delta 仅同题集同过滤维度计算；generic_web_search 默认独立组。
- **GREEN 命令**：`python -m pytest backend/tests/services/test_geo_metrics.py backend/tests/api/test_geo_metrics_routes.py -v`。
- **真实表面 QA**：查询固定 baseline/retest 指标并独立 SQL 复算，逐字段比较 numerator/denominator/excluded/value/delta；切换来源验证不混层。
- **证据路径**：`.omo/evidence/geo-trusted/W4-04/metrics-reconciliation.json`（拟新增运行证据）。
- **回滚**：关闭 metrics 端点和缓存；指标从不可变结果重算，不修改原始数据。
- **完成条件**：五公式、零分母、部分核验、来源分层和不兼容比较测试全部通过。

### W4-05 实现 CSV/JSON 报告任务

- **目标**：持久生成包含方法、窗口、题集 hash、来源标签、指标分子分母和证据引用的 CSV/JSON 报告。
- **修改/新增路径**：`backend/services/geo_report_service.py`（拟新增）、`backend/workers/geo_report_worker.py`（拟新增）、`backend/routers/geo_promotion.py`（拟新增）、`backend/tests/api/test_geo_reports.py`（拟新增）。
- **依赖**：W4-04；阻塞 W5-02、W5-05。
- **不得做**：不得导出凭据、完整敏感回答或跨用户附件，不得把 source_type 改写为更高可信标签。
- **TDD RED**：测试 ID：`GEO-RPT-001`；先对固定 Run 断言报告列、来源说明、排除数、下载短 TTL 和 owner 隔离，此时报告任务缺失而失败。
- **实现要点**：Report Job 持久化 request_hash；对象存储加密；CSV 防公式注入；下载经授权端点签发短期 URL。
- **GREEN 命令**：`python -m pytest backend/tests/api/test_geo_reports.py -v`。
- **真实表面 QA**：创建 CSV/JSON 报告，轮询终态并下载解析；断言行数/指标与 API 一致，非 owner/过期 URL 无法下载，文件无敏感字段。
- **证据路径**：`.omo/evidence/geo-trusted/W4-05/report-validation.json`（拟新增运行证据）。
- **回滚**：关闭报告创建并停止 worker；已生成文件按保留策略处理，审计保留且不删除源 Result/Evidence。
- **完成条件**：格式、幂等、公式注入防护、下载隔离和内容对账测试通过。

## 8. Wave 5：前端集成与最终验收

### W5-01 实现前端 API、Store、受保护入口与恢复

- **目标**：在唯一 `/geo/promotion` 入口接入全部 DTO，Store 只缓存服务端事实并按 campaign_id 刷新恢复。
- **修改/新增路径**：`frontend/src/api/modules/geo.ts`（现有）、`frontend/src/stores/geo.ts`（现有）、`frontend/src/router/index.ts`（现有）、`frontend/src/views/GEO/GeoPromotion.vue`（拟新增）、`frontend/src/views/GEO/__tests__/GeoPromotionStore.spec.ts`（拟新增）。
- **依赖**：W0-02、W0-03、W1-04、W2-07、W3-05、W4-04、W4-05；阻塞 W5-02。
- **不得做**：不得直接 axios，不得在 localStorage 伪造 Run/Job/审批/指标状态，不得生成默认随机指标。
- **TDD RED**：测试 ID：`GEO-FE-001`；先模拟刷新、切换 Campaign、任务轮询和 404，断言重新拉取服务端事实并保留 null measured 状态，此时 Store/路由未集成而失败。
- **实现要点**：snake_case DTO 与 BaseResponse 一致；轮询指数退避、页面离开不取消服务端任务；局部 UI 状态不进入业务 Store。
- **GREEN 命令**：在 `frontend/` 执行 `npm run test -- --run src/views/GEO/__tests__/GeoPromotionStore.spec.ts` 和 `npm run build`。
- **真实表面 QA**：Playwright 登录后进入 `/geo/promotion`、选择 Campaign、刷新、切换视图和重新登录；断言资源 ID/状态从 API 恢复且 console/network 无错误。
- **证据路径**：`.omo/evidence/geo-trusted/W5-01/frontend-recovery/`（拟新增运行证据）。
- **回滚**：移除新路由并关闭前端 feature flag；不清理服务端任务或业务数据。
- **完成条件**：Store/路由测试、build、changed-file diagnostics 和刷新恢复浏览器流程通过。

### W5-02 完成同一工作台五视图

- **目标**：交付品牌知识、可见度诊断、内容生产、内容资产、效果监测五视图及真实空态/错误态/证据展示。
- **修改/新增路径**：`frontend/src/views/GEO/components/KnowledgeWorkspace.vue`（拟新增）、`frontend/src/views/GEO/components/DiagnosisWorkspace.vue`（拟新增）、`frontend/src/views/GEO/components/GenerationWorkspace.vue`（拟新增）、`frontend/src/views/GEO/components/AssetWorkspace.vue`（拟新增）、`frontend/src/views/GEO/components/MonitoringWorkspace.vue`（拟新增）、`frontend/src/views/GEO/__tests__/GeoPromotionViews.spec.ts`（拟新增）。
- **依赖**：W1-05、W5-01；阻塞 W5-05。
- **不得做**：不得将未测量显示 0%，不得把通用网页观察显示为模型引用，不得用可编辑控件修改批准版本。
- **TDD RED**：测试 ID：`GEO-UI-001`；先以空 API fixture 断言 Dashboard/监测视图显示“未测量”且无随机数，再覆盖失败/无证据/needs_user_action/source 标签，此时五视图不完整而失败。
- **实现要点**：诊断展示 API/人工/浏览器/网页观察固定标签；生成展示四质量门；资产展示版本/审批/发布；监测展示五指标和报告下载；所有图表有文本摘要。
- **GREEN 命令**：在 `frontend/` 执行 `npm run test -- --run src/views/GEO/__tests__/GeoPromotionViews.spec.ts` 和 `npm run build`。
- **真实表面 QA**：Playwright 在三视口逐一访问五视图，执行问题冻结、三来源结果查看、生成失败定位、资产审批/发布、复测/报告；断言无重叠、截断、替换字符和 console error。
- **证据路径**：`.omo/evidence/geo-trusted/W5-02/five-views/`（拟新增运行证据）。
- **回滚**：按视图 feature flag 隐藏工作台；保留后端业务状态和未完成任务恢复入口。
- **完成条件**：五视图单测、build、a11y、三视口 Playwright 与 `visual-qa` 全部通过。

### W5-03 接入不可变审计与配置化限流

- **目标**：为设计列出的所有高成本写动作记录脱敏业务审计，并按用户/账号/来源实施配置化限流。
- **修改/新增路径**：`backend/core/limiter.py`（现有）、`backend/services/geo_audit_service.py`（拟新增）、`backend/routers/geo_promotion.py`（拟新增）、`backend/tests/security/test_geo_audit_rate_limit.py`（拟新增）。
- **依赖**：W1-01 及 W1-W4 全部写 API；阻塞 W5-05。
- **不得做**：不得用分析事件代替业务审计，不得记录正文/Cookie/Token/密码/完整回答，不得让限流重试重复扣费或写结果。
- **TDD RED**：测试 ID：`GEO-AUD-001`；先对知识审批、采样、浏览器开关、生成、资产审批、发布、监测、报告逐一断言审计和 429 Retry-After，此时覆盖不完整而失败。
- **实现要点**：审计仅含 ID、状态、计数、耗时、错误码和 request_id；唯一键防重复；限流值由配置注入并区分 user_id/credential_ref/source_type。
- **GREEN 命令**：`python -m pytest backend/tests/security/test_geo_audit_rate_limit.py -v`，再执行 `python -m pytest backend/tests/ -v`。
- **真实表面 QA**：以测试配额连续调用高成本端点，查询审计并扫描捕获日志；断言阈值内成功、超限 429、无重复副作用和敏感内容。
- **证据路径**：`.omo/evidence/geo-trusted/W5-03/audit-rate-limit.json`（拟新增运行证据）。
- **回滚**：关闭相关 feature flag 并恢复上一个限流配置；审计表保持不可变，不执行删除。
- **完成条件**：全部动作审计、脱敏、唯一性、限流和无重复副作用测试通过。

### W5-04 执行遗留回填与兼容迁移

- **目标**：幂等回填 Brand 关联、资产溯源、CitationTrack/History 和旧发布记录，并保留兼容读取。
- **修改/新增路径**：`backend/alembic/versions/*_geo_trusted_closed_loop.py`（拟新增）、`backend/services/geo_legacy_backfill.py`（拟新增）、`backend/tests/migrations/test_geo_legacy_backfill.py`（拟新增）、`backend/models/db_models.py`（现有）。
- **依赖**：W1-01、W2-02、W4-01；阻塞 W5-05。
- **不得做**：不得把遗留 CitationTrack/History 推断成具体模型，不得把无回执旧发布映射 published，不得删除旧事实、原始回答、Evidence、批准版本或审计。
- **TDD RED**：测试 ID：`GEO-MIG-001`；先用旧数据 fixture 断言 Citation 回填固定为 `generic_web_search/observed`、checkpoint 可重跑、无回执发布非 published，此时回填器缺失而失败。
- **实现要点**：按用户批次、源 ID 和 hash 建 checkpoint；brand_profile 先 nullable 回填校验后再唯一非空；旧记录只读映射保留方法说明。
- **GREEN 命令**：`python -m pytest backend/tests/migrations/test_geo_legacy_backfill.py -v`，并在 PostgreSQL/SQLite 各执行含旧数据 `alembic upgrade head`。
- **真实表面 QA**：对两种数据库快照执行 dry-run、正式回填和重复回填，比较行数/hash/孤儿 FK/状态；随后查询旧引用与发布 API 展示标签。
- **证据路径**：`.omo/evidence/geo-trusted/W5-04/legacy-backfill-reconciliation.json`（拟新增运行证据）。
- **回滚**：生产只关闭 feature flag、停止 worker 并做前向修复；可撤销映射引用但保留 checkpoint、源记录和全部用户事实，不做破坏性 downgrade。
- **完成条件**：双数据库、幂等重跑、跨用户关联、generic_web_search/observed 和旧发布保守映射测试通过。

### W5-05 执行端到端、视觉与相邻回归验收

- **目标**：自动验证完整闭环、14 个关键场景、响应式五视图和既有 GEO/发布接口无回归。
- **修改/新增路径**：`frontend/e2e/geo-trusted-closed-loop.spec.ts`（拟新增）、`frontend/playwright.config.ts`（拟新增）、`backend/tests/e2e/test_geo_trusted_closed_loop.py`（拟新增）、`autograph-content-sdk/tests/test_geo_optimizer.py`（现有）、`backend/tests/integration/test_publishing_routes.py`（现有）。
- **依赖**：W5-02、W5-03、W5-04 及所有前置任务；阻塞最终交付。
- **不得做**：不得使用真实凭据/账号，不得以截图人工判断替代断言，不得删除失败测试，不得忽略 console/network error。
- **TDD RED**：测试 ID：`GEO-REG-001`；先写完整用户旅程和既有 GEO analyze/optimize/publishing 回归，至少一个未实现节点失败并保存 RED 输出，随后才补实现。
- **实现要点**：fixture 覆盖 14 个契约测试 ID；Playwright 断言 URL/状态/文本/DOM/a11y/console/network；截图用于证据而非唯一判定；测试后清理用户、Run、资产、附件和端口。
- **GREEN 命令**：根目录执行 `python -m pytest backend/tests/ -v`、`python -m pytest autograph-content-sdk/tests/ -v`；`frontend/` 执行 `npm run test -- --run`、`npm run build`、`npx playwright test e2e/geo-trusted-closed-loop.spec.ts`。
- **真实表面 QA**：加载 `playwright` 与 `visual-qa`，在 1440x900、1024x768、390x844 完成品牌事实 -> Snapshot -> baseline 三来源 -> 生成/质量门 -> 审批 -> 发布 -> 同题集复测 -> 指标/报告；逐视口断言无重叠、裁切和错误。
- **证据路径**：`.omo/evidence/geo-trusted/W5-05/final/`（拟新增运行证据）。
- **回滚**：仅清理测试 fixture、测试对象存储和本地服务；不得删除生产事实或历史证据，功能回滚走 feature flag。
- **完成条件**：全部自动命令退出 0，14 个关键场景、五视图三视口、a11y、console/network、清理收据和 changed-file diagnostics 均通过。

## 9. 需求追踪矩阵

| 需求 | 设计章节 | Wave | 开发任务 | 自动测试 ID | 真实表面 QA |
|---|---|---|---|---|---|
| 企业品牌知识库 | 5.1、6.2-6.3、7.1、9.3 | Wave 1、5 | W1-01、W1-02、W1-03、W1-04、W1-05、W5-02 | `GEO-KB-001`、`GEO-SEC-001` | 两测试账号完成修订审核与 Snapshot，待审/过期禁选且附件跨用户 404 |
| 真实模型可见度诊断 | 5.2、6.4、7.2-7.3、8、9.3 | Wave 2、5 | W2-01、W2-02、W2-03、W2-04、W2-06、W2-07、W5-02 | `GEO-SRC-001`、`GEO-DIA-001`、`GEO-BRW-002` | 同一 frozen set 运行三来源并切换筛选，核对标签、分子分母与 Evidence |
| GEO 内容生产 | 5.3、6.5、9.3 | Wave 3、5 | W3-01、W3-02、W3-03、W3-05、W5-02 | `GEO-GEN-001`、`GEO-GEN-002` | 四类型生成后定位质量失败；video_script 无媒体文件，无来源事实不能提交 |
| 审核与资产管理 | 5.4、7.4、9.3 | Wave 3、5 | W3-03、W3-04、W3-05、W5-02 | `GEO-AST-001`、`GEO-API-001` | 审批版本后编辑产生新 draft，原 hash/审核记录不变，只有 approved 可发布 |
| 发布后监测 | 5.5、7.5、9.3、13 | Wave 4、5 | W4-01、W4-02、W4-03、W4-04、W4-05、W5-02 | `GEO-PUB-001`、`GEO-MON-001`、`GEO-MET-001` | 可核验发布后按同题集复测，五指标与 SQL 对账，零分母显示未测量并导出报告 |
| model_api 采样 | 8.1-8.2 | Wave 2 | W2-02、W2-03、W2-07 | `GEO-SRC-001` | 本地供应商 stub 返回 API 模型样本，provider/model/原始 Evidence 可见且不出现消费者 App 标签 |
| manual_import 采样 | 8.1、8.3 | Wave 2 | W2-02、W2-04、W2-07 | `GEO-IMP-001` | 同一 CSV 重复上传返回原批次，逐行错误与原附件可追溯且不猜测来源 |
| browser_automation 采样 | 8.1、8.4、12.3 | Wave 2 | W2-02、W2-05、W2-06、W2-07 | `GEO-BRW-001`、`GEO-BRW-002` | 测试平台 stub 验证双开关/allowlist/账号串行，CAPTCHA 转 needs_user_action 且无规避/自动重试 |

14 个强制场景由以下唯一测试 ID 闭合：`GEO-KB-001`、`GEO-SEC-001`、`GEO-SRC-001`、`GEO-IMP-001`、`GEO-BRW-001`、`GEO-BRW-002`、`GEO-DIA-001`、`GEO-GEN-001`、`GEO-AST-001`、`GEO-PUB-001`、`GEO-MON-001`、`GEO-MET-001`、`GEO-UI-001`、`GEO-REG-001`。

## 10. 最终验收

最终验收仍为“待开发”，只能由执行代理基于命令和真实表面断言判定，不依赖人工验收：

1. 运行所有任务列出的定向 RED/GREEN 测试，并保留先失败后通过的输出；不得删除、skip 或放宽失败测试。
2. 运行 `python -m pytest backend/tests/ -v` 和 `python -m pytest autograph-content-sdk/tests/ -v`；在 `frontend/` 运行 `npm run test -- --run`、`npm run build` 和 Playwright 全流程。
3. 对全部 changed Python/TypeScript/Vue 文件逐文件执行 `lsp_diagnostics`，新增 error 为 0；CI 中不得使用允许失败掩盖新增文件错误。
4. PostgreSQL/SQLite 均完成空库和含旧数据 upgrade；只在无业务数据 fixture 验证对称 downgrade。生产回滚固定为 feature flag + 停止 worker + 前向修复迁移，不删除事实、原始回答、Evidence、批准版本、审计或回填 checkpoint。
5. 浏览器自动化验收必须证明 ToS checklist、管理员开关、用户授权、allowlist、envelope encryption、账号串行、退避、`needs_user_action`、禁止 stealth/反检测/验证码规避且 CI 无真实账号。
6. Playwright 在三个视口完成完整闭环，断言五视图、14 个关键场景、a11y、来源标签、空态、console/network、下载授权和测试数据/端口清理；截图只作证据，不作唯一通过依据。
7. 只有 `published` 进入真实发布成功分子；`recorded_only` 仅按设计进入终态分母。失败采样不进入指标分母，未测量返回 null，不生成随机数。
8. 最终证据目录包含每项命令、stdout、exit code、HTTP/数据库对账、Playwright trace/screenshot 和清理收据；全部机器断言通过后才可将对应实现任务从“待开发”更新为完成。
