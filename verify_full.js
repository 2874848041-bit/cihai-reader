const { chromium } = require('playwright-core');
const path = require('path');
const EXEC = path.join(process.env.HOME, 'Library/Caches/ms-playwright/chromium-1148/chrome-mac/Chromium.app/Contents/MacOS/Chromium');
(async () => {
  const b = await chromium.launch({ executablePath: EXEC });
  const p = await b.newPage({ viewport: { width: 390, height: 844 } });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto(process.argv[2], { waitUntil: 'load' });
  await p.waitForTimeout(1500);
  const r = await p.evaluate(() => ({
    title: document.title,
    tabs: [...document.querySelectorAll('.tabs button')].map(x => x.textContent.trim()),
    books: (window.CET4_BOOKS || []).length,
    short: Object.keys(window.CET4_SHORT || {}).length
  }));
  console.log('标题:', r.title, '| Tab:', r.tabs.join('/'), '| 书目:', r.books, '| 短篇:', r.short);
  for (const v of ['list','read','stat','set']) {
    errs.length = 0;
    await p.evaluate(v => show(v), v).catch(e => errs.push(e.message));
    await p.waitForTimeout(300);
    console.log('show('+v+') 报错:', errs.length ? errs : '无');
  }
  console.log('页面错误总数:', errs.length);
  await b.close();
})();
