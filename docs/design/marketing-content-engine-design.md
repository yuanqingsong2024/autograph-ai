# 营销内容引擎进化设计方案（Marketing Content Engine）

> 基于 `coreyhaines31/marketingskills`（50.5k star，MIT）方法论分析的落地设计。
> 将"A/B 测试方法论、转化文案框架、Hook 系统、营销心理学"内化为 autograph.ai 产品能力。
> 版本：v1.0 | 日期：2026-09-16 | 状态：草案（待评审）

---

## 目录

1. [背景与目标](#1-背景与目标)
2. [现状基线](#2-现状基线)
3. [总体架构](#3-总体架构)
4. [M1 品牌档案（Brand Profile）](#4-m1-品牌档案brand-profile)
5. [M2 营销生成引擎（Hook / 标题公式 / 转化叙事 / 矩阵生成）](#5-m2-营销生成引擎)
6. [M3 营销转化质检（Conversion Readiness Check）](#6-m3-营销转化质检)
7. [M4 心理学说服层](#7-m4-心理学说服层)
8. [M5 推广分发内容模板](#8-m5-推广分发内容模板)
9. [数据模型设计](#9-数据模型设计)
10. [API 设计](#10-api-设计)
11. [前端设计](#11-前端设计)
12. [与现有技能系统衔接](#12-与现有技能系统衔接)
13. [测试计划](#13-测试计划)
14. [实施路线图](#14-实施路线图)
15. [风险与回滚](#15-风险与回滚)

---

## 1. 背景与目标

### 1.1 分析结论回顾

对 marketingskills 的详细分析（见会话记录）得出四层可借鉴价值，本设计全部承接：

| 层 | 内容 | 来源 |
|----|------|------|
| L1 | Princeton GEO 研究（KDD 2024）量化优化手段、内容可提取性检查、AI 可见度监控 | ai-seo 技能 |
| L2 | 产品营销上下文文档、Programmatic SEO 12 playbook、内容策略框架 | product-marketing / programmatic-seo |
| L3 | SaaS 自身获客转化手册 | pricing / onboarding / churn-prevention |
| L4 | 技能 eval 体系、基座依赖图、工具注册表 | 仓库级工程组织 |

**本次设计聚焦"文章/文案生成"主线**（用户前轮确认的优先方向），其余（网站审计扩展、AI 可见度监控）仅作衔接提及，不展开。

### 1.2 进化目标

把 autograph.ai 从"**SEO 文章生成器**"进化为"**营销效果内容引擎**"，核心能力升级：

1. **从"能生成"到"为转化生成"**：生成时内置转化叙事结构（现状不适 → 更好愿景 → 行动路径），而非通用篇章结构。
2. **从"一款提示词"到"方法论驱动"**：标题/Hook 按公式矩阵批量生成，输出带决策注解与备选。
3. **从"无记忆"到"品牌档案"**：一次维护品牌上下文，所有生成/优化功能自动引用（对齐 product-marketing 模式）。
4. **从"SEO 单分数"到"GEO + 转化双分数"**：新增营销转化友好度评分，两套建议互通。
5. **从"一次性内容"到"可回归质量"**：建立营销文案质检规则引擎（对齐 L4 eval 思路，落地为自动化测试 + 评分）。

### 1.3 非目标（本次不做）

- 网站审计功能扩展（robots.txt AI 爬虫检查等）——沿用 v2.0 规划，本设计不展开。
- AI 可见度监控（引用率采样监控）——单独立项。
- 广告视频创意生成（ad-creative 的视频规格部分）——与文章生成主线无关。

---

## 2. 现状基线

### 2.1 关键代码路径（已核实）

| 层 | 文件 | 现状 |
|----|------|------|
| SDK 生成 | `autograph-content-sdk/autograph_content_sdk/processors/generator.py` | `ContentGenerator.build_prompt()` 构建中文 prompt；`STYLE_PRESETS` 含 `marketing="营销推广、吸引眼球、引导转化"`（仅一句话指引）；平台 7 类、内容类型 7 类；支持 `ad` / `title` 类型 |
| SDK 分析 | `autograph-content-sdk/autograph_content_sdk/analyzers/` | 21 个分析器：`geo_citability.py`（5 维评分）、`answer_block.py`、`eeat_analyzer.py`、`schema_generator.py`、`topic_cluster_analyzer.py` 等 |
| 后端路由 | `backend/routers/ai_generation.py` | `POST /api/ai/generate`，参数 `content_type/style/platform/title/additional_requirements/source_data_ids/model/max_tokens/temperature`；结果落 `generated_contents` 表 |
| 后端服务 | `backend/services/content_generator.py` | SDK 薄壳 + `ModelManagerAIAdapter` 注入；`get_content_generator()` 单例 |
| 前端 | `frontend/src/views/CreationCenter/` | `AIGenerationTab.vue`（生成主界面）+ composables / components |
| 技能框架 | `backend/services/skills/` | 已有 `dynamic_skill_manager.py` / `skill_workflow_executor.py` / `registry.py`，含 content-generation、geo-optimization 等 4 技能 |
| GEO 评分 | `backend/routers/geo_score.py` | `GEOCitabilityScorer` 5 维：Answer Block 30% / Self-Containment 25% / Structure 20% / Statistics 15% / Authority 10%；`/api/geo/analyze`（URL）、`/analyze/text`（文本） |

### 2.2 现状缺口

1. `marketing` 风格只有一句 guidance，无结构化方法论（无公式、无 Hook、无叙事结构）。
2. prompt 无品牌上下文注入——每次生成都需用户重复交代定位/受众/竞品。
3. 生成结果无营销维度质检，`geo_score` 只覆盖 GEO 可引用性。
4. 无"标题/Hook 矩阵生成"能力；`title` 类型仅要求"生成 5-10 个备选"，无公式约束。
5. 无评估文档断言资产（L4 evals 类比空白）。

---

## 3. 总体架构

### 3.1 变化概览

```
前端 CreationCenter（扩展 Tab + 新面板）
        │ axios
        ▼
后端 routers/marketing.py（新增）
        │
        ▼
后端 services/marketing_service.py（新增：品牌档案存取 + 编排）
        │
        ├── services/brand_profile_service.py（新增：M1）
        ├── services/sdk_bridge.py（复用，注入 AIAdapter）
        │
        ▼
SDK（核心改造）
  ├── processors/marketing_generator.py（新增：M2/M4 生成）
  ├── analyzers/conversion_checker.py（新增：M3 质检）
  ├── processors/generator.py（改造：M1 品牌上下文注入 + marketing 风格升级）
  └── data/marketing_templates.py（新增：标题公式/Hook 招式/叙事结构/心理模型 数据资产）
```

原则：**一切方法论知识收敛为 SDK 内的静态数据资产（`data/marketing_templates.py`）+ 确定性规则**；LLM 只做生成与判别，不做方法论决策。与现有"SDK 薄壳 + 注入适配"架构一致，不引入新依赖。

### 3.2 模块划分

| 模块 | 名称 | 交付物 | 优先级 |
|------|------|--------|--------|
| M1 | 品牌档案 | 表 + 服务 + API + 生成注入 | P0 |
| M2 | 营销生成引擎 | SDK 生成器 + 模板资产 + 路由 | P0 |
| M3 | 营销转化质检 | SDK 分析器 + 评分 API + GEO 集成 | P0 |
| M4 | 心理学说服层 | 模板标签 + 生成注入 | P1 |
| M5 | 推广分发模板 | 社媒/邮件模板库 + 生成模式 | P2 |

---

## 4. M1 品牌档案（Brand Profile）

### 4.1 动机

marketingskills 的 `product-marketing` 技能是所有其他技能的前置依赖：`.agents/product-marketing.md` 保存产品定位/ICP/痛点原话/竞品/异议/顾客语言，其余技能先读它再干活。映射到 autograph：**用户建的"站点档案"应成为所有生成/优化功能自动注入的上下文**，减少重复提问、提升生成一致性。

### 4.2 数据模型

```sql
-- 品牌档案（每用户/每组织一份当前版本 + 历史版本）
CREATE TABLE brand_profiles (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id       INTEGER NOT NULL,
    organization_id INTEGER,
    name          TEXT NOT NULL DEFAULT '',        -- 品牌/站点名
    status        TEXT NOT NULL DEFAULT 'active',  -- active/archived
    created_at    TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at    TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users(id)
);

-- 档案内容（版本化），对齐 product-marketing 12 节结构
CREATE TABLE brand_profile_versions (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    profile_id   INTEGER NOT NULL,
    version_no   INTEGER NOT NULL,                  -- 1,2,3... 递增
    change_note  TEXT NOT NULL DEFAULT '',           -- 变更日志（changelog）
    one_liner    TEXT NOT NULL DEFAULT '',           -- 一句话定位
    what_it_does TEXT NOT NULL DEFAULT '',           -- 产品简介
    category     TEXT NOT NULL DEFAULT '',           -- 产品品类
    business_model TEXT NOT NULL DEFAULT '',         -- 商业模式/定价
    target_audience TEXT NOT NULL DEFAULT '',        -- 目标客户（公司类型/决策者）
    personas     TEXT NOT NULL DEFAULT '[]',         -- JSON 数组：User/Champion/DM/...
    pain_points  TEXT NOT NULL DEFAULT '[]',         -- JSON：核心痛点/情感张力
    competitors  TEXT NOT NULL DEFAULT '[]',         -- JSON：直接/次级/间接竞品及短板
    differentiators TEXT NOT NULL DEFAULT '[]',      -- 差异化
    objections   TEXT NOT NULL DEFAULT '[]',         -- JSON：异议 + 回应
    customer_language TEXT NOT NULL DEFAULT '[]',    -- 顾客原话（verbatim）
    brand_voice  TEXT NOT NULL DEFAULT '{}',         -- JSON：语气/风格/人格
    proof_points TEXT NOT NULL DEFAULT '[]',         -- 证据点：指标/客户/证言
    goals        TEXT NOT NULL DEFAULT '{}',         -- 业务目标/转化动作
    created_at   TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (profile_id) REFERENCES brand_profiles(id)
);
```

设计要点（对齐 product-marketing）：
- **版本 + changelog**：任何实质修改递增 `version_no`，新版本插入 `change_note`（一行说明改了什么为什么）——这是"所有生成依赖的上下文"的纸面轨迹。
- **顾客原话单独成列**：`customer_language` 存 verbatim 原话，生成时优先引用（copywriting 原则：顾客语言 > 公司语言）。

### 4.3 生成注入

`ContentGenerator.build_prompt` 增加可选参数 `brand_context: str = ""`（改造点在 `generator.py` 的 `build_prompt` 与 `generate` 签名，向后兼容）：

```
【品牌上下文】
一句话定位：{one_liner}
目标受众：{target_audience}
核心差异化：{differentiators[0..2]}
顾客原话（可直接引用）："{customer_language[0..3]}"
异议与回应：{objections[0..2]}
```

注入规则：
- 路由层（`ai_generation.py` / 新 `marketing.py`）在调用 `generate` 前，由 `BrandProfileService` 组装该 user 的 active 档案为 `brand_context` 字符串。
- 无档案时不注入（零破坏）。
- 最大截断 1500 字（对齐现有 `source_content` 截断策略）。

### 4.4 API

```
GET    /api/brand-profiles                 # 列表（含当前版本号）
POST   /api/brand-profiles                 # 创建（首版 v1）
GET    /api/brand-profiles/{id}            # 详情（当前版本）
GET    /api/brand-profiles/{id}/versions   # 历史版本列表
POST   /api/brand-profiles/{id}/versions   # 发布新版本（body: 变更字段 + change_note）
POST   /api/brand-profiles/{id}/auto-draft # 从站点/Landing Page 自动草拟 v1（复用爬虫）
DELETE /api/brand-profiles/{id}            # 归档
```

`auto-draft` 对齐 product-marketing 的"Auto-draft from codebase"：抓取用户已登记站点（复用现有 crawler / `collectors`），由 LLM 按 12 节结构草拟，用户审阅修正后落版。

---

## 5. M2 营销生成引擎

### 5.1 生成管线（对齐 Hook System 的 Segment→Motivation→Format→Hook）

```
Segment（细分人群） → Motivation（动机，顾客原话） → Format（体裁/平台） → Hook/标题
```

- **Segment**：来自品牌档案 personas/pain_points，或用户输入描述的目标人群。
- **Motivation**：优先取档案 `customer_language` 原话；无档案时由 LLM 从题目推导但必须可核验（不编造引用）。
- **Format**：目标平台（复用 `PLATFORM_GUIDELINES`）+ 文章体裁。
- **产出**：Hook 三组件（标题 / 首句 / 摘要金句）——对齐"三组件无重复规则"：三者必须各司其职、互不重复。

### 5.2 新增 SDK：`processors/marketing_generator.py`

三个核心方法（均返回 `success/content/metadata` 契约，与现有 generate 一致）：

```python
class MarketingGenerator:
    async def generate_headlines(
        self, topic: str, audience: str, formula_ids: list[str] | None = None,
        brand_context: str = "", n_per_formula: int = 2,
    ) -> dict
    # 12 公式矩阵生成，输出：[{formula_id, formula, headline, rationale}]
    # rationale = 决策注解："为什么这个标题成立 + 对应原则"

    async def generate_hooks(
        self, topic: str, segment: str, motivation: str, format: str,
        n: int = 8,
    ) -> dict
    # 8 招式 × 矩阵，输出：[{move_id, move, visual/首句, spoken/标题, caption/摘要金句}]

    async def generate_marketing_article(
        self, topic: str, title_hint: str = "",
        narrative: str = "human-action",     # 三拍叙事结构
        psychology_tags: list[str] | None = None,   # M4
        brand_context: str = "", **kwargs,
    ) -> dict
    # 按三拍叙事输出：现状不适 → 更好愿景 → 行动路径；各段附"为什么这样写"注解
```

### 5.3 数据资产：`data/marketing_templates.py`

**8 种 Hook 招式（中文本地化，迁移自 hook-system）**：

| id | 招式 | 形状 | 注意 |
|----|------|------|------|
| curiosity | 好奇心缺口 | 扣住关键名词："没人告诉你真正导致 {问题} 的原因" | 文内必须兑现，否则标题党 |
| bold_claim | 大胆断言 | 具体可证伪："这一个习惯替换掉了我全部的 {场景} 流程" | 需在正文给出依据 |
| confession | 第一人称忏悔 | "我过去一直在用错误的方式 {做某事}" | 无生活化细节则假 |
| contrast | 前后对比 | 第一拍就呈现两个状态："换了 {A} 之后，{痛点} 再没出现过" | 转变必须真实 |
| relatability | 共鸣场景 POV | 镜像超具体情境："下午 3 点，你正在喝第 4 杯咖啡赶稿" | 具体性是全部机理 |
| question | 提问 | 照抄买家在搜索框/ChatGPT 里输入的原句 | 用顾客原话 |
| countdown | 倒计时/游戏化 | 承诺结尾回报的计时挑战 | 必须有回报 |
| proof_first | 证据优先 | 以结果截图/数据开场 | 证据本身会说话 |

**12 个标题公式（迁移自 copy-frameworks，中文示例本地化）**：

| id | 公式 | 中文示例 |
|----|------|---------|
| outcome_no_pain | {达成结果} 而不必 {痛苦} | "深入分析用户行为，而不必淹没在数字里" |
| outcome_by | 通过 {方式} 达成 {结果} | "通过查看访问者身份，获得更多线索" |
| turn_into | 把 {输入} 变成 {输出} | "把你的辛苦获客变成回头客" |
| outcome_timeframe | 在 {时限} 内达成 {结果} | "10 天拿回你的税单退税款" |
| never_again | 再也不用 {糟糕事} | "再也不用错过销售机会" |
| question_pain | {直击痛点的提问} | "还在为手动追款发愁？" |
| stop_start | 停止 {痛苦}，开始 {愉悦} | "停止追发票。开始按时收款。" |
| audience_feature | 为 {受众} 打造的 {品类} | "为 Shopify 电商打造的深度数据分析" |
| no_expertise | 无需 {技能} 也能 {达成结果} | "不用懂 SEO 也能排到首页" |
| differentiator | 唯一能 {差异化} 的 {品类} | "会自己更新的 CRM" |
| proof_number | {N} 个 {人群} 正用它 {达成结果} | "50000 营销人用它发出更好的邮件" |
| what_if | 如果你能 {渴望的结果} 会怎样？ | "如果你能把成交周期缩短 30% 会怎样？" |

**三拍叙事结构模板（Human Action Model）**：

```
第一拍 现状不适   —— 用顾客原话命名他们正在经历的痛点（"就是说你本人"）
第二拍 更好愿景   —— 描述不适消失后的具体状态（让读者看到目的地）
第三拍 行动路径   —— 明确"这一步"如何弥合差距（产品是桥，CTA 是过桥方式）
```

### 5.4 Prompt 模板（核心示例，直接可落地）

`generate_hooks` 的系统提示词（设计稿，最终由实现精调）：

```
你是转化文案专家。为指定的「细分人群 × 动机 × 体裁」生成文章开头（Hook）。
Hook 由三个组件构成，三者必须各司其职、不得互相重复：
  - 标题：制造打开动机
  - 首句：延续标题展开，承接到正文（on-ramp）
  - 摘要金句：可作为引用/卡片传播的一句话

生成规则：
1. 动机必须来自用户给的原文措辞，禁止用营销腔改写
2. 同一招式下生成 2 个变体，变体之间必须真实不同（换细分人群或换动机角度），
   禁止同一句话的措辞微调
3. 大胆断言/证据类招式不允许编造数据，无证据时标注 [需补充证据]
4. 好奇心缺口类必须在正文给出兑现点
输出 JSON：
[{"move": "...", "headline": "...", "opening_line": "...", "golden_sentence": "...", "rationale": "..."}]
```

### 5.5 矩阵输出与决策注解

- **矩阵生成**：`generate_headlines` 默认按"公式 × 变体"输出表格；`generate_hooks` 按"招式 × 细分人群"输出。用户可一键"针对第 3 条继续展开成文"（衔接 M2 文章生成）。
- **决策注解（rationale）**：每条输出附"为什么这么写 + 应用了哪条原则"。这是差异化卖点（同行只输出纯文本），UI 上默认折叠展示。

### 5.6 路由与复用

- 新 `backend/routers/marketing.py`：
  ```
  POST /api/marketing/headlines
  POST /api/marketing/hooks
  POST /api/marketing/articles
  POST /api/marketing/quality-check   # M3
  ```
- 既有 `/api/ai/generate` 不动；`marketing/articles` 与现有 `article` 生成并存（营销版本用新叙事模板 + brand_context 注入）。

---

## 6. M3 营销转化质检

### 6.1 动机与定位

现有 `geo_score` 只评"被 AI 引用"的可得性；营销文章还需要"人读到会行动的转化力"。新增**营销转化友好度评分（Conversion Readiness Score，0-100）**，独立于 GEO 分数展示，建议互通。

### 6.2 确定性规则引擎（零依赖正则，对齐 copywriting 质检清单）

新增 SDK `analyzers/conversion_checker.py`：

| 检查项 | 规则（中文特化） | 扣分 |
|--------|------------------|------|
| 空洞词 | `/\b(streamline|optimize|innovative|cutting-edge|world-class|game-changing|leverage|synergy)\b/i` + 中文 `提升效率|优化流程|赋能|助力|打造|一站式` 等 | 每处 1 |
| 过度限定词 | `/\b(非常|真的|几乎|很|非常地|somewhat|really|very|almost)\b/i` | 每处 0.5（封顶 5） |
| 感叹号滥用 | `!/\n/` 计数，正文每 500 字 >2 处 | 每超 1 处 1 |
| 被动语态 | 中文：`被|遭到|受到` 高密度；英文：`is|are|was|were + past participle` 启发式 | 每处 0.5（封顶 5） |
| 黑话/无实质 | 检测营销 buzzword 堆叠（上述空洞词连续 2+） | 5 |
| CTA 缺失 | 文末无 `立即|现在|免费试用|注册|获取` 等行动词 | 10 |
| 具体性 | 含具体数字/时间的句子占比（`\d+` 句数/总句数）< 15% | 8 |
| 客户原话缺失 | 品牌档案存在但正文不含档案 `customer_language` 任何片段 | 5 |

**三拍叙事完整性**（结构层面）：
- 开头 30% 出现"痛点表述"（匹配档案 `pain_points`、或"你有没有/你是不是/还在为"模式）
- 中部 40-70% 出现愿景/结果表述（"从此/再也不用/现在可以"模式）
- 结尾 30% 出现行动路径/CTA
- 缺失任一拍扣 12 分

### 6.3 LLM 判别项（可选，仅在配好模型时启用）

- **"Now you can" 测试**：对标题/利益点，用 `ChatCapable.chat` 请求判定"前缀 '现在你可以…' 后是否既吸引人又真实"。输出 pass/fail + 建议。
- 与规则引擎合并计分，返回结构与 `GEOCitabilityResult` 对齐：

```python
@dataclass
class ConversionCheckResult:
    score: float            # 0-100（规则 60% + LLM 40%，无 LLM 时规则归一）
    grade: str              # poor/fair/good/excellent（对齐 GEO 分段：50/75/85）
    breakdown: dict         # rules / narrative / llm 分项
    suggestions: list[dict] # {category, priority, impact, title, description, example}
    issues: list[str]
```

### 6.4 与 GEO 集成

- 新增接口 `POST /api/marketing/quality-check`（content + brand_profile_id 可选）。
- GEO 分析页（`GEOOptimize.vue`）增加"营销转化友好度"卡片（复用 `GEOScoreComparisonCard` 的优化前后对比样式）。
- **不加权进 GEO 总分**（保持 5 维语义与既有 368+ 测试不破坏），两套 suggestions 在报告页并列。
- 生成后自动质检（`marketing/articles` 返回的同时附 `conversion` 块），形成"生成 → 评分 → 一键修复"闭环。

### 6.5 优化建议收益排序（对齐 Princeton 数据）

M3 的 suggestion 按**预期收益**排序（来自 ai-seo 引用的 Princeton GEO 研究 + copywriting 清晰度数据，标注为假设性收益排序，非承诺值）：

| 建议类别 | 依据 |
|----------|------|
| 补充来源引用 | +40% 可见度（Princeton GEO） |
| 增加统计数据 | +37% |
| 增加专家引述 | +30% |
| 提升清晰度（含 Now you can 修复） | 清晰文案相关联 +81% 转化 |
| 增加权威语气 | +25% |
| 移除关键词堆砌 | -10%（堆砌是负向） |

`impact` 字段按此排序值填充（MEASURED/ASSUMED 标注在文档与 SDK docstring 中明示来源）。

---

## 7. M4 心理学说服层

### 7.1 定位

对齐 `marketing-psychology`：在生成时允许用户选择**说服力标签**，改变生成风格；仅改变措辞与论证侧重，不改变事实（禁止编造）。

### 7.2 数据资产（首批 8 个，中文本地化）

| tag | 心理模型 | 生成注入点 |
|-----|----------|-----------|
| social_proof | 社会认同/米姆欲望 | 突出证据点、客户数量、证言（仅用档案 proof_points 实据） |
| loss_aversion | 损失厌恶 | 强调"不做的代价"（仅用档案 pain_points 的合理推导，注明推断） |
| anchoring | 锚定 | 先给高参照再给本品价格（定价场景，需用户提供真实价格） |
| scarcity | 稀缺/紧迫（伦理约束） | 仅限真实限时信息（活动截止/名额）；禁止虚构倒计时 |
| specificity | 具体性 | 数字、时间、场景细节（无实据时要求用户补充，不编造） |
| story | 故事弧 | 以案例/用户旅程组织正文（脱敏真实案例） |
| authority | 权威背书 | 引用档案里的资质/来源，无则不用 |
| reciprocity | 互惠 | 前置免费价值（清单/模板/指南），再引 CTA |

### 7.3 实现

- `generate_marketing_article(..., psychology_tags=["loss_aversion","specificity"])` → 对应模板片段追加到 prompt 的【写作策略】节。
- 每个 tag 附**伦理护栏**：禁止虚构稀缺/数据/证言（写入 prompt 与规则引擎），M3 质检的"具体性/诚实"规则会拦截编造。

---

## 8. M5 推广分发内容模板

### 8.1 定位（P2）

对齐 social（post-templates）、emails（sequence-templates/email-types）、cold-email、offers。为多平台发布线补"营销向"模板。

### 8.2 数据资产

- **社媒帖子模板**：小红书种草 3 段式（痛点引入 → 分点干货 → 关键词标签）、微博短文案（观点 + 话题）、公众号推广（钩子开头 + 干货结构 + 文末 CTA）。
- **邮件序列模板**：欢迎序列（3 封：价值预告 → 干货 → CTA）、唤醒序列（2 封：价值回顾 → 优惠）。
- **offer 结构**（对齐 offers 技能的价值等式）：`结果 + 时限 + 保障`，如"30 天内发布 10 篇 GEO 优化文章，否则全额退款"——仅提供结构，实据由用户填。

### 8.3 实现

- SDK `data/marketing_templates.py` 增加 `SOCIAL_TEMPLATES` / `EMAIL_SEQUENCE_TEMPLATES` 数据资产。
- `content_type` 扩展：`social_post`、`email_sequence`（向后兼容：新值只出现在新增端点，不改旧断言）。
- 前端 Publishing 线按模板生成后直接进入现有发布流程。

---

## 9. 数据模型设计

汇总新增表（Alembic 迁移，SQLite/PostgreSQL 双兼容）：

| 表 | 用途 | 关键列 |
|----|------|--------|
| `brand_profiles` | 档案主表 | user_id, name, status |
| `brand_profile_versions` | 档案版本 + changelog | 12 节内容 JSON 列 + version_no + change_note |
| `marketing_generation_jobs` | 矩阵生成任务（批量） | user_id, kind(headlines/hooks/articles), params JSON, status |
| `generated_contents`（扩展） | 现有表加列 | `brand_profile_id INTEGER NULL`、`conversion_score REAL NULL`、`rationale TEXT NULL`（决策注解 JSON 序列化） |

扩展 `generated_contents` 采用 Alembic 迁移新增可空列（零破坏）。

---

## 10. API 设计

### 10.1 新增端点

```
# M1 品牌档案
GET    /api/brand-profiles
POST   /api/brand-profiles
GET    /api/brand-profiles/{id}
GET    /api/brand-profiles/{id}/versions
POST   /api/brand-profiles/{id}/versions
POST   /api/brand-profiles/{id}/auto-draft
DELETE /api/brand-profiles/{id}

# M2 营销生成
POST   /api/marketing/headlines    # body: {topic, audience?, formula_ids?, n_per_formula?}
POST   /api/marketing/hooks        # body: {topic, segment?, motivation?, format?, n?}
POST   /api/marketing/articles     # body: {topic, narrative?, psychology_tags?, brand_profile_id?, max_tokens?, temperature?}

# M3 质检
POST   /api/marketing/quality-check  # body: {content, title?, brand_profile_id?, use_llm?}
```

### 10.2 `POST /api/marketing/articles` 响应示例

```json
{
  "success": true,
  "data": {
    "id": 1024,
    "title": "数据分析不必淹没在数字里",
    "content": "<h2>...</h2>",
    "narrative": "human-action",
    "psychology_tags": ["specificity"],
    "rationale": [
      {"anchor": "标题", "why": "outcome_no_pain 公式 + Now you can 测试通过", "principle": "清晰 > 聪明"},
      {"anchor": "第一拍", "why": "用品牌档案 customer_language 原话命名痛点，制造'就是说你本人'识别", "principle": "Human Action Model"}
    ],
    "conversion": {
      "score": 82, "grade": "good",
      "breakdown": {"rules": 88, "narrative": 90, "llm": null},
      "suggestions": [{"category": "clarity", "priority": "high", "impact": 40.0, "title": "为关键数据补充来源引用", "description": "...", "example": {"from": "...", "to": "..."}}]
    },
    "cost": 0.03, "model": "zhipu-glm-4.6"
  }
}
```

---

## 11. 前端设计

### 11.1 CreationCenter 改造

- `AIGenerationTab.vue`：生成表单增加"生成模式"切换（现有模式 / **营销模式**）。营销模式下表单项变化：
  - 展示 12 公式选择（多选，默认全选）
  - 展示 8 Hook 招式选择
  - "心理学说服力"标签多选（M4，折叠面板）
  - "使用品牌档案"开关（存在档案时默认开）
- 新增结果区：矩阵表格（公式 × 变体，每条含折叠的 rationale 注解）+ "以此展开成文"按钮。
- `useConfigIntegration.js` 同步后端 `/config` 的营销配置（公式/招式列表来源 SDK）。

### 11.2 新面板：品牌档案

`frontend/src/views/Settings/` 或独立 `frontend/src/views/BrandProfile/`：
- 表单化 12 节编辑（pain_points / customer_language 支持逐条增删，突出"原话"输入框文案："填顾客真实说过的原话，不要润色"）。
- 版本时间线（对比 v1→v2 changelog）。
- "从站点自动草拟"按钮（调 auto-draft）。

### 11.3 GEO 页集成

`GEOOptimize.vue` 增加"营销转化友好度"卡片：复用 `GEOScoreComparisonCard` 样式，展示 rules/narrative 分项 + 建议列表。

---

## 12. 与现有技能系统衔接

`backend/services/skills/` 已具备技能注册/执行框架（content-generation 等 4 技能）。对齐 L4 借鉴（基座依赖图 + eval），建议：

- 新增技能 `marketing-content`，**前置依赖声明** `content-generation` + `brand-profile`（基座依赖模式）：技能执行时先取品牌档案再执行生成。
- 把 M2/M3 的确定性资产（公式/招式/质检规则）沉淀为该技能的"知识文件"，运行时由 `skill_workflow_executor` 加载——即"知识即代码"，与 marketingskills 的 SKILL.md 同构但内嵌产品。
- **eval 资产**：在 `backend/tests/` 或 SDK `tests/` 建立"营销生成断言 JSON"（类比 `evals/evals.json`）：每个用例含 `prompt + 期望输出描述 + 断言列表`（如"使用了 curiosity 招式"、"不包含编造数据"），配 pytest 参数化执行 LLM 判别断言——作为营销功能迭代的回归网。

---

## 13. 测试计划

| 层 | 用例 | 验证点 |
|----|------|--------|
| SDK 单元（确定性） | 公式/招式数据结构完整性 | 12 公式 × 8 招式资产存在且字段齐全（对齐现有 snapshot 测试风格） |
| SDK 单元（规则引擎） | 空洞词/感叹号/CTA 缺失样例 | 每规则正/反样例得分符合预期（TDD：先写失败用例） |
| SDK 单元（叙事三拍） | 缺第三拍的输入 | narrative 检查扣分 |
| SDK 集成 | MockAdapter 注入 marketing_generator | 返回结构含 rationale/conversion 块；无模型时回退（对齐 geo_generation MockModelAdapter 模式） |
| 后端集成 | brand_profile 生命周期 + 生成注入 | 建档案→注入生成→断言 prompt 含品牌上下文（sampling adapter 已有类似测试） |
| 后端集成 | marketing 三端点 happy path + 无模型 503 | 契约稳定 |
| 前端 | 营销模式表单 + 矩阵渲染（Playwright） | 生成主流程可用 |
| 回归 | GEO 368+ 既有测试、/api/ai/generate 契约 | 零破坏 |

**TDD 说明**：M3 规则引擎按 TDD 推进（RED：写失败样例 → GREEN：实现规则 → SURFACE：真实 API 调用验证 → REFACTOR）。LLM 判别项（Now you can）用断言 JSON 资产做回归，不断言绝对文本，只断言结构属性。

---

## 14. 实施路线图

> 工作量以单人全栈估，均含测试。

| 阶段 | 内容 | 交付物 | 估时 |
|------|------|--------|------|
| **P0-1** | M1 品牌档案：迁移 + 服务 + 3 API + 前端**生成注入**（build_prompt 改造） | 档案 CRUD + 生成注入生效 | 2-3 天 |
| **P0-2** | M2 生成引擎：`data/marketing_templates.py` + `marketing_generator.py` + 3 API + CreationCenter 营销模式 | 标题/Hook 矩阵生成 + 三拍文章 | 3-4 天 |
| **P0-3** | M3 质检：`conversion_checker.py` + quality-check API + GEO 页卡片 + 生成后自动质检 | 双分数闭环 | 2-3 天 |
| **P1-1** | M4 心理学层：8 tag 数据资产 + 注入 + 伦理护栏测试 | 说服力标签 | 1-2 天 |
| **P1-2** | 技能系统衔接：`marketing-content` 技能 + eval 断言资产 | 知识即代码 + 回归网 | 2 天 |
| **P2** | M5 推广模板：社媒/邮件模板 + content_type 扩展 + Publishing 接入 | 分发模板 | 2 天 |

**里程碑**：P0 三阶段完成后即形成"营销文章生成 → 转化质检 → 一键修复"主闭环，可对外演示。

---

## 15. 风险与回滚

| 风险 | 等级 | 缓解 |
|------|------|------|
| LLM 生成不合规（编造数据/虚假稀缺） | 高 | M3 诚实/具体性规则 + prompt 护栏 + 断言回归；P0 默认不开放稀缺标签 |
| build_prompt 改造破坏既有生成 | 中 | 仅加可选参数（默认空字符串），既有测试回归；注入按 1500 字截断 |
| 品牌档案脏数据（用户乱填） | 低 | 版本化可回滚；auto-draft 需用户确认才落版 |
| 双评分造成用户困惑 | 低 | 明确文案"GEO = 被 AI 引用" / "转化 = 人读了会行动" |
| generated_contents 加列迁移失败 | 低 | 可空列 ADD COLUMN，SQLite/PostgreSQL 均兼容；回滚=删列 |

**回滚策略**：所有新增 API 为新路由（`/api/marketing/*`、`/api/brand-profiles/*`），服务级回滚即移除路由注册；SDK 改造向后兼容（新方法 + 可选参数），可独立降级。

---

## 附：方法论来源与标注

本设计内所有量化数据与框架来源（沿用上一轮分析核实的出处）：

- Princeton GEO 研究（KDD 2024，Aggarwal et al.，Perplexity 实测）：引用 +40% / 统计 +37% / 引述 +30% / 权威语气 +25% / 清晰 +20% / 术语 +18% / 词汇 +15% / 流畅 +15-30% / 堆砌 -10% —— 经 marketingskills `ai-seo` 技能转引。
- 清晰度数据（+81% 转化 / -38% 周期 / -28% CAC / +175% 推荐）—— 经 `copywriting` 技能转引，来源为演示文案服务商研究，**标注为 ASSUMED 级别引用**（供建议排序使用，不作为产品承诺指标）。
- SavvyCal 案例（hero 改写后约 3× 转化）—— 经 `copy-frameworks` 转引，同为 ASSUMED。
- Hook System、12 标题公式、8 招式、三拍叙事（Human Action Model）、产品营销上下文（product-marketing）—— 均迁移自 marketingskills（MIT 协议，可自由借鉴，建议在 SDK docstring 标注来源仓库）。