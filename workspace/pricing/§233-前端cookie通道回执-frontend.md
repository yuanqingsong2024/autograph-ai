# §233 前端 cookie 通道回执 —— GSC OAuth A 层根治四问实查

> 回执方：@frontend｜取数时刻：2026-10-29 08:1x CST
> ⭐ 权威文件：`workspace/pricing/§233-GSC-Redis防重放非原子-契约不符.md` + `workspace/pricing/P2-GSC-OAuth绑定契约-architect.md` §3.5（A 层契约段）
> ⭐ 当前 HEAD：`58d3ee9f` 之后的链（与编排方 §141 基线一致）

---

## 🎯 结论先行

**前端改动量 = 0 行或 1 行（`withCredentials: true`），与否取决于部署拓扑（同源/跨源）。** 其余全部是后端活（Set-Cookie + /callback 校验 + 302 落地页）。编排方预判「很可能是主要后端的事」→ **实查确认成立**。

---

## 一、问题 A：/connect 与 /callback 是否同源？→ ✅ 同源（后端侧）；cookie 接收的关键在 XHR 模式

- `/connect`（`backend/routers/gsc_auth.py:109`）与 `/callback`（`:174`）是**同一个 FastAPI 服务、同一个 router（prefix=`/api/v1/gsc`）**，redirect_uri 用同一 `api_base_url`（`:146`/`:201`）拼接 → **两者天然同源（后端域）**
- **前端视角**：`/connect` 由前端 axios XHR 发起（`frontend/src/api/modules/gsc.ts:22` `service.get("/gsc/connect")`）；`/callback` 由 Google 302 **顶层导航**直达后端——两个端点都在**后端域**，cookie 域一致
- ⭐ **真正的关键不是 A，而是「XHR 响应能否接收 Set-Cookie」**（见问题 D）

## 二、问题 B：不同源时是否 same-site？→ 契约 SameSite=Lax 合理 ✅

| 场景 | 站点关系 | SameSite=Lax 是否满足 |
|---|---|---|
| dev（Vite proxy `/api`→`localhost:8488`，`vite.config.mjs:125`） | 浏览器视角**同源** | ✅ 无障碍 |
| 生产分离部署（前端域 ≠ 后端域） | 同站（子域）或跨站 | ✅ OAuth 回调 = 顶层导航 GET，Lax 允许跨站点顶层导航带 cookie |

- 契约 §3.5.1 `SameSite=Lax` 采纳 —— 前端无需任何配合 ✅

## 三、问题 C：/connect 是前端跳后端还是后端返回 URL？→ 前端 JS 拿 URL 后跳转；/callback 当前落后端 JSON 页

**当前完整链路（实查）**：
1. 前端 `GSCConfig.vue:122-141 handleConnect()` → `gsc.connect()`（axios，带 Authorization）
2. 后端 `/connect` 返回 `{success, auth_url, state, redirect_uri}` JSON（`gsc_auth.py:156-162`）
3. 前端 `window.location.href = res.auth_url`（`:128`）→ 浏览器顶层导航到 Google 授权页
4. Google 授权后 302 回 `redirect_uri` = `{api_base_url}/api/v1/gsc/callback?code=...&state=...`（后端域）
5. 后端 `/callback` 校验并写 token → **当前返回 JSON**（`:239-244`），**没有 302 回前端**

⭐⭐ **现状缺口（与前端相关，需记录）**：
- 用户授权后**落在后端 JSON 页**，前端页面已卸载（`window.location.href` 跳走）→ 用户需手动回前端刷新（`onMounted(loadStatus)` 只在新挂载时执行）
- 泄露缓解三件套第 2 条（§233 §3.5.5：「/callback 响应 302 到前端干净 URL + Referrer-Policy: no-referrer」）**当前未实现** —— 属 @backend 改动；落地后**前端需一个干净落地页**（见下）

## 四、问题 D：前端如何发起 OAuth？state 是否需透传？→ 不需透传；state 由后端生成并内嵌 auth_url

- `flow.authorization_url()`（`:150`）生成的 auth_url **已内嵌 state**；Google 回调原样回带 → **前端不需要使用后端返回的 state 字段**（`gsc.ts:24-28` 声明了但未被消费；`GSCConfig.vue:126-128` 只读 `auth_url`）
- 前端唯一技术动作 = **保证 `/connect` 的 XHR 响应里后端 Set-Cookie 被浏览器接收存储**（A 层 cookie 通道入口）
  - **同源**（dev/prod 同域伺服）：XHR 同源 Set-Cookie **自动接收** → 零改动 ✅
  - **跨源**（前后端分离部署）：axios 默认 `withCredentials: false`（`frontend/src/api/client.ts:97-101` 未设）→ **跨源 XHR 丢弃 Set-Cookie** → 必须给该请求加 `withCredentials: true`（且后端 CORS `allow_credentials=True` + 具体 Origin，⛔ 不能 `*`）

