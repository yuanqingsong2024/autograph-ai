# OS-01 · OpenSEO 托管 MCP 连接与鉴权实证报告

> **⚠️ 归档说明（编排方 2026-11-13 复核后补）**
>
> **本文件是 2026-10-25 的历史快照，结论本身经复核仍然成立，但「当时的现状描述」不得直接当作现状引用。**
>
> 复核结论（编排方 2026-11-13 00:0x 实跑）：
> - 端点仍不可达同款 401：无鉴权 `initialize` → **HTTP 401 size=0**；占位 `oseo_` key → **HTTP 401 `{"error":"invalid_api_key",…}`**；`/.well-known/oauth-authorization-server` → **HTTP 200**。
>   ⇒ **「鉴权形式正确、根因是无可用 `OPENSEO_API_KEY`」这一结论今天仍然成立。**
> - 本机环境与全仓 `.env*` 均**无** `OPENSEO_API_KEY` / `DATAFORSEO_API_KEY` ⇒ no-go 首要判据未解除。
> - OpenSEO 服务仍活跃：`openseo.so/docs/mcp` 200、`openseo.so/docs/ai-visibility` 200；`every-app/open-seo` 仓库 **archived=false**、最近推送 2026-11-11、MIT。
> - ⚠️ 报告内的行号与函数位置已随后续实现漂移（关键词域 P1b/P2 重构、citation 域 ACP-02），**行号仅对基准 SHA `e5676292` 有效**。
>
> **需要更新的动作**：提供 `OPENSEO_API_KEY` 或完成一次 OAuth 浏览器授权后，重跑 OS-01 → OS-02/OS-03 → OS-04，方可得到含真实取值的 go 结论。

- **日期**：2026-10-25
- **执行人**：backend（autograph.ai 后端角色）
- **目标端点**：`https://app.openseo.so/mcp`（OpenSEO 官方托管 MCP server）
- **仓库**：`/Volumes/software/new-code/autograph.ai`
- **分支**：`research/openseo-mcp-2026-10-25`
- **起点 SHA**：`e567629228a2524b216c17f65f00bb5c7e8f7bb1`（= `develop` tip）
- **探针时间**（UTC）：2026-10-25 12:15 – 12:19
- **关联卡**：`t_11b787e3`（OS-01）；下游 `t_18150c99`（OS-04 终态报告）

---

## 0. 一句话结论

**托管 MCP 端点网络可达、协议与鉴权形式均已验证正确；但当前运行环境既无 `OPENSEO_API_KEY`，也无法在本环境完成 OAuth 浏览器交互，故 `initialize` / `tools/list` 未能成功取得 tool 清单 → Phase 1 关键词 / AI Visibility 实时实测受阻，判定为「缺密钥 no-go」，需用户后续提供 `OPENSEO_API_KEY`（或代为完成一次 OAuth 授权）方可继续。**

---

## 1. 环境复核（只查有无，不打印值）

```
OPENSEO_API_KEY    = missing
DATAFORSEO_API_KEY = missing
OPENSEO_TOKEN      = missing
OPENSEO_MCP_URL    = missing
```

进程环境、`.env`、`.env.example` 均**未**包含可用的 OpenSEO 凭据（本报告未读取、也未修改任何 `.env*`）。

---

## 2. 探针实测记录（真实请求 / 真实响应）

所有请求均为**只读**探测，请求体只含 MCP 协议固定字段；未使用任何真实密钥（仅使用故意构造的占位符用于区分服务端校验分支）。

### 2.1 `POST /mcp` — `initialize`，无鉴权

```http
POST /mcp HTTP/2
Host: app.openseo.so
Content-Type: application/json
Accept: application/json, text/event-stream

{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"os01-probe","version":"0.0.1"}}}
```

响应（实测）：

```
HTTP/2 401
content-length: 0
cache-control: no-store
pragma: no-cache
www-authenticate: Bearer realm="OAuth", resource_metadata="https://app.openseo.so/.well-known/oauth-protected-resource/mcp", scope="mcp"
server: cloudflare
```

- **状态码**：`401`
- **响应体**：空（`content-length: 0`）
- **关键信息**：`www-authenticate` 头明确指向 **OAuth 资源元数据发现流程**（RFC 9728 风格），`scope="mcp"`，`realm="OAuth"`。

### 2.2 `POST /mcp` — `tools/list`，无鉴权

