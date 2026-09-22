// autograph M4 UI 验收 - 独立 Playwright 脚本（连现有 dev server）
const { chromium } = require('playwright');
const API = 'http://127.0.0.1:8000';
const USER = 'qa_m4_1790004633', PASS = 'Test@123456';

// EP 默认色集合
const EP_REGEX = /#409eff|#67c23a|#f56c6c|#e6a23c|rgb\(64,\s*158,\s*255\)|rgb\(103,\s*194,\s*58\)|rgb\(245,\s*108,\s*108\)|rgb\(230,\s*162,\s*60\)/i;

async function scan(inputs, cb) {
  // 递归遍历 SCAN 函数验证
}

(async () => {
  const browser = await chromium.launch({ headless: true });
  const results = [];
  const check = (name, cond, detail='') => { results.push({name, pass:!!cond, detail}); console.log((cond?'PASS':'FAIL')+' | '+name+(detail?' | '+detail:'')); };

  for (const viewport of [
    { name:'desktop-1280', w:1280, h:800 },
    { name:'tablet-768', w:768, h:1024 },
    { name:'mobile-480', w:480, h:900 },
  ]) {
    const ctx = await browser.newContext({ viewport:{width:viewport.w, height:viewport.h}, baseURL:'http://127.0.0.1:6655' });
    const page = await ctx.newPage();
    const errors = [], warns = [];
    page.on('console', m => { if(m.type()==='error') errors.push(m.text()); if(m.type()==='warning') warns.push(m.text()); });
    page.on('pageerror', e => errors.push('PAGEERROR:'+e.message));

    // 登录
    await page.goto('/login', {waitUntil:'networkidle'}).catch(()=>{});
    // 填表单
    await page.fill('input[type=text]', USER).catch(e=>check(viewport.name+' 填用户名', false, e.message));
    await page.fill('input[type=password]', PASS).catch(e=>check(viewport.name+' 填密码', false, e.message));
    await page.click('button:has-text("立即登录")').catch(e=>{});
    await page.waitForTimeout(2500);

    const url = page.url();
    const reachedDashboard = url.includes('/dashboard') || url.includes('dashboard');
    check(viewport.name+' 登录跳转', reachedDashboard, url);

    // 若登录成功，扫描 Dashboard 可见 EP 色
    if (reachedDashboard) {
      await page.waitForTimeout(1000);
      // 横向滚动检查
      const hscroll = await page.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth);
      check(viewport.name+' 无横向滚动', !hscroll, 'scrollW='+(await page.evaluate(()=>document.documentElement.scrollWidth))+' clientW='+(await page.evaluate(()=>document.documentElement.clientWidth)));

      // 扫描可见 EP 色
      const regexSrc = EP_REGEX.source.replace(/\\/g,'\\\\');
      const ep = await page.evaluate((regexSrc2) => {
        const re = new RegExp(regexSrc2, 'i');
        const found = [];
        document.querySelectorAll('*').forEach(el => {
          const cs = getComputedStyle(el);
          for (const p of ['color','backgroundColor','borderColor']) {
            const v = (cs[p]||'').replace(/ /g,'');
            if (re.test(v) && (el.offsetParent !== null || el.getClientRects().length)) {
              const cls=(el.className||'').toString();
              found.push({p, v, tag:el.tagName, cls:(cls||'').slice(0,60), text:(el.innerText||'').slice(0,30)});
            }
          }
        });
        return found.slice(0,15);
      }, regexSrc);
      check(viewport.name+' 无EP色残留', ep.length===0, JSON.stringify(ep));
    }

    // console errors（登录前初始化 401 属正常，过滤）
    const realErr = errors.filter(e => !/401|Failed to fetch|auth\/me/i.test(e));
    check(viewport.name+' 无console error', realErr.length===0, JSON.stringify(realErr.slice(0,5)));

    await ctx.close();
  }
  await browser.close();
  const total = results.length, pass = results.filter(r=>r.pass).length;
  console.log('\n===== M4 UI 验收: '+pass+'/'+total+' =====');
  process.exit(pass===total?0:1);
})().catch(e=>{ console.error('FATAL',e); process.exit(2); });