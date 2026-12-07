const { chromium } = require('playwright-core');
const path=require('path');
const EXEC = path.join(process.env.HOME,'Library/Caches/ms-playwright/chromium-1148/chrome-mac/Chromium.app/Contents/MacOS/Chromium');
(async () => {
  const b = await chromium.launch({ executablePath: EXEC });
  const c = await b.newContext({ viewport:{width:390,height:844}, deviceScaleFactor:2, isMobile:true, hasTouch:true, locale:'zh-CN' });
  const p = await c.newPage();
  const errs=[]; p.on('pageerror',e=>errs.push(e.message));
  await p.goto(process.argv[2]); await p.waitForTimeout(700);
  const r = await p.evaluate(()=>THEMES.map(t=>{
    setTheme(t.id);
    return t.id+' → 图标='+document.body.getAttribute('data-icon')+' 字体='+getComputedStyle(document.documentElement).getPropertyValue('--font').slice(0,26);
  }));
  console.log(r.join('\n'));
  console.log('报错:', errs.length);
  await b.close();
})();
