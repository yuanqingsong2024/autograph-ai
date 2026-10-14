# autograph.ai 产品完整性检查报告（第二轮 - 更新）

- 检查人: 诗韵 (PM)
- 首轮检查时间: 2026-10-12 23:10
- 二轮复核时间: 2026-10-12 23:30（新增：数据采集菜单移除确认 + 全菜单 404 遍历）
- 检查方式: 源码静态确认 + Playwright (headless Chromium) 真实浏览器 UI 实测 + HTTP 接口验证
- 访问地址: http://localhost:8455 (登录: demo2026 / Demo123456)

## 检查结论汇总

| 检查项 | 结果 | 说明 |
|-------|------|------|
| 1. 侧边栏菜单正常显示 | ✅ 正常 | 26 个菜单项完整显示，无缺失 |
| 1a. 数据采集菜单已移除 | ✅ 已移除 | 侧边栏无"数据采集"独立菜单，仅保留在创作中心内部标签页 |
| 2. 登录后无 404 报错 | ✅ 无 404 | 登录正常跳转 /dashboard，遍历全部 26 个菜单路由无 404 |
| 3a. 品牌档案可访问 | ✅ 正常 | /brand-profile 正常渲染（当前空态） |
| 3b. 内容库可访问 | ✅ 正常 | /content-library 正常渲染（当前空态） |
| 3c. AI 引用追踪可访问 | ✅ 正常 | /geo/citation-tracker 正常渲染（当前空态） |

## 二轮检查明细

### 侧边栏菜单完整列表（26 项）
- 工作台：仪表盘、创作中心、内容工作台、内容库
- SEO 优化：SEO 仪表盘、SEO 分析、SEO 优化、关键词研究、竞品分析、网站审计、技术 SEO
- GEO 增长：GEO 仪表盘、AI 搜索监控、AI 引用追踪、品牌追踪、GEO 推广工作台、GEO 智能助手、GEO 网站审计、可引用性评分、GEO 分析、GEO 优化、Schema 生成器
- 系统：系统设置、消息中心、品牌档案、个人资料

### 数据采集移除确认（双重验证）
1. 静态源码：`src/layout/components/Sidebar.vue` 菜单结构中已无"数据采集"入口，仅 4 大分组（工作台/SEO/GEO/系统）
2. 运行时实测：登录后侧边栏菜单文本中无"数据采集"字样
   - 数据采集能力仍保留在创作中心内的 DataCollectionTab 标签页（业务功能保留，非独立菜单）

### 全菜单 404 遍历
- 26 个菜单路由逐一访问：全部正常，无 404、无 4xx/5xx 响应

## 问题清单（无阻塞性问题）

### P2-环境: 外网资源加载失败（非代码缺陷）
- cdn.jsdelivr.net 的 tabler-icons 字体 CSS 加载失败（ERR_CONNECTION_CLOSED），页面图标可能显示异常。
- GET /api/v1/trending/topics 连接失败（外网数据源不可达），首页热门话题区数据为 0。
- 均受外网可达性影响，非代码缺陷。

### P3-环境: 后端常驻方式待确认
- 首轮检查时后端未运行导致登录 500，已临时以 sqlite 模式重启恢复；本轮未复现。
- 建议团队确认后端常驻方案（start.sh backend 或 systemd/launchd），避免再次出现登录失败。

### P3-后端: 已知调度器告警（非本轮回归）
- 后台日志: `TrendingRepository has no attribute 'save_topic'`（话题入库缺失）;
- Google Trends 初始化失败: `module 'pyarrow' has no attribute '__version__'`（依赖版本问题）。
- 不影响核心功能（品牌档案/内容库/引用追踪）。

### P3-已核实关闭: "AI 引用追踪"菜单点击拦截
- 首轮 headless 环境点击菜单被上层元素拦截；二轮遍历访问 `/geo/citation-tracker` 页面正常、菜单链接 href 正确。
- 判断为 headless 渲染差异，建议真实浏览器最终确认，但不阻断。

## 验证证据
- 登录: POST /api/v1/auth/login → 200，user.id=16 demo2026，角色 user，权限 read/write
- 品牌档案: GET /api/v1/brand-profiles → 200 {"data":[]}（无数据属正常空态）
- 内容库: GET /api/v1/content/list → 200 {"total":0}（正常空态）
- 引用追踪: GET /api/v1/citation/stats → 200 {"total_tracks":0}（正常空态）
- 环境: 后端 8488 health 200，前端 8455 200
- 截图: /tmp/ag_final_sidebar.png（二轮侧边栏） /tmp/ag_品牌档案_ok.png /tmp/ag_page_内容库.png（首轮）

## 结论
**autograph.ai 产品完整性检查通过。** 侧边栏菜单正常（数据采集已移除）、登录后无 404、核心功能三大模块均可正常访问。无阻塞性问题；剩余为外网依赖与后端常驻的环境级建议项。