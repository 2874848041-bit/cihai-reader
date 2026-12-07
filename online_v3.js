const { chromium } = require('playwright-core');
const path=require('path');
const EXEC = path.join(process.env.HOME,'Library/Caches/ms-playwright/chromium-1148/chrome-mac/Chromium.app/Contents/MacOS/Chromium');
(async () => {
  const b = await chromium.launch({ executablePath: EXEC });
  const c = await b.newContext({ viewport:{width:390,height:844}, deviceScaleFactor:2, isMobile:true, hasTouch:true, locale:'zh-CN' });
  const p = await c.newPage();
  const errs=[]; p.on('pageerror',e=>errs.push('pageerror: '+e.message));
  await p.goto(process.argv[2], {waitUntil:'load'}); await p.waitForTimeout(3000);
  const f = p.frames().find(x => x !== p.mainFrame());
  if (!f) { console.log('❌ 没找到内容 frame'); await b.close(); return; }
  console.log('图标数:', await f.evaluate(()=>Object.keys(window.ICONS||{}).length));
  console.log('导航图标已渲染:', await f.evaluate(()=>!!document.querySelector('.navic svg')));
  console.log('图标样式数:', await f.evaluate(()=>ICON_STYLES.length), '字体数:', await f.evaluate(()=>FONTS.length));
  console.log('默认 data-icon:', await f.evaluate(()=>document.body.getAttribute('data-icon')));
  await f.evaluate(()=>setTheme('sakura')); await p.waitForTimeout(300);
  console.log('切樱花后:', await f.evaluate(()=>document.body.getAttribute('data-icon')+' / '+getComputedStyle(document.documentElement).getPropertyValue('--font').slice(0,18)));
  await f.evaluate(()=>setTheme('paper')); await p.waitForTimeout(300);
  console.log('切暖纸后:', await f.evaluate(()=>document.body.getAttribute('data-icon')+' / '+getComputedStyle(document.documentElement).getPropertyValue('--font').slice(0,18)));
  await f.evaluate(()=>{ setTheme('sky'); setIconStyle('solid'); setFontId('kai'); }); await p.waitForTimeout(300);
  console.log('手动覆盖后:', await f.evaluate(()=>document.body.getAttribute('data-icon')+' / '+getComputedStyle(document.documentElement).getPropertyValue('--font').slice(0,18)));
  await p.screenshot({path:'shots/v3-online.png'});
  console.log('报错:', errs.length, errs.slice(0,4));
  await b.close();
})();
