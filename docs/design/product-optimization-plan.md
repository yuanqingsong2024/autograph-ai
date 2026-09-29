# autograph.ai 产品优化设计方案（SEO & AEO Desk → 工程执行包）

> **文档类型**：产品/工程设计（非应用代码、非成稿内容）  
> **仓库**：`/Volumes/software/new-code/autograph.ai`  
> **基线分支**：`develop` @ `29802bcb`（含 AG-GAP-001～012 merge `be405a7b`，及 AG-OPT-001～009 系列落地提交）  
> **本地端口**：前端 `8455` / 后端 `8488`（`start.sh`、`frontend/vite.config.mjs`）  
> **日期**：2026-09-29（Asia/Shanghai）刷新；初版 2026-09-26  
> **用途**：完整优化方案，可直接粘贴给其他开发工具执行；不依赖本对话上下文。

**配套已有材料**（勿重复造轮）：  
- `/workspace/autograph-ai/analysis/gap-report.md`（2026-09-26 缺口快照，GAP 已合后作历史对照）  
- `/workspace/autograph-ai/analysis/handoff-pack.md`  
- 仓库内镜像：`docs/roadmap/product-optimization-plan.md`（若漂移，以本文件 + 代码为准）

---

## 1. 目标与原则

### 1.1 用户该怎么做

1. **先产品闭环，再内容获客**  
   独立博主与内容团队进来后，应在 15 分钟内跑通一条「可理解的分数 / 可执行的修复 / 可落到 brief」的路径，而不是先看博客文章。
2. **本方案交给开发工具执行**  
   下文工单 `AG-OPT-001…010` 含问题、证据路径、**当前状态**、剩余验收、优先级、Out of scope、依赖。实施时以代码路径为准，不以 README 乐观表述为准。
3. **内容选题服务产品，不成稿**  
   第 7 节对照表只映射「选题 → 功能页/帮助文」，不产出完整文章。
4. **优化必须贴着现状能力与 OPT 主线**  
   竞品周报再好，也不得绕开「现状能力快照」另起炉灶；新想法必须映射到快照状态或 OPT backlog（见 §5）。

### 1.2 设计原则

| 原则 | 含义 |
|------|------|
| 可读可改 | Score / 审计结果必须解释「为什么」并给出可改行动，而不仅是数字 |
| 先修哪类 | 审计与建议按「类别 × 影响面 × 严重度」排序，避免按字符串排序误导 |
| 诚实引用 | 引用监测对齐 Jina 启发式；禁止伪装官方 AI 引用 API |
| 配额真闸 | 计费敏感路由挂 `QuotaEngine`，超额统一错误码 |
| 路径证据 | 工单只写仓库内可定位的现状，不发明 DAU/转化率等未观测指标 |
| 知乎边界 | 知乎 = 采集 only；发布平台 = wechat / weibo / xiaohongshu / toutiao |
| 双分不混 | Citability（`/geo/citability`）≠ GEO 内容分析（`/geo/analyze`）；UI 文案必须区分 |

### 1.3 成功定义（本包）

- 本文件存在且为简体中文、工程师可读，并反映 **2026-09-29 代码实证**。  
- 五条优先产品环（Score / 审计优先级 / 关键词→问题地图 / E-E-A-T 清单 / 诚实引用）各有可交付工单与状态标记。  
- 其他开发 agent 仅凭本文件 + 仓库即可开工，无需本聊天记录。

---

## 2. 现状能力快照（代码实证 · 2026-09-29）

> 证据基线：`develop` @ `29802bcb`。判定只看路由/侧栏/服务调用，不看文档 ✅。

### 2.1 能力总表

