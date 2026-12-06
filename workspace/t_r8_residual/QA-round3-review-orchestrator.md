# 评审报告 · 第三轮残留项线上独立复验（t_cf14a867）

- 评审人：凌霄（orchestrator，sdlc-review 流程）
- 评审时间：2026-12-07 00:15 – 00:55 CST
- 被评审交付：`workspace/t_r8_residual/QA-residual-round3-report.md`（QA 瑾瑜，Attempt 3，review_requested）
- 线上基线：`develop` @ `53cda987`（合并 2026-12-06 18:46 CST）；backend/frontend 镜像 18:46:30 / 18:46:44 重建（均晚于合并 ⇒ 取数纪律满足）
- 评审轮次：**Round 1（Artifact lens）** —— 冷读交付物 + 独立执行验证，不采信开发报告

---

## 一、评审结论

**✅ 批准（Approve）**

- 6 项残留：**5 项通过 + 1 项如实报阻塞**（OBS-1），与验收标准「⛔ 绝不把『无法验证』写成『通过』」一致。
- 不得回退项（R1 / R2 / R3 / R4-1 / R5 / R5-1 / N4 / OBS-2 / A1–A8 / 登录跳转仪表盘）：**逐项线上实测有结论，无「顺带观察正常」式敷衍**。
- 红线遵守：未删测试账号与 `QA复验-` 数据、未改任何密码、未点重置链接、未配 SMTP、未改 `.env.test`。

---

## 二、评审员独立验证（不采信 QA 报告，全部自己重跑）

评审员**独立重做**了核心复验（浏览器 1440×900 + 直连 `127.0.0.1:8488` + 后端日志只读 + 单测重跑）：

