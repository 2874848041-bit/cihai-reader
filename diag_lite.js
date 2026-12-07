const { chromium } = require('playwright-core');
const path = require('path');
const EXEC = path.join(process.env.HOME, 'Library/Caches/ms-playwright/chromium-1148/chrome-mac/Chromium.app/Contents/MacOS/Chromium');
(async () => {
  const b = await chromium.launch({ executablePath: EXEC });
  const p = await b.newPage({ viewport: { width: 390, height: 844 } });
  const errs = [];
  p.on('pageerror', e => errs.push('页面错误: ' + e.message));
  p.on('console', m => { if (m.type() === 'error') errs.push('控制台: ' + m.text()); });
  await p.goto(process.argv[2], { waitUntil: 'load' });
  await p.waitForTimeout(1200);
  const tabs = await p.$$eval('.tabs button', els => els.map(e => ({ text: e.textContent.trim(), onclick: e.getAttribute('onclick') })));
  console.log('Tab 列表:', JSON.stringify(tabs));
  for (let i = 0; i < tabs.length; i++) {
    errs.length = 0;
    try {
      await p.locator('.tabs button').nth(i).click();
      await p.waitForTimeout(600);
      const vis = await p.evaluate(() => {
        const v = [...document.querySelectorAll('.view,[id^="v-"]')].filter(e => e.offsetParent !== null).map(e => e.id || e.className);
        return v;
      });
      console.log('点击[' + tabs[i].text + '] 可见:', vis, '| 报错:', errs);
    } catch (e) {
      console.log('点击[' + tabs[i].text + '] 失败:', e.message.split('\n')[0], '| 报错:', errs);
    }
  }
  await b.close();
})();
