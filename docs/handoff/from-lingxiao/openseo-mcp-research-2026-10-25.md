# OS-04 · OpenSEO 托管 MCP 调研 Phase 1 终态报告（go / no-go + 推荐下一步）

> **⚠️ 归档说明（编排方 2026-11-13 复核后补）**
>
> **本文件是 2026-10-25 的历史快照（Phase 1 终态报告）。NO-GO 判定经复核仍然成立，且解锁路径依然有效。**
>
> 复核结论（编排方 2026-11-13 00:0x 实跑）：
> - **no-go 首要判据「无密钥且无法 OAuth」仍未解除**：本机环境与全仓 `.env*` 均无 `OPENSEO_API_KEY` / `DATAFORSEO_API_KEY`；托管端点 `https://app.openseo.so/mcp` 无鉴权仍 **401**，占位 key 仍 **`invalid_api_key`**。
> - **go 四条必要条件中 ① 鉴权 / ② 关键词真实字段返回 仍不满足**（Phase 1 从未取得任何 `list_tools` 响应体，也未取得任何 volume / difficulty / CPC / intent 真实数值）。
> - **性质仍是「因凭据缺失导致的 no-go，非技术不可行」** —— 与本报告 §0 判定一致。
> - **服务商仍活跃**（非死项目）：`openseo.so/docs/mcp` 200、`/docs/ai-visibility` 200；`every-app/open-seo` **archived=false**、最近推送 2026-11-11、MIT、27k stars。
> - ⚠️ 本报告 §3 引用的 OS-02 字段表里「`strategy="topic"` 未真正实现」一条**已被后续实现超越**，不可再作为现状缺陷引用（详见 OS-02 报告的归档说明）。
> - ⇒ **Phase 2 薄适配器仍不应启动**；解锁条件不变：提供 `OPENSEO_API_KEY` 或完成一次 OAuth 浏览器授权，然后重跑 OS-01 → OS-02/OS-03 → OS-04。

- **日期**：2026-10-25
- **执行人**：backend（autograph.ai 后端角色）
- **仓库**：`/Volumes/software/new-code/autograph.ai`
- **分支**：`research/openseo-mcp-2026-10-25`
- **develop 起点 SHA**：`e567629228a2524b216c17f65f00bb5c7e8f7bb1`（= `develop` tip，简写 `e5676292`）
- **终点 tip SHA**（汇总时 `git rev-parse HEAD` 实测）：`06983ec0bbcbe931d6582bfa70b9b45a4cc20b15`（= OS-01 `6e7ab4a9` + OS-02 `db3237bc` + OS-03 `06983ec0` 三次提交后的分支 tip）。本报告在该 tip 之上**再叠加一层 commit**，故本分支最终 tip = 本报告自身的 commit SHA（执行 `git rev-parse HEAD` / `git log` 即可取得；SHA 因内容自含而不可在文件内预写，此处不填推测值）。
- **上游兄弟卡**：OS-01 `t_11b787e3` / OS-02 `t_bf872192` / OS-03 `t_50265dd3`
- **判定基准**：`docs/design/openseo-mcp-integration-2026-10-25.md` §3「OS-04 · go / no-go 标准」（**标准逐条照搬，未自创**）
- **本报告内容来源**：**全部来自**下列三份兄弟卡报告，未自行重跑探针、未重造映射表：
  - `docs/handoff/from-lingxiao/openseo-mcp-connection-2026-10-25.md`（OS-01 · 鉴权与 tool 清单）
  - `docs/handoff/from-lingxiao/openseo-mcp-keyword-mapping-2026-10-25.md`（OS-02 · 关键词字段映射）
  - `docs/handoff/from-lingxiao/openseo-mcp-ai-visibility-2026-10-25.md`（OS-03 · AI Visibility 对照 + 中文 GEO）

---

## 0. 一句话结论

**判定：NO-GO（因鉴权阻塞），附带明确的可解锁路径（go-with-conditions）。**
三张兄弟卡的实证结论高度一致且互不冲突：托管 MCP 端点**网络可达、协议与鉴权形式均已验证正确**，但环境**缺 `OPENSEO_API_KEY`**，且 OAuth 授权端点**强制跳转浏览器登录页**、在本无人值守环境内无法自动完成 → `initialize` / `tools/list` / `tools/call` **全部在鉴权网关层被 401 拦截**，因此 **Phase 1 未取得任何一条 `list_tools` 响应体、未取得任何 volume / difficulty / CPC / intent 真实数值、未烧任何 credits**。
按设计 §3 逐条核对：**go 的四条必要条件中，① 鉴权 与 ② 关键词真实字段返回 两条明确不满足**，且 **no-go 首条「无密钥且无法 OAuth」被命中** → **判 no-go，不得进入 Phase 2**。
但同时必须记录两个**正向**结论：**字段层面已无「无法映射」的障碍**（缺口全部是「Autograph 还没有这些字段」，不是「字段对不上」）；**中文 GEO 已有诚实档位结论 ②「需 `market=zh-CN` 验证」**（不可断言可用，也不可断言不可用）。
**推荐下一步：默认仍不 fork**；解锁条件为用户提供 `OPENSEO_API_KEY` 或完成一次 OAuth 浏览器授权，解锁后重跑 OS-01 → OS-02/OS-03 → OS-04 即可得到完整实测版结论；**Phase 2 薄适配器仅在判定转为 go 之后才启动**。

---

## 1. 连接方式与鉴权结果

### 1.1 连接方式

