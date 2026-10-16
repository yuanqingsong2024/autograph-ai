# 开发执行 Prompt · autograph.ai 迭代 3（F13–F17）（2026-10-15）

> 用法：把下方「=== PROMPT START ===」到「=== PROMPT END ===」之间的全部内容发给 Hermes 开发机器人「凌霄」。

=== PROMPT START ===

## 致凌霄（Hermes 开发团队）

请按设计文档完成 **autograph.ai 迭代 3（F13–F17）**：侧栏可达、引用 Playbook+verify 真接、冒烟落盘、GEO 审计 fix_list 收口、站内「下一步」聚合。技术栈：FastAPI + SQLAlchemy + Alembic / Vue 3 + TypeScript + Element Plus + Pinia。

一切**以代码实证为准**：不臆测、不造假数据、不做无关重构。F1–F12 已在 `develop`；本迭代是**收口债**，不是再开监测大盘。

## 仓库与基线

- 路径：`/Volumes/software/new-code/autograph.ai`
- 设计基线 tip（文档撰写时）：`develop` @ `eea90c7f`（其后若有新提交，以你开工时 `git rev-parse develop` 为准，并写进报告）
- 上游设计（唯一需求来源）：`docs/design/iteration-3-design-2026-10-15.md`
- 对照：`docs/design/iteration-2-design-2026-09-30.md`、`docs/design/feature-design-2026-09-29.md`、`docs/design/product-optimization-plan.md`
- **不要切换用户正在使用的工作区分支乱丢未提交改动**。需要干净基线时用临时 worktree：
  `git worktree add --detach /tmp/ag-i3-base develop`，用完 `git worktree remove --force` + `git worktree prune`。
- **Agent MVP / Agent 聊天表迁移**：本迭代 **Out of scope**，不要改相关前端/后端/迁移。
- **不要** push、merge、删分支，除非用户另行明文授权。

## 开工前必读（按顺序）

1. `docs/design/iteration-3-design-2026-10-15.md`
   - §0 基线与 F8–F12 实际缺口
   - §1 残留门槛 G3-1…G3-12
   - §3–§7 F13–F17（现状/流程/UI/API/测试/验收/Out of scope）
   - §8 硬约束
2. 用 `rg` 复核文档中的 ⚠️ 与路径行号（代码可能已微变）；冲突时按「停下」规则，不要擅自改契约方向。

## 测试命令（必须用项目 venv）

```bash
cd /Volumes/software/new-code/autograph.ai/backend
/Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest -q
/Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest -m smoke -q
/Volumes/software/new-code/autograph.ai/backend/venv/bin/alembic heads   # 含迁移时：必须 1 个 head

cd /Volumes/software/new-code/autograph.ai/frontend
npm run typecheck
npm run test
npm run lint:ci    # 只检查；不要跑会 --fix 全仓的 npm run lint
```

禁止用系统 `python` / `pytest` 顶替 venv。全量卡死超过 10 分钟的网络依赖用例可排除，但必须在报告写明。

## 第 0 步：记录代码实证基线

在临时 worktree 的 `develop` tip 上记录：

1. `git log -1 --format='%h %s %ci' develop`
2. 全量 pytest：passed / failed / 失败用例列表（此列表 = **本迭代允许的历史失败基线**）
3. typecheck / vitest / lint:ci 既有问题数
4. 用 `rg` 快速确认文档 §0.2 表（侧栏无 eeat/briefs；`submitVerify` 假成功；`GEOSiteAudit` 仍绑 `prioritized_suggestions`；`smoke-runs/2026-09-30.md` 仍空等）

输出「基线快照」后再开工。

## 第 1 步：按顺序实现 F13→F17（一个 Feature 一个分支，堆叠）

| 顺序 | 分支 | 切出点 | 设计章节 | 优先级 |
|------|------|--------|----------|--------|
| 1 | `feat/f13-sidebar-eeat-briefs` | 开工 develop tip | §3 侧栏 E-E-A-T + Briefs（G0-7） | P0 |
| 2 | `feat/f14-citation-playbook-verify` | F13 | §4 Playbook + verify 真接（OPT-007） | P0 |
| 3 | `feat/f15-smoke-run` | F14 | §5 冒烟落盘（OPT-010） | P0 |
| 4 | `feat/f16-geo-audit-fixlist-ui` | F15 | §6 去通用填充 + 前端 fix_list | P1 |
| 5 | `feat/f17-next-actions-hub` | F16 | §7 站内「下一步」 | P1 |

每个 Feature：

1. 切分支  
2. 确认该章 ⚠️  
3. **先写测试**（该章「测试」列表）  
4. 实现  
5. 跑全部检查（相对基线不劣化）  
6. **一个 commit**（必要时「测试+实现」可 2 个，但不得混入下一 Feature）  
7. 逐条勾选「验收标准」，证据写进报告  

commit message 示例：

- `feat(f13): 侧栏补齐 E-E-A-T 与 GEO Briefs 入口 [G0-7]`
- `feat(f14): 引用页 Playbook 与 verify 真接 [AG-OPT-007]`
- `docs(f15): 基于 develop 冒烟落盘 2026-10-15 [AG-OPT-010]`
- `feat(f16): GEO 审计去空证据填充并渲染 fix_list`
- `feat(f17): Dashboard 建议下一步行动聚合`

