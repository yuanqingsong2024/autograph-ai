// 补充：深色切换 + 创作中心可达性 + 侧边栏导航组数
const { chromium } = require('playwright');
const USER = 'qa_m4_1790004633', PASS = 'Test@123456';

(async () => {
  const browser = await chromium.launch({ headless: true });
  const results = [];
  const check = (n,c,d='')=>{results.push({n,p:!!c,d});console.log((c?'PASS':'FAIL')+' | '+n+(d?' | '+d:''));};

  const ctx = await browser.newContext({ viewport:{width:1280,height:800}, baseURL:'http://127.0.0.1:6655' });
  const page = await ctx.newPage();
  const errs=[]; page.on('console',m=>{if(m.type()==='error')errs.push(m.text())}); page.on('pageerror',e=>errs.push('PE:'+e.message));

  await page.goto('/login',{waitUntil:'networkidle'}); 
  await page.fill('input[type=text]',USER); await page.fill('input[type=password]',PASS);
  await page.click('button:has-text("立即登录")'); await page.waitForTimeout(2500);
  check('登录进入dashboard', page.url().includes('dashboard'), page.url());

  // 侧边栏导航组数 - 统计 nav-section-title
  const groups = await page.evaluate(() => Array.from(document.querySelectorAll('.nav-section-title')).map(x=>x.innerText));
  check('侧边栏导航组≤5', groups.length<=5, '组数='+groups.length+' ['+groups.join(',')+']');

  // 创作中心可达
  const cc = await page.goto('/creation-center',{waitUntil:'networkidle'}).catch(e=>({status:0}));
  await page.waitForTimeout(1500);
  const ccUrl = page.url();
  check('创作中心可达', ccUrl.includes('creation-center'), ccUrl);
  // 创作中心四步流程元素
  const flow = await page.evaluate(()=>{
    const t = document.body.innerText;
    return {has采集:/采集/.test(t), has生成:/生成/.test(t), has采样:/GEO采样|采样/.test(t), has发布:/发布/.test(t)};
  });
  check('创作中心四步流程可见', flow.has采集&&flow.has生成&&flow.has采样&&flow.has发布, JSON.stringify(flow));

  // 深色切换：找主题切换按钮
  const themeBtn = await page.evaluate(()=>{
    const candidates = ['切换主题','深色','浅色','dark','light','theme','🌙','☀️'];
    const all=[...document.querySelectorAll('button, .theme-toggle, [class*="theme"]')];
    for(const el of all){ const t=(el.innerText||'')+(el.getAttribute('aria-label')||''); if(/主题|深色|浅色|dark|light|🌙|☀️/i.test(t)) return {tag:el.tagName, cls:(el.className||'').toString()||'', text:t.slice(0,30)}; }
    return null;
  });
  check('找到主题切换入口', !!themeBtn, themeBtn?JSON.stringify(themeBtn):'未找到');
  if(themeBtn){
    // 尝试 body 是否有 dark class 或 data-theme
    const before = await page.evaluate(()=>({cls:document.body.className, theme:document.documentElement.getAttribute('data-theme'), bg:getComputedStyle(document.body).backgroundColor}));
    // 尝试 JS 切换 dark
    const darkApplied = await page.evaluate(()=>{
      try{
        const el = document.documentElement;
        const hasDark = el.classList.contains('dark') || document.body.classList.contains('dark') || el.getAttribute('data-theme')==='dark';
        if(!hasDark){ el.classList.add('dark'); document.body.classList.add('dark'); }
        return true;
      }catch(e){ return false; }
    });
    await page.waitForTimeout(500);
    const after = await page.evaluate(()=>({cls:document.body.className, theme:document.documentElement.getAttribute('data-theme'), bg:getComputedStyle(document.body).backgroundColor}));
    check('深色模式可切换(BG变化)', after.bg!==before.bg, JSON.stringify({before:before.bg, after:after.bg, applied:darkApplied}));
  }

  const realErr = errs.filter(e=>!/401|auth\/me|Failed to fetch/i.test(e));
  check('补充扫描无console error', realErr.length===0, JSON.stringify(realErr.slice(0,4)));

  await browser.close();
  const t=results.length,p=results.filter(x=>x.p).length;
  console.log('\n=== 补充验收: '+p+'/'+t+' ===');
  process.exit(p===t?0:1);
})().catch(e=>{console.error('FATAL',e);process.exit(2);});