# autograph.ai 竞品方案借鉴周报 · 2026-10-28（Asia/Shanghai）

> **产品**：AI 内容 + SEO/GEO SaaS  
> **受众**：独立博主、内容营销团队  
> **发布边界**：wechat / weibo / xiaohongshu / toutiao；知乎 = 采集 only（不重提一键发布）  
> **诚实边界**：Jina 引用检测为启发式；`supports_citation_check` 全为 `False`——禁止营销为官方 AI 引用监控；禁止发明未观测指标  
> **代码对照**：本机 `/Volumes/software/new-code/autograph.ai`（桌面机 `192.168.18.181` 已连）  
> - 核对日检出工作区另有 `research/openseo-mcp-2026-10-25`（**未作本周能力基线**）  
> - **基线 `develop` tip**：`e5676292`（`fix: restore frontend/package-lock.json…`，2026-10-21 14:22 +0800）  
> - 相对上周 tip `dcc9a34e`：约 **4** 个 commit（CI-03 清单 TL;DR 测例、CI-05 NextActions 空态、上周周报文档、lockfile 修复）  
> **上游文档**：`/workspace/autograph-ai/analysis/product-optimization-plan.md`、`gap-report.md`、`handoff-pack.md`  
> **上周周报**：`competitor-ideas-2026-10-21.md`（develop @ `dcc9a34e`）  
> **抓网窗口**：约 2026-10-21 → 2026-10-28（并核对紧邻窗口的公开 changelog）

---

## 本周对照现状

### 能力快照（代码实证 · develop @ `e5676292`）

判定口径：路由 / 侧栏 / 服务调用；不以 README ✅ 为准。本机 `git show develop:` / `rg` 核对。

| 模块 | 状态 | 证据要点 | 对用户含义 |
|------|------|----------|------------|
| 路由 / Sidebar（审计、Citability、关键词、引用、Schema、技术 SEO、EEAT、Briefs） | **已有** | Sidebar 含 `/seo/briefs`、`/seo/website-audit`、`/seo/technical`、`/geo/citation-tracker`、`/geo/site-audit`、`/geo/citability`、`/geo/eeat`、`/geo/schema`（`nav-seo-briefs` / `nav-geo-eeat`） | 入口齐全，相对上周无回归 |
| `/geo/eeat` E-E-A-T 清单 | **已有** | 侧栏 + 路由仍在 | 可达自评路径 |
| `/seo/briefs` Brief 列表 | **已有** | 侧栏 + 路由仍在 | 选题→Brief→创作可达 |
| geo-score / 可引用性评分 | **已有** | `/geo/citability`；Schema CTA / 抽屉路径保留 | Score 可读可改 |
| GEO 内容分析 `/geo/analyze` | **已有**（双轨） | 与 Citability 并存 | 文案须继续双分不混（冒烟 S3 仍欠人工） |
| 网站审计 `fix_categories` | **已有** | OPT-002 已交付 | 「先修哪类」可用 |
| GEO 网站审计 | **已有偏弱** | 证据化主路径上周已通；服务层文案字典仍在 | 可用，纯度仍弱于网站审计行动卡 |
| 关键词 → 问题簇 → Brief | **已有** | Keywords + Briefs + 创作中心 | 选题主路径可用 |
| 生成后检查清单 | **已有** | `PostGenerateChecklist`：`first-sentence-direct` / `fact-blocks` / `self-contained-paras` / `quotable-sentences` / `tldr-summary` 等已在；CI-03 修 TL;DR 误匹配 | 上周「可摘块加深」已落地 |
| AI 引用追踪 / Playbook | **已有** | 页内主路径 `observeCitation` → `POST /citation/observe`（约 L588）；`checkCitation` 仅 API 导出残留，**Vue 主路径不再调用**；Playbook + `submitVerify` 保留 | 上周 P0-1（observe）已勾销 |
| 「建议下一步」行动聚合 | **已有** | F17 + CI-05：空态与 Dashboard onboarding 区分、诚实聚焦首胜 | 试用首胜保留；证据条仍可加深 |
| AI 爬虫 / `llms.txt` | **已有** | TechnicalSEO 卡片 | 单 URL 可达性提示 |
| 配额闸 | **已有偏弱** | 多路由已挂 `require_quota`（geo_score / website_audit / keyword / ai_generation / citation / eeat / agent 等）；`quota_engine.py` `_DEFAULT_PLAN_LIMITS` **仍多处 `TODO(product)`** | 闸门在，数值待拍板——**本周主残留** |
| 发布工厂 | **已有** | `publisher_factory.py`：wechat / weibo / xiaohongshu / toutiao；无知乎发布器 | 边界清晰 |
| 试用引导 15 分钟 | **已有** | Dashboard onboarding + NextActions | 首胜路径保留 |
| 统一冒烟 OPT-010 | **半成品** | `docs/testing/smoke-runs/2026-10-21.md` 已有 S1–S20 矩阵（tip 记为 `ea63b584` / 父 `dcc9a34e`）；多项 ⚠️ 因缺登录/AI Key/外网阻塞；**尚未**相对当前 develop tip `e5676292` 重跑人工 UI | 自动测有记录；需 Key 的人工路径仍欠 |
| 团队协作 / 真 SSE | **缺失（刻意）** | 不变 | 不追 |