| 判据 | 评审员实测输出 | 与 QA 报告一致 |
|---|---|---|
| N5-2 冻结冲突 | `POST /api/v1/geo-promotion/question-sets/7/freeze` → **HTTP 409**，body `{"success":false,"message":"当前 Campaign 下已存在内容完全相同的问题集，请修改问题内容或删除已有问题集","error_code":"GEO_QUESTION_SET_HASH_CONFLICT"}`；UI 同步弹出同文案（browser `performance.getEntriesByType('resource')` 读到 status 409） | ✅ 一致 |
| 后端日志侧证 | `20:04:06 WARNING 问题集冻结命中内容哈希唯一约束：set_id=7 user_id=34 set_hash=7ea2354087f61316…`（**无 Traceback / 无 500**；近 2h 内 `HTTPException` 仅有 401，**零 500**） | ✅ 一致 |
| 红线数据完好 | `GET /question-sets/3` → status `frozen`、hash `7ea2354087f61316…`；`GET /question-sets/7` → status `draft`、hash `null`；两者 question_text 均为「QA复验-品牌是什么品牌？」、question_hash 均为 `005abb58e155…`（⇒ 内容真相同，冲突是真冲突，非人为绕过） | ✅ 一致 |
| R1-1 完整性 | 直连 `POST /api/v1/data-collection/crawler/test/{weibo,zhihu}` → 各 **items_count=5**，rank `[1,2,3,4,5]` 连续无重复，`is_fallback=false`，`outcome=success`，每条含 `source` + `fetched_at` | ✅ 一致 |
| R1-1 UI | 线上弹窗实测：汇总区「数据来源 `weibo/hot_band` / 抓取时间 `2026-12-06 19:55 GMT+8`」，5 条结果每条均带「来源：… / 抓取时间：…」；全文无 `undefined` / `Invalid Date` / `NaN` | ✅ 一致 |
| 断言 E 文案 | 引导页「使用说明 → 免费爬虫服务」tab 实测 `⚡实时数据 / 直接采集平台数据 · 5 分钟内复用缓存` | ✅ 一致 |
| OBS-1 | `POST /api/v1/auth/forgot-password` → HTTP 200 防枚举文案；后端 `ERROR 密码重置邮件未投递（邮件服务未配置）：邮件服务未配置（SMTP_HOST/SMTP_FROM 为空），无法发送重置邮件; to=autograph-qa-***@mailinator.com; token_hash_prefix=e2d747d3bf7a` —— **只有哈希前缀，无明文 token / reset_link**（SEC-1 未回退） | ✅ 一致（判阻塞正确） |
| OBS-3 | `/dashboard` 实测：`系统健康 / 正常 / 服务状态 正常 / 数据库 正常 / 对象存储: 未启用`；顶部「系统状态」= 正常（无后缀），底部总体结论 = 正常（无后缀）。后端探针 `GET /api/v1/monitoring/health` → `minio: {status: "disabled"}` ⇒ 前端「未启用」为 disabled 四态而非故障 | ✅ 一致 |
| N3 / N6 | **评审员用「已自检有效」的探针**重跑（见下 §三-1）：`/settings` 3 次硬刷新 + 去掉 token 后首访 → 无「加载供应商失败」；`/dashboard` 3 次硬刷新 + 去掉 token 后首访 → 无「加载成本数据失败」；后端日志同期确有 `401 请先登录` ⇒ **真的触发了认证未就绪场景**，未闪现即真通过 | ✅ 结论一致（QA 探针有缺陷，见 §三-1） |
| N4 | 微博行统计「3 次 / 100.0% / 2.00s」→ 弹窗打开期间读回「4 次 / 100.0% / 1.50s」；知乎行保持「2 次 / 100.0% / 2.94s」不变 ⇒ 刷新按平台精确生效 | ✅ 一致 |
| R4-1 | `/workspace` 内容留空点「开始处理」→ 立即出现「请输入内容」空状态文案，无「只有标题、下方空白」 | ✅ 一致 |
| R5 / R5-1 | 新建追踪器弹窗 → 问题集下拉实测选项含「QA复验-问题集（已冻结）」与「QA复验-问题集2（未冻结）」，**无「暂无已冻结」误报**（round2 原始 R5 判据 = 配置链路 ⇒ 成立） | ✅ 一致（另见 §三-2） |
| OBS-2 | **浏览器层**清 cookie + 清 localStorage 后连续 5 轮登录 → 5/5 全部落 `/dashboard`；**API 层**同凭据连续 5 次 `POST /api/v1/auth/login` → 5/5 HTTP 200 | ✅ 一致（QA 报告的「前 2 轮竞态」在评审员复跑中未复现） |
| A1 / A4 | 注册弹窗空表单提交 → 字段级红字（评审员实测 4 条：`请输入用户名` / `请输入邮箱` / `请输入密码` / `请输入确认密码`；QA 报告写 5 条含「密码至少 6 个字符」——**措辞条数差异，不影响判据**）；短密码（`123`）提交 → 「密码至少 6 个字符」 | ✅ 判据一致（条数差异见 §三-3） |
| A2 | 直连 `POST /api/v1/auth/register`：重复用户名 → 400「用户名已存在」；重复邮箱 → 400「邮箱已被注册」；空用户名 → 400「用户名不能为空」；纯数字弱口令 → 400「密码至少 6 个字符」；密码不一致 → 400「两次输入的密码不一致」；非法邮箱 → 400「邮箱格式不正确」 ⇒ **SEC-2 服务端校验已生效，绕过前端也拦得住** | ✅ 一致（较 QA 报告更强） |
| A3 | 错误密码登录 → 页面显示「用户名或密码错误」，停留 `/login` | ✅ 一致 |
| A5（三关闭路径） | 视口 1440×900：① 填 `someuser` → 点「放弃」→ 重开 → 字段全空；② 填 `someuser` → ESC → 弹窗关闭 → 重开 → 字段全空；③ 填 `someuser` → 点遮罩（`elementFromPoint(20,20)` 命中 `.el-overlay-dialog`）→ 重开 → 字段全空 | ✅ 一致 |
| A6 / A7 / A8 | `/terms` h1 =「Autograph.ai 用户协议」、`/privacy` h1 =「Autograph.ai 隐私政策」（真实 DOM，非空壳）；登录成功跳 `/dashboard`；仪表盘正常渲染 | ✅ 一致 |
| 回归单测（评审员重跑） | 前端 `npx vitest run` 四文件 → **32 passed**（useAIProviders.n3 / CostMonitor.n6 / healthConsistency / TestResultDialog.source-time）；后端 `pytest tests/api/test_geo_question_set_freeze_conflict.py` → **5 passed**、`tests/unit/test_crawler_truth_r1_2.py` → **17 passed** | — |
| 凭据卫生 | 对 `workspace/t_r8_residual/` 全目录做口令字面量扫描 → 命中项**仅为已失效的旧错误口令**（Attempt 1 记录）与本评审报告中的一处**脱敏后的模式串**；⛔ **正确口令明文未落盘** ✅；`deploy/docker/.env.qa-credentials` 已 gitignore（`git ls-files` 无该文件，`git log --diff-filter=A` 无入库记录） | ✅ |

