# 第三轮残留项 · 合并与部署记录

## 部署时间线

| 时刻 (CST) | 事件 |
|---|---|
| 2026-12-06 17:02–17:25 | 5 张开发卡并行执行完毕（backend ×2 / frontend ×3） |
| 2026-12-06 17:14 | N5-2 交付（⚠️ 改动**未提交到分支**，仅在工作区 —— orchestrator 发现后手动补提交 `1171068a`） |
| 2026-12-06 18:46 | 5 张卡全部合并进 `develop`，0 冲突 |
| 2026-12-06 18:44 | 前端全量回归 **638 passed / 0 failed / 3 skipped**（基线 622，+16） |
| 2026-12-06 18:44 | 后端全量回归（干净 detached worktree `verify-r3`）**1724 passed / 9 failed**（9 个全是既有 `test_pgwrite_*` 环境问题，与基线完全一致） |
| 2026-12-06 18:46 | `npm run typecheck`（主仓兜底）exit 0 —— 补上 N5-2 worker 因 worktree 缺 `node_modules` 未跑通的 typecheck |
| 2026-12-06 18:46:30 | backend 镜像重建 |
| 2026-12-06 18:46:44 | frontend 镜像重建 |
| 2026-12-06 18:49 | QA 线上独立复验开工（卡 `t_cf14a867`） |

**合并时刻 18:46 < 镜像重建 18:46:30/18:46:44 ⇒ 取数纪律满足。**

## 合并的 commit

| 卡 | commit | 内容 |
|---|---|---|
| N5-2 | `1171068a` | 冻结内容重复的问题集不再 500，改 409 + 可读中文提示 |
| OBS-1b | `27f8b94a` + `004991da` | SMTP 透传机器门禁（含变异验证）+ 本地真实投递验证脚本 |
| R1-1b | `8c50de9d` | 爬虫测试结果弹窗展示数据来源与抓取时间 |
| N3+N6 | `f55e4384` | 设置页供应商加载与仪表盘成本加载的误报闪现修复 |
| OBS-3b | `ed81e550` | 对象存储 disabled 文案「未配置」→「未启用」（顶底同源） |

合并 commit：`79a96e8e` / `58d0c61a` / `ff7fcbd8` / `dbc6c359` / `53cda987`
最终 `develop` HEAD：**`53cda987`**

---

## orchestrator 独立复核（不只看开发报告）

### N5-2 · 线上实测冻结冲突
容器内直调 service 层（绕过 UI，直击 500 根因位置）：
```
$ docker --context orbstack exec -w /app/backend autograph-test-backend python -c "
  svc = GEOQuestionService(db_manager.get_session())
  svc.freeze_question_set(34, 7)   # id=7 = QA复验-问题集2，内容与 id=3 完全相同
"
日志：问题集冻结命中内容哈希唯一约束：set_id=7 user_id=34 set_hash=7ea2354087f6…
抛出：OK => QuestionSetHashConflictError: 当前 Campaign 下已存在内容完全相同的问题集，请修改问题内容或删除已有问题集
```
⇒ **不再 500**，转业务异常。路由层映射已核对（`git show 1171068a`）：
```python
except QuestionSetHashConflictError as exc:
    # 必须是 GEOStateError 子类，但必须先于父类捕获，否则错误码会被通用分支盖掉
    return error(409, str(exc), GEOErrorCode.QUESTION_SET_HASH_CONFLICT)
```
错误码 `GEO_QUESTION_SET_HASH_CONFLICT`（409）已加入 `backend/schemas/geo_trusted.py`。

**红线核对**：冻结失败后 DB 状态 —— id=3 `frozen` / id=7 `draft`，⛔ 两个 `QA复验-` 问题集都完好，id=7 未被删、未被改。

### R1-1b · 线上 bundle 核对
```
$ docker --context orbstack exec autograph-test-frontend sh -c 'grep -rl ... /usr/share/nginx/html/js/'
/usr/share/nginx/html/js/settings-BZX21X7F.js   ← 含「降级数据」「抓取时间」「5 分钟内复用缓存」
```

### OBS-3b · 线上 bundle 核对
```
/usr/share/nginx/html/js/Dashboard-BaZEdKlv.js    ← 含「未启用」
```

### N3/N6 · 线上 bundle 核对
```
settings-BZX21X7F.js:     加载供应商失败（组件已卸载，静默）   ← 新增卸载守卫分支
CostMonitor-DdpetJ0r.js:  加载成本数据失败（组件已卸载，静默） ← 同上
data-collection-BMOLtYRT.js: isSessionExpiredError            ← 401 分类逻辑
```
⇒ 真错误分支保留（`加载供应商失败` / `加载成本数据失败` 原文仍在 bundle 中，⛔ 未被整体静默）。

---

## 线上环境清理确认

OBS-1 验证期间临时注入的 SMTP 变量已在正式部署时清掉：
```
$ docker --context orbstack exec autograph-test-backend sh -c 'echo $SMTP_HOST $SMTP_FROM'
SMTP_HOST=[]  SMTP_FROM=[]     ← 回到「未配置」状态
```
- 本地 SMTP sink 进程已 kill、`/tmp/smtp-sink` 已删除
- `deploy/docker/.env.test` 与验证前备份 `diff` 零差异
- 线上 `SMTP_HOST` 为空 ⇒ OBS-1 保持「等用户配凭据」状态（⛔ 不是静默假成功）

---

## 未解决项（需要用户动手）

1. **OBS-1 公网投递**：线上 `SMTP_HOST` 为空 ⇒ 重置邮件无法外发。
   需在 `deploy/docker/.env.test` 配 `SMTP_HOST` / `SMTP_PORT` / `SMTP_USERNAME` / `SMTP_PASSWORD` / `SMTP_FROM` / `SMTP_USE_TLS` / `PASSWORD_RESET_FRONTEND_BASE`（⛔ 凭据不要发在聊天里，直接写文件）。
   ⛔ 部署通道已补齐（`39a6ff39`），配了即生效。真实投递链路已用本地 SMTP sink 验证通过（见 `OBS-1-delivery-verification.md`）。
2. **Daniel 设新密码**：人工步骤，QA 只做到打开重置页为止。

## 已知遗留

- 后端 9 个 `test_pgwrite_*` 失败为**既有环境问题**（PG 直连配置），非本轮引入。
- OBS-3b worker 报告：前端全量偶发 1 个 flaky 失败（`lazyView` / `dataCollectionRoute`，两次运行文件不一致，单独跑均通过，`git stash` 验证基线同样失败）—— 属既有 flaky，⛔ 与本轮文案改动无关，已记录建议后续单独立卡。
