# SEC-2 · 后端注册接口补服务端空值 + 密码强度校验 — 交接报告

> 任务卡：`t_f6917a9e` · 执行：@backend · 日期：2026-12-06
> 改动分支：`wt/t_f6917a9e`（基于 develop `0f4b709d`，线上基线 `7fd0fc50`）

---

## 一、结论速览

| 项 | 结果 |
|---|---|
| 服务端空值校验（用户名/邮箱/密码/确认密码） | ✅ 已补 |
| 邮箱格式校验（服务端） | ✅ 已补（宽口径，见 §2） |
| 密码强度校验（最小 6 位 + 拒纯数字） | ✅ 已补（纯数字规则见 §3 口径说明） |
| 任意非法请求 → 不新增 users 行 | ✅ 校验先于 DB 写入 |
| 既有链路回归（正常注册/重复用户名/重复邮箱/两次不一致） | ✅ 不回退 |
| 密码哈希路径（bcrypt + SHA-256 兼容） | ✅ 未触碰（红线遵守） |
| 新增测试 | ✅ 35 用例全绿 |
| 变异验证 | ✅ 7 项校验逐一移除均变红（§4） |
| 登录链路（三个 QA 账号） | ✅ 未改 login 路由，不受影响 |
| 前端 A1/A4 行为 | ✅ 未改任何前端文件 |

---

## 二、改动摘要（判据来源）

**唯一口径基准**：`frontend/src/utils/auth-feedback.ts` 的 `REGISTER_RULES`。前端注册弹窗实际只要求：
- 四字段必填（required）
- 邮箱 `type:'email'`
- 密码长度 ≥ `PASSWORD_MIN_LENGTH = 6`

前端**没有**「必须含字母+数字」这类字符组合要求。服务端规则即按此基准设计，并只增**一处**「有理由」的收紧（见 §3）。

### 涉及路径
- `backend/routers/auth.py` — 新增校验常量与 `validate_registration_payload()`；`register()` 路由在校验通过后才触碰 DB。
- `backend/tests/integration/test_auth_register_validation.py` — 新增（35 用例）。

### 新增校验点与判据
| 校验 | 错误文案（400） | 判据来源 |
|---|---|---|
| 空用户名（空串/纯空白/全角空格） | `用户名不能为空` | 前端 `required:true` + 「请输入用户名」 |
| 空邮箱 | `邮箱不能为空` | 前端 `required:true` |
| 邮箱格式（宽松：`x@y.z`） | `邮箱格式不正确` | 前端 `type:'email'` + 「邮箱格式不正确」 |
| 空密码 / 空确认密码 | `密码不能为空` / `确认密码不能为空` | 前端 `required:true` |
| 密码 < 6 字符 | `密码至少 6 个字符` | 前端 `min: PASSWORD_MIN_LENGTH`，文案逐字对齐 |
| 纯数字口令 | `密码强度不足：不能为纯数字，请包含字母或其他字符` | 卡片验收标准 #4 点名「纯数字 6 位」⇒ 见 §3 |
| 两次密码不一致 | `两次输入的密码不一致` | 既有逻辑，迁移进 `validate_registration_payload` |

> 显式传 `None` 时因 `UserRegister` 字段是裸 `str`，Pydantic 先拦成 **422**（同样满足验收「400/422」）；空串/空白才走我们的 400。

---

## 三、⚠️ 需 orchestrator 知悉的口径差异（非阻塞）

**纯数字口令规则比前端更严。**
- 前端：仅校验长度 ≥ 6，故 `123456` 在前端能过。
- 服务端：`PASSWORD_REQUIRE_MIXED = True` 会把 `123456` 拒掉（400「不能为纯数字」）。

**为什么这么设计**：验收标准 #4 逐字点名「`123`、`abc`、纯数字 6 位等」必须被拒——这是**有理由**的收紧（纯数字是公认最弱口令形态），不违反 #9「不得**无理由**更严苛」。

**已做的风险隔离**：该规则收敛在 `_password_is_weak()` 单函数 + `PASSWORD_REQUIRE_MIXED` 单开关，orchestrator 若裁决回退，改一行（`PASSWORD_REQUIRE_MIXED = False`）即可整体失效，其余校验不受影响。

**若 orchestrator 认为应严格对齐前端（连 `123456` 也放行）**：把开关置 False，但需同时修改验收标准 #4——二者不可兼得，请裁决。

> 补充：`abc`（纯字母 3 位）被拒是因为 < 6 长度，与「字符组合」无关，与前端一致。

---

## 四、变异验证（证明用例有鉴别力，非空跑绿）