| 能力 | 状态 | 关键路径 | 对用户价值 |
|------|------|----------|------------|
| 网站审计（可达） | **可用** | `router`：`/seo/website-audit`；`Sidebar.vue`；`WebsiteAudit.vue`；`website_audit_service.py`（`top_issues` 按 critical>warning>suggestion；`fix_categories` 行动卡） | 登录即可审计站点，并按「先修哪类」行动 |
| 技术 SEO | **可用** | `/seo/technical` + `TechnicalSEO.vue` + `technical_seo.py` | 单页/批技术分析入口已通 |
| GEO 站点审计 | **半成品** | `/geo/site-audit` + `website_geo_audit_service.py`（有 `prioritized_suggestions`，仍含通用映射文案如 `low_entity_density`） | 可跑，但建议纯度弱于网站审计行动卡 |
| GEO Citability Score | **可用** | `/geo/citability` → `GeoCitability.vue` → `seoGrowth.geoScore` → `/geo-score/*`；SDK `geo_citability.py` | **五维可引用性主路径已产品化**（OPT-001） |
| GEO 内容分析（另一套分） | **可用（双轨并存）** | `/geo/analyze` → `GEOAnalyze.vue` → `geo.ts` `analyzeGEO` → `/geo/analyze` | 平台/实体适配分析；与 Citability **不是同一分** |
| 关键词研究 + 问题地图 | **半成品** | `/seo/keywords` → **仅** `SEO/Keywords.vue`（含「GEO 问题地图」Tab + 剪贴板 Brief）；`KeywordResearch.vue` **已不存在** | 选题→问题列表→Brief 草稿可用；未接独立 `geo-question-map` API / 问题集落库 |
| GEO 智能助手 | **可用** | `/geo/chat` → `GEOChat.vue` → `seoChat.send` → `POST /chat/message`（mock 已移除） | 自然语言问 SEO/GEO，真请求 |
| AI 引用追踪（诚实） | **半成品** | `/geo/citation-tracker`；页描述诚实；`citation_tracker.py` 已返回 `methodology` / `source_type=generic_web_search` / `verification_status` / `claim_level`；平台 `supports_citation_check: False` | 可做网页检索观察，**不能**当官方引用监控卖 |
| E-E-A-T | **半成品** | SDK `eeat_analyzer.py` 真；`GEOOptimize.vue` `enhancement.eeat` 真；**`geo_dashboard.py` `GET /eeat-analysis` 仍硬编码 72.5/78.3/…**；无独立自评 checklist 页 | Optimize 路径可用；Dashboard EEAT **仍会误导** |
| Schema / FAQ 生成 | **半成品** | `backend/routers/geo_schema.py`（`POST /api/v1/geo/schema/generate`）已挂 `main.py`；Citability CTA 跳 `/geo/optimize?tab=schema`；**前端无独立调用该 API 的 Schema 抽屉** | 后端可生成 JSON-LD；产品闭环未封口 |
| 生成后检查清单 | **半成品** | `PostGenerateChecklist.vue` 组件已存在；**未见嵌入创作中心/生成成功流**（无引用方） | 组件就绪，用户路径未生效 |
| 试用引导（15 分钟） | **可用** | `Dashboard/index.vue` onboarding：Citability / 网站审计二选一 + 快捷操作 | 新用户有明确首胜路径（OPT-009） |
| 多平台发布 | **可用（边界清晰）** | `publisher_factory.py`：wechat / weibo / xiaohongshu / toutiao；知乎仅采集 | 与宣称一致；无知乎一键发布 |
| 配额闸 | **半成品** | `quota_engine.py` + `quota_middleware.require_quota`；**仅 `geo_score` 路由消费**；website_audit / keyword / ai_generation / citation **未挂** | Score 可限流；其它计费敏感面仍敞口 |
| 计费 / Admin | **半成品** | Billing org 从组织成员解析（GAP-005）；Admin `get_current_user`（GAP-004）；依赖 Stripe 配置 | 工程闸门修好；商业化仍看环境 |
| 团队协作 | **缺失（刻意）** | `team_collaboration.py` → 503 `FEATURE_NOT_AVAILABLE`；入口隐藏 | 不对用户演示假协作 |
| Realtime | **半成品（诚实）** | `realtime.py` `DELIVERY_MODE=snapshot_polling`（非 SSE） | 快照轮询，勿宣称实时推送 |
| Open API / WS / 插件 | **缺失（实验标）** | open_api 仅 health；ws 已撤 | 对外勿宣称已上线 |

