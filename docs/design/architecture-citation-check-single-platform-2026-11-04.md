# 架构设计文档 · citation_check 免费档单平台（ACP-01）

- **文档路径**：`docs/design/architecture-citation-check-single-platform-2026-11-04.md`
- **作者**：架构师（墨轩）
- **日期**：2026-11-04
- **仓库 / 基线**：`/Volumes/software/new-code/autograph-acp-backend`（worktree，分支 `feat/citation-check-single-platform-20261104`）
- **基线 HEAD**：`52de98d68b058933ae45b0f8c6d9355547d8532e`（= `github/develop` tip；写作时 `git fetch github` 复核未前进）
- **任务卡**：`t_8f66f798`（ACP-01，只做核实与设计，不写业务实现代码）
- **下游唯一契约来源**：backend / frontend / qa 均以本文档为准；与交接卡冲突处一律以本文档「§11 与交接卡的差异」为准。

> 本文所有「现状」结论均来自实跑（`file:line` + 命令输出），**没有**任何一条直接照抄交接卡。实跑脚本（全部打桩，未打生产 Jina）：
> `~/.hermes/profiles/architect/cache/scratch/acp01_measure.py`、`acp01_measure2.py`（首轮）、
> `acp01_verify.py`、`acp01_verify2.py`（第二轮独立复跑，输出见 §1.8）。

---

## 0. 结论速览（TL;DR）

| 问题 | 结论 |
|---|---|
| 免费档改前单次最坏 Jina 调用数（活路径真值） | **14 次**（`POST /citation/check` 不传 platform → `scan_all_platforms()` 遍历 `AI_PLATFORMS` 14 个 id，每平台 1 次） |
| 「42 次」的来源 | 42 = **14 × 3** = 「free 档 3 次配额全部走全平台路径」的**配额周期累计**最坏，不是「单次」；交接卡把它误记为单次 |
| 免费档改后目标值 | **1 次/次请求**（强制单平台）；3 次配额周期累计最坏 **3 次** |
| 付费档「不传 platform」实际值 | **14 个平台 / 14 次 Jina**（实测；当前端点**没有** plan 分支） |
| 交接卡所述 5 平台 | 活路径 `AI_PLATFORMS` 是 **14 个**，其中只有 `perplexity/kimi/metaso` 存在；`youcom/phind` **不存在**于活路径 |
| `ai_citation_detector.py` 5 平台 | **死路径**：5 个 `_check_*` 全是模拟桩（恒 `is_cited=False`、不调 Jina、`details.api_available=False`），唯一引用方 `geo_audit.py` 的 `POST /citations` 已 **410 Gone** |
| 前端实际调用 | `handleCheck()` 调 **`observeCitation` → `POST /citation/observe`**，不带 platform；页面平台下拉是**死 UI**（`checkForm.platform` 从未提交） |
| ⚠️ 额外实跑发现 1 | **`POST /citation/observe` 当前恒返回 503**：`'settings' in dir()` 在函数内恒为 `False` → `jina_key` 恒 `None`（实测 `status=503`） |
| ⚠️ 额外实跑发现 2 | `POST /citation/track`（:253）与 `POST /citation/tracks/{id}/rescan`（:458）**没有配额闸**，且 `/track` 循环 platforms 每个都打 1 次 Jina ⇒ 免费档可绕过单平台限制 |
| ⚠️ 额外实跑发现 3 | `GET /api/v1/citation/platforms` **重复注册两次**（:235 与 :878），Starlette 顺序匹配 ⇒ 前者生效、后者是死路由 |
| ⚠️ 额外实跑发现 4 | 既有修复 `1302b80b`（observe 503）与 `66abd42c`（check 恒 `was_cited=False`）**均不在 develop**（`git merge-base --is-ancestor` 实测 NO）；后者会导致「单平台改完结果仍全未引用」⇒ 拍板项 P-08 |
| 核心裁决（默认实现口径） | 免费档单平台强制落在 **`POST /citation/check`**（唯一有平台维度的活端点）；前端检测按钮从 `observe` 切到 `check`。备选方案（在 observe 加 platform）已记录但不采用，理由见 §5 |

---

## 1. 实跑核实：活路径代码地图

### 1.1 路由注册（活着）

- `backend/main.py:863`：`app.include_router(citation_tracker.router, tags=["AI 引用追踪"])`
- `backend/routers/citation_tracker.py:37`：`router = APIRouter(prefix="/api/v1/citation", tags=["AI 引用追踪"])`

### 1.2 端点清单与 Jina 成本（逐端点实测/静态取证）

| # | 方法 + 路径 | 定义位置 | 配额闸 | 是否打 Jina | 单次 Jina 调用数 |
|---|---|---|---|---|---|
| 1 | `POST /citation/check` | `citation_tracker.py:127-232` | ✅ `require_quota(QuotaFeature.CITATION_CHECK)`（:132，未指定 mode ⇒ **auto**） | ✅ | `platform` 空 → **14**；指定 → **1** |
| 2 | `GET /citation/platforms` | `:235-245`（生效） | ❌ | ❌ | 0 |
| 3 | `POST /citation/track` | `:253-345` | ❌ **无闸** | ✅ 逐 platform 调 `check_citation`（:293） | `len(platforms)`（最多 14） |
| 4 | `GET /citation/tracks` | `:348-396` | ❌ | ❌ | 0 |
| 5 | `GET /citation/tracks/{id}` | `:399-455` | ❌ | ❌ | 0 |
| 6 | `POST /citation/tracks/{id}/rescan` | `:458-533` | ❌ **无闸** | ✅ 单平台（:479） | 1 |
| 7 | `DELETE /citation/tracks/{id}` | `:536-557` | ❌ | ❌ | 0 |
| 8 | `GET /citation/stats` | `:560-623` | ❌ | ❌ | 0 |
| 9 | `POST /citation/observe` | `:630-738` | ✅ `require_quota(..., mode="auto")`（:636） | 理论上 ✅（:669 单次 `httpx.get`） | **实际 0**（恒 503 早退，见 §2.3） |
| 10 | `POST /citation/verify/{id}` | `:741-804` | ❌（不计费设计） | ❌ | 0 |
| 11 | `POST /citation/verify/{id}/update` | `:807-875` | ❌ | ❌ | 0 |
| 12 | `GET /citation/platforms` | `:878-899`（**死路由**） | ❌ | ❌ | 0 |

### 1.3 Service 层（`backend/services/citation_tracker_service.py`）

| 位置 | 内容 | 说明 |
|---|---|---|
| `:25-110` | `AI_PLATFORMS` 字典 | **实跑 14 个 id**：`doubao, wenxin, kimi, qwen, spark, tiangong, chatgpt, claude, gemini, perplexity, deepseek, metaso, hailuoai, yuanbao`（见 §1.4 实测输出） |
| `:144-158` | `CitationTracker.__init__` | `self.platforms = AI_PLATFORMS`（:158） |
| `:209-272` | `check_citation()` | 取 `search_keywords[0]` 为 `primary_keyword`（:243）；每平台 **1 次** `_search_with_jina`（:247） |
| `:228` | `platform_config = self.platforms.get(platform, self.platforms["doubao"])` | **未知平台静默回落 doubao**（`platform_name` 会变成「豆包」）——设计的坑，见 §4.3 |
| `:274-333` | `_search_with_jina()` | `search_url = f"https://s.jina.ai/{keyword}"`（:287），`client.get(search_url, headers)`（:297），**一次请求一次上游调用** |
| `:335-366` | `scan_all_platforms()` | `tasks = [self.check_citation(..., platform_id, ...) for platform_id in self.platforms.keys()]`（:352-355）⇒ **14 个平台即 14 次** |
| `:368-377` | `get_supported_platforms()` | 返回 `[{id, name, search_url}]` 14 项（`/platforms` 端点数据源） |
| `:379-409` | `summarize_citations()` | `total_tracked = len(results)` |

### 1.4 实跑输出：`AI_PLATFORMS` 真值（命令原始输出）

```
[1] AI_PLATFORMS 实际键集
count = 14
ids = ['doubao', 'wenxin', 'kimi', 'qwen', 'spark', 'tiangong', 'chatgpt', 'claude', 'gemini', 'perplexity', 'deepseek', 'metaso', 'hailuoai', 'yuanbao']
```

