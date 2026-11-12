# OpenSEO 托管 MCP Phase 1 · 结单与独立复核报告

- 卡：`t_b690ae0a`（编排指挥卡，assignee=orchestrator）
- 执行：编排方（凌霄）· 2026-11-13 00:0x CST
- 分支：主仓 `develop`（**未新建分支、未改任何业务代码**）
- 上游兄弟卡（均已 done）：OS-01 `t_11b787e3` / OS-02 `t_bf872192` / OS-03 `t_50265dd3` / OS-04 `t_18150c99`

---

## 0. 一句话结论

**Phase 1 的 NO-GO 判定经编排方 2026-11-13 独立实跑复核后仍然成立；本指挥卡因 worker 崩溃遗留的 blocked 状态已收口为 done。**
Phase 2 薄适配器**不启动**（解锁条件未变）。4 份 OS 报告已入库并补「历史状态 + 复核结论」归档说明。

## 1. 为什么这张卡之前挂着（不是业务阻塞）

卡状态 `blocked` 的真实原因是 **worker 进程崩溃**：

```
run #33 crashed  pid 73918 exit 1   （Gateway disconnected）
run #35 crashed  pid 80369 exit 130  （Gateway disconnected）
gave_up: consecutive_failures=2 / failure_limit=2
```

⚠️ 关键事实：**崩溃发生时，分解产物已全部落盘且完好** —— 4 张子卡全部 done、终态报告已产出。
即「卡 blocked」是**编排进程被打断**的残留，**不是**调研遇上了真实阻塞。
按编排纪律（崩溃后先核产物是否已落盘，不重复烧接口），本轮**未重开任何子卡**。

## 2. 独立复核（不采信 2026-10-25 的自检结论，全部重跑）

### 2.1 鉴权实证（OS-01 核心判据）—— 今日仍成立

| 探针 | 2026-11-13 实测 | 与 2026-10-25 报告一致？ |
|---|---|---|
| `POST https://app.openseo.so/mcp` `initialize`（无鉴权） | **HTTP 401，size=0** | ✅ 一致 |
| 同上 + 占位 `oseo_` key（Bearer） | **HTTP 401** + `{"error":"invalid_api_key","error_description":"The provided API key is invalid, expired, or disabled"}` | ✅ 一致 |
| `GET /.well-known/oauth-authorization-server` | **HTTP 200** | ✅ 一致 |

⇒ **「鉴权形式（Bearer / x-api-key）正确、根因是无可用 `OPENSEO_API_KEY`」今日仍成立。**

### 2.2 no-go 首要判据 —— 未解除

- 本机进程环境：**无** `OPENSEO_API_KEY`、**无** `DATAFORSEO_API_KEY`。
- 全仓 `.env*` 扫描：**无**含上述任一变量名 ⇒ 凭据**不在仓库内**（也符合「禁止把密钥落盘」的原始约束）。
- ⇒ 设计 §3 no-go 首条「无密钥且无法 OAuth」**仍然命中**；go 四条必要条件中 **① 鉴权 / ② 关键词真实字段返回 仍不满足**。
- ⇒ **性质仍是「因凭据缺失导致的 no-go，非技术不可行」**。

### 2.3 字段映射（OS-02）—— 逐项重跑，主体仍准确

以只读脚本 + 权威解释器 `backend/venv/bin/python`（`env -u PYTHONPATH -u VIRTUAL_ENV`）导出：

| 项 | 报告（2026-10-25） | 今日实跑 | 判定 |
|---|---|---|---|
| `keyword_research`（prefix `/api/v1/keywords`）端点 | 7 个 | **7 个，逐字相同** | ✅ |
| `seo_keywords`（prefix `/api/v1/seo/keywords`）端点 | 6 个 | **6 个，逐字相同** | ✅ |
| `KeywordExpandRequest` | `seed_keyword / max_results=50 / language='zh'` | 同 | ✅ |
| `KeywordDifficultyRequest` | `keyword / target_url=None` | 同 | ✅ |
| `KeywordGroupRequest` | `keywords / strategy='semantic'` | 同 | ✅ |
| `KeywordReportRequest` | `seed_keyword / max_keywords=100` | 同 | ✅ |
| `KeywordCompareRequest` | `keywords` | 同 | ✅ |
| `FanoutRequest` | `seed_keyword / clusters / existing_questions / max_per_cluster=3` | 同 | ✅ |
| `FanoutItem` | `cluster / text / source='ai_inferred' / verified=False` | 同 | ✅ |
| `expand_keywords` 返回键 | `seed_keyword / timestamp / keywords / categories / intent_distribution` | 同 | ✅ |

**⇒ 13 个端点 + 9 个模型 + 5 个返回键 = 逐项全对。**

⚠️ **唯一失效的一条**：报告 §2.3 如实记录的「`strategy="topic"` 与 `"semantic"` 实现完全相同、主题聚类未真正实现」
⇒ **已被后续实现超越**（`t_ac33a82e` 修复已合入；今日 `keyword_research_service.py` 有 `strategy == "topic"` 独立分支）。
**该条不得再作为现状缺陷引用。**

