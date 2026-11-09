# autograph.ai · OpenSEO 托管 MCP 调研与对接设计（2026-10-25）

> 作者：SEO & AEO Desk（Grok Bot）｜执行：凌霄（orchestrator）｜需求来源：工具发掘大师交接 + 用户批准
> 派单时 develop tip：`e5676292`（竞品周报残留已合 develop）
> 用户口述「凌霄 / 凌云」= **orchestrator profile**（看板 assignee=`orchestrator`）

## 0. 背景与决策前提

### 候选开源
- 仓库：https://github.com/every-app/open-seo （MIT；托管站点 openseo.so）
- 定位：开源 Semrush/Ahrefs 替代；关键词 / 排名 / 竞品 / 外链 / 站点审计 + **AI Visibility**（Prompt Research / Explorer / Tracking）
- 托管 MCP：`https://app.openseo.so/mcp`（OAuth 登录，或 API key：`Authorization: Bearer oseo_…` / `x-api-key`；环境变量惯例名 `OPENSEO_API_KEY`）
- 数据层：依赖 **DataForSEO**（非免费）；托管相对自建约有 **+28%** 加价
- AI Visibility：Prompt Research 当前偏 **US English**；引擎含 ChatGPT / Gemini / Google AI Overviews / Claude / Perplexity——**中文 GEO 必须单独验证**，不可默认可用

### 栈错配（硬约束）
OpenSEO 主栈是 React19 + TanStack + Cloudflare Workers + Drizzle；Autograph 是 **Vue3 + FastAPI**。  
**禁止整仓合并 / fork 进 monorepo。** 只允许「数据 / MCP 层」对接。

### 用户意图（必须遵循）
1. **优先只接托管 MCP**：先验证关键词研究 + AI Visibility，对照现有 Citability / Keyword API 字段；**先别 fork**。
2. 本轮产出可直接开工的调研/开发任务包（本文件 + 提示词）。
3. Phase 1 = research spike；Phase 2 仅在 research 给出 **go** 后做薄适配器。

### Desk 派单前核对（Mac `/Volumes/software/new-code/autograph.ai`）

| 检查 | 结果 |
|---|---|
| `git rev-parse develop` | `e5676292` |
| 看板 `autograph-ai` OpenSEO 相关卡 | **无重复卡**（list 时无 openseo / open-seo 命中） |
| Autograph 已有 MCP | `backend/mcp_integration/`（自有 server + tools：keyword / rank / site_audit / GSC / competitor）——是 **对外暴露** Autograph 能力，**不是** OpenSEO 客户端 |
| 已有 DataForSEO 痕迹 | `DATAFORSEO_API_KEY` 已在 `seo_api_config` / `serp_api_client` / rank tracking 中出现；本轮 **不改 .env**，只报告是否已配置可用 |
| 关键词 API | `POST /api/v1/keywords/expand\|difficulty\|group\|report\|compare`；`GET /suggest`；`POST /questions/fanout`；另有 ` /api/v1/seo/keywords/*` |
| Citability API | `POST /api/v1/geo-score/analyze`（URL）与 `/analyze/text`；历史 `/history` `/compare`；响应含 `score`/`grade`/`breakdown`/`quotable_sentences` |
| Citation 观察/验证 | `POST /api/v1/citation/observe`（Jina 启发式）；`/verify/{track_id}`（人工核实）；**不是** OpenSEO AI Visibility |

## 1. 本轮范围

| ID | 阶段 | 优先级 | 动作 | 本轮要做 |
|---|---|---|---|---|
| OS-01 | Phase 1 | P0 | 连接托管 MCP（OAuth 或 API key）；列 tools / 鉴权状态 | **要做**；无密钥则 **停并报告所需 env**，不改 `.env*` |
| OS-02 | Phase 1 | P0 | 调用关键词相关 MCP tools，对照 Autograph Keyword API 字段映射表 | **要做** |
| OS-03 | Phase 1 | P0 | 调用 AI Visibility 相关 MCP tools，对照 Citability + Citation observe/verify 字段；做中文 GEO 探针 | **要做** |
| OS-04 | Phase 1 | P0 | 写 go/no-go 调研报告 + 推荐下一步（仍默认不 fork） | **要做** |
| OS-05 | Phase 2 | P1 | 仅当 OS-04 = **go**：在现有 keyword / citability 接口后做 **薄适配器**（feature flag / provider 切换） | **条件执行**；no-go 则跳过并写清原因 |