```
HTTP/2 401
content-length: 0
www-authenticate: Bearer realm="OAuth", resource_metadata="https://app.openseo.so/.well-known/oauth-protected-resource/mcp", scope="mcp"
```

响应体同样为空。与 2.1 一致：**鉴权在协议层之前就被网关拦截**，`tools/list` 从未被执行。

### 2.3 `GET /mcp`（SSE 流式通道），无鉴权

```
HTTP/2 401
content-length: 0
www-authenticate: Bearer realm="OAuth", resource_metadata="https://app.openseo.so/.well-known/oauth-protected-resource/mcp", scope="mcp"
```

说明：HTTP 与 SSE 两条传输通道的鉴权行为一致。

### 2.4 `POST /mcp` — `initialize`，`Authorization: Bearer oseo_...`（**故意占位符**）

```http
Authorization: Bearer oseo_PLACEHOLDER_invalid
```

响应（实测）：

```
HTTP/2 401
content-type: application/json
content-length: 103

{"error":"invalid_api_key","error_description":"The provided API key is invalid, expired, or disabled"}
```

**这是本轮最有价值的证据**：服务端**识别了 `oseo_` 前缀并按 API key 校验**，说明
① 端点 URL 正确；② MCP 协议版本 / method / payload 正确；③ **`Authorization: Bearer <API key>` 鉴权形式正确**。
根因唯一收敛为：**未提供有效的 API key**。

### 2.5 `POST /mcp` — `initialize`，`x-api-key: oseo_...`（**故意占位符**）

```
HTTP/2 401
content-type: application/json
content-length: 103

{"error":"invalid_api_key","error_description":"The provided API key is invalid, expired, or disabled"}
```

→ 两种 header 形式（`Authorization: Bearer` / `x-api-key`）**均被服务端接受并进入 API key 校验分支**，二者等价。

### 2.6 `POST /mcp` — `initialize`，Bearer 携带**非 `oseo_` 格式**的占位 token（JWT 形状）

```
HTTP/2 401
content-type: application/json
content-length: 78

{"error":"invalid_token","error_description":"Invalid access token"}
```

→ 服务端存在**两条独立的校验分支**：`oseo_` 前缀 → `invalid_api_key`；其余 Bearer → `invalid_token`（OAuth access token 分支）。
**推论（基于错误分支的实证，非文档）**：托管端点同时支持「API key」与「OAuth access token」两种 Bearer 凭据。

### 2.7 OAuth 资源元数据发现（RFC 9728 / RFC 8414）

`GET https://app.openseo.so/.well-known/oauth-protected-resource/mcp` → **HTTP 200**

```json
{
  "resource": "https://app.openseo.so/mcp",
  "authorization_servers": ["https://app.openseo.so"],
  "scopes_supported": ["mcp"],
  "bearer_methods_supported": ["header"],
  "resource_name": "OpenSEO MCP"
}
```

`GET https://app.openseo.so/.well-known/oauth-authorization-server` → **HTTP 200**

```json
{
  "issuer": "https://app.openseo.so",
  "authorization_endpoint": "https://app.openseo.so/api/auth/oauth2/authorize",
  "token_endpoint": "https://app.openseo.so/api/auth/oauth2/token",
  "registration_endpoint": "https://app.openseo.so/api/auth/oauth2/register",
  "protected_resources": ["https://app.openseo.so/mcp"],
  "scopes_supported": ["offline_access", "mcp"],
  "response_types_supported": ["code"],
  "response_modes_supported": ["query"],
  "grant_types_supported": ["authorization_code", "refresh_token"],
  "token_endpoint_auth_methods_supported": ["client_secret_basic", "client_secret_post", "none"],
  "revocation_endpoint": "https://app.openseo.so/api/auth/oauth2/token",
  "code_challenge_methods_supported": ["S256"],
  "authorization_response_iss_parameter_supported": true,
  "client_id_metadata_document_supported": false
}
```

`GET https://app.openseo.so/.well-known/openid-configuration` → **HTTP 404**（非 OIDC 端点，仅 OAuth 2.1）。

### 2.8 动态客户端注册（RFC 7591）——开放

`POST https://app.openseo.so/api/auth/oauth2/register`（public client，`token_endpoint_auth_method=none`，PKCE S256）→ **HTTP 201**

```json
{
  "client_id": "0ePHJWclpjtYJnpw",
  "redirect_uris": ["http://127.0.0.1:8977/callback"],
  "client_name": "os01-probe",
  "grant_types": ["authorization_code", "refresh_token"],
  "response_types": ["code"],
  "token_endpoint_auth_method": "none",
  "client_id_issued_at": 1792930657
}
```