| 项 | 内容 |
|---|---|
| 托管 MCP 端点 | `https://app.openseo.so/mcp`（OpenSEO 官方托管 MCP server） |
| 传输 | HTTP 与 SSE 两条通道（`POST /mcp` 与 `GET /mcp`），鉴权行为一致 |
| 协议 | JSON-RPC 2.0 / MCP，`protocolVersion: 2025-06-18` |
| 鉴权形式 | `Authorization: Bearer <oseo_...>` **与** `x-api-key: <oseo_...>`（**两种 header 已实证等价**） |
| 资源元数据 | `GET /.well-known/oauth-protected-resource/mcp` → 200（`scopes_supported: ["mcp"]`，`bearer_methods_supported: ["header"]`） |
| 授权服务器 | `GET /.well-known/oauth-authorization-server` → 200（`authorization_code` + `refresh_token`，PKCE **S256**，`offline_access` scope，动态注册端点开放） |
| 自托管回退 | `every-app/open-seo`（MIT）支持自托管，但**同样硬依赖 `DATAFORSEO_API_KEY`**，**不解除**本轮凭据依赖；本轮**未部署自托管实例、未做任何自托管实测** |

### 1.2 auth 结果（OS-01 实测，逐条）

| 探针 | 实际响应 | 结论 |
|---|---|---|
| `POST /mcp` `initialize`（无鉴权） | `HTTP/2 401`，`content-length: 0`，`www-authenticate: Bearer realm="OAuth", resource_metadata=..., scope="mcp"` | 鉴权在协议层之前被网关拦截 |
| `POST /mcp` `tools/list`（无鉴权） | `HTTP/2 401`，空体 | 同上，`tools/list` **从未被执行** |
| `GET /mcp`（SSE，无鉴权） | `HTTP/2 401`，空体 | 两条传输通道行为一致 |
| `POST /mcp` `initialize` + 占位 `oseo_` key（Bearer） | `HTTP/2 401` + `{"error":"invalid_api_key","error_description":"The provided API key is invalid, expired, or disabled"}` | **服务端已识别 `oseo_` 前缀并按 API key 校验** → Bearer 形式正确 |
| 同上 + `x-api-key` header | 同上 `invalid_api_key` | 两种 header 等价 |
| `POST /mcp` + **非 `oseo_` 格式** Bearer（JWT 形状） | `HTTP/2 401` + `{"error":"invalid_token","error_description":"Invalid access token"}` | 服务端存在**两条独立分支**：API key 与 OAuth access token |
| `POST /api/auth/oauth2/register`（public client, PKCE S256） | `HTTP 201`，返回 `client_id`、无 secret | 动态客户端注册**开放**，无预注册门槛 |
| `GET /api/auth/oauth2/authorize?...` | `HTTP 302` → `https://app.openseo.so/sign-in?redirect=...` | **强制要求已登录的浏览器会话** ← 本环境的断点 |
| `POST /api/auth/oauth2/token`（占位 code） | `HTTP 400` `{"error":"invalid_grant", ...}` | token 端点在线且按规范工作 |
| `GET /sign-in` / `GET /` | 200 | 站点可达 |

### 1.3 blocker（写清缺什么）

> **BLOCKER：缺 `OPENSEO_API_KEY`（OpenSEO Settings → API keys，值形如 `oseo_...`），且本环境无法自动完成 OAuth 授权。**
>
> - 进程环境：`OPENSEO_API_KEY` = **missing**、`DATAFORSEO_API_KEY` = **missing**、`OPENSEO_TOKEN` = missing、`OPENSEO_MCP_URL` = missing（兄弟卡只查有无，**未打印、未落盘任何值**）。
> - OAuth **技术上可行**（动态注册 201、PKCE S256 可用、token 端点在线），但 `authorization_endpoint` **强制重定向到 `/sign-in` 浏览器登录页**，需人工完成登录 + 授权同意 → **无人值守环境内不可自动完成**。
> - 兄弟卡处理口径：OS-01 / OS-02 / OS-03 **均未因鉴权而 block 整卡**，而是把 MCP 侧数值部分如实标为「待授权后实测」——**本报告沿用该口径，no-go 本身即为完整交付**。

---

## 2. Tool 清单（两层，均非 `list_tools` 实证）

### 2.1 第一层：MCP `tools/list` 实测 — **未获授权，未能列出**

> **`tools/list` 与 `initialize` 均在鉴权层被 401 拦截，本轮未取得任何一条 `tools/list` 响应体。**
> 因此本报告**不提供任何声称来自 `list_tools` 的 tool 名**，也不提供任何 tool 的真实 input/output schema 实测。

### 2.2 第二层：源码级 tool 名与字段名（**非 `list_tools` 实证**）

来源：MIT 开源仓库 `every-app/open-seo` `main` 分支的 MCP tool 定义源码（`src/server/mcp/tools/*.ts`），2026-10-25 拉取。**这是源码中的 `name:` 字面量，是真实 tool 标识符，可作 API 契约参考；但不等于本环境成功调用过该 tool。**

**关键词域（OS-02 取得）**

| tool 名 | 关键词相关性 | credits（文档/tool description 口径） |
|---|---|---|
| `research_keywords` | ★★★ 种子扩词（含 volume / KD / CPC / competition / intent） | 是：~54/种子（默认 limit）、~110（limit=500）、冷门种子回退再 +40；Google Ads 覆盖国 flat ~96 |
| `get_keyword_metrics` | ★★★ **hydrate**：给已知词批量补指标 + 月度趋势（最多 700 词） | 是 |
| `get_serp_results` | ★★★ 实时 Google 自然结果 | 是：~5/词（depth=20），每加 10 深度 +~2.5 |
| `list_saved_keywords` | ★★ 已保存关键词 | **否**（读 OpenSEO 库，不打 DataForSEO） |
| `save_keywords` / `remove_saved_keywords` | ★★ 写回 | 否（写项目不计费） |
| `get_rank_tracker` | ★★ 追踪配置 + 最新位置 | **否** |
| `create_rank_tracker` / `add_rank_tracking_keywords` / `remove_rank_tracking_keywords` / `pin_rank_tracking_keywords` / `run_rank_tracker` / `estimate_rank_tracker_cost` | ★ 追踪管理 | 部分计费（`run_rank_tracker`） |
| `get_ranked_keywords` | ★★ 域/页排名关键词（rank + volume + CPC + intent + traffic） | 是 |
| `find_serp_competitors` | ★★ SERP 竞品对比 | 是 |
| `get_domain_keyword_suggestions` / `get_domain_overview` | ★ 域名关键词建议 / 自然足迹 | 是 |

