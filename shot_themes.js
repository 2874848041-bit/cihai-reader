const { chromium } = require('playwright-core');
const path = require('path');
const fs = require('fs');
const EXEC = path.join(process.env.HOME,'Library/Caches/ms-playwright/chromium-1148/chrome-mac/Chromium.app/Contents/MacOS/Chromium');
const out = path.join(__dirname,'shots'); fs.mkdirSync(out,{recursive:true});
(async () => {
  const b = await chromium.launch({ executablePath: EXEC });
  const c = await b.newContext({ viewport:{width:390,height:844}, deviceScaleFactor:2, isMobile:true, hasTouch:true, locale:'zh-CN' });
  const p = await c.newPage();
  const errs=[]; p.on('pageerror',e=>errs.push('pageerror: '+e.message)); p.on('console',m=>{if(m.type()==='error')errs.push('console: '+m.text())});
  await p.goto(process.argv[2]); await p.waitForTimeout(700);
  const ids = await p.evaluate(()=>window.THEMES.map(t=>t.id));
  for (const id of ids) {
    await p.evaluate(i=>{ setTheme(i); show('set'); }, id);
    await p.waitForTimeout(250);
    await p.screenshot({path: path.join(out,'theme-'+id+'.png')});
  }
  await p.evaluate(()=>{ setTheme('sky'); show('home'); });
  await p.waitForTimeout(200);
  await p.screenshot({path: path.join(out,'theme-home-sky.png')});
  await p.evaluate(()=>{ setTheme('night'); show('home'); });
  await p.waitForTimeout(200);
  await p.screenshot({path: path.join(out,'theme-home-night.png')});
  console.log('风格数:', ids.length, '报错:', errs.length, errs.slice(0,5));
  await b.close();
})();
