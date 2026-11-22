# BUG-VERCEL-01 · frontend/vercel.json 占位符修复交接

> 任务：t_f0772e47 ｜ 分支：wt/bug-vercel-frontend ｜ 完成人：frontend
> 结论一句话：**占位符已从结构上消灭（vercel.json rewrites/headers 置空，未配置状态可辨识），构建/部署门禁 fail-closed 已接通并实测；真实后端地址/前端域名按红线不猜，清单列在 §4，由用户提供后按 §5 填回即可。**

---

## 0. 凭据边界

本任务全程未接触/未写入任何口令、JWT、token、DSN。文中涉及的「疑似真实地址」均保持 `[REDACTED]` 或省略 owner 段（只出现 `https://autograph-backend-prod.up.railway.app` 这类**测试夹具值**，仅用于验证门禁行为，不代表真实部署地址，不写入仓库代码/配置）。

---

## 1. 改动点清单（含文件与行号）

| # | 文件 | 行号 | 改动 |
|---|------|------|------|
| 1 | `frontend/vercel.json` | 全文件 10 行 | 原 36 行占位符配置（rewrites[0/1] destination=`autograph-backend.yourusername.up.railway.app`、headers CORS=`your-frontend.vercel.app`，均为从未替换的占位符）→ 改为**结构化未配置形态**：`rewrites: []`、`headers: []`、`buildCommand: "npm run build:vercel"`、新增 `$schema` 便于编辑器校验 |
| 2 | `frontend/package.json` | L13 | 新增脚本 `"build:vercel": "node scripts/verify-vercel-config.mjs && npm run build"` |
| 3 | `frontend/scripts/verify-vercel-config.mjs` | 新增（全文件） | 部署配置门禁校验脚本（零依赖、可被 vitest 导入）。判红规则：①占位符全局扫描（yourusername / your-backend* / your-frontend* / your-app* / not-set / `<模板>` / example.* 等 11 个模式）；②已验证不存在主机黑名单 `autograph-backend.up.railway.app`；③必须 https、主机无下划线；④CORS 必须纯 https origin（无路径/查询/`*`）；⑤**完整性核心**：`VITE_API_BASE_URL` 合法 或 rewrites 全部合法，二者至少其一，否则红。CLI 支持 `--config` / `--env-json`（进程 env 优先，同 p1a 先例）。 |
| 4 | `frontend/scripts/verify-vercel-config.spec.mjs` | 新增（全文件，16 用例） | vitest 覆盖：占位符/已证伪主机/非法 URL/CORS 判据（9 例）+ fail-closed 完整性（3 例）+ 合法配置不误报（3 例）+ 仓库事实回归（1 例占位符扫描 + 1 例门禁接线）。全部 `// @vitest-environment node` |
| 5 | `frontend/.vercelignore` | L13 替换原 `vercel.json` 忽略行 | 原文件把 `vercel.json` 列在忽略清单里 ⇒ 该文件的 `buildCommand` 门禁不会随部署上传生效（fail-open 风险）。现改为注释行说明「不得忽略」，门禁随部署生效 |
| 6 | `frontend/VERCEL_DEPLOYMENT.md` | 新增（全文件） | 给未来部署者的人读说明：历史缺陷、现在为什么长这样、门禁规则、部署前必填信息表、验证命令 |
| 7 | `workspace/t_f0772e47/fix-vercel-placeholder.md` | 本文档 | 交接 |

未改动（按红线）：`frontend/.env.example`（占位符为文档性质，语义未动）、后端代码、仓库根 `DEPLOY.md` / `docs/DEPLOYMENT.md`（仅记录其口径差异，见 §6）。

---

## 2. fail-closed 触发与通过的实测输出

环境：Node v22.23.1（`/Users/yuanqingsong/.local/bin/node`），工作目录 `frontend/`。

### 2.1 触发失败（fail-closed 生效）

**A. 默认未配置状态（仓库现态）——门禁直接判红：**

```
$ node scripts/verify-vercel-config.mjs
❌ Vercel 部署配置门禁未通过（1 项红）——构建/部署 fail-closed：
  - 部署产物没有可用的后端入口（fail-closed）：VITE_API_BASE_URL 未配置/非法，
    且 vercel.json rewrites 为空或非法。…
$ echo $?
1
```

**B. 构建命令级（Vercel buildCommand 实际入口）默认态：**

```
$ npm run build:vercel
❌ Vercel 部署配置门禁未通过（1 项红）……
build 命令被 && 短路 ⇒ vite build 未执行（不会产出指向不存在服务的站点）
RC=1
```

