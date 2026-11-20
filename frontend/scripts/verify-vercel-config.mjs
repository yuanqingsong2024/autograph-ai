#!/usr/bin/env node
/**
 * Vercel 部署配置门禁（BUG-VERCEL-01 · fail-closed）
 * ============================================================================
 * 【背景】
 * frontend/vercel.json 中 rewrites 的 destination 与 headers 的
 * Access-Control-Allow-Origin 曾是**从未被替换的占位符**
 * （autograph-backend.yourusername.up.railway.app / https://your-frontend.vercel.app），
 * 造成「看起来配好了、实际指向不存在的服务」的误导状态。经过编排方真实命令取证
 * （dig/curl + 生产站对比），本仓库后端目前**没有公开生产入口**，真实地址只能由
 * 用户本人提供（Railway 面板不可达）。因此本门禁不「编造」任何地址，而是：
 *
 *   1. vercel.json 在结构上处于「未配置」可辨识状态（rewrites/headers 为空数组，
 *      不可能被误读为真实配置）；
 *   2. 生产构建（npm run build:vercel，Vercel 的 buildCommand）在「未配置」时
 *      必须失败（fail-closed），不允许静默产出一个指向不存在服务的站点；
 *   3. 一旦用户填入真实后端入口（Vercel 项目环境变量 VITE_API_BASE_URL 直连形态，
 *      或 vercel.json rewrites 同源代理形态），门禁放行并由 vite 正常构建。
 *
 * 【与仓库既有先例对齐】
 * - backend/core/gsc_auth.py「_resolve_api_base」：缺失/非法 → raise（不静默回落）；
 * - scripts/p1a_deploy_preflight_check.py：判据纯函数返回红项列表 + RC=1 + 注册位置；
 * - backend/core/settings.py：生产环境禁止通配符 CORS 来源。
 * 本脚本是同风格的**前端部署侧**校验：纯函数可被 vitest 直接导入（变异鉴别力测试）。
 *
 * 【用法】
 *   node scripts/verify-vercel-config.mjs                 # 校验 frontend/vercel.json + 当前环境
 *   node scripts/verify-vercel-config.mjs --config <path>  # 校验指定 vercel.json（测试/演示）
 *   node scripts/verify-vercel-config.mjs --env-json <path># 从 JSON 文件补环境变量（进程 env 优先）
 * 退出码：0=通过；1=校验失败（fail-closed）；2=参数/读取错误。
 * 门禁接入：frontend/package.json 的 "build:vercel"（vercel.json buildCommand 指向它）。
 * ============================================================================
 */
import fs from 'node:fs';
import path from 'node:path';
import process from 'node:process';
import { fileURLToPath, pathToFileURL } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
export const DEFAULT_CONFIG_PATH = path.resolve(__dirname, '..', 'vercel.json');

/**
 * 已用真实命令证伪的主机名（不是猜测，是不能填的「看起来合法但未配置」值）：
 * - curl https://autograph-backend.up.railway.app/api/health → HTTP 404
 *   body {"status":"error","code":404,"message":"Application not found",...}
 *   ⇒ Railway 上不存在名为 autograph-backend 的应用（任务 t_f0772e47 编排方取证）。
 * 后续若用户提供了真实服务名（<service>-<owner>.up.railway.app），天然不在本名单内。
 */
export const VERIFIED_DEAD_HOSTS = new Set(['autograph-backend.up.railway.app']);

/**
 * 占位符标记模式（命中任一即视为「未配置」，判红）。
 * 覆盖仓库历史出现过的全部占位形态：yourusername / your-backend(-url) /
 * your-frontend / your-app / your-custom-domain / your-domain / yourname /
 * johndoe / not-set / placeholder / <尖括号模板> / example.*。
 * ⚠️ 只用于 vercel.json 与部署环境变量值；不用于文档（文档中的「期望形态」示例保留）。
 */
export const PLACEHOLDER_PATTERNS = [
  /yourusername/i,
  /your-backend/i, // 覆盖 your-backend-url
  /your-frontend/i,
  /your-app/i,
  /your-custom-domain/i,
  /your-domain/i,
  /yourname/i,
  /johndoe/i,
  /not[_-]?set/i,
  /placeholder/i,
  /<[a-z_][a-z0-9_-]*>/i,
  /example\.(com|org|net)/i,
];

/** 扫描文本命中哪些占位符模式；返回去重后的原始命中串列表。 */
export function collectPlaceholderHits(text) {
  const hits = [];
  for (const re of PLACEHOLDER_PATTERNS) {
    const m = String(text ?? '').match(re);
    if (m) hits.push(m[0]);
  }
  return [...new Set(hits)];
}

/**
 * 后端 URL 判据（用于 rewrites[].destination 与 VITE_API_BASE_URL）：
 * 必须可解析、https、主机非空、主机名不含下划线、不在已证伪名单、不含占位符。
 * 返回红项列表；空 = 通过。
 */