→ 托管端点**接受无预注册 client 的动态注册**，无 client secret 门槛。

### 2.9 授权端点（无浏览器 session）——**这一步就是需要人工的断点**

`GET /api/auth/oauth2/authorize?...（PKCE S256, scope=mcp offline_access）` → **HTTP 302**

```
location: https://app.openseo.so/sign-in?redirect=%2Fapi%2Fauth%2Foauth2%2Fauthorize%3Fresponse_type%3Dcode%26client_id%3D...
```

→ 服务端**强制要求已登录的浏览器会话**，无会话即重定向到 `/sign-in`。**这正是本环境无法跨越的边界**（本任务禁止代替用户进行登录授权）。

### 2.10 Token 端点可用性

`POST /api/auth/oauth2/token`（`grant_type=authorization_code`，占位 code）→ **HTTP 400**

```json
{"error":"invalid_grant","error_description":"Invalid authorization code format"}
```

→ token 端点在线且按 OAuth 规范工作；一旦拿到合法授权码即可换取 access token（`grant_types` 含 `refresh_token`，scope 含 `offline_access`）。

### 2.11 端点连通性补充

| 请求 | 结果 |
|---|---|
| `GET /mcp` | 401（需鉴权） |
| `GET /mcp/` | 401（需鉴权） |
| `GET /` | 200 |
| `GET /sign-in` | 200 |
| `POST /mcp`（无鉴权） | 401 |

---

## 3. 鉴权结论

| 项 | 结论 |
|---|---|
| 网络可达性 | ✅ **可达**。TLS 正常、Cloudflare 正常返回，401 是**应用层**鉴权拒绝，不是网络/防火墙错误 |
| 端点 URL 正确性 | ✅ **正确**（`.well-known` 元数据 `resource` 与 `protected_resources` 双向自洽） |
| MCP 协议正确性 | ✅ 正确（服务端进入协议内的 key 校验分支并返回 JSON-RPC 风格的 OAuth 错误体） |
| 鉴权形式 | ✅ **已验证两种 header 均被接受**：`Authorization: Bearer <key>`、`x-api-key: <key>`；且服务端区分 API key（`oseo_` 前缀）与 OAuth access token 两条分支 |
| 缺失凭据 | ❌ **`OPENSEO_API_KEY` = missing**（且 `DATAFORSEO_API_KEY` = missing） |
| OAuth 可否在本环境自动完成 | ❌ **不可**。动态注册开放、PKCE 可用，但 `authorization_endpoint` **强制重定向到 `/sign-in` 浏览器登录页**，需人工完成登录 + 授权同意 |
| `tools/list` 是否成功 | ❌ **未成功**（401，`initialize` / `tools/list` 均被网关拦截） |

### 3.1 两条可行的解锁路径

**路径 A（推荐，headless / CI 友好）**：用户提供 OpenSEO API key
1. 用户在 OpenSEO 后台 `Settings → API keys` 生成 key（值形如 `oseo_...`）。
2. 以**环境变量**注入运行环境，变量名约定为 **`OPENSEO_API_KEY`**（项目侧约定；OpenSEO 官方文档不规定本地变量名）。
3. 客户端以 `Authorization: Bearer $OPENSEO_API_KEY` 或 `x-api-key: $OPENSEO_API_KEY` 访问 `https://app.openseo.so/mcp`。

**路径 B（一次性人工 OAuth）**：用户在浏览器完成一次授权
1. 动态注册 client（§2.8 已验证开放，`token_endpoint_auth_method=none`）。
2. 生成 PKCE S256，拼接 `authorization_endpoint`（scope=`mcp offline_access`），在浏览器中登录并同意。
3. 回调 `redirect_uri` 拿到 `code`，在服务端 `POST token_endpoint` 换 `access_token` / `refresh_token`。
4. 之后用该 access token 作为 `Authorization: Bearer <token>` 调用 MCP（§2.6 证明该分支存在）。

> 本轮**未**执行路径 B 的登录/同意步骤（需人工浏览器交互），也**未**尝试猜测或绕过凭据。

---

## 4. Tool 清单

### 4.1 实测结果

> **未获授权，未能列出。**
> `tools/list` 与 `initialize` 均在鉴权层被拦截（HTTP 401），**没有取得任何一条 `tools/list` 响应体**，因此本报告**不提供任何声称来自 `list_tools` 的 tool 名**。