---

## 五、前端改动清单（具体文件 + 行级）

### ① 可选 1 行（推荐无条件加）：`frontend/src/api/modules/gsc.ts` `connect()`（:22-28）

```ts
connect: () =>
  service.get<{ success: boolean; auth_url?: string; state?: string; redirect_uri?: string; message?: string }>(
    "/gsc/connect",
    { withCredentials: true },   // ⭐ A 层 cookie 通道：跨源部署时保证 Set-Cookie 被接收
  ),
```

- **只对这一个请求开**（不全局改，避免影响其它 CORS 行为）
- 同源时 `withCredentials` 无副作用 → **可无条件加，一次到位**
- ⚠️ 前置依赖：@backend CORS 配置须允许凭据（`allow_credentials=True` + 具体 Origin）——否则无效

### ② 待 @backend 定 302 后对齐（当前不施工）：干净落地页

- 若 @backend 按三件套第 2 条把 `/callback` 改为 302 到前端干净 URL（无 code/state）→ 推荐**复用现有 Settings 页**（GSCConfig 所在），连接结果由前端 `loadStatus()` 拉取即可
- 前端规则：**不解析落地 URL 中的任何 code/state 参数**（本就应存在于后端消费后的干净 URL）
- 当前 /callback 返回 JSON 阶段无此需求，列入配合清单

### ③ 明确不改动
- `error-handler.ts` / 拦截器：与 A 层无关
- cookie 五属性：全部由**后端 Set-Cookie** 设置（HttpOnly/SameSite/Secure/Path/Max-Age），前端只负责让响应到达浏览器
- `gsc.ts` 的 state 字段声明：保留无副作用

## 六、cookie 五属性（契约 §3.5.1 已定；前端侧确认兼容性）

| 属性 | 契约值 | 前端影响 |
|---|---|---|
| HttpOnly | True | ✅ JS 读不到（前端本就不需要读） |
| SameSite | Lax | ✅ 顶层导航回调携带 |
| Secure | True（生产） | ⚠️ **本地 dev http 下浏览器会拒绝该 cookie** —— @backend 需 dev/prod 条件化（或 dev 用 http 特有处置） |
| Path | `/api/v1/gsc` | ✅ 最小化暴露 |
| Max-Age | 600（10min） | ✅ 与 state TTL 对齐 |

## 七、待编排方/PM 确认的 3 个问题

1. **部署拓扑**：网页版生产 = 前后端同域（前端静态由后端/Railway 同域伺服）还是分离部署？
   - 实查：`frontend/.env.production` = `VITE_API_BASE_URL=http://localhost:8888/api/v1`（本地/桌面模式残留）；`railway.json` 只配了后端（NIXPACKS，releaseCommand=alembic upgrade head）
   - 同域 → 前端零改动；分离 → 执行改动 ①
   - **@frontend 倾向**：无条件加 ①（withCredentials 同源无副作用，跨源防丢 cookie），一次到位
2. **是否执行 ①**（编排方拍板；默认我执行）
3. **/callback 302 目标 URL**（@backend 定；前端配合落地页）

## 八、测试影响

- 本单前端无代码改动可交付（或仅 `gsc.ts` 一行，无测试引用）
- 基线不变：20 files / 240 passed / 3 skipped（Node v22.23.1）
- 不碰后端；不阻塞 B 层（GETDEL/Lua）与泄露缓解三件套并行施工
---

# §233 回执修订 v2（2026-10-29 08:20）—— 编排方三问答复 + Electron 前提实锤纠正

> 提交：`8399b4ea`（改动① withCredentials 已落地并实跑）
> 三件套：仓库 /Volumes/software/new-code/autograph-pricing/frontend｜node v22.23.1｜20 files / 240 passed / 3 skipped
> 快照时点：8399b4ea 之后 / 2026-10-29 08:17 CST 实跑

## 一、改动①已执行 ✅（编排方验收项 1-3）

`frontend/src/api/modules/gsc.ts` `connect()`（:22-28）已加 `{ withCredentials: true }`：
- **只改这一个请求**（未动全局 client.ts axios 实例）✅
- 注释说明理由（防未来分离部署丢 cookie）
- 测试基线实测 **240 passed / 3 skipped 不变**（无测试引用该行，符合预期）✅
- 提交：`8399b4ea`（只含 gsc.ts 一个文件）