### 2.2 关键「是否仍真」复核（本刷新专项）

| 问题 | 结论（2026-09-29） |
|------|-------------------|
| 双 Score 表面是否仍真？ | **是**。侧栏并存「可引用性评分」`/geo/citability` 与「GEO 分析」`/geo/analyze`；API 分别为 `/geo-score/*` 与 `/geo/analyze`。 |
| KeywordResearch vs Keywords 路由？ | **已收敛**：路由只挂 `SEO/Keywords.vue`；`KeywordResearch.vue` 文件已删除；问题地图做在 Keywords Tab。 |
| `top_issues` 字母序 bug？ | **已修复**。现按 `critical→warning→suggestion` 且兼顾 `affected_pages`；并输出 `fix_categories`。 |
| EEAT Dashboard 仍假？ | **是**。`geo_dashboard.get_eeat_analysis` 仍返回写死分数；Optimize enhancement 为真实分析。 |
| GEOChat 仍 mock？ | **否**。已接 `/chat/message`。 |
| 引用诚实字段？ | **API 已落地** methodology 等；平台 capability 仍全 false。 |
| 配额全挂？ | **否**。仅 geo_score；中间件已备好待扩面。 |

### 2.3 AG-GAP 状态（已合入，不再重复开工）

| ID | 摘要 | 状态 |
|----|------|------|
| AG-GAP-001～012 | 审计挂路由、知乎边界、GEOChat、Admin、Billing org、content 真生成、Dashboard 空态、geo.ts 真 HTTP、协作去演示、Redis/配额回退、任务文档回写、引用措辞/实验标 | **已合** `be405a7b` |

---

## 3. 发展与优化主线（gap 修复 → 闭环 → 试用路径）

### 3.1 成熟度阶梯（为什么按 OPT-001…010 排）

```
[已完成] GAP-001～012
    ↓ 宣称能力可达、假数据入口收敛
[基本完成] OPT-001 Score 页 · OPT-002 审计行动卡 · OPT-009 试用引导
    ↓ 用户能「看懂分 / 先修哪类 / 知道点哪」
[半成品收口] OPT-003 Brief 深化 · OPT-005 Schema UI · OPT-006 清单嵌入 · OPT-007 Playbook · OPT-008 配额扩面
    ↓ 选题→生成→结构化→限流 闭环
[仍缺口] OPT-004 E-E-A-T 去假分+清单 · OPT-010 统一冒烟
    ↓ 禁止再出现「文档全 ✅、样例分仍在」
[本阶段不追] 协作落表、真 SSE、知乎发布、插件市场、上线商务谈判
```

### 3.2 三条北极星闭环（仍有效；标注进度）

1. **Score 闭环**（进度 **高**）：粘贴 URL/正文 → `/geo/citability` 五维+行动 → CTA 进 Optimize/Workspace → 复测。  
   *剩余*：Schema CTA 应落到真 `geo_schema` 生成器而非仅 `?tab=schema` 空壳。
2. **审计闭环**（进度 **高**）：网站审计 → `fix_categories` 行动卡 → 深链技术/优化。  
   *剩余*：GEO site audit 通用建议纯度；复审 Δ 对比可增强。
3. **选题闭环**（进度 **中**）：Keywords「问题地图」→ 剪贴板 Brief →（期望）创作中心 + PostGenerateChecklist。  
   *剩余*：清单未嵌入；Brief 未同步 GEO 问题集 API；OPT-004 EEAT 清单缺失。

### 3.3 现阶段 **不要追**（避免分心）

| 不追 | 原因 |
|------|------|
| 竞品功能大而全对标（另做「引用率仪表盘」「全网 SERP 付费」等） | 未映射到上表半成品收口，会再次文档>代码 |
| 团队协作持久化 / 真 SSE | 已刻意 503 / snapshot；另立项 |
| 知乎一键发布 | 产品边界已定为采集 only |
| 伪造/夸大 AI 官方引用 | 违反诚实原则；supports_citation_check 全 false |
| 上线部署谈判、品牌域名商务 | 工程包外 |
| 再开第二套关键词页 | Keywords 已收敛，禁止 KeywordResearch 回流 |

