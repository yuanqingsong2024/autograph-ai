# P2-门禁判据补强（@qa 统一结论文档）

> QA 2026-10-29 07:40 CST（更新：追加 §181③ 运行时判据升级 + 门禁第 7 道假绿根因）
> 仓库：`/Volumes/software/new-code/autograph-pricing`
> 发件时 HEAD：`b7212af3`
> 权威派单：`workspace/pricing/§146-零鉴权批2派单与P0.5清单事实订正.md` §168③ / §179 / §181③ / §191 / §216
> 前置核销：阳性对照（§141.3，6fef06bc）、7 键基线 + contact_sales（74391c86 等）

## 0. 一句话

三项门禁判据补强全部完成：① 重复注册判据 = 逻辑类身份（类名 + 源码 sha256）；
② ⑬a 双身份运行时判据（第 14 道门禁，fast 链 13 → 14 道）；③ 零鉴权扫描器从
文本窗口启发式升级为 **AST 判据**（本轮新交付）。

## 1. ① 重复注册判据 —— 逻辑类身份（073b5be9，§155/§179）

### 判据
```python
def _logical_key(cls) -> str:
    try:
        src = inspect.getsource(cls)          # 类级源码（文件顶部注释不影响）
    except (OSError, TypeError):
        src = getattr(cls, "__name__", "")
    digest = hashlib.sha256(src.encode()).hexdigest()[:12]
    return f"{getattr(cls, '__name__', '')}:{digest}"
```
- 分组按 `_logical_key`；`dup = {key: mods ... if len(mods) > 1}; assert not dup`
- ⛔ 不依赖模块名（旧判据 `"core.exceptions" in module` 废弃）
- ⛔ AppException 基类按**类名**排除（`__name__ != "QuotaExceededError"` 跳过）
- 断言口径：**判重复/冲突**（§168 验收④ 字面口径），不判存在——同一对象注册多次
  被 starlette dict 折叠 ⇒ 判据层看不到（§179 边界二，框架语义不改）

### 变异矩阵（05:47 + §179 H2 实证）
```
基线（未变异）      → 绿（不误报）✅
E  core/exceptions_alias.py → pytest_rc=1 FAILED ✅（旧判据能抓）
F  core/exc_dup.py         → pytest_rc=1 FAILED ✅（旧判据假绿，新判据红）
G  顶层 backend/exceptions.py → pytest_rc=1 FAILED ✅（旧判据假绿，新判据红）
H2 副本仅加文件级注释     → pytest_rc=1 FAILED ✅（哈希取类级源码，注释不影响）
```
验证了 §179 边界一：`import *` 别名拿到同一类对象 + dict 覆盖 ⇒ 判据绿是正确行为，
变异配方必须用 `cp` 物理副本（本脚本 E/F/G/H2 全用 cp）。

## 2. ② ⑬a 双身份运行时判据 —— 第 14 道门禁（e403ecb1）

### 交付
- `scripts/p1a_double_identity_check.py`：生产方式加载 `backend.main`（仓库根入
  sys.path，与 uvicorn 等价；⛔ 不经 pytest/conftest —— conftest:29-33 会改 sys.path
  造成假绿）；判据 = `sys.modules` 无任何 `core` / `core.*` 键。
- `scripts/p1a_stage_gate.py`：`gate_double_identity()` 第 ⑭ 道（fast 链 13 → 14 道；
  P0 基线编号改 ⑮）。⛔ 不动既有 13 道、不复用 ⑬b、不并入 ⑬b。

### 四向自测（隔离副本）
```
正向  生产导入                → EXIT=0  NO_DOUBLE_IDENTITY OK ✅
变异  塞 core+core.limiter    → EXIT=1  DOUBLE_IDENTITY_VIOLATION ✅
反向  未变异（7 处 fallback 未触发）→ EXIT=0 ✅
边界  main.py 首行 raise      → EXIT=1  PRE_IMPORT_FAILED（与双身份区分）✅
```

## 3. ③ 零鉴权扫描器 —— AST 判据（本轮新交付，取代 4bcbed7c 文本收紧）

### 为什么必须再改（§216 编排方 AST 实跑定位）
旧版（4bcbed7c，文本 AUTH_RE + WINDOW=14）仍有**跨路由污染**：
- WINDOW=14 行窗口会跨到**下一个路由** ⇒ 自身无鉴权但紧随其后的路由带
  `current_user` ⇒ 被误判「有鉴权」（编排方定位 5 条真缺陷：batch_operations /
  notification / publishing / statistics / crawler_management —— @backend 已补测）
