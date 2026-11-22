# frontend/vercel.json 部署配置说明（BUG-VERCEL-01 修复）

> 本文档解释 `vercel.json` 为什么现在长这样、部署前必须做什么、以及门禁（fail-closed）如何工作。
> 后端部署全局指引见仓库根 `DEPLOY.md`（§4 Vercel 部署 / §五 CORS 跨域配置）与 `docs/DEPLOYMENT.md`。

## 1. 历史缺陷（为什么要修）

`frontend/vercel.json` 里的两处地址**一直是未被替换的占位符**：

| 位置 | 原值 | 实拍结论（任务 t_f0772e47 编排方取证） |
|---|---|---|
| `rewrites[0].destination` | `https://autograph-backend.yourusername.up.railway.app/api/:path*` | `yourusername` 从未替换；dig 解析到 Railway wildcard 不代表应用存在；curl 连接失败（HTTP 000） |
| `rewrites[1].destination` | `https://autograph-backend.yourusername.up.railway.app/ws/:path*` | 同上 |
| `headers[0]` 的 `Access-Control-Allow-Origin` | `https://your-frontend.vercel.app` | `your-frontend` 从未替换；前端真实域名未知 |

`curl https://autograph-backend.up.railway.app/api/health` → HTTP 404 `Application not found`
⇒ **Railway 上不存在名为 `autograph-backend` 的应用，本仓库后端没有公开生产入口。**
`api.autograph.ai` / `backend.autograph.ai` → 无 DNS 解析。`autograph.ai` 生产站是另一产品。

原来那份配置「看起来配好了、实际指向不存在的服务」——本次修复的目标就是消除这个误导状态。

## 2. 现在的结构（未配置状态可辨识）

```json
{
  "$schema": "https://openapi.vercel.sh/vercel.json",
  "framework": "vite",
  "buildCommand": "npm run build:vercel",
  "outputDirectory": "dist",
  "installCommand": "npm install",
  "devCommand": "npm run dev",
  "rewrites": [],
  "headers": []
}
```

- `rewrites` / `headers` 是**空数组**：结构上就是「未配置」，不可能被误读成真实地址；
- `buildCommand` 改为 `npm run build:vercel`：构建前先跑门禁 `scripts/verify-vercel-config.mjs`；
- `.vercelignore` 不再排除 `vercel.json`（之前排除会让本文件的 buildCommand 不随部署生效）。

## 3. 门禁（fail-closed）规则

`node scripts/verify-vercel-config.mjs`（vitest 已覆盖）判红条件：

1. **占位符扫描**：vercel.json 全文 / 环境变量值命中占位符标记（`yourusername`、`your-backend*`、`your-frontend*`、`your-app*`、`not-set`、`<模板>`、`example.*` 等）→ 红；
2. **已证伪主机**：命中 `autograph-backend.up.railway.app`（curl 404 验证不存在）→ 红；
3. **URL 合法性**：rewrites destination / `VITE_API_BASE_URL` 必须是可解析的 **https** URL，主机名不含 `_`；
4. **CORS origin**：`Access-Control-Allow-Origin` 必须是 https 纯 origin（无路径/查询串/通配符）；
5. **完整性（核心）**：部署产物必须有可用后端入口，二选一：
   - **直连形态**：Vercel 项目环境变量 `VITE_API_BASE_URL` 为合法的 https Railway 地址；或
   - **同源代理形态**：`vercel.json` 的 `rewrites` 填入真实 Railway 地址且各项合法。

任一项红 ⇒ `npm run build:vercel` 退出码非 0 ⇒ **Vercel 部署失败**，不会静默产出指向不存在服务的站点。

## 4. 部署前必须由用户提供并填写的真实信息

| 信息项 | 从哪拿 | 填到哪 | 不填的后果 |
|---|---|---|---|
| 真实后端地址 `https://<service>-<owner>.up.railway.app` | Railway 面板（用户本人） | ① Vercel 项目环境变量 `VITE_API_BASE_URL`（直连形态）；或 ② `vercel.json` `rewrites` destination（同源代理形态） | 构建/部署被门禁阻断（fail-closed） |
| 真实前端域名 `https://<project>.vercel.app` | Vercel 项目面板（部署后生成） | 后端 Railway `ALLOWED_ORIGINS`（DEPLOY.md §五）；如需 vercel.json headers 镜像则填 `Access-Control-Allow-Origin` | 跨域请求被后端 CORS 拒绝（前端侧门禁在 origin 为占位符时同样判红） |
| Railway 服务名 / 面板访问权 | Railway 面板（用户本人） | 排查与迁移用 | 无法验证/替换任何上游地址 |

> ⛔ 仓库内**现存唯一**指向「看起来真实」的 Railway 主机已被证伪（404）；无凭据时禁止编造域名，门禁会拦住。

## 5. 验证命令

```bash
# 默认（未配置）状态 —— 必须失败（fail-closed 演示）
npm run build:vercel                      # 预期：门禁报红、exit≠0、不进入 vite build

# 配置完整后 —— 不得误报
VITE_API_BASE_URL=https://<真实地址>.up.railway.app npm run build:vercel   # 预期：通过并继续构建
# 或同源代理形态：把 vercel.json rewrites 填成真实地址后直接 npm run build:vercel

# 测试（含变异鉴别力用例）
npm run test -- scripts/verify-vercel-config.spec.mjs
```