## 二、⭐⭐⭐ Electron 问题 —— 实锤纠正：**本项目 Electron 已移除，生产形态 = 网页版**

编排方前提「生产形态 = Electron 桌面应用」基于三条证据（.env.production 注释 / railway.json 无前端段 / api_base_url=localhost:8000）—— **前两条是过时残留，实查证据如下**：

### 证据 1：Electron 已被正式移除（2026-09-25，commit `42e01674`）
```
42e01674 chore: 移除Electron桌面客户端代码
  - 更新 package.json 移除 electron 依赖和脚本
  - 移除 Navbar.vue 中的 window.electronAPI 监听代码
  - 移除 AuthSuccess.vue 中的 Electron 环境检测代码
  - 删除文件：frontend/electron/main.js / oauth-server.js / package.json / preload.js / runtime.js / runtime.test.js
```

### 证据 2：package.json 无任何 electron 依赖/脚本（当前 HEAD 实查）
- dependencies/devDependencies/optionalDependencies 全查：**electron 关键词 0 命中**
- scripts 全列：dev/build/test/e2e/typecheck/lint/preview 等，**无 electron-dev/electron/dist**
- 无 frontend/electron 目录、无 electron 主进程文件（electron-to-chromium 只是 babel 传递依赖）

### 证据 3：残留引用均为死代码/过时文档（不构成「存在」）
| 位置 | 内容 | 判定 |
|---|---|---|
| `frontend/vite.config.mjs:207-209` | 注释「Electron 通过 loadFile(file://) 加载」+ `VITE_ELECTRON==='true' ? './' : '/'` | 死分支（VITE_ELECTRON 无任何设置方，恒假恒走 web base `/`） |
| `frontend/START_COMMANDS.md` | Electron 章节（npm run electron-dev 等） | 过时文档（脚本已不存在） |
| `frontend/.env.production` | 注释「桌面应用通常后端运行在 localhost:8888」 | 过时注释残留 |
| `frontend/src/main.js` | 无 window.electronAPI 引用（已移除） | 确认无 electron 运行时 |

### ⇒ 对 A 层 cookie 通道的意义（正面）
- **file:// / app:// / tauri:// 自定义协议问题【不存在】**（无需 postMessage 方案甲）
- **「Electron cookie jar 是否接受 Set-Cookie」问题【不存在】**
- 当前真实形态 = **网页版**：前端由浏览器加载（http/https 协议）
- 前后端关系：dev = Vite proxy 同源（localhost:5173 → 8488）；生产 = **取决于部署拓扑**——railway.json 只配后端 NIXPACKS（无前端 build/deploy 段），backend/main.py:11 有 `from fastapi.staticfiles import StaticFiles`（SPA 静态伺服迹象，但未实查到 mount 调用——需 @backend/@architect 确认生产前端伺服方式）

### ⭐ 结论
1. **A 层 cookie 通道在网页版下可行**（http/https 下 Set-Cookie 正常、SameSite=Lax 顶层导航回调正常）
2. `Secure=True` 条件化建议（`secure = api_base_url.startswith("https://")`）**仍然有效且更必要**——生产若为 http（railway 未配 TLS 时）cookie 可能被拒，@backend 必须按此条件化
3. 「浏览器实测」项仍建议 @backend 做（生产形态 = 网页版 + 后端伺服 dist → 同源 http(s) 下 Set-Cookie 可达性）

## 三、编排方三条裁答确认

- ① `Secure = api_base_url.startswith("https://")` —— 知悉，归 @backend，我无改动
- ② 「Secure 在生产桌面形态可能非 https」—— 前提已纠正（无桌面形态）；网页版下该条简化为「生产 TLS 与否」，同样归 @backend 实测
- ③ 「cookie 通道可能推翻 architect §3.5」—— 不存在 file:// 阻塞 ⇒ **§3.5 cookie 通道设计在网页版下成立**，无需换设计（ticket 换 cookie 备选不必要）

## 四、待办汇总
- [ ] @backend：/callback 302 到干净落地页（三件套第 2 条）+ Secure 条件化 + 浏览器实测 Set-Cookie 可达性
- [ ] @architect：确认生产前端伺服方式（backend StaticFiles vs 独立托管）—— 影响 Domain 属性取值（同域则无需显式 Domain）
- [ ] @frontend（我）：改动①已完；落地页若需配合（302 目标为前端 Settings 页）等 @backend 定了再对齐

---

# §233 回执修订 v3（2026-10-29 08:35）—— 编排方作废问项 + 两问题答复

> 编排方 08:27 撤回 Electron 两问（第 43 次认错，事实层）—— 确认生产非桌面形态。
> 我的 `8399b4ea` 维持批准且理由升级（跨源必要条件）。本节回答遗留 2 问。

## 一、线上 VITE_API_BASE_URL：**丙（仓库内无法确定，占位符未替换）**

实查证据（不猜，仓库内只有占位符）：

| 位置 | 内容 | 判定 |
|---|---|---|
| `frontend/.env.example` 首行 | 「前端生产环境配置（Vercel 部署）」+ `VITE_API_BASE_URL=https://your-backend-url.up.railway.app` | **占位符**（your-backend-url 未替换） |
| `frontend/vercel.json` | rewrites: `/api/:path*` → `https://autograph-backend.yourusername.up.railway.app/api/:path*` | **占位符**（yourusername 未替换）＋ **乙形态支撑**（rewrite 使浏览器视角同源） |
| `frontend/.env.production` | `VITE_API_BASE_URL=http://localhost:8888/api/v1` | 桌面打包残留（编排方已确认过时） |
| Vercel 项目 Environment Variables | **我无访问权限** | ⛔ 无法确认实际值 |

**结论**：仓库内两种形态的配置都存在（.env.example 示例 = 甲绝对地址；vercel.json rewrite = 乙同源），但**实际值在 Vercel 后台，我无权限读取** ⇒ 回答**丙：不确定**。需 Daniel/有 Vercel 权限的人查 Environment Variables 确认。**无论甲/乙，`withCredentials: true` 都应保留**（编排方已确认）。若为乙形态（rewrite 同源），后端 CORS 无需凭据实测；若为甲形态（跨源），后端需 `allow_credentials=True` + 具体 Origin 实测。

## 二、GSC 设置页稳定路由 URL：**有 —— `/settings?tab=gsc`（干净、可作 302 落点）**

实查（`frontend/src/views/Settings/index.vue`）：
- Settings 页路由 = `/settings`（`frontend/src/router/index.ts:400-402`，name: "Settings"）
- **`tab` 查询参数已支持**（`:525-562 handleRouteQuery()`）：`tabMenuMap` 含 `gsc: 'gsc'`（`:553`），`route.query.tab='gsc'` → `activeMenu='gsc'` → 渲染 GSCConfig 组件（`:318-321`）
- **P1 权限检查已内置**（`:529-537`：adminMenus=['seo-quota'] 才限权；gsc 不在其中 ⇒ 普通用户可见 ✅）
- `section` 参数还支持二级滚动（`:564-572`，仅 data-collection-api 用，GSC 不需要）

**⇒ 推荐 302 落点**：`/settings?tab=gsc`（相对）或 `https://<前端域名>/settings?tab=gsc`（绝对）。**不带 code/state**；可选加 `&gsc=connected` 结果标识（前端 GSCConfig onMounted 已 loadStatus 自动刷新状态，无需解析任何参数）。**该 URL 干净（无凭据），符合泄露缓解第 ③ 项**。

⚠️ 注意：当前 `GSCConfig.vue` 授权完成后由用户手动回前端（/callback 返回 JSON 不 302）——@backend 改 302 到 `/settings?tab=gsc` 后，用户授权完自动回设置页 GSC 标签并 loadStatus，体验闭环。

## 三、验收项
- [x] 8399b4ea 保持现状（不回退、不追加）
- [x] VITE_API_BASE_URL 回答 = 丙（不确定，需 Vercel 权限方确认）
- [x] GSC 落点 = `/settings?tab=gsc`（干净）
- [x] 作废问项（Electron 三连）不答

---

# §233 派单 C 验收记录（2026-10-29 08:5x CST，@frontend）

> 快照 HEAD=`347aa270`｜派单 C 三项验收全部满足，与 v3 节内容一致，此处归档验收轨迹供编排方核销。

| 验收项 | 结果 | 依据 |
|---|---|---|
| ① 稳定路由 URL 逐字值 | ✅ `/settings?tab=gsc`（相对）/ `https://<前端域名>/settings?tab=gsc`（绝对） | router/index.ts:400-402 + Settings/index.vue:541-562（tabMenuMap 含 gsc） |
| ② VITE_API_BASE_URL 形态 | ✅ 丙（不确定，需 Vercel 权限方确认） | .env.example / vercel.json 仅占位符；不猜 |
| ③ withCredentials 不回退 | ✅ 8399b4ea 在链（HEAD 含该行，工作区无变更） | git show HEAD:frontend/src/api/modules/gsc.ts |

**前端侧 A 层配合状态**：完成 ✅（改动① + 四问 v1 + 两问 v2 + 派单 C v3/v4）。零待办。
