# 5 页内容轨道复测报告

- 提交：78856c61
- 测试日期：2026-09-25
- 页面：Dashboard、创作中心、SEO 关键词、GEO 仪表盘、设置页
- 视口：1440、1024、375
- 截图目录：`/Volumes/software/new-code/autograph.ai/artifacts/qa/ui-regression-20260925/content-track-78856c61/`

## 总结

结论：⚠️ 未完全通过。

- 横向溢出：三档视口均未发现（scrollWidth 与 viewport 一致）。
- 统一 1180px 内容轨道：未完全达成。
- 桌面 24px、移动 12px 统一 padding：未完全达成，多个页面实际为 32px、20px、16px 或 6px/8px/10px。
- 创作中心在本次登录运行态未捕获到约定容器选择器，需单独确认其实际容器类名和尺寸，不能据此签收。

## 实测数据

### 1440px

| 页面 | 主要可测容器 | x | 宽度 | padding | 结果 |
|---|---|---:|---:|---|---|
| Dashboard | `.main-content-area` | 264 | 1152 | 0 | ⚠️ 非 1180 |
| 创作中心 | 约定选择器未捕获 | — | — | — | ⚠️ 待确认 |
| SEO 关键词 | `.page-container` | 264 | 1152 | 0 32px | ⚠️ 非统一 |
| SEO 内层 | `.main-content-area` | 296 | 1088 | 0 32px | ⚠️ 非 1180 |
| GEO 仪表盘 | `.dashboard-container` | 264 | 1152 | 4px 10px | ⚠️ 非统一 |
| GEO 内层 | `.main-content-area` | 274 | 1132 | 0 32px | ⚠️ 非统一 |
| 设置页 | `.main-content-area` | 250 | 1180 | 0 32px | ⚠️ 宽度达标但 padding 不达标 |

### 1024px

| 页面 | 容器结果 | 结果 |
|---|---|---|
| Dashboard | `.main-content-area` x=88，宽912 | ⚠️ 未达统一 1180（受视口约束，宽度合理）|
| 创作中心 | 约定选择器未捕获 | ⚠️ 待确认 |
| SEO | `.page-container` x=88，宽912，padding 20px；内层 x=108，宽872 | ⚠️ 非统一 |
| GEO | `.dashboard-container` x=88，宽912，padding 4px 8px；内层 x=96，宽896 | ⚠️ 非统一 |
| 设置 | `.settings-container` x=64，宽960，padding 4px 8px；内层 x=72，宽944 | ⚠️ 非统一 |

### 375px

| 页面 | 容器结果 | 结果 |
|---|---|---|
| Dashboard | `.main-content-area` x=12，宽351 | ✅ 左右 12px，未溢出 |
| 创作中心 | 约定选择器未捕获 | ⚠️ 待确认 |
| SEO | `.page-container` x=12，宽351，padding 16px；内层 x=28，宽319 | ⚠️ 非统一 12px |
| GEO | `.dashboard-container` x=12，宽351，padding 4px 6px；内层 x=18，宽339 | ⚠️ 非统一 |
| 设置 | `.settings-container` x=0，宽375，padding 4px 6px；内层 x=6，宽363 | ⚠️ 非统一 |

## 截图交付

已生成 15 张页面/视口截图，目录：

`/Volumes/software/new-code/autograph.ai/artifacts/qa/ui-regression-20260925/content-track-78856c61/`

命名格式：`<页面>-<视口>.png`。

## 问题清单

### P1：内容轨道和 padding 口径未统一

SEO、GEO、设置页在同一桌面视口下的容器边界不同；页面内还存在 32px、20px、16px、10px、8px、6px 等多套 padding，与验收标准要求的桌面 24px、移动 12px 不一致。

影响：跨页面左右边界不齐，视觉轨道无法形成统一基线。

### P2：创作中心容器缺少可核对选择器

创作中心页面未捕获 `.page-container`、`.main-content-area`、`.creation-container` 等约定容器，无法独立证明其 1180px 轨道和 padding 符合标准。建议补充稳定的语义容器类名后复测。

## 质量结论

⚠️ 不建议签收“5 页内容轨道统一”结论。

通过项：无横向溢出；Dashboard 移动端外层左右 12px；设置页桌面主要内层宽度 1180px。

未通过项：跨页面轨道未统一、padding 未统一、创作中心缺少可核对运行态容器证据。
