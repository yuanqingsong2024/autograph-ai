# geo-trusted-closed-loop - Work Plan

## TL;DR (For humans)
<!-- Fill this LAST, after the detailed plan below is written, so it summarizes the REAL plan. -->
<!-- Plain English for a non-engineer: NO file paths, NO todo numbers, NO wave/agent/tool names. -->

**What you'll get:** 一份覆盖五项核心能力的可信 GEO 闭环详细设计，以及一份可以直接交给开发团队执行的任务文档；文档导航和需求追踪也会同步补齐。

**Why this approach:** 复用项目已有的 GEO、内容版本、发布和引用基础，把企业事实源与可追溯采样补入同一业务闭环；官方接口、人工导入和浏览器采样统一留证但严格区分可信来源。

**What it will NOT do:** 本轮不修改业务代码，不加入自动建站、视频成片、爆文复刻、商业媒体供应链或复杂组织权限，也不承诺 AI 推荐、排名、引用或收录。

**Effort:** Medium
**Risk:** Medium - 浏览器自动化涉及第三方平台规则、登录态安全与长期适配稳定性，必须作为默认关闭的受控来源。
**Decisions to sanity-check:** 一个品牌事实源绑定一个推广活动；内容生成冻结知识快照；同一问题集才能进行前后对比；浏览器遇到验证码或风控时转人工处理而非绕过。

Your next move: 在独立工作会话中按本计划生成两份正式产品文档。完整执行细节如下。

---

> TL;DR (machine): 中等工作量、中等风险；交付详细设计、开发任务文档及导航追踪，不实施产品代码。

## Scope
### Must have
- 新增 `docs/architecture/geo-trusted-closed-loop-design.md`，完整设计企业品牌知识库、真实模型可见度诊断、GEO 内容生产、审核与资产管理、发布后监测五个组件。
- 设计必须复用 `geo-seo-detailed-design.md` 已确定的 `/api/v1/geo-promotion` 聚合、`router -> service -> repository -> db_models` 分层、用户隔离、不可变资产版本、发布记录、引用观察与审计边界，不建立平行子系统。
- 设计必须明确三类采样来源：`model_api`、`manual_import`、`browser_automation`；遗留通用网页搜索保留为 `generic_web_search`，不得计作具体模型采样。
- 设计必须给出实体关系、字段级数据字典、索引/唯一约束、状态机、API 请求响应、错误语义、幂等/并发、凭据安全、指标公式、前端信息架构、迁移和回滚。
- 新增 `docs/roadmap/geo-trusted-closed-loop-development-tasks.md`，把设计拆为可交给开发代理执行的文件级任务；每个生产任务均包含 TDD RED/GREEN、真实表面 QA、证据路径、依赖、回滚和完成条件。
- 更新 `docs/README.md`，将两份文档放入现有 architecture/roadmap 导航，并建立两份新文档之间的双向相对链接。
- 文档与任务一律中文；代码标识符、API 路径、状态值保持英文。

### Must NOT have (guardrails, anti-slop, scope boundaries)
- 不修改 `backend/`、`frontend/`、`autograph-content-sdk/`、数据库迁移或运行配置；本计划只交付文档。
- 不加入自动建站、第一方公开内容页、AI 视频成片、爆文复刻、151 家媒体供应链、复杂组织级 RBAC、计费或市场功能。
- 不承诺 AI 推荐、排名、引用或收录；不把模型 API 结果描述为消费者端 App 实测，不把浏览器自动化描述为官方 API。
- 不设计反检测、验证码绕过、风控规避、隐形浏览器补丁或 Cookie 导出；浏览器采样只允许常规自动化、用户授权登录态和平台级显式开关。
- 不复制 GitCC 宣传文案或未经核验的外部仓库设计；所有契约以本仓库代码与本计划决策为准。
- 不新建第三份重复规划文档，不改写历史远期路线图的完成状态，不声称尚未实现的能力已经上线。

