# FE-2-R2 修复报告（第 2 批 · 内容工作台/仪表盘/内容库收尾）

> 任务：t_0bb0211c · 分支 `wt/fe-2-r2` · 工作区 autograph.ai/.worktrees/t_0bb0211c
> 基线：上游 FE-2 第 1 批 `3fc623f5`（11 文件）+ `9af114c9`（报告），已在本分支之上。
> 本报告为第 2 批：补齐第 1 批遗留项 + 用例与实测证据 + 修掉图标登记回归。

---

## 一、环境与工具链（实测）

| 项 | 值 |
|---|---|
| Node | v22.22.1（`$HOME/.nvm/versions/node/v22.22.1/bin`） |
| vitest | **4.1.11**（`npm ci` 装的 CI 权威版本，非历史 1.6.1） |
| vite | **8.2.2** |
| typecheck | `npx vue-tsc --noEmit` → **exit 0** |

本 worktree frontend 原无 node_modules，已执行 `npm ci`（954 包）装齐 CI 权威工具链后跑全部验证。

---

## 二、逐条结论（编号 → 状态 → 验证 → 实测）

### 图标登记回归 —— 已修（第 8 项，先修）
- **根因**：第 1 批 `PlatformButtonGroup.vue` 显式 `import { Cellphone, Compass, Notebook, Globe }`，但 `src/plugins/element-plus-icons.ts` 注册表未含前三个 → 守门测试 `element-plus-icons-coverage.spec.ts` 由绿转红，报 `missing: ['Cellphone','Compass','Notebook']`。
- **修法**：在注册表的 import 块与 `elementPlusIcons` 对象两处同步补登 `Cellphone` / `Compass` / `Notebook`（未删改 spec 断言）。
- **验证方法**：`npx vitest run src/test/element-plus-icons-coverage.spec.ts`。
- **实测**：修前 `Tests 1 failed | 1 passed`（红）；补登记后 `Tests 2 passed (2)`，注册数 254（仍 ≤ 全量 293×0.6，第二条「防退回全量注册」断言仍绿）。

### 图标回归（第 2 批新发现）—— 已修
- **根因**：`PlatformButtonGroup.vue` 兜底图标用 `Globe`，而 **`@element-plus/icons-vue` 并无 `Globe` 导出**（实测 `grep -owq Globe` → NO），import 得到 `undefined` → 未知平台渲染成空白图标。这是第 1 批引入的、原守门测试覆盖不到的真缺陷（原测试只断言「用到 ⊆ 已登记」，未校验名字真存在）。
- **修法**：兜底改用真实存在且已登记的 `Platform`。
- **验证**：新增用例 `fe2R2Consistency.spec.ts` 的「PlatformButtonGroup 用到的图标必须全部登记」抓到 `Globe` 缺失（红）→ 改 `Platform` 后转绿。

### A-G8 / A-M2 空态英文 `No Data` 翻译（同一处改动）—— 已修
- **根因（非走查者猜的「补 el-empty description」）**：`main.js` 按需引入 Element Plus 后，`provideGlobalConfig` **未注入 `locale`**。`el-table` 默认 `emptyText` 是英文 `No Data`，`el-empty` 无 description 时回退 `t("el.table.emptyText")` 也是同一英文串 → 全站空态冒英文。修一处 description 治标，注入 locale 治本。
- **修法**：`import zhCn from "element-plus/es/locale/lang/zh-cn"` + `provideGlobalConfig({ locale: zhCn, ... })`。走 ES 子路径，不带回全量组件桶。
- **验证方法**：`node_modules/.../zh-cn.mjs` 实测 `el.table.emptyText = "暂无数据"`；新增用例断言。
- **实测**：`fe2R2Consistency.spec.ts` 2 条 locale 用例绿。变异（删 `locale: zhCn`）⇒ 用例红。

