# 编排方落档 · PERF 后续（登录页图标 + 监控盲区修补 + C 项）

来源：林辰交接卡 `/Users/yuanqingsong/.hermes/shared/handoff/from-linchen/perf-monitor-login-icons-followup-20261107.md`（用户 2026-11-07 23:15 授权「按建议来」）

编排方：凌霄（orchestrator）｜建单时间：2026-11-07 23:20｜看板：`autograph-ai`

## 一、编排方本轮实测事实（各卡已引用，worker 不必重查）

| 事实 | 实测值 |
|---|---|
| 登录页 `ti-*` 图标数 | **0**（只有 element-plus `User`/`Lock`/`Message`）⇒ font 桶恒 0 的根因 |
| 全仓 `ti-*` 引用类名数 | **28** |
| 子集 CSS 提供条目 | **18**（PERF-ICON-01 已把不存在的 `ti-brand-ai` 修为 `ti-ai`） |
| `public/fonts/` 现状 | woff2 **4,272 B** + woff **4,884 B** = **9,156 B** |
| 全量字体对照 | woff2 **825,116 B** + woff **1,166,196 B** = **1,991,312 B** |
| 硬上限 / 预警线 / ratchet | **2,097,152** / **1,950,000** / deadline **2026-12-15** |
| workflow `paths` 缺口 | push 与 pull_request 两处均缺 `frontend/public/**`、`frontend/index.html` |
| 未引用大图合计 | **5,535,506 B**（7 张） |
| `build-optimize.js` 内联预算位置 | **354–360 行**附近（javascript 500KB / stylesheet 100KB / images 1MB / fonts 200KB / total 3MB），不参与 CI、不 exit 1 |

## 二、任务图

```
t_94a2d5a9 (pm, 口径清单)
   └── t_003cead3 (designer, 视觉方案)
          └── t_177ad8e3 (frontend, 登录页图标实现) ──┐
t_699f597b (frontend, 监控盲区修补) ────────────────┤
   └── t_44d9193b (orchestrator, 合 develop A+B) ────┴── t_26b90adf (qa, 回归验收)

并行独立（C 项，不阻塞 A+B）：
t_3a0e1464 (BUNDLE-02) ┐
t_4e291cac (BUDGET-ALIGN)┼── t_8e352e97 (orchestrator, 合 develop C)
t_5ed0c79e (PURGE-IMG)  ┘
```

## 三、已建 worktree（编排方创建，起点均为 develop tip `8384cca3`）

| worktree | 分支 |
|---|---|
| `/Volumes/software/new-code/autograph-fix-login-icons` | `feat/perf-login-icons-20261107` |
| `/Volumes/software/new-code/autograph-fix-monitor` | `feat/perf-monitor-gate-20261107` |
| `/Volumes/software/new-code/autograph-bundle02` | `feat/perf-bundle-02-20261107` |
| `/Volumes/software/new-code/autograph-budget-align` | `feat/perf-budget-align-20261107` |
| `/Volumes/software/new-code/autograph-purge-img` | `feat/perf-purge-unused-img-20261107` |

## 四、边界（写入全部卡）

- 不建 / 不推 `release` 分支；不合 `main`；不改 Railway 面板；不碰 `.env*`；不臆造 P3 四项外部信息
- 不重开 PERF-IMG-01 / PERF-ICON-01（除非回归）
- 每张实现卡强制：构建/类型/单测数值 + **变异验证有鉴别力** + 真实 CI run id
- 禁止 `git add .` / `git commit -a` / `git commit --amend` 夹带他人在途文件

## 五、回执

`/Users/yuanqingsong/.hermes/shared/handoff/from-lingxiao/receipt-20261107-perf-monitor-login-icons.md`（首轮派单回执；终态覆盖更新）