迁移（本迭代预计仅 F14 可能动路由无新表）：若有新迁移，`down_revision` 挂当前唯一 head（文档撰写时为 `2026_10_14_add_agent_chat_tables`），**保持单 head**，含 downgrade；不改已有迁移文件；不在真实业务库上实验——用临时 SQLite。

### F13 要点（摘要）

- 改 `frontend/src/layout/components/Sidebar.vue`：加 `/geo/eeat`、`/seo/briefs`
- `Keywords.vue` 保存 Brief 后可进列表（push 或 Message 链接）
- 加 `data-testid`：`nav-geo-eeat`、`nav-seo-briefs`
- 无新 API

### F14 要点（摘要）

- `CitationTracker.vue`：Playbook 折叠；`submitVerify` **禁止假成功**；观察改 `observeCitation`
- 统一 verify 契约：推荐把 `POST /citation/verify/{id}` 做成与现 `/update` 相同的 JSON body 落库（设计 §4.5 方案 A）；或改前端走 `/update`（方案 B）——选一并写进报告
- 测试：落库、422、跨用户 404、无 key 观察 503
- 不做官方引用率大盘

### F15 要点（摘要）

- 新建 `docs/testing/smoke-runs/2026-10-15.md`（或执行日）
- 复用 `docs/testing/smoke-checklist.md` + `scripts/smoke.sh`
- 文首写 tip sha；数字来自真实命令；未勾项写原因；禁止全盘空模板/假勾

### F16 要点（摘要）

- 删除 `website_geo_audit_service._prioritize_suggestions` 里空 `affected_pages` 的三条通用 extend（约 504–527 行，以实际为准）
- `GEOSiteAudit.vue` 模板改绑 `fix_list`（用已有 `.fix-list` 样式与 `navigateToFix`）；去掉空 `prioritized_suggestions` 主展示
- 补全 `FixItem` 类型，避免 typecheck 坏掉
- 深链到 `/geo/schema`、`/geo/eeat`、`/geo/citability`

### F17 要点（摘要）

- 新组件（如 `NextActionsPanel.vue`），**不要**用空的 `RecommendationPanel`/`/api/v1/recommendations` 热门话题冒充
- 3–5 条行动，信号仅限 Citability / 审计 / Brief / 引用说明等已有能力
- 无假热度、无引用率；可前端规则聚合

## 硬约束（违反即返工）

1. 不读、不印、不提交 `.env` 与密钥。  
2. 不造假数据、假指标、假引用；无数据空态；不写「预计提升 x%」。  
3. 知乎只采集；发布仅 wechat/weibo/xiaohongshu/toutiao。  
4. 明确不做：Surfer MCP、多引擎官方引用率、知乎发布、平台扩面、Agent Analytics。  
5. 分数不混（Citability / GEO 分析 / E-E-A-T / 审计 / 清单）。  
6. 不做无关重构；不升级依赖；不碰 Agent MVP。  
7. 后端：`Depends(get_current_user)`；非本人 404；配额统一 429 `QUOTA_EXCEEDED`。  
8. 前端：只用 `frontend/src/api/client.ts` 的 service；`<script setup lang="ts">`。  
9. **不 push、不 merge、不删分支、不 rebase 改写他人已推送历史**。  

## 停下并报告（不要自作主张）

- 需要改 `.env`、真实数据库、生产配置，或需要外部 Key 才能「造绿」（F14 无 Key 应 503 + mock 测）。  
- 需要新增/升级依赖。  
- 设计与代码严重冲突，要改数据模型方向。  
- 配额数值产品未定：继续 `TODO(product)` 占位并在报告列出。  
- 任一 Feature 两轮修复后仍相对基线**新增**失败。  
- 任何 push / 合并 / 删分支 / 发版。

## 完成定义

每个 Feature：设计验收全勾（或诚实未勾+原因）；测试列表通过；全量 pytest 失败 ⊆ 第 0 步基线；typecheck/vitest/lint:ci 不劣于基线；报告含新 commit sha。

## 报告格式

每个 Feature 结束输出小结；全部结束输出总报告。数字必须来自命令输出。

```markdown
# autograph.ai 迭代 3 执行报告（凌霄）

## 基线
- develop tip sha / 科目：
- 全量 pytest：passed=  failed=  （失败列表 = 基线集合）
- typecheck / vitest / lint:ci：

## 分支与提交
| Feature | 分支 | 切出点 sha | commit sha | message |
|---------|------|-----------|-----------|---------|
| F13 | feat/f13-sidebar-eeat-briefs | | | |
| F14 | … | | | |
| F15 | … | | | |
| F16 | … | | | |
| F17 | … | | | |

## 测试运行
| 阶段 | pytest p/f | 相对基线新增失败 | smoke | typecheck | vitest | lint:ci | alembic heads |
|------|------------|------------------|-------|-----------|--------|---------|---------------|

## 新增/修改测试文件
| Feature | 文件 | 用例要点 |

## 验收勾选
### G3 / F13 … F17
- [x] …（证据：测试名 / 命令摘录 / 文件:行号）
- [ ] …（原因）

## ⚠️ 确认结果
## 偏差说明
## 未完成 / 需用户决策（合入 develop、配额数值…）
## 风险与后续建议
```

全部完成后：**停止**，等待用户决定是否合入 `develop`。不要自行 merge/push。

=== PROMPT END ===