**C. 变异靶 1＝legacy 占位符（yourusername 重新引入）：** RC=1，报 `命中占位符标记 yourusername`（全局扫描 + 字段级各 1 条）。

**D. 变异靶 2＝已证伪主机（看起来合法但未配置）：** `rewrites[0].destination = https://autograph-backend.up.railway.app/api/:path*` ⇒ RC=1，报「命中已验证不存在的主机（curl 404 Application not found）」。

### 2.2 配置完整时（不误报）

**E. 直连形态（运维在 Vercel 填 `VITE_API_BASE_URL` 后）：**

```
$ node scripts/verify-vercel-config.mjs --config <proxy 样例> --env-json <env: VITE_API_BASE_URL=https://autograph-backend-prod.up.railway.app>
✅ Vercel 部署配置门禁通过：存在可用的后端入口，无占位符。可以继续 vite build。
RC=0
```

**F. 完整构建链通过（真实跑通 vite build）：**

```
$ VITE_API_BASE_URL=https://autograph-backend-prod.up.railway.app npm run build:vercel
✓ built in 7.04s
RC=0，dist/ 正常产出
```

（注：`autograph-backend-prod.up.railway.app` 为测试夹具值，仅在验证命令中出现，未写入仓库。）

### 2.3 自动化测试与变异鉴别力

```
$ npx vitest run scripts/verify-vercel-config.spec.mjs
Test Files  1 passed (1)
     Tests  16 passed (16)

$ npm run test
Test Files  32 passed (32)
     Tests  347 passed | 3 skipped (350)   ← 331 既有 + 16 新增，基线无回归
$ npm run typecheck  → RC=0
$ npm run lint:ci    → 0 errors, RC=0（15975 条 prettier warning 为仓库既有只读提示）
```

**变异变红实测（验收标准第 4 条）：** 把 committed `frontend/vercel.json` 临时改回旧占位符形态并跑 spec：

```
❯ scripts/verify-vercel-config.spec.mjs (16 tests | 2 failed)
    × committed frontend/vercel.json 全局扫描无占位符标记
    × 门禁接线未拆：buildCommand 必须经过 build:vercel
Tests  2 failed | 14 passed (16)
```

随后 `git restore` 恢复，spec 16 例全绿。

---

## 3. fail-closed 实现位置争议：两个候选方案与取舍

由于 `vercel.json` 是静态 JSON（Vercel schema 只认固定键，**无法表达条件逻辑**），fail-closed 必须落在构建期。候选：

- **方案甲（已采纳）**：`vercel.json` 保持 Vercel 合法静态文件，把 rewrites/headers 置空（结构上即「未配置」），另建零依赖构建期校验脚本 `scripts/verify-vercel-config.mjs`，由 `buildCommand`（`npm run build:vercel`）强制前置执行。格调完全对齐仓库既有先例（`backend/core/gsc_auth.py _resolve_api_base` 缺失即 raise、`scripts/p1a_deploy_preflight_check.py` 判据纯函数+注册位置）。
- **方案乙（弃用）**：把 destination 写成 `https://__NOT_SET__/api/:path*` 这类「令牌形态」域名。弃用理由：① Vercel 对 proxy destination 的 URL 解析/校验行为不可控（可能拒绝部署，报错信息晦涩；也可能接受并在运行时对不存在主机产生 502）；② 令牌形态在结构上仍是一个「URL」——虽然比占位符诚实，但不如置空彻底；③ 门禁仍需脚本，省不掉。
- 取舍结论：**甲优于乙**——置空既满足「结构上可辨识未配置」，又让「唯一真值」落在门禁脚本（可测试、可变异鉴别），不会在文件里再造第二套「看起来像配置」的字面量。

---

## 4. 需要用户提供的信息清单（本卡不猜，交付前必须由用户补齐）

