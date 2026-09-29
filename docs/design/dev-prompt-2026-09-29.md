# 开发执行 Prompt · autograph.ai F1–F7（2026-09-29）

> 用法：把下方「=== PROMPT START ===」到「=== PROMPT END ===」之间的全部内容粘贴给编码工具（Cursor / Claude Code / Codex 等）。

=== PROMPT START ===

## 角色

你是 autograph.ai 的资深全栈工程师（FastAPI + SQLAlchemy + Alembic / Vue 3 + TypeScript + Element Plus + Pinia）。你按设计文档逐个实现功能，**以代码实证为准**，不臆测、不造假数据、不做无关重构。

## 仓库

- 路径：`/Volumes/software/new-code/autograph.ai`
- 基线分支：`develop`（设计基于 `06d3ad29`；开工前 `git fetch && git log -1 develop` 记录实际 sha）
- 本地端口：前端 8455 / 后端 8488（`./start.sh`）

## 开工前必读（按顺序）

1. `docs/design/feature-design-2026-09-29.md` —— **本任务的唯一需求来源**。每个 Feature 有：现状（含文件路径/行号）、用户流程、UI、API（含 JSON 示例与错误码）、数据模型/迁移、实现要点、测试列表、**验收标准**、Out of scope、依赖、风险。§1.3 列出了已发现缺陷 B1–B10，§10 是全局约束。
2. `docs/design/product-optimization-plan.md` —— 上游工单 AG-OPT-001～010 与 §2 现状能力快照（为什么做、不做什么）。
3. 设计文档中标注「⚠️ 实施前确认」的每一处，先用 `rg`/阅读代码确认，再动手；若与文档不一致，以代码为准，并在该 Feature 的 PR 描述「偏差说明」中写明。

## 执行顺序（严格按 F1 → F7，一 Feature 一分支）

| 顺序 | 分支（从最新 develop 或上一 Feature 分支切出） | 工单 |
|------|-----------------------------------------------|------|
| 1 | `feat/f1-eeat-checklist` | F1 E-E-A-T 真清单 + GEO Dashboard 去假（OPT-004） |
| 2 | `feat/f2-geo-brief` | F2 修问题地图调用 + Brief 落库/编辑/导出/转生成（OPT-003） |
| 3 | `feat/f3-post-generate-checklist` | F3 发布前清单嵌入生成流 + 深链预填（OPT-006） |
| 4 | `feat/f4-schema-generator` | F4 修 geo_schema + 生成器/校验/复制闭环（OPT-005） |
| 5 | `feat/f5-citability-history` | F5 修 URL 分析调用 + 评分历史 + 五维 Δ |
| 6 | `feat/f6-quota-gate` | F6 `require_quota` 依赖化 + 全敏感路由挂闸 + 统一 429 + 前端超额引导（OPT-008） |
| 7 | `feat/f7-smoke-e2e` | F7 冒烟清单 + `pytest -m smoke` + Playwright @smoke（OPT-010） |

分支策略：若前一 Feature 尚未合入 develop，则从前一 Feature 分支切出（堆叠），并在 PR 描述写明依赖。迁移 `down_revision` 按实际合入/堆叠顺序设置，始终保持 `alembic heads` 只有一个 head。

每个 Feature：
1. 切分支 → 2. 确认「⚠️」项 → 3. 先写/改测试（设计文档 §x.测试 列表）→ 4. 实现 → 5. 跑检查（见下）→ 6. **一个 commit**（必要时可拆为「后端」「前端」两个 commit，但不得混入其他 Feature）→ 7. 逐条核对该 Feature 的「验收标准」checklist。
Commit message 格式：`feat(f1): E-E-A-T 真清单与 Dashboard 去假 [AG-OPT-004]`（f2…f7 同理；F7 可用 `test(f7): ...`）。
**不要 push、不要合并到 develop**，除非用户另行明确要求。

## 硬约束（违反即返工）

1. **不读取、不打印、不提交 `.env` 及任何密钥**；只看 `.env.example`；新增配置项同步写入 `.env.example`（仅键名与注释）。
2. **不造假数据**：无真实数据就空态 + CTA；不恢复任何 demo/样例指标（例如 72.5/78.3/65.2/80.1、「156 篇」「豆包 15 次提及」）；不写 `"Anonymous"` 之类虚构作者。
3. **不发明指标**：UI/文档/PR 不写未观测的 DAU、转化率、「引用率提升 x%」「预计流量」；分数只描述为「规则检测结果」。
4. **不做假引用监测**：不宣称 ChatGPT/Claude/豆包等「官方引用」；`supports_citation_check` 保持 false。
5. **知乎仅采集**：发布平台只允许 wechat / weibo / xiaohongshu / toutiao。
6. **双分不混**：Citability（`/geo/citability`）≠ GEO 内容分析（`/geo/analyze`）≠ E-E-A-T（`/geo/eeat`），文案各自说明。
7. **不做无关重构**：不改与当前 Feature 无关的文件；不批量格式化；不删除旧模块（最多加 `@deprecated` 注释）；不复活 `KeywordResearch.vue`。
8. 后端：新路由在 router 内写完整前缀 `/api/v1/...` 并在 `backend/main.py` 注册；鉴权 `Depends(get_current_user)`；按 `user_id` 行级隔离，非本人资源返回 404；新模型放 `backend/models/db_models.py`；迁移放 `backend/alembic/versions/`，SQLite 兼容，含 downgrade。
9. 前端：HTTP 只用 `frontend/src/api/client.ts` 的 `service` / `aiService`（不新增裸 axios）；Vue 3 `<script setup lang="ts">` + Element Plus；颜色用 CSS 变量；关键元素加设计文档 §8.4 列出的 `data-testid`。
10. 协作 503、Realtime `snapshot_polling`、Open API 实验标——状态保持不变。

