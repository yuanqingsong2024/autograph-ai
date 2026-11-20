// @vitest-environment node
/**
 * BUG-VERCEL-01 · Vercel 部署配置门禁测试（fail-closed + 变异鉴别力）
 * ----------------------------------------------------------------------------
 * 覆盖三层：
 *  1) 判据层：占位符/已证伪主机/CORS 非法值 ⇒ 必红；合法配置 ⇒ 不误报。
 *  2) 完整性层：部署产物没有可用后端入口（env 缺失且 rewrites 为空）⇒ 必红。
 *  3) 仓库事实回归：committed frontend/vercel.json 不得重新引入占位符、
 *     门禁接线不得被拆掉——一旦有人把配置改回「看起来合法但未配置」的状态
 *     （如 autograph-backend.yourusername.up.railway.app，或已验证不存在的
 *     autograph-backend.up.railway.app），本文件对应用例必须变红。
 */
import { describe, expect, it } from 'vitest';
import { readFileSync } from 'node:fs';
import {
  verifyVercelConfig,
  collectPlaceholderHits,
  judgeCorsOrigin,
  DEFAULT_CONFIG_PATH,
} from './verify-vercel-config.mjs';

/** 仓库内真实提交的 vercel.json（与发布物同源，防漂移） */
const committedConfigPath = new URL('../vercel.json', import.meta.url);
const committedText = readFileSync(committedConfigPath, 'utf8');
const committedConfig = JSON.parse(committedText);
const committedPkg = JSON.parse(readFileSync(new URL('../package.json', import.meta.url), 'utf8'));

/** 合法示例（仅作测试输入，不代表真实部署地址） */
const LEGAL_HTTPS_URL = 'https://autograph-backend-prod.up.railway.app';
const LEGAL_ORIGIN = 'https://autograph-ai-prod.vercel.app';

const noEnv = {};

describe('占位符判据（变异鉴别力：看起来合法但未配置 ⇒ 必须判红）', () => {
  it('拒绝 legacy railway 占位符 rewrites destination（yourusername 从未替换的原始缺陷）', () => {
    const cfg = {
      rewrites: [{ source: '/api/:path*', destination: 'https://autograph-backend.yourusername.up.railway.app/api/:path*' }],
      headers: [],
    };
    const reds = verifyVercelConfig({ config: cfg, env: noEnv });
    expect(reds.some((r) => r.includes('占位符') || r.includes('yourusername'))).toBe(true);
  });

  it('拒绝 CORS 占位符 origin（https://your-frontend.vercel.app）', () => {
    const cfg = {
      rewrites: [],
      headers: [{ source: '/api/(.*)', headers: [{ key: 'Access-Control-Allow-Origin', value: 'https://your-frontend.vercel.app' }] }],
    };
    const reds = verifyVercelConfig({ config: cfg, env: { VITE_API_BASE_URL: LEGAL_HTTPS_URL } });
    expect(reds.some((r) => r.includes('占位符') || r.includes('your-frontend'))).toBe(true);
  });

  it('拒绝已证伪主机 autograph-backend.up.railway.app（curl 404 Application not found）——「看起来合法但未配置」的变异靶', () => {
    const cfg = {
      rewrites: [{ source: '/api/:path*', destination: 'https://autograph-backend.up.railway.app/api/:path*' }],
      headers: [],
    };
    const reds = verifyVercelConfig({ config: cfg, env: noEnv });
    expect(reds.some((r) => r.includes('已验证不存在'))).toBe(true);
  });

  it('拒绝主机名含下划线的「编造型」域名', () => {
    const cfg = {
      rewrites: [{ source: '/api/:path*', destination: 'https://my_backend.example.com/api/:path*' }],
      headers: [],
    };
    const reds = verifyVercelConfig({ config: cfg, env: noEnv });
    expect(reds.some((r) => r.includes('下划线'))).toBe(true);
  });

  it('拒绝非 https 的后端入口（http 明文 / 无 scheme）', () => {
    for (const bad of ['http://autograph-backend-prod.up.railway.app', '//autograph-backend-prod.up.railway.app']) {
      const reds = verifyVercelConfig({ config: { rewrites: [], headers: [] }, env: { VITE_API_BASE_URL: bad } });
      expect(reds.some((r) => r.includes('https'))).toBe(true);
    }
  });

  it('拒绝 CORS 通配符 *（与 backend settings.py 生产口径一致）', () => {
    expect(judgeCorsOrigin('origin', '*').some((r) => r.includes('通配符'))).toBe(true);
  });

  it('拒绝带路径/查询串的 origin（CORS 白名单必须是纯 origin）', () => {
    for (const bad of ['https://x.vercel.app/foo', 'https://x.vercel.app/?a=1']) {
      expect(judgeCorsOrigin('origin', bad).length).toBeGreaterThan(0);
    }
  });
});