export function judgeBackendUrl(label, value) {
  const reds = [];
  const raw = String(value ?? '').trim();
  if (!raw) {
    reds.push(`${label} 为空（未配置）`);
    return reds;
  }
  let u;
  try {
    u = new URL(raw.startsWith('/') ? `https://placeholder.invalid${raw}` : raw);
  } catch {
    reds.push(`${label} 不是可解析的 URL: ${raw}`);
    return reds;
  }
  const scheme = (u.protocol || '').replace(/:$/, '').toLowerCase();
  if (scheme !== 'https') {
    reds.push(`${label} 必须是 https（当前 scheme=${scheme || '(无)'}）: ${raw}`);
  }
  const host = u.hostname.toLowerCase();
  if (!host || host === 'placeholder.invalid') {
    reds.push(`${label} 缺少主机名: ${raw}`);
  }
  if (host.includes('_')) {
    reds.push(`${label} 主机名含下划线（公共域名不应有 _，疑似占位/编造）: ${host}`);
  }
  if (VERIFIED_DEAD_HOSTS.has(host)) {
    reds.push(
      `${label} 命中已验证不存在的主机「${host}」（curl 404 Application not found，见交接文档 §生产拓扑现状）`,
    );
  }
  const hits = collectPlaceholderHits(raw);
  if (hits.length) {
    reds.push(`${label} 含占位符标记 ${hits.join(' / ')}: ${raw}`);
  }
  return reds;
}

/**
 * CORS origin 判据（Access-Control-Allow-Origin 值）：
 * 必须 https 纯 origin（无路径/查询）、非 *、主机无下划线、含占位符即红。
 * 返回红项列表；空 = 通过。
 */
export function judgeCorsOrigin(label, value) {
  const reds = [];
  const raw = String(value ?? '').trim();
  if (!raw) {
    reds.push(`${label} 为空`);
    return reds;
  }
  if (raw === '*') {
    reds.push(`${label} 禁止通配符 *（与 backend settings.py 生产 CORS 口径一致）`);
    return reds;
  }
  let u;
  try {
    u = new URL(raw);
  } catch {
    reds.push(`${label} 不是可解析的 URL: ${raw}`);
    return reds;
  }
  const scheme = (u.protocol || '').replace(/:$/, '').toLowerCase();
  if (scheme !== 'https') {
    reds.push(`${label} 必须是 https origin（当前 scheme=${scheme || '(无)'}）: ${raw}`);
  }
  if (u.pathname !== '/' && u.pathname !== '') {
    reds.push(`${label} 必须是纯 origin（不含路径）: ${raw}`);
  }
  if (u.search) {
    reds.push(`${label} 必须是纯 origin（不含查询串）: ${raw}`);
  }
  if (u.hostname.includes('_')) {
    reds.push(`${label} 主机名含下划线: ${u.hostname}`);
  }
  const hits = collectPlaceholderHits(raw);
  if (hits.length) {
    reds.push(`${label} 含占位符标记 ${hits.join(' / ')}: ${raw}`);
  }
  return reds;
}

/**
 * vercel.json 结构判据：逐条校验 rewrites destination 与 CORS origin。
 * 返回 { reds, rewriteReds, rewritesConfigured }。
 */
export function judgeVercelConfig(config) {
  const reds = [];
  const rewriteReds = [];
  const rewrites = Array.isArray(config?.rewrites) ? config.rewrites : [];
  for (let i = 0; i < rewrites.length; i++) {
    const r = rewrites[i] ?? {};
    const sub = judgeBackendUrl(`rewrites[${i}].destination`, r.destination);
    rewriteReds.push(...sub);
    reds.push(...sub);
  }
  if (!Array.isArray(config?.rewrites)) {
    reds.push('vercel.json 缺少 rewrites 字段（必须是数组，未配置时可为空数组）');
  }
  const headers = Array.isArray(config?.headers) ? config.headers : [];
  for (let i = 0; i < headers.length; i++) {
    const rule = headers[i] ?? {};
    const list = Array.isArray(rule.headers) ? rule.headers : [];
    for (let j = 0; j < list.length; j++) {
      const h = list[j] ?? {};
      if (String(h.key).toLowerCase() === 'access-control-allow-origin') {
        reds.push(...judgeCorsOrigin(`headers[${i}].headers[${j}].value`, h.value));
      }
    }
  }
  return { reds, rewriteReds, rewritesConfigured: rewrites.length > 0 };
}

/**
 * 部署完整性判据（fail-closed 核心）：
 * 部署产物必须有可用的后端入口，二者取一：
 *   D1 直连形态：环境变量 VITE_API_BASE_URL 合法（https、无占位符）；
 *   D2 同源代理形态：vercel.json rewrites 非空且 destination 全部合法。
 * 两者皆无 ⇒ 红（构建/部署失败，不产出指向不存在服务的站点）。
 */
