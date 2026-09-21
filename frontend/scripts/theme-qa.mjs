import { chromium } from '@playwright/test';
import { mkdirSync, writeFileSync } from 'node:fs';

const evidenceDir = '/Volumes/software/new-code/autograph.ai/.omo/evidence/theme-refactor';
mkdirSync(evidenceDir, { recursive: true });
const targets = [
  { route: '/', name: 'root' },
  { route: '/settings', name: 'settings' },
];
const viewports = [375, 768, 1280];
const themes = ['light', 'dark'];
const results = [];
const browser = await chromium.launch({ headless: true });
try {
  for (const { route, name } of targets) {
    for (const theme of themes) {
      for (const width of viewports) {
        const pageErrors = [];
        const consoleErrors = [];
const page = await browser.newPage({ viewport: { width, height: 900 } });
        page.on('pageerror', (error) => pageErrors.push(error.message));
        page.on('console', (message) => {
          if (message.type() === 'error') consoleErrors.push(message.text());
        });
        const userPayload = {
          id: 1,
          username: 'QA用户',
          email: 'qa@example.com',
          role: 'admin',
          permissions: ['*'],
        };
        await page.route('**/api/v1/**', async (route) => {
          const url = route.request().url();
          let body = '{}';
          if (url.includes('/auth/verify-token')) {
            body = JSON.stringify({ success: true, data: { user: userPayload } });
          } else if (url.includes('/auth/user') || url.includes('/user/profile')) {
            body = JSON.stringify({ success: true, data: userPayload });
          }
          await route.fulfill({ status: 200, contentType: 'application/json', body });
        });
        await page.goto(`http://127.0.0.1:4174/`, { waitUntil: 'networkidle' });
        await page.evaluate((value) => {
          localStorage.setItem('auth_token', value);
          localStorage.setItem(
            'userInfo_1',
            JSON.stringify({ id: 1, username: 'QA用户', role: 'admin', permissions: ['*'] }),
          );
        }, `qa-token-${name}`);
        await page.context().addCookies([{ name: 'token', value: `qa-token-${name}`, url: 'http://127.0.0.1:4174' }]);
        await page.goto(`http://127.0.0.1:4174${route}`, { waitUntil: 'networkidle' });
        await page.evaluate((value) => {
          document.documentElement.dataset.theme = value;
          document.documentElement.classList.toggle('dark', value === 'dark');
        }, theme);
        await page.waitForTimeout(200);
        const metrics = await page.evaluate(() => {
          const body = getComputedStyle(document.body);
          const candidates = document.querySelectorAll(
            '.el-card, .page-card, .card, .card-box, .panel, .login-card',
          );
          let cardColor = body.color;
          let cardBackground = body.backgroundColor;
          let cardFound = false;
          for (const el of candidates) {
            const style = getComputedStyle(el);
            if (style.color && style.color !== 'rgba(0, 0, 0, 0)') {
              cardColor = style.color;
              cardBackground = style.backgroundColor;
              cardFound = true;
              break;
            }
          }
          return {
            scrollWidth: document.documentElement.scrollWidth,
            clientWidth: document.documentElement.clientWidth,
            bodyColor: body.color,
            bodyBackground: body.backgroundColor,
            cardFound,
            cardColor,
            cardBackground,
          };
        });
        await page.screenshot({ path: `${evidenceDir}/${name}-${theme}-${width}.png`, fullPage: true });
        results.push({ route: name, theme, width, metrics, pageErrors, consoleErrors });
        await page.close();
      }
    }
  }
} finally {
  await browser.close();
}
writeFileSync(`${evidenceDir}/summary.json`, JSON.stringify({ results }, null, 2));
const failures = results.filter(
  (result) =>
    result.pageErrors.length ||
    result.consoleErrors.length ||
    result.metrics.scrollWidth > result.metrics.clientWidth ||
    !result.metrics.bodyColor ||
    !result.metrics.cardColor,
);
if (failures.length) {
  console.error(JSON.stringify({ failures }, null, 2));
  process.exitCode = 1;
} else {
  console.log('ALL OK');
}
