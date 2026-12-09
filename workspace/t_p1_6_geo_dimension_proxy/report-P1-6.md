# P1-6 报告 · GEO 审计维度分数代理标注（依赖 P0-2）

## 状态
✅ **已完成并提交**。依赖已解除：上游 P0-2（后端 `a808df19`）与 P0-2-FE（前端 `6d39cc4e`）均已落地，本卡在其前端基线上叠加代理标注。
- 分支：`wt/t_p1_6_geo_dimension_proxy`
- 提交：`6b1ea9d4`（基线含上游 `c264fbb8`；上游前端适配 `6d39cc4e` 的 3 个文件已并入本提交）

> 说明：本卡的改动是在 P0-2-FE 已适配 `dimension_avgs` 四键的前端之上**只叠加标注**，未重做字段适配（那属 `t_fe75e08e`）。基线的前端文件（`geoAudit.ts` / `GEOSiteAudit.vue` 的契约部分 / `geoSiteAuditContract.spec.ts`）来自上游 `6d39cc4e`，本卡在其上新增常量文件、维度条标注、来源说明、修复清单代理徽标、新单测。

---

## 1. 做了什么（标注落点）

### 1.1 新增常量文件（文案单一来源，模板不散写）
`frontend/src/views/GEOSiteAudit/geoSiteAuditConstants.ts`

| 常量 | 内容 |
|---|---|
| `GEO_DIMENSION_LABELS` | 维度条展示名：eeat=实体密度 / answerability=引用友好度 / structure=结构化程度 / readability=可读性 |
| `GEO_DIMENSION_SOURCE_NOTES` | **维度条来源标注**：answerability=`引用分（citation_score）代理`；eeat=`实体分（entity_score）代理`；structure/readability 无（非代理） |
| `GEO_FIXLIST_DIMENSION_PROXY_NOTES` | **修复清单代理说明**：answerability=`可答性由引用分代理`；eeat=`E-E-A-T 由实体分代理` |
| `GEO_AUDIT_SOURCE_DISCLAIMER` | **来源说明一句话**（见 1.3） |

### 1.2 维度条旁的代理标注（标注不干扰读数）
`GEOSiteAudit.vue` 各维度得分卡：四条维度条标签改从 `GEO_DIMENSION_LABELS` 取；代理维度（answerability/eeat）在标签旁追加 `<span class="dimension-source-note">`，非代理维度（结构化/可读性）返回空字符串、不渲染。`el-progress` 的 `:percentage` 仍读 `dimension_avgs.*`，**数值不变**。

### 1.3 来源说明一句话
各维度得分卡顶部加 `.dimension-source-disclaimer`（`el-icon InfoFilled` + 一句说明），对齐 `EEATChecklist.vue:15` 的「≠」先例句式：

> 本页分数来自 GEO 站点审计分析器，≠ GEO 可引用性评分，两套分析器相互独立

### 1.4 修复清单维度标签可见 + 代理项有说明
修复清单条目：`item.dimension_label` 正常渲染（后端 `a808df19` 已输出）；对 `item.dimension` 为 answerability/eeat 的代理维度，追加「代理」徽标（`el-tag warning plain`）+ 说明文案 `fixlistDimensionProxyNote(item.dimension)`，经 `isProxyDimension()` 判定。

---

## 2. 标注文案全文（来自常量文件）

```
GEO_DIMENSION_SOURCE_NOTES:
  answerability → 引用分（citation_score）代理
  eeat          → 实体分（entity_score）代理

GEO_FIXLIST_DIMENSION_PROXY_NOTES:
  answerability → 可答性由引用分代理
  eeat          → E-E-A-T 由实体分代理

GEO_AUDIT_SOURCE_DISCLAIMER:
  本页分数来自 GEO 站点审计分析器，≠ GEO 可引用性评分，两套分析器相互独立
```

禁用表述检查：文案不含「官方收录」「官方排名」等（新单测有断言）。

---

## 3. 与上游 P0-2 字段的核对结论

| 本卡读取字段 | 上游来源 | 核对 |
|---|---|---|
| `summary.dimension_avgs.{eeat,answerability,structure,readability}` | P0-2 后端 `a808df19` 补齐四键；P0-2-FE `6d39cc4e` 前端 `AuditSummary` 类型对齐 | ✅ 四键齐备，前端 `geoAudit.ts` 已声明 |
| `item.dimension_label` / `item.dimension` | P0-2 后端 `build_fix_list` 输出 `dimension_label`（取自 `DIMENSION_LABELS`）；`dimension` 为原始键 | ✅ 修复清单标签可见，`item.dimension` 可用于判定代理维度 |
| `summary.avg_geo_score` | P0-2-FE 概览块 | ✅ 本卡不改动，仅依赖 |

**结论**：本卡两条代理标注的落点（answerability/eeat 条）**取值字段已由 P0-2/P0-2-FE 对齐**，标注挂在**有值的条**上，未触发「标注落在空的条上」的失败模式。

