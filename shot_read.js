const { chromium } = require('playwright-core');
const path = require('path'); const fs=require('fs');
const EXEC = path.join(process.env.HOME,'Library/Caches/ms-playwright/chromium-1148/chrome-mac/Chromium.app/Contents/MacOS/Chromium');
const out=path.join(__dirname,'shots'); fs.mkdirSync(out,{recursive:true});
(async () => {
  const b = await chromium.launch({ executablePath: EXEC });
  const c = await b.newContext({ viewport:{width:390,height:844}, deviceScaleFactor:2, isMobile:true, hasTouch:true, locale:'zh-CN' });
  const p = await c.newPage();
  const errs=[]; p.on('pageerror',e=>errs.push('pageerror: '+e.message)); p.on('console',m=>{if(m.type()==='error')errs.push('console: '+m.text())});
  await p.goto(process.argv[2]); await p.waitForTimeout(800);
  await p.locator('nav.tabs button[data-v="read"]').click(); await p.waitForTimeout(400);
  await p.screenshot({path:path.join(out,'r01-shelf-empty.png')});
  await p.locator('text=书库').first().click(); await p.waitForTimeout(400);
  await p.screenshot({path:path.join(out,'r02-lib.png')});
  // 加入一本短篇
  await p.locator('button:has-text("加入书架")').first().click(); await p.waitForTimeout(400);
  await p.locator('text=我的书架').first().click(); await p.waitForTimeout(400);
  await p.screenshot({path:path.join(out,'r03-shelf.png')});
  // 打开第一本
  await p.locator('#v-read .li .m').first().click(); await p.waitForTimeout(700);
  await p.screenshot({path:path.join(out,'r04-reader.png')});
  await p.locator('text=下一段').first().click(); await p.waitForTimeout(500);
  await p.screenshot({path:path.join(out,'r05-reader-p2.png')});
  const info = await p.evaluate(()=>({
    books:(window.CET4_BOOKS||[]).length,
    shelf:Object.keys(S.shelf.books),
    rd:S.rd, RD:RD&&{id:RD.id,ch:RD.ch,p:RD.p,total:RD.total}
  }));
  console.log(JSON.stringify(info));
  console.log('报错:', errs.length, errs.slice(0,6));
  await b.close();
})();