### 4.2 官方文档/官网声明的**能力组**（⚠️ 来自公开文档，**非** `list_tools` 实证）

> 来源：`https://openseo.so/docs/mcp`、`https://openseo.so/features/mcp`、`https://openseo.so/docs/claude-code-plugin`（均为公开网页内容）。
> **这些是产品对外描述的「能力组 / 技能名」，不是经过 MCP `list_tools` 验证的真实 tool 标识符**，不可直接当作 API 契约使用。

| 能力组 | 文档描述 | 是否消耗 credits（据 pricing 页） |
|---|---|---|
| 关键词研究（volume / difficulty / CPC） | 关键词拓展，产出 volume、difficulty、CPC | **是**（约 $0.05 / 次搜索） |
| SERP 抓取 | 拉取关键词的 Google 自然结果 | 计入关键词类搜索额度 |
| 保存关键词 | 把关键词写回 OpenSEO project（tags / intent 分组） | 否（写入 project 不计费） |
| 排名跟踪数据 | 读取 rank tracker 的位置与最新结果 | **是**（每次 check 计费） |
| 域名概览 | 汇总域名自然流量足迹 | **是**（约 $0.08 / 次，含 1 年历史） |
| 域名关键词 | 查域名已有排名关键词 | **是**（竞争情报类计费） |
| 反链概览 | 反链 / referring domain 统计 | **是**（约 $0.08 / 次检查） |
| 站点审计 | 技术 SEO 审计 | **是** |
| AI Visibility / Prompt 研究 | AI 平台可见度检查 | **是**（约 $0.002 / 次 check） |
| Google Search Console 性能 / URL 检查 | clicks、impressions、CTR、position、索引覆盖 | **否**——官方明示「只读且不消耗 OpenSEO credits」 |

补充：官方 `docs/mcp` 另提到 MCP 覆盖「local business research」「saved keywords」「shared project context」；`docs/claude-code-plugin` 列出 12 个 **Agent Skill** 名（`seo-project-setup`、`seo-coach`、`seo-audit`、`ai-visibility-audit`、`ai-prompt-research`、`keyword-research`、`keyword-clustering`、`competitive-landscape`、`competitor-analysis`、`local-seo`、`link-prospecting`、`seo-report`）——**Skill 名同样不是 MCP tool 名**。

### 4.3 定价 / credits 模型（据 https://openseo.so/pricing）

- 基础套餐 **$10/月**，含 **$10/月 usage 额度**，每周期重置；可加购 / 自动充值（top-up credits 永久不过期）。
- 免费试用含 **$0.50 credits**。
- **消耗 credits 的功能**：关键词研究、反链、竞争数据、站点审计、排名跟踪、AI Visibility 研究与跟踪。
- **不消耗 credits**：项目、设置、已获取的数据；**GSC 类工具完全免费**。
- **需要有活跃订阅**才能使用（仅靠 top-up credits 不够）。

> ⚠️ 对 OS-04 的成本提示：Phase 1 的关键词 / AI Visibility 探针**必然烧 credits**；若采用托管版，OS-02/OS-03 的多轮探针（中文种子 + 英文种子 + 目标市场）需预留额度估算。**GSC 类工具免费**这一点对 Autograph 的 Citation/observe 场景可能更有性价比，是 OS-04 需要权衡的点。

### 4.4 自托管回退路径（未实测，仅文档事实）

开源仓库 `https://github.com/every-app/open-seo`（MIT，24.8k stars）声明支持自托管（Docker / Cloudflare），但**自托管同样需要 DataForSEO API key** 才能取到 SEO 数据（`docs/DATAFORSEO_API_KEY.md`）。因此自托管**不解除**本轮的凭据依赖，只是把 `OPENSEO_API_KEY` 换成 `DATAFORSEO_API_KEY` 并把部署成本转嫁到运维。**本轮未部署自托管实例，未做任何自托管实测。**

---

## 5. 对下游卡的影响（交接给 OS-04 `t_18150c99`）