**AI Visibility 域（OS-03 取得，13 个）**：`generate_ai_visibility_prompts` / `complete_ai_research_setup` / `research_ai_visibility_prompts` / `get_ai_visibility_tracker` / `save_ai_visibility_tracker` / `estimate_ai_visibility_cost` / `set_ai_visibility_schedule` / `run_ai_visibility_check` / `get_ai_visibility_run` / `get_ai_visibility_results` / `get_ai_visibility_answer` / `get_ai_visibility_sources` / `get_ai_visibility_trend` / `export_ai_visibility_data`；另有 `explore_prompt`（Prompt Explorer）。

### 2.3 第三层：官方文档声明的**能力组**（⚠️ 来自公开文档，**非** tool 名、**非**实测）

来源：`openseo.so/docs/mcp`、`openseo.so/features/mcp`、`openseo.so/docs/claude-code-plugin`。**这些是产品对外描述的「能力组 / Agent Skill 名」，不是 MCP tool 标识符，不可直接当 API 契约。**

关键词研究（volume/difficulty/CPC）、SERP 抓取、保存关键词、排名跟踪数据、域名概览、域名关键词、反链概览、站点审计、AI Visibility / Prompt 研究、**Google Search Console 性能 / URL 检查（文档明示只读且不消耗 OpenSEO credits）**；另 12 个 Agent Skill 名（`seo-project-setup`、`seo-coach`、`seo-audit`、`ai-visibility-audit`、`ai-prompt-research`、`keyword-research`、`keyword-clustering`、`competitive-landscape`、`competitor-analysis`、`local-seo`、`link-prospecting`、`seo-report`）。

---

## 3. 关键词字段映射表（**引用 OS-02 §4，未重造**）

> 完整 **55 条**逐字段对照表见 `docs/handoff/from-lingxiao/openseo-mcp-keyword-mapping-2026-10-25.md` §4（分 5 组：核心指标 / SERP / 已保存关键词 / 排名追踪 / 竞品域级）。下表为**关键行摘录**。
> 统一**缺字段处理**规则：一律 `null` + `data_available=False` / `data_unavailable` 标记，**绝不回填假值**（Autograph 已有先例：`/keywords/difficulty` 无 SERP 时返回 `difficulty_score=None` + `data_available=False` + `message`）。

| # | OpenSEO 字段（[源码]） | Autograph 字段（[代码]） | 语义 | 转换规则 | 缺字段处理 |
|---|---|---|---|---|---|
| T-01 | `research_keywords.rows[].keyword` | `/keywords/expand` `data.keywords[]` | 一致 | 直传；去重 | n/a |
| T-02 | `research_keywords.rows[].searchVolume` | ❌ **无**（`saved_keywords.search_volume` 列存在但 API 从不返回） | 无对应 | 落 `saved_keywords.search_volume` | `null` + `data_unavailable` |
| T-03 | `research_keywords.rows[].keywordDifficulty` | `/keywords/difficulty` `data.difficulty_score` | **部分** | 量纲同为 0–100 但**算法不同**（OpenSEO=DataForSEO Labs KD；Autograph=自研 SERP 启发式）→ **必须分字段并存，禁止互相覆盖** | `null` + `data_available=False` |
| T-04/05 | `cpc` / `competition` | ❌ 无 | 无对应 | 落 `saved_keywords.cpc`（USD）/ `.competition`（0–1） | `null` + `data_unavailable` |
| T-06 | `research_keywords.rows[].intent` | `/keywords/expand` `data.intent_distribution`（**仅比例**） | **部分** | OpenSEO 是 DataForSEO `main_intent` **逐词标签**；Autograph 是**字面规则**推断。枚举名可对齐但**不得声称同源** | `null` + `intent=data_unavailable` |
| T-08 | `get_keyword_metrics` 的 `keyword_difficulty`（snake_case） | 同 T-03 | 部分 | 同 T-03（注意两个 tool 字段命名风格不一致） | `null` + `data_available=False` |
| T-12 | `competition_level`（付费竞争档位） | ❌ 无 | 无对应 | 字符串档位，Autograph 无档位概念 | `null` + `data_unavailable` |
| T-13 | `monthly_searches[].{year,month,search_volume}` | ❌ 无 | 无对应 | 12 个月趋势数组 | `null` + `data_unavailable` |
| T-14 | `source` / `usedFallback` / `rowCount` / `ok` / `error` | ❌ 无（但有**同类语义**的 `data_available` / `message` / `error`） | 部分 | 复用现有 `data_available: bool` + `message: str` + `error: str` 契约承载 | — |
| T-15 | `locationCode` / `languageCode` / `locationName`（入参级） | `/keywords/expand` `language`（仅 `zh\|en`）；`saved_keywords.location_*`（列存在但不用） | 部分 | Autograph **无地域维度**；`language` 是二值 | `null` + `data_unavailable` |
| T-18 | `get_serp_results` `items[].organicRank` | ❌ 无（`_get_search_results` 只产出 `{url, domain}`） | 无对应 | 与 OpenSEO rank tracker 位次同口径 | `null` |
| T-25+ | `list_saved_keywords` `rows[].{id,keyword,searchVolume,keywordDifficulty,cpc,competition,intent,tags}` | `/seo/keywords/track`（本地 `saved_keywords` 表读写，零 credits） | 部分 | 形状可对齐；注意源码**明确省略时间戳与月度趋势** | `null` |

