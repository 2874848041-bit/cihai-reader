#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""增量加入古登堡 3078/3079/3081/3082/3083 五卷莫泊桑短篇（kind='short'，zh 留空）。

只写：
  1. data/books_en.json                        追加短篇条目（原文 json 片段原样保留）
  2. app/books.js                              CET4_BOOKS 索引 + CET4_SHORT 全文追加
  3. maupassant_scan.txt                       标题起止行号报告

不写章节文件，不动 gen/、app/index.html。
运行：python3 add_maupassant.py [--scan]   （--scan 只扫描、写报告，不改数据）
"""
import json
import os
import re
import shutil
import sys
import unicodedata

BASE = os.path.dirname(os.path.abspath(__file__))
SRC = '/tmp/gut'
DATA = os.path.join(BASE, 'data', 'books_en.json')
BOOKS_JS = os.path.join(BASE, 'app', 'books.js')
REPORT = os.path.join(BASE, 'maupassant_scan.txt')
BAK_DATA = DATA + '.bak_maupassant'
BAK_JS = BOOKS_JS + '.bak_maupassant'

MAXW = 110
MINW = 12
AUTHOR = 'Guy de Maupassant'

# 每卷：文件号 -> (目录结束标记, 目录中标题条数, 正文首个标题行号)
# 起止行号由目录标题在正文中的位置自动推断，不硬编码。
VOLS = [
    ('3078', 'VOLUME II.', 11),
    ('3079', 'VOLUME III.', 13),
    ('3081', 'VOLUME V.', 12),
    ('3082', 'VOLUME VI.', 15),
    ('3083', 'VOLUME VII.', 15),
]

# 目录标题与正文标题有出入的几篇
ALIAS = {
    'THE PARRICIDE': ['A PARRICIDE'],
    'JULIE ROMAINE': ['JULIE ROMAIN'],
}

ROMAN_LINE = re.compile(r'^\s*(?:I|II|III|IV|V|VI|VII|VIII|IX|X)\s*$')


# ------------------------------------------------------------------ 文本处理
def clean_para(t):
    t = re.sub(r'\[Illustration[^\]]*\]', ' ', t)
    t = re.sub(r'\[Pg \d+\]', ' ', t)
    t = re.sub(r'\{[^}]{0,40}\}', ' ', t)      # 图片占位
    t = t.replace('_', '')
    t = re.sub(r'\s+', ' ', t).strip()
    t = re.sub(r'\s+([,.;:!?])', r'\1', t)
    return t.strip()


def split_paras(text):
    """与 extract_books.py 完全一致的分段逻辑（MAXW=110, MINW=12）。"""
    blocks = re.split(r'\n\s*\n', text)
    paras = [clean_para(b) for b in blocks]
    paras = [p for p in paras if p]
    out = []
    for p in paras:
        if len(p.split()) <= MAXW:
            out.append(p)
            continue
        sents = re.split(r'(?<=[.!?])\s+', p)
        cur = []
        for s in sents:
            cur.append(s)
            if len(' '.join(cur).split()) >= MAXW * 0.6:
                out.append(' '.join(cur))
                cur = []
        if cur:
            out.append(' '.join(cur))
    merged = []
    for p in out:
        if merged and len(p.split()) < MINW:
            merged[-1] = merged[-1] + ' ' + p
        else:
            merged.append(p)
    return [p for p in merged if len(p.split()) >= 3]


# ------------------------------------------------------------------ 定位标题
def norm_title(s):
    s = unicodedata.normalize('NFKD', s).replace('\u2019', "'")
    return ' '.join(re.sub(r'[^A-Za-z0-9]+', ' ', s.upper()).split())


def make_id(title):
    t = title.upper().replace('\u2019', "'").replace('\u201c', '').replace('\u201d', '')
    t = t.replace("'", '')
    t = re.sub(r'^(?:THE|A|AN)\s+', '', t)
    return re.sub(r'[^A-Z0-9]+', '_', t).strip('_').lower()


def load_lines(fid):
    raw = open(os.path.join(SRC, fid + '.txt'), encoding='utf-8',
               errors='ignore').read()
    return raw.replace('\r\n', '\n').replace('\r', '\n').split('\n')


def scan_volume(fid, volmark, ntoc):
    """返回 [(bookid, 英文题名, 起行号1based, 止行号1based)] 及失败列表。"""
    lines = load_lines(fid)
    vi = next((i for i, l in enumerate(lines) if l.strip() == volmark), None)
    if vi is None:
        return [], ['%s: 找不到卷标记 %s' % (fid, volmark)]
    # 目录：卷标记之后缩进的独立全大写行
    toc = []
    for l in lines[vi + 1:]:
        if l.startswith((' ', '\t')) and l.strip():
            toc.append(l.strip())
        elif l.strip():
            break
    if len(toc) != ntoc:
        return [], ['%s: 目录条数 %d != 预期 %d' % (fid, len(toc), ntoc)]

    end = next((i for i, l in enumerate(lines) if '*** END OF' in l), len(lines))
    found, problems, prev = [], [], None
    for t in toc:
        targets = {norm_title(t)} | {norm_title(a) for a in ALIAS.get(t, [])}
        # 正文标题顶格；跳过目录里缩进的同名行
        hits = [i for i in range(vi + 2, end)
                if not lines[i][:1].isspace() and norm_title(lines[i].strip()) in targets]
        cand = [i for i in hits if prev is None or i > prev + 10]
        if not cand:
            problems.append('%s: 找不到正文标题 %r (hits=%s)' % (fid, t, hits[:5]))
            continue
        st = cand[0]
        prev = st
        bid = make_id(t)
        found.append({'id': bid, 'en': t, 'vol': fid,
                      'start': st + 1, 'end': end + 1, '_st': st, '_end': end})
    for k, item in enumerate(found):
        if k + 1 < len(found):
            item['end'] = found[k + 1]['start']
            item['_end'] = found[k + 1]['_st']
    return found, problems


def extract_story(meta):
    lines = load_lines(meta['vol'])
    body = '\n'.join(lines[meta['_st'] + 1:meta['_end']])
    # 去掉正文里的罗马数字分节标题（I / II / III ...），它们不是段落
    body = '\n'.join(l for l in body.split('\n') if not ROMAN_LINE.match(l))
    paras = split_paras(body)
    if len(paras) < 5:
        raise ValueError('段落太少(%d)' % len(paras))
    nw = sum(len(p.split()) for p in paras)
    if nw < 300:
        raise ValueError('词数太少(%d)' % nw)
    return {'id': meta['id'], 'zh': '', 'en': meta['en'], 'author': AUTHOR,
            'kind': 'short', 'paras': paras}, len(paras), nw


# ------------------------------------------------------------------ 写入
def ensure_backups():
    for src, bak in ((DATA, BAK_DATA), (BOOKS_JS, BAK_JS)):
        if not os.path.exists(bak):
            shutil.copy2(src, bak)
            print('已备份 %s -> %s' % (src, bak))


def append_books(new_books):
    s = open(DATA, encoding='utf-8').read().rstrip()
    if not s.endswith(']'):
        raise ValueError('books_en.json 结尾不认识')
    frag = ','.join(json.dumps(b, ensure_ascii=False) for b in new_books)
    open(DATA, 'w', encoding='utf-8').write(s[:-1] + ',' + frag + ']')


def append_books_js(new_books):
    s = open(BOOKS_JS, encoding='utf-8').read()
    marker = '];\nwindow.CET4_SHORT='
    i = s.find(marker)
    if i < 0:
        raise ValueError('books.js 索引标记不认识')
    idx = []
    for b in new_books:
        nw = sum(len(p.split()) for p in b['paras'])
        idx.append({'id': b['id'], 'zh': '', 'en': b['en'], 'author': b['author'],
                    'kind': 'short', 'ch': 1, 'paras': len(b['paras']),
                    'words': nw, 'tr': 0})
    frag_idx = ','.join(json.dumps(x, ensure_ascii=False) for x in idx)
    s = s[:i] + ',' + frag_idx + s[i:]
    # CET4_SHORT：在最后一个 } 之前插入新键
    j = s.rfind('};')
    if j < 0:
        raise ValueError('books.js CET4_SHORT 结尾不认识')
    frag_data = ','.join(
        '%s: %s' % (json.dumps(b['id'], ensure_ascii=False),
                    json.dumps({'paras': b['paras'], 'zh': []}, ensure_ascii=False))
        for b in new_books)
    s = s[:j] + ',' + frag_data + s[j:]
    open(BOOKS_JS, 'w', encoding='utf-8').write(s)


# ------------------------------------------------------------------ 主流程
def main():
    scan_only = '--scan' in sys.argv
    existing_books = json.load(open(DATA, encoding='utf-8'))
    existing_ids = {b['id'] for b in existing_books}

    metas, problems = [], []
    for fid, volmark, ntoc in VOLS:
        try:
            items, errs = scan_volume(fid, volmark, ntoc)
            metas.extend(items)
            problems.extend(errs)
        except Exception as e:
            problems.append('%s: 扫描失败 %r' % (fid, e))

    # 起止行号报告
    with open(REPORT, 'w', encoding='utf-8') as f:
        f.write('# 莫泊桑短篇标题起止行号（源文件行号，1-based；止行为下一篇标题行）\n')
        for m in metas:
            f.write('%s\t%-32s\t%s\t%5d-%5d\n' % (
                m['vol'], m['en'][:32], m['id'], m['start'], m['end']))
        f.write('# 跳过：\n')
        for p in problems:
            f.write(p + '\n')
    print('扫描完成：%d 篇，行号报告 -> %s' % (len(metas), REPORT))

    if scan_only:
        for m in metas:
            print('%s %-34s %5d-%5d' % (m['vol'], m['en'][:34], m['start'], m['end']))
        for p in problems:
            print('跳过:', p)
        return

    books, ok = [], []
    for m in metas:
        if m['id'] in existing_ids:
            continue
        try:
            b, npara, nw = extract_story(m)
            books.append(b)
            ok.append((m, npara, nw))
            print('%-28s %-32s %4d 段 %6d 词  行%d-%d' % (
                m['id'], m['en'][:32], npara, nw, m['start'], m['end']))
        except Exception as e:
            problems.append('%s (%s): 提取失败 %r' % (m['en'], m['id'], e))

    if not books:
        print('没有新增短篇，未改动任何文件')
        for p in problems:
            print('跳过:', p)
        return

    ensure_backups()
    append_books(books)
    append_books_js(books)

    print('\n新增 %d 篇，%d 段，%d 词' % (
        len(books), sum(x[1] for x in ok), sum(x[2] for x in ok)))
    if problems:
        print('跳过 %d 项：' % len(problems))
        for p in problems:
            print('  ', p)
    # 自检
    idx = json.loads(re.search(r'window\.CET4_BOOKS=(\[.*?\]);\nwindow\.CET4_SHORT=',
                               open(BOOKS_JS, encoding='utf-8').read(), re.S).group(1))
    sd = json.loads(re.search(r'window\.CET4_SHORT=(\{.*\});\s*$',
                              open(BOOKS_JS, encoding='utf-8').read(), re.S).group(1))
    assert all(b['id'] in sd and len(sd[b['id']]['paras']) == len(b['paras'])
               for b in books), 'CET4_SHORT 校验失败'
    print('books.js 自检通过：索引 %d 本，短篇全文 %d 篇' % (len(idx), len(sd)))


if __name__ == '__main__':
    main()
