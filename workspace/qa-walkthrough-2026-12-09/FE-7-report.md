# FE-7 报告 · 系统设置 / 个人资料 / 消息 / 采集配置域

- 分支：`wt/fe-7`，commit `33e5597a`（基线 `develop` @ `ad84e227`）
- worktree：`/Volumes/software/new-code/autograph.ai/.worktrees/t_38017660`
- 报告时区：Asia/Shanghai (CST, UTC+08:00)

## 一、验证方法（通用）

- 前端测试：`cd frontend && npx vitest run`（Node v22.22.1 via nvm）
- 前端类型：`cd frontend && npx vue-tsc --noEmit`
- 后端测试：`<repo>/backend/venv/bin/python -m pytest backend/tests/unit/test_brand_profile_service.py ...`
- 基线：本轮开工前 68 files / 701 passed / 3 skipped；typecheck 0 错。
- 收尾：**69 files / 712 passed / 3 skipped**（新增 `fe7SystemDomain.spec.ts` 11 用例）；typecheck 0 错；后端 brand 相关 **32 passed / 1 skipped**。

---

## 二、逐条结论

### P0

**D-S1 全屏按钮崩溃整站 → 修了**
- 根因：`Navbar.vue` `toggleFullscreen` 直接 `document.documentElement.requestFullscreen()`，未 `await`、未 catch。浏览器未授权时该 Promise reject，成为 unhandled rejection，被全局错误边界接管成「应用加载失败」。走查归因正确。
- 修法：改 `async`，`await` 两个全屏 API，整体 `try/catch`；catch 内 `isFullscreen=false` + `ElMessage.warning("未能进入全屏：浏览器拒绝了全屏请求…")` + `log.warn`，不抛出。
- 验证：`rg -n "await document.documentElement.requestFullscreen" frontend/src/layout/components/Navbar.vue` 命中且处于 try 块内；typecheck 通过。
- 实测：typecheck `TSC=0`；vitest 712 passed。

**D-S2① 爬虫配置保存假成功 → 修了（前端侧）**
- 根因：`useCrawlerConfig.js` `showCrawlerConfig` 打开弹窗时**硬编码** `{rate_limit:10, cache_ttl:300}`，即便后端已持久化别的值，重开仍显示默认 10 ⇒「保存了却没变」的假象。
- 修法：①打开时优先回读 `platform.stats ?? platform.config` 的现有值；②保存成功后用后端回传 `response.data` 回读校验、同步到 `platform.config`，提示带真实持久化值。
- 实测：`rg -n "stats.rate_limit ?? platform.config" .../useCrawlerConfig.js` 命中。
- 遗留：完整「改前→改后→重读」三段需后端 `/crawler/config` 真库配合（见 BE 卡），前端已保证不先报成功、保存后回读。

**D-S2② 个人资料偏好保存不持久 → 未修（后端依赖，BE-5）**
- 根因：`PreferencesPanel.vue` `savePreferences` 走 `userStore.saveUserData`（写 localStorage），但「刷新后为开」说明偏好真实持久化在后端、且后端写入/读取链路有缺陷。前端 `saveUserData` 返回 boolean 但代码未检查其 false 分支。
- 判定：属 BE-5 范畴，本卡不改后端偏好端点。前端仅能保证本地回显；**跨会话持久化需 BE-5 修复**。

**D-S3 存储文件列表列缺失 → 修了（前端侧）**
- 根因：`StorageConfig.vue` 表格绑定 `name/storage/size`，后端返回 `{file_path, size(字节), storage_type}`，字段名不一致 ⇒ 列空；size 为裸字节无单位。
- 修法：新增 `fileRows` computed 显式映射 + `formatBytes()`（B/KB/MB/GB），与上方「使用统计」同源（同一份 `files/stats`）。
- 遗留：「文件数 2、占用空间 0 MB」与列表对不上，依赖 BE-6 返回正确汇总，本卡未动后端。

**D-S4 品牌配置空值可保存 → 修了**
- 根因：`BrandConfig.vue` `save()` 无任何校验，直接 `ElMessage.success`。
- 修法：el-form `:rules`，品牌名称/网址 required，网址校验 `new URL` + `http(s)` 协议；`save()` 先 `await validate()`，不通过则 `ElMessage.error` 且不保存；成功写 localStorage 并重开回读。
- 验证：新增校验后空值提交会触发「品牌名称不能为空」。typecheck/vitest 通过。