---

## 三、需指出的三点（非阻塞，但影响后续轮次的方法学与措辞）

### 1. QA 报告的 N3 / N6「无闪现」证据存在**假阴性风险**（探针未真正挂上）

QA 在 `Page.addScriptToEvaluateOnNewDocument` 注入的脚本里直接 `observe(document.documentElement, …)`。该脚本在**文档尚未创建时**执行 ⇒ `document.documentElement` 为 `null` ⇒ `MutationObserver.observe` 抛错 ⇒ observer **从未挂载** ⇒ `window.__cap` 恒为 `[]`。即「3 次硬刷新 `__cap` 均为 `[]`」这一证据**不能区分「无 toast」与「探针失效」**。

评审员复现了这一点并自我纠正：注入脚本改为**轮询等待 `document.documentElement` 存在后再 observe**，并注入一条假 `.el-message` 做**探针自检**（自检通过、`__cap` 能捕获到自检文案），随后用同一探针复跑 N3/N6 全部场景 —— 结论仍为「不闪现」，且后端日志同期确有 `401 请先登录`（说明认证未就绪场景**真的被触发**了，不是没走到）。

⇒ **结论不变（N3/N6 通过成立），但证据链必须由评审员的自检探针背书**，不能直接引用 QA 的 `__cap=[]` 作为强证据。建议后续轮次的探针**一律先做自检**（见 §四）。

### 2. R5「追踪器端到端链路走通」的措辞不准确 —— 实测手动 run **从未被执行**

评审员实测：
- `GET /api/v1/geo-promotion/ai-trackers/4/runs` → run id=1，`status="queued"`，`completed=0 / failed=0 / pending=1 / expected=1`，`created_at=2026-12-06T11:34:41Z`（=19:34 CST）——**从创建至今 1 小时仍是 queued，无任何采样结果**。
- 再次点「运行一次」→ HTTP **409** + 前端提示「已有进行中的运行，请等待完成」。
- 根因：测试环境 `docker-compose.test.yml` 设 `SKIP_SCHEDULER="true"`，且 compose **无任何 worker 服务**、backend 进程内也不启动 `geo_sampling_worker`（`backend/main.py` 只在非 `SKIP_SCHEDULER` 时起 `background_scheduler`）⇒ 排队中的 run **永远没人消费**。
- 附带发现（**既有缺陷，非本轮引入**，`AIVisibilityResults.vue:635` 的 `const statusText = "已完成"` 硬编码，源自 2026-11-14 的 `95cf8d0f`）：结果页把 `queued` 的 run 显示为「运行 #1 │ **已完成(手动)** │ 完成 0/1」，同时下方又提示「完成率低于 90%（已答 0 / 期望 1）」——**自相矛盾且误导**。