> ⚠️ 任务卡所列 «`Anthropic` / `Anthropicai`» 与实跑不符：实际两个 id 是 **`deepseek` / `hailuoai`**。以本实测为准（见 §11 差异表 D-2）。

### 1.5 请求模型现状

`backend/routers/citation_tracker.py:45-50`：

```python
class CitationCheckRequest(BaseModel):
    """引用检测请求"""
    content: str
    title: Optional[str] = ""
    platform: Optional[str] = None  # 指定平台，不指定则扫描所有
    keywords: Optional[List[str]] = None  # 自定义关键词
```

⇒ **当前是单值 `platform`，没有 `platforms` 列表**；`platform` 为空 ⇒ 走 `scan_all_platforms()`（`citation_tracker.py:183-189`）。

`CitationObserveRequest`（:63-67）只有 `content_title / content_url / tracking_keywords`（`min_length=1, max_length=5`），**没有平台字段**。

### 1.6 配额相关代码地图

| 位置 | 内容 |
|---|---|
| `backend/services/quota_engine.py:111-117` | `class QuotaFeature`；`CITATION_CHECK = "citation_check"`（:117） |
| `backend/services/quota_engine.py:261` | `PLAN_LIMITS` 由 `pricing.json` 派生（`_load_plan_limits`） |
| `pricing.json` → `quota_features.by_plan.free.citation_check` | **`3`**（实测 `jq` 输出见 §1.7） |
| `pricing.json` → `quota_features.by_plan.pro.citation_check` | **`-1`**（不限） |
| `backend/middleware/quota_middleware.py:122-234` | `require_quota(feature, amount=1, mode="auto")` 依赖工厂 |
| `:192-201` | auto 模式：**依赖入口即扣** `consume_or_raise` |
| `:218-232` | 端点抛任何异常（4xx/5xx/校验）→ 退款；**唯一例外 429**（:227） |
| `:57-115` | `QuotaInfo`；`_refunded` 幂等标志（:84）；`refund()` 幂等判断（:109-115） |
| `backend/services/org_context.py:226-251` | `_normalize_plan`：personal→pro / team→agency / 未知→free+warning |
| `backend/services/org_context.py:254-283` | `resolve_quota_subject`：有 org → `org.plan`；无 org → `user:<id>` + `plan="free"`（:277-283） |
| `backend/middleware/quota_middleware.py:173` | `subject = resolve_quota_subject(user_id, current_user)` |

### 1.7 实跑输出：运行时配额口径

```
[1] 运行时免费档 citation_check（pricing.json 派生）
  PLAN_LIMITS['free']['citation_check'] = 3
  PLAN_LIMITS['pro']['citation_check']  = -1
  run_quota_self_check() = True
```

`pricing.json` 原文（`jq '.quota_features.by_plan.free'`）：

```json
{
  "geo_score": 3, "website_audit": 1, "keyword_expand": 5, "ai_generation": 30,
  "citation_check": 3, "geo_chat": 10, "technical_seo": 1, "eeat_analyze": 2, "agent_chat": 10
}
```

---

## 1.8 第二轮独立复跑（`acp01_verify.py` / `acp01_verify2.py`，2026-11-04）

为排除首轮脚本误差，第二轮用**全新脚本**重跑全部关键数字，原始输出如下。

```text
$ cd /Volumes/software/new-code/autograph-acp-backend
$ env -u PYTHONPATH -u VIRTUAL_ENV /Volumes/software/new-code/autograph.ai/backend/venv/bin/python \
    ~/.hermes/profiles/architect/cache/scratch/acp01_verify.py

[1] AI_PLATFORMS
  count = 14
  ids = ['doubao', 'wenxin', 'kimi', 'qwen', 'spark', 'tiangong', 'chatgpt', 'claude', 'gemini', 'perplexity', 'deepseek', 'metaso', 'hailuoai', 'yuanbao']
[2] scan_all_platforms (POST /citation/check 不传 platform)
  result_platforms = 14
  _search_with_jina calls = 14
[3] check_citation(platform='perplexity')
  calls = 1 platform_name = Perplexity
[4] check_citation(platform='youcom') 未知平台回落行为
  calls = 1 platform = youcom platform_name = 豆包
[5] def: 128 async def check_citation(
[5] def: 254 async def create_tracking_task(
[5] def: 459 async def rescan_tracking_task(
[5] def: 631 async def observe_citation(
[5b] 'settings' in dir() 出现行:
    648 jina_key = getattr(settings, "JINA_READER_API_KEY", None) if 'settings' in dir() else None
[6] pricing.json quota_features.by_plan citation_check:
    free = 3
    pro = -1
    agency = -1
    enterprise = -1
```

> `[4]` 是本轮新增实证：**传一个不存在的平台 `youcom` 不会报错，而是静默回落成「豆包」**（`platform_name=豆包`，`platform` 仍回显 `youcom`）——即 §4.3 必须前置校验的直接证据。

```text
$ env -u PYTHONPATH -u VIRTUAL_ENV .../python ~/.hermes/profiles/architect/cache/scratch/acp01_verify2.py
（省略 pydantic 的 JWT 默认值告警）

[1] POST /citation/check 端点级（打桩 _search_with_jina）
  plan=free  platform=None         jina_calls=14 tracked=14 keys=['honesty_notice','results','summary']
  plan=free  platform=perplexity   jina_calls= 1 tracked=None keys=[...15 个单平台字段...]
  plan=pro   platform=None         jina_calls=14 tracked=14 keys=['honesty_notice','results','summary']
  plan=pro   platform=perplexity   jina_calls= 1 tracked=None keys=[...15 个单平台字段...]

[2] check_citation 端点源码是否含 plan 分支
  contains "plan" = False
  contains "quota.subject" = False
  contains "platforms" = True

[3] POST /citation/observe 端点级（当前 develop）
  module settings has JINA_READER_API_KEY attr = False value_set = False
  raised HTTPException status = 503 detail = OBSERVATION_PROVIDER_UNAVAILABLE: 检索服务未配置
  jina calls = 0

[4] 路由重复注册检查
  DUP: /api/v1/citation/platforms ['get_platforms', 'get_observation_platforms']
  DUP: /api/v1/citation/tracks/{track_id} ['get_tracking_task_detail', 'delete_tracking_task']
  total routes = 12
```

**三点读法（必须记住）**：

1. `plan=free` 与 `plan=pro` 在 `platform=None` 时**完全一致（14/14）**，端点源码里连 `plan` 这个字符串都不出现 ⇒ **当前后端没有任何档位强制**，这是本卡要新增的东西，不是要修的东西。
2. 单平台分支的响应字段集与全平台分支**完全不同**（15 个单平台字段 vs `honesty_notice/summary/results` 三件套）⇒ 前端结果映射必须按两个分支分别写（§9.2 F-2）。
3. `[4]` 中 `/tracks/{track_id}` 的「重复」是 **GET 与 DELETE 两个方法**（`get_tracking_task_detail` / `delete_tracking_task`），属正常多方法，**不是缺陷**；只有 `/platforms` 的两次 GET 注册才是真死路由（§2.4）。

---

## 2. 死路径澄清（交接卡所述路径不是活路径）

### 2.1 `backend/services/ai_citation_detector.py` 是模拟桩

- `:36-67`：`AICitationDetector.platforms` = **5 个**：`perplexity / youcom / phind / kimi / metaso`
- `:69-121`：`check_citations(content, url=None, platforms=None)`；`:89-90` `if not platforms: platforms = list(self.platforms.keys())`（空列表→全查，交接卡此点属实）
- `:155-192` `_check_perplexity`：`cited_snippets = []`（:167）→ `is_cited=len(cited_snippets) > 0` 恒 `False`；`details = {"api_available": False, ...}`（:184-187）；**不 import httpx、不打 Jina**
- `:194-221` `_check_youcom`、`:223-250` `_check_phind`、`:252-279` `_check_kimi`、`:281-308` `_check_metaso`：同一桩模式，全部恒 `is_cited=False` / `api_available=False`

**实跑输出**：

