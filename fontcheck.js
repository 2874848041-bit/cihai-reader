const { chromium } = require('playwright-core');
const path=require('path');
const EXEC = path.join(process.env.HOME,'Library/Caches/ms-playwright/chromium-1148/chrome-mac/Chromium.app/Contents/MacOS/Chromium');
(async () => {
  const b = await chromium.launch({ executablePath: EXEC });
  const p = await b.newPage({ viewport:{width:390,height:844} });
  await p.goto(process.argv[2]); await p.waitForTimeout(700);
  const r = await p.evaluate(()=>FONTS.map(f=>{
    const c=document.createElement('canvas').getContext('2d');
    c.font='40px ' + f[3];
    const a=c.measureText('字Aa国').width;
    c.font='40px monospace';
    const base=c.measureText('字Aa国').width;
    return f[0]+' 宽度='+a.toFixed(1)+' 与等宽差='+(a-base).toFixed(1);
  }));
  console.log(r.join('\n'));
  await b.close();
})();
