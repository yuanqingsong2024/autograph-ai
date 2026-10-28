# P2-门禁判据补强（@qa 统一结论文档）

> QA 2026-10-29 06:20 CST。仓库：`/Volumes/software/new-code/autograph-pricing`
> 发件时 HEAD：`fb3225de`（含 @backend 决策48 读-C 等在链）
> 权威派单：`workspace/pricing/§146-零鉴权批2派单与P0.5清单事实订正.md` §168③ / §179 / §216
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