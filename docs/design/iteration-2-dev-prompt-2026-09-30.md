# 开发执行 Prompt · autograph.ai 迭代 0 收尾 + 迭代 2（F8–F12）（2026-09-30）

> 用法：把下方「=== PROMPT START ===」到「=== PROMPT END ===」之间的全部内容发给开发团队。

=== PROMPT START ===

## 致开发团队

请按设计文档完成 **迭代 0（F1–F7 收尾门槛）**，再按顺序实现 **迭代 2 F8–F12**。技术栈：FastAPI + SQLAlchemy + Alembic / Vue 3 + TypeScript + Element Plus + Pinia。一切**以代码实证为准**：不臆测、不造假数据、不做无关重构。

## 仓库与基线

- 路径：`/Volumes/software/new-code/autograph.ai`
- 设计基线：`feat/f7-smoke-e2e` @ `ad0d4540`（F1–F7 堆叠链顶端）；`develop` = `69d1567c`，F1–F7 **尚未合入**。
- 开工前记录实际 sha：`git log -1 --format='%h %s' feat/f7-smoke-e2e`、`git log -1 --format='%h %s' develop`、`git status --short`。
- 工作区里如果有上一轮返工的**未提交**改动（`ai_generation.py`、`quota_engine.py`、`test_ai_generation_routes.py`、未跟踪的 `tests/unit/test_quota_gate.py`），先审阅这些改动，再决定纳入还是回退，**不要直接丢弃**。设计文档 §1.2 G0-1/G0-2 已指出：这批返工没有命中 422 的根因。
- `feat/f8-prod-acceptance` 是工具误建的游离分支（= `ad0d4540`）。**不要使用、不要删除**；迭代 2 分支**不要复用这个名字**。

## 开工前必读（按顺序）

1. `docs/design/iteration-2-design-2026-09-30.md` 是**本任务唯一的需求来源**：
   - §0 基线与新发现 N1–N13；
   - §1 迭代 0 门槛 G0-1～G0-12；
   - §3–§7 F8–F12，每项含 现状 / 用户流程 / UI / API / 迁移 / 实现要点 / 测试 / 验收 / Out of scope / 依赖 / 风险；
   - §8 全局约束，§9 排期。
2. `docs/design/feature-design-2026-09-29.md`：F1–F7 原设计，迭代 0 补测试时对照其中各 §测试。
3. `docs/design/product-optimization-plan.md`：AG-OPT-001～010。
4. 文档中每个「⚠️ 实施前确认」：先用 `rg` 或读代码确认，再动手。确认结果写进该提交的说明。结论与设计冲突时，按下方「停下」规则处理。

## 测试命令（必须用项目 venv，不得用系统 python）

```bash
cd /Volumes/software/new-code/autograph.ai/backend
/Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest -q            # 全量
/Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest -m smoke -q   # 冒烟
/Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m alembic heads        # 含迁移时：必须 1 个 head
# 含迁移时：用临时 SQLite 库（DATABASE_URL 指向 /tmp 下文件，⚠️ 以项目配置方式为准）跑 upgrade head → downgrade -1 → upgrade head；不得动用户真实库

cd /Volumes/software/new-code/autograph.ai/frontend
npm run typecheck
npm run test
npm run lint:ci      # 只检查；不要跑会 --fix 全仓的 npm run lint
```

如果全量 pytest 卡在某个依赖网络的用例（例如 `test_trending_resilience_routes`）超过 10 分钟，可以加 `--timeout` 或单独排除该文件，但必须在报告中写明排除了什么、原因是什么。

## 第 0 步：记录基线

在 `develop`（`69d1567c`）上跑一次全量 pytest（用临时 worktree，避免切换分支时带走/弄丢工作区里未提交的返工改动：`git worktree add --detach /tmp/ag-base develop`，用完 `git worktree remove --force` + `git worktree prune`）。确认历史失败恰好是以下 7 个：

- `tests/test_seo_keywords.py` ×2
- `tests/unit/test_seo_quota.py` ×4
- `tests/api/test_workspace_import.py` ×1

以上 7 个是「历史既有」，你不需要修复，但不得新增失败。此后每一步的全量 pytest 都要给出：通过数 / 失败数，以及失败集合与这 7 个的差集，差集必须为空。typecheck / vitest / lint:ci 也各记录一次基线错误数。

## 第 1 步：迭代 0 门槛（必须全部通过，才可开始 F8）

