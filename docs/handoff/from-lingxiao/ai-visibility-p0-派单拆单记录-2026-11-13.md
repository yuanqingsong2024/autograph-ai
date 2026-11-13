# AI-VIS-P0 · 派单拆单记录（凌霄）

- 交接卡：`~/.hermes/shared/handoff/from-linchen/ai-visibility-p0-20261113.md`
- delivery_id：`linchen-1794578576-72841`
- 拆单时间：2026-11-13 22:1x Asia/Shanghai
- 看板：`autograph-ai`

## 任务图

```
t_a75fcd9b  architect   A-01～A-04 架构落地（数据模型/解析接通/API契约/趋势门禁）   [running]
      │
      ▼
t_15dd06e4  backend     B-01+B-04 后端实现 F-01～F-07 + pytest + 回归            [todo]
      │
      ├──────────────► t_2e62c1d0  frontend  F-08/F-09 前端两页                  [todo]
t_5b4a548f  designer   D-01/D-02 交互稿 + 文案红线规范                          [running]
      │                                    │
      │                                    ▼
      └────────────────────────────► t_722588bf  backend  合入 develop + GitHub/Gitee 对齐   [todo]
                                             │
                                             ▼
                                    t_72db57ce  qa     Q-01/Q-02 §6 P0 12 条 + 回归     [todo]
                                             │
                                             ▼
                                    t_0ebdda96  orchestrator  汇总回执 + notify 林辰    [todo]
```

依赖说明：
- 后端卡依赖架构卡（表结构/算法口径先定稿）。
- 前端卡同时依赖设计稿与后端卡（不许无稿自行发明信息架构，也不许按未落地的后端臆造字段）。
- 合入卡依赖后端 + 前端两卡都完成。
- QA 卡门控在合入之后（只验 develop 上的 sha，避免"验分支却报通过"）。
- 回执卡在 QA 之后，回执内容由实测数据填充。

## 编排方在拆单前实测的事实（供各卡复核，非最终结论）

| 项 | 实测值 | 时刻 |
|---|---|---|
| GitHub `develop` | `53fee98911344043142143f27d5bc4a9087e9050` | 2026-11-13 22:0x |
| Gitee `develop` | `53fee98911344043142143f27d5bc4a9087e9050` | 同上 |
| 本地 `develop` | `53fee98911344043142143f27d5bc4a9087e9050` | 同上 |
| GitHub / Gitee `release` | `1e94c2ce4c4cfa6274cda2534564e8e45f8560a1` | 同上 |
| 本地 `release` | `aaeac244…`（与远端不一致，**本轮不动**） | 同上 |
| Alembic | `backend/alembic/versions/` 41 版，单头 `unify_generated_content_v1` | 同上 |
| 后端 venv | `backend/venv/bin/python` 3.12（须 `env -u PYTHONPATH -u VIRTUAL_ENV`） | 同上 |
| 前端 Node | 需 Node 22（`~/.nvm/versions/node/v22.22.1/bin`） | 同上 |

## 交接卡口径的编排方裁决（已写进各卡 body）

- §0 第 9 条把「来源落表」写成 P1 ⇒ **以 §5/§6 为准，F-05 是本轮 P0**（交接卡已裁决，不再上问）。
- F-02 硬口径：主路径复用 `GEOAISearchAdapter` 提示词模式；独立文本匹配器只能作后续精确化；禁止为解析接付费第三方；结果行 `brands[].mentioned/cited` 必须是布尔值。
- 配额：architect 必须在 `QuotaFeature` 上给结论；**禁止复用 `eeat_analyze` / `core_eeat_audit`**；档位数字未定稿前按现有采样配额规则走，回执写明用了哪个 feature。
- 语义红线：四套口径不混；UI/接口不得出现 Appearance Rate / Mention Rate / 「已被 AI 引用」等效表述；`observe` 只在 Citation 观察区。
- 边界：不接 OpenSEO/DataForSEO、不改 `.env*`、不加 MCP 工具、不复活 `ai_citation_detector.py` 5 平台桩（`POST /api/v1/geo-audit/citations` 已 410）、不合 main、不动 release、不改 Railway。
- 顺序：`competitor-ideas-p0-p1-20261111` 卡的改动不并入本卡；本卡所有任务都排在本卡内顺序执行，不并行硬推同一根 develop。

## 待回执填写的留白（林辰要求逐条）

最终 sha / A-01 裁决 / F-02 解析路径 / 配额 feature / §6 12 条逐条结论 / 回归结果 / L2 人工核实进度 / 还需要谁做什么 —— 由 `t_0ebdda96` 在 QA 之后统一回填并 notify。