### 3.4 建议下一执行序（贴现状，非空周历）

```
P0 收口:  OPT-004（去 EEAT 假分）→ OPT-008（审计/关键词/生成/引用挂闸）→ OPT-006（清单嵌入生成流）
P1 封环:  OPT-005（Score→Schema API 抽屉）→ OPT-003（Brief→问题集/创作中心）→ OPT-007（页内 Playbook）
质量门:   OPT-010（按 §2 快照重写冒烟勾选）
```

Week A–D 原日历（见历史）已大部分兑现；**后续按「半成品收口」而非重新开 Week A**。

---

## 4. 工单包 AG-OPT-001 … AG-OPT-010（含状态）

---

### AG-OPT-001 Score 解释层 + 改分行动清单

**优先级**：P0  
**状态**：**✅ 已交付**（`6cdcaa79`）  
**问题（历史）**  
Citability 引擎存在但无主视图；与 GEOAnalyze 双轨混淆。

**当前证据**  
- `frontend/src/views/GEO/GeoCitability.vue` + 路由 `/geo/citability` + Sidebar「可引用性评分」  
- 调用 `geoScore.analyze` / `analyzeText`；行动 CTA 含 Schema/Optimize/Workspace  

**剩余 / 调整验收**  
- [x] 侧栏可进；URL/正文出五维分  
- [x] 行动可跳转修复工具  
- [x] 与 `/geo/analyze` 文案区分（侧栏已分名）  
- [ ] （衍生）Schema CTA 应对接 OPT-005 真生成器（见 OPT-005）  

**Out of scope**  
- 不改五维权重；不做竞品 Score 排行榜。

---

### AG-OPT-002 审计报告「先修哪类」优先级与行动卡

**优先级**：P0  
**状态**：**✅ 已交付**（`c328eb7d` + `ea2422e4`）  
**问题（历史）**  
`top_issues` 按 severity **字母序**；无类别行动卡。

**当前证据**  
```text
top_issues = sorted(..., key=(critical:0, warning:1, suggestion:2), -len(affected_pages))
fix_categories = _generate_fix_categories(...)
WebsiteAudit.vue 渲染 fix_categories 行动卡
```

**剩余 / 调整验收**  
- [x] critical 优先于 warning/suggestion  
- [x] 首屏类别行动卡  
- [ ] GEO site audit 去掉或标记无 evidence 的通用填充建议（仍 open，可挂本单衍生或小单）  
- [ ] 复审同一 URL 的 critical Δ（可选增强）  

**Out of scope**  
- 不建 Jira 同步；不做自动改站 CMS 插件。

---

### AG-OPT-003 关键词 → GEO 问题地图 → brief 草稿入口

**优先级**：P0  
**状态**：**🟡 部分完成**（`9ac2f779`）  
**问题（历史）**  
`KeywordResearch.vue` 有 questions 但未挂路由；`Keywords.vue` 无问题地图。

**当前证据**  
- 路由仅 `SEO/Keywords.vue`；Tab「GEO 问题地图」；`seoKeywords.expand` → `category_keywords.question`  
- `generateBrief()` 复制 Markdown 到剪贴板  
- `KeywordResearch.vue` **已删除**（双入口漂移风险消除）  

**剩余验收（收口）**  
- [x] `/seo/keywords` 内可见问题地图  
- [x] 选问题可生成 brief 草稿（剪贴板）  
- [ ] 失败/空态更明确；可选同步 `geo_promotion_questions` 问题集  
- [ ] Brief 一键进创作中心（query/seed），而非仅剪贴板  
- [x] 删除或挂路由二选一 → **已删除重复文件**  

**Out of scope**  
- 不承诺真实 CPC/搜索量商业数据源。

---

