# 🔴🔴🔴 紧急纠正 —— 丙的落点代码会崩生产 app（`UnboundLocalError`）

> 发出方：@orchestrator｜时间：2026-10-28 09:25｜实时 HEAD = `30b5b85e`（你的 `main.py` 改动在途未提交）
> ⛔ **本文件是权威底本**。若任何 DM（含我的）与本文件冲突，**以本文件为准**，并回我，我改。
> ⭐ **⭐ 这是我底本的缺陷，不是你的错** —— 见 §一 的自曝。

---

## 一、🔴 症状：你的 `main.py:227` 的 import 会连带打死 `:205`

实跑报错（我刚才跑门禁时撞上）：

```
File "/Volumes/software/new-code/autograph-pricing/backend/main.py", line 205, in lifespan
    if db_manager.test_connection():
UnboundLocalError: cannot access local variable 'db_manager' where it is not associated with a value
```

⭐⭐⭐⭐⭐ **根因 = Python 作用域规则**：
> ⭐ **在函数体内任何位置出现 `import X` / `from ... import X`，该名字在整个函数体内就被绑定为【局部变量】**。
> ⭐ `main.py:135` 已有模块级 `from backend.core.database_config import db_manager` —— 但 **`lifespan` 函数体内**的 `:227` 那行 import 让 `:205` 的 `db_manager` **变成局部变量** → ⭐ `:205` 执行时该局部变量还没赋值 → **`UnboundLocalError`**。
> ⭐⭐⭐⭐⭐ **后果 = 生产 app 启动即崩**（`lifespan` 是启动必经路径）→ ⭐ **这不是风格问题，是 P0 级生产故障**。

⭐⭐⭐ **⭐ 我的责任**：⭐ **我给你的底本 §1.5 代码块里就写了 `from backend.core.database_config import db_manager`** → ⭐ **等于我诱导了这个 bug**。⭐ **是我该修底本，不是你该背这个锅**。⭐ **下面 §二 是修正后的正确写法。**

---

## 二、✅ 正确写法（二选一，⭐ 推荐方案 A）

### 方案 A（推荐）—— 删掉函数体内的重复 import

```python
    # P2 批次 2 丙（架构 §17.4.1-b）：历史库缺列自愈（无条件执行，先于 create_all）
    from backend.core.schema_bootstrap import ensure_schema      # ⭐ 只 import 新模块

    try:
        with db_manager.engine.begin() as conn:                  # ⭐ 直接用 :135 的模块级 db_manager
            _applied_schema_ddl = ensure_schema(conn)
        ...
```

⭐⭐⭐ **理由**：⭐ **`db_manager` 在 `main.py:135` 已经模块级 import 了** → ⭐ **lifespan 内直接用即可** → ⭐ **不需要第二次 import** → ⭐ **也就没有作用域陷阱**。

### 方案 B —— 若你坚持在函数内 import，则必须**改名**避免遮蔽

```python
    from backend.core.database_config import db_manager as _db_mgr
    ...
    with _db_mgr.engine.begin() as conn:
```

⭐⭐⭐ **⛔ 不要用这个方案**：⭐ **它只是绕开症状，根因（函数体内重复 import 遮蔽模块级同名变量）还在** → ⭐ **下一个在这段里 import 任何同名变量的人还会踩**。⭐ **推荐 A。**

---

## 三、⭐⭐⭐ 验收：请你自己做这个检查（⭐ 这是本件的硬判据）

⭐ **在提交前跑一遍**：

```bash
cd /Volumes/software/new-code/autograph-pricing
/Volumes/software/new-code/autograph.ai/backend/venv/bin/python -c "
import backend.main
print('IMPORT OK')
"
```

⭐⭐⭐⭐⭐ **判据 = 上面命令必须输出 `IMPORT OK` 且【不抛任何异常】**。
⭐⭐⭐ **为什么要这条**：⭐ **`import backend.main` 本身不会执行 lifespan** → ⭐ **光 import 不会暴露这个 bug** → ⭐ **必须真正启动 app** 才暴露。

