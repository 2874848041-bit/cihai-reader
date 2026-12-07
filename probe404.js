const { chromium } = require('playwright-core');
const path=require('path');
const EXEC = path.join(process.env.HOME,'Library/Caches/ms-playwright/chromium-1148/chrome-mac/Chromium.app/Contents/MacOS/Chromium');
(async () => {
  const b = await chromium.launch({ executablePath: EXEC });
  const p = await b.newPage({ viewport:{width:390,height:844} });
  p.on('requestfailed', r => console.log('失败请求:', r.url().slice(0,120), '|', r.failure() && r.failure().errorText));
  await p.goto(process.argv[2], {waitUntil:'load'}); await p.waitForTimeout(2000);
  await b.close();
})();