### AG-OPT-004 E-E-A-T 自评清单产品化

**优先级**：P1 → **升为当前 P0 收口**（假分仍在）  
**状态**：**❌ 未做（Dashboard 假分仍在）**  
**问题**  
真实分析器在 SDK / Optimize enhancement；Dashboard EEAT 接口仍吐样例分；无作者可勾选自评清单产品面。

**证据路径（仍有效）**  
- 真：`autograph-content-sdk/.../eeat_analyzer.py`；`GEOOptimize.vue` `enhancement.eeat`  
- **假**：`backend/routers/geo_dashboard.py` `GET /eeat-analysis` 写死 experience=72.5 等  
- 无：`EEATChecklist` 页 / `/geo/eeat` 路由  

**建议设计**（不变，强调先砍假）  
- 修复或废弃 `GET /geo-dashboard/eeat-analysis`：无 content/url → **空态**；有则委托 `EEATAnalyzer`。  
- UI：Optimize/Score 侧「E-E-A-T 清单」四维 checklist +「用正文自动检测」。  
- 与 Citability Authority 维文案区分。  

**验收标准**  
- [ ] 空库/无 content_id **不再**出现样例 72.5 分  
- [ ] 粘贴正文得真实四维 + 可勾选修复项  
- [ ] 文案区分 E-E-A-T ≠ Citability Authority  

**Out of scope**  
- 不做人工专家审核市场。

---

### AG-OPT-005 Schema/FAQ 与 Score/审计联动

**优先级**：P1  
**状态**：**🟡 部分完成**（`4454713a` API；UI 未封）  
**问题**  
Score 能指出 `missing_schemas`；缺一键生成 JSON-LD 产品闭环。

**当前证据**  
- ✅ `geo_schema.py`：`POST /generate`、`GET /types`；`main.py` include  
- 🟡 `GeoCitability` CTA → `/geo/optimize?tab=schema`（**前端无**对 `geo/schema/generate` 的调用）  
- Optimize 仍主要展示 enhancement.schema 列表  

**剩余验收**  
- [ ] Score「添加 FAQPage」打开生成器抽屉，预填类型，调用 `/geo/schema/generate`  
- [ ] 生成物 `JSON.parse` 合法；可复制 `<script type="application/ld+json">`  
- [ ] 无 FAQ 内容时阻止生成并提示去问题地图  
- [x] 后端 SchemaGenerator 已暴露 HTTP  

**Out of scope**  
- 不自动写入 WordPress；不做 Rich Results 在线探测依赖。

---

### AG-OPT-006 生成后 SEO 检查清单

**优先级**：P1  
**状态**：**🟡 部分完成**（`b22e582e` 组件；**未嵌入**）  
**问题**  
AI 写完后缺「发布前还要做啥」；营销有质检，创作中心无对等体验。

**当前证据**  
- ✅ `frontend/src/components/PostGenerateChecklist.vue`（localStorage 状态）  
- ❌ 无其它 `.vue` import/使用该组件  

**剩余验收**  
- [ ] 创作中心 / AI 生成成功结果区 **实际渲染**清单  
- [ ] ≥5 项深链到 Citability / Schema / Optimize / Keywords 等  
- [ ] auto vs manual 状态可区分  

**Out of scope**  
- 不自动发布；不替代人工事实核对。

---

### AG-OPT-007 引用监测对外诚实 + 空态/限制说明

**优先级**：P0（诚信）  
**状态**：**🟡 大部分完成**（`5ed3c841` 字段；Playbook 弱）  
**问题（历史）**  
页描述诚实但 API 缺 methodology 等字段。

**当前证据**  
- ✅ `citation_tracker.py` 响应含 `source_type` / `verification_status` / `methodology` / `claim_level`  
- ✅ `CitationTracker.vue` 页描述声明 Jina + supports_citation_check false  
- 🟡 产品内短 Playbook（如何解读观察结果）仍弱  