方法：在干净 detached worktree 中，把每条校验单独移除/放宽，确认新增套件**必须变红**；全部恢复后回归全绿。

| 变异 | 移除的校验 | 结果 |
|---|---|---|
| baseline | 无 | 35 passed ✅ |
| M1 | 去掉空用户名校验 | **4 failed** ❌（鉴别力有效） |
| M2 | 去掉空邮箱校验 | **2 failed** ❌ |
| M3 | 去掉空密码校验 | **2 failed** ❌ |
| M4 | 去掉空确认密码校验 | **2 failed** ❌ |
| M5 | 去掉最小长度校验 | **3 failed** ❌ |
| M6 | 去掉纯数字弱口令校验 | **4 failed** ❌ |
| M7 | 去掉邮箱格式校验 | **2 failed** ❌ |
| RESTORED | 全部恢复 | 35 passed ✅ |

7/7 校验均有鉴别力：任一被去掉，套件立即变红，证明测试不是「空跑绿」。

---

## 五、测试清单（`test_auth_register_validation.py`，35 用例）

- **空值类 `TestSec2BlankValues`**：空用户名（`""`/`"   "`/全角/None）、空邮箱、空密码、空确认密码、邮箱格式非法（`plainaddress`/`a@b`/含空格）。
- **弱密码类 `TestSec2WeakPasswords`**：`123`/`abc`/`123456`/`000000`/`1111111111`（≥3 种弱形态）；文案对齐「密码至少 6 个字符」；合法账号+仅弱密码 ⇒ 错误**只**指向密码字段、不误报用户名/邮箱。
- **DB 不新增行 `TestSec2NoRowCreated`**（真实库计数）：空用户名/空邮箱/弱密码请求前后 `COUNT(*)` 不变。
- **回归类 `TestSec2Regression`**：正常注册仍 200 返 token；重复用户名→「用户名已存在」；重复邮箱→「邮箱已被注册」；两次不一致→「两次输入的密码不一致」。
- **纯函数单测 `TestSec2ValidatorUnit`**：直调 `validate_registration_payload`，锁定各分支；含边界用例（恰好 6 位且非纯数字 ⇒ 放行，不误伤前端能过的请求）。
- 所有探测账号用 `sec2_` 前缀并在 `finally` 自清理，绝不动 `autograph-qa-*` / `qa-r2-verify-*` / `QA复验-` 数据。

---

## 六、DB 未新增行的证据

`TestSec2NoRowCreated` 在 session 级真实临时库上，对每个非法请求：
1. 记 `before = SELECT COUNT(*) FROM users`
2. 发请求（空用户名/空邮箱/弱密码 `123`、`123456`）
3. 断言 `COUNT(*) == before`

全部通过（见 §4 baseline 35 passed）。结构上根因更硬：`validate_registration_payload()` 在 `register()` 路由的**任何** `INSERT` 之前执行，非法请求根本走不到建行代码。

---

## 七、如何验证（QA 复跑）

后端（干净 detached worktree，⛔ 勿在主仓直跑）：
```bash
cd /Volumes/software/new-code/autograph.ai
git worktree add --detach .worktrees/verify-sec2 develop
# 拷入本卡改动（未 commit 时）：
cp .worktrees/t_f6917a9e/backend/routers/auth.py .worktrees/verify-sec2/backend/routers/
cp .worktrees/t_f6917a9e/backend/tests/integration/test_auth_register_validation.py \
   .worktrees/verify-sec2/backend/tests/integration/
cd .worktrees/verify-sec2/backend
env -u PYTHONPATH /Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest -q
```

单跑新套件：`... -m pytest tests/integration/test_auth_register_validation.py -q`（预期 35 passed）。

直调 API 复现（须用 `probe-*` 前缀并自行清理）：
- `POST /api/v1/auth/register` 传空字段/弱密码 → 400（`None` 为 422），DB 不增行。
- 合法账号+合法密码 → 200 返 `access_token`。

前端回归（确认 A1/A4 不回退）：`cd frontend && npx vitest run --reporter=dot`（未改前端，预期 622 passed）。

---

## 八、风险 / 未做项

- **未改**任何前端文件；A1/A4 已通过行为不受影响。
- **未改**密码哈希路径（bcrypt + SHA-256 兼容原样）——红线遵守。
- **未改** login 路由，三个 QA 账号登录链路不受影响。
- 纯数字规则比前端严一档（§3），已留单开关，待 orchestrator 裁决（默认保留，因验收 #4 点名要求）。
- 本卡未部署线上（按卡说明，由 orchestrator 统一合并部署）。
- 改动仅 2 文件（`auth.py` + 新测试），未 `git add .`/`-a`/amend。