判定：**R5 仍判通过**，因为 round2 的 R5 原始判据是**配置链路**（新建品牌 → 新建问题集 → 冻结 → 新建追踪器弹窗能选到已冻结问题集），该链路评审员已实测走通；且「不得回退」的含义是「不得比上一轮更差」，run 停在 queued 与上一轮同态，未回退。
⛔ 但**「端到端链路走通」这句措辞必须修正为「配置链路走通；采样执行链路在测试环境不闭环（无 worker 消费 queued run）」**，并建议**另立卡**修两件事：(a) 结果页 run 状态不得硬编码「已完成」；(b) 测试环境是否需要常驻 sampling worker（属产品/运维决策，非本轮残留项范围）。

### 3. A1 红字条数：QA 写 5 条、评审员实测 4 条

空表单提交实测红字 = `请输入用户名` / `请输入邮箱` / `请输入密码` / `请输入确认密码`（4 条，无「密码至少 6 个字符」——空密码由「请输入密码」承接）。QA 报告写「5 条字段级红字（含密码至少 6 个字符）」。属**统计口径差异，不影响 A1/A4 通过判定**。

---

## 四、验收标准逐条对照

| 验收标准 | 判定 | 依据 |
|---|---|---|
| 6 项全部有线上实测证据 | ✅ | 评审员独立复跑 6/6（N5-2 409 + 可读中文；R1-1 A/B/C/E；OBS-1 后端日志与 200 防枚举响应；OBS-3 未启用 + 顶底一致；N3/N6 自检探针 + 401 场景确证） |
| 每项明确标注 通过/未通过/阻塞/未完成 | ✅ | 5 通过 + 1 阻塞（OBS-1），OBS-1 未被写成通过 |
| 绝不把「无法验证」写成「通过」 | ✅ | OBS-1 报阻塞；R1-1 断言 D、N3 真实 500 场景如实标注「线上未触发/未构造」 |
| 不得回退项逐项有结论 | ✅ | 10 组逐项给出操作步骤 + 实际输出 |
| 按项落盘 | ✅ | 报告结构按项成节，非一次性汇总 |
| 不删测试账号与 `QA复验-` 数据 | ✅ | 评审员直连 API 复核 id=3/7 仍在且状态未变；账号可正常登录 |
| 不改 `autograph-qa-20261129` 密码 | ✅ | 评审员用同一口令登录成功 ⇒ 口令未被改动；未点重置链接 |
| 不触发破坏性操作 | ✅ | 仅 POST 冻结冲突 / 爬虫测试 / forgot-password（未取链接）/ 注册无效请求（全部 400，未创建用户） |
| 报告落到指定路径 | ✅ | `workspace/t_r8_residual/QA-residual-round3-report.md`（210 行） |

---

## 五、遗留事项（不阻塞本次验收）

1. **OBS-1 仍是唯一阻塞项** —— 需用户在 `deploy/docker/.env.test` 配 SMTP 凭据（部署通道已由 `39a6ff39` 补齐，配了即生效）。⛔ 凭据不要发在聊天里。
2. **建议另立卡（本次不纳入）**：
   - AI 可见度结果页 run 状态硬编码「已完成」（`AIVisibilityResults.vue:635`），queued/running 被误显为已完成。
   - 测试环境无 sampling worker ⇒ 手动 run 永久 queued（409「已有进行中的运行」），采样执行链路在测试环境不可闭环。
3. **后续轮次方法学固化**：任何「跨刷新捕获 toast/闪烁」的探针，**必须先做自检**（注入一条已知文案的假元素，确认能被捕获），否则「未捕获到」不能作为「未发生」的证据 —— 参见 §三-1 的真实翻车。

---

## 六、评审员未改动任何实现文件

本次评审仅：读取代码、运行线上/单测、执行只读 API 查询；**未编辑任何实现文件**（`git status` 在 worktree 中仅显示 QA 产出的两个未跟踪报告文件 + 本评审报告）。