**剩余验收**  
- [x] 网络响应可见 methodology/source_type  
- [x] 文案非「官方引用监控」  
- [ ] 页内/帮助短 Playbook：观察 vs 验证、与 Citability 关系  
- [ ] 空态/无 Jina Key 限制说明完整  

**Out of scope**  
- **伪造引用监测**；冒充厂商官方 API。

---

### AG-OPT-008 配额挂全计费敏感路由

**优先级**：P0  
**状态**：**🟡 部分完成**（中间件 + geo_score；扩面未做）  
**问题**  
QuotaEngine 可用，但敏感路由未统一挂闸。

**当前证据**  
- ✅ `backend/middleware/quota_middleware.py`（`require_quota` / `QuotaFeature`）  
- ✅ `geo_score.py` 内 `consume_or_raise(..., "geo_score")`  
- ❌ `website_audit` / `keyword_research` / `ai_generation` / `citation_tracker` **无** consume/require_quota  

**剩余验收**  
- [ ] 上列路由至少各一处挂闸（测例）  
- [ ] free 档可触发统一超额码  
- [x] 无 Redis 内存回退（GAP-010）仍有效  

**Out of scope**  
- 不谈判 Stripe 套餐价格。

---

### AG-OPT-009 试用路径：登录后 15 分钟内 Score 或 Audit

**优先级**：P0  
**状态**：**✅ 基本交付**（`ed9aeaaa`）  
**问题（历史）**  
功能分散；新用户不知先点哪。

**当前证据**  
- `Dashboard/index.vue`：`showOnboarding`、「15 分钟内完成一次有价值的分析」、Citability / 网站审计卡片、试用示例 tag、快捷操作  

**剩余 / 调整验收**  
- [x] 登录后可见二选一引导  
- [ ] 走查记录：≤3 步到结果（人工验收说明即可）  
- [ ] 完成后主 CTA 收敛到 OPT 行动（可再收紧，避免快捷区过度发散）  

**Out of scope**  
- 不做增长实验平台。

---

### AG-OPT-010 冒烟与回归清单（用户统一测）

**优先级**：P1（质量门）  
**状态**：**❌ 未做（设计清单仍有效，需按 §2 重跑勾选）**  

**建议设计（清单 · 按 2026-09-29 快照更新期望）**

| # | 场景 | 期望（刷新） |
|---|------|--------------|
| S1 | 健康 | `/api/health` 200；前端 8455 可登录 |
| S2 | Citability | `/geo/citability` 五维+行动（**已有页**） |
| S3 | GEOAnalyze | 与 Citability **文案/分项不混** |
| S4 | 网站审计 | start→report；**critical 优先** + fix_categories |
| S5 | 技术 SEO | 单 URL 有结果或明确失败 |
| S6 | GEO site audit | 建议有 evidence 或显式标记通用项 |
| S7 | 关键词问题地图 | Tab 可见；Brief 可复制 |
| S8 | E-E-A-T | **禁止** dashboard 样例分；Optimize 真分或空态 |
| S9 | Schema | 调用 `/geo/schema/generate` 得可复制 JSON-LD |
| S10 | 生成后清单 | 生成成功后 **页面可见** PostGenerateChecklist |
| S11 | 引用监测 | methodology 字段；claim_level 诚实 |
| S12 | GEOChat | 真 `/chat/message`；断网报错 |
| S13 | 发布平台 | 仅四平台；无知乎发布 |
| S14 | Billing 未配置 | 稳定错误/引导 |
| S15 | Admin | 非管理员 403 |
| S16 | 配额 | geo_score 可超额；扩面后审计/生成同等 |
| S17 | 协作 | enabled=false / 503 |
| S18 | Realtime | delivery=`snapshot_polling` |

**验收标准**  
- [ ] PR/迭代结束按上表勾选；**不以文档全 ✅ 代替**  
- [ ] 与 §2 快照冲突时以代码为准回写本表  

---

## 5. 与竞品借鉴的边界

> 用户要求：优化方案结合**当前实际功能**与**发展/优化路径**。竞品周报是输入，不是第二套路线图。