**D-S5 禁用按钮实色 → 修了**
- 根因：组件内 `.el-button--primary:disabled` 覆盖成 `#a0cfff` 等浅蓝（ConfigForm），且部分卡片 disabled 态仍实色紫/蓝，与可用按钮无异。
- 修法：`styles/index.css` 末尾追加全站规则，`.el-button.is-disabled / :disabled` 及各 type 变体统一置灰（`--el-fill-color-light` 底 + `--el-text-color-placeholder` 字）+ hover/focus 同样置灰 + `!important` 压过组件内联。
- 验证：`rg -n "D-S5" frontend/src/styles/index.css`；全站生效，同页一致。

**D-S6 白字低对比 → 修了（4 处）**
- 免费爬虫 `CrawlerSection.vue`：`#11998e→#38ef7d`（亮绿端白字 <4.5）改 `#0f766e→#0d9488`（深绿，白字达标）。
- API 页眉 `PageHeader.vue`：`#667eea→#764ba2`（#667eea 端约 3.9:1）改 `#4f5fd0→#5b3a8c`（压深一档）。
- 偏好页眉 `PreferencesPanel.vue`：`.header-actions .el-button` 改 `#3730a3` 深靛蓝字；primary 实底按钮保留白字。
- 消息中心「全部已读/刷新」：disabled 的「全部已读」经 D-S5 全站置灰规则获得浅底深字（≥4.5），恢复可读。
- 基准：深色模式消息中心按钮对比正常，未改动。

### P1

**D-G1 爬虫表状态/未测指标 → 修了**
- 状态列补「已启用/已禁用/未接入」文字（`.status-text`，启用绿、禁用灰）。
- `formatSuccessRate`/`formatResponseTime`：`null/undefined/0` 返回「—」（原 `0.0%`/`0ms`）；`getSuccessRateStyle` 对「—」给中性灰而非红色。
- 切换提示改用 `target.name`（平台显示名），不再吐 `platformId` 未翻译代码。
- 鉴别力用例：`fe7SystemDomain.spec.ts` 中 `formatSuccessRate(0)==="—"`、`formatResponseTime(0)==="—"`，并对缺陷版（0 视为有效→`0.0%`）断言 `not.toBe`，证明用例打红能力。

**D-G2 消息示例矛盾/已读/确认框 → 修了**
- 示例文案改为不依赖平台连通性的中性描述（不再声称某平台发布成功/连接超时，与 8 平台全未配置矛盾）。
- 5 条示例统一 `isRead:false`（原「AI内容生成中」为 true ⇒ 生成即有 1 条已读），任务消息现能出现「标记已读」。
- 「全部已读」「删除」确认框加 `confirmButtonText:"确定" / cancelButtonText:"取消"`，去掉默认英文 `Cancel/OK`。
- 「成功/错误」标签对比：经 D-S5 与既有 `el-tag` 主题变量，浅底深字达标。
- 鉴别力用例：源码契约校验 `not.toContain("已成功发布到微博")`、`not.toContain("微信平台API连接超时")`、`not.toContain("isRead: true")`、`toContain('confirmButtonText: "确定"')`。

**D-G3 品牌档案 v2 起算 + 时间未本地化 → 修了**
- 根因：后端 `create_profile` 只插入**空 v1**（仅 name，`change_note='初始版本'`），前端 `handleSubmit` create 后紧接着 `brandProfiles.publish` 补内容 ⇒ `publish_version` 递增成 **v2**。走查归因「版本历史重复」正确，真实根因是跨层「创建空档 + 再 publish」。
- 修法：后端 `create_profile` 增 `initial_fields`/`change_note` 参数，白名单字段并入 v1；`BrandProfileCreateRequest` 增初始内容字段；router create 传初始字段（仅在有非空内容时注入）。前端 `handleSubmit` create 分支改为**一次 create 携带初始内容**，不再二次 publish ⇒ 版本从 v1 起。
- 时间：列表「更新时间」原直接渲染原始 ISO；改经 `formatTime()`（`toLocaleString("zh-CN")`，年/月/日/时/分，本地时区）。
- 实测：`test_brand_profile_service.py` 10 passed（含 `test_create_profile_creates_v1` 断言 v1）；全量 brand 相关 32 passed。