### 3.1 字段层面的结论（OS-02 §8 第 3 条，原文口径）

> **关键词侧字段层面已无「无法映射」的障碍——缺口全部是「Autograph 还没有这些字段」，不是「字段对不上」。**
>
> 但**产品形态缺口是硬的**：Autograph 现有关键词响应**完全没有指标通道**（volume / CPC / KD / intent / trends 一个都没有），`/api/v1/seo/keywords/*` 六个端点中**四个是 `message="… provider 未配置"` 的桩**。→ **Phase 2 工作量大于**设计文档 §4「薄适配器」的乐观估计，至少需新增「逐词指标对象」+ provider 开关。
> 好消息：`saved_keywords` **表结构已具备** OpenSEO 形状的指标列（`search_volume`/`difficulty`/`cpc`/`competition`/`intent`/`location_*`）→ **Phase 2 不需要改表**，只需补写入/读取路径与 `tags` 暴露。

### 3.2 Phase 2 必守红线（OS-02 §5.3，7 条语义不可混用）

1. `difficulty_score`（Autograph 自研启发式）≠ `keywordDifficulty`（DataForSEO Labs KD）→ **必须并列而非替换**（替换会改变现有 `difficulty_level` 五档分档语义与用户已依赖的前端含义）。
2. `intent`（逐词模型标签）≠ `intent_distribution`（分类桶占比）→ **禁止**把 `intent_distribution.informational` 当某词 intent。附带坑：Autograph 的 `navigational` 实际等于 `exact_match` 桶，而 `exact_match` 只表示「与种子词完全相等」，**与搜索意图无关**。
3. `position_change`（**差值**，正数=名次下降）≠ `previousPosition`（**上次绝对名次**）。
4. Autograph `difficulty_level`（启发式分档）≠ OpenSEO `competition_level`（付费竞争档位）→ 名字相近、含义无关。
5. OpenSEO `main_intent` 覆盖 `unknown`（Google Ads 覆盖国 KD/intent 为 null），Autograph 无对应 null 语义 → 必须走 `null + data_unavailable`。
6. OpenSEO `rank`（含广告/PAA）≠ `organicRank`（仅自然位次）→ Autograph 的 `position` 是自然位次口径 → **对 `organicRank`，不是 `rank`**。
7. `list_saved_keywords` 源码**明确省略**时间戳与月度趋势 → 不可假设 MCP 侧能拿到 `createdAt`。

---

## 4. AI Visibility 语义对照表（**引用 OS-03 §3，未重造**）

> OS-03 §3 完整表 4 行，「**是否可混用**」列**全为「否」**（该卡硬约束，每条「否」均给出具体否证理由）。下表为摘录。

| OpenSEO 能力 | Autograph 对照接口 | 语义差异要点 | 可混用 |
|---|---|---|---|
| **Prompt Research**（DataForSEO PAA 问题集 + ChatGPT 数据集答案；**仅 US English**，源码硬编码 `CHATGPT_LOCATION_CODE=2840` / `LANGUAGE_CODE="en"`） | `POST /api/v1/keywords/questions/fanout`（模型推测，自带 `disclaimer: "由模型推测生成，未经搜索数据验证"`） | 问题来源不同（PAA 数据集 vs 模型推测）、语言覆盖不同、是否带 AI 答案与引用来源不同、Autograph 无「提问频率」字段 | **否** |
| **Prompt Explorer**（单 prompt 在 ChatGPT/Claude/Gemini/Perplexity 试问，**模型 API 答案**；入参 `prompt` / `models` / `highlightBrand` / `webSearch` / `webSearchCountryCode`，**无 market、无 language 参数**） | `POST /api/v1/citation/observe`（Jina 网页检索启发式，URL 子串 / 标题 bigram 匹配） | 观测通道不同（模型答案 vs 网页检索）、「引用」定义不同（模型给的链接 vs 检索命中你的页）、参数面不同、成本口径不同、失败语义不同 | **否** |
| **Prompt Tracking**（周期性重跑同一问题；状态机 `pending/completed/partial/failed` + 答案态 `answered/no_answer`） | `POST /api/v1/citation/observe`（状态 `observed/not_observed/error`）、`POST /api/v1/citation/verify/{track_id}`（状态 `unverified/user_verified/rejected`） | **状态机互不相交**；时间序列对象不同（同一措辞答案的采集演进 vs 同一内容评分演进）；失败语义不同（官方明写「**A failed check is not evidence that your brand was absent**」） | **否** |
| **Competitors and Citations**（`mentioned`=答案出现品牌名/域名；`cited`=答案链接到自有域名） | `POST /api/v1/citation/observe`（`matched_by`/`matched_url`/`snippet`）、`GET /api/v1/citation/stats`、`POST /api/v1/citation/verify/{track_id}` | **「cited」在两侧是同名反义近似词**；「被引页面」方向相反；竞品维度来源不同（OpenSEO 走 Project context） | **否** |

**四套口径声明（OS-03 §2）**：① OpenSEO `mentioned`/`cited`（外部 AI 答案事实）｜② Autograph Citability `score`/`grade`/`breakdown`（本地启发式内容质量分）｜③ Autograph Citation `observe`/`verify`（网页检索观察 + 人工仲裁）｜④ Autograph 自有 sampling `mention_rate`/`citation_rate`（本轮追加的第四套）。**四者互不代表、互不可换算、互不可冒充。**

