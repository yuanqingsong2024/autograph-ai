// autograph 产品化前端功能测试
const { chromium } = require('playwright');
const USER='qatest', PASS='Test@123456';
(async()=>{
  const browser=await chromium.launch({headless:true});
  const results=[];
  const check=(n,c,d='')=>{results.push({n,p:!!c,d});console.log((c?'PASS':'FAIL')+' | '+n+(d?' | '+d:''));};
  const ctx=await browser.newContext({viewport:{width:1280,height:800},baseURL:'http://127.0.0.1:6655'});
  const page=await ctx.newPage();
  const errs=[]; page.on('console',m=>{if(m.type()==='error')errs.push(m.text())}); page.on('pageerror',e=>errs.push('PE:'+e.message));

  // 1. 登录
  await page.goto('/login',{waitUntil:'networkidle'});
  await page.fill('input[type=text]',USER).catch(()=>{});
  await page.fill('input[type=password]',PASS).catch(()=>{});
  await page.click('button:has-text("立即登录")'); await page.waitForTimeout(2500);
  check('登录跳转dashboard', page.url().includes('dashboard'), page.url());

  // 2. 核心页面可达性
  const pages=['/dashboard','/creation-center','/content-library','/workspace','/seo/analyze','/geo/dashboard','/geo/analyze','/settings'];
  for(const p of pages){
    await page.goto(p,{waitUntil:'networkidle'}).catch(()=>{});
    await page.waitForTimeout(1200);
    // 检查是否有错误页面
    const errPage=await page.evaluate(()=>!!document.querySelector('.error-page') && getComputedStyle(document.querySelector('.error-page')).display!=='none');
    const hasContent=await page.evaluate(()=>document.body.innerText.length>50);
    check('页面可达 '+p, !errPage && hasContent, (errPage?'error-page':'')+(hasContent?'':'空'));
  }
  // 3. 创作中心四步流程
  await page.goto('/creation-center',{waitUntil:'networkidle'}); await page.waitForTimeout(1500);
  const flow=await page.evaluate(()=>{const t=document.body.innerText;return {采集:/采集/.test(t),生成:/生成/.test(t),采样:/GEO采样|采样/.test(t),发布:/发布/.test(t)};});
  check('创作中心四步', flow.采集&&flow.生成&&flow.采样&&flow.发布, JSON.stringify(flow));

  const realErr=errs.filter(e=>!/fonts.googleapis|Content-Security|401|auth\/me/i.test(e));
  check('无严重console error', realErr.length===0, JSON.stringify(realErr.slice(0,4)));

  await browser.close();
  const t=results.length,p=results.filter(x=>x.p).length;
  console.log('\n=== 前端功能: '+p+'/'+t+' ===');
  process.exit(p===t?0:1);
})().catch(e=>{console.error('FATAL',e);process.exit(2);});