---

## 4. 【回执项】两套分析器是否同源 —— 评估结论

### 结论：**不同源（两套独立的分析器/评分引擎）**；本周不承诺合并

### 依据（只读取证，不改动任何评分逻辑）

| 维度 | 可引用性评分（GeoCitability） | GEO 站点审计分析器（GEOSiteAudit） |
|---|---|---|
| 前端页 | `frontend/src/views/GEO/GeoCitability.vue`（标题「GEO 可引用性评分」） | `frontend/src/views/GEOSiteAudit/GEOSiteAudit.vue` |
| 前端 API 模块 | `frontend/src/api/modules/seoGrowth.ts` 的 `geoScore`（`/api/v1/geo-score/*`） | `frontend/src/api/modules/geoAudit.ts` |
| 后端路由 | `POST /geo-score/analyze`、`/geo-score/analyze/text` → `backend/routers/geo_score.py` | `POST /geo-audit/website` → `backend/routers/geo_audit.py` + `website_geo_audit_service.py` |
| 评分引擎 | `geo_score.py`（Citability Score） | `WebsiteGEOAuditService.audit_website`（多页面爬取审计） |
| 维度键 | 自成一套（`dim.score` 数组） | `dimension_avgs{structure, answerability, eeat, readability}` |

**关键判据**：
1. **不同后端文件、不同路由**：`geo_score.py`（`/geo-score/*`）与 `geo_audit.py`（`/geo-audit/*`）是两个独立 router；`geo_audit.py` **并未 import 或调用 `geo_score` 的评分函数** ⇒ 两套引擎无调用关系。
2. **代理映射只服务站点审计**：`geo_audit_fix_list.py::compute_dimension_avgs`（300–305 行）的 `(answerability, citation_score)`、`(eeat, entity_score)` 取自 `website_geo_audit_service` 产出的页面级分数，与 `geo_score.py` 的 Citability 引擎无共享。
3. **产品口径先例佐证**：`EEATChecklist.vue:15`「规则检测结果，≠ Google 评分，≠ 可引用性评分中的 Authority 维度」——项目内已把「可引用性评分」当作独立一套表述。

**保留项**：两者都涉及「citation/引用」语义，存在**概念层面部分重叠**（站点审计的 `answerability` 用 `citation_score` 代理，而可引用性评分也评「被引用可能性」）。但这是**语义巧合，非同一实现**。本卡页面说明采用「≠ 可引用性评分，不是同一套」措辞准确。

**红线遵守**：未合并两套分析器（未改 `GeoCitability` 评分逻辑、未改 `WebsiteGEOAuditService`）；未新造第三个综合分。

---

## 5. 测试证据

### 5.1 新增单测 `frontend/src/test/geoSiteAuditProxyAnnotation.spec.ts`（5 用例）
1. 常量文件非空：两条代理关系 + 来源说明均有文案（禁用表述断言）
2. 来源说明一句话可见（与常量逐字一致）
3. 代理标注可见：eeat 条=实体分(entity_score)代理、answerability 条=引用分(citation_score)代理、非代理维度无标注
4. 标注不干扰读数：四条维度条百分比仍由 `dimension_avgs` 驱动（49.7/58.2/65/81.3）
5. 修复清单代理维度（answerability）有「代理」徽标 + 说明文案

### 5.2 变异测试（变异后打红）
变异方式：清空常量文件中 4 处代理说明文案 + 来源说明文案。

| 结果 | 用例 |
|---|---|
| 变异前 | **5 passed** |
| 变异后 | **3 failed**（常量非空 / 来源说明可见 / 代理标注可见 精确变红）、2 passed |
| 恢复后 | **5 passed** |

⇒ 去掉代理标注/来源说明文字，新单测**精确变红**。

### 5.3 全量回归 + 静态检查
- 前端全量：**660 passed / 3 skipped / 62 files**（基线 655，本卡 +5）
- `npm run typecheck`（`vue-tsc --noEmit`）：**exit 0**
- 改动文件 eslint：**0 errors**（880 warnings 为既有 prettier 引号风格，非本卡引入）
- 提交门禁（credential guard）：**29 项通过 / 0 不通过**

环境：Node `v22.23.1`（`/Users/yuanqingsong/.local/bin`）；worktree `frontend/node_modules` 首次 `npm ci` 安装。

---

## 6. 产出路径
- 报告：`workspace/t_p1_6_geo_dimension_proxy/report-P1-6.md`（本文件）
- 阻塞说明（历史，依赖解除后已不阻塞）：`workspace/t_p1_6_geo_dimension_proxy/阻塞说明.md`
- 常量文件：`frontend/src/views/GEOSiteAudit/geoSiteAuditConstants.ts`
- 新单测：`frontend/src/test/geoSiteAuditProxyAnnotation.spec.ts`
- 组件：`frontend/src/views/GEOSiteAudit/GEOSiteAudit.vue`（标注叠加）