- 分支：`fix/iter0-gate`，从 `feat/f7-smoke-e2e` 切出。
- 范围：设计文档 §1.2 G0-1～G0-8、G0-11、G0-12。重点如下：
  - **G0-1（P0）**：`backend/middleware/quota_middleware.py:147-148` 改为 `current_user: dict = Depends(get_current_user)`。目前所有挂闸 POST 的 body 都被 FastAPI 当成嵌入式，正常调用返回 422，而且可以通过 body 伪造配额主体。要求：
    - 加参数化防回归测试：挂闸路由的 body 参数里不得出现 `current_user`；
    - 加伪造测试；
    - `test_generate_content_success` / `test_generate_content_no_models_available` 转绿。
  - **G0-2**：`dependency_overrides[require_quota(...)]` 无效，因为每次调用都返回新闭包。改为可缓存的依赖或统一 fixture `quota_unlimited`，并删除测试里的 debug print。
  - **G0-3**：`keyword_analysis` 别名与 `keyword_expand` 归一到同一个计数 key。
  - **G0-4**：`backend/main.py:755-775` 可选路由改为逐个 try/except。当前 venv 缺 `google.auth`，导致 `geo_score`、`geo_schema`、`geo_eeat`、`geo_brief`、`quota` 等整组 404。要求：
    - 用**真实 `backend.main.app`** 写路由注册测试；
    - 把 `google-auth` 加进 requirements 属于依赖变更，**先停下问用户**。
  - **G0-5**：`geo_eeat` 的 analyze/reanalyze，以及 `ai_generation` 其余生成端点，都要挂配额。
  - **G0-6**：补 F2 / F4 / F5 / F6 后端测试和前端 spec（清单见设计 §1.2 表），并把 smoke S2b 的断言收紧为「≠ 422」。
  - **G0-7**：侧栏增加 `/geo/eeat`、`/seo/briefs` 两个入口。
  - **G0-8**：在 PR 描述或验收副本中逐条勾选 F1–F7 验收并附证据（**不得**把原设计文档整体改成 ✅），并提交一份真实的 `docs/testing/smoke-runs/<日期>.md`。
  - **G0-11**：在 `geo_score.py` 暴露 `GET /history`（支持 url / label / content_hash）、`GET /compare`、`DELETE /history/{run_id}`。前端 F5 已经在调用这三个接口，目前是 404。
  - **G0-12**：`GET /geo-score/batch` 计费，缓存 key 按用户隔离。
- 提交：一个 commit，`fix(iter0): F1–F7 收尾门槛（配额依赖签名/路由注册/补测试/历史路由） [AG-OPT-008]`。如果改动过大，可按「后端」「前端 + 文档」拆成 2 个 commit，但不得混入 F8+ 内容。
- 门槛通过条件：
  - 设计 §1.3 全部勾选；
  - 全量 pytest 的失败集合 ⊆ 上面 7 个；
  - `pytest -m smoke` 全绿；
  - typecheck / vitest / lint:ci 不劣于基线。
- 门槛通过后：**停下来输出「迭代 0 报告」**（格式见文末），等待用户决定是否合入 develop（G0-9）以及是否删除游离分支（G0-10）。如果用户在同一指令中已明确「门槛通过后直接继续 F8」，则继续，并把 F8 堆叠在 `fix/iter0-gate` 上。

## 第 2 步：迭代 2 Feature（严格按顺序，一个 Feature 一个分支，堆叠）

| 顺序 | 分支 | 切出点 | 内容（设计文档章节） | 优先级 |
|------|------|--------|----------------------|--------|
| 1 | `feat/f8-citation-playbook` | 已合入的 `develop`，否则 `fix/iter0-gate` | §3 引用观察诚实化 + 页内 Playbook + 人工验证 + 下线 `/geo-audit/citations` + track/rescan 计费（AG-OPT-007） | P0 |
| 2 | `feat/f9-geo-audit-evidence` | F8 分支 | §4 GEO 站点审计证据化 + 影响排序修复清单 + 深链修正 + 计费 | P1 |
| 3 | `feat/f10-question-fanout` | F9 分支 | §5 问题地图意图簇 + 可选 AI 推测追问 + Brief 按簇 | P1 |
| 4 | `feat/f11-ai-structure-hints` | F10 分支 | §6 发布前清单 AI 可读结构 4 项 + citability-score / eeat 两项 + content_hash 统一 + 一键评估 | P1 |
| 5 | `feat/f12-ai-crawler-llms-txt` | F11 分支 | §7 AI 爬虫 robots 判定 + llms.txt 检查与草稿 | P2 |

每个 Feature 的步骤：
1. 切分支。
2. 确认该章节的「⚠️」项。
3. 先写测试（该章节「测试」列表）。
4. 实现。
5. 跑全部检查。
6. 做**一个 commit**。
7. 逐条核对「验收标准」。

commit message 格式：`feat(f8): 引用观察诚实化与页内 Playbook [AG-OPT-007]`，f9–f12 同理。迁移的 `down_revision` 按实际堆叠顺序设置，始终保持单 head。

## 硬约束（违反即返工）

1. **不读取、不打印、不提交 `.env` 及任何密钥**。只看 `.env.example`；新配置项只在 `.env.example` 写键名 + 注释。
2. **不造假数据、不发明指标**：
   - 无数据时显示空态；
   - 不写「预计提升 x%」、流量预估、搜索量 / CPC、被引用概率；
   - 不写死示例数字冒充结果。