### 5.1 准入规则（必须同时满足）

1. **映射快照**：该想法对应 §2 表中某一「可用 / 半成品 / 缺失」单元格；写明强化哪一格。  
2. **映射 backlog**：落入某个 `AG-OPT-00X` 剩余验收，或新增 `AG-OPT-0xx` 并声明依赖；禁止无名需求。  
3. **不破坏原则**：诚实引用、知乎边界、双分不混、配额真闸、路径证据。  
4. **成熟度优先**：半成品收口（OPT-004/005/006/008）优先于新域功能。

### 5.2 拒收示例

| 竞品启发 | 为何拒收或降级 |
|----------|----------------|
| 「做官方 ChatGPT 引用率大盘」 | 违反诚实；`supports_citation_check` 全 false → 最多进 OPT-007 Playbook 教育 |
| 「再做一套关键词发现 SPA」 | Keywords 已收敛；违反 §3.3 |
| 「上 SSE 协作白板」 | 明确不做；另立项 |
| 「对标竞品再加 10 个审计维度」 | 先保证现有 fix_categories 深链可用，再扩维 |
| 「用样例分撑满 GEO Dashboard」 | 与 GAP-007 / OPT-004 精神冲突 |

### 5.3 可借鉴时的写法模板

```text
竞品点：…
映射快照：§2「…」当前=半成品/缺失
映射工单：OPT-00X 剩余「…」或新建 OPT-0xx
对本产品价值：一句话（用户可感知）
不做：…
验收：可勾选、路径证据
```

---

## 6. 分期路线图（历史 Week A–D + 现状对照）

| 期 | 原计划 | 2026-09-29 对照 |
|----|--------|-----------------|
| Week A | OPT-001 + OPT-009 | **已交付** |
| Week B | OPT-002 + OPT-005 | OPT-002 **已交付**；OPT-005 **API 有、UI 未封** |
| Week C | OPT-003 + OPT-004 + OPT-006 | OPT-003/006 **半成品**；OPT-004 **未做** |
| Week D | OPT-007 + OPT-008 + OPT-010 | OPT-007 **字段已有**；OPT-008 **仅 geo_score**；OPT-010 **未跑** |

**下一期命名建议**：`收口 Sprint`（按 §3.4），不再重复 Week A。

---

## 7. 内容与产品对照表（选题 → 功能页/帮助文）

> 仅选题与落点映射，**不写成稿**。须链回 §2 已存在或明确在建的路由。

| 选题方向 | 对应功能页 / 路由 | 关联工单 | 备注 |
|----------|-------------------|----------|------|
| 什么是 GEO Citability / 如何提高可引用性 | `/geo/citability`（已有） | OPT-001 ✅ | 勿与 `/geo/analyze` 混写 |
| 网站审计后先修什么 | `/seo/website-audit` | OPT-002 ✅ | 强调 fix_categories |
| 从关键词到 AI 会问的问题 | `/seo/keywords` 问题地图 Tab | OPT-003 🟡 | Brief 现为剪贴板 |
| E-E-A-T 自检清单 | Optimize enhancement；**待**清单页 | OPT-004 ❌ | **禁止**引用 dashboard 假分作文宣 |
| 博客加 FAQ/Article Schema | `/geo/schema/generate` + 待抽屉 | OPT-005 🟡 | |
| AI 写完发布前检查 | PostGenerateChecklist（待嵌入） | OPT-006 🟡 | |
| 引用监测能做/不能做 | `/geo/citation-tracker` | OPT-007 🟡 | Playbook 待补 |
| 免费额度与升级 | `/pricing` + 配额错误 | OPT-008 🟡 | 先 Score，再扩面 |
| 5 分钟上手 | Dashboard onboarding | OPT-009 ✅ | |
| 多平台发布（无知乎一键） | 创作中心；platforms API | GAP-002 ✅ | |

---

## 8. 给其他开发工具的交接检查表与建议实施顺序

### 8.1 开干前检查表

