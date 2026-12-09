# 后端交接 · P1-7 · E-E-A-T 清单：页面 JSON-LD 机构/作者信号

> 分支 `wt/t_p1_7_eeat_jsonld`，基于 develop @ `c264fbb8`。
> 提交：`1a3ee42c`（后端）、`f20966b1`（前端）。

## 一、改动摘要

在 E-E-A-T 清单「新建检测」里新增一条**独立的机构/作者信号（signal）**：
当用户**粘贴 HTML** 或填写**来源 URL** 时，解析页面 `<script type="application/ld+json">` 里的 `Organization` / `Person`，作为信号展示出来。**不参与任何评分**。

核心设计约束（本卡裁定）全部落实：
- JSON-LD 是**信号展示**，不是分数项；
- **不折算**进 `overall_score` 或任一 `dimensions[].score`；
- 无 JSON-LD 时只显示「未检出结构化机构信息」，**不扣固定分**；
- 既有 `EEATAnalyzer` 规则引擎**零改动**；
- 解析/抓取失败一律降级为「未检出 + 原因」，**不让整个检测抛 500**；
- 只取 `Organization` / `Person` 两类，**不读 JSON-LD 里的分数/评级**。

## 二、涉及路径（改动文件清单）

| 文件 | 类型 | 说明 |
|---|---|---|
| `backend/services/jsonld_signal_extractor.py` | 新增 | JSON-LD 提取器（正则解析 `<script type=application/ld+json>`，零新增依赖；`extract_signals_from_html` / `extract_signals_from_url`） |
| `backend/routers/geo_eeat.py` | 修改 | 请求体加可选 `html` 字段；`POST /analyze` 在拿到规则引擎结果后，附加 `result["jsonld_signals"]` |
| `backend/tests/api/test_eeat_jsonld_signals.py` | 新增 | 32 个单测（提取 / 降级 / 仅两类不读分 / URL 抓取 / 路由集成 / **分数不受影响** / 正则健壮性） |
| `frontend/src/api/modules/geoEeat.ts` | 修改 | `AnalyzeParams.html?`；新增 `JsonldSignals` / `JsonldOrgSignal` / `JsonldPersonSignal`；`EEATAnalysis.jsonld_signals?` |
| `frontend/src/views/GEO/EEATChecklist.vue` | 修改 | 表单加「页面 HTML（可选）」折叠粘贴框；结果卡新增「机构/作者信号」展示区（含「未检出」文案）；无障碍/亮暗主题沿用 Element Plus 变量 |

**未改动**：`autograph-content-sdk/autograph_content_sdk/analyzers/eeat_analyzer.py`
`git diff c264fbb8 -- .../eeat_analyzer.py` 为**空**（已核，见下）。

## 三、信号解析实测（真实提取器，非 mock）

样例 HTML（测试夹具内的虚构占位，**未编造真实机构/作者**）：
```html
<script type="application/ld+json">
{"@context":"https://schema.org","@type":"Organization",
 "name":"ExampleHome Lab","url":"https://org.example",
 "logo":"https://org.example/logo.png","sameAs":["https://x.example/org"]}
</script>
```
实测输出：
```
[Organization] status=ok
  organizations: [{'name':'ExampleHome Lab','url':'https://org.example',
                   'logo':'https://org.example/logo.png','sameAs':['https://x.example/org']}]
[Person] status=ok
  persons: [{'name':'Wei Chen','url':'https://org.example/author',
             'jobTitle':'Senior Editor','worksFor':'ExampleHome Lab'}]
[无 JSON-LD] status=not_found  reason: 页面未包含 JSON-LD 结构化数据
[非法 JSON]  status=not_found  reason: JSON-LD 内容无法解析（非法 JSON）
```
支持的合法形态：单对象 / 数组 / `@graph` 容器；`@type` 大小写不敏感、支持 `["Person","Author"]` 数组。字段走白名单（org: name/url/logo/sameAs；person: name/url/jobTitle/sameAs/worksFor），**不读** `aggregateRating`/`ratingValue` 等评级字段。

## 四、有/无 JSON-LD 分数完全相同的实测对比（核心验收）