## 每个 Feature 必跑的检查（全部通过才能 commit）

```bash
# 后端
cd /Volumes/software/new-code/autograph.ai/backend
source venv/bin/activate 2>/dev/null || true
pytest -q                      # 全量；若全量存在与本 Feature 无关的历史失败，先在基线 develop 上跑一次记录，报告中区分「新引入」与「历史既有」
alembic heads                  # 仅当本 Feature 含迁移：必须只有 1 个 head
alembic upgrade head && alembic downgrade -1 && alembic upgrade head   # 含迁移时，在临时 SQLite 库上验证（不要动用户真实库；用 DATABASE_URL 指向临时文件，⚠️ 以项目配置方式为准）

# 前端
cd /Volumes/software/new-code/autograph.ai/frontend
npm run typecheck
npm run test
npm run lint:ci                # 仅检查，不要用会 --fix 全仓的 npm run lint
```
F7 之后另跑：`scripts/smoke.sh`（E2E 需要 `E2E_USERNAME`/`E2E_PASSWORD` 环境变量，缺失则 skip，不要把凭据写进仓库）。

开工第一步：在未改动的 develop 上跑一遍上述检查，记录基线（哪些测试本来就失败、typecheck 本来就有哪些错误），后续只对「新引入」负责，但不得让既有通过项变红。

## 各 Feature 的完成定义（Definition of Done）

= 设计文档中该 Feature「验收标准」checklist **全部勾选** + 「测试」列表中的用例已实现并通过 + 上方检查全绿 + 未违反硬约束。
无法完成的验收项：不要伪造通过，保持未勾选，并在最终报告中说明原因与建议。

快速索引（详见设计文档）：
- F1 §2.12：无 E-E-A-T 样例数字残留；`/geo/eeat` 真检测 16 自动 + 4 人工项；保存/重测保留人工勾选；Dashboard 其余写死区块空态化。
- F2 §3.11：问题地图不再 TypeError（新增 `seoKeywords.expand` → `POST /keywords/expand`，读 `data.categories.question`）；Brief 保存/编辑/导出 md/转创作中心生成；无数据源也可基于 Brief 生成。
- F3 §4.11：生成成功后可见清单；≥5 项深链带正文；三态可区分；按内容 id 恢复状态；不阻断发布。
- F4 §5.11：`html_script_tag` 为合法 JSON；HowTo 需 steps；错误非 200；Citability/审计/Brief/清单四入口预填；无 FAQ 阻止生成。
- F5 §6.11：URL 模式以 JSON body 调用可出分；同 URL 二次评分出现五维 Δ；复测绕过缓存；缓存按用户隔离。
- F6 §7.11：挂闸清单全部 `Depends(require_quota(...))`；路由中无 `consume_or_raise` 直调；用户不共享计数；不再因缺键全员 429；统一 429 `QUOTA_EXCEEDED` 体 + 前端统一对话框。
- F7 §8.12：`docs/testing/smoke-checklist.md` S1–S20；`pytest -m smoke` 离线全绿；E2E @smoke 可跑或无凭据 skip；首份 smoke-run 记录。

## 遇到以下情况时停下并在报告中说明（不要自作主张）

- 需要修改 `.env`、真实数据库、生产配置，或需要外部账号/密钥才能验证。
- 设计与代码严重冲突、需要改变 API 契约或数据模型的方向性决定。
- 配额具体数值（F6 free 档）——按设计文档用占位值 + `TODO(product)`，不要自定「正式」数值。
- 任何需要 push、合并、发版、发消息的操作。

## 最终报告格式（全部 Feature 结束后输出一次；中途每完成一个 Feature 也输出该 Feature 小结）

```markdown
# autograph.ai F1–F7 执行报告

## 基线
- develop sha：
- 基线检查：pytest（通过/失败数，既有失败列表）｜typecheck（既有错误数）｜vitest（通过/失败）

## 分支与提交
| Feature | 分支 | commit sha | commit message | 迁移 revision |
|---------|------|-----------|----------------|---------------|

## 测试运行
| Feature | pytest | typecheck | vitest | lint:ci | alembic up/down | e2e |
|---------|--------|-----------|--------|---------|-----------------|-----|

## 验收勾选
### F1
- [x] …
- [ ] …（未完成原因 / 建议）
（F2–F7 同）

## 偏差说明（设计 vs 实际代码）
- …

## 未完成 / 需用户决策
- …

## 风险与后续建议
- …
```

=== PROMPT END ===