## Verification strategy
> Zero human intervention - all verification is agent-executed.
- Test decision: 文档本身属于 TDD 豁免项，不新增生产测试；但开发任务文档必须规定未来所有生产变更使用 `pytest`、Vitest/Vue Testing Library 与 Playwright 执行 RED -> GREEN -> 真实表面验证。
- 文档结构验证：使用 `python -c` 读取 Markdown，断言必需章节、五组件、四种 `source_type`、状态机、API 前缀、安全边界、指标公式、所有开发任务字段和双向链接均存在。
- 路径/链接验证：使用 `python -c` 解析新增/修改 Markdown 中的相对链接并断言目标存在；使用 `rg` 检查引用的现有代码/文档路径，不允许虚构文件被描述为“已有”。
- 交叉一致性验证：同一状态、枚举、表名、API 路径、任务 ID、验收测试 ID 在设计文档和开发任务文档中必须完全一致。
- Evidence: <attemptDir>/task-<N>-geo-trusted-closed-loop.<ext> (attemptDir = currentAttemptDir from 'omo ulw-loop status --json', .omo/evidence/ulw/<session>/<goalId>/a<attempt>; outside ulw-loop use .omo/evidence/)

## Execution strategy
### Parallel execution waves
> Target 5-8 todos per wave. Fewer than 3 (except the final) means you under-split.
- Wave 1：任务 1，先写完整设计文档；这是后续任务拆解的唯一契约事实源。
- Wave 2：任务 2，根据已完成设计生成开发任务文档，不允许并行猜测尚未落盘的契约。
- Wave 3：任务 3，更新导航、执行双向追踪与链接验证；不得顺手整理其他文档。
- Final：F1-F4 并行只读核验，全部通过后才可交付。

### Dependency matrix
| Todo | Depends on | Blocks | Can parallelize with |
| --- | --- | --- | --- |
| 1 | - | 2, 3 | - |
| 2 | 1 | 3 | - |
| 3 | 1, 2 | F1-F4 | - |
| F1 | 1-3 | 完成交付 | F2, F3, F4 |
| F2 | 1-3 | 完成交付 | F1, F3, F4 |
| F3 | 1-3 | 完成交付 | F1, F2, F4 |
| F4 | 1-3 | 完成交付 | F1, F2, F3 |

