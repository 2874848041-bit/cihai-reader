const { chromium } = require('playwright-core');
const path = require('path');
const EXEC = path.join(process.env.HOME, 'Library/Caches/ms-playwright/chromium-1148/chrome-mac/Chromium.app/Contents/MacOS/Chromium');
(async () => {
  const b = await chromium.launch({ executablePath: EXEC });
  const p = await b.newPage({ viewport: { width: 390, height: 844 } });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto(process.argv[2], { waitUntil: 'load' });
  await p.waitForTimeout(2000);
  const r = await p.evaluate(() => ({
    nav: [...document.querySelectorAll('.tabs button')].map(x => x.textContent.trim()),
    words: (window.WORDS || window.CET4_WORDS || []).length,
    renderOK: !!document.querySelector('#v-home') && document.querySelector('#v-home').children.length > 0,
    title: document.title
  }));
  console.log('导航:', r.nav);
  console.log('词库量:', r.words, '| 首页渲染:', r.renderOK, '| 标题:', r.title);
  console.log('报错:', errs.length, errs.slice(0, 3));
  await p.screenshot({ path: 'shots/lite.png' });
  await b.close();
})();