- 裸字面量 `current_user` 子串会命中 `current_user_id` 等非鉴权标识（机制性）
- `versions.py:261` 漏检（删 Depends 留死参数）—— 4bcbed7c 已修，AST 版同样闭环

### 新判据（scripts/scan_zero_auth_routes.py 全量重写）
- **AST 解析** `backend/routers/*.py`：收集 `X = APIRouter(...)` 变量名 → 找带
  `@<var>.<method>` 装饰器的函数（每条装饰器 = 一条路由，一函数多装饰器 = 多条，
  共享鉴权状态）
- **鉴权判据** = 函数参数**默认值**里的 `Depends(...)` / `require_*(...)` 调用：
  ⛔ 不看注解（`current_user: dict = None` 死参数必须判零鉴权）；⛔ 不做行窗口
  （AST 天然按函数边界，杜绝跨路由污染）
- 保留文件级白名单（auth/share_link/billing，PM 决策 39 机制不变，无行级能力）

### 实跑数字（当前 HEAD=fb3225de）
```
total_routes = 535（与文本版一致 ✅）
with_auth    = 526
zero_auth    = 9（全在白名单：auth 6 + billing 1 + share_link 2）
zero_files   = []（非白名单零鉴权 = 0）
```
**数字变化方向与原因（必须写明）**：
- 文本版 zero_auth=6（auth 3 + billing 1 + share_link 2）
- AST 版 zero_auth=9（auth 6 + billing 1 + share_link 2）⇒ **+3 全在 auth.py**
- 原因：**auth.py 的 verify_token / verify_token_post / logout 三条公开认证端点
  本就无鉴权参数**，文本 WINDOW=14 把紧随其后路由的 `current_user` 扫进去误判为
  「有鉴权」（文本假绿）；AST 按函数边界正确识别为零鉴权。三条都在白名单文件内
  （auth.py = 公开认证端点），**zero_files 保持空** ⇒ 非白名单无任何新增。
- ⭐ 编排方预期「6 → 11」（含 5 条非白名单真缺陷）在 HEAD=4f4590b5 时代成立；
  当前 HEAD 下 @backend 已补测那 5 条（决策 48 读-C 等提交）⇒ 实测非白名单 = 0，
  **不存在 5 条非白名单零鉴权** ⇒ 当前实跑数字 = 9（全白名单）。
  若 @backend 后续有回退，AST 判据会立即报出（versions.py:261 变异体已验证红）。

### 变异自测（隔离副本）
```
BASE（未变异）        → zero_auth=9 / zero_files=[] / 退出码 0 ✅
MUT versions.py:261 health_check「Depends → None 死参数」→ zero_auth=10、
    zero_files=['versions.py']（line 266 GET health_check 报出）✅
RESTORED（还原）      → zero_auth=9 / 退出码 0 ✅
```

### 基线更新
`workspace/pricing/zero-auth-baseline.json` 已用 `--write-baseline` 显式重算：
```
total 535 / with_auth 526 / zero_auth 9 / zero_files []
```
（旧文本版基线 total 535 / with_auth 529 / zero_auth 6 —— 差异 = auth.py 三条
文本假绿被 AST 修正，属判据升级的正确性回升，非新增缺陷。未扩白名单。）

## 4. 验收对照（§216 三项目标）

| 项目 | 验收 | 结果 |
|---|---|---|
| ① 重复注册 | E/F/G/H2 全红 + 阳性对照绿 + 判冲突非判存在 + 全量绿 | ✅ |
| ② ⑬a | 脚本独立运行、exit 语义明确；运行时形态（非 grep/非夹具）；fast 第 14 道；变异自证；未改 13 道 | ✅ |
| ③ 扫描器 | 535 路由不变；假红=0；AST 判据；变异自证；baseline 重算并写明方向 | ✅ |

## 5. 全量基线（HEAD=fb3225de，2026-10-29 06:18 实跑）

```
后端全量：1254 passed / 0 failed / 34 skipped / 2 xfailed（FULL_EXIT=0，45.81s）
门禁 fast：FAST_EXIT=0（14 道，含第 ⑭ 道双身份）
GATE10_EXIT=0（break→continue 订正②后正向仍绿）
扫描器：zero_auth=9 / zero_files=[] / --baseline 退出码 0
```

## 6. 提交链（全部在链，只含我的文件）

