const { chromium } = require('playwright-core');
const path = require('path');
const EXEC = path.join(process.env.HOME,'Library/Caches/ms-playwright/chromium-1148/chrome-mac/Chromium.app/Contents/MacOS/Chromium');
(async () => {
  const b = await chromium.launch({ executablePath: EXEC });
  const p = await b.newPage({ viewport:{width:390,height:844} });
  const errs=[]; p.on('pageerror',e=>errs.push('pageerror: '+e.message));
  p.on('console',m=>{if(m.type()==='error')errs.push('console: '+m.text())});
  const resp = await p.goto(process.argv[2], {waitUntil:'load', timeout:30000});
  await p.waitForTimeout(2500);
  console.log('状态码:', resp.status(), '最终URL:', p.url());
  console.log('标题:', await p.title());
  console.log('词库:', await p.evaluate(()=> (window.CET4_WORDS||[]).length));
  console.log('报错:', errs.length, errs.slice(0,5));
  await p.screenshot({path:'shots/20-online.png'});
  await b.close();
})();