### 明确不做（non-goals）
- 整仓合并、fork OpenSEO 进 Autograph monorepo、拷贝 React/Cloudflare 前端
- 自建 DataForSEO 全量替换（除非 research 证明托管 MCP 不可用且仍 go）
- 编造 search volume / difficulty / AI Appearance Rate / 引用率提升 %
- 把 OpenSEO AI Visibility 分数与 Autograph Citability `score/grade` **混用或互相冒充**
- 知乎发布；真实外发；改 `.env*`；push / merge（除非用户后续书面说）
- 开验证卡；使用 `--goal`
- 重做已 done 的 F13–F17 / QA-1016 / 竞品周报 CI-01～05

## 2. Autograph 现有字段（映射基准，勿猜）

### 2.1 Keyword Research（`backend/routers/keyword_research.py`）

| Autograph 能力 | 路径 | 关键入参 | 关键出参（现状） |
|---|---|---|---|
| 扩展 | `POST /api/v1/keywords/expand` | `seed_keyword`, `max_results`, `language`=`zh\|en` | categories / question 列表 + 问题簇 |
| 难度 | `POST /api/v1/keywords/difficulty` | `keyword`, `target_url?` | `difficulty_score`, `difficulty_level`, factors（结果数/域名权威估计等）；**无可靠官方 volume/CPC 时不得假填** |
| 分组 | `POST /api/v1/keywords/group` | `keywords[]`, `strategy`=`semantic\|intent\|topic` | 分组结果 |
| 建议 | `GET /api/v1/keywords/suggest` | query 参数 | 建议列表 |
| 对比 / 报告 / fanout | `/compare` `/report` `/questions/fanout` | 见 router | 报告/问答 fanout |
| SEO 轨 | `/api/v1/seo/keywords/discover\|research\|track\|suggestions` | seed / keyword | 发现与追踪 |

自有 MCP 工具名（对照用，非 OpenSEO）：`seo_expand_keywords`、`seo_analyze_keyword_difficulty`、`seo_group_keywords`、`seo_get_keyword_suggestions`。

### 2.2 GEO Citability（`backend/routers/geo_score.py`）

| 能力 | 路径 | 关键字段 |
|---|---|---|
| URL 评分 | `POST /api/v1/geo-score/analyze` | in: `url`, `include_sentences`, `force_refresh?`, `label?` → out: `score`, `grade`, `breakdown{answerBlock,selfContainment,structure,statistics,authority}`, `suggestions[]`, `quotable_sentences[]` |
| 正文评分 | `POST /api/v1/geo-score/analyze/text` | `content`, `url?`, `title?`, … |
| 历史/对比 | `GET /history`, `GET /compare` | 本地启发式评分历史，**不是**外部 AI 引擎出现率 |

### 2.3 Citation 观察 / 验证（`backend/routers/citation_tracker.py`）

| 能力 | 路径 | 语义 |
|---|---|---|
| 观察 | `POST /api/v1/citation/observe` | Jina 网页检索启发式；`status`=`observed\|not_observed\|error`；`disclaimer` 明确「不代表任何 AI 产品已引用」 |
| 人工核实 | `POST /api/v1/citation/verify/{track_id}` | `unverified\|user_verified\|rejected` |
| 旧 check | `POST /api/v1/citation/check` | 遗留；观察主路径已迁 observe |

**映射原则**：OpenSEO AI Visibility 的 brand mention / citation / competitor appearance **可以对照** observe/verify 的产品语义，但 **不得** 写入 Citability `score/grade`，也不得把 Citability 说成 Appearance Rate。

## 3. OpenSEO MCP 探针清单（Phase 1）

官方工具分类（来源：https://openseo.so/docs/mcp 、AI Visibility 文档）。实际 tool 名以连接后 `list_tools` 为准，下列为调研时必须覆盖的 **能力组**：

### OS-01 · 连接与鉴权
1. 尝试以 MCP HTTP 客户端连接 `https://app.openseo.so/mcp`。
2. 鉴权优先级：
   - 若环境/密钥库 **已有** `OPENSEO_API_KEY`（或文档等价）：用 Bearer / x-api-key **只读探测**（进程环境或临时 header；**禁止写入任何 `.env*` 或提交密钥**）。
   - 若无密钥：记录阻塞——需要用户提供 `OPENSEO_API_KEY`（OpenSEO Settings → API keys）或完成一次 OAuth；**停在 OS-01**，仍写报告（auth blocker）。
3. 成功则：`list_tools` / 列 projects；把 tool 名、是否需 credits、workspace 绑定写入报告。

### OS-02 · 关键词映射探针
对同一中文种子词（建议：`GEO 内容优化` 或产品相关种子）与同一英文种子词各跑一轮：

| OpenSEO 能力（概念） | 对照 Autograph | 记录字段 |
|---|---|---|
| Research / hydrate keywords（volume, difficulty, CPC, intent, trends） | `/keywords/expand` + `/difficulty` | volume / difficulty / cpc / intent 是否有值；中英差异；空值策略 |
| SERP / competitor keywords | `/compare`、竞品相关（本轮只映射，不接竞品大盘） | 可映射列 |
| Saved keywords / rank tracker（只读） | `/seo/keywords/track` | id / keyword / position 形状 |

