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

  // 首页（默认 sky + line）
  await p.screenshot({path:path.join(out,'i01-home-line.png')});

  // 5 种图标样式对比（首页）
  for (const st of ['thin','bold','duo','solid']) {
    await p.evaluate(s=>{ setIconStyle(s); show('home'); }, st);
    await p.waitForTimeout(300);
    await p.screenshot({path:path.join(out,'i02-icon-'+st+'.png'), clip:{x:0,y:760,width:390,height:84}});
  }
  await p.evaluate(()=>setIconStyle(''));

  // 外观设置页：图标样式 + 字体卡片
  await p.evaluate(()=>show('set')); await p.waitForTimeout(400);
  await p.evaluate(()=>window.scrollTo(0,560)); await p.waitForTimeout(300);
  await p.screenshot({path:path.join(out,'i03-set-icon.png')});
  await p.evaluate(()=>window.scrollTo(0,1000)); await p.waitForTimeout(300);
  await p.screenshot({path:path.join(out,'i04-set-font.png')});

  // 字体切换效果
  for (const f of ['serif','kai','mono']) {
    await p.evaluate(x=>{ setFontId(x); show('home'); }, f);
    await p.waitForTimeout(300);
    await p.screenshot({path:path.join(out,'i05-font-'+f+'.png')});
  }
  await p.evaluate(()=>setFontId(''));

  // 学习页 + 阅读器图标
  await p.evaluate(()=>{ show('home'); }); await p.waitForTimeout(200);
  await p.locator('text=开始学习').first().click(); await p.waitForTimeout(500);
  await p.screenshot({path:path.join(out,'i06-study.png')});
  await p.evaluate(()=>closeStudy()); await p.waitForTimeout(300);
  await p.evaluate(()=>openReader('gift_magi',1,0)); await p.waitForTimeout(600);
  await p.screenshot({path:path.join(out,'i07-reader.png')});
  await p.evaluate(()=>closeReader()); await p.waitForTimeout(300);
  await p.evaluate(()=>show('list')); await p.waitForTimeout(400);
  await p.screenshot({path:path.join(out,'i08-list.png')});

  console.log('报错:', errs.length, errs.slice(0,5));
  await b.close();
})();