describe('fail-closed 完整性：部署产物必须有可用的后端入口', () => {
  it('默认未配置形态（rewrites 空 + 无 VITE_API_BASE_URL）⇒ 必须判红阻断构建', () => {
    const cfg = { rewrites: [], headers: [] };
    const reds = verifyVercelConfig({ config: cfg, env: noEnv });
    expect(reds.some((r) => r.includes('没有可用的后端入口'))).toBe(true);
  });

  it('env VITE_API_BASE_URL 为占位符 + rewrites 空 ⇒ 判红', () => {
    const cfg = { rewrites: [], headers: [] };
    const reds = verifyVercelConfig({ config: cfg, env: { VITE_API_BASE_URL: 'https://your-backend-url.up.railway.app' } });
    expect(reds.length).toBeGreaterThan(0);
  });

  it('rewrites 缺失字段（非数组）⇒ 判红', () => {
    const cfg = { headers: [] };
    const reds = verifyVercelConfig({ config: cfg, env: noEnv });
    expect(reds.some((r) => r.includes('缺少 rewrites'))).toBe(true);
  });
});

describe('配置完整时不误报（fail-closed 不应误伤合法配置）', () => {
  it('直连形态：VITE_API_BASE_URL 合法 https + rewrites 空 ⇒ 通过', () => {
    const cfg = { rewrites: [], headers: [] };
    const reds = verifyVercelConfig({ config: cfg, env: { VITE_API_BASE_URL: LEGAL_HTTPS_URL } });
    expect(reds).toEqual([]);
  });

  it('同源代理形态：rewrites destination 合法 + 无 env ⇒ 通过', () => {
    const cfg = {
      rewrites: [{ source: '/api/:path*', destination: `${LEGAL_HTTPS_URL}/api/:path*` }],
      headers: [],
    };
    const reds = verifyVercelConfig({ config: cfg, env: noEnv });
    expect(reds).toEqual([]);
  });

  it('双形态同时提供 ⇒ 通过', () => {
    const cfg = {
      rewrites: [{ source: '/api/:path*', destination: `${LEGAL_HTTPS_URL}/api/:path*` }],
      headers: [{ source: '/api/(.*)', headers: [{ key: 'Access-Control-Allow-Origin', value: LEGAL_ORIGIN }] }],
    };
    const reds = verifyVercelConfig({ config: cfg, env: { VITE_API_BASE_URL: LEGAL_HTTPS_URL } });
    expect(reds).toEqual([]);
  });
});

describe('仓库事实回归（变异鉴别力：committed 配置被改回占位符 ⇒ 本组测试变红）', () => {
  it('committed frontend/vercel.json 全局扫描无占位符标记', () => {
    expect(collectPlaceholderHits(committedText)).toEqual([]);
  });

  it('committed vercel.json 的 rewrites/headers 是合法数组（未配置时为空，结构可辨识）', () => {
    expect(Array.isArray(committedConfig.rewrites)).toBe(true);
    expect(Array.isArray(committedConfig.headers)).toBe(true);
  });

  it('门禁接线未拆：buildCommand 必须经过 build:vercel（verify-vercel-config.mjs）', () => {
    expect(committedConfig.buildCommand).toContain('build:vercel');
    expect(committedPkg.scripts['build:vercel']).toContain('verify-vercel-config.mjs');
  });
});