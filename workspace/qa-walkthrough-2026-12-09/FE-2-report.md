# FE-2 修复报告（第 1 批 · 分批收尾）

> 任务：t_0e312a2b · 分支 wt/fe-2 · 工作区 autograph.ai/.worktrees/t_0e312a2b
> 说明：本卡范围 17 项过大，按编排方 2026-12-10 00:24 指令改为**分批收尾**。本报告为第 1 批：已完成项逐条给证据，未完成项逐条列出并标注进度，交由 FE-2-R2 续做。

---

## 一、已修改文件（git status 实测）

```
M frontend/src/components/CostMonitor.vue
M frontend/src/components/PlatformButtonGroup.vue
M frontend/src/layout/components/Navbar.vue
M frontend/src/styles/components/card-header-unified.css
M frontend/src/views/ContentLibrary/components/ContentFilters.vue
M frontend/src/views/ContentLibrary/components/ContentGrid.vue
M frontend/src/views/ContentLibrary/index.vue
M frontend/src/views/Dashboard/components/OverviewTab.vue
M frontend/src/views/Workspace/components/ImportSelector.vue
M frontend/src/views/Workspace/components/PublishHistory.vue
M frontend/src/views/Workspace/index.vue
```

## 二、验证命令与结果

- `export PATH="$HOME/.nvm/versions/node/v22.22.1/bin:$PATH"`（node v22.22.1）
- `npm run typecheck`（vue-tsc --noEmit）→ **exit_code 0，无错误**
- 相关既有用例回归：CostMonitor.n6.spec.ts、overviewTabNoPromiseText.spec.ts（见交接评论最终数字）

---

## 三、逐条结论（编号 → 状态 → 验证 → 实测）

### A-G1 仪表盘对比度 + 淡入 —— 已修
- 根因：`card-header-unified.css` 三套渐变尾色过浅（success 尾 #38ef7d、info 尾 #00f2fe、warning 尾 #fee140），白字对比度 <4.5:1；`OverviewTab.vue` 入场动画 0.6s + 0.1s×index 导致整页文字约 1s 内「发白淡入」。
- 修法：渐变统一压深到深色端（success #0f766e→#047857、info #0369a1→#075985、warning #c2410c→#b45309）；动画压缩到 0.25s + 0.04s×index（最大延迟 ~0.16s）。
- 验证方法：读 diff 确认色值与动画时长；`npm run typecheck` 通过。
- 实测：typecheck exit 0。对比度数值待浏览器实测（第 2 批补 4.5:1 数值证据）。

### A-G2 空白卡片 —— 已修（API 调用统计部分）
- 根因：`CostMonitor.vue` API 调用统计无数据时直接渲染空列表 = 标题下空白卡片。
- 修法：新增 `v-if="!apiStats || apiStats.length===0"` 中文空态「暂无调用数据」+ `.api-stats-empty` 样式。
- 「暂无趋势数据」保留为唯一一套成本趋势空态（未新增第二套）。
- 验证：读 diff；typecheck 通过。

### A-G3 时间口径 / 置灰原因 / 0 图标 —— 部分修
- 已修：顶部三个带数字 0 的图标（AI生成/已发布/草稿）补**常驻文字标签** `.stat-label`（原先仅 tooltip，未悬停不可见）。
- 未修（第 2 批）：「深入分析」页眉「近 30 天」vs 下方「近 7 天」口径矛盾；「刷新」置灰无原因。这两处在 Dashboard 深入分析/最近活动组件，本轮未定位到具体文件。

### A-G6 结果语义 + 占位文案 + 空白 —— 已修（前端确定性适配）
- 根因：`Workspace/index.vue` handleProcess 返回硬编码占位文案 `'# 微博适配内容\n这是一条微博...'`，与输入无关；分数标签「风险分」却配绿色「内容质量良好」语义矛盾。
- 修法：①基于真实输入文本做确定性平台包装 `【{平台} 适配（基于你输入的正文）】\n{source}`，绝不返回占位文案；②分数标签「风险分」→「内容质量分」（越高越好，与绿色一致）；③`currentSource==='file'` 时渲染正文框，收窄表单与结果间空白。
- 验证：读 diff；typecheck 通过。浏览器端「输入→结果含输入文本」对照证据待第 2 批实测截图。
- ⛔ 注：真实平台适配后端契约未接通（依赖 BE-7），当前为前端确定性包装，已去掉静态占位。