### 2.4 语义对照（OS-03）—— 结论不受后续实现影响

OS-03 的「是否可混用」全为「否」，其依据是**测量对象 / 采集主体 / 分母 / 失败语义**四层**结构性**差异，
**不是**随实现漂移的字段清单 ⇒ 后续实现不会翻转该结论。

⚠️ **但必须记录后续变更**（`727d85fb` ACP-02，2026-11-04）：

| 变更 | 影响 |
|---|---|
| 免费档 `/citation/check` 强制单平台（默认 perplexity），传 ≥2 个 → **400 `FREE_TIER_SINGLE_PLATFORM`** | 平台覆盖收窄 |
| 请求新增 `platforms`；响应新增 `total_platforms_checked / effective_platforms / tier_applied` | 契约扩展 |
| 未知平台由「静默回落豆包」→ **400 `UnknownCitationPlatformError`** | 错误语义收紧 |
| `/track` `/rescan` 补配额闸 | 计费面收口 |

⇒ **未改变测量对象**（仍是「网页检索命中」），**「不可混用」结论不受影响**；平台维度收窄只会**加强**该结论。

**现状回归**（worktree `@ develop 566e3d00`，`env -u PYTHONPATH -u VIRTUAL_ENV` + 主仓 venv）：
`test_citation_verify_api.py` / `test_citation_observation.py` / `test_citation_single_platform_free.py` / `test_citation_single_platform.py`
⇒ **41 passed / 0 failed**。

⚠️ 报告中的 `backend/tests/api/test_citation_check_api.py` **已被重命名为 `test_citation_verify_api.py`**（38 → 现文件用例数已变），复跑勿按旧名取文件。

### 2.5 服务商状态 —— 仍活跃，非死项目

| 项 | 2026-11-13 实测 |
|---|---|
| `https://openseo.so/docs/mcp` | **HTTP 200** |
| `https://openseo.so/docs/ai-visibility` | **HTTP 200** |
| `https://app.openseo.so/mcp` | 401（鉴权网关，符合预期） |
| `every-app/open-seo`（GitHub） | **archived=false**、最近推送 **2026-11-11T18:19:37Z**、**MIT**、27,451 stars |

⇒ **该候选仍有价值**，不因「本轮 no-go」而作废。

## 3. 产出与入库

- 4 份 OS 报告**早已在 develop 上**（提交 `385a278b`，2026-11-09 从 `research/openseo-mcp-2026-10-25` 摘取纯文档部分；
  该分支的**代码**部分经 `git cherry` + 当前 develop 实跑判定已被超越，**不合入**）。
- 本轮改动：**为 4 份报告补「归档说明（2026-11-13 复核）」banner**，逐份写明
  「哪些结论今天仍成立 / 哪些已被后续实现超越 / 行号仅对基准 SHA 有效」。
- 第 5 份（`keyword-domain-preexisting-bugs-2026-10-25.md`）**不加该 banner** ——
  它记录的是**已修复**的两个缺陷（今日实测：fanout 硬编码桩已移除、group 三 strategy 均已实现），
  属「已修复的历史」，不是「不得作为现状依据」的历史快照。

**敏感扫描**（4 份文件实际字节）：私钥块 / JWT / DSN / AWS AK / GitHub PAT / OpenAI key / 内网 IP / 星号 ⇒ **全部 0 命中**。

## 4. 终态判定

| 项 | 判定 |
|---|---|
| Phase 1 go/no-go | **NO-GO（凭据缺失）** —— 经 2026-11-13 独立复核成立 |
| Phase 2 薄适配器 | **不启动** |
| 本指挥卡 | **done**（产物齐备；此前 blocked 系 worker 崩溃残留，非业务阻塞） |
| 文档入库 | 已补归档说明并提交 |

## 5. 解锁路径（唯一需要外部动作的一步）

**提供 `OPENSEO_API_KEY`，或代为完成一次 OAuth 浏览器授权**（授权端点强制 302 → `/sign-in`，需人工交互）。

解锁后重跑：**OS-01 → OS-02 / OS-03 → OS-04**，即可得到含**真实数值**（volume / difficulty / CPC / intent）的 go 结论。

⚠️ 届时必须注意（避免重蹈本次的历史快照问题）：
- 需**同时**复核 OS-02 报告里已失效的 `strategy="topic"` 一条是否仍成立；
- OS-03 的 ACP-02 平台收窄需计入「可覆盖平台数」的评估；
- 真值字段与 [源码]/[文档] 级字段必须分开记，不得混用。

## 6. 遗留（非本卡边界）

- 4 份报告内的**行号**已随 P1b / P2 / ACP-02 重构漂移 ⇒ banner 已标注「行号仅对基准 SHA 有效」。
- 本轮**未**创建任何分支、**未**改任何业务代码、**未**动 `.env*`、**未** push/merge 分支 `research/openseo-mcp-2026-10-25`。