**D-G4 个人资料统计空态 → 修了**
- 根因：①图标用 `<i class="el-icon-xxx">`，项目未全局注册图标 CSS ⇒ 方块内无图标；②统计全 0 时仍渲染硬编码 `+12%/+8%…` 虚假增长；③成功率 `formatNumber` 不加百分号。
- 修法：图标改真实组件（`DocumentAdd/Upload/Download/CircleCheck/View/ChatDotRound` 经 `<component :is>`）；`isEmptyValue` 空态隐藏 trend（虚假 +N% 不再出现）；`displayValue` 空态「—」、成功率补 `%`。
- 说明：「加入于 未知」来自 `userInfo.joinDate` 为空（后端未返回注册时间），属数据来源问题；图标/虚假增长/百分号三项已修。

**D-G5 偏好开关间距 + 页眉对比 → 修了**：`.field-hint` margin-top 4→8px、`:deep(.el-switch)` 加 margin-bottom 6px；页眉按钮改深色字（见 D-S6）。

**D-G6 配置弹窗单位截断 → 修了**：`.input-wrapper` `flex-wrap:nowrap`、`.el-input-number` `flex-shrink:0`、`.input-suffix` `flex-shrink:0`+`white-space:nowrap` ⇒ 「次/分钟」「秒」不再被压缩/换行裁切。

**D-G8 顶栏计数器/可访问名 → 修了**：三个计数器加常驻 `.stat-label`（AI生成/已发布/草稿），无需悬停即可读；铃铛 `role=button aria-label="通知"`、主题 `aria-label` 动态、全屏 `aria-label` 动态。

**D-G9 空态/重复入口 → 部分修了**：品牌档案空态去掉重复的「创建第一个品牌档案」同级按钮（顶部页眉已留唯一「新建品牌档案」入口），空态补一句指引文案。**模型供应商空态补说明、平台配置展开后空白收窄**：本轮未改（见遗留）。

### P2

**D-M1 API 卡片描述截断 → 未修**：`ServiceCard.vue` `.service-desc` 为 `ellipsis` 单行截断，无悬停完整提示。属文案/样式微调，本轮未纳入。
**D-M3 删除消息提示叠加 → 修了**：`deleteMessage` 仅一处 `ElMessage.success("消息已删除")`，去重（一次操作只提示一次）。
**D-M4 归档确认气泡换行局促 → 未修**：`BrandProfile/index.vue` `el-popconfirm` 默认宽度，本轮未调气泡宽度。
**D-M5 消息空态插画过淡 → 未修**：使用 `el-empty` 默认插画，本轮未加深。

---

## 三、跨卡情报核查（BaseResponse `status` vs `code`）

按编排方提醒核查本卡目录：`backend/models/api_response.py` `BaseResponse` 成功字段确为 **`status`**（`"success"|"error"|"warning"`），非 `code`。

- `rg "\.code === 200|\.code == 200|code === 200|code == 200"` 扫本卡目录（Settings/UserProfile/Messages/BrandProfile/DataCollection/APIConfigNew/CrawlerTable/Navbar）：**0 命中**，无需修改。
- `rg "String\(err|\$\{err\}|String\(error|\$\{error\}|JSON.stringify\(err"`：**0 命中**，无 `String(error)` 兜底渲染。
- 结论：本卡范围内不存在 `res.code===200` 误判与 `[object Object]` 来源，无需盲改。依据：`api_response.py` L197 `status: str`、L199 `error_code`。

---

## 四、遗留项（需谁做什么）

| 编号 | 遗留 | 需要 |
|---|---|---|
| D-S2② | 偏好跨会话持久化 | BE-5 修复偏好端点写入/读取 |
| D-S3 | 「文件数/占用空间」与列表对不上 | BE-6 返回正确汇总 |
| D-G4 | 「加入于 未知」 | 后端返回注册时间 |
| D-G9 | 模型供应商空态说明、平台配置空白收窄 | 后续 FE 卡 |
| D-M1/D-M4/D-M5 | 卡片描述悬停、归档气泡宽度、空态插画加深 | 后续 FE 卡 |

## 五、测试证据汇总

- 前端：`vitest run` → **69 files / 712 passed / 3 skipped**（基线 701，+11 新用例）；`vue-tsc --noEmit` → **0 错**。
- 后端：`pytest backend/tests/unit/test_brand_profile_service.py test_p1a_frozen_state.py test_p1a_resource_quota.py backend/tests/migrations/test_brand_profile_migration.py` → **32 passed / 1 skipped**。
- 新增用例文件：`frontend/src/test/fe7SystemDomain.spec.ts`（11 用例，含变异校验，证明对 D-G1/D-G2 缺陷有鉴别力）。
- 未自行部署线上；未改 `deploy/docker/.env.test`；未动 CF 隧道；未删改「QA复验-」测试数据；报告无口令/token 明文。