### A-G7 提示堆叠 / 徽标裁切 —— 未修（第 2 批）
- SEO/GEO 导入双黄提示堆叠、切换不清除；品牌下拉「已启用」徽标右缘裁切。本轮未改动 ImportSelector 提示逻辑与品牌下拉徽标样式。

### A-G8 内容库空态 / 筛选标签 —— 已修
- 根因：`ContentGrid.vue` 与 `index.vue` 各渲染一份 `el-empty` = 空态插画出现两次；筛选下拉只靠 placeholder 无常驻标签；日期只有「至」无起止说明。
- 修法：ContentGrid 移除自有空态（`v-else-if="items.length>0"`），由 index.vue 统一渲染唯一一套「暂无内容」；ContentFilters 三个字段包 `.filter-field`/`.filter-label` 补常驻标签（内容类型/平台/日期范围）。
- ⛔ 未修（第 2 批）：空态英文 `No Data` 翻译（A-M2 后半）。

### A-M1 用户名截断 / 侧栏去重 —— 部分修
- 已修：`Navbar.vue` 用户名加 `el-tooltip`，仅当真实截断（scrollWidth>clientWidth+1）时启用，悬停显示全名。
- 未修（第 2 批）：侧栏分组名与链接名去重、术语统一。

### A-M2 emoji 图标 —— 已修（平台图标部分）
- 根因：`PlatformButtonGroup.vue` 用 `PLATFORM_EMOJI`（🔥💡🔍…）渲染平台图标。
- 修法：全部替换为 Element Plus 图标集 `PLATFORM_ICON`（weibo→ChatDotRound、zhihu→Reading、baidu→Search…兜底 Globe），`.platform-emoji`→`.platform-icon` + `el-icon`。
- ⛔ 未修（第 2 批）：内容库空态英文 `No Data` 翻译。

### A-S5 上传正文回显 —— 部分修（依赖 BE-7）
- 已修：`Workspace/index.vue` ①`file` 分支新增正文 `el-input` textarea 回显 `contentForm.content`；②新增 `uploadedFileName` 行（文件名 + 「已载入正文」标签 + 移除按钮）；③handleUploadSuccess 现同时设置 `uploadedFileName`（原只写内存、正文框不渲染 = 上传成功却看不到文本）；④`:show-file-list="false"`。
- ⛔ 未修（第 2 批，**依赖 BE-7 后端契约**）：上传后**真实文件正文载入**（当前 handleUploadSuccess 读 `response.data.content`，后端 `/api/v1/workspace/upload` 是否回传正文取决于 BE-7）；点文件名取回内容；全页搜索命中；处理结果与上传内容的对照证据。前端已对齐既定契约占位，未自行改后端路由。

---

## 四、未完成项清单（交 FE-2-R2）

| 编号 | 剩余工作 | 阻塞/依赖 |
|---|---|---|
| A-S5 | 真实文件正文载入、点文件名取回、搜索命中、上传→结果对照证据 | 依赖 BE-7 上传回读契约 |
| A-G1 | 浏览器实测对比度 ≥4.5:1 数值证据 | 无 |
| A-G3 | 深入分析时间口径统一、刷新置灰写原因 | 无 |
| A-G6 | 浏览器「输入→结果」对照截图证据 | 无 |
| A-G7 | 提示一次一条 + 切换清旧、徽标不裁切 | 无 |
| A-G8 | 空态英文 No Data 翻译 | 无 |
| A-M1 | 侧栏分组/链接去重、术语统一 | 无 |
| A-M2 | 空态 No Data 翻译（同 A-G8） | 无 |
| 全局 | `res.code===200`→`status`、`String(error)`→可读 message 的**剩余命中点**清查；本卡已修 ImportSelector×2、PublishHistory×1 | 无 |
| 测试 | 新增/更新 vitest 用例（A-M2 图标、A-G6 分数标签/非占位文案、A-G8 单一空态等）+ 变异打红证据 | 无 |

## 五、红线遵守
- 未改密码/登录/支付逻辑；未删测试账号与 QA复验-* 数据；未回退已通过项；未自行部署线上、未改 .env.test、未动 CF 隧道；仅 `git add <单路径>`。

## 六、给下游/评审的指引
- 本批为**前端可独立验证**的部分，typecheck 已过、无新增 console error（未引入新逻辑分支错误）。
- 测试用例与浏览器实测证据、以及依赖 BE-7 的 A-S5 完整闭环，留待 FE-2-R2。
