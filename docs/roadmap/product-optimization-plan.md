# Autograph.ai 产品优化设计方案（SEO & AEO Desk → 工程执行包）

> **文档类型**：产品/工程设计（非应用代码、非成稿内容）  
> **仓库**：`/Volumes/software/new-code/autograph.ai`  
> **基线分支**：`develop`（已 merge `fix/p0-gap-001-006` @ `be405a7b`，含 AG-GAP-001～012）  
> **本地端口**：前端 `8455` / 后端 `8488`（`start.sh`、`frontend/vite.config.mjs`）  
> **日期**：2026-09-26（Asia/Shanghai）  
> **用途**：完整优化方案，可直接粘贴给其他开发工具执行

---

## 1. 目标与原则

### 1.1 用户该怎么做

1. **先产品闭环，再内容获客**  
   独立博主与内容团队进来后，应在 15 分钟内跑通一条「可理解的分数 / 可执行的修复 / 可落到 brief」的路径。
2. **本方案交给开发工具执行**  
   下文工单 `AG-OPT-001…010` 含问题、证据路径、UI/API/数据建议、验收、优先级、Out of scope、依赖。

### 1.2 设计原则

| 原则 | 含义 |
|------|------|
| 可读可改 | Score / 审计结果必须解释「为什么」并给出可改行动 |
| 先修哪类 | 审计与建议按「类别 × 影响面 × 严重度」排序 |
| 诚实引用 | 引用监测对齐 Jina 启发式；禁止伪装官方 AI 引用 API |
| 配额真闸 | 计费敏感路由挂 `QuotaEngine`，超额统一错误码 |

---

## 2. 北极星体验（3 条闭环）

1. **Score 闭环**：「粘贴 URL/正文 → 看到五维 Citability 分与人话解释 → 勾选高影响行动 → 跳转改文/补 Schema → 复测分数上升」。  
2. **审计闭环**：「提交站点 → 报告按『先修哪类』出行动卡 → 点卡进入对应修复工具 → 复审同一 report」。  
3. **选题闭环**：「种子词 → 问题地图 → 一键开 geo brief / FAQ 草稿 → 生成后过 SEO/GEO 检查清单」。

---

## 3. 分期路线图

### Week A — Score 可读可改 + 试用首胜

| 交付 | 工单 |
|------|------|
| Citability Score 独立结果页：解释层 + 改分行动清单 | AG-OPT-001 |
| 登录后 15 分钟内完成一次 Score 或 Audit | AG-OPT-009 |

### Week B — 审计「先修哪类」+ Schema/Score 联动

| 交付 | 工单 |
|------|------|
| 审计报告优先级重排 + 类别行动卡 | AG-OPT-002 |
| Schema/FAQ 与 Score/审计深链 | AG-OPT-005 |

### Week C — 关键词问题地图 + E-E-A-T 清单 + 生成后清单

| 交付 | 工单 |
|------|------|
| 关键词 → GEO 问题地图 → brief 入口 | AG-OPT-003 |
| E-E-A-T 自评清单产品化 | AG-OPT-004 |
| 生成后 SEO/GEO 检查清单组件 | AG-OPT-006 |

### Week D — 诚实引用 + 配额闸 + 统一回归

| 交付 | 工单 |
|------|------|
| 引用监测 API 诚实字段 | AG-OPT-007 |
| QuotaEngine 挂全计费敏感路由 | AG-OPT-008 |
| 用户统一冒烟与回归清单 | AG-OPT-010 |

---

## 4. 工单详情

### AG-OPT-001 Score 解释层 + 改分行动清单

**优先级**：P0

**问题**：Citability 五维引擎与建议已存在，但产品主路径未消费 `/geo-score`；用户在 `GEOAnalyze` 看到的是另一套分项。

**证据路径**  
- 引擎：`autograph-content-sdk/autograph_content_sdk/analyzers/geo_citability.py`
- API：`backend/routers/geo_score.py`
- 前端：`frontend/src/api/modules/seoGrowth.ts` → `geoScore`

**建议设计**  
- 新增入口：侧栏「GEO 可引用性评分」→ `/geo/citability`
- 结果区三块：① 总分+grade+五维条；② **解释层**；③ **改分行动清单**（按 priority+impact 排序，可勾选）
- 行动 CTA：`补 Answer Block` → 跳转 Answer Block optimize；`补 Schema` → 打开 Schema 生成

**验收标准**  
- [ ] 侧栏可进入 Citability 页；粘贴 URL 或正文可出五维分
- [ ] 每一维有「为何扣分/得分」事实字段展示
- [ ] 行动清单按 high→low，且至少 1 条可跳转修复工具

---

### AG-OPT-002 审计报告「先修哪类」优先级与行动卡

**优先级**：P0

**问题**：`top_issues` 排序错误（按字母序）；缺少按类别聚合的行动卡闭环。

**证据路径**：`backend/services/website_audit_service.py`：`sorted(all_issues, key=lambda x: x.get('severity', ''))` → 字母序

**建议设计**  
- 定义严重度序：`critical=0, warning=1, suggestion=2`
- 新增 `fix_categories[]`：`{ category, label, issue_count, affected_pages, severity_max, recommended_next, deep_link }`
- 报告首屏：**先修哪类** 行动卡（3～5 张）

**验收标准**  
- [ ] critical 永远排在 warning/suggestion 前
- [ ] 首屏可见类别行动卡，点击进入对应工具

---

### AG-OPT-003 关键词 → GEO 问题地图 → brief 草稿入口

**优先级**：P0

**问题**：关键词扩展已能产出 `questions`，GEO 侧已有 QuestionSet/生成作业，但产品未连成「问题地图 → brief」。

**证据路径**  
- `backend/services/keyword_research_service.py`：`category_keywords["question"]`
- UI 断点：`frontend/src/views/KeywordResearch/KeywordResearch.vue` 未注册路由

**建议设计**  
- 在 `Keywords.vue` 增加 Tab「GEO 问题地图」
- 多选问题 → CTA「生成 GEO Brief 草稿」

**验收标准**  
- [ ] 从 `/seo/keywords` 不离开产品即可看到问题地图
- [ ] 至少选 1 个问题能生成 brief 草稿

---

### AG-OPT-004 E-E-A-T 自评清单产品化

**优先级**：P1

**问题**：真实分析器在 SDK，Dashboard EEAT 接口仍吐样例分。

**证据路径**：`backend/routers/geo_dashboard.py` `GET /eeat-analysis`（写死 72.5/78.3/…）

**建议设计**  
- 新页或 Optimize/Score 侧栏模块「E-E-A-T 清单」：四维 checklist
- 「用正文自动检测」按钮 → 调真实 analyzer

**验收标准**  
- [ ] 空库/无 content_id 时不再出现样例 72.5 分
- [ ] 粘贴正文可得到真实四维与可勾选修复项

---

### AG-OPT-005 Schema/FAQ 与 Score/审计联动

**优先级**：P1

**问题**：Score 已能指出 `missing_schemas`；Optimize 能展示 schema suggestions；缺「从缺口一键生成 JSON-LD」闭环。

**建议设计**  
- Score 行动「添加 FAQPage」→ 打开 Schema 抽屉
- `POST /geo/schema/generate`：输入 type/title/faqs → 输出 jsonld

**验收标准**  
- [ ] 从 Score 缺失 Schema 建议可打开生成器且预填类型
- [ ] 生成物为合法 JSON-LD

---

### AG-OPT-006 生成后 SEO 检查清单

**优先级**：P1

**问题**：AI 生成后缺少统一「发布前还要做啥」清单。

**建议设计**  
- 组件 `PostGenerateChecklist.vue`：嵌入创作中心结果区
- 固定项：标题/H1、首段 Answer Block、内链、图片 alt、FAQ、JSON-LD 等

**验收标准**  
- [ ] 任意一次 AI 正文生成成功后展示清单
- [ ] 至少 5 项可点击深链

---

### AG-OPT-007 引用监测对外诚实 + 空态/限制说明

**优先级**：P0

**问题**：API/结果卡片仍易被理解成「官方平台引用监控」。

**建议设计**  
- 所有 check/track 响应强制带：`source_type`、`verification_status`、`methodology`
- UI 结果卡片徽章：「网页检索观察」

**验收标准**  
- [ ] 网络响应可见 methodology/source_type
- [ ] 文案与 README/定价无「实时官方引用监控」承诺

---

### AG-OPT-008 配额挂全计费敏感路由

**优先级**：P0

**问题**：`QuotaEngine` 未在计费敏感路由统一 `consume_or_raise`。

**建议设计**  
- 统一依赖 `require_quota(feature: str)`
- feature 枚举：`geo_score`、`website_audit`、`keyword_expand`、`ai_generation`、`citation_check`

**验收标准**  
- [ ] 上列敏感路由至少各有一处挂闸
- [ ] free 档连续调用可触发超额码

---

### AG-OPT-009 试用路径

**优先级**：P0

**问题**：功能分散，新用户不知先点哪。

**建议设计**  
- 登录后 Dashboard 引导：二选一卡片「测一篇可引用性」|「审计我的网站」
- 预填示例：允许粘贴任意 URL

**验收标准**  
- [ ] 新账号从登录到看到 Score 或 Audit 结果 ≤ 引导 3 步

---

### AG-OPT-010 冒烟与回归清单

**优先级**：P1

**问题**：OPT 交付需可勾选回归。

**清单（S1-S18）**：健康检查 → Score → GEOAnalyze → 网站审计 → 技术SEO → GEO site audit → 关键词问题地图 → E-E-A-T → Schema → 生成后清单 → 引用监测 → GEOChat → 发布平台 → Billing → Admin → 配额 → 协作 → Realtime

---

## 5. 明确不做

| 不做项 | 说明 |
|--------|------|
| 上线部署谈判 | 不实际推 Railway/Vercel 商务 |
| 真知乎开放平台 | 不对接知乎发布开放平台 |
| 伪造引用监测 | 不随机/不模拟平台引用成功 |
| 品牌域名商务 | 不谈判品牌域名/企业采购合同 |
| 协作持久化大项目 | 本包保持入口隐藏 |
| 真 SSE 推送 | 保持 snapshot polling 诚实 |

---

## 附录 A — 双 Score 对照

| 名称 | 入口 | 用户一句话 |
|------|------|------------|
| GEO Citability Score | `/geo/citability` + `/api/v1/geo-score` | 「这篇被 AI 摘句引用的结构潜力」 |
| GEO 内容分析 | `/geo/analyze` | 「这篇在各 AI 平台的适配与实体表现」 |

---

*文档创建时间：2026-09-26*