---

## 5. 中文 GEO 结论

> **档位 ②「需 `market=zh-CN` 验证」**（OS-03 §4.1 原文口径）
>
> **中文 GEO 目前既不能判定为「可用」，也不能判定为「不可用」；必须以 `market=zh-CN` 口径实测后方可定档。**
> 在实测完成前，**不得**在产品/文案中宣称「OpenSEO 支持中文 GEO」，**也不得**宣称「不支持中文」。

**依据（8 条，B 文档 / C 上游源码级；OS-03 §4.2）**

1. Prompt Research 文档原文「Research currently covers US English」「Prompt data covers US English only」→ **中文「问题发现」环节无覆盖**。
2. 源码 `CHATGPT_LOCATION_CODE = 2840` / `CHATGPT_LANGUAGE_CODE = "en"` 且为**硬编码常量**（非可传参）→ 无「换个 market 就能用」的余地。
3. Prompt Tracking 文档「select engines and a market」+ 源码 `market = { locationCode, languageCode }` → **market 参数确实存在**，是「国家 × 语言」二元组 → 这是「中文可能被支持」的结构性依据，支撑档位 ② 而非 ③。
4. 源码 `keyword-locations.ts`：`SERP_LANGUAGE_OPTIONS` **含 `zh-CN`（简体中文）与 `zh-TW`**；但 `LOCATION_OPTIONS` **不含中国大陆**（无 `code: 156` / 无 "China" 条目），**`zh-CN` 仅挂在 `2702`（新加坡）名下**（`zh-TW` 挂 `2344` 香港 / `2158` 台湾）。
   → **准确口径是 `locationCode=2702` + `languageCode=zh-CN`，而不是字面意义的「`market=zh-CN`」**（终态报告不得写成「支持 `market=zh-CN`」这种误导字样）。
5. 源码 `AI_UNSUPPORTED_LOCATIONS.chatgpt = [2275, 2344, 2831, 2832, 2833, 2862]`，其中 **2344 = Hong Kong** → **ChatGPT 在香港不可采集**；台湾/新加坡是否可采需授权后逐 market 查证 → **「中文 = 一律可用」不成立**。
6. 源码 `prompt-search-countries.ts`：`WEB_SEARCH_COUNTRY_CODES` **含 `CN`**、`CLAUDE_COUNTRIES` **含 `CN`**、`gemini: []`（Gemini 不接受 country）→ 中文 prompt **发得出去**，但「结果是否本地化 / 是否以中文作答 / 是否以中文站点为引用源」**完全不可控**，且 Gemini 无法指定国家 → **探索性可用 ≠ 可作为中文 GEO 指标源**。
7. 文档：Research = 数据集答案、Explorer = **API model answers**、Tracking = 消费端站点答案 → **三段答案口径互不相同** → 中文验证必须落在 **Tracking + market** 上，不能用 Explorer 结果代表 Tracking 的中文可见度。
8. 文档「**A failed check is not evidence that your brand was absent.**」+ 源码 trend 工具「Failed and no-answer collections are coverage, never lost visibility」→ 中文采集若出现失败/无答案，**必须记为 coverage 缺口，不得记为「中文场景下品牌缺席」**。

**未实测声明（OS-03 §4.4 原话）**：本轮**未获授权、未实测**；「是否存在可用且可采集的简体中文 market 组合」「各 engine 在该 market 下能否采集」「中文答案是否以中文站点为引用源」三项**均未经实测**，须待授权后按 OS-03 §4.3 方案回填。**禁止**在本报告把它们写成「已验证中文可用/不可用」。

---

## 6. 已实测 vs 待授权后实测（明确切分）

| 维度 | 状态 | 具体 |
|---|---|---|
| 端点可达性、协议正确性、鉴权形式 | ✅ **已实测** | 见 §1.2（401 分支错误体逐条抄录） |
| OAuth 元数据发现 / 动态注册 / PKCE | ✅ **已实测** | 200 / 201 / S256；authorize 302 → `/sign-in` |
| `tools/list` 真实 tool 名与 schema | ❌ **未实测** | 鉴权层拦截，**未取得任何响应体** |
| `research_keywords` 中/英种子结果 | ❌ **未实测** | 两次 `tools/call` 均 401（`GEO 内容优化` / `seo content optimization`） |
| 真实 volume / difficulty / CPC / competition / intent / trends | ❌ **未实测** | **报告中不含任何此类数值** |
| 中英种子差异、空值策略 | ❌ **未实测** | **无法给出**（无任何一侧真实数据可比） |
| `get_serp_results` / `list_saved_keywords` / `get_rank_tracker` | ❌ **未实测** | 同上 |
| AI Visibility 四能力（Research/Explorer/Tracking/Competitors） | ❌ **未实测** | 两次 `tools/call` 均 401 |
| 中文 GEO 档位 | ⚠️ **文档 + 源码级结论（非实测）** | 档位 ②，见 §5 |
| Autograph 侧全部字段 | ✅ **代码实证** | 只读脚本导出 Pydantic 字段 + 路由清单核对 |
| OpenSEO 侧 tool 名 / 字段名 | ⚠️ **源码级实证（非 `list_tools`）** | MIT 仓库 `main` 分支 tool 定义源码 |
| 三套评分语义边界 | ✅ **代码实证** | OS-03 §2，逐条代码定位 |

**未编造任何指标**：本报告不含任何 volume / difficulty / CPC / intent / mention / cited / Appearance Rate 数值。

---

## 7. credits / 成本笔记

### 7.1 本轮消耗：**未烧任何 credits**

