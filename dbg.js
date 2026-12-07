const { chromium } = require('playwright-core');
const path=require('path');
const EXEC = path.join(process.env.HOME,'Library/Caches/ms-playwright/chromium-1148/chrome-mac/Chromium.app/Contents/MacOS/Chromium');
(async () => {
  const b = await chromium.launch({ executablePath: EXEC });
  const p = await b.newPage({ viewport:{width:390,height:844} });
  const errs=[]; p.on('pageerror',e=>errs.push(e.message));
  await p.goto(process.argv[2]); await p.waitForTimeout(800);
  console.log(JSON.stringify(await p.evaluate(()=>{
    const n=document.querySelector('.navic');
    const svg=n&&n.querySelector('svg');
    const cs=svg?getComputedStyle(svg):null;
    return {
      navicCount: document.querySelectorAll('.navic').length,
      navicHTML: n?n.innerHTML.slice(0,60):null,
      hasSvg: !!svg,
      svgW: cs?cs.width:null, svgH: cs?cs.height:null, display: cs?cs.display:null,
      btnDisplay: getComputedStyle(document.querySelector('.tabs button')).display,
      btnFlexDir: getComputedStyle(document.querySelector('.tabs button')).flexDirection,
      navicDisplay: getComputedStyle(n).display,
      ICONS: typeof ICONS, iconsLen: (window.ICONS||[]).length
    };
  }), null, 1));
  console.log('报错:', errs);
  await b.close();
})();
