# autograph.ai 竞品方案借鉴周报 · 2026-10-21（Asia/Shanghai）

> **产品**：AI 内容 + SEO/GEO SaaS  
> **受众**：独立博主、内容营销团队  
> **发布边界**：wechat / weibo / xiaohongshu / toutiao；知乎 = 采集 only（不重提一键发布）  
> **诚实边界**：Jina 引用检测为启发式；`supports_citation_check` 全为 `False`——禁止营销为官方 AI 引用监控；禁止发明未观测指标  
> **代码对照**：本机 `/Volumes/software/new-code/autograph.ai`  
> - 核对日检出分支：`fix/qa-rework-2026-10-17` @ `b3725103`（相对 `develop` 超前 2 个 vitest/quota 修复，未改产品面）  
> - **基线 `develop` tip**：`dcc9a34e`（`docs: clarify PgBouncer timezone note`，2026-10-17 02:57 +0800）  
> - 相对上周 tip `f48d8a72`：约 **101** 个 commit（含迭代 3 F13–F17 + 大量 QA/PG 兼容修复）  
> **上游文档**：`/workspace/autograph-ai/analysis/product-optimization-plan.md`、`gap-report.md`、`handoff-pack.md`；可选 `iteration-3-design-2026-10-15.md`  
> **上周周报**：`competitor-ideas-2026-10-14.md`（develop @ `f48d8a72`）  
> **抓网窗口**：约 2026-10-14 → 2026-10-21（并核对紧邻窗口的公开 changelog）

---

## 本周对照现状

### 能力快照（代码实证 · develop @ `dcc9a34e`）

判定口径：路由 / 侧栏 / 服务调用；不以 README ✅ 为准。本机 `rg`/`git show develop:` 核对。

| 模块 | 状态 | 证据要点 | 对用户含义 |
|------|------|----------|------------|
| 路由 / Sidebar（审计、Citability、关键词、引用、Schema、技术 SEO、**EEAT、Briefs**） | **已有** | Sidebar 含 `/seo/briefs`、`/seo/website-audit`、`/seo/technical`、`/geo/citation-tracker`、`/geo/site-audit`、`/geo/citability`、`/geo/eeat`、`/geo/schema`（`data-testid`：`nav-seo-briefs` / `nav-geo-eeat`） | 上周「侧栏缺失」已收口 |
| `/geo/eeat` E-E-A-T 清单 | **已有** | F13 `2d336f69` + 侧栏入口；Dashboard 假分此前已去 | 可达自评路径 |
| `/seo/briefs` Brief 列表 | **已有** | F13；`Keywords.vue:771` `router.push('/seo/briefs')`；Briefs 可「发送到创作中心」 | 选题→Brief→创作可达 |
| geo-score / 可引用性评分 | **已有** | `/geo/citability`；Schema CTA 开 `SchemaGeneratorDrawer`（调 `/geo/schema/generate`） | Score 可读可改 + Schema 抽屉封环 |
| GEO 内容分析 `/geo/analyze` | **已有**（双轨） | 与 Citability 并存 | 文案须继续双分不混 |
| 网站审计 `fix_categories` | **已有** | OPT-002 已交付 | 「先修哪类」可用 |
| GEO 网站审计 | **已有偏弱** | F16 `2b722fdc`：`geo_audit_fix_list` 对 `affected_count==0` **skip**；`GEOSiteAudit.vue` 渲染 `fix_list`；`_prioritize_suggestions` **不再** append 三条空 `affected_pages` 通用建议（`affected_pages: []` 仅作分组初始化） | 证据化主路径已通；服务层文案字典仍在，但不灌空证据卡 |
| 关键词 → 问题簇 → Brief | **已有** | F10 + F13 跳转；Brief→创作中心 | 选题主路径可用 |
| 生成后检查清单 | **已有偏弱** | `PostGenerateChecklist` 嵌入 `AIGenerationTab`；含「开头有直接回答段」等；**尚无** TL;DR / 可独立摘引事实句等加深项 | 生成流可复测；结构规则可加深 |
| AI 引用追踪 / Playbook | **已有偏弱** | F14：页内 Playbook 折叠（观察 vs 验证 / 与 Citability / 无 Key）；`submitVerify` 调 `verifyCitation` 真 API；**观察主路径仍 `checkCitation`，未切 `observeCitation`**（G3-5 残留） | 验证诚实闭环已封；观察 API 路径未完全对齐 |
| 「建议下一步」行动聚合 | **已有** | F17：`NextActionsPanel` + `useNextActions`（Citability / 审计 fix / Brief / 引用信号）；Dashboard Overview 嵌入 | 试用首胜 + 跨模块深链 |
| AI 爬虫 / `llms.txt` | **已有** | F12 TechnicalSEO 卡片 | 单 URL 可达性提示 |
| 配额闸 | **已有偏弱** | 多路由已挂；`quota_engine.py` `PLAN_LIMITS` 仍多处 `TODO(product)` | 闸门在，数值待拍板 |
| 发布工厂 | **已有** | `publisher_factory.py`：wechat / weibo / xiaohongshu / toutiao；无知乎发布器 | 边界清晰 |
| 试用引导 15 分钟 | **已有** | Dashboard onboarding + NextActions | 首胜路径保留 |
| 统一冒烟 OPT-010 | **半成品** | 新增 `docs/testing/smoke-runs/2026-10-15.md`（pytest 汇总 + F13/F14 验收勾选）；**无**完整 S1–S20 人工实测矩阵；相对 tip 已漂移到 `dcc9a34e` | 自动测有记录，人工勾选债仍在 |
| 团队协作 / 真 SSE | **缺失（刻意）** | 不变 | 不追 |