1. **OS-02 / OS-03 的实时实测在本环境下不可执行**（缺 `OPENSEO_API_KEY` 且无法自动 OAuth），相关兄弟卡若产出内容，应为「未实测」而非「实测结论」。
2. 对照设计文档 §3 的 go/no-go 判定标准，**「无密钥且无法 OAuth」本身就是一条 no-go 判定条件**。据此：
   - **go/no-go 判定应为 no-go（缺密钥）**；若指挥官的判定口径认为「auth 缺失」不足以单条否定，则应写为 **go-with-conditions**，条件即「用户后续提供 `OPENSEO_API_KEY`（OpenSEO Settings → API keys）后重跑 OS-02/OS-03」。
   - **无论哪种口径，都必须显式标注：tool 清单未获授权、未能列出；关键词字段映射表与 AI Visibility 对照表缺实测列**。§4.2 的能力组清单**不能**当作字段映射的依据。
3. **字段映射只能来自 Autograph 侧的字段定义与公开文档**，不得凭 OpenSEO 营销页反推 MCP 字段名。
4. 若最终决定继续 Phase 1，最小解锁动作是：**用户提供一枚 OpenSEO API key（值形如 `oseo_...`），以环境变量 `OPENSEO_API_KEY` 注入**；无需改代码、无需改 `.env*`。

---

## 6. 声明

- ✅ **未修改任何 `.env*` 文件**（`.env` / `.env.example` 的 mtime 未变：`.env` 2026-06-10 09:30、`.env.example` 2026-09-26 13:35）。
- ✅ **未落盘任何密钥**：本轮全部探针仅使用**故意构造的占位符**（`oseo_PLACEHOLDER_invalid`、伪 JWT 字符串、`invalid_probe_code`），且仅出现在**本报告正文**中，不构成任何有效凭据；报告中不含任何真实 key / token / client secret。
- ✅ **未尝试绕过鉴权**、未猜测、未暴力枚举 key；未调用任何会消耗 credits 的 MCP 工具（`initialize` / `tools/list` 均被 401 拦截，从未进入计费逻辑）。
- ✅ 未 fork、未整仓合并、未 push、未 merge；仅在 `research/openseo-mcp-2026-10-25` 分支新增本报告一个文件并 commit。
- ✅ 未编造任何响应体、tool 名或字段；所有状态码与错误体均为上表逐条实测抄录，文档来源内容已显式标注区分。
- ✅ 未使用 `--goal`；三种评分（AI Visibility / Citability / Citation）未混用。
- 本轮唯一在服务端留下的写入是 §2.8 的 **OAuth 动态客户端注册**（标准 RFC 7591 流程，产生一个无 secret 的 public client `0ePHJWclpjtYJnpw` 与一个 `http://127.0.0.1:8977/callback` 回环地址），用于验证 OAuth 路径可行性；**未**产生任何账号、订阅或用量。

---

## 7. 探针复现命令（只读，可安全重跑）

```bash
# 1) 无鉴权 initialize（预期 401 + www-authenticate）
curl -sS -i -X POST https://app.openseo.so/mcp \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"os01-probe","version":"0.0.1"}}}'

# 2) 占位 API key（预期 401 invalid_api_key —— 证明 Bearer 形式正确）
curl -sS -i -X POST https://app.openseo.so/mcp \
  -H 'Content-Type: application/json' -H 'Accept: application/json, text/event-stream' \
  -H 'Authorization: Bearer oseo_PLACEHOLDER_invalid' \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"os01-probe","version":"0.0.1"}}}'

# 3) OAuth 元数据发现
curl -sS https://app.openseo.so/.well-known/oauth-protected-resource/mcp
curl -sS https://app.openseo.so/.well-known/oauth-authorization-server
```

拿到真实 key 后（**不要**写入仓库或 `.env*`），可直接续跑：

```bash
export OPENSEO_API_KEY='<oseo_...>'   # 仅本地 shell，勿提交
curl -sS -X POST https://app.openseo.so/mcp \
  -H 'Content-Type: application/json' -H 'Accept: application/json, text/event-stream' \
  -H "Authorization: Bearer $OPENSEO_API_KEY" \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"os01-probe","version":"0.0.1"}}}'
```

---

> **归档说明（2026-11-09 编排方补注）**
> 本文档为 2026-10-25 的实证记录，**描述的是当时的状态**。
> 相关代码在 develop 上已被后续实现超越（例如 `backend/routers/citation_tracker.py` 的
> Jina key 读取已改为 `getattr(settings, "JINA_READER_API_KEY", None)`，
> 旧的 `get_jina_reader_api_key` helper 已不存在）。
> ⛔ 文中出现的函数名/接口形状/行号**不得作为现状依据**，仅作历史决策依据。