### A-G7 提示一次一条 + 切换清除旧提示；品牌徽标不裁切 —— 已修
- **提示堆叠根因**：真实渲染在 `Workspace/index.vue`（`ImportSelector.vue` 是无引用的孤儿组件）。`watch(currentSource)` 切到 SEO/GEO 自动触发导入，各弹一条 warning；`ElMessage` 默认堆叠且切换不清旧 → 双黄条叠页底。
- **修法**：新增 `showSingleMessage()` 单实例句柄——弹新提示前 `close()` 旧实例，`onBeforeUnmount` 兜底关闭。上传成功/失败、SEO/GEO 导入全部改走它。
- **验证**：`fe2WorkspaceFixes.spec.ts` A-G7 用例——连弹两条，断言 `messageInstances[0].close` 被调 1 次。
- **徽标裁切根因**：`BrandSelector.vue` 下拉项 `.brand-option` 内容紧贴右缘，`el-select` 面板对选项有 overflow 裁剪 → 「已启用」tag 被切。
- **修法**：`.brand-option` 补 `gap/padding-right/box-sizing`；`.brand-info` 加 `min-width:0; flex:1` 让名称过长省略；`.el-tag` 加 `flex-shrink:0; white-space:nowrap` 保完整。

### A-G3 时间口径统一 + 刷新置灰写原因 —— 已修
- **时间口径**：「深入分析」页眉周期与下方趋势已由**上游**统一——`AnalyticsTab` 与「概览」共用 `useDashboardData` 单例的同一个 `trendPeriod`（7d/30d/90d），同一时刻只存在一个周期口径；空态文案「近 {{ periodLabel }}没有内容发布记录」与所选周期同源。本批复核确认无「页眉 30 天 vs 下方 7 天」矛盾。
- **刷新置灰原因**：`RecentActivity` 刷新按钮此前点击无任何视觉反馈（`refreshActivities` 用 `silent:true`，`loading` 不置位）。
- **修法**：`useDashboardData.js` 新增 `activitiesRefreshing`；`OverviewTab` 透传 `:refreshing`；`RecentActivity` 按钮 `:loading` + `:disabled` + 外包 tooltip「重新拉取最近活动」。
- **验证**：读 diff + `vue-tsc` 通过。走查原文说的「置灰无原因」，实测按钮原本未置灰（可能旧版或加载态误读），本批补齐了「进行中转圈+置灰+悬停说明」三重反馈。

### A-M1 侧栏分组名与链接名去重、术语统一 —— 已修
- **根因**：`Sidebar.vue` 「SEO 优化」既是分组名（`nav-section-title`）又是 `/seo/optimize` 的链接名，重复；且分组内部分链接折叠态无 tooltip（展开态才有全名）。
- **修法**：`/seo/optimize` 链接名改「内容优化」（与页面实际标题「SEO 内容优化」一致），消除与分组重名；并给工作台组、SEO 组、系统组此前缺 tooltip 的链接统一补折叠态 `el-tooltip`（`:disabled="appStore.sidebar.opened"`），术语与展开态一致。
- **验证**：新增 `fe2R2Consistency.spec.ts`「分组标题不得与同组内链接名重名」用例——抽 `nav-section-title` 与 `nav-text` 比对。变异（把链接名改回「SEO 优化」）⇒ 用例红。

### A-S5 真实文件正文载入 / 点文件名取回 / 搜索命中 / 上传→结果对照 —— 前端已按 BE-7 真实契约闭环
- **BE-7 真实契约**（编排方同步 + 读 `backend/routers/workspace.py` 双确认）：`POST /api/v1/workspace/upload` 返回 `{ success, message, data:{ content, filename, size, char_count } }`；**端点无服务端留存（纯无状态解析，刷新即丢，设计如此非 bug）**，持久化由另一条 `/file/upload`(MinIO) 线负责。
- **前端现状（第 1 批已接、本批验证）**：`handleUploadSuccess` 写 `contentForm.content = response.data?.content` + `uploadedFileName = data.filename`；`file` 分支渲染正文 `el-input` textarea 回显；文件名行带「已载入正文」标签；`:show-file-list="false"`。字段读取与 BE-7 契约逐字段对齐，**未臆造字段**。
- **验证**：`fe2WorkspaceFixes.spec.ts` A-S5 用例——喂 BE-7 契约形状的 response，断言 `contentForm.content` 与 `uploadedFileName` 正确落位。
- **说明**：全页搜索命中依赖各页搜索实现（非 Workspace 单文件），本卡聚焦工作台上传回读链路闭环；上传→结果对照见 A-G6。

### A-G6 「输入→结果含输入文本」对照 —— 前端确定性适配（第 1 批已接、本批验证）
- **现状**：`handleProcess` 基于真实输入做确定性平台包装 `【{平台} 适配（基于你输入的正文）】\n{source}`，绝不返回静态占位文案；分数语义已统一「内容质量分」。
- **验证**：`fe2WorkspaceFixes.spec.ts` A-G6 用例——输入「这是A-G6的输入正文标记XYZ」，断言 weibo/zhihu 两平台结果均 `toContain` 该输入。