## Todos
> Implementation + Test = ONE todo. Never separate.
<!-- APPEND TASK BATCHES BELOW THIS LINE WITH edit/apply_patch - never rewrite the headers above. -->
- [x] 1. 编写可信 GEO 闭环详细功能设计文档
  What to do / Must NOT do: 新增 `docs/architecture/geo-trusted-closed-loop-design.md`。文档首部标明“状态：设计完成，待开发”和本期边界；依次包含目标与非目标、术语与可信度等级、现状复用、总体架构、五组件功能规格、数据模型、状态机、API、双通道采样、前端信息架构、安全合规、指标、迁移回滚、测试验收、风险与开放限制。不得写功能已实现，不得重做自动建站设计。
  Parallelization: Wave 1 | Blocked by: - | Blocks: 2, 3
  References (executor has NO interview context - be exhaustive): `docs/architecture/geo-seo-detailed-design.md:18-39`（分层与前端约束）、`:63-73`（现有模块边界）、`:93-155`（资产/发布/观察/审计模型）、`:157-196`（状态机）、`:198-262`（API 和 DTO）、`:318-342`（前端状态与安全）；`backend/models/db_models.py:29-68`（用户隔离与配置）、`:110-168`（内容版本与发布）、`:420-500`（遗留引用结构）；`backend/routers/geo.py:41-59,84-168`（现有分析契约）、`:483-712`（人工品牌提及）、`:720-904`（优化能力）；`backend/services/citation_tracker_service.py:19-105,201-349`（当前平台伪标签风险）；`backend/routers/publishing.py:70-191,199-302,394-457`（记录模式与成功指标问题）。
  Acceptance criteria (agent-executable): 文档必须明确以下决策且名称唯一：① 聚合根延用 `GEOCampaign` 并关联一个 `GEOBrandProfile`；② 知识域使用 `GEOKnowledgeBase`、`GEOKnowledgeEntry`、不可变 `GEOKnowledgeRevision`、`GEOKnowledgeSource`、冻结已审核修订集合的 `GEOKnowledgeSnapshot`；③ 诊断域使用 `GEOQuestionSet`、`GEOQuestion`、`GEOSamplingRun`、`GEOSamplingResult`、`GEOEvidenceAttachment`；④ 生成任务绑定 `knowledge_snapshot_id + question_ids`，输出到既有 GEO asset/version 体系；⑤ 复测必须冻结同一 question set 和统计窗口。表字段、外键、索引、唯一约束、时间 UTC、JSON 使用边界必须逐表列出。
  Acceptance criteria (agent-executable): 知识条目类型固定覆盖 `brand_fact/product/service/case/qualification/prohibited_claim/competitor`；审核状态固定为 `draft/pending_review/approved/rejected/expired`；只有 `approved` 且未过期 revision 可进入 snapshot；snapshot 创建后不可修改，生成内容保存 snapshot hash。
  Acceptance criteria (agent-executable): 资产主状态固定为 `draft/pending_review/approved/published/monitoring`；驳回从 `pending_review` 返回 `draft` 并记录理由；审批后版本不可改，任何编辑创建新版本；只有 `approved` 版本可发布。发布执行状态至少区分 `queued/publishing/published/failed/awaiting_manual_confirmation/recorded_only`，只有 `published` 计入真实发布成功率。
  Acceptance criteria (agent-executable): 采样适配器统一定义 `validate_config/capabilities/sample/health` 契约。`model_api` 必须标注供应商、模型与“API 模型样本”；`manual_import` 必须保存导入批次、操作者与附件；`browser_automation` 默认关闭、逐平台启用、每账号并发 1、常规限速、失败显式落库、不得绕过验证码/风控；`generic_web_search` 仅作为遗留网页观察。四类来源不得互相提升可信等级。
  Acceptance criteria (agent-executable): 浏览器登录态只允许复用现有加密配置/受控凭据存储，API 仅返回 configured/enabled/last_verified，日志和审计不含 Cookie、Token、原始凭据；截图/原始回答进入证据附件并按用户隔离。官方 API 与浏览器适配器均使用持久化 run/result，不用 `BackgroundTasks` 承载不可恢复长任务。
  Acceptance criteria (agent-executable): 私有 API 统一 `/api/v1/geo-promotion`，至少覆盖 brands、knowledge entries/revisions/sources/snapshots、question sets/questions、sampling runs/results、manual imports、browser adapters/config status、generation jobs、asset review、publication execution、monitoring schedules、metrics/reports；逐端点写明方法、路径、请求、响应、状态码、幂等键、鉴权和错误码。浏览器凭据不得通过普通业务 DTO 回传。
  Acceptance criteria (agent-executable): 前端采用一个受保护入口 `/geo/promotion`，在同一工作台提供“品牌知识、可见度诊断、内容生产、内容资产、效果监测”五个视图；Store 只缓存服务端事实，刷新可按 campaign 恢复；所有“未测量/采样失败/无证据”为空态，不得用随机值。
  Acceptance criteria (agent-executable): 指标公式逐项定义分母和未测量处理：`mention_rate=提及品牌的有效结果/有效采样结果`、`first_recommend_rate=品牌排名为1的有效结果/有效采样结果`、`average_rank=仅在已提及结果上求平均`、`citation_rate=含可解析引用的有效结果/有效采样结果`、`fact_accuracy=核验正确事实数/已核验事实总数`；失败、取消、未核验不得进入分母，API/人工/浏览器必须可分层筛选，跨期对比必须使用同一冻结问题集。
  Acceptance criteria (agent-executable): 生成类型仅设计 `article/faq/product_comparison/video_script`；`video_script` 只生成脚本、分镜和素材建议，不生成视频。生成后质量门包含事实一致性、来源覆盖、品牌禁用表述、GEO 结构四类检查；无来源事实必须标记并阻止提交审核。
  Acceptance criteria (agent-executable): 使用 `python -c` 断言文档至少包含上述 15 个一级/二级主题、五组件名称、四个 `source_type`、六个发布状态、五个指标公式和“不承诺 AI 推荐、排名、引用或收录”；命令退出码为 0，输出保存到 `<attemptDir>/task-1-design-structure.txt`。
  QA scenarios (name the exact tool + invocation): Happy：`python -c` 读取设计文档，解析标题和代码标识，断言实体、状态、API、公式和五视图全部存在；Evidence `<attemptDir>/task-1-design-structure.txt`。Failure：脚本额外断言文档不含“保证推荐”“已实现 151 家媒体”“绕过验证码”“自动生成视频”等越界承诺；任一命中退出 1；Evidence `<attemptDir>/task-1-design-guardrails.txt`。
  Commit: N | 用户未明确要求提交；不得创建 Git commit

