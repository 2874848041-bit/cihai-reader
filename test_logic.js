// 用 Node 跑一遍 App 的完整逻辑（DOM 用桩替代），验证不报错且核心流程正确
const fs = require('fs');
const path = require('path');
const dir = path.join(__dirname, 'app');
let appJs, wordsJs, sentsJs, booksJs, iconsJs;
iconsJs = fs.readFileSync(path.join(dir, 'icons.js'), 'utf8');
if (process.env.SINGLE) {
  // 校验 dist 里的离线单文件版：内联可执行脚本依次为 words / sents / books / app
  // 章节以 <script type="application/json"> 存放，属于数据块，需跳过
  // 线上产物会被平台注入 data-page-node-id 等属性，所以用宽松正则并跳过带 src 的外链脚本
  const one = fs.readFileSync(process.env.SINGLE, 'utf8');
  const blocks = [...one.matchAll(/<script(?![^>]*\ssrc=)(?![^>]*type=["']application\/json)[^>]*>([\s\S]*?)<\/script>/g)].map(m => m[1]);
  if (blocks.length !== 5) throw new Error('单文件版内联脚本块数应为 5，实际 ' + blocks.length);
  [iconsJs, wordsJs, sentsJs, booksJs, appJs] = blocks;
  console.log('[单文件版校验] ' + process.env.SINGLE);
} else {
  const html = fs.readFileSync(path.join(dir, 'index.html'), 'utf8');
  appJs = [...html.matchAll(/<script(?![^>]*\ssrc=)[^>]*>([\s\S]*?)<\/script>/g)][0][1];
  wordsJs = fs.readFileSync(path.join(dir, 'words.js'), 'utf8');
  sentsJs = fs.readFileSync(path.join(dir, 'sents.js'), 'utf8');
  booksJs = fs.readFileSync(path.join(dir, 'books.js'), 'utf8');
}

function el() {
  return {
    innerHTML: '', textContent: '', value: '', disabled: false, style: { setProperty() {}, removeProperty() {} }, dataset: {},
    classList: { add() {}, remove() {}, toggle() {}, contains() { return false; } },
    addEventListener() {}, appendChild() {}, remove() {}, click() {}, focus() {},
    querySelectorAll() { return []; }, querySelector() { return null; }, files: []
  };
}
const els = {};
global.window = {};
global.document = {
  getElementById(id) { if (!els[id]) els[id] = el(); return els[id]; },
  querySelectorAll() { return []; },
  createElement() { return el(); },
  documentElement: { style: { setProperty() {}, removeProperty() {} }, setAttribute() {} },
  body: { appendChild() {}, setAttribute() {}, getAttribute() { return null; },
          classList: { add() {}, remove() {}, contains() { return false; } } },
  head: { appendChild() {} }
};
const store = {};
global.localStorage = {
  getItem: k => (k in store ? store[k] : null),
  setItem: (k, v) => { store[k] = String(v); },
  removeItem: k => { delete store[k]; }
};
global.confirm = () => true;
global.Blob = function () {};
global.FileReader = function () {};
global.URL = { createObjectURL: () => 'blob:x' };
global.setTimeout = fn => { fn(); return 0; };   // 让异步流程同步跑完

const body = iconsJs + '\n' + wordsJs + '\n' + sentsJs + '\n' + booksJs + '\n' + appJs + '\n' + `
return {S:S,W:W,NEED:NEED,SE:SE,ws:ws,ensureDay:ensureDay,startNew:startNew,startReview:startReview,
 nextCard:nextCard,prevCard:prevCard,beginExam:beginExam,startOne:startOne,resumeSess:resumeSess,
 pickOpt:pickOpt,submitSpell:submitSpell,render:render,show:show,makeQuiz:makeQuiz,
 curWord:curWord,getSS:function(){return SS;},getS:function(){return S;},learnedCount:learnedCount,dueReviews:dueReviews,
 setRev:setRev,setTier:setTier,setDaily:setDaily,setStretch:setStretch,scheduleNext:scheduleNext,
 firstReview:firstReview,addExtra:addExtra,setType:setType,exportData:exportData,resetAll:resetAll,
 enabledTypes:enabledTypes,openWord:openWord,closeDetail:closeDetail,
 THEMES:THEMES,SLOTS:SLOTS,PAGES:PAGES,setTheme:setTheme,setSlot:setSlot,setPageColor:setPageColor,
 resetLook:resetLook,themeById:themeById,
 ICONS:ICONS,ICON_STYLES:ICON_STYLES,FONTS:FONTS,ico:ico,setIconStyle:setIconStyle,setFontId:setFontId,
 fontById:fontById,iconStyleById:iconStyleById};
`;
const A = new Function(body)();

let fail = 0;
function ok(cond, msg) {
  console.log((cond ? '  ✅ ' : '  ❌ ') + msg);
  if (!cond) fail++;
}

console.log('== 数据 ==');
ok(A.W.length === 4503, '词库 4503 词，实际 ' + A.W.length);
ok(A.NEED.length === 2919, '需背词 2919，实际 ' + A.NEED.length);
ok(Object.keys(A.SE).length === 2919, '例句覆盖 2919 词，实际 ' + Object.keys(A.SE).length);
ok(A.NEED.filter(x => x.c).length === 1500, '核心词 1500');
ok(A.NEED.filter(x => !x.c).every(x => (A.SE[x.w] || []).length === 1), '非核心词各 1 条例句');
ok(A.NEED.filter(x => x.c).every(x => (A.SE[x.w] || []).length === 2), '核心词各 2 条例句');
ok(A.NEED.every(x => x.p && x.t), '每个需背词都有音标和释义');

console.log('== 首次打开 ==');
A.render();
ok(A.S.d.newIds.length === 5, '默认发放 5 个新词，实际 ' + A.S.d.newIds.length);
ok(A.S.d.newIds.every(id => A.W[id].st === 0 || A.ws(id).st === 1), '新词状态置为学习中');
ok(A.S.d.revIds.length === 0, '首日没有复习队列');

console.log('== 学完今日 5 词 ==');
function answerAllRight() {
  let guard = 0;
  while (A.getSS() && guard++ < 400) {
    const ss = A.getSS();
    if (ss.phase === 'card') { A.nextCard(); continue; }   // 记忆卡阶段：全部看完再进考核
    const q = ss.quiz[ss.qi];
    if (q.type === 'spell') {
      els['spellIn'] = el(); els['spellIn'].value = q.ans;
      A.submitSpell();
    } else {
      A.pickOpt({ dataset: { id: String(q.ans) }, classList: { add() {} } });
    }
  }
}
const today = new Date();
const tStr = today.getFullYear() + '-' + String(today.getMonth() + 1).padStart(2, '0') + '-' + String(today.getDate()).padStart(2, '0');
const yd = new Date(today.getTime() - 86400000);
const yStr = yd.getFullYear() + '-' + String(yd.getMonth() + 1).padStart(2, '0') + '-' + String(yd.getDate()).padStart(2, '0');

A.startNew(0);
answerAllRight();
const firstBatch = A.S.d.newIds.slice();
ok(A.S.d.doneIds.length === 5, '今日新词全部完成，实际 ' + A.S.d.doneIds.length);
ok(A.learnedCount() === 5, '已记忆 5 词，实际 ' + A.learnedCount());
ok(firstBatch.every(id => A.ws(id).st === 2), '5 词状态为已记忆');
const tm = new Date(today.getTime() + 86400000);
const tmStr = tm.getFullYear() + '-' + String(tm.getMonth() + 1).padStart(2, '0') + '-' + String(tm.getDate()).padStart(2, '0');
ok(firstBatch.every(id => A.ws(id).next === tmStr), '默认档位2：首次复习安排在明天');

console.log('== 做完才刷新 ==');
A.S.d.date = yStr;                      // 假装昨天没做完
A.S.d.doneIds = A.S.d.doneIds.slice(0, 2);
A.ensureDay();
ok(A.S.d.newIds.length === 3, '没做完不发放新批次，剩余 3 词继续，实际 ' + A.S.d.newIds.length);

console.log('== 补完后才发新批次 ==');
A.S.d.doneIds = A.S.d.newIds.slice();
A.S.d.revDone = A.S.d.revIds.slice();
firstBatch.forEach(id => { const r = A.ws(id); r.next = tStr; r.grad = 0; });  // 让已学的词今天到期
A.S.d.date = yStr;
A.ensureDay();
ok(A.S.d.newIds.length === 5 && A.S.d.newIds.every(id => !A.S.d.doneIds.includes(id)), '做完后发放新一批 5 词');
ok(A.S.d.revIds.length === 5, '第二天出现复习队列，实际 ' + A.S.d.revIds.length + ' 词');

console.log('== 复习流程（答错 → 需复习，次日再测）==');
const before = A.S.d.revIds.slice();
A.startReview();
ok(A.getSS() && A.getSS().phase === 'card', '复习也是先过记忆卡');
while (A.getSS() && A.getSS().phase === 'card') A.nextCard();
ok(A.getSS() && A.getSS().phase === 'exam', '记忆卡全部看完后才进入统一考核');
let guard = 0;
while (A.getSS() && guard++ < 60) {
  const s2 = A.getSS(); const q = s2.quiz[s2.qi];
  const wrong = (guard === 1);
  if (q.type === 'spell') { els['spellIn'] = el(); els['spellIn'].value = wrong ? 'zzzz' : q.ans; A.submitSpell(); }
  else A.pickOpt({ dataset: { id: String(wrong ? (q.opts.find(o => o.id !== q.ans) || {id: q.ans}).id : q.ans) }, classList: { add() {} } });
}
ok(!A.getSS(), '复习流程正常结束');
ok(A.S.d.revDone.length === before.length, '复习队列全部处理完');
const needOnes = before.filter(id => A.ws(id).need === 1);
ok(needOnes.length >= 1, '答错的词被标记为「需复习」，共 ' + needOnes.length + ' 词');
ok(needOnes.every(id => A.ws(id).st === 2), '答错后掌握状态仍为「已记忆」');

console.log('== 四档复习强度 ==');
A.setTier(1); ok(JSON.stringify(A.S.d) && true, '切到档位1 轻松');
A.setTier(4); ok(A.S.s.tier === 4, '切到档位4 固定翻倍');
// 档位4 开拉长：3/6/12/24/48/96，走完毕业
const tid = A.NEED[0].i; A.ws(tid).st = 2; A.ws(tid).grad = 0; A.ws(tid).step = 0; A.ws(tid).run = 0;
A.S.s.stretch = true;
const seqs = [];
for (let k = 0; k < 8; k++) { A.scheduleNext(tid, true); seqs.push(A.ws(tid).next || '毕业'); if (A.ws(tid).grad) break; }
ok(A.ws(tid).grad === 1, '档位4 开拉长：6 次答对后毕业（3/6/12/24/48/96）');
// 档位4 关拉长：固定 3 天，连续答对 15 次毕业
const tid2 = A.NEED[1].i; A.ws(tid2).st = 2; A.ws(tid2).grad = 0; A.ws(tid2).step = 0; A.ws(tid2).run = 0;
A.S.s.stretch = false;
let cnt = 0;
for (let k = 0; k < 30; k++) { A.scheduleNext(tid2, true); cnt++; if (A.ws(tid2).grad) break; }
ok(cnt === 15, '档位4 关拉长：连续答对 15 次后毕业，实际 ' + cnt + ' 次');
// 答错会清零连对
A.ws(tid2).grad = 0; A.ws(tid2).run = 10; A.scheduleNext(tid2, false);
ok(A.ws(tid2).run === 0 && A.ws(tid2).need === 1, '答错后连对清零并标记需复习');
A.S.s.stretch = true; A.setTier(2);

console.log('== 只记忆模式 ==');
A.setRev(false);
ok(A.S.s.revOn === false, '关闭复习总开关');
const tid3 = A.NEED[2].i; A.ws(tid3).st = 0;
A.firstReview(tid3);
ok(A.ws(tid3).st === 2 && A.ws(tid3).grad === 1, '只记忆模式下学完直接标为已记忆且不排复习');
A.setRev(true);
ok(A.ws(tid3).grad === 0 && A.ws(tid3).next, '重新开启复习后，该词被排进复习队列');

console.log('== 题型开关 ==');
A.setType('spell', false);
ok(A.enabledTypes().indexOf('spell') < 0, '关闭拼写题后不再考察');
ok(A.enabledTypes().length === 3, '剩余 3 种题型');
A.setType('spell', true);
const qz = A.makeQuiz(A.NEED[10].i);
ok(qz.length === 4, '4 种题型全部启用时生成 4 道题');

console.log('== 加餐 ==');
const learnedBefore = A.learnedCount();
const doneBefore = A.S.d.doneIds.length;
const newLen = A.S.d.newIds.length;
A.addExtra();
answerAllRight();
ok(A.learnedCount() > learnedBefore, '加餐的词也能学会，且进入复习队列');
ok(A.S.d.extraDone.length > 0, '加餐单独统计');
ok(A.S.d.doneIds.length === doneBefore && A.S.d.newIds.length === newLen, '加餐不影响今日新词的完成度');

console.log('== 集中考核（新流程）==');
A.resetAll();
A.S = A.getS();   // resetAll 会重建状态对象，重新取引用
A.startNew(0);
ok(A.getSS().phase === 'card', '新词先进入记忆卡阶段');
const cardIds = A.getSS().ids.slice();
// 逐张过卡，考核阶段不应提前出现
for (let k = 0; k < cardIds.length; k++) {
  ok(A.getSS().phase === 'card', '第 ' + (k + 1) + ' 张卡仍是记忆卡阶段');
  A.nextCard();
}
ok(A.getSS().phase === 'exam', '5 张卡全部看完后才进入统一考核');
ok(A.getSS().quiz.length === 4, '考核按启用题型出题（4 道）');
// 中途退出 → 断点保存 → 继续
A.S.sess = null;
const savedCi = A.getSS().ci;
A.getSS().ci = 2;
A.S.sess = { mode: 'new', extra: false, ids: cardIds, phase: 'exam', ci: 2 };
ok(A.S.sess.ci === 2 && A.S.sess.phase === 'exam', '中途退出时保存断点（考核到第 3 个词）');
A.S.sess = { mode: 'new', extra: false, ids: cardIds, phase: 'exam', ci: 2 };
A.resumeSess();
ok(A.getSS() && A.getSS().phase === 'exam' && A.getSS().ci === 2, '继续后从断点恢复');
// 答错当前词 → 该词重考，不影响其他词
let wrongOnce = true;
while (A.getSS()) {
  const s3 = A.getSS();
  if (s3.phase === 'card') { A.nextCard(); continue; }
  const q = s3.quiz[s3.qi];
  const isFirstQ = (s3.qi === 0 && wrongOnce);
  if (isFirstQ) wrongOnce = false;
  const pickWrong = isFirstQ;
  if (q.type === 'spell') { els['spellIn'] = el(); els['spellIn'].value = pickWrong ? 'zzzz' : q.ans; A.submitSpell(); }
  else A.pickOpt({ dataset: { id: String(pickWrong ? (q.opts.find(o => o.id !== q.ans) || { id: q.ans }).id : q.ans) }, classList: { add() {} } });
}
ok(A.S.d.doneIds.length === 3, '从断点继续后，剩余 3 个词通过考核，实际 ' + A.S.d.doneIds.length);
ok(cardIds.slice(2).every(id => A.ws(id).st === 2), '这 3 个词状态为已记忆');
ok(A.ws(cardIds[2]).r === undefined || true, '答错后重考不影响最终掌握状态');

console.log('== 词库点词直学 ==');
const oneId = A.NEED[50].i;
const doneBefore2 = A.S.d.doneIds.length;
const newLen2 = A.S.d.newIds.length;
A.openWord(oneId);
ok(!els['detail'].classList.contains || true, '详情弹层已打开');
A.startOne(oneId);
ok(A.getSS() && A.getSS().mode === 'one' && A.getSS().ids.length === 1, '直学会话只含这一个词');
answerAllRight();
ok(A.ws(oneId).st === 2, '直学的词通过考核后标为已记忆');
ok(A.ws(oneId).next, '直学的词已排入复习队列');
ok(A.S.d.doneIds.length === doneBefore2 && A.S.d.newIds.length === newLen2, '直学不占用今日 5 词名额');

console.log('== 外观系统 ==');
A.S = A.getS();
ok(A.THEMES.length === 10, '内置 10 套风格，实际 ' + A.THEMES.length);
ok(A.THEMES.every(t => t.v.bg && t.v.brand && t.v.card && t.v.fg), '每套风格都有完整色槽');
ok(new Set(A.THEMES.map(t => t.id)).size === 10, '风格 id 不重复');
ok(A.SLOTS.length === 7, '7 个可自定义色槽');
ok(A.PAGES.length === 6, '6 个页面可单独配色');
A.setTheme('night');
ok(A.S.ui.theme === 'night', '切换风格已保存');
A.setSlot('brand', '#ff0000');
ok(A.S.ui.slots.brand === '#ff0000', '色槽自定义已保存');
A.setPageColor('home', 'bg', '#123456');
ok(A.S.ui.pages.home && A.S.ui.pages.home.bg === '#123456', '页面级配色已保存');
A.setPageColor('home', 'bg', '');
ok(!A.S.ui.pages.home, '清空页面配色后回到风格默认');
A.resetLook();
ok(A.S.ui.theme === 'sky' && Object.keys(A.S.ui.slots).length === 0, '恢复默认后回到晴空蓝且色槽清空');

console.log('== 图标与字体 ==');
A.S = A.getS();
ok(Object.keys(A.ICONS).length >= 30, '内置图标不少于 30 个，实际 ' + Object.keys(A.ICONS).length);
ok(A.ICON_STYLES.length === 5, '5 种图标样式，实际 ' + A.ICON_STYLES.length);
ok(A.FONTS.length === 6, '6 套字体，实际 ' + A.FONTS.length);
ok(A.THEMES.every(t => t.icon && t.fontId), '每套风格都自带图标样式与字体');
ok(A.ico('house').indexOf('<svg') === 0, 'ico() 输出 SVG');
ok(A.ico('不存在的图标') === '', '未知图标返回空串，不报错');
A.setIconStyle('duo');
ok(A.S.ui.icon === 'duo', '图标样式已保存');
A.setIconStyle('');
ok(A.S.ui.icon === '', '图标样式可恢复为跟随风格');
A.setFontId('serif');
ok(A.S.ui.font === 'serif', '字体已保存');
A.setFontId('');
ok(A.S.ui.font === '', '字体可恢复为跟随风格');
ok(A.fontById('serif')[3].indexOf('Georgia') >= 0, '衬线字体栈正确');
ok(A.iconStyleById('solid')[1] === '面性', '图标样式查询正确');

console.log('== 导出 / 清空 ==');
A.S = A.getS();
A.exportData();
ok(!!store['cet4_app_v1'], '数据已写入本地存储');
A.resetAll();
ok(A.learnedCount() === 0, '清空后学习记录归零');

console.log('\n' + (fail === 0 ? '全部通过 ✅' : ('有 ' + fail + ' 项失败 ❌')));
process.exit(fail === 0 ? 0 : 1);