3. **不做假引用监测**：
   - 「网页检索观察」不得称为「AI 引用」；
   - 不做官方多模型引用仪表盘；
   - `supports_citation_check` 保持 `false`；
   - 「已验证」只能来自用户提交的证据。
4. **知乎只采集**：发布平台只允许 wechat / weibo / xiaohongshu / toutiao；不做 40+ 平台分发；不做 Surfer MCP 全链路。
5. **分数不混合**：Citability、GEO 内容分析、E-E-A-T、GEO 站点审计、清单完成度各自展示，不相加、不合成。
6. **不做无关重构**：
   - 只改设计列出的文件及必要的注册 / 导出；
   - 不批量格式化；
   - 不删旧模块，最多标 `@deprecated`，例如 `ai_citation_detector.py`；
   - 不升级依赖；
   - 不新建第二个关键词 SPA。
7. **后端**：
   - 鉴权用 `Depends(get_current_user)`；
   - 按 `user_id` 行级隔离，非本人资源返回 404；
   - 新计费端点用 `Depends(require_quota(...))`，统一 429 `QUOTA_EXCEEDED`，上游失败时 refund；
   - 迁移 SQLite 兼容，含 downgrade，不修改已有迁移文件。
8. **前端**：
   - HTTP 只用 `frontend/src/api/client.ts` 的 `service` / `aiService`；
   - 使用 `<script setup lang="ts">` + Element Plus；
   - 调用会扣额度的动作只能由用户点击触发，并提示消耗。
9. 协作 503、Realtime `snapshot_polling`、线上部署：本迭代**不碰**。
10. **不 push、不 merge、不删除任何分支（含 `feat/f8-prod-acceptance`）、不 rebase / 改写已有 F1–F7 提交**，除非用户另行明确授权。

## 完成定义（Definition of Done）

每个 Feature 都要满足：
- 设计文档该章节「验收标准」**全部勾选**；
- 「测试」列表中的用例已实现并通过；
- 全量 pytest 失败集合 ⊆ 7 个历史失败；
- typecheck / vitest / lint:ci 不劣于基线；
- 未违反硬约束。

无法完成的验收项：**不要伪造通过**，保持未勾选，并写明原因。

## 遇到以下情况立即停下并报告（不要自作主张）

- 需要修改 `.env`、真实数据库、生产配置，或需要外部账号 / 密钥（例如 Jina key）才能验证。F8 在无 key 时应返回 503，并用 mock 测试覆盖，不要去找 key。
- 需要新增或升级依赖，例如 `google-auth`。
- 设计与代码严重冲突，需要改变 API 契约或数据模型方向。
- 配额金额未定：F8 按关键词数计费还是固定 1 次；F9 `max_pages` 上限与金额。先按设计默认值 + `TODO(product)` 实现，并在报告中列出。
- 迭代 0 做完后全量 pytest 仍有新增失败，且 2 轮修复无果：停在迭代 0，不开始 F8。
- 任何 push、合并、删分支、发版、发消息类操作。

## 报告格式

迭代 0 结束输出一次，每个 Feature 结束输出小结，全部结束输出总报告。所有数字必须来自实际命令输出，不得估算。

```markdown
# autograph.ai 迭代 0 + 迭代 2 执行报告

## 基线
- develop sha： ｜ feat/f7-smoke-e2e sha： ｜ 开工时 git status 摘要：
- develop 全量 pytest：passed=  failed=  （失败列表，与 7 个历史失败逐一对照）
- typecheck 既有错误数： ｜ vitest passed/failed： ｜ lint:ci 既有问题数：

## 分支与提交
| 阶段 | 分支 | 切出点 sha | commit sha | commit message | 迁移 revision |
|------|------|-----------|-----------|----------------|---------------|
| 迭代 0 | fix/iter0-gate | | | | |
| F8 | feat/f8-citation-playbook | | | | |
（F9–F12 同）

## 测试运行（每阶段结束时）
| 阶段 | pytest passed/failed | 相对 7 个历史失败的新增失败 | smoke | typecheck | vitest | lint:ci | alembic heads / up-down |
|------|----------------------|---------------------------|-------|-----------|--------|---------|------------------------|

## 新增测试文件
| 阶段 | 文件 | 用例数 |
|------|------|--------|

## 验收勾选
### 迭代 0（G0-1 … G0-12）
- [x] …（证据：测试名 / 命令输出 / 截图路径）
- [ ] …（未完成原因）
### F8 … F12
（同上）

## ⚠️ 项确认结果
- 章节 / 项：确认结论（文件:行号）

## 偏差说明（设计 vs 实际代码）
## 未完成 / 需用户决策（合入 develop、删除 feat/f8-prod-acceptance、配额金额、依赖变更…）
## 风险与后续建议
```

=== PROMPT END ===