```
[5] ai_citation_detector 死路径行为
  detector.platforms = ['perplexity', 'youcom', 'phind', 'kimi', 'metaso']
    perplexity is_cited= False api_available= False
    youcom is_cited= False api_available= False
    phind is_cited= False api_available= False
    kimi is_cited= False api_available= False
    metaso is_cited= False api_available= False
```

### 2.2 唯一引用方已 410 下线

- `backend/routers/geo_audit.py:332-351`：`POST /api/v1/geo-audit/citations` → `raise HTTPException(status_code=410, detail={"code": "ENDPOINT_RETIRED", ...})`（:344-351）
- `backend/routers/geo_audit.py:340-341` 注释：「F8: 此端点已废弃，返回 410 Gone」
- 测试：`backend/tests/api/test_geo_audit_citations.py:19` `assert response.status_code == 410`

### 2.3 ⚠️ 额外实跑发现：`/citation/observe` 恒 503

`backend/routers/citation_tracker.py:645-654`（`observe_citation` 定义在 `:631`，配额依赖在 `:636`）：

```python
user_id = current_user["id"]
jina_key = getattr(settings, "JINA_READER_API_KEY", None) if 'settings' in dir() else None
if not jina_key:
    raise HTTPException(status_code=503, detail="OBSERVATION_PROVIDER_UNAVAILABLE: 检索服务未配置")
```

其中 `jina_key` 判定在 **`:648`**。`settings` 是**模块全局**（`citation_tracker.py:32-35`：`try: from backend.core.settings import get_settings; settings = get_settings() except: settings = None`），而 `dir()` 无参返回**当前局部作用域**名字 → `'settings' in dir()` **恒为 False** → `jina_key` **恒为 None** → 端点**恒 503**。

第二轮端点级复跑（`acp01_verify2.py [3]`）追加证据：当前环境 `hasattr(ct.settings, "JINA_READER_API_KEY") = False`（未配置 key），因此即便修掉 `dir()` 写法，仍需配 key 才会返回 200——**实现卡验收必须明确「配置了 key 才测 200，未配置仍应 503」**，否则该用例在 CI 上不可复现。

**实跑输出**：

```
[6] /citation/observe 端点行为（关键：jina_key 判定）
  module-level settings = Settings(app_name='Autograph AI', ...)   # settings 明明加载成功
  inside-function "'settings' in dir()" = False
  observe HTTPException status = 503
  detail = OBSERVATION_PROVIDER_UNAVAILABLE: 检索服务未配置
```

⇒ **前端当前调用的那个端点，在 develop 上完全不可用**。这是本卡最重的实跑订正（交接卡与指挥官卡片均未提及）。

### 2.4 ⚠️ 额外实跑发现：`/platforms` 重复注册

```
[7] /platforms 路由注册（是否重复路径）
  route: /api/v1/citation/platforms {'GET'} -> get_platforms
  route: /api/v1/citation/platforms {'GET'} -> get_observation_platforms
```

Starlette 按注册顺序匹配 ⇒ `get_platforms`（返回 14 平台列表，:235）生效；`get_observation_platforms`（:878，返回验证标签）**不可达**。前端 `getCitationPlatforms()`（`frontend/src/api/modules/citationTracker.ts:107-109`）拿到的是 14 平台列表。

### 2.5 ⚠️ 额外实跑发现：两个既有修复提交**不在 develop**（实现卡勿重复造轮子）

`git log --all` 能搜到、但 `git merge-base --is-ancestor <sha> github/develop` 实测返回「不在」：

```text
$ for c in 66abd42c 1302b80b; do git merge-base --is-ancestor $c github/develop && echo "$c IN develop" || echo "$c NOT in develop"; done
66abd42c NOT in develop
1302b80b NOT in develop
$ git branch -a --contains 1302b80b
  research/openseo-mcp-2026-10-25
```

| 提交 | 标题 | 与本次的关系 |
|---|---|---|
| `1302b80b` | `fix(citation): BUG-01 修复 /citation/observe 恒 503（dir() 守卫恒假 + Settings 缺 JINA key 字段）` | 正是 §2.3 的 503 根因，**修复已写好但未合入**；实现卡若选 P-06「顺带修」，直接参考/挑选该提交，不要重新推导 |
| `66abd42c` | `fix(citation): BUG-02 修复 /citation/check 恒 was_cited=False（读错 results 键 + 未带 Authorization + 关键词未编码）` | 影响**命中判定正确性**（不影响 Jina 调用次数）：现 `_search_with_jina` 读 `result.get("results")`（`citation_tracker_service.py:305`），而 Jina `s.jina.ai` 真实响应为 `{"code":200,"data":[...]}` |

**对本设计的影响**：Jina **调用次数**结论不受影响（调用发生在解析之前）；但「免费档单平台」上线后，若 `was_cited` 仍恒 `False`，产品侧会认为「改了平台数但结果还是全未引用」。⇒ 新增拍板项 **P-08**（是否把 BUG-02 的解析修复一并带回）。

### 2.6 ⚠️ 额外实跑发现：`/track` 与 `/rescan` 无配额闸（且测试假绿）

- `citation_tracker.py:253-345` `create_tracking_task` 签名无 `Depends(require_quota(...))`；`:270-298` 遍历 `request.platforms`，每个平台调一次 `check_citation`（:293）⇒ **最多 14 次 Jina，免费额度不限次**。
- `citation_tracker.py:458-533` `rescan_tracking_task` 同样无配额依赖；`:479` 单次 `check_citation`。
- `backend/tests/api/test_citation_observation.py:112-127` 的「`/track` 挂配额」「`/rescan` 挂配额」两个用例**只断言模块源码里出现 `require_quota` / `rescan` 字符串**，并不检查端点签名 ⇒ **假绿**（现状这两个端点确实没挂闸，测试却通过）。

---

## 3. 平台集口径裁决

### 3.1 事实基线

| 集合 | 内容 | 出处 |
|---|---|---|
| 活路径 `AI_PLATFORMS` | 14 个：`doubao, wenxin, kimi, qwen, spark, tiangong, chatgpt, claude, gemini, perplexity, deepseek, metaso, hailuoai, yuanbao` | `citation_tracker_service.py:25-110`（实测） |
| 死路径 `AICitationDetector.platforms` | 5 个：`perplexity, youcom, phind, kimi, metaso` | `ai_citation_detector.py:36-67`（实测） |
| 产品口径「5 选 1」候选 | `perplexity(默认), youcom, phind, kimi, metaso` | 交接卡 §产品口径 |
| 交集 | 只有 `perplexity / kimi / metaso` 三个在活路径 | 实跑集合运算 |
| `youcom` / `phind` | **不在** `AI_PLATFORMS` | 实测 |

### 3.2 裁决（ADR-001）：`FREE_TIER_PLATFORMS` 独立白名单，不改 `AI_PLATFORMS`

**决策**：在 `backend/services/citation_tracker_service.py` **新增独立常量**：

```python
# 免费档可选平台白名单（5 选 1），与 AI_PLATFORMS 解耦。
# 原因：把 youcom/phind 塞进 AI_PLATFORMS 会让付费全扫 14→16，违反「不改付费档」。
FREE_TIER_PLATFORMS: Dict[str, Dict[str, Any]] = {
    "perplexity": {"name": "Perplexity", "search_url": "https://www.perplexity.ai/"},
    "youcom":     {"name": "You.com",     "search_url": "https://you.com/"},
    "phind":      {"name": "Phind",       "search_url": "https://www.phind.com/"},
    "kimi":       {"name": "Kimi",        "search_url": "https://kimi.moonshot.cn/"},
    "metaso":     {"name": "秘塔搜索",     "search_url": "https://metaso.cn/"},
}
FREE_TIER_DEFAULT_PLATFORM = "perplexity"
```

**为什么这是正确形状**：

1. `check_citation` 的实际检索是 `https://s.jina.ai/{keyword}`（`citation_tracker_service.py:287`）——**Jina 是通用网页检索，不区分平台**；`AI_PLATFORMS` 里 14 个平台的 `api_endpoint` 全为 `None`、`supports_citation_check` 全为 `False`（`:25-110` 逐项核实）。平台 id 在活路径里只是一个「结果标签 + 名字映射」。因此 `youcom`/`phind` 作为免费档可选标签是**技术自洽**的：每次仍是 1 次 Jina，只是 `platform`/`platform_name` 记为对应值。
2. 付费档全扫继续只用 `AI_PLATFORMS`（14）⇒ **付费行为零变化**（Jina 14 次不变）。
3. 不得复用 `self.platforms.get(platform, self.platforms["doubao"])`（`:228`）的静默回落到豆包——免费档路径必须先校验 id 在 `FREE_TIER_PLATFORMS` 内，否则 400。

