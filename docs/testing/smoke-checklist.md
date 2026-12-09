# Autograph.ai 冒烟回归清单

> **目的**：每次 PR / 迭代的质量门，确保核心路径可用、无假数据残留
> **执行条件**：无外网、无 Redis、无 AI Key 条件下可跑 pytest
> **E2E 条件**：本地起服务 + `E2E_USERNAME`/`E2E_PASSWORD` 环境变量

## 冒烟清单（S1–S20）

| # | 场景 | 期望 | 自动化方式 | 状态 |
|---|------|------|-----------|------|
| **S1** | 健康检查 | `GET /api/health` 返回 200；前端页面可访问 | `pytest -m smoke` | ☐ |
| **S2** | Citability 正文模式 | 正文模式五维评分 + 建议可展示 | `pytest + e2e` | ☐ |
| **S2b** | Citability URL 模式 | JSON body 调用不 422（修 B7） | `pytest`（mock 抓取） | ☐ |
| **S3** | 双分不混 | Citability ≠ GEO 内容分析 ≠ E-E-A-T，文案区分清晰 | 人工检查 | ☐ |
| **S4** | 网站审计 | 启动审计 → 生成报告；critical 优先 + fix_categories 深链 | 人工（已有单测） | ☐ |
| **S5** | 技术 SEO | 单 URL 分析有结果或明确失败（非假数据） | 人工 | ☐ |
| **S6** | GEO Site Audit | 建议含 evidence 或显式标记为通用项 | 人工 | ☐ |
| **S7** | 问题地图 | 可扩展出问题或明确空态；无 TypeError（修 B2） | `vitest + e2e` | ☐ |
| **S7b** | GEO Brief | 可保存/编辑/导出/转创作中心生成 | `pytest + 人工` | ☐ |
| **S8** | E-E-A-T | Dashboard 无 72.5/78.3 等样例分；`/geo/eeat` 真检测出四维 | `pytest（防假）+ e2e` | ☐ |
| **S9** | Schema 生成 | 输出可 `json.loads`；`<script type="application/ld+json">` 合法 | `pytest + e2e` | ☐ |
| **S10** | 生成后清单 | 创作中心生成成功后页面可见发布前检查清单；**发布弹窗（创作中心发布步骤 `PublishingTab.vue`）选定带正文的内容后同样复用该清单可见**（P1-10，只提示不拦截：有 `fail` 项时「立即发布」按钮仍可点） | `vitest + 人工` | ☐ |
| **S11** | 引用监测 | 响应含 `methodology`/`source_type`/`claim_level`；无「官方引用」措辞 | `pytest`（mock 网络） | ☐ |
| **S12** | GEOChat | 真 `/chat/message` 响应；断网报错而非假数据 | 人工 | ☐ |
| **S13** | 发布平台 | 仅 wechat/weibo/xiaohongshu/toutiao；无知乎发布选项 | `pytest` | ☐ |
| **S14** | Billing 未配置 | 稳定错误或引导，不崩溃 | 人工 | ☐ |
| **S15** | Admin 权限 | 非管理员访问管理端返回 403 | `pytest`（已有 `test_admin_auth.py`） | ☐ |
| **S16** | 配额闸 | 挂闸清单全部可触发 429 `QUOTA_EXCEEDED`；用户计数隔离 | `pytest` | ☐ |
| **S17** | 协作功能 | `GET /api/v1/team/*` 返回 503 `FEATURE_NOT_AVAILABLE` | `pytest`（已有） | ☐ |
| **S18** | Realtime | `delivery_mode == "snapshot_polling"` | `pytest` | ☐ |
| **S19** | Citability 复测 | 同 URL 二次评分出现五维 Δ 对比 | `pytest` | ☐ |
| **S20** | 防假总闸 | 全仓 `rg` 无 72.5/78.3/65.2/80.1 样例分；无 `"Anonymous"` 默认作者；geo_dashboard 无字面量提及数 | `pytest`（读源文件断言） | ☐ |

## 执行脚本

```bash
# 完整冒烟（不含 E2E）
./scripts/smoke.sh

# 含 E2E（需环境变量）
E2E=1 E2E_USERNAME=user E2E_PASSWORD=pass ./scripts/smoke.sh

# 仅后端 pytest
cd backend && pytest -m smoke -q

# 仅前端 vitest + typecheck
cd frontend && npm run typecheck && npm run test
```

## 数据 testid 约定

E2E 定位用 `data-testid`：

| 组件/区域 | testid |
|----------|--------|
| 登录按钮 | `login-submit-btn` |
| Citability 分析按钮 | `citability-analyze-btn` |
| E-E-A-T 检测按钮 | `eeat-analyze-btn` |
| E-E-A-T 维度卡片 | `eeat-dimension-card` |
| Brief 保存按钮 | `brief-save-btn` |
| 生成后清单 | `post-generate-checklist` |
| Schema 生成按钮 | `schema-generate-btn` |
| Schema 输出区 | `schema-output` |
| Citability 对比卡 | `citability-compare-card` |
| 配额超限对话框 | `quota-exceeded-dialog` |

## 通过标准

- [ ] pytest -m smoke 全绿（无外网条件）
- [ ] E2E @smoke 全绿（提供凭据时）；无凭据时 skip 而非 fail
- [ ] S1-S20 人工项可勾选完成
- [ ] 无任何硬编码样例数据（S20 回归）

## 运行记录

运行记录保存在 `docs/testing/smoke-runs/` 目录，文件命名格式 `YYYY-MM-DD.md`。
