import { chromium } from '@playwright/test';
import { writeFileSync } from 'node:fs';

const userPayload = { id: 1, username: 'QA用户', email: 'qa@example.com', role: 'admin', permissions: ['*'] };
const browser = await chromium.launch({ headless: true });
const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
await page.route('**/api/v1/**', async (route) => {
  const url = route.request().url();
  let body = '{}';
  if (url.includes('/auth/verify-token')) body = JSON.stringify({ success: true, data: { user: userPayload } });
  await route.fulfill({ status: 200, contentType: 'application/json', body });
});
await page.goto('http://127.0.0.1:4174/', { waitUntil: 'networkidle' });
await page.evaluate(() => {
  const t = 'qa-probe';
  localStorage.setItem('auth_token', t);
  localStorage.setItem('userInfo_1', JSON.stringify({ id: 1, username: 'QA用户', role: 'admin', permissions: ['*'] }));
  document.cookie = `token=${t}; path=/`;
});
const probe = async (theme) => {
  await page.evaluate((v) => {
    document.documentElement.dataset.theme = v;
    document.documentElement.classList.toggle('dark', v === 'dark');
  }, theme);
  await page.waitForTimeout(300);
  return page.evaluate(() => {
    const sel = [
      '.provider-name', '.provider-type', '.stat-value', '.stat-label',
      '.api-key-status', '.platform-description', '.summary-number', '.summary-label',
      '.model-name', '.provider-card .card', '.provider-card', '.config-card',
      '.el-card', '.el-card__body',
    ];
    const out = [];
    const seen = new Set();
    for (const s of sel) {
      const el = document.querySelector(s);
      if (!el) { if (!seen.has(s)) { out.push({ sel: s, found: false }); seen.add(s); } continue; }
      const cs = getComputedStyle(el);
      out.push({ sel: s, found: true, color: cs.color, bg: cs.backgroundColor, fontSize: cs.fontSize, fontWeight: cs.fontWeight });
    }
    return out;
  });
};
const light = await probe('light');
const dark = await probe('dark');
writeFileSync('/Volumes/software/new-code/autograph.ai/.omo/evidence/theme-refactor/settings-probe.json', JSON.stringify({ light, dark }, null, 2));
console.log(JSON.stringify({ light, dark }, null, 2));
await browser.close();