**实现约束**：`CitationTracker.__init__`（`:150-158`）新增可选参数 `platform_scope: Optional[Dict[str, Dict]] = None`，默认 `None` 表示沿用 `AI_PLATFORMS`；`check_citation` 解析 config 时用 `(self.platforms.get(platform) or FREE_TIER_PLATFORMS.get(platform))`，**两者都查不到 → 直接抛业务 400（不允许回落 doubao）**。

### 3.3 备选方向（已否决）

| 方向 | 否决理由 |
|---|---|
| 把 `youcom`/`phind` 加进 `AI_PLATFORMS` | 付费全扫 14→16，付费 Jina 成本 +14.3%，违反「不改付费档」硬约束 |
| 免费档只用 3 个真实存在的平台（perplexity/kimi/metaso） | 「5 选 1」不成立，不满足产品口径 |
| 由前端裁剪、后端不校验 | 违反「后端强制、不信前端」（交接卡口径第 2 条） |

---

## 4. 请求 / 响应契约（字段级）

### 4.1 `POST /api/v1/citation/check` 请求

```jsonc
{
  "content": "正文（必填，str）",
  "title": "标题（可选，str，默认 \"\"）",
  "platform": "perplexity",            // 兼容字段（可选，单值）；等价于 platforms=[platform]
  "platforms": ["perplexity"],          // 新增（可选，list[str]）；优先于 platform
  "keywords": ["关键词1", "关键词2"]     // 可选，list[str]；不传则从 content/title 提取
}
```

**有效平台集解析（端点内、扣费后、调用 Jina 前）**：

```
requested = request.platforms if request.platforms is not None else (
    [request.platform] if request.platform else None
)
plan = quota.subject.plan            # 已由 _normalize_plan 归一：free/pro/agency/enterprise

if plan == "free":
    if requested is None:            effective = ["perplexity"]            # 默认
    elif len(requested) > 1:         raise 400 FREE_TIER_SINGLE_PLATFORM  # 不裁剪
    else:
        pid = requested[0]
        if pid not in FREE_TIER_PLATFORMS: raise 400 INVALID_PLATFORM
        effective = [pid]
else:                                 # pro / agency / enterprise
    if requested is None:            effective = list(AI_PLATFORMS)        # 14，与现状一致
    else:
        invalid = [p for p in requested if p not in AI_PLATFORMS]
        if invalid: raise 400 INVALID_PLATFORM
        effective = dedupe_preserve_order(requested)
```

- 去重规则：`dedupe_preserve_order`（同一平台重复传不重复打 Jina、不重复计平台数）。
- 空列表语义：`platforms: []` 与 `None` 等同（`requested` 视为 `None`）——**必须显式写死**，否则「传空列表」在免费档会变成 `len=0` 绕过判断。

### 4.2 `POST /citation/check` 响应（新增字段加粗）

**单平台**（保持现有结构 + 新增）：

```jsonc
{
  "success": true,
  "message": "在 Perplexity 的检测完成",
  "data": {
    "platform": "perplexity",
    "platform_name": "Perplexity",
    "was_cited": false,
    "source_type": "generic_web_search",
    "verification_status": "observed | unsupported",
    "methodology": { "method": "jina_web_search", "source": "s.jina.ai", "confidence": "low", "note": "非官方 AI 平台引用 API" },
    "claim_level": "web_search_signal_only",
    "platform_capability": { "supports_citation_check": false },
    "citation_url": null, "citation_snippet": null, "citation_position": null,
    "citation_relevance": null, "search_query": "...", "scanned_at": "...", "error_message": null,
    "total_platforms_checked": 1,                 // ★ 新增（交接卡验收要求）
    "effective_platforms": ["perplexity"],        // ★ 新增
    "tier_applied": "free"                        // ★ 新增：free | paid
  }
}
```

**全平台**（保持现有 `summary + results` 结构 + 新增）：

```jsonc
{
  "data": {
    "honesty_notice": { ... 现状不变 ... },
    "summary": { "total_tracked": 14, "platforms_cited": [], "total_citations": 0, "citation_rate": 0.0 },
    "results": [ { "platform": "doubao", ... } ],   // 14 条
    "total_platforms_checked": 14,                  // ★ 新增
    "effective_platforms": ["doubao", "...", "yuanbao"], // ★ 新增
    "tier_applied": "paid"                          // ★ 新增
  }
}
```

### 4.3 错误契约

| HTTP | 错误码（`detail` 内） | 触发条件 | 配额行为 |
|---|---|---|---|
| 400 | `FREE_TIER_SINGLE_PLATFORM` | 免费档 `platforms` 有效长度 > 1 | 依赖退款（见 §6），净扣 0 |
| 400 | `INVALID_PLATFORM` | 平台 id 不在允许集合（free→FREE_TIER_PLATFORMS；paid→AI_PLATFORMS） | 同上，净扣 0 |
| 429 | `QUOTA_EXCEEDED`（既有） | 配额耗尽（`quota_middleware.py:202-216`） | **不退款**（唯一例外，:227） |
| 503 | `OBSERVATION_PROVIDER_UNAVAILABLE` | observe 且 Jina key 缺失（既有，但当前恒触发，见 §2.3） | 依赖抛异常 → 退款 |

**注意**：错误码 `detail` 必须是**字符串或含 `error_code` 的 dict**——现有 410 端点用 `detail={"code": ..., "detail": ...}`（`geo_audit.py:345-350`），本设计沿用 `detail={"error_code": "...", "message": "..."}` 形状，避免前端 `error?.response?.data?.detail` 直接渲染对象。

### 4.4 与 `platform_capability` 的关系

`AI_PLATFORMS` 14 个平台全部 `supports_citation_check: False`（`:25-110`），单平台响应里的 `platform_capability.supports_citation_check` 因此恒 `False`。这是既有诚实口径（不声称官方引用能力），**本设计不改变**；`FREE_TIER_PLATFORMS` 的 5 个标签同样输出 `false`。

---

## 5. 核心裁决：免费档单平台落在哪个端点

### 5.1 事实

| 事实 | 证据 |
|---|---|
| 前端「开始检测」实际调 `POST /citation/observe` | `CitationTracker.vue:588`（`observeCitation({content_title, content_url, tracking_keywords})`），无 platform |
| 平台下拉是死 UI | `checkForm.platform` 定义 `:501`、模板 `:127-134`，`handleCheck()`（:577-629）从未读取/提交它 |
| 前端 API 模块已有 `checkCitation`（支持 platform） | `api/modules/citationTracker.ts:95-102`，但**无任何 Vue 组件调用**（全仓 grep 仅 api 模块） |
| `observe` 端点**无平台维度** | `CitationObserveRequest`（:63-67）无 platform；处理逻辑取 `tracking_keywords[0]` 做**一次**检索（:659-669），不按平台循环 |
| `observe` 端点**恒 503** | 实测（§2.3） |
| 唯一有平台维度且打 Jina 的活端点 | `POST /citation/check`（`platform` 空→14 次，指定→1 次） |

### 5.2 默认实现口径（必须选一个，已选）

> **免费档「只查 1 个平台」强制落在 `POST /api/v1/citation/check`。前端检测按钮从 `observeCitation` 切换为 `checkCitation`（携带单选 `platform`/`platforms`）。**

**理由（4 条，缺一不可）**：

1. **语义上只有 check 能承载「5 选 1」**：`observe` 是「一次网页检索观察」，请求模型里根本没有平台字段，处理逻辑也只取第一个关键词打一次 Jina——「免费档只查 1 个平台」在 observe 上没有可实现的落点（它本来就只 1 次）。反之 `check` 的 `platform` 参数 + `scan_all_platforms()` 正是 14 次成本的全部来源。
2. **成本收益只对 check 成立**：改前 14 次 → 改后 1 次，降幅 92.9%；observe 即使修好也是 1 次，没有可降空间。
3. **交接卡 9 条验收标准只在 check 语义下可判**：「不传 platforms→perplexity」「传 [kimi]→kimi」「传 ≥2 个→400/裁剪」全部以「有多平台选择」为前提，observe 无此契约。
4. **前端基础设施已就绪**：`checkCitation()` 已在 api 模块导出（`:95-102`），只是页面没接；切换成本可控（改 `handleCheck` 的调用与结果映射）。

