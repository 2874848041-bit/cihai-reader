const { chromium } = require('playwright-core');
const path=require('path'), fs=require('fs');
const EXEC = path.join(process.env.HOME,'Library/Caches/ms-playwright/chromium-1148/chrome-mac/Chromium.app/Contents/MacOS/Chromium');
const out=path.join(__dirname,'shots'); fs.mkdirSync(out,{recursive:true});
(async () => {
  const b = await chromium.launch({ executablePath: EXEC });
  const c = await b.newContext({ viewport:{width:390,height:844}, deviceScaleFactor:2, isMobile:true, hasTouch:true, locale:'zh-CN' });
  const p = await c.newPage();
  const errs=[]; p.on('pageerror',e=>errs.push('pageerror: '+e.message)); p.on('console',m=>{if(m.type()==='error')errs.push('console: '+m.text())});
  await p.goto(process.argv[2]); await p.waitForTimeout(800);

  // 直接打开麦琪的礼物
  await p.evaluate(()=>openReader('gift_magi',1,0));
  await p.waitForTimeout(600);
  await p.screenshot({path:path.join(out,'t01-magi-p1.png')});
  console.log('第1段中文:', await p.evaluate(()=>document.querySelector('#reader .rdzh').textContent.slice(0,40)));

  // 翻到第2段、第3段
  await p.locator('#reader button:has-text("下一段")').click(); await p.waitForTimeout(400);
  await p.screenshot({path:path.join(out,'t02-magi-p2.png')});
  await p.locator('#reader button:has-text("下一段")').click(); await p.waitForTimeout(400);
  console.log('第3段中文:', await p.evaluate(()=>document.querySelector('#reader .rdzh').textContent.slice(0,40)));

  // 隐藏翻译
  await p.locator('#reader button:has-text("隐藏翻译")').last().click(); await p.waitForTimeout(400);
  await p.screenshot({path:path.join(out,'t03-magi-notr.png')});
  console.log('隐藏后 rdzh 存在:', await p.evaluate(()=>!!document.querySelector('#reader .rdzh')));
  await p.locator('#reader button:has-text("显示翻译")').last().click(); await p.waitForTimeout(400);

  // 跳到未读
  await p.locator('#reader button:has-text("跳到未读")').click(); await p.waitForTimeout(400);
  console.log('跳到未读后段号:', await p.evaluate(()=>document.querySelector('#reader .prog').textContent));

  // 记录是否保存
  const rec = await p.evaluate(()=>JSON.stringify(S.rd['gift_magi']));
  console.log('阅读记录:', rec.slice(0,120));

  await p.locator('#reader .x').click(); await p.waitForTimeout(400);

  // 打开一篇没翻译的
  await p.evaluate(()=>openReader('last_leaf',1,0));
  await p.waitForTimeout(600);
  await p.screenshot({path:path.join(out,'t04-notr-yet.png')});
  console.log('未翻译篇提示:', await p.evaluate(()=>{const e=document.querySelector('#reader .rdzh');return e?e.textContent:'(无)';}));

  console.log('报错:', errs.length, errs.slice(0,5));
  await b.close();
})();