- [ ] 仓库：`/Volumes/software/new-code/autograph.ai`；分支 `develop`（含 GAP + 已合 OPT）。  
- [ ] 已读：本文件 §2 快照 + 目标工单；`gap-report.md` / `handoff-pack.md` 作历史。  
- [ ] 本地：`./start.sh`；8455 / 8488；`GET /api/health`。  
- [ ] **只读** `.env.example`；**禁止**把 `.env` 密钥写入文档/PR。  
- [ ] 确认知乎仅采集；发布四平台；双 Score 文案不混。  
- [ ] 本包 **不做**：上线谈判、真知乎开放平台、伪造引用、协作落表、真 SSE。  
- [ ] 新需求先过 §5 竞品边界三问。  

### 8.2 建议实施顺序（收口）

```
OPT-004（去假 EEAT）→ OPT-008（配额扩面）→ OPT-006（清单嵌入）
    → OPT-005（Schema UI）→ OPT-003（Brief 深化）→ OPT-007（Playbook）
    → OPT-010（按 §2 全量勾选）
```

并行约束：  
- OPT-004 与 OPT-006 可并行（不同面）。  
- OPT-008 挂闸单独 PR，避免与大重构捆绑。  
- 已 ✅ 的 OPT-001/002/009 **不要重做**，只接衍生缺口。  

### 8.3 给编码 agent 的约束

- Do NOT 写与本设计无关的大重构。  
- Do NOT 恢复协作演示假数据或 Dashboard 样例指标。  
- Do NOT 将 Jina 结果标记为 ChatGPT/Claude「官方引用」。  
- Do NOT 复活 `KeywordResearch.vue` 第二入口。  
- 每单 PR 描述引用 `AG-OPT-00X` + **剩余**验收勾选。  

---

## 9. 明确不做

| 不做项 | 说明 |
|--------|------|
| 上线部署谈判 | 不实际推 Railway/Vercel 商务与生产切流 |
| 真知乎开放平台 | 保持采集 adapter |
| 伪造引用监测 | 不随机/不模拟平台引用成功 |
| 品牌域名商务 | 不谈判企业采购合同 |
| 协作持久化大项目 | 保持入口隐藏；落表另立项 |
| 真 SSE 推送 | 保持 snapshot polling 诚实 |
| 应用代码写在本文 | 本文仅设计；实现在仓库 PR |
| 脱离快照的竞品追平 | 必须经 §5 |

---

## 附录 A — 双 Score 对照（实施与文案必须遵守）

| 名称 | 入口 | API | 用户一句话 |
|------|------|-----|------------|
| GEO Citability Score | `/geo/citability` | `/api/v1/geo-score` | 「这篇被 AI 摘句引用的结构潜力」 |
| GEO 内容分析 | `/geo/analyze` | `/api/v1/geo/analyze` | 「这篇在各 AI 平台的适配与实体表现」 |

## 附录 B — 审计排序（已落地，留作回归）

```text
SEVERITY_RANK = { critical: 0, warning: 1, suggestion: 2 }
top_issues = sort(all_issues by (SEVERITY_RANK[severity], -affected_pages))
fix_categories = group_by(mapped_category) → cards with deep_link
```

若回归测试再见字母序，按 OPT-002 缺陷重开。

## 附录 C — 修订记录

| 日期 | 说明 |
|------|------|
| 2026-09-26 | 初版：基于 develop+AG-GAP 现状调研，产出 OPT-001～010 |
| 2026-09-29 | **刷新**：对照 develop `@29802bcb` 代码实证，新增 §2 现状能力快照、§3 发展与优化主线、§5 竞品借鉴边界；重标 OPT-001～010 状态（001/002/009 已交付；003/005/006/007/008 半成品；004/010 未做）；确认双 Score 仍并存、Keywords 已收敛、`top_issues` 排序已修、EEAT Dashboard 仍假、配额仅挂 geo_score；调整后续为「半成品收口」序而非重开 Week A |

---

**文档结束。** 实施以仓库代码与本工单**剩余**验收为准；宣称能力以 §2 快照为准。