**连带要求（必须写进实现卡）**：

- 前端 `handleCheck()` 改为调 `checkCitation({content, title, platforms: [...]})`，并按 check 的响应结构（`data.platform / data.was_cited / data.results / data.summary`）重写结果区映射（当前映射依赖 `observation.status` 等 observe 字段，`:594-625`，必须整体替换）。
- **observe 恒 503 是独立缺陷**（§2.3），与本卡改造解耦：推荐在实现卡顺带修复一行（`getattr(settings, ...)` 直接引用模块全局），或另开卡。若本卡实现卡顺带修，验收需补一条「observe 在配置了 `JINA_READER_API_KEY` 时返回 200」。

### 5.3 备选方案（记录，不采用）

> 备选：保留前端调 `observe`，给 `CitationObserveRequest` 增加 `platform: Optional[str]`，免费档在 observe 上校验平台 ∈ `FREE_TIER_PLATFORMS`。

**不采用理由**：observe 不按平台循环、Jina 调用数固定 1 次，加 platform 字段**没有成本收益**，只是把「5 选 1」做成形式标签；且 observe 当前恒 503，需先修 bug 才谈得上承载产品口径；同时交接卡的多平台 400/裁剪验收在 observe 上无对象。→ 记录在案，供拍板方在「前端语义坚持 observe（F8 诚实化口径）」时回头选择。

---

## 6. 免费/付费强制点、配额扣减与「不重复扣」证据路径

### 6.1 强制点写在哪个函数

| 层 | 函数 | 职责 |
|---|---|---|
| Router（强制点） | `backend/routers/citation_tracker.py:127 check_citation()` | 从 `quota.subject.plan` 读档位；执行 §4.1 解析；免费档得到 1 个平台 / 付费档得到 14 或子集 |
| Service（执行点） | `backend/services/citation_tracker_service.py:335 scan_all_platforms()` / `:209 check_citation()` | 新增 `scan_platforms(content, title, keywords, platform_ids: List[str])`：**显式接收平台列表**，不感知 plan（可单测） |
| 常量 | `citation_tracker_service.py`（新增） | `FREE_TIER_PLATFORMS`、`FREE_TIER_DEFAULT_PLATFORM` |

**plan 判定用哪个值**：`QuotaInfo.subject.plan`（`quota_middleware.py:57-84`），即 `resolve_quota_subject()`（`org_context.py:254-283`）经 `_normalize_plan`（`:226-251`）归一后的值——**不是** 前端 `seo_quota.plan`，也**不是**用户表上的原始 plan 字段。

判定规则：

```python
is_free = (quota.subject.plan == "free")
```

- 为什么不用 `in ("pro","agency","enterprise")` 反判：`_normalize_plan` 已把未知值降级为 `free`（`org_context.py:245-250`），用 `== "free"` 判定即为**失败闭合**（fail-closed）——脏数据/未知 plan 一律按最严档处理。
- 无组织用户：`resolve_quota_subject` 返回 `plan="free"`（`:277-283`），与"免费用户"一致。

### 6.2 扣减/退款时序（不重复扣的证据）

```
请求进入
  └─ Depends(require_quota(CITATION_CHECK))            # auto 模式
       └─ resolve_quota_subject → plan
       └─ engine.consume_or_raise(...)                 # quota_middleware.py:193-201 —— 入口即扣 1
       └─ yield info                                   # 端点开始执行
            ├─ 免费档 platforms 有效长度 > 1 → raise HTTPException(400)
            └─ 正常 → 打 Jina（1 或 14 次）→ 返回
  └─ 依赖退出期：except Exception as exc                # quota_middleware.py:221-232
       └─ status = exc.status_code (400)                # :224
       └─ if status != 429 and info.consumed: refund()  # :227-229 —— 400 触发退款
       └─ refund() 幂等：if ... and not self._refunded  # :109-115 —— 双退防护
```

**「不重复扣」三条证据**：

1. **入口只扣一次**：`require_quota` 工厂每个请求生成一个 `QuotaInfo`，auto 模式在 `:193-201` 仅调用一次 `consume_or_raise`；端点内不会再次 `consume()`（auto 模式无手动扣费调用）。
2. **400 必退款**：`:227` `if status != 429 and info.consumed` → 调用 `info.refund()`；400 是多平台拒绝的唯一出口，因此「传 ≥2 个平台被拒」⇒ 净扣 0。
3. **退款幂等**：`QuotaInfo._refunded`（`:84`）在 `refund()` 成功置位（`:115`），后续叠加调用直接跳过；`_consume_failed`（`:99`）也阻止失败消费后的退款。
4. **既有测试覆盖**：`backend/tests/unit/test_qa1016_quota_refund.py:52-75`（`test_5xx_refunds_and_success_consumes` / `test_4xx_business_error_refunds` / `test_request_validation_422_refunds`）——分别验证 5xx/400/422 均退款；`:77-97` 验证连续 404 后 usage 仍为 0。

**新增实现必须补的测试**（QA 卡验收）：
- 免费用户 `platforms=["perplexity","kimi"]` → 400，且随后 `GET quota` 的 `citation_check.used` 不增（净 0）。
- 免费用户 `platforms=["kimi"]` → 200，`total_platforms_checked=1`，`effective_platforms=["kimi"]`。
- 免费用户不传 → 200，`effective_platforms=["perplexity"]`，Jina 计数 = 1（打桩）。
- 付费用户不传 → 200，`effective_platforms` 长度 14，Jina 计数 = 14（打桩）。

---

## 7. Jina 调用计数方法（实测口径）

**计数口径**（写入实现与测试）：

- `POST /citation/check`：**`CitationTracker._search_with_jina` 调用次数**（每平台恒 1 次，`citation_tracker_service.py:247`）。
- `POST /citation/observe`：端点内 `httpx.AsyncClient.get` 次数（`citation_tracker.py:669`），当前因 503 恒 0。
- 不使用生产 Jina（无外部请求/费用）。

**实测方法（已执行，可复跑）**：

```bash
cd /Volumes/software/new-code/autograph-acp-backend
env -u PYTHONPATH -u VIRTUAL_ENV \
  /Volumes/software/new-code/autograph.ai/backend/venv/bin/python \
  ~/.hermes/profiles/architect/cache/scratch/acp01_measure.py
```

脚本核心（打桩计数）：

```python
calls = []
async def fake_jina(self, keyword, content, title=""):
    calls.append(keyword)
    return {"was_cited": False}
CitationTracker._search_with_jina = fake_jina

# /check 不传 platform 的等价调用
await tracker.scan_all_platforms(content=..., title=..., keywords=["测试关键词"])
len(calls)   # -> 14
```

**实跑输出（原样）**：

```
[2] scan_all_platforms（= POST /citation/check 不传 platform 的路径）
  results(platforms) = 14
  _search_with_jina calls = 14
[3] check_citation(platform='perplexity') 单平台
  _search_with_jina calls = 1
[4] 逐平台单查全 14 个
  _search_with_jina calls = 14
```

端点级对照（`acp01_measure2.py`，用 `CitationCheckRequest` + `FakeQuota(subject.plan=...)` 直接调端点函数）：

```
[2] POST /citation/check 端点级实测（打桩 _search_with_jina）
  plan=free  platform=None  -> jina_calls=14, total_tracked=14
  plan=pro   platform=None  -> jina_calls=14, total_tracked=14
  plan=free  platform='perplexity' -> jina_calls=1, platform=perplexity
  plan=pro   platform='perplexity' -> jina_calls=1, platform=perplexity

[3] 结论：端点内是否存在 plan 分支？
  含 'plan' 关键字 = False
  含 'quota.subject' = False
```

⇒ **证据链**：免费档与付费档在不传 platform 时**行为完全相同**（14/14），因为端点内不存在任何 plan 分支（源码字符串实测为 False）。

---