- [x] 2. 编写文件级开发任务与依赖文档
  What to do / Must NOT do: 新增 `docs/roadmap/geo-trusted-closed-loop-development-tasks.md`，首部链接任务 1 的设计文档并声明其为本任务拆解的契约源。按 Wave 0 可信基线、Wave 1 知识库、Wave 2 诊断采样、Wave 3 生成与审核资产、Wave 4 发布监测、Wave 5 前端集成与最终验收组织任务。本文档只列待开发任务，不修改代码，不把规划标为已完成。
  Parallelization: Wave 2 | Blocked by: 1 | Blocks: 3
  References (executor has NO interview context - be exhaustive): `docs/architecture/geo-trusted-closed-loop-design.md`（任务 1 的完整契约）；`docs/GEO_SEO_PROMOTION_PLAN.md:130-230`（既有波次与可信指标经验）、`:254-297`（RED/GREEN/真实表面场景）、`:343-372`（迁移回滚与依赖图）、`:388-436`（QA 颗粒度）；`.github/workflows/ci.yml:19-115`（现有 CI 门禁）；`frontend/package.json:6-18,64-91`（当前无 Vitest script、已有 Playwright）；`backend/tests/integration/test_publishing_routes.py:273-308,371-403`（审批 xfail）；`docs/roadmap/implementation-tasks.md:251-259`（通用知识库尚未实现）。
  Acceptance criteria (agent-executable): 开发文档必须含不少于 24 个、编号唯一的任务，并至少覆盖：统一 ORM/Alembic 事实源；响应/认证/GEO DTO 契约；前端 Vitest 门禁；品牌/知识数据模型与迁移；知识 CRUD/审核/快照；知识工作台；问题集；采样 run/result；API 适配器；人工导入；浏览器适配器与凭据；诊断聚合；生成编排；事实质量门；资产版本与审批；发布真实状态；监测调度；复测对比；指标 API；报告导出；五视图前端；审计/限流；迁移回填；端到端/视觉 QA。
  Acceptance criteria (agent-executable): 每个任务必须包含 `目标`、`修改/新增路径`、`依赖`、`不得做`、`TDD RED`、`实现要点`、`GREEN 命令`、`真实表面 QA`、`证据路径`、`回滚`、`完成条件`；若路径尚不存在必须标为“拟新增”，不得冒充现有文件。
  Acceptance criteria (agent-executable): 明确要求执行者每个任务开工前用 CodeGraph 定位当前符号；Python/TypeScript 生产改动分别加载 programming 规则，UI 委派 `visual-engineering` 并加载 frontend/frontend-design/ui-ux-pro-max，浏览器验证加载 playwright，UI 完成后加载 visual-qa；不得委派简单单文件修改。
  Acceptance criteria (agent-executable): 测试 ID 必须唯一并至少给出以下验收场景：知识 snapshot 不包含待审/过期 revision；跨用户无法访问品牌与附件；API 样本与消费者 App 标签不混淆；重复人工导入幂等；浏览器凭据不出现在 API/日志；验证码/风控导致明确失败而非绕过；同一问题集 API/人工/浏览器结果可分层；无来源事实阻止审核；审批版本不可变；未配置渠道不得返回发布成功；发布后同问题集复测；指标分母排除失败结果；Dashboard 空数据不生成随机数；相邻现有 GEO 分析与发布接口回归通过。
  Acceptance criteria (agent-executable): 命令基线必须使用仓库真实入口：后端 `python -m pytest backend/tests/ -v`，SDK `python -m pytest autograph-content-sdk/tests/ -v`，前端新增后使用 `npm run test -- --run`，类型诊断按 changed-file `lsp_diagnostics`，构建 `npm run build`，UI/流程使用 Playwright；不得继续使用 CI 的 `vue-tsc || true` 作为新增文件类型正确性的证明。
  Acceptance criteria (agent-executable): 开发任务依赖图必须保证：契约/测试门禁 -> 数据模型迁移 -> repository/service/API -> 前端；知识 snapshot 先于生成；问题集与 run/result 先于三类采样适配器；审批先于真实发布；发布与基线 run 先于复测指标。可并行项只能在不同文件所有权且契约已冻结后并行。
  Acceptance criteria (agent-executable): 数据迁移要求 PostgreSQL/SQLite 均可执行 upgrade；downgrade 对可恢复 schema 对称，但不得删除用户事实、原始回答、证据、已批准版本和审计记录，生产回滚采用 feature flag + 前向修复迁移。遗留 `CitationTrack/History` 只能回填为 `generic_web_search/observed`。
  Acceptance criteria (agent-executable): 浏览器自动化任务必须要求：平台 ToS/合规检查清单、管理员开关、用户授权、域名 allowlist、会话加密、每账号串行、退避限速、CAPTCHA/二次验证状态 `needs_user_action`、无 stealth/反检测；真实 QA 只使用测试账号和平台允许的测试环境，不能在 CI 使用真实账号。
  Acceptance criteria (agent-executable): 使用 `python -c` 统计开发文档任务块，断言任务数 >=24、所有 ID 唯一、每块包含 11 个必需字段、所有测试 ID 唯一、所有 Wave 和依赖图存在；输出保存到 `<attemptDir>/task-2-task-schema.txt`。
  QA scenarios (name the exact tool + invocation): Happy：运行结构脚本并抽样解析每个 Wave 的首尾任务，所有字段/依赖/命令齐全，退出 0；Evidence `<attemptDir>/task-2-task-schema.txt`。Failure：运行守卫脚本，若出现无测试的生产任务、真实凭据、`@ts-ignore`/`as any`、删除失败测试、浏览器反检测、未审批发布、把 recorded_only 计作成功、人工验证步骤，任一命中退出 1；Evidence `<attemptDir>/task-2-task-guardrails.txt`。
  Commit: N | 用户未明确要求提交；不得创建 Git commit