可核验理由：三张兄弟卡对 `app.openseo.so/mcp` 的**全部**请求均在 **HTTP 401 鉴权层**被拒，**从未进入任何 tool 的计费分支**（无有效 key ⇒ 无计费主体）；同时**未调用任何自托管路径**（未部署实例、未用 `DATAFORSEO_API_KEY` / `OPENROUTER_API_KEY`）→ **OpenSEO 侧与 DataForSEO / OpenRouter 侧均无消耗**。

### 7.2 单价与计费模型（文档 / 源码口径，非本轮实测）

| 项 | 单价 / 口径 | 来源级别 |
|---|---|---|
| `research_keywords` | ~54 credits/种子（limit=500 ~110；冷门种子回退再 +40；Google Ads 覆盖国 flat ~96） | 文档 / tool description |
| `get_serp_results` | ~5 credits/词（depth=20；每加 10 深度 +~2.5） | 文档 / tool description |
| `get_keyword_metrics` | 计费（hydrate 最多 700 词） | 文档 / tool description |
| `list_saved_keywords` / `get_rank_tracker` | **免费**（读 OpenSEO 库 / 读追踪配置） | 文档 / tool description |
| Prompt Research | ≈ **$0.25 / keyword** | 文档 |
| Prompt Explorer | 按**实际模型用量**计费（每个未缓存模型各计一次；**缓存答案 7 天内免费**）；**需付费套餐** | 文档 + 源码 |
| Prompt Tracking | 先出成本预估再执行（`estimate_ai_visibility_cost` → `run_ai_visibility_check`）；**只需 credits**，但**需付费套餐**方可访问 | 文档 + 源码（`access.ts` L5：「Prompt tracking only needs credits; the costlier AI searches need the plan.」） |
| 单条答案 provider 成本 | 排队采集 **$0.0012 / 答案**；实时采集 **$0.004 / 答案**（Claude / Perplexity 走模型 API，单价另计、更贵） | 源码 |
| 成本估算器口径 | 「One prompt on one AI platform. **About $0.002 per check.**」 | 文档 |
| credits 换算 | **1,000 credits = $1**；托管 **$10/月含 $10 usage**（每周期重置），top-up credits 永久不过期；**需要有活跃订阅**（仅靠 top-up 不够） | 文档 |
| 自托管替代 | 无订阅，但用户自付 DataForSEO / OpenRouter；**`DATAFORSEO_API_KEY` 仍是硬依赖**，**不解除凭据依赖** | 文档 |

### 7.3 成本要点（OS-02 / OS-03 合并）

1. **零成本切入点存在**：`list_saved_keywords` 与 `get_rank_tracker` **免费** → Phase 2 建议以「读已保存数据 + 读追踪」作为首个落地切片。
2. **中文 GEO 的主路径只能是 Prompt Tracking**（Research 硬编码 US English、Explorer 无 market 参数、且二者都需付费套餐）→ **中文主路径 credits 门槛最低**。
3. **成本放大器是排期频率**：`monthlyCostUsd = 单次成本 × 每月检查次数`，**周频月检 = 4×**。
4. **导出与复盘免费**（`get_ai_visibility_trend` 「Uses no credits」）→ 已采集结果可反复分析，**无需重复付费采集**。
5. **风险阈值（供后续 no-go 判据预置）**：托管端 $10/月含 $10 usage；若「中文 + 英文双侧 × 多种 market × 多引擎 × 多种子词 × 周频」的预估月度消耗**超过套餐内含额度**且**无 top-up 预算**，则应判 **no-go（成本不可控）**。**本轮因未实测消耗，暂不据此判 no-go**（避免以未观测数据下结论）。

---

## 8. go / no-go 判定（逐条对照设计 §3，未自创标准）

### 8.1 go 的四条必要条件

| # | go 必要条件 | 判定 | 依据 |
|---|---|---|---|
| ① | 托管 MCP **可稳定鉴权**（key 或 OAuth 已通） | ❌ **不满足** | 无 `OPENSEO_API_KEY`；OAuth 强制 302 → `/sign-in`，本环境无法自动完成（OS-01 §2.1–2.11） |
| ② | 关键词**至少一类工具返回可用 volume 或 difficulty**（真实字段，非空壳） | ❌ **不满足** | `research_keywords` 中/英种子两次 `tools/call` 均 401，**未返回任何字段**；volume/difficulty **无任何真实值**（OS-02 §6.2/§6.3） |
| ③ | AI Visibility **对目标市场有诚实结论**（可用 / 仅英文补充 / 不可用） | ⚠️ **部分满足（诚实档位已有，但非实测）** | 档位 ②「需 `market=zh-CN` 验证」，结论诚实且可引用，但**未实测**（OS-03 §4） |
| ④ | **成本可接受**（写清单次探针 credits 估算；无无限烧 credits） | ⚠️ **未验证** | 本轮消耗 = 0 credits（可核验）；文档/源码单价齐备；但**真实计费行为未观测**，且 Research/Explorer 存在**付费套餐门槛** |

→ **四条必要条件中 ① ② 明确不满足，③④ 未获实测支撑 → 不构成 go。**

### 8.2 no-go 条件

| # | no-go 条件 | 是否命中 | 依据 |
|---|---|---|---|
| N-1 | **无密钥且无法 OAuth**（auth blocker） | ✅ **命中** | 无 `OPENSEO_API_KEY`（missing）；OAuth 虽技术可行（动态注册 201、PKCE S256），但**授权端点强制浏览器登录** → **在本无人值守环境内不可完成** |
| N-2 | 关键词工具对中文种子**全面空数据**且产品以中文为主、又无英文补充价值 | ❌ **未命中（未观测）** | 探针被 401 拦截，**无「空数据」实测证据**；英文补充价值亦未观测 → **不据此判 no-go**（不以未观测数据下结论） |
| N-3 | 定价 / credits 导致**不可控**（报告写阈值） | ❌ **未命中** | 单价与阈值已写（§7），风险阈值已预置；本轮消耗 0 → 不判 |
| N-4 | 字段**无法在不混分的前提下**映射进现有 API | ❌ **未命中** | 55 条逐字段对照已交付（OS-02 §4）；**缺口是「Autograph 还没有这些字段」，不是「字段对不上」**；7 条不可混用项均已给出并列/旁路处理方案 |