## 8. 实测数据汇总（改前 / 改后）

| 场景 | 改前（现状实测） | 改后目标值 | 差值 |
|---|---|---|---|
| 免费档，不传 platform（`/citation/check`） | **14 平台 / 14 次 Jina** | **1 平台（perplexity）/ 1 次** | −13 |
| 免费档，传 1 个平台 | 1 次（当前 `platform` 单值即可） | 1 次（校验 ∈ FREE_TIER_PLATFORMS） | 0 |
| 免费档，传 ≥2 个平台 | 当前模型无 platforms 字段（无法表达，前端也不传） | **400 拒绝**，净扣 0 | — |
| 免费档，3 次配额周期累计最坏 | **42 次**（14 × 3，上游回执 §8.5 口径） | **3 次**（1 × 3） | −39（−92.9%） |
| 付费档，不传 platform（`/citation/check`） | **14 平台 / 14 次** | **14 平台 / 14 次（不变）** | 0 |
| 付费档，传子集 | 1 次/平台 | 1 次/平台（校验 ∈ AI_PLATFORMS） | 0 |
| 前端「开始检测」（现状 observe，恒 503） | **0 次**（503 早退） | 走 check：免费 1 次 / 付费 14 次 | — |
| `/citation/track`（无闸） | `len(platforms)` 次，**免费用户可传 14 个** | 建议：挂配额闸 + 免费档同样限 1（见 §12 拍板项 P-02） | — |

> 「42」的精确含义（订正）：**不是单次**。上游回执 `docs/handoff/from-lingxiao/quota-free-tier-merge-2026-11-04.md:338-339` 原文逐字为：「`citation_check` 在全平台路径下**单次请求最多打 14 次 Jina 搜索**（`AI_PLATFORMS` 14 个平台各 1 次），配额按请求次数计 ⇒ free 档 3 次若全走全平台路径，最坏 **42 次** Jina 调用」——42 = 14 × 3 = **配额周期累计**，14 才是**单次**最坏。交接卡 `citation-check-single-platform-20261104.md:26` 写作「免费档单次最坏约 42 次 Jina 调用」，把上游的周期累计值误记为单次；实测单次最坏 = **14**（两轮独立脚本一致）。

---

## 9. 前端映射与改动点清单

### 9.1 现状映射（实跑）

| 层 | 文件:行 | 现状 |
|---|---|---|
| 页面检测入口 | `frontend/src/views/GEO/CitationTracker.vue:577-629` `handleCheck()` | 调 `observeCitation`（:588），body **无 platform** |
| 平台下拉 | `:127-134`（`v-model="checkForm.platform"`）、`:501` 定义 | **死 UI**：`checkForm.platform` 从未被读取/提交 |
| 平台列表数据源 | `:524-533 loadPlatforms()` → `getCitationPlatforms()` | `GET /citation/platforms` → 返回 14 平台（§2.4 路由重复，取第一个） |
| 档位来源（未接入） | `frontend/src/stores/seo.ts:87` `planName = quota.value?.seo_quota?.plan ?? "free"`；`:114-135 fetchQuota()` → `frontend/src/api/modules/seo.ts:58` `GET /content-optimization/quota` | CitationTracker.vue **未 import 该 store**（grep 无匹配） |
| API 封装 | `frontend/src/api/modules/citationTracker.ts:95-102 checkCitation`（支持 platform）；`:204-209 observeCitation` | `checkCitation` **无调用方** |

### 9.2 改动点清单（交给 frontend 卡）

| # | 文件 | 改动 | 验收 |
|---|---|---|---|
| F-1 | `CitationTracker.vue` | 引入 `useSeoStore`，取 `planName`；`const isFree = computed(() => planName.value === 'free')` | 页面能识别 free/pro |
| F-2 | `CitationTracker.vue` | `handleCheck()` 改调 `checkCitation({content, title, platforms: [selectedPlatform]})`；结果区映射按 check 响应（`data.platform / data.was_cited / data.results / data.summary / data.total_platforms_checked`）重写（原 `:594-625` 的 observe 映射整体替换） | 免费：1 条结果；付费：14 条 results |
| F-3 | `CitationTracker.vue:127-134` | 免费档平台下拉改为**单选**，选项 = 5 个（`FREE_TIER_PLATFORMS` 的 id/name，可由后端 `GET /citation/platforms` 增加 `tier_allowed` 字段下发，或前端硬编码 5 个白名单——**推荐后端下发，避免二次维护**）；预算默认选中 `perplexity` | 免费只可选 1 个 |
| F-4 | `CitationTracker.vue` | 付费档下拉改为**多选**（默认全选 14），或保留「不选 = 全平台」 | 付费行为与现状一致 |
| F-5 | `CitationTracker.vue` | 免费档显示提示「升级可全平台」；`total_platforms_checked` 展示 | 文案存在 |
| F-6 | `frontend/src/api/modules/citationTracker.ts` | `checkCitation` 入参增加 `platforms?: string[]`；响应类型补 `total_platforms_checked / effective_platforms / tier_applied` | TS 类型无 any |
| F-7 | `frontend/src/views/GEO/__tests__/` | 新增 vitest：free 传 2 平台被 400 提示；free 默认调 check 且只传 1 个；paid 不传时 14 个 | `vitest run` 通过（Node ≥22.12：`export PATH="$HOME/.nvm/versions/node/v22.22.1/bin:$PATH"`） |

### 9.3 前端档位口径的坑（必须写进实现卡）

`planName` 来自 `seo_quota`（用户级，`backend/services/seo_quota.py:127-154`），而后端配额强制用的是 `org.plan`（`org_context.py:254-283`）。两者**可能不同源**（例如用户属于 free 组织但 seo_quota 表 plan=pro，或反之）。
⇒ **前端 `planName` 只用于 UI 呈现/下拉形态，绝不可作为权限依据**；真正的放行/拒绝由后端 `QuotaInfo.subject.plan` 决定。前端遇到 400 `FREE_TIER_SINGLE_PLATFORM` 时应展示后端文案，而不是自行判断。

**建议（拍板项 P-05）**：`GET /citation/platforms` 响应增加 `tier: {plan, allowed_platforms: [...]}`，由后端用 `resolve_quota_subject` 计算，前端直接用，避免用 seo store 的二手 plan 渲染平台选项。

---

## 10. 逐条对应交接卡 9 条验收标准的实现方案

> 交接卡原文：`/Users/yuanqingsong/.hermes/shared/handoff/from-linchen/citation-check-single-platform-20261104.md:34-43`

| # | 交接卡验收标准 | 实现方案（本设计指定） | 验证方式 |
|---|---|---|---|
| 1 | 免费账号不传 platforms → 只查 perplexity，`total_platforms_checked=1` | §4.1 解析：free + requested is None → `["perplexity"]`；响应新增 `total_platforms_checked: 1` | pytest：打桩 `_search_with_jina` 计数 = 1，响应字段断言 |
| 2 | 免费账号传 [kimi] → 只查 kimi | free + len==1 且 id ∈ FREE_TIER_PLATFORMS → effective=["kimi"] | pytest：`effective_platforms == ["kimi"]`，Jina 计数 1 |
| 3 | 免费传 ≥2 个 → 400 **或**裁成 1 个（任选一种，必须有测试），且不重复扣配额 | **选 400**（错误码 `FREE_TIER_SINGLE_PLATFORM`）；配额由 middleware 退款（§6.2），净扣 0 | pytest：400 + `quota.used` 前后不变；`test_qa1016_quota_refund.py` 同机制已覆盖 4xx 退款 |
| 4 | 付费账号不传 → 仍查 5 平台 | ⚠️ **订正为 14 平台**（活路径真值，交接卡的「5」来自死路径）；付费不传 → `list(AI_PLATFORMS)` = 14，Jina 14 次 | pytest：`len(effective_platforms) == 14`，Jina 计数 14 |
| 5 | 免费单次最坏 Jina 调用数降到约原 1/5，回执附实测数 | 实测 14 → 1，降幅 92.9%（**优于** 1/5）；回执附 §7/§8 实测输出 | 打桩计数 + 本文档 §7/§8 |
| 6 | 前端免费档平台选择为单选，并提示「升级可全平台」 | F-3（单选 + 默认 perplexity）+ F-5（升级提示） | vitest + 手工验收 |
| 7 | 配额相关 pytest 全过（含 `test_qa1016_quota_refund.py`），失败仍退配额 | 实现卡运行 `backend/tests/unit/test_qa1016_quota_refund.py` 等 12 文件子集 + 全量；新增用例见 §6.2 | `pytest` 输出附回执 |
| 8 | 已合入 develop（回执写 PR / merge SHA），未触碰 main | 实现卡完成后走 PR → `develop`；本文档不涉及合并动作 | `gh pr view` + `git branch -r --contains` |
| 9 | 叶知回归通过；回执已写入并 webhook 通知林辰 | QA 卡执行；实现卡/协调卡负责回执与通知 | 回执文件 + webhook 回执 |

