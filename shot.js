// 用真实 Chromium 渲染 App：移动端视口截图 + 控制台报错检查 + 自动答对走完整个考核流程
const { chromium } = require('playwright-core');
const path = require('path');
const fs = require('fs');

const EXEC = path.join(
  process.env.HOME,
  'Library/Caches/ms-playwright/chromium-1148/chrome-mac/Chromium.app/Contents/MacOS/Chromium'
);
const target = process.argv[2];
const outDir = path.join(__dirname, 'shots');
fs.mkdirSync(outDir, { recursive: true });
const shot = (page, name) => page.screenshot({ path: path.join(outDir, name + '.png') });

// 读出当前题目的正确答案并作答
async function answerCorrectly(page) {
  const q = await page.evaluate(() => (window.SS && window.SS.quiz) ? window.SS.quiz[window.SS.qi] : null);
  if (!q) return null;
  if (q.type === 'spell') {
    await page.locator('#spellIn').fill(q.ans);
    await page.locator('#study button.btn', { hasText: '提交' }).first().click();
  } else {
    await page.locator('#study .opt[data-id="' + q.ans + '"]').first().click();
  }
  return q.type;
}

(async () => {
  const browser = await chromium.launch({ executablePath: EXEC });
  const ctx = await browser.newContext({
    viewport: { width: 390, height: 844 },
    deviceScaleFactor: 2,
    isMobile: true,
    hasTouch: true,
    locale: 'zh-CN'
  });
  const page = await ctx.newPage();
  const errs = [];
  page.on('console', m => { if (m.type() === 'error') errs.push('console: ' + m.text()); });
  page.on('pageerror', e => errs.push('pageerror: ' + e.message));

  await page.goto(target);
  await page.waitForTimeout(700);
  await shot(page, '01-home');

  await page.locator('text=开始学习').first().click();
  await page.waitForTimeout(400);
  await shot(page, '02-study');
  await page.locator('text=记住了').first().click();
  await page.waitForTimeout(400);
  await shot(page, '03-quiz-1');

  const types = [];
  for (let n = 2; n <= 4; n++) {
    const t = await answerCorrectly(page);
    types.push(t);
    await page.waitForTimeout(900);
    await shot(page, '0' + (n + 2) + '-quiz-' + n);
  }
  // 答完第 4 题 → 回到卡片页（下一个词）
  await answerCorrectly(page);
  await page.waitForTimeout(900);
  await shot(page, '07-next-word');

  // 关闭浮层，看各 Tab
  const closeBtn = page.locator('#study .x').first();
  if (await closeBtn.count()) { await closeBtn.click(); await page.waitForTimeout(300); }

  for (const [name, v] of [['08-list', 'list'], ['09-stat', 'stat'], ['10-set', 'set']]) {
    await page.locator('nav.tabs button[data-v="' + v + '"]').click();
    await page.waitForTimeout(500);
    await shot(page, name);
  }

  await page.locator('nav.tabs button[data-v="list"]').click();
  await page.waitForTimeout(300);
  await page.evaluate(() => window.scrollTo(0, 800));
  await page.waitForTimeout(300);
  await shot(page, '11-list-scrolled');

  const info = await page.evaluate(() => ({
    words: (window.CET4_WORDS || []).length,
    sents: Object.keys(window.CET4_SENTS || {}).length,
    tts: typeof speechSynthesis !== 'undefined',
    scrollW: document.documentElement.scrollWidth,
    clientW: document.documentElement.clientWidth
  }));
  console.log('考核题型顺序:', types.join(' → '));
  console.log('页面数据:', JSON.stringify(info));
  console.log('横向溢出:', info.scrollW > info.clientW ? '有 ❌' : '无 ✅');
  console.log('控制台报错数:', errs.length);
  errs.slice(0, 10).forEach(e => console.log('  ' + e));
  await browser.close();
})();
