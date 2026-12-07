const { chromium } = require('playwright-core');
const path = require('path');
const EXEC = path.join(process.env.HOME, 'Library/Caches/ms-playwright/chromium-1148/chrome-mac/Chromium.app/Contents/MacOS/Chromium');
(async () => {
  const b = await chromium.launch({ executablePath: EXEC });
  const c = await b.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, locale: 'zh-CN' });
  const p = await c.newPage();
  const errs = [];
  p.on('pageerror', e => errs.push('pageerror: ' + e.message));
  await p.goto(process.argv[2], { waitUntil: 'load' });
  await p.waitForTimeout(3000);
  const f = p.frames().find(x => x !== p.mainFrame()) || p;

  const info = await f.evaluate(() => {
    var out = {};
    out.books = (window.CET4_BOOKS || []).length;
    out.shorts = Object.keys(window.CET4_SHORT || {}).length;
    var crime = (window.CET4_BOOKS || []).find(function (x) { return x.id === 'crime'; });
    out.crime = crime ? (crime.zh + ' ' + crime.ch + '章 ' + crime.paras + '段 已译' + crime.tr) : '未找到';
    out.icons = Object.keys(window.ICONS || {}).length;
    out.navIcon = !!document.querySelector('.navic svg');
    out.translated = (window.CET4_BOOKS || []).filter(function (x) { return x.tr > 0; }).length;
    out.full = (window.CET4_BOOKS || []).filter(function (x) { return x.tr >= x.paras; }).length;
    return out;
  });
  console.log('书目:', info.books, '本 | 短篇:', info.shorts, '| 有译文:', info.translated, '本 | 全译:', info.full, '本');
  console.log('罪与罚:', info.crime);
  console.log('图标:', info.icons, '| 导航图标渲染:', info.navIcon);

  // 打开罪与罚阅读器验证中英对照
  await f.evaluate(function () { if (typeof openReader === 'function') openReader('crime', 1, 0); });
  await p.waitForTimeout(1500);
  const rd = await f.evaluate(function () {
    var en = document.querySelector('.rden');
    var zh = document.querySelector('.rdzh');
    return {
      en: en ? en.textContent.slice(0, 60) : '(无)',
      zh: zh ? zh.textContent.slice(0, 60) : '(无)',
      noTrans: !!document.body.textContent.includes('这一段还没有翻译')
    };
  });
  console.log('罪与罚第1章英文:', rd.en);
  console.log('罪与罚第1章中文:', rd.zh);
  console.log('报错:', errs.length, errs.slice(0, 3));
  await p.screenshot({ path: 'shots/v4-crime.png' });
  await b.close();
})();