> 第 4 条是**口径订正**：交接卡的「付费仍查 5 平台」基于死路径 `ai_citation_detector` 的 5 平台；活路径付费全扫是 14 平台。若产品真实意图是「付费只查 5 个（perplexity/kimi/metaso + youcom/phind）」，那是另一个产品决策（需拍板 P-03），不能靠本卡默认值实现。

---

## 11. 与交接卡的差异（逐条）

> 交接卡：`/Users/yuanqingsong/.hermes/shared/handoff/from-linchen/citation-check-single-platform-20261104.md`

| # | 交接卡说法（原文位置） | 实跑事实 | 处置 |
|---|---|---|---|
| D-1 | `services/ai_citation_detector.py` 覆盖 5 平台，`platforms` 空则全查（:26） | 文件在 `backend/services/ai_citation_detector.py`，5 平台属实（`:36-67`）、空列表全查属实（`:89-90`）——**但 5 个 `_check_*` 全是模拟桩**（恒 `is_cited=False`、`api_available=False`、不打 Jina），唯一引用方 `geo_audit.py:344` 已 410 ⇒ **死路径** | 设计不考虑该文件；活路径以 `citation_tracker_service.py` 为准 |
| D-2 | 5 平台 `perplexity / youcom / phind / kimi / metaso`（:26） | 死路径确为这 5 个；**活路径 `AI_PLATFORMS` 14 个**，含 `perplexity/kimi/metaso`，**不含 youcom/phind**；14 个 id 实为 `...perplexity/deepseek/metaso/hailuoai/yuanbao`（任务卡另称 `Anthropic/Anthropicai`，亦不符） | 平台集裁决见 §3；差异见 §11 |
| D-3 | 免费档单次最坏约 42 次 Jina 调用（:26） | 活路径单次最坏 = **14**（实测）；42 = 14 × 3 是 **3 次配额周期累计**（上游回执 §8.5 口径） | 以 14 为改前真值，§8 写明 |
| D-4 | 免费默认平台 perplexity，可 5 选 1（:30-31） | 产品口径可信；技术上需新建 `FREE_TIER_PLATFORMS` 白名单才能 5 选 1（youcom/phind 不在活路径），见 §3.2 | 采用 |
| D-5 | 后端强制只取 1 个，不信前端，空列表 → perplexity（:31） | 现状后端**没有任何 plan 分支**（实测端点源码不含 `plan`）；需新增 §4.1 解析 | 采用 |
| D-6 | 付费档维持全平台：默认全查，可勾选子集（:32） | 现状：不传 → 14 全扫；传单 platform → 1 个。**没有「勾选子集」契约**（`platform` 是单值） | 本设计扩展 `platforms` 列表，付费支持子集 |
| D-7 | 验收「付费账号不传 → 仍查 **5 平台**」（:38） | 活路径付费不传 = **14 平台**（实测 14/14） | 订正为 14；若产品要 5，见拍板项 P-03 |
| D-8 | 交接卡未提及前端实际调用 | 前端 `handleCheck` 调 `observe`（无 platform），平台下拉是死 UI；且 `observe` **恒 503** | 见 §5 裁决 + §2.3 |
| D-9 | 交接卡未提及 `/track`、`/rescan` 无配额闸 | 实跑发现两者无闸，`/track` 可让免费用户打 14 次 Jina | 见拍板项 P-02（建议纳入） |
| D-10 | 交接卡未提及 `/platforms` 重复注册 | 实跑发现重复路由，第二个不可达 | 记录，建议实现卡顺手删除死路由或改名 |

---

## 12. 需拍板项（含推荐默认值）

| # | 事项 | 候选 | **推荐默认值** | 影响 | 决策人 |
|---|---|---|---|---|---|
| P-01 | 免费档单平台落在哪个端点 | A: `/citation/check`；B: `/citation/observe` 加 platform | **A（本设计默认实现口径）** | A 需要前端 `handleCheck` 切换 + observe 503 独立修复；B 无成本收益 | 产品（江予）/ 指挥官 |
| P-02 | `/citation/track`、`/rescan` 是否纳入本次强制范围 | 纳入 / 另开卡 | **纳入**（否则免费用户可绕开 check 限制，直接 14 次 Jina） | 改 2 个端点 + 2 个测试；影响面小 | 指挥官 |
| P-03 | 付费档「全平台」到底是 14 还是 5 | 14（现状）/ 5（产品口径候选） | **14（现状不变）**——本卡硬约束是「不改付费档」；若产品要 5 需另立卡并同步成本变化 | 5 会让付费能力下降且与「不改付费档」冲突 | 产品（江予） |
| P-04 | 免费多平台请求处理方式 | 400 / 裁剪取第一个 | **400**（诚实、可测、退款已验证） | 裁剪会让用户误以为全查 | 架构（本卡定）+ 产品知会 |
| P-05 | 前端平台选项与档位的数据来源 | seo store `planName` / 后端 `GET /citation/platforms` 下发 | **后端下发 `tier.allowed_platforms`**（避免用户级 seo_quota 与组织级 org.plan 不同源） | 需后端端点小改 + 前端直接消费 | 架构 |
| P-06 | `observe` 恒 503 是否在本轮修 | 顺带修 / 另开卡 | **顺带修一行**（`getattr(settings, ...)` 直接用模块全局；当前 `'settings' in dir()` 是明确 bug） | 修好后 observe 可用，但本卡主链路已切 check | 指挥官 |
| P-07 | youcom/phind 的显示名/搜索 URL 是否进入 `FREE_TIER_PLATFORMS` | 是 / 否 | **是**（Jina 检索与平台无关，标签仅用于结果命名） | 仅前端展示名 | 产品知会 |
| P-08 | 是否把 BUG-02（`66abd42c`）的 Jina 响应解析修复一并带回 | 一并带回 / 另开卡 / 不处理 | **另开卡**（不在本卡 1/5 成本口径的授权范围内；但必须在本卡回执里显式登记该已知限制，避免「改完仍全未引用」被误判为本卡失败） | 不改调用次数，改的是 `was_cited` 正确性；混入会让 diff 超出「免费档单平台」授权面 | 指挥官 + 产品 |

---

## 13. ADR（架构决策记录）

### ADR-001：免费档平台集用独立常量 `FREE_TIER_PLATFORMS`，不改 `AI_PLATFORMS`
**状态**：已接受
**背景**：产品要「5 选 1」，活路径 `AI_PLATFORMS` 14 个中只有 3 个在 5 选名单；youcom/phind 只在死路径。
**决策**：新增独立白名单常量，免费档校验走它；付费全扫仍走 `AI_PLATFORMS`（14）。
**后果**：付费 Jina 成本零变化；免费档可 5 选 1；需维护两个字典（5 项 + 14 项，可加一致性测试保证 5 ⊂ 14 ∪ 显式例外）。

### ADR-002：免费档单平台强制落在 `POST /citation/check`
**状态**：已接受（备选 observe 加参已记录，见 §5.3）
**背景**：前端实际调 observe，但 observe 无平台维度且恒 503；成本问题只存在于 check 的 14 平台全扫。
**决策**：check 端点内按 `quota.subject.plan` 强制；前端切到 check。
**后果**：前端结果映射需重写；observe 503 作为独立缺陷处理（P-06）。