- [x] 3. 建立文档导航、双向追踪和最终一致性
  What to do / Must NOT do: 修改 `docs/README.md`，在 architecture 与 roadmap 区分别加入两份新文档；为两份新文档添加双向相对链接和“需求 -> 设计章节 -> 开发 Wave/任务 -> 测试 ID”追踪矩阵。只修复本次新增链接和引用，不清理其他历史文档、不改历史完成度。
  Parallelization: Wave 3 | Blocked by: 1, 2 | Blocks: F1-F4
  References (executor has NO interview context - be exhaustive): `docs/README.md:1-78`（文档导航和命名规范）；`docs/architecture/geo-trusted-closed-loop-design.md`；`docs/roadmap/geo-trusted-closed-loop-development-tasks.md`；`docs/architecture/geo-seo-detailed-design.md:364-378`（关键决策和验收映射范式）；`docs/GEO_SEO_PROMOTION_PLAN.md:438-458`（需求追踪与执行约束范式）。
  Acceptance criteria (agent-executable): 追踪矩阵恰好覆盖五个用户功能，每个功能至少映射一个设计章节、一个开发 Wave、两个开发任务 ID、一个自动化测试 ID和一个真实表面 QA；双通道采样单独映射 API、人工导入、浏览器自动化三个任务与安全测试。
  Acceptance criteria (agent-executable): 使用 `python -c` 从三份修改文档中提取 Markdown 相对链接，以各自目录解析并断言目标存在；禁止 `file://`、绝对本机路径和失效锚点；输出 `<attemptDir>/task-3-links.txt`。
  Acceptance criteria (agent-executable): 使用 `python -c` 抽取两个新文档中的反引号标识符集合，对共同表名、状态、`source_type`、API 前缀和测试 ID做差集；契约标识差异为 0，输出 `<attemptDir>/task-3-contract-diff.txt`。
  Acceptance criteria (agent-executable): `git diff --check -- docs/README.md docs/architecture/geo-trusted-closed-loop-design.md docs/roadmap/geo-trusted-closed-loop-development-tasks.md` 退出 0；`git diff --name-only` 中本任务新增修改仅限这三份产品文档和 `.omo/` 规划产物，任何其他产品文件变动必须证明为用户既有修改且不得纳入本次交付。
  QA scenarios (name the exact tool + invocation): Happy：运行链接解析、契约差异和 `git diff --check`，三者全部退出 0；Evidence `<attemptDir>/task-3-links.txt`、`<attemptDir>/task-3-contract-diff.txt`、`<attemptDir>/task-3-diff-check.txt`。Failure：脚本断言设计/开发文档均未把范围外功能列入 Must Have，且没有“已上线/已完成/保证推荐/151 家”虚假状态；任一命中退出 1；Evidence `<attemptDir>/task-3-scope-guard.txt`。
  Commit: N | 用户未明确要求提交；不得创建 Git commit

