const { chromium } = require('playwright-core');
const path = require('path');
const EXEC = path.join(process.env.HOME,'Library/Caches/ms-playwright/chromium-1148/chrome-mac/Chromium.app/Contents/MacOS/Chromium');
(async () => {
  const b = await chromium.launch({ executablePath: EXEC });
  const p = await b.newPage({ viewport:{width:390,height:844} });
  await p.goto(process.argv[2], {waitUntil:'load'});
  await p.waitForTimeout(2500);
  console.log('frame 数:', p.frames().length);
  p.frames().forEach((f,i)=>console.log(' ', i, f.url().slice(0,90)));
  for (const f of p.frames()) {
    const n = await f.locator('text=开始学习').count().catch(()=>0);
    if (n) console.log('在 frame', f.url().slice(0,60), '找到开始学习按钮', n);
  }
  await b.close();
})();