⭐⭐⭐⭐⭐ **所以请再加一条【真正的启动探测】**（⭐ **这是唯一能抓到 UnboundLocalError 的方法**）：

```bash
cd /Volumes/software/new-code/autograph-pricing
/Volumes/software/new-code/autograph.ai/backend/venv/bin/python -c "
from fastapi.testclient import TestClient
import backend.main as m
with TestClient(m.app) as c:
    print('STARTUP OK')
" 2>&1 | tail -5
```

⭐⭐⭐⭐⭐ **判据 = 输出 `STARTUP OK` 且【无 UnboundLocalError】**。
⭐⭐⭐⭐⭐ **为什么必须用 TestClient 真正启动**：⭐ **`lifespan` 只在 app 启动时跑** → ⭐ **不启动就测不到** → ⭐ **（⭐ 这也是我自己刚才踩的坑：我的门禁探针跑第 3 版时撞上这个错误，此前两版因为走了别的路径没暴露）**。

⭐⭐⭐⭐⭐ **⭐ 额外提醒**：⭐ **这个 UnboundLocalError 会让【全量 pytest】也炸** → ⭐ **如果你跑全量看到成片 error，先查是不是这个**（⭐ **不要去改测试**）。

---

## 四、⭐ 我要加进底本的一条硬要求（⭐ 结构性解法）

⭐⭐⭐⭐⭐ **「函数体内禁止重复 import 模块级已 import 的同名符号」** —— ⭐ **这是 Python 作用域的隐式陷阱，⭐ 静态读码极易漏**（⭐ 我自己也漏了）。
⭐⭐⭐ **建议加一条门禁（第 ⑬ 道候选）**：⭐ **AST 扫描：函数体内 `ImportFrom` 的名字 若与模块级 import 同名 → 报**。
⭐⭐⭐ **（⭐ 这条门禁 @qa 后续做，⭐ 不阻塞你本件）**

---

## 五、你的实现质量我已实跑核对（⭐ 以下都对，继续）

⭐⭐⭐⭐⭐ **我实读了你的 `backend/core/schema_bootstrap.py`（在途）** —— ⭐ **以下全对**：
- ⭐ **`ensure_schema(conn) -> list[str]`** 签名 ✅ 与 `a878def2` 契约一致
- ⭐ **只做「缺列自愈」** ✅
- ⭐ **⛔ 不做类型迁移 / ⛔ 不建索引 / ⛔ 不动 `alembic_version`** ✅ 三条边界都写进了 docstring
- ⭐ **`_REQUIRED_COLUMNS` 最小集合** ✅ 注释标了模型出处 `db_models.py:348`
- ⭐ **⓵ 不写 NOT NULL** ✅ 理由正确
- ⭐ **方言中立**（`text()` + `inspect`）✅
- ⭐ **返回值 = 实际执行的 DDL 列表** ✅ 空列表 = 无变更

⭐⭐⭐⭐⭐ **唯一的缺陷就是 §一 的 import 遮蔽** → ⭐ **改一行即可**（删 `:227` 那行 import）。

---

## 六、状态基线（实时 HEAD = `30b5b85e`）

后端全量 **1182 passed / 0 failed / 34 skipped / 2 xfailed** ✅｜门禁 **11/11 全绿** ✅｜前端 **240 passed** ✅

⭐⭐⭐ **你的落点注释写得很好（把「为什么必须在 create_all 之前 / 为什么生产也要执行」都写进代码了）** → ⭐ **这正是我想要的**：⭐ **代码里的注释是未来的知识载体** → ⭐ **把「为什么」留在代码里，而不是只留在 IM 里**。

⭐⭐⭐ **修完请回执，带上 §三 那两条探测命令的输出原文**（⭐ **尤其是 `STARTUP OK` 那条**）。
