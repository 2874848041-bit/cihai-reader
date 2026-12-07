const { chromium } = require('playwright-core');
const path=require('path'), fs=require('fs');
const EXEC = path.join(process.env.HOME,'Library/Caches/ms-playwright/chromium-1148/chrome-mac/Chromium.app/Contents/MacOS/Chromium');
const out=path.join(__dirname,'shots'); fs.mkdirSync(out,{recursive:true});
(async () => {
  const b = await chromium.launch({ executablePath: EXEC });
  const c = await b.newContext({ viewport:{width:390,height:844}, deviceScaleFactor:2, isMobile:true, hasTouch:true, locale:'zh-CN' });
  const p = await c.newPage();
  const errs=[]; p.on('pageerror',e=>errs.push('pageerror: '+e.message));
  await p.goto(process.argv[2], {waitUntil:'load'});
  await p.waitForTimeout(3000);
  const f = p.frames().find(x => x !== p.mainFrame());
  if (!f) { console.log('❌ 没找到内容 frame'); await b.close(); return; }

  console.log('词库:', await f.evaluate(()=>(window.CET4_WORDS||[]).length));
  console.log('书库:', await f.evaluate(()=>(window.CET4_BOOKS||[]).length));
  console.log('主题数:', await f.evaluate(()=>(window.THEMES||[]).length));

  // 底部导航有「阅读」
  console.log('有阅读 Tab:', await f.locator('nav.tabs button[data-v="read"]').count());

  // 切到阅读 → 书库
  await f.locator('nav.tabs button[data-v="read"]').click(); await p.waitForTimeout(500);
  await f.locator('text=书库').first().click(); await p.waitForTimeout(500);
  await p.screenshot({path:path.join(out,'v2-01-lib.png')});

  // 打开麦琪的礼物
  await f.evaluate(()=>openReader('gift_magi',1,0)); await p.waitForTimeout(700);
  console.log('中文:', await f.evaluate(()=>document.querySelector('#reader .rdzh').textContent.slice(0,26)));
  await p.screenshot({path:path.join(out,'v2-02-magi.png')});
  await f.locator('#reader button:has-text("下一段")').click(); await p.waitForTimeout(500);
  console.log('翻段后:', await f.evaluate(()=>document.querySelector('#reader .prog').textContent));
  await f.locator('#reader .x').click(); await p.waitForTimeout(400);

  // 外观：切夜间
  await f.evaluate(()=>{ setTheme('night'); show('set'); }); await p.waitForTimeout(500);
  await p.screenshot({path:path.join(out,'v2-03-night.png')});

  // 学习流程：集中考核
  await f.evaluate(()=>{ setTheme('sky'); show('home'); }); await p.waitForTimeout(300);
  await f.locator('text=开始学习').first().click(); await p.waitForTimeout(500);
  console.log('学习页阶段:', await f.evaluate(()=>window.SS && window.SS.phase));
  await p.screenshot({path:path.join(out,'v2-04-study.png')});

  console.log('报错:', errs.length, errs.slice(0,5));
  await b.close();
})();