→ **命中 N-1 一条即足以 no-go。**

### 8.3 判定

> # 判定：**NO-GO**（Phase 1 不得进入 Phase 2）
>
> **判定性质：因鉴权阻塞导致的 no-go，而非因技术不可行导致的 no-go。**
> 换言之：**OpenSEO 托管 MCP 的端点、协议、鉴权形式、tool 契约、字段映射路径在技术上均已验证可行**；唯一挡住 Phase 1 的是**一份缺失的凭据 + 一次需要人工的浏览器授权**。
> 因此本判定同时携带明确的**可解锁路径（go-with-conditions）**：
> **条件 = 用户提供 `OPENSEO_API_KEY`（或完成一次 OAuth 浏览器授权）→ 重跑 OS-01 → OS-02/OS-03 → OS-04，即可得到完整实测版 go/no-go 结论。**
> **在此之前：不得启动 Phase 2 薄适配器；不得 fork；不得写入任何真实凭据。**

---

## 9. 推荐下一步

### 9.1 立即动作（**默认仍不 fork**）

1. **不 fork、不 clone OpenSEO 源码、不整仓合并**：设计 §3「默认下一步」明确 —— 即便 go 也**仍不 fork**；只有证据表明「必须改 OpenSEO 源码才能用」才允许建议 fork，且须 Desk / 用户再批。**本轮证据不支持任何 fork 理由**：所有必要能力均已在托管 MCP 的 tool 层提供（源码级 tool 名与字段名已确认），**不需要改上游源码**。
2. **解锁条件（唯一）**：以下二选一，**由用户执行**：
   - **路径 A（推荐，headless / CI 友好）**：用户在 OpenSEO 后台 `Settings → API keys` 生成 key（值形如 `oseo_...`），以**环境变量** `OPENSEO_API_KEY` 注入运行环境。**不要写入任何 `.env*`、不要提交仓库。**
   - **路径 B（一次性人工 OAuth）**：动态注册 public client（已实证 201 可用）→ 生成 PKCE S256 → 浏览器登录并同意 scope `mcp offline_access` → 回调取 `code` → 换 `access_token` / `refresh_token` → 用作 `Authorization: Bearer <token>`（该分支已实证存在）。
3. **解锁后重跑顺序**：**OS-01（复测鉴权 + `list_tools` 取真实 tool 清单与 schema）→ OS-02（中/英种子各一轮 + `get_keyword_metrics` 回灌 + `get_serp_results` + `list_saved_keywords` + `get_rank_tracker`）→ OS-03（中文 market 探针 + 英文基线 + Tracking/Explorer 分栏记录）→ OS-04（重判 go/no-go）**。
4. **本卡不解锁则关闭本轮**：若判定维持 no-go，建议把本轮作为**「Phase 1 结论已存档，Phase 2 不启动」**记录归档，不做其他动作。

### 9.2 Phase 2 薄适配器范围（**仅在判定转为 go 之后才启动**）

严格按设计 §4，并叠加 OS-02 / OS-03 的收窄与加固：

1. **新 provider 模块**（路径草案，实现时以代码实证为准）：
   `backend/services/providers/openseo_mcp_client.py`（HTTP MCP / tool call 封装）
   + `openseo_keyword_adapter.py` / `openseo_ai_visibility_adapter.py`
2. **挂接**：在 `KeywordResearchService` / 可选 citation 只读旁路后以 feature flag 切换；**默认 off**（环境变量名仅建议，如 `OPENSEO_MCP_ENABLED`，**不写入 `.env*`**）。
3. **响应归一**：映射到现有 dict 形状；**缺字段 → `null` + `data_unavailable`**；**绝不**回填假 volume。
4. **Citability 硬约束**：OpenSEO 数据**只能**作为**旁路面板**呈现，**禁止**改写 `GEOCitabilityScorer` 的分数公式，**禁止**写入 `GEOScoreResponse.score/grade/breakdown`，**禁止**新增任何「score ↔ Appearance Rate」换算字段。
5. **来源标记强制**：映射结果必须保留 provider / engines / market / 采集时间 / 答案态标记，**不得**与 Autograph 自有 sampling `mention_rate` / `citation_rate` 合并统计。
6. **不混用红线落地**：`difficulty_score` 与 OpenSEO KD **分字段并存**；`intent`（逐词标签）与 `intent_distribution`（桶占比）分列；`position_change`（差值）与 `previousPosition`（绝对名次）分列；SERP 位次对齐 `organicRank` 而非 `rank`。
7. **工作量校正（OS-02 结论，优先于设计 §4 的乐观估计）**：Phase 2 至少需**新增「逐词指标对象」+ provider 开关**——现有关键词响应**无任何指标通道**，`/api/v1/seo/keywords/*` 六端点中四个是桩（`message="… provider 未配置"`），正是天然挂载点；`saved_keywords` **表结构已具备** OpenSEO 形状指标列，**不需要改表**，只需补写入/读取路径与 `tags` 暴露。
8. **成本护栏**：首个落地切片选**零成本**能力（`list_saved_keywords` / `get_rank_tracker`）；任何计费 tool 上线前先跑 `estimate_ai_visibility_cost`；排期频率上限与月预算阈值须在实现前定档（周频 = 4× 放大器）。
9. **测试**：`backend/venv/bin/python -m pytest` 对 adapter 做 mock HTTP；**禁止系统 python**。

