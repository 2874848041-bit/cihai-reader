const { chromium } = require('playwright-core');
const path=require('path'), fs=require('fs');
const EXEC = path.join(process.env.HOME,'Library/Caches/ms-playwright/chromium-1148/chrome-mac/Chromium.app/Contents/MacOS/Chromium');
const out=path.join(__dirname,'shots'); fs.mkdirSync(out,{recursive:true});
(async () => {
  const b = await chromium.launch({ executablePath: EXEC });
  const c = await b.newContext({ viewport:{width:390,height:844}, deviceScaleFactor:2, isMobile:true, hasTouch:true, locale:'zh-CN' });
  const p = await c.newPage();
  const errs=[]; p.on('pageerror',e=>errs.push('pageerror: '+e.message)); p.on('console',m=>{if(m.type()==='error')errs.push('console: '+m.text())});
  const t0=Date.now();
  await p.goto(process.argv[2]); await p.waitForTimeout(900);
  console.log('首屏耗时 ms:', Date.now()-t0);
  console.log('书库条数:', await p.evaluate(()=>(window.CET4_BOOKS||[]).length));

  // 短篇（有翻译）
  await p.evaluate(()=>openReader('gift_magi',1,0)); await p.waitForTimeout(500);
  console.log('短篇中文:', await p.evaluate(()=>document.querySelector('#reader .rdzh').textContent.slice(0,26)));
  await p.locator('#reader .x').click(); await p.waitForTimeout(300);

  // 长篇（内联 JSON 按需解析）
  await p.evaluate(()=>openReader('gatsby',1,0)); await p.waitForTimeout(700);
  console.log('长篇第1章英文:', await p.evaluate(()=>document.querySelector('#reader .rden').textContent.slice(0,50)));
  console.log('长篇第1章中文:', await p.evaluate(()=>{const e=document.querySelector('#reader .rdzh');return e?e.textContent.slice(0,30):'(无)';}));
  // 跳章节
  await p.locator('#reader .seg button:has-text("5")').click(); await p.waitForTimeout(700);
  console.log('跳到第5章:', await p.evaluate(()=>document.querySelector('#reader .prog').textContent));
  console.log('第5章英文:', await p.evaluate(()=>document.querySelector('#reader .rden').textContent.slice(0,50)));
  await p.screenshot({path:path.join(out,'s01-single-gatsby.png')});

  console.log('报错:', errs.length, errs.slice(0,5));
  await b.close();
})();