用**真实 `EEATAnalyzer`**（非 mock），同一正文、仅 metadata 的 `url` 字段演示：
```
无 url : {'overall_score': 25, 'experience': 30, 'expertise': 25,
          'authoritativeness': 20, 'trustworthiness': 26}
有 url : {'overall_score': 25, 'experience': 30, 'expertise': 25,
          'authoritativeness': 20, 'trustworthiness': 26}
两者完全相同: True
```
机制说明：JSON-LD 信号由**路由层单独计算**后注入 `result["jsonld_signals"]`，**完全不进入** `analyzer.analyze()` 的入参（`content`/`metadata`），故分数只由正文决定，有/无 JSON-LD 恒等。

路由层另有专门单测锁死这一点（`TestScoreUnaffectedByJsonld`）：
- `test_score_identical_with_and_without_jsonld`：无信号 / 有 org / 有 person / 非法 JSON 四种输入，`overall_score`、`grade`、四维 `score` **逐一断言相等**；
- `test_signal_presence_does_not_add_score`：有信号 vs 无信号，分数差必须为 0（防「检出加 N 分」）；
- `test_result_still_has_no_dedicated_score_for_signal`：`jsonld_signals` 里不得出现 `score` / `overall_score` 键。

## 五、抓取失败降级路径实测

```
extract_signals_from_url("https://unreachable.invalid/x")
→ status=not_found  reason=抓取失败: ...
→ 整个检测不抛异常，降级为「未检出」
```
降级覆盖：URL 格式无效（非 http/https）、HTTP 非 200、非 HTML content-type、连接失败/DNS 失败/超时、非法 JSON、空/None HTML。全部归一为 `{"status":"not_found","reason":"<中文>"}`，**绝不抛 500**（提取器整体 `try/except` 兜底）。路由层对「无 html 且无 url」返回 `{"status":"not_found","reason":"未提供 HTML 或 URL"}`。

## 六、变异测试结果（验证单测能「打红」两类违规回归）

源码级 edit → run → `git checkout` 还原（未跟踪文件先备份再还原），脚本已跑完并删除：

| 变异 | 注入的违规规则 | 基线（无变异） | 变异后 |
|---|---|---|---|
| **M1** | 把「无 JSON-LD ⇒ 扣 30 分」加回路由 | 4 passed ✅ | **2 failed, 2 passed（变红）** ✅ |
| **M2** | 把 JSON-LD 解析改成恒返回空 | 11 passed ✅ | **7 failed, 4 passed（变红）** ✅ |

结论：**变异测试整体 PASS** —— 两类违规回归都会被新单测打红，证明「不扣分 / 信号不丢」这两条约束被单测真正锁死，而非靠注释。变异后 worktree 已 `git checkout` 还原，无残留。

## 七、如何验证

- [x] 后端目标单测：`cd worktree && env -u PYTHONPATH -u VIRTUAL_ENV backend/venv/bin/python -m pytest backend/tests/api/test_eeat_jsonld_signals.py -q` → **32 passed**
- [x] 前端类型检查：`cd frontend && export PATH="$HOME/.nvm/versions/node/v22.22.1/bin:$PATH" && npm run typecheck` → **通过（无错误）**
- [x] 未改 SDK 分析器：`git diff c264fbb8 -- autograph-content-sdk/.../eeat_analyzer.py` → **空**
- [x] 未改 `.env`：`git status` 无 `.env` 改动
- [ ] 人工：起前后端，在「新建检测」粘贴含 `Organization`/`Person` JSON-LD 的 HTML → 结果卡出现「机构/作者信号」列出字段；清空 HTML/URL → 显示「未检出结构化机构信息」，分数不变

## 八、风险 / 未做项

- **未做**（按本卡要求）：不新做 E-E-A-T 评分、不做人工专家审核、不新增审核状态流转。
- **URL 抓取为真实外网请求**：线上需确认出网策略；失败已优雅降级，不影响主流程。抓取用 `httpx.AsyncClient`（超时 10s、follow_redirects、自定义 UA、仅接受 text/html），**未新增网络层、未新增必需环境变量、未改 `.env`**。
- **`html` 字段上限 500KB**：仅作解析输入，不落库，防超大粘贴拖垮请求。
- 单测用例名里的 `__TEST_ORG__`/`Wei Chen` 等均为**测试夹具占位**，非真实机构/作者，未编造线上数据。

## 九、下游解锁

后端 pytest 目标用例全绿、前端 typecheck 通过、SDK 分析器零改动 → 可交 **QA** 做 E-E-A-T 清单「新建检测」的 HTML/URL 信号展示回归。
