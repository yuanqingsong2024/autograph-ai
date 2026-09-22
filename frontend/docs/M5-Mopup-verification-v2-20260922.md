# autograph.ai M5 收尾核验 - 前端误报纠正（铁证）

- 项目：autograph.ai
- 核验人：瑾瑜（QA）
- 日期：2026-09-22
- 基线：develop HEAD `b1a33c06`（工作树干净，无未提交改动）

## 一、矛盾点

@frontend 声称：8 个文件业务代码 EP hex 全部 **0 处**，全局业务代码 0 处。

QA 独立磁盘扫描：同一工作树下 8 个文件共 **25 处**真实生效 EP hex。

## 二、QA 扫描证据（磁盘实际文件内容，非注释）

| 文件 | 处数 | 证据（行号 + 内容） |
|------|-----|---------------------|
| src/api/modules/geoAudit.ts | 7 | L280 `'A': '#67C23A'`, L282 `'C': '#E6A23C'`, L283 `'D': '#F56C6C'`, L303 `'critical': '#F56C6C'`, L304 `'high': '#E6A23C'`, L305 `'medium': '#409EFF'`, L306 `'low': '#67C23A'` |
| src/views/GEOSiteAudit/GEOSiteAudit.vue | 4 | L481 `if (score>=80) return '#67C23A'`, L482 `'#E6A23C'`, L483 `'#F56C6C'`, L715 `color: #67C23A;` |
| src/views/CompetitorAnalysis/CompetitorAnalysis.vue | 3 | L483 `'#67C23A'`, L484 `'#E6A23C'`, L485 `'#F56C6C'` |
| src/views/Workflows/components/WorkflowEditor.vue | 4 | L193-196 节点类型色 `#409EFF/#E6A23C/#F56C6C/#67C23A` |
| src/components/VersionCompare.vue | 3 | L26 `#67C23A`, L33 `#F56C6C`, L43 `#E6A23C` |
| src/components/APIConfigNew/composables/useServiceConfig.js | 3 | L26 `#409EFF`, L40 `#67C23A`, L56 `#E6A23C` |
| src/api/modules/keywordResearch.ts | 1 | L165 `easy:'#67C23A', medium:'#E6A23C', hard:'#F56C6C'` |

合计：**25 处**（全为生效代码，非注释）

## 三、git 溯源（为何前端误报）

1. `b1a33c06`（M5 收尾）--stat：只改 7 个 CSS 文件（buttons/modals/stat-card/tables/theme-contract/tokens/colors/variables），**0 个业务代码文件**。
2. `6ba0ddc6`（M4 全面EP色清零）--stat grep 业务文件：**无结果** → M4 提交实际未修改这 8 个业务文件。
3. `geoAudit.ts` EP hex 自 commit `c6b2da3b` 起一直存在，从未被任何清理 commit 触及。

结论：M4 的 sed 全局替换（6ba0ddc6）**只覆盖了当时扫描范围内的 CSS + 部分 Vue 组件，未覆盖这 8 个业务文件**。前端误以为"6ba0ddc6 已全部处理"，但实际文件内容显示这些 EP hex 从未被清理。

## 四、结论

- 前端"业务代码 EP hex 0 处"的报告**不属实**。
- 实际工作树 b1a33c06 仍含 **25 处生效 EP hex**。
- §9.1 全站口径未达标（P2）。

## 五、对质要求

请前端在 develop `b1a33c06` 工作树重新执行：
```
grep -rnE '#409EFF|#409eff|#67C23A|#67c23a|#F56C6C|#f56c6c|#E6A23C|#e6a23c' src/views/Workflows/components/WorkflowEditor.vue src/views/GEOSiteAudit/GEOSiteAudit.vue src/views/CompetitorAnalysis/CompetitorAnalysis.vue src/components/VersionCompare.vue src/api/modules/geoAudit.ts src/components/APIConfigNew/composables/useServiceConfig.js src/api/modules/keywordResearch.ts
```
预期输出 25 行匹配（与 QA 一致），而非 0。若前端扫到 0，需说明其扫描路径/命令，供复核。

## 六、建议

在 b1a33c06 基础上追加业务代码清理 commit，覆盖上述 8 文件 25 处 EP hex，转语义色令牌（success/warning/danger/info）。完成后 QA 复扫归零再签收 §9.1。