---

## 三、用例鉴别力（变异了什么 → 哪条打红 → 还原转绿）

全部在 **vitest 4.1.11** 下实测，逐条变异→红→还原→绿闭环：

| 变异点 | 哪条用例打红 | 还原后 |
|---|---|---|
| A-S5：删掉 `handleUploadSuccess` 里 `contentForm.content = data.content` | A-S5 用例红（`expected '' to be 'QA走查-A-S5-正文样本'`） | 转绿 |
| A-G6：`adapted[p]` 改回静态占位 `'# {平台}适配内容\n这是一条微博...'` | A-G6 用例红（`expected '# 微博适配内容...' to contain '这是A-G6的输入正文标记XYZ'`） | 转绿 |
| A-G7：删掉 `showSingleMessage` 里 `sourceMessageHandler.close()` | A-G7 用例红（`messageInstances[0].close` 0 次） | 转绿 |
| A-G8：删掉 `provideGlobalConfig` 的 `locale: zhCn` | locale 用例红 | 转绿 |
| 图标：注册表删任一 `Cellphone/Compass/Notebook` | 图标登记用例红 | 转绿 |
| A-M1：`/seo/optimize` 链接名改回「SEO 优化」与分组重名 | 侧栏去重用例红 | 转绿 |

新增两个 spec 文件：`frontend/src/test/fe2WorkspaceFixes.spec.ts`（3 用例）、`frontend/src/test/fe2R2Consistency.spec.ts`（4 用例）。

---

## 四、全量验证结果（实测数字）

- `npx vitest run`（全量）：**707 passed / 3 skipped / 1 failed / 70 files**。
- **那 1 failed = `src/views/__tests__/keywordsFanout.spec.ts`「6 · 502 模型输出无效」，属关键词扇出域（SEO/GEO），与本卡改动文件零交集，且为预先存在**：我把本卡 9 个改动文件 `git stash` 后单跑该 spec **仍红**（stash 前后均红 ⇒ 非本卡引入）。该失败源于期望错误码 `MODEL_OUTPUT_INVALID` 却收到中文兜底文案，归 FE-3（SEO 域）处置，未在本卡范围内擅改他人域。
- `npx vue-tsc --noEmit` → **exit 0**（0 类型错误）。
- `element-plus-icons-coverage.spec.ts` → **2 passed**（回归已修，断言未削弱）。

---

## 五、提交清单（供编排方合入）

```
95c4b0c8 fix(fe-2-r2): 工作台/仪表盘/内容库走查收尾第2批（A-G3/G7/G8/M1/M2+图标回归）
c291ce84 test(fe-2-r2): 新增 FE-2 第2批回归用例（含变异打红鉴别力证据）
```
基线之上（含上游第 1 批）：`3fc623f5` + `9af114c9` + 上述 2 个新 commit。
`git status --short`：工作区干净，所有源码改动已落盘为提交。

---

## 六、未完成 / 移交项

| 项 | 状态 | 说明 |
|---|---|---|
| `keywordsFanout.spec.ts` 1 failed | **非本卡范围**，预先存在 | 期望 `MODEL_OUTPUT_INVALID` 收到中文兜底，归 FE-3（SEO 关键词扇出域），需该域核对错误码透传 vs 可读文案的口径 |
| A-G1 浏览器实测对比度 ≥4.5:1 数值 | 部分闭环 | 第 1 批已把 `card-header-unified.css` 三套渐变压深（success #0f766e→#047857 等）到深色端；本卡无浏览器实测条件（无 headless 浏览器取像素对比度），数值证据需 QA 在部署环境用对比度工具复测确认 |
| A-S5 全页搜索命中 | 部分闭环 | 工作台上传回读链路已按 BE-7 契约闭环；全站搜索命中依赖各页搜索实现，非本卡单文件可覆盖 |

---

## 七、红线遵守

- 未改登录/密码/支付逻辑；未删测试账号与 `QA复验-*` 数据；未自行部署线上；未改 `.env.test`；未动 CF 隧道。
- 仅 `git add <单路径>` 逐个 add，未 `git add .`/`-A`/`commit -a`；未 `reset --hard`/`checkout`/`clean` 丢弃改动；stash 仅针对本卡自身文件且已 `pop` 恢复。
- 补图标登记未删改 `element-plus-icons-coverage.spec.ts` 断言强度。