| # | 信息项 | 从哪拿 | 拿到后填到哪 | 拿不到的后果 |
|---|--------|--------|-------------|-------------|
| 1 | **真实后端地址** `https://<service>-<owner>.up.railway.app` | Railway 面板（用户本人；本机无 token/keychain/config，面板不可达已穷尽自查） | 二选一：① Vercel 项目 Settings → Environment Variables → `VITE_API_BASE_URL`（直连形态，DEPLOY.md §4.2 默认路线）；② `frontend/vercel.json` `rewrites[]` destination（同源代理形态，DEPLOY.md §4.3） | `npm run build:vercel` 一直 fail-closed，Vercel 无法部署 |
| 2 | **真实前端域名** `https://<project>.vercel.app` | Vercel 项目面板（首次部署后生成） | 后端 Railway 环境变量 `ALLOWED_ORIGINS`（DEPLOY.md §五）；如需 vercel.json headers 镜像则填 `Access-Control-Allow-Origin`（置空即不镜像） | 前端跨域调用被后端 CORS 拒绝（后端侧需用户操作，前端门禁在 origin 为占位符时同样判红，不猜值） |
| 3 | **Railway 服务名 / 面板访问权** | Railway 面板登录（用户本人） | 确认 `<service>` 真实名字，替换 `[REDACTED]`/夹具名 | 无法验证任何上游地址，`autograph-backend.up.railway.app` 已被证伪（404） |

> 三项信息到位后，改动**不需要**碰门禁代码：只需填 Vercel 环境变量或 vercel.json 两处 destination / 一处 origin，门禁自动放行（已有实测 F 证明链路）。

---

## 5. 生产拓扑现状（客观记录，2026-11-20 实测）

- 本仓库前端在 Vercel 上**尚未完成可用的生产部署**：`frontend/vercel.json` 的代理目标从未真实存在过（见上）。
- `curl https://autograph-backend.up.railway.app/api/health` → HTTP 404 `{"status":"error","code":404,"message":"Application not found",...}` ⇒ Railway 无 `autograph-backend` 应用。
- `dig @1.1.1.1 autograph-backend.yourusername.up.railway.app` → 解析到 Railway wildcard IP（153.52.255.113），不代表应用存在；curl 连接失败（HTTP 000）。
- `https://autograph.ai` 是另一个产品（Next.js，title "Autograph — Preserve your family's stories forever"），`/api/health` 15 字节 `{"status":"ok"}`，与本仓库后端 5 字段响应不同 ⇒ 非本仓库后端入口。
- `api.autograph.ai` / `backend.autograph.ai` → 无 DNS 解析。
- 前端代码默认 `import.meta.env.VITE_API_BASE_URL || '/api/v1'`（src/utils/request.ts:22、src/api/client.ts:110 等 8 处）：未设 VITE_API_BASE_URL 时走同源 `/api/*`，历史上依赖 vercel.json rewrite 代理；设置了则直连后端。两种形态门禁都支持。
- 入库的 `frontend/.env.production` 含 `VITE_API_BASE_URL=http://localhost:8888/api/v1`（桌面本地构建用途，gitignore 注释已说明；Vercel 构建时该文件被 .vercelignore 排除、Vite 也不会读 localhost 值进生产包）。
- 部署文档口径存在**两套拓扑描述**：仓库根 `DEPLOY.md` §4.3 =「同源代理形态（vercel.json rewrite）+ headers CORS」；`docs/DEPLOYMENT.md` §架构 =「VITE_API_BASE_URL 直连、无需 API 代理、CORS 由后端 ALLOWED_ORIGINS 管」。两者并存、互不一致（§3 决策后，门禁同时接纳两种形态，不裁决哪套是未来方向；建议后续由用户/架构师择一并归档口径，见 §6）。

---

## 6. 残留事项/后续建议（不阻塞本卡）

1. **部署文档口径归并**：`DEPLOY.md` 与 `docs/DEPLOYMENT.md` 的「代理 vs 直连」两套说法请用户/架构师裁决一个，两份文档同步（前端门禁两种形态都支持，不受影响）。
2. **`frontend/.env.example` L11 仍是占位符** `https://your-backend-url.up.railway.app`——按红线未动（文档性质），其注释已写「部署后替换为实际 Railway 域名」。待用户提供真实地址后建议顺手更新为示例注释。
3. **后端 `ALLOWED_ORIGINS` 真实前端域**需用户在有 Railway 面板访问权后配置（前端侧无法代填）。
4. 若后续想更早暴露配置缺失（而非部署时才 fail），可在 CI 增加 `npm run build:vercel` 预检 job——门禁脚本已就位，接入成本为零。

## 7. 验证入口

- 门禁：`cd frontend && npm run build:vercel`（fail-closed 演示见 §2.1；放行演示见 §2.2-F）
- 测试：`cd frontend && npx vitest run scripts/verify-vercel-config.spec.mjs`（16 例）或 `npm run test`（347 passed/3 skipped）
- 文档：`frontend/VERCEL_DEPLOYMENT.md`、本文件 §4/§5