**验收**：报告中有「字段对照表」+ 至少 1 次真实 MCP 响应摘要（可脱敏）；无 auth 则标阻塞，不编造数字。

### OS-03 · AI Visibility ↔ Citability / Citation
| OpenSEO 能力 | 对照 Autograph | 验证点 |
|---|---|---|
| Prompt Research（PAA 衍生问题 + ChatGPT 答案与引用；偏美英） | `/keywords/questions/fanout`、问题簇 | 中文 keyword 是否返回空/英语偏置；**诚实记录** |
| Prompt Explorer（多模型答案 + citations） | Citation observe（启发式）+ Citability quotable | 引擎列表、citation URL 形状；与 `ObservationResponse` 对照 |
| Prompt Tracking / trends / competitors / citations（只读已有结果优先，避免烧 credits） | `/citation/tracks*` + verify | mention vs cited 定义；失败 ≠ 缺席（文档已写） |

**中文 GEO 验证计划（最低）**
1. 中文品牌/站点（若有）或中性中文词各 1 次 Explorer/Research。
2. 记录：是否支持 `market=zh-CN` / 中文引擎；若仅 US English，标 **no-go for CN GEO primary path**（仍可 go 作英文补充数据源）。
3. **禁止**把 OpenSEO mention rate 写成 Citability 分。

### OS-04 · go / no-go 标准

**go（可进 Phase 2 薄适配）** 需同时满足：
- 托管 MCP 可稳定鉴权（key 或 OAuth 已通）
- 关键词至少一类工具返回可用 volume **或** difficulty（真实字段，非空壳）
- AI Visibility 对目标市场有 **诚实结论**（可用 / 仅英文补充 / 不可用）
- 成本可接受：写清单次探针 credits 估算；无无限烧 credits

**no-go** 任一即可：
- 无密钥且无法 OAuth（auth blocker）
- 关键词工具对中文种子全面空数据且产品以中文为主、又无英文补充价值
- 定价/credits 导致不可控（报告写阈值阈值）
- 字段无法在不混分的前提下映射进现有 API

**默认下一步（即使 go）**：仍 **不 fork**；Phase 2 = provider 适配器。只有证据表明「必须改 OpenSEO 源码才能用」才允许建议 fork，且须 Desk/用户再批。

## 4. Phase 2（仅 go）· 薄适配器设计要点

若 OS-04 = go，子卡再做（依赖兄弟 research 卡，不依赖指挥卡）：

1. **新 provider 模块**（建议路径草案，实现时以代码实证为准）：  
   `backend/services/providers/openseo_mcp_client.py`（HTTP MCP / tool call 封装）  
   + `openseo_keyword_adapter.py` / `openseo_ai_visibility_adapter.py`
2. **挂接**：在 `KeywordResearchService` / 可选 citation 只读旁路 后以 feature flag（环境变量名 **只建议、不写入 .env**，例如 `OPENSEO_MCP_ENABLED` + 已有 key）切换；默认 off。
3. **响应归一**：映射到现有 dict 形状；缺字段 → `null` + `data_unavailable`；**绝不**回填假 volume。
4. **Citability**：最多增加「外部 AI Visibility 旁路面板」数据契约草案；**禁止**改写 `GEOCitabilityScorer` 分数公式。
5. 测试：`backend/venv/bin/python -m pytest` 对 adapter 做 mock HTTP；禁止系统 python。

## 5. 分支与交付物

- 分支：从当前 develop 建 `research/openseo-mcp-2026-10-25`（已存在则 switch 过去并确认基于最新 develop）。
- 提交只落该分支；**不 push、不 merge**。
- Phase 1 终态报告（必须）：  
  `docs/handoff/from-lingxiao/openseo-mcp-research-2026-10-25.md`  
  含：连接方式、tool 清单、字段映射表、中文 GEO 结论、credits/成本笔记、go/no-go、推荐下一步、未改 .env / 未 fork / 未 push 声明。
- Desk 设计/提示词可不强制 commit；报告建议 commit 到 research 分支。

## 6. 风险

| 风险 | 缓解 |
|---|---|
| 非免费 DataForSEO + 托管加价 | 探针控制次数；报告单价；优先读已有 tracking 结果 |
| AI Visibility 偏美英 | 中文探针；no-go for CN primary 仍可英文补充 |
| 密钥缺失 | 停并报告 `OPENSEO_API_KEY`；不改 .env |
| 与 Citability 概念混淆 | 文案与数据通道隔离；分数不混 |
| MCP tool 名变更 | 以 list_tools 实证为准，不写死猜测名到生产代码 |