### ADR-003：plan 判定用 `QuotaInfo.subject.plan`，且以 `== "free"` 失败闭合
**状态**：已接受
**背景**：档位有 org 级（配额引擎）与用户级（seo_quota）两个来源；未知 plan 已被 `_normalize_plan` 降级 free。
**决策**：强制点只读 `QuotaInfo.subject.plan`；`is_free = plan == "free"`。
**后果**：脏数据/未知 plan 按最严档处理；前端展示口径不参与鉴权。

### ADR-004：多平台请求返回 400 而非静默裁剪
**状态**：已接受
**背景**：交接卡允许二选一。
**决策**：400 `FREE_TIER_SINGLE_PLATFORM`，依赖 middleware 退款保证净扣 0。
**后果**：用户得到明确反馈；需一条「400 后 usage 不变」的测试。

### ADR-005：Jina 计数口径 = `_search_with_jina` 调用次数
**状态**：已接受
**背景**：需要可测试、不可伪造的成本度量；生产 Jina 不应被测试调用。
**决策**：测试用 monkeypatch 计数；observe 路径按端点内 `httpx.get` 次数计。
**后果**：成本度量与实现绑定（重构 `_search_with_jina` 需同步测试），但可稳定回归。

---

## 14. 技术风险

| 风险 | 影响 | 应对措施 |
|---|---|---|
| 前端切到 check 后，语义从「观察」变为「检测」 | 用户/产品可能认为违反 F8「不声称 AI 引用」的诚实口径 | check 响应已带 `claim_level: web_search_signal_only` + `honesty_notice`（`:160-172`、`:198-208`）；前端必须原样展示 disclaimer |
| `planName`（seo_quota）与 `org.plan`（配额）不同源 | 前端显示 free 但后端按 pro 放行，或反之；用户困惑 | 后端下发 `tier.allowed_platforms`（P-05）；前端不自行判档 |
| `/track`、`/rescan` 无闸 | 免费用户绕过 check 直接打 14 次 Jina | P-02 纳入；若暂不纳入，实现卡须在文档与回执中明确残留风险 |
| `check_citation` 的未知平台静默回落 doubao（`:228`） | 免费档传非法 id 会得到「豆包」结果而非 400 | §4.1 先校验再调用；`platform_name` 断言测试 |
| 免费档 400 被 middleware 以外的路径吞掉 | 配额净扣 1 | 只走 HTTPException 出口（不 return 错误体），保证 `status_code` 存在；补 usage 不变测试 |
| 三个 Jina 调用路径（check/track/rescan）改造不一致 | 成本回落 | 统一收敛到 `scan_platforms(platform_ids)` + 一个 `_resolve_effective_platforms(plan, requested)` 纯函数；三处共用 |
| observe 503 修复后被前端继续使用 | 与本卡 check 主链路产生双入口 | P-06 明确 observe 的定位（快速观察）或干脆下线；不要两个入口都改 |
| `was_cited` 恒 `False`（BUG-02 未合入，§2.5） | 平台数改对了但「结果全未引用」，会被误判为本卡回归 | P-08：另开卡带回 `66abd42c`；本卡回执「已知限制」必须写明，QA 不得因此判本卡失败 |
| 免费档 5 个标签里 `youcom`/`phind` 与 `AI_PLATFORMS` 命名空间重叠风险 | 未来若有人把 youcom 加进 `AI_PLATFORMS`，付费全扫会悄悄 14→16 | ADR-001 附一致性测试：`AI_PLATFORMS` 键数必须恒为 14（或断言 `FREE_TIER_PLATFORMS` 与 `AI_PLATFORMS` 的差集就是 `{youcom, phind}`） |

---

## 15. 下游交接指引

### backend（实现卡）
1. `backend/services/citation_tracker_service.py`：新增 `FREE_TIER_PLATFORMS`、`FREE_TIER_DEFAULT_PLATFORM`；新增 `scan_platforms(content, title, keywords, platform_ids)`；`check_citation` 的平台解析不回落 doubao。
2. `backend/routers/citation_tracker.py`：`CitationCheckRequest` 增 `platforms: Optional[List[str]]`；`check_citation` 端点按 §4.1 解析；`/track`、`/rescan` 按 P-02 挂闸并复用同一解析；删除 `:878` 死路由（或改名）。
3. 测试：`backend/tests/unit/test_citation_single_platform.py`（新）+ `test_qa1016_quota_refund.py` 回归（§6.2 用例）。
4. 不改 `AI_PLATFORMS`、不改 `pricing.json`、不改配额数值。

### frontend（实现卡）
1. 按 §9.2 F-1～F-7；平台选项优先用后端下发（P-05）。
2. `handleCheck` 从 `observeCitation` 切 `checkCitation`，重写结果映射。
3. vitest（Node ≥22.12）。

### qa（验收卡）
1. 按 §10 九条验收 + §6.2 四条配额用例 + §8 计数断言（打桩）。
2. 验 `/citation/track` 免费绕行是否已封（P-02 落地后）。
3. 验前端免费单选/付费多选与「升级可全平台」提示。
4. 回归 `test_qa1016_quota_refund.py`、`test_quota_gate.py`。

---

## 16. 只读核实自证

- 本轮**未修改任何业务代码**；唯一新增文件为本设计文档（`docs/design/architecture-citation-check-single-platform-2026-11-04.md`）。
- 实测脚本位于 scratch（`~/.hermes/profiles/architect/cache/scratch/`），不在仓库内。
- 未打生产 Jina（全部 monkeypatch `CitationTracker._search_with_jina` 打桩计数）。
- `github/develop` 写作时复核仍为 `52de98d68b058933ae45b0f8c6d9355547d8532e`，未前进，无需 rebase/merge。
- 收尾时 `git status --porcelain` 实测输出（仅一行，即本设计文档）：

```text
$ git -C /Volumes/software/new-code/autograph-acp-backend status --porcelain
?? docs/design/architecture-citation-check-single-platform-2026-11-04.md
```

---

## 17. 本卡验收自检（逐项对位）

### 17.1 文档必含内容 ①～⑨

| # | 要求 | 本文档位置 |
|---|---|---|
| ① | 活路径代码地图（file:line） | §1.1–§1.7（端点表 12 条 + service 表 + 配额表） |
| ② | 平台集口径裁决 | §3（ADR-001：独立 `FREE_TIER_PLATFORMS`，不改 `AI_PLATFORMS`） |
| ③ | 请求/响应契约（字段级） | §4.1 请求解析伪码、§4.2 两分支响应、§4.3 错误契约 |
| ④ | 免费/付费强制点（函数 + plan 判定） | §6.1（`citation_tracker.py:128 check_citation` 内，用 `quota.subject.plan == "free"`） |
| ⑤ | 配额扣减/退款与「不重复扣」证据 | §6.2（时序图 + 4 条证据 + `_refunded` 幂等 + 既有测试） |
| ⑥ | Jina 调用计数方法 | §7（口径 = `_search_with_jina` 调用次数 + 可复跑命令 + 原始输出） |
| ⑦ | 前端映射与改动点清单 | §9.1 现状映射、§9.2 F-1～F-7、§9.3 档位不同源风险 |
| ⑧ | 逐条对应交接卡 9 条验收 | §10 |
| ⑨ | 需拍板项 + 推荐默认值 | §12（P-01～P-07） |

### 17.2 任务卡验收勾选项

| 勾选项 | 结论 | 证据 |
|---|---|---|
| 设计文档落盘到指定路径 | ✅ | 本文件 |
| 每个事实带 `file:line` 或实跑输出，禁止「据交接卡」 | ✅ | 全文；§11 专门列与交接卡的差异 |
| 免费档改前单次最坏 Jina 次数 + 改后目标值 | ✅ **14 → 1** | §1.4、§1.8、§7、§8 |
| 付费档「不传 platform」实际扫描平台数 / Jina 数 | ✅ **14 个 / 14 次** | §1.8 `[1] plan=pro platform=None` |
| 明确「免费只查 1 个平台」落在哪个端点（选一，不含糊） | ✅ **`POST /citation/check`**（备选 observe 已记录并否决） | §5.2 / §5.3 / ADR-002 / P-01 |
| free 可选平台集如何定义且不改付费档 | ✅ 独立白名单 `FREE_TIER_PLATFORMS`（5 项），`AI_PLATFORMS` 保持 14 | §3.2 / ADR-001 |
| 只读核实：除设计文档外无改动 | ✅ | §16 `git status` 输出 |