### 与产品主线对齐（本周有效）

```
相对 10-21 周报的最大变化:
  仅 +4 commits —— 产品面以「收口兑现」为主，无新开大域
  CI-03 / CI-05 把上周 P1 清单加深与 NextActions 空态打磨合入 develop
  Citation 观察主路径已切 observe（上周 P0-1 勾销）

闭环进度:
  1 Citability 可读可改     → 已有
  2 审计先修哪类           → 已有
  3 诚实引用               → Playbook + observe + verify 已有
  4 关键词→问题地图→Brief → 已有
  5 试用首胜               → onboarding + NextActions 已有

下一执行序（贴代码，非再开大域）:
  P0 残留: 配额 PLAN_LIMITS 产品拍板；相对 e5676292 补齐需 Key 的人工冒烟
  P1 加深: NextActions「问题+证据+开工」证据条；双分不混文案人工核对
  仍不跟: 官方多模型引用大盘 / MCP 产品化 / 平台扩面 / 知乎发布 / 买外链市场
```

---

## 建议采纳（P0 / P1 / P2）

每条均满足：映射现有模块或 AG-OPT/AG-GAP/G3 剩余项；推进产品闭环；写明相对现状是 **复用 / 增补 / 禁止重建**。

### P0-1 配额数值产品拍板（占位清理）— **延续，升为唯一产品门禁债**

| 项 | 内容 |
|----|------|
| **来源** | **内生**（`quota_engine.py` `_DEFAULT_PLAN_LIMITS` 多处 `TODO(product)`；上周 P1-2） |
| **映射模块** | `QuotaEngine` / OPT-008 衍生 / 冒烟 S16 |
| **差距** | 闸已挂多路由；free/pro 数字仍占位；无产品定值则试用首胜与超额体验不可验收 |
| **动作** | 产品定 free/pro（及 agency）各 feature 数值后替换占位并去掉相关 `TODO(product)`；**禁止**扩新计费大盘或 Agent Analytics 式爬虫日志 SaaS |
| **验收** | 限流键无悬空 `TODO(product)`；超额错误码稳定；S16 可标通过或明确「环境跳过原因」 |

### P0-2 人工冒烟相对 `e5676292` 补齐需 Key/登录路径 — **延续并换 tip**

| 项 | 内容 |
|----|------|
| **来源** | **内生**（OPT-010；上周 P0-2 半完成） |
| **映射模块** | 全链路 / `docs/testing/smoke-checklist.md` / `smoke-runs/` |
| **差距** | `2026-10-21.md` 已有 S1–S20 与 pytest/vitest 汇总；S2/S2b/S3/S5/S6/S7b/S9/S12/S14/S16/S19 等多标 ⚠️（缺登录、AI Key、外网）；报告 tip 为 `ea63b584`，**当前 develop tip 已是 `e5676292`** |
| **动作** | **复用**既有清单与 `smoke.sh`；新建 `docs/testing/smoke-runs/2026-10-28.md`（或执行日）写 tip=`e5676292`；优先勾选 Citability / Brief / Schema / GEOChat / 引用观察 / 配额 / 双分文案；**禁止**再写一套冒烟脚手架 |
| **验收** | 新文件含 tip sha + 人工勾选表；关键路径标「通过 / 阻塞原因」；阻塞须写清缺 Key/环境，不得标假通过 |

### P1-1 NextActions「问题 + 证据 + 开工」证据条加深 — **竞品形态借鉴**