## Final verification wave
> Runs in parallel after ALL todos. ALL must APPROVE. Surface results and wait for the user's explicit okay before declaring complete.
- [x] F1. 计划合规审计：读取正式计划与三份实际产品文档，运行 `python - <<'PY'`（脚本输入固定为 `.omo/plans/geo-trusted-closed-loop.md`、`docs/README.md`、`docs/architecture/geo-trusted-closed-loop-design.md`、`docs/roadmap/geo-trusted-closed-loop-development-tasks.md`），逐项断言计划中的三个实施任务均有对应产物、任务 1 的五组件/四来源/状态/API/公式断言全满足、任务 2 的 >=24 个任务及 11 字段全满足、任务 3 的追踪矩阵/双向链接全满足；缺任一条件打印 `REJECT: <condition>` 并退出 1，全部满足打印 `APPROVE` 并退出 0。把完整命令、stdout、exit code 和逐条件布尔表写入 `<attemptDir>/final-plan-compliance.md`；文件末行必须为 `VERDICT: APPROVE`，否则阻塞交付。
- [x] F2. 文档契约质量审查：运行一个自包含的 `python - <<'PY'`，固定读取 `docs/architecture/geo-trusted-closed-loop-design.md` 与 `docs/roadmap/geo-trusted-closed-loop-development-tasks.md`，逐项生成七个确定性审计结果：①数据规范化：逐个实体断言主键、外键、用户隔离键、时间字段、唯一约束及 JSON 边界齐全；②状态机完整性：解析 Mermaid/代码块中的状态，断言每个非终态有出口、终态已注明、非法迁移有错误码；③API 可实现性：逐行解析 API 表，断言每个写接口有鉴权、请求 DTO、成功码、稳定错误码与幂等策略；④采样证据语义：断言四种 `source_type` 的可信标签、禁止升级规则和原始证据字段均存在；⑤并发幂等：断言 snapshot、导入、sampling run、审批、发布与复测分别具有唯一键/请求哈希/锁或条件更新策略；⑥安全：断言用户隔离、凭据加密/掩码、日志脱敏、附件访问控制、浏览器 allowlist/串行/限速/`needs_user_action`/禁止绕过全部存在；⑦指标数学：解析五个公式，断言分子、分母、失败排除、未测量、来源分层与同问题集跨期条件齐全。脚本把每项的 `PASS/FAIL`、命中文档行号和失败断言写入 `<attemptDir>/final-contract-audit.json`，并生成 `<attemptDir>/final-design-quality.md`；任一 FAIL 打印失败项并退出 1，七项均 PASS 时退出 0 且文件末行写 `VERDICT: APPROVE`。该核验不得依赖任何子代理、网络服务或未在仓库声明的工具。
- [x] F3. 真实文档表面 QA：在 `frontend/` 运行 `node - <<'NODE'`，使用项目已有 `markdown-it` 依赖，把三份 Markdown 按原目录镜像渲染为 `<attemptDir>/rendered/docs/index.html`、`<attemptDir>/rendered/docs/architecture/geo-trusted-closed-loop-design.html`、`<attemptDir>/rendered/docs/roadmap/geo-trusted-closed-loop-development-tasks.html`。渲染器只对这三份文件之间的相对 `.md` 链接做确定性重写：`docs/README.md` 的 `./architecture/...md` 与 `./roadmap/...md` 分别改为同路径 `.html`，设计与任务文档的互链按各自目录解析后改为对应镜像 `.html`；其他历史链接不进入本次点击清单。模板保留标题、表格、代码块，并为 Mermaid fence 添加可见 `data-language="mermaid"` 标识。运行 `python -m http.server 8765 --directory <attemptDir>/rendered`，记录 PID；使用 Chrome DevTools 依次访问 `http://127.0.0.1:8765/docs/index.html`、`/docs/architecture/geo-trusted-closed-loop-design.html`、`/docs/roadmap/geo-trusted-closed-loop-development-tasks.html`，从渲染后 DOM 选择仅指向这三页的链接并逐一点击，断言每个目标 HTTP 200、最终 URL 与重写目标一致、页面主标题非空、中文替换字符 `�` 数为 0、每张 Markdown 表渲染为 `<table>`、每个 fence 渲染为 `<pre><code>`、Mermaid 块内容可见且不溢出容器；在 1440x900 与 390x844 各截图三页到 `<attemptDir>/screenshots/`。检查 Chrome console 无 error。最后 `kill <PID>` 并以 `lsof -i :8765` 无监听作为清理收据写入 `<attemptDir>/final-doc-qa.md`；全部断言通过、6 张截图存在、清理成功且末行 `VERDICT: APPROVE` 才通过。
- [x] F4. 范围忠实度：运行 `git diff --name-only -- docs .omo/plans/geo-trusted-closed-loop.md` 并用 `python - <<'PY'` 断言本计划执行产生的产品文档路径恰为 `docs/README.md`、`docs/architecture/geo-trusted-closed-loop-design.md`、`docs/roadmap/geo-trusted-closed-loop-development-tasks.md`；工作树中其他既有改动只记录、不归因、不修改。脚本扫描两份新文档，断言五项功能与 `model_api/manual_import/browser_automation` 均在 Scope IN，自动建站、AI 视频成片、爆文复刻、151 家媒体、复杂组织 RBAC 均在 Scope OUT，且不存在“保证推荐/保证排名/保证引用/绕过验证码/反检测/stealth/已上线/已完成”等越界表达；再断言开发任务的完成条件均由 agent 可执行命令或浏览器操作验证，不含“人工确认后视为通过”。stdout、exit code、发现的其他既有改动列表写入 `<attemptDir>/final-scope-fidelity.md`；exit 0 且末行 `VERDICT: APPROVE` 才通过。

## Commit strategy
- 本计划不创建 Git commit，因为用户只授权生成规划和文档，未明确授权提交。
- 后续若用户明确要求提交，文档交付保持一个原子提交：`docs(geo): 补充可信GEO闭环设计与开发任务`；提交前按仓库历史重新核对消息风格。
- 不把 `.omo/` 运行证据、临时截图或无关工作树修改纳入提交。

## Success criteria
- 三份产品文档变更存在且可阅读：一份新增详细设计、一份新增开发任务、一个更新后的文档导航。
- 详细设计对五个功能、四种来源、数据模型、状态机、API、前端、安全、指标、迁移和验收没有遗留决策空洞。
- 开发任务文档包含不少于 24 个文件级任务，每项具备 TDD、真实表面 QA、证据、依赖和回滚，执行代理无需再采访用户。
- 所有相对链接有效，共享契约标识无差异，五功能需求追踪闭合。
- 文档明确 API/人工导入/浏览器自动化的证据等级和合规边界，不含随机指标、伪平台引用或推荐保证。
- `git diff --check`、结构验证、链接验证、契约差异验证全部退出 0；F1-F4 全部无条件 APPROVE。
