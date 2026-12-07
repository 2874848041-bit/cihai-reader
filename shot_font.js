const { chromium } = require('playwright-core');
const path=require('path');
const EXEC = path.join(process.env.HOME,'Library/Caches/ms-playwright/chromium-1148/chrome-mac/Chromium.app/Contents/MacOS/Chromium');
(async () => {
  const b = await chromium.launch({ executablePath: EXEC });
  const c = await b.newContext({ viewport:{width:390,height:844}, deviceScaleFactor:2, isMobile:true, hasTouch:true, locale:'zh-CN' });
  const p = await c.newPage();
  await p.goto(process.argv[2]); await p.waitForTimeout(700);
  await p.evaluate(()=>show('set')); await p.waitForTimeout(400);
  const box = await p.locator('h2:has-text("外观 · 字体")').locator('..').boundingBox();
  await p.evaluate(y=>window.scrollTo(0,y-20), box.y);
  await p.waitForTimeout(400);
  await p.screenshot({path:'shots/f01-font-card.png'});
  await b.close();
})();