| 项 | 内容 |
|----|------|
| **来源** | **竞品** Frase Changelog **2026-10-21**「AI Visibility, Rebuilt」Recommendations：打开一条可见问题、证据（prompts/competitors/cited sites）、步骤与开工按钮；Surfer Recommendations 月初已有行动列表（本窗口 Updates 索引仍停在 Oct 5，无新帖）。**内生** F17 / CI-05 已落地组件 |
| **映射模块** | `NextActionsPanel` / `useNextActions`；试用首胜闭环 |
| **差距** | 已有信号类型（Citability 未跑/低分、审计高优、Brief 草稿、引用 Playbook）与诚实空态；**尚缺**「每条行动附 1 行可点证据摘要」（例如最近低分维度名、审计 top issue 标题、Brief 标题）再深链现有路由 |
| **动作** | **复用**现有 `signals` 与历史 API；**增补**证据短文案 + 深链；**禁止**接入官方多模型 Appearance Rate / Share of Voice / 买外链 / 情绪大盘 |
| **验收** | 有数据时 3–5 条可点且含证据摘要；无数据时诚实空态 + 引导首胜；UI 无「官方 AI 引用率」措辞 |

### P1-2 双分不混文案人工核对落盘 — **内生（冒烟 S3）**

| 项 | 内容 |
|----|------|
| **来源** | **内生**（产品原则「双分不混」；`smoke-runs/2026-10-21.md` S3 仍 ⚠️） |
| **映射模块** | `/geo/citability` vs `/geo/analyze` vs `/geo/eeat`；侧栏文案 |
| **差距** | 三页并存；自动化无法代替「用户是否把 Citability 与 GEO 分析当成同一分」的文案核对 |
| **动作** | 人工打开三页，核对标题/说明/空态是否区分；若混淆则**增补**短说明；结果写入当次 smoke-run；**禁止**合并两套 Score API |
| **验收** | smoke 表 S3 标通过或列出具体混淆句与改法；用户可见文案不把两套分叫成同一指标 |

### P2-1 Clearscope Query Discovery / AI Term Presence → 问题簇提示（有数据才做）

| 项 | 内容 |
|----|------|
| **来源** | **竞品** Clearscope Query Tracking / Discovery、AI Term Presence（第三方对照文 2026-10-20 可读到能力名；**本窗口未见** Clearscope 官方可核实产品 changelog） |
| **映射模块** | Keywords 问题簇 / Brief |
| **差距** | 我方无模型回答采样管线；问题地图仍靠 fan-out / 检索扩展 |
| **动作** | **仅当**有诚实数据源再议；否则保持现状；**禁止**伪造官方 AI 词频 API |
| **验收** | 有来源标注；无来源则不做 |

---

## 明确不适合

| 竞品/方向 | 为何不适合（本阶段） |
|-----------|----------------------|
| Frase AI Visibility 大盘（Overview / Trends / Appearance Rate / Share of Voice / 分地点地图 / Sentiment 大盘） | `supports_citation_check` 全 false；禁止官方引用监控卖点；可借鉴「建议+证据」形态，**不跟**监测产品化 |
| Surfer AI Tracker / Agent Analytics / MCP 出 Beta 全链路 agent / 买提及市场 | 诚实原则 + 我方 Open API/MCP 仍实验；Updates 本窗口无新帖，亦不应回头跟 |
| AEOlens Buyer Simulation / AI Visibility Index 排行榜 | 同上；Checks 结构规则已借鉴进清单，不跟模拟大盘与公开排行榜 |
| BotRank 多引擎每日引用率与行业分位 / Bob GEO Agent 全自动 | 本窗口仅行业博文，无产品 changelog；禁止官方引用监控 |
| AutoPost / 即推 GEO / 多乐猫等「10+～50+ 平台日更工厂」 | 受众与发布边界不同；四平台已清晰 |
| OptAEO 电商 AI shopping 表面扩展 | 映射电商商品数据，非独立博主内容 SaaS 主线 |
| 知乎一键发布 | 产品边界 = 采集 only |
| Clearscope/MarketMuse 企业 topical inventory / 付费 SERP | 未映射当前残留债；不承诺 CPC |
| 团队协作持久化 / 真 SSE | 刻意 503 / snapshot |
| 再开第二套关键词 SPA | Keywords 已收敛 |
| 用样例分撑满 GEO Dashboard | 与去假精神冲突 |

---

## 相对上周变化

