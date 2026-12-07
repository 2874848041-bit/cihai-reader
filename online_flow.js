const { chromium } = require('playwright-core');
const path = require('path');
const EXEC = path.join(process.env.HOME,'Library/Caches/ms-playwright/chromium-1148/chrome-mac/Chromium.app/Contents/MacOS/Chromium');
(async () => {
  const b = await chromium.launch({ executablePath: EXEC });
  const c = await b.newContext({ viewport:{width:390,height:844}, deviceScaleFactor:2, isMobile:true, hasTouch:true, locale:'zh-CN' });
  const p = await c.newPage();
  const errs=[]; p.on('pageerror',e=>errs.push('pageerror: '+e.message));
  p.on('console',m=>{if(m.type()==='error')errs.push('console: '+m.text())});
  await p.goto(process.argv[2], {waitUntil:'load'});
  await p.waitForTimeout(2500);
  const f = p.frames().find(x => x !== p.mainFrame());
  if (!f) { console.log('没有找到内容 frame'); await b.close(); return; }

  await f.locator('text=开始学习').first().click();
  await f.waitForTimeout(400);
  await p.screenshot({path:'shots/21-online-study.png'});
  await f.locator('text=记住了').first().click();
  await f.waitForTimeout(400);
  await p.screenshot({path:'shots/22-online-quiz.png'});

  // 用页面内部状态答对第 1 题（e2z）
  const q = await f.evaluate(() => window.SS && window.SS.quiz ? window.SS.quiz[window.SS.qi] : null);
  console.log('第一题类型:', q && q.type, '| 是否有全局 SS:', !!q);
  if (q) {
    await f.locator('#study .opt[data-id="'+q.ans+'"]').first().click();
    await f.waitForTimeout(900);
    await p.screenshot({path:'shots/23-online-quiz2.png'});
  }
  console.log('报错数:', errs.length, errs.slice(0,5));
  await b.close();
})();