### 9.3 Phase 1 发现的存量问题（**与 OpenSEO 无关**，但影响 Phase 2 范围与口径）

| 编号 | 问题 | 影响 | 处置 |
|---|---|---|---|
| `OS-03-QA-01` | `POST /api/v1/citation/observe` **恒 503**（`citation_tracker.py` L648 `'settings' in dir()` 守卫恒假 + `core/settings.py` 的 `Settings` 缺 `JINA_READER_API_KEY` 字段且 `extra="ignore"`）；`.env` 其实**已配置**该 key，**不是没配，是端点取不到** | Citation 观察能力整体不可用；**不得默认 observe 可用** | 已建卡 `t_341e0f8f` 交 backend 修复。Phase 2 范围须**二选一并写清**：(a) 列为 Phase 2 前置项；(b) **明确把 Citation 侧排除在 Phase 2 范围外**，只做 AI Visibility 旁路 |
| （OS-02 附带） | `/api/v1/keywords/questions/fanout` 的 `_call_ai_generation()` 是**硬编码桩**，直接返回 4 条固定中文问题、未调用任何模型；连带所有 `items[].cluster` 都被赋成 `clusters[0]`、`verified` 恒 `false`，**却仍按 `QuotaFeature.AI_GENERATION` 计费** | 任何关于「AI 推测追问」的产品叙述在修好前都不成立 | 建议单开修复卡 |
| （OS-02 附带） | `/api/v1/keywords/group` 的 `strategy="topic"` 与 `"semantic"` **实现完全相同**，主题聚类未真正实现（`navigational` 分组模式列表恒空，恒不产生） | 分组策略名不副实 | 建议单开修复卡 |
| （OS-02 附带） | `serp_api_client.py:552` 存在 `random.randint(-10,10)` 的**模拟分支** | rank-tracking 位次在特定路径下可能是随机模拟值 | 建议单开修复卡；Phase 2 不得基于该值做位次结论 |
| （OS-02 附带） | `difficulty` 的 `factors.ads_count` / `shopping_count` **恒为 0**（初始化后从未赋值）；`group` 的 `ungrouped` 字段**恒为空数组**；`/keywords/difficulty` 的 `target_url` 参数被接收但 **service 函数体内从未使用** | 既有字段语义不实 | 建议单开修复卡 |

---

## 10. 声明

- ✅ **未修改任何 `.env*` 文件**（`.env` / `.env.example` mtime 未变；本轮全程未读取其内容、未写入任何值）。
- ✅ **未落盘任何密钥**：全部探针仅使用无鉴权请求与**故意构造的占位符**；本报告不含任何真实 key / token / client secret。
- ✅ **未 fork**（未 fork / clone OpenSEO 仓库，未把上游源码引入本仓库）；**未整仓合并**（未做 wholesale merge）。
- ✅ **未 push**、**未 merge**：仅在本地分支 `research/openseo-mcp-2026-10-25` 新增本报告一个文件并 commit。
- ✅ **未开验证卡**（本轮未创建任何验证 / QA 类型的额外卡；兄弟卡已建的 `t_341e0f8f` 属缺陷修复卡，非验证卡）。
- ✅ **未使用 `--goal`**。
- ✅ **三种评分未混用**（AI Visibility `mentioned`/`cited` ≠ Citability `score`/`grade`/`breakdown` ≠ Citation `observe`/`verify`；OS-03 追加的第四套 sampling `mention_rate`/`citation_rate` 亦独立分列），**四者互不换算、互不冒充**；**禁止**把 OpenSEO mention rate 写成 Citability 分。
- ✅ **未编造任何指标**：报告内不含任何 volume / difficulty / CPC / competition / intent / trends / mention / cited / Appearance Rate 数值；所有此类项一律标注「**待授权后实测**」。
- ✅ **未把文档 / 源码级能力伪装成实测**：`tools/list` 明确写「未获授权，未能列出」；源码级 tool 名与官方文档能力组**分两层标注来源**。
- ✅ **未自创 go/no-go 标准**：判定逐条照搬设计文档 §3 的四条 go 必要条件与四条 no-go 条件。
- ✅ **未因数据缺失而 block**：本轮按卡要求照常出报告，no-go 判定本身即为完整交付。
- ✅ **未修改任何业务代码**：本轮为纯文档汇总，唯一新增文件为本报告。

---

## 附：三份兄弟卡索引

| 卡 | 任务 ID | 报告 | commit |
|---|---|---|---|
| OS-01 | `t_11b787e3` | `docs/handoff/from-lingxiao/openseo-mcp-connection-2026-10-25.md` | `6e7ab4a9` |
| OS-02 | `t_bf872192` | `docs/handoff/from-lingxiao/openseo-mcp-keyword-mapping-2026-10-25.md` | `db3237bc` |
| OS-03 | `t_50265dd3` | `docs/handoff/from-lingxiao/openseo-mcp-ai-visibility-2026-10-25.md` | `06983ec0` |
| **OS-04（本报告）** | `t_18150c99` | `docs/handoff/from-lingxiao/openseo-mcp-research-2026-10-25.md` | 本次提交 |

---

> **归档说明（2026-11-09 编排方补注）**
> 本文档为 2026-10-25 的实证记录，**描述的是当时的状态**。
> 相关代码在 develop 上已被后续实现超越（例如 `backend/routers/citation_tracker.py` 的
> Jina key 读取已改为 `getattr(settings, "JINA_READER_API_KEY", None)`，
> 旧的 `get_jina_reader_api_key` helper 已不存在）。
> ⛔ 文中出现的函数名/接口形状/行号**不得作为现状依据**，仅作历史决策依据。