| 维度 | 说明 |
|------|------|
| 周报节奏 | 10-21 → 10-28 连续有效周报 |
| 代码基线 | 上周 `dcc9a34e` → 本周 `e5676292`（+约 **4** commits）；工作区另有 `research/openseo-mcp-2026-10-25`（含未合 develop 改动，**不作本周快照**） |
| 上周建议项去向 | **P0-1 observe → 已完成**（主路径 `observeCitation`）；**P0-2 冒烟 → 半完成**（有 10-21 报告 + S1–S20，缺 Key 路径 + tip 已新到 `e5676292`）；**P1-1 可摘块 → 已完成**（清单含 quotable/TL;DR/首句等 + CI-03）；**P1-2 配额 → 仍开**（升为本周 P0-1）；**P1-3 NextActions 空态 → 已完成**（CI-05）；**P2 AI Term → 仍开** |
| 竞品近 1 周公开动态 | **偏稀疏，但有一条可核实新品帖**。**Frase** Changelog **Oct 21**：AI Visibility 重建（六 Tab、Recommendations 含证据与开工、分地点、Sentiment）——形态可借鉴，产品化监测**不跟**。**Surfer** Updates 索引最新产品帖仍停在 **Oct 5**（与上周一致）。**AEOlens** changelog 最新仍 **2026-06-21**。**BotRank** News 为行业博文（至 Oct 24），**未见**产品 changelog。Clearscope/MarketMuse/AutoPost：**未见**本窗口可核实官方产品 changelog |
| 本周可执行偏移 | **从「observe / 清单 / NextActions 收口」转为「配额拍板 + 冒烟补 Key 路径 + NextActions 证据条」**；监测大盘/MCP/扩平台 **仍不跟** |

---

## 竞品观察来源（仅列实际打开/检索到的）

| 来源 | URL | 观察到的要点（不发明指标） |
|------|-----|---------------------------|
| Frase Changelog | https://docs.frase.io/whats-new | **Oct 21**：AI Visibility 重建（Overview/Trends/Prompts/AI referrals/Recommendations/Logs；Recommendations 含问题+证据+步骤；分地点；Sentiment）。Oct 7 ChatGPT App（上周已记） |
| Surfer Updates 索引 | https://surferseo.com/updates/ | 最新产品条目日期停在 **Oct 5, 2026**；本窗口无新更新条目 |
| Surfer Oct Roundup / MCP / Recommendations | 同索引下 Oct 5 帖 | MCP 出 Beta、Recommendations、Agent Analytics closed beta、Topical Map——上周已记，本周无增量 |
| AEOlens Changelog | https://aeolens.ai/changelog | 最新 v2026.6.3 = **June 21, 2026**；本窗口无新条目 |
| AEOlens Checks | https://aeolens.ai/checks | 结构检查（BLUF / quotable / SUMMARY 等）——已映射清单规则，不跟监测 |
| BotRank News | https://www.botrank.ai/news | Oct 中下旬多为行业博文，非产品 changelog |
| Clearscope / MarketMuse | 检索 + 第三方对照页（如 aiknowsus 2026-10-20 读到） | Clearscope 有 Query Tracking 等能力名；**无**本窗口官方可核实 changelog；MarketMuse 页面对 AI answer tracking **未见**产品化宣称 |
| 中文 GEO 分发工具（即推等） | 检索摘要 | 多平台日更/Agent 叙事；与四平台边界冲突，列入不适合 |

**本周公开更新结论**：除 Frase Oct 21「Recommendations 证据化」外整体稀疏。不以「竞品新功能清单」驱动迭代；以内生残留债（配额拍板 / 冒烟补 Key / NextActions 证据条 / 双分文案）为主。

---

## 附：建议交接优先级（给 Hermes / 工程）

```
1) P0-1 QuotaEngine PLAN_LIMITS 产品拍板去 TODO(product)
2) P0-2 基于 e5676292 人工冒烟补齐需 Key/登录路径（新建 smoke-runs/当日.md）
3) P1-1 NextActions 证据摘要条（问题+证据+深链开工；不跟官方引用率）
4) P1-2 双分不混三页文案人工核对写入 smoke
5) P2 AI Term / Query Discovery 仅有诚实数据源时再议
```

**已勾销（勿再开单）**：侧栏 EEAT/Briefs；Citation Playbook + verify；观察主路径改 observe；GEO audit 空证据填充；Dashboard NextActions 首版 + 空态打磨；PostGenerateChecklist 可摘块（首句/事实块/可摘句/TL;DR）加深。

**Out of scope（本周报）**：定价谈判、域名商务、知乎开放平台、伪造引用、协作落表、真 SSE、Surfer MCP/Agent Analytics 产品化、Frase AI Visibility 大盘对标、改应用代码（本文件仅方案）。

---

**文档结束。** 采纳项须再过 `product-optimization-plan.md` §5 准入规则；下期快照以当时 `develop` tip 为准。