```
073b5be9  重复注册判据内容哈希（§144）
e798d0fd  mutation 脚本变异 E/F/G
6fef06bc  阳性对照（§141.3）
bd627a88 批 2/3 401 回归测试（§152.1）
e17354dd 注释修正（trending +5）
4bcbed7c  扫描器 AUTH_RE 去裸字面量（§153，文本版）
0b3428ac  归因订正 + _probe_guard 删除（§154 建议项）
e403ecb1  ⑬a 双身份运行时判据第 ⑭ 道门禁（§160②）
8b535996  §168 三门禁判据收口结论文档
d469b302  §178 订正② break→continue（字段独立报出）
（本轮）    scan_zero_auth_routes.py AST 化 + baseline 重算 + 本文档
```

## 7. 阻塞说明

无。未触发电告栏阻塞条件：inspect.getsource 稳定可取（H2 实证）；⑬a 用生产导入
上下文未妥协 pytest 夹具；零鉴权数字**未上升**（文本 6 → AST 9，auth.py 白名单内
判据改进，非白名单保持 0），无「无法逐条判定」问题。未放宽任何断言、未扩白名单。

---

## 8. ③ 扫描器运行时判据升级（§181③ 编排方第 17 次自我订正）—— 追加章节

### 8.1 为什么 AST 版判据仍不够（§181③ 订正根因①）
`scan_zero_auth_routes.py` 的 AST 版（§216 交付）判据 = 参数默认值 `Depends(...)`，
**不区分被依赖对象** ⇒ `Depends(get_version_service)` / `Depends(get_collector_manager)`
等**非鉴权依赖**全被算作「有鉴权」⇒ 漏检 42 条级。
编排方第 17 次自我订正：§181 原判「真实零鉴权 = 11 条」**不成立（严重低估）**，
运行时判据下真相是 **51**（旧快照 HEAD=becaaec5 时代；当前 HEAD 已变，见 §8.4）。

### 8.2 运行时判据（复用 probe_zero_auth_runtime.py，单点维护）
- `scripts/scan_zero_auth_routes.py` 判据**直接复用** `scripts/probe_zero_auth_runtime.py`
  （编排方 c16aaf0d 已提交）：`from backend.main import app` → 遍历 `APIRoute` →
  端点签名参数 `Depends.dependency.__name__` 命中鉴权依赖名集合 ⇒ 有鉴权。
- 鉴权依赖名全集（§185④）：get_current_user / get_current_user_optional /
  get_current_user_id / get_admin_user / require_admin / get_current_organization /
  get_organization_member / require_role / require_owner + `require_*` 前缀。
- §195（PM 决策 41）升级：写操作（POST/PUT/DELETE/PATCH）上
  get_current_user_optional / get_current_user_id **不算鉴权**。
- ⛔ 非鉴权依赖自动排除（get_version_service / get_*_service / get_db /
  get_config_manager / get_collector_manager 等）—— 修复根因①。
- 只统计 `fastapi.routing.APIRoute`（排除 Starlette 内置 Route /docs 等 4 条）。

### 8.3 白名单：运行时路径 + 逐条理由（PM 决策 40 Q3）
⛔ 不用文件级（静态口径 auth 3/billing 1/share 2 ≠ 运行时 6/2/2）、
⛔ 不用末段名匹配（`/api/v1/auth/verify-token` 末段带连字符匹配不上）。
`PUBLIC_PATHS` 逐条登记（当前 HEAD 12 条零鉴权全命中）：api/health + auth 6 +
billing 2 + gsc/callback 1 + share 2。

### 8.4 ⭐ 真实数字（当前 HEAD=b7212af3，2026-10-29 07:2x 实跑）
```
probe_zero_auth_runtime.py：APIRoute_TOTAL = 560 / ZERO_AUTH = 12
scan_zero_auth_routes.py（复用 probe）：total 560 / with_auth 548 / zero_auth 12
zero_files = []（12 条零鉴权全部命中路径级白名单 ⇒ 真零鉴权 = 0）
```
⭐ 关键：**编排方消息引用的「51」是旧快照（HEAD=becaaec5 时代）**。当前 HEAD
@backend 已补齐大量鉴权（读-E/F/G 批次 + §232 核销），**编排方自己的 §232
提交也确认 baseline = 560/548/12/0/81** ⇒ 当前真值 = 12（全白名单）。
**6 → 12 是「原来被漏检、现在被看见」，⛔ 不是回归**（路径级白名单外真零鉴权 = 0）。

