# 致凌霄 · OpenSEO 托管 MCP 调研/对接提示词（2026-10-25）

把下方 `=== PROMPT START ===` 至 `=== PROMPT END ===` 整段作为指挥官任务说明执行。

=== PROMPT START ===

## 致凌霄（Hermes 指挥官 · orchestrator）

请指挥团队完成 **autograph.ai · OpenSEO 托管 MCP 调研（Phase 1）**，并在 research **go** 时才进入 **Phase 2 薄适配器**。你是指挥官：**不要亲自写大段业务代码**；拆可验收子任务，汇总后写终态报告。

**一切以代码与 MCP 实证为准**：不臆测、不做无关重构、不整仓合并。用户说「凌霄/凌云」即指你（orchestrator）。

## 为何本轮

工具发掘大师交接、用户批准：评估开源 [every-app/open-seo](https://github.com/every-app/open-seo)（托管 MCP `https://app.openseo.so/mcp`，数据层 DataForSEO）。栈（React/Cloudflare）与 Autograph（Vue3/FastAPI）错配 → **只做数据/MCP 层**；**优先托管 MCP，先别 fork**。

Desk 核对 develop tip=`e5676292`：看板无 OpenSEO 重复卡；Autograph 已有自有 MCP server（对外暴露），**不是** OpenSEO 客户端；关键词与 Citability/Citation 字段见设计文档 §2。

## 唯一需求来源
1. `docs/design/openseo-mcp-integration-2026-10-25.md`（设计、映射、go/no-go、non-goals）
2. 本提示词的硬约束与防死锁规则
3. 公开文档：https://openseo.so/docs/mcp 、https://openseo.so/docs/ai-visibility （tool 名以连接后 list_tools 为准）

## 仓库与基线
- 路径：`/Volumes/software/new-code/autograph.ai`；看板工作区 `dir:` 就是该目录；**不要**另开空 worktree。
- 派单时 develop tip：`e5676292`。开工先 `git fetch`（若可）+ `git rev-parse develop`，有漂移写进报告。
- 开工建分支：`git switch -c research/openseo-mcp-2026-10-25 develop`（已存在就 `git switch` 过去并确认基于当前 develop）。所有提交只落这个分支。
- 工作区未跟踪的 Desk 文档 **不要删除**；设计/提示词是否 commit 不强制；**调研报告必须写到指定路径**。

## 硬约束（必须遵守）
1. **不改任何 `.env*` 文件**（含 `backend/.env` / `.env.production`：不打开改写、不 `git rm`、不把密钥写进仓库）。若 MCP 需要密钥而环境没有： **停止并报告** 所需变量名（预期 `OPENSEO_API_KEY`，OpenSEO Settings → API keys；或 OAuth）。可用进程临时 env / header 做探针，但不得落盘密钥。
2. **不编造指标**：无 volume/difficulty/mention 就 `null` /「数据不可用」；报告数字必须来自实际 MCP/命令输出。禁止 Appearance Rate / 引用率提升 % 营销话术。
3. **评分互不混用**：OpenSEO AI Visibility ≠ Autograph Citability `score/grade` ≠ Citation observe；文案与实现不得合并冒充。
4. **知乎只采集，不发布**；本轮不做真实发布。
5. **测试只用 `backend/venv`**：`backend/venv/bin/python -m pytest ...`；禁止系统 python。前端若动到（Phase 2 一般不动）：`frontend/` 下 vitest / vue-tsc。
6. **只在 `research/openseo-mcp-2026-10-25` 上 commit；不 push、不 merge**（除非用户后续书面说）。
7. **禁止 fork / 整仓合并** OpenSEO；Phase 2 最多薄适配器。只有 research 证据强烈且报告建议 fork 时，停下来等 Desk/用户批准，不要自行 fork。
8. 不要把无关生成文件（`components.d.ts` 等）混进提交。

## 防死锁（开子卡前必读）
1. **开子卡前先查看板 `autograph-ai` + git log/status**：已 done 的卡、tip 已含的能力**不要重开、不要重做**。
2. **子卡只能依赖兄弟卡**；**永远不要**把本指挥官卡设成任何子卡的 parent/upstream（禁止依赖环）。
3. 指挥官可以等子卡；**子卡不得等指挥官**。汇总/报告卡也不要 parent-depend 回本指挥卡。
4. **本指挥卡未使用 `--goal`**；`complete` 时不要依赖 goal-judge。子卡同样不要加 `--goal`。
5. **不要开验证卡**；Desk 会在你完成后单独核验。

## 第 0 步：基线快照（先输出再拆卡）
1. `git branch --show-current`、`git rev-parse HEAD develop`、`git status -sb`
2. `hermes kanban --board autograph-ai list`（确认无重复 OpenSEO 卡）
3. 快速确认本地字段文件存在：  
   `rg -n "class KeywordExpandRequest|class CitationObserveRequest|class GEOScoreResponse" backend/routers/keyword_research.py backend/routers/citation_tracker.py backend/routers/geo_score.py`
4. 检查进程环境是否已有密钥（只查有无，不打印值）：  
   `python3 -c "import os; print('OPENSEO_API_KEY', 'set' if os.getenv('OPENSEO_API_KEY') else 'missing'); print('DATAFORSEO_API_KEY', 'set' if os.getenv('DATAFORSEO_API_KEY') else 'missing')"`
5. 阅读设计文档 §2–§4。

## 本轮交付

### OS-01（P0）· 连接托管 MCP
- 目标 URL：`https://app.openseo.so/mcp`
- 有 key → Bearer/`x-api-key` 探针；无 key → **auth blocker** 写入报告并停止烧接口，仍完成 OS-04 文档骨架。
- 成功：list_tools、projects/workspace 绑定、credits 相关注意点。

### OS-02（P0）· 关键词字段映射
- 中英多种子各至少 1 次（无 auth 则跳过并标明）。
- 产出对照表：OpenSEO 字段 ↔ `/api/v1/keywords/*` 与 `/api/v1/seo/keywords/*`。
- 空数据诚实记录。

### OS-03（P0）· AI Visibility ↔ Citability/Citation
- 探针 Prompt Research / Explorer / Tracking（优先只读已有结果，控制 credits）。
- 中文 GEO 验证计划按设计 §3 执行。
- 明确：不得把 Visibility 写入 Citability 分。

### OS-04（P0）· 调研报告
写 `docs/handoff/from-lingxiao/openseo-mcp-research-2026-10-25.md`，必须包含：
- 分支名、develop 起点 SHA、终点 tip SHA
- 连接方式与 auth 结果（blocker 则写清缺 `OPENSEO_API_KEY` 或 OAuth）
- tool 清单（实证名）
- 关键词与 AI Visibility 字段映射表
- 中文 GEO 结论
- credits/成本笔记
- **go / no-go** + 推荐下一步（默认仍不 fork；go 则描述 Phase 2 薄适配范围）
- 声明：未改 .env、未 fork、未 push、未 merge、未开验证卡、未使用 `--goal`、未混分

### OS-05（条件 · Phase 2）
- **仅当**报告 go：再开兄弟子卡做薄适配器（设计 §4）；子卡依赖 research 兄弟卡，**不**依赖本指挥卡。
- no-go：跳过，指挥卡仍可在报告完备后 complete。

## 终态
报告路径见上。完成后指挥卡 `complete`（无 `--goal`）。

=== PROMPT END ===
