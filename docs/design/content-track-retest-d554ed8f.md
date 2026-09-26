# 页面内容轨道复测报告（d554ed8f）

- 提交：`d554ed8f`
- 测试日期：2026-09-25
- 测试页面：Dashboard、创作中心、SEO 关键词、GEO 仪表盘、设置页
- 视口：1440、1024、375
- 截图目录：`/Volumes/software/new-code/autograph.ai/artifacts/qa/ui-regression-20260925/content-track-d554ed8f/`

## 结论

⚠️ 部分通过，暂不全量签收。

4 个页面的 `.page-track` computed padding 与预期一致；创作中心在本次运行中动态模块加载失败，未取得运行态轨道证据，不能签收其结果。

## 通过页面实测

### 1440px

Dashboard、SEO 关键词、GEO 仪表盘、设置页：

- `.page-track`：`max-width: 1180px`
- computed padding：`32px 24px`
- 轨道边界：x=250，宽=1180
- 无横向溢出

### 1024px

Dashboard、SEO 关键词、GEO 仪表盘、设置页：

- `.page-track`：`max-width: 1180px`
- computed padding：`24px`
- 受视口约束后轨道宽 960px，x=64
- 无横向溢出

### 375px

Dashboard、SEO 关键词、GEO 仪表盘、设置页：

- `.page-track`：`max-width: 1180px`
- computed padding：`16px 12px 24px`
- 无横向溢出

## 创作中心阻塞

三档视口访问 `/creation-center` 均出现：

`应用加载失败：TypeError: Failed to fetch dynamically imported module: /src/views/CreationCenter...`

因此本次无法测量创作中心 `.page-track` 的 computed padding。该结果应视为运行环境/动态模块加载阻塞，不应冒充通过。

## 截图

已生成 15 张截图，目录：

`/Volumes/software/new-code/autograph.ai/artifacts/qa/ui-regression-20260925/content-track-d554ed8f/`

## QA 结论

- Dashboard：✅ 通过
- SEO 关键词：✅ 通过
- GEO 仪表盘：✅ 通过
- 设置页：✅ 通过
- 创作中心：⚠️ 阻塞，待动态模块稳定后复测

最终结论：⚠️ 4/5 页面通过，不能宣布 5 页内容轨道全量闭环。