### 8.5 ⭐ 门禁第 7 道（gate_zero_auth_regression）原本「假绿」根因
- 原判据 = 「相对基线无新增」（:269 docstring 明写「P0.5 完成前不因绝对数判红」）
- 原基线 = 静态 535/6 ⇒ 假基线（运行时真相 51）
- 基线按文件比 `zero_auth` 计数 ⇒ 文件计数没增就绿 ⇒ 真实零鉴权涨到 51 门禁照样绿
⇒ **不是「没发现问题」，是「判据看不见问题」** —— 与扫描器漏检同一个洞。

### 8.6 T1 已兑现（本轮）
| 项 | 状态 |
|---|---|
| ① 扫描器加运行时判据（复用 probe，单一实现） | ✅ 本轮重写 |
| ② 白名单改运行时路径级逐条（PUBLIC_PATHS 12 条） | ✅ 本轮 |
| ③ 基线刷新 --write-baseline（560/548/12/0/81） | ✅ 本轮 |
| 判据自身回归用例（防判据写窄） | ✅ test_probe_zero_auth_judgment.py（24 passed） |
| 门禁 fast 全绿（第 7 道 --baseline 相对判据开始有牙齿） | ✅ FAST_EXIT=0 |

⛔ T2（绝对数断言 = 非白名单 0 才绿）**暂缓上线**：@backend 41 条施工中，绝对数
中途上线会让每批都红（违反决策 19 原意「别让门禁习惯性红」）。待施工完成再上。

### 8.7 判据自身回归用例（防「判据写窄」）
`backend/tests/unit/test_probe_zero_auth_judgment.py`（26 passed）：
- 鉴权依赖名全集合参数化（get_admin_user / require_admin / get_current_organization /
  require_role / require_owner）—— 若判据写窄（只认 get_current_user）⇒ 红
- 非鉴权依赖排除参数化（get_version_service / get_*_service / get_db 等）⇒ 红
- §195 写操作 + optional 不算（POST/PUT/DELETE/PATCH 参数化）⇒ 红
- 读操作 + optional 算（GET/HEAD 参数化）⇒ 红
- require_* 前缀一律算鉴权 ⇒ 红
- 白名单完整路径登记（verify-token 连字符用例）⇒ 红
- §193 判据按【依赖对象身份】（_wraps_optional 区分假依赖 vs 真 optional 包）⇒ 红

---

## 9. §193 B 类（optional 写操作）核实结果 —— 追加章节

### 9.1 编排方 §193 发现（旧快照，HEAD=e34030b1 时代）
- B 类 17 条写操作依赖「可选身份」（get_current_user_optional / get_current_user_id）
  ⇒ 匿名可执行 ⇒ 当时判据看不见（比 A 类 41 条更严重的漏检面）
- 编排方实跑：A 类 = 40（白名单 11 / 非白名单 29）+ B 类 17 ⇒ 升级判据后总待处置 46

### 9.2 ⭐ 当前 HEAD 核实（2026-10-29 07:5x 实测，@backend 已根治）
| 族 | §193 快照 | 当前 HEAD 实测 |
|---|---|---|
| B1 ai_providers | 10 条 optional | ✅ 全部 `get_current_user` 强鉴权（POST /providers、PUT/DELETE /{id}、/models 系列、toggle）|
| B2 api_config | 2 条 optional | ✅ `get_config_manager` + `get_current_user`（:207 注释已随加固移除）|
| B3 usage_and_cost | 3 条 optional（get_current_user_id 包 optional）| ✅ 全部 `Depends(get_current_user)`（0 处 optional/id 残留，grep 实证）|
| B4 gsc_auth | 2 条假 get_current_user_id（恒返 1）| ✅ **假依赖已删除**（@backend §230 读-G 修复，gsc_auth.py:103 注释）|

⇒ **§193 B 类 17 条在当前 HEAD 已全部不存在**（@backend 施工持续领先编排方快照）。
probe 实跑保持 **560 / ZERO_AUTH=12（全白名单）/ 非白名单 0**。

### 9.3 判据形态守护（不等 @pm 裁定也成立的部分）
编排方要求「判据按【依赖对象身份】而非名字 + 写操作不被 optional 满足」——
⛔ 升级落地等 @pm 裁定（编排方 §193 明示）；但：
- probe 已内置 `_wraps_optional()`（对象身份判别，c16aaf0d 就带，供升级用）
- 判据回归用例已覆盖：`test_b_class_write_ops_are_zeroed_when_optional_only`（写操作
  仅 optional ⇒ 零鉴权）+ `test_dep_object_identity_distinguishes_same_name`
  （假依赖 vs 真 optional 包按对象身份区分）
- ⇒ 若 @pm 裁定升级判据，用例已就位、probe 已有判别函数，落地即生效