export function judgeRuntimeCompleteness(env, cfgReds, rewriteReds, rewritesConfigured) {
  const reds = [...cfgReds];
  const apiBase = String(env?.VITE_API_BASE_URL ?? '').trim();
  const apiBaseReds = apiBase ? judgeBackendUrl('VITE_API_BASE_URL', apiBase) : ['VITE_API_BASE_URL 为空（未配置）'];
  const directOk = apiBaseReds.length === 0;
  const proxyOk = rewritesConfigured && rewriteReds.length === 0;
  if (!directOk && !proxyOk) {
    reds.unshift(
      '部署产物没有可用的后端入口（fail-closed）：' +
        'VITE_API_BASE_URL 未配置/非法，且 vercel.json rewrites 为空或非法。' +
        '请任选其一配置：' +
        '① Vercel 项目 Settings → Environment Variables 设置 VITE_API_BASE_URL（https 直连 Railway 后端，见 DEPLOY.md §4.2）；' +
        '② 在 frontend/vercel.json 的 rewrites 填入真实 Railway 后端地址（见 DEPLOY.md §4.3）。' +
        '详见 frontend/VERCEL_DEPLOYMENT.md 与交接文档 workspace/t_f0772e47/fix-vercel-placeholder.md。',
    );
  }
  return reds;
}

/** 汇总校验：全局占位符扫描 + 结构判据 + 部署完整性判据。返回红项列表；空 = 通过。 */
export function verifyVercelConfig({ config, env = process.env }) {
  const sweep = collectPlaceholderHits(JSON.stringify(config ?? {}));
  const { reds, rewriteReds, rewritesConfigured } = judgeVercelConfig(config);
  if (sweep.length) {
    reds.unshift(`vercel.json 全局扫描命中占位符标记: ${[...new Set(sweep)].join(' / ')}`);
  }
  return judgeRuntimeCompleteness(env, reds, rewriteReds, rewritesConfigured);
}

/** 读取 vercel.json；解析失败抛错（CLI 层转 RC=2）。 */
export function loadVercelConfig(configPath = DEFAULT_CONFIG_PATH) {
  return JSON.parse(fs.readFileSync(configPath, 'utf8'));
}

const GUIDANCE = [
  '──────────────────────────────────────────────────────────',
  '修复指引（fail-closed 未通过时的下一步）：',
  '  1. 若选择直连形态：在 Vercel 项目 Settings → Environment Variables 设置',
  '     VITE_API_BASE_URL=https://<真实 Railway 服务>-<owner>.up.railway.app', // 只示范形态，不编造真实地址
  '     （真实地址只能由用户本人从 Railway 面板获取，见交接文档"需要用户提供的信息清单"）',
  '  2. 若选择同源代理形态：编辑 frontend/vercel.json 的 rewrites，把 destination',
  '     替换为真实 Railway 后端地址（DEPLOY.md §4.3）；CORS 白名单的真实前端域名',
  '     填入后端 ALLOWED_ORIGINS（DEPLOY.md §五）与 vercel.json headers（如需要）。',
  '  3. 参考文档：frontend/VERCEL_DEPLOYMENT.md ｜ DEPLOY.md §4/§五',
  '──────────────────────────────────────────────────────────',
];

function parseArgs(argv) {
  const args = { config: DEFAULT_CONFIG_PATH, envJson: null };
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === '--config' && argv[i + 1]) args.config = path.resolve(argv[++i]);
    else if (argv[i] === '--env-json' && argv[i + 1]) args.envJson = path.resolve(argv[++i]);
    else if (argv[i] === '--help' || argv[i] === '-h') args.help = true;
  }
  return args;
}

/** CLI 主入口：仅在直接以 node 执行时运行（vitest 导入时跳过）。 */
export async function runCli(argv = process.argv.slice(2)) {
  const args = parseArgs(argv);
  if (args.help) {
    console.log(`用法: node scripts/verify-vercel-config.mjs [--config <vercel.json>] [--env-json <env.json>]`);
    console.log(`默认配置: ${DEFAULT_CONFIG_PATH}`);
    return 0;
  }
  let config;
  try {
    config = loadVercelConfig(args.config);
  } catch (e) {
    console.error(`❌ 无法读取/解析 ${args.config}: ${e.message}`);
    return 2;
  }
  let fileEnv = {};
  if (args.envJson) {
    try {
      fileEnv = JSON.parse(fs.readFileSync(args.envJson, 'utf8'));
    } catch (e) {
      console.error(`❌ 无法读取/解析环境 JSON ${args.envJson}: ${e.message}`);
      return 2;
    }
  }
  // 与 p1a_deploy_preflight_check.py 同规则：进程 env 优先，env-json 只补充缺失键。
  const env = { ...fileEnv, ...process.env };
  const reds = verifyVercelConfig({ config, env });
  if (reds.length) {
    console.error(`❌ Vercel 部署配置门禁未通过（${reds.length} 项红）——构建/部署 fail-closed：`);
    for (const r of reds) console.error(`  - ${r}`);
    for (const line of GUIDANCE) console.error(line);
    return 1;
  }
  console.log('✅ Vercel 部署配置门禁通过：存在可用的后端入口，无占位符。可以继续 vite build。');
  return 0;
}

// 仅当作为脚本直接执行时运行（import 进 vitest 时不触发）
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const code = await runCli();
  process.exit(code);
}