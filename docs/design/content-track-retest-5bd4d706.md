# 页面内容轨道复测报告（5bd4d706）

- 复测提交：`5bd4d706`
- 复测日期：2026-09-25
- 页面：Dashboard、创作中心、SEO 关键词、GEO 仪表盘、设置页
- 视口：1440、1024、375
- 截图目录：`/Volumes/software/new-code/autograph.ai/artifacts/qa/ui-regression-20260925/content-track-5bd4d706/`

## 结论

❌ 不通过。

提交新增了 `frontend/src/styles/components/page-container.css`，其中源码规则明确写有：

- 桌面：`padding: 32px 24px`
- 平板：`padding: 24px`
- 移动：`padding: 16px 12px 24px`
- `max-width: 1180px`

但运行态所有页面的 `.page-track` 均未应用这些规则：computed style 为 `padding: 0px`、`max-width: none`。原因是 `page-container.css` 未被 `frontend/src/styles/index.css` 或其他入口导入，运行页面没有加载该样式文件。

## 运行态实测

| 视口 | 页面 | `.page-track` 数量 | computed padding | computed max-width | 结果 |
|---:|---|---:|---|---|---|
| 1440 | Dashboard | 1 | 0px | none | ❌ |
| 1440 | 创作中心 | 0 | — | — | ❌ 未捕获 |
| 1440 | SEO 关键词 | 1 | 0px | none | ❌ |
| 1440 | GEO 仪表盘 | 1 | 0px | none | ❌ |
| 1440 | 设置页 | 1 | 0px | none | ❌ |
| 1024 | Dashboard | 1 | 0px | none | ❌ |
| 1024 | 创作中心 | 0 | — | — | ❌ 未捕获 |
| 1024 | SEO 关键词 | 1 | 0px | none | ❌ |
| 1024 | GEO 仪表盘 | 1 | 0px | none | ❌ |
| 1024 | 设置页 | 1 | 0px | none | ❌ |
| 375 | Dashboard | 1 | 0px | none | ❌ |
| 375 | 创作中心 | 0 | — | — | ❌ 未捕获 |
| 375 | SEO 关键词 | 1 | 0px | none | ❌ |
| 375 | GEO 仪表盘 | 1 | 0px | none | ❌ |
| 375 | 设置页 | 1 | 0px | none | ❌ |

所有页面三档视口 `scrollWidth` 与 viewport 一致，暂未发现横向溢出；但这不能替代内容轨道验收。

## 问题报告

### P1：统一内容轨道样式未进入运行产物

- 复现：访问任一页面，查询 `.page-track` 的 computed `padding` 和 `max-width`。
- 预期：按视口分别为 `32px 24px`、`24px`、`16px 12px 24px`，max-width `1180px`。
- 实际：padding `0px`，max-width `none`。
- 根因：`page-container.css` 文件存在，但未在全局样式入口导入。
- 建议：将该 CSS 纳入实际全局样式入口后，强制刷新并重新复测；同时为创作中心保留可核对 `.page-track` DOM 证据。

## 截图交付

已生成 15 张截图，目录：

`/Volumes/software/new-code/autograph.ai/artifacts/qa/ui-regression-20260925/content-track-5bd4d706/`

## QA 结论

不签收。当前仅能确认页面没有横向溢出，不能确认提交声称的 1180px 内容轨道和统一 padding 已在运行态生效。