### 与产品主线对齐（本周有效）

```
相对 10-14 周报的最大变化:
  迭代 3 F13–F17 已进 develop —— 上周 P0-1/P0-2/P1-1/P1-2 多数勾销
  同期大量 QA/PostgreSQL 兼容修复（BUG-021…047 等），产品面稳定优先于新功能

闭环进度:
  1 Citability 可读可改     → 已有；Schema 抽屉已接线
  2 审计先修哪类           → 网站审计 + GEO fix_list 证据化已有
  3 诚实引用               → Playbook + verify 真接已有；observe 主路径仍欠切
  4 关键词→问题地图→Brief → 侧栏/跳转/创作中心已通
  5 试用首胜               → onboarding + NextActions 已有

下一执行序（贴代码，非再开大域）:
  P0 残留: Citation 观察改走 observe；按 dcc9a34e 补全人工冒烟勾选
  P1 加深: 清单可摘块规则；配额数值拍板
  仍不跟: 官方多模型引用大盘 / MCP 产品化 / 平台扩面 / 知乎发布
```

---

## 建议采纳（P0 / P1 / P2）

每条均满足：映射现有模块或 AG-OPT/AG-GAP/G3 剩余项；推进产品闭环；写明相对现状是 **复用 / 增补 / 禁止重建**。

### P0-1 引用观察主路径切到 `observe`（G3-5 残留 · **延续并更新证据**）

| 项 | 内容 |
|----|------|
| **来源** | **内生**（迭代 3 G3-5 / OPT-007 收口残债）。竞品对照仅作「观察≠官方监测」教育对照，不跟 Frase/Surfer 监测产品化 |
| **映射模块** | `CitationTracker.vue` + `citationTracker.ts` `observeCitation`；AG-OPT-007 |
| **差距** | Playbook + `submitVerify`→真 API **已完成**（上周 P0-2 勾销）；页内检测仍 `checkCitation`（约 L471/L587），`observeCitation` 已导出未用 |
| **动作** | **复用**后端 `POST /citation/observe` 与前端 `observeCitation`；**增补**观察 Tab/按钮改走 observe，错误态（含无 Jina Key 503）可见；**禁止重建**多引擎官方引用率仪表盘 |
| **验收** | 观察请求打到 `/observe`；失败可见且不假成功；Playbook 文案与行为一致；UI 无「官方引用监控」 |

### P0-2 人工冒烟勾选落盘（相对 `dcc9a34e` · **延续并更新**）

| 项 | 内容 |
|----|------|
| **来源** | **内生**（OPT-010 / 上周 P0-3） |
| **映射模块** | 全链路 / `docs/testing/smoke-checklist.md` / `smoke-runs/` |
| **差距** | `2026-10-15.md` 有 pytest（793 passed 等）与 F13/F14 专项勾选；**缺** S1–S20 类人工场景（Citability/审计/Brief/EEAT/Schema/清单/引用观察/配额/四平台/AI crawler）在 **当前 tip** 上的实测矩阵 |
| **动作** | **复用**既有清单与 `smoke.sh`；新建 `docs/testing/smoke-runs/2026-10-21.md`（或执行日）写 tip=`dcc9a34e`（或当日 develop）；**禁止**再写一套冒烟脚手架 |
| **验收** | 新文件含 tip sha + 人工勾选表；关键路径至少标「通过 / 阻塞原因」 |

### P1-1 生成清单加深「可摘块」（BLUF / 事实句 / TL;DR）— **延续可加深**

| 项 | 内容 |
|----|------|
| **来源** | **竞品结构信号** AEOlens Checks（BLUF、quotable blocks、SUMMARY/TL;DR——公开页长期能力，本周 changelog 无新版）；**内生** F11 / 上周 P1-3 |
| **映射模块** | `PostGenerateChecklist` + Citability；OPT-006 / F11 衍生 |
| **差距** | 已有「开头有直接回答段」等；仍缺「段落首句结论 / 可独立摘引事实句 / TL;DR 段」规则项 |
| **动作** | **增补**清单规则与文案；深链 Citability 复测；**禁止**宣称「一键提升 x% 引用率」或挪用他人营销数字为我方指标 |
| **验收** | 生成成功后可见 ≥2 条新增 AI 结构检查；分数只称规则检测 |

### P1-2 配额数值产品拍板（占位清理）— **延续**

| 项 | 内容 |
|----|------|
| **来源** | **内生**（`quota_engine.py` `TODO(product)`；上周 P2-2 升为可交接） |
| **映射模块** | `QuotaEngine` / F6 / OPT-008 衍生 |
| **差距** | 闸已挂（含本周 QA 对 refund/5xx 退还的加固）；free/pro 数字仍占位 |
| **动作** | 产品定值后替换占位；**不**扩新计费大盘或 Agent Analytics 式日志 SaaS |
| **验收** | 代码无关键限流键的 `TODO(product)`；超额错误码稳定 |

### P1-3 NextActions 信号诚实打磨（可选小单）

| 项 | 内容 |
|----|------|
| **来源** | **竞品形态** Surfer Recommendations（「下一步行动列表」——月初已有，本周无新独立功能帖）；**内生** F17 已落地 |
| **映射模块** | `NextActionsPanel` / `useNextActions`；试用首胜闭环 |
| **差距** | 组件已有；审计信号走 website-audit 历史（`85371b8a` 修复）；可再打磨空态文案、与 onboarding 不重复、每条深链可点 |
| **动作** | **复用**已有信号；**增补**空态/优先级文案；**禁止**接入官方多模型引用率或买外链市场 |
| **验收** | 无 Citability/审计/Brief 时诚实空态 + 引导首胜；有数据时 3–5 条可点且映射现有路由 |

### P2-1 Clearscope「AI Term Presence」→ 问题簇用语提示（有数据才做）

| 项 | 内容 |
|----|------|
| **来源** | **竞品** Clearscope AI Term Presence（既有公开说明；本窗口无新核实 changelog） |
| **映射模块** | Keywords 问题簇 / Brief |
| **差距** | 我方无模型回答采样管线 |
| **动作** | **仅当**有诚实数据源再议；否则保持 fan-out；**禁止**伪造官方 AI 词频 API |
| **验收** | 有来源标注；无来源则不做 |

---

## 明确不适合

| 竞品/方向 | 为何不适合（本阶段） |
|-----------|----------------------|
| Surfer AI Tracker / Agent Analytics（爬虫日志大盘）/ MCP 出 Beta 全链路 agent 产品化 | 诚实原则 + 我方 Open API/MCP 仍实验；F17 已借鉴「行动列表」形态，**不再**跟监测/MCP |
| Frase AI Visibility / ChatGPT App / 多引擎 Appearance Rate + AI Referrals | `supports_citation_check` 全 false；禁止官方引用监控卖点；ChatGPT 内嵌 App 不映射当前收口债 |
| AEOlens Buyer Simulation / AI Visibility Index 排行榜 | 同上；可借鉴结构检查，不跟模拟大盘与公开排行榜 |
| BotRank 多引擎每日引用率与行业分位 | 禁止官方引用监控 |
| AutoPost / 即推 GEO：WP 或超多平台日更工厂 | 受众与发布边界不同；四平台已清晰 |
| 知乎一键发布 | 产品边界 = 采集 only |
| 蚁小二式「40+ 平台一键发」 | 不增强 Score/审计/问题地图闭环 |
| Clearscope/MarketMuse 企业 topical inventory / 付费 SERP | 未映射当前残留债；不承诺 CPC |
| 团队协作持久化 / 真 SSE | 刻意 503 / snapshot |
| 再开第二套关键词 SPA | Keywords 已收敛 |
| 用样例分撑满 GEO Dashboard | 与去假精神冲突 |

---

## 相对上周变化

| 维度 | 说明 |
|------|------|
| 周报节奏 | 10-14 → 10-21 连续有效周报 |
| 代码基线 | 上周 `f48d8a72` → 本周 `dcc9a34e`（+约 101 commits）；工作区另有 `fix/qa-rework-2026-10-17` @ `b3725103`（未合 develop 的 2 个小修） |
| 上周建议项去向 | **P0-1 侧栏 EEAT/Briefs → 已完成**（F13）；**P0-2 Playbook+verify → 已完成**（F14，观察路径仍欠）；**P0-3 冒烟 → 半完成**（有 10-15 报告，缺 S1–S20 人工全勾 + tip 已新）；**P1-1 GEO 空证据 → 已完成**（F16）；**P1-2 站内下一步 → 已完成**（F17）；**P1-3 可摘块 → 未加深**（保留为 P1-1）；**P2 配额 → 仍开**（升为 P1-2）；**P2 AI Term → 仍开** |
| 竞品近 1 周公开动态 | **稀疏**。Surfer Updates 索引最新产品帖仍停在 **Oct 5**（MCP/Recommendations/Agent Analytics 等，上周已记）；文档页有 Oct 16 MCP、Oct 20 AI Tracker 说明刷新，**无**新独立功能发布帖。Frase changelog **Oct 7**「官方 ChatGPT App」（紧邻窗口，可核实）。AEOlens changelog 最新仍 **2026-06-21**。Clearscope/MarketMuse/AutoPost/BotRank：**未见**本窗口可核实的产品 changelog |
| 本周可执行偏移 | **从「合 F13–F17」转为「收口残留」**：observe 主路径、人工冒烟、清单加深、配额拍板；监测大盘/MCP/扩平台 **仍不跟** |

---

## 竞品观察来源（仅列实际打开/检索到的）

| 来源 | URL | 观察到的要点（不发明指标） |
|------|-----|---------------------------|
| Surfer Updates 索引 | https://surferseo.com/updates/ | 最新产品条目日期停在 Oct 5, 2026；本窗口无更新条目 |
| Surfer October Roundup | https://surferseo.com/blog/whats-new-at-surfer-october-2026-product-roundup/ | Oct 9：MCP 出 Beta、Recommendations、Agent Analytics closed beta、Topical Map 重建（上周已记） |
| Surfer Recommendations | https://surferseo.com/updates/ai-visibility-recommendations-october2026/ | Oct 5：AI Search Analytics → on/off-page 行动列表 |
| Surfer MCP 文档 | https://docs.surferseo.com/en/articles/12944186-surfer-mcp | 文档标注 Oct 16, 2026 刷新；能力描述与月初一致 |
| Surfer AI Tracker 文档 | https://docs.surferseo.com/en/articles/11667466-ai-tracker | 文档标注 Oct 20, 2026；强调 Recommendations 联动——**非**我方可产品化监测 |
| Frase Changelog | https://docs.frase.io/whats-new | **Oct 7**：官方 ChatGPT App；Sep 23 Research 导出/Opportunities 等（窗口外为主） |
| AEOlens Changelog | https://aeolens.ai/changelog | 最新 v2026.6.3 = **June 21, 2026**；本窗口无新条目 |
| AEOlens Checks | https://aeolens.ai/checks | 结构检查分类（BLUF/quotable 等）——借鉴清单规则，不跟监测 |
| Clearscope AI Term Presence | https://www.clearscope.io/blog/introducing-ai-term-presence | 既有能力页；本窗口无新核实产品帖 |
| BotRank News | https://www.botrank.ai/news | Oct 上旬多为行业博文，非产品 changelog |
| AutoPost GEO/AEO 页 | https://autopost.ai/en/generative-engine-optimization/ 等 | WP+EEAT+Schema 流水线叙事；**无** Oct 中下旬更新证据 |

**本周公开更新结论**：稀疏。不以「竞品新功能清单」驱动迭代；以内生残留债（observe / 冒烟 / 清单 / 配额）为主。

---

## 附：建议交接优先级（给 Hermes / 工程）

```
1) P0-1 Citation 观察主路径改 observeCitation（G3-5）
2) P0-2 基于 dcc9a34e 人工冒烟勾选落盘（S1–S20 或等价矩阵）
3) P1-1 PostGenerateChecklist 可摘块规则加深
4) P1-2 配额 PLAN_LIMITS 产品拍板去 TODO(product)
5) P1-3（可选）NextActions 空态/优先级打磨
6) P2 AI Term Presence 仅有诚实数据源时再议
```

**已勾销（勿再开单）**：侧栏 EEAT/Briefs；Citation Playbook 块 + verify 真接；GEO audit 空证据三条填充；Dashboard「建议下一步」组件首版。

**Out of scope（本周报）**：定价谈判、域名商务、知乎开放平台、伪造引用、协作落表、真 SSE、Surfer MCP/Agent Analytics 产品化、改应用代码（本文件仅方案）。

---

**文档结束。** 采纳项须再过 `product-optimization-plan.md` §5 准入规则；下期快照以当时 `develop` tip 为准。
