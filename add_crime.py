#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""增量加入《罪与罚》一本书，不动现有 50 本的数据与译文。

只做：
  1. data/books_en.json 追加 crime 条目
  2. app/books.js 索引数组追加 crime
  3. app/chapters/crime_<n>.js 写章节（zh 留空，等翻译）
"""
import json
import os
import re

BASE = os.path.dirname(os.path.abspath(__file__))
SRC = '/tmp/gut/2554.txt'
DATA = os.path.join(BASE, 'data', 'books_en.json')
BOOKS_JS = os.path.join(BASE, 'app', 'books.js')
CHDIR = os.path.join(BASE, 'app', 'chapters')

BID = 'crime'
ZH = '罪与罚'
EN = 'Crime and Punishment'
AUTHOR = 'Fyodor Dostoevsky'

MAXW = 110
MINW = 12


def clean_para(t):
    t = re.sub(r'\[Illustration[^\]]*\]', ' ', t)
    t = re.sub(r'\[Pg \d+\]', ' ', t)
    t = re.sub(r'\{[^}]{0,40}\}', ' ', t)
    t = t.replace('_', '')
    t = re.sub(r'\s+', ' ', t).strip()
    t = re.sub(r'\s+([,.;:!?])', r'\1', t)
    return t.strip()


def split_paras(text):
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


def main():
    books = json.load(open(DATA, encoding='utf-8'))
    if any(b['id'] == BID for b in books):
        print('罪与罚已在书目中，跳过')
        return

    raw = open(SRC, encoding='utf-8', errors='ignore').read().replace('\r\n', '\n').replace('\r', '\n')
    m = re.search(r'\*\*\*\s*START OF (?:THE|THIS) PROJECT GUTENBERG EBOOK[^\n]*\n', raw)
    if m:
        raw = raw[m.end():]
    m = re.search(r'\*\*\*\s*END OF (?:THE|THIS) PROJECT GUTENBERG EBOOK', raw)
    if m:
        raw = raw[:m.start()]
    lines = raw.split('\n')

    # 正文从第一个 PART I 开始（目录里的PART在前面）
    part_idx = [i for i, l in enumerate(lines) if re.match(r'^\s*PART [IVXLCDM]+\s*$', l.strip())]
    start = part_idx[-6] if len(part_idx) >= 6 else part_idx[0]
    # 取正文中第一个 PART：找间隔大的跳变
    s = part_idx[0]
    for k in range(1, len(part_idx)):
        if part_idx[k] - part_idx[k - 1] > 500:
            s = part_idx[k - 1]
            break
    else:
        s = part_idx[0]

    marks = []
    for i in range(s, len(lines)):
        t = lines[i].strip()
        if re.match(r'^\s*(PART [IVXLCDM]+|CHAPTER [IVXLCDM]+|EPILOGUE)\s*$', t, re.I):
            marks.append((i, t))
    if len(marks) < 10:
        raise SystemExit('章节标记太少：%d' % len(marks))

    chapters = []
    cur_part = 'PART I'
    for k, (idx, head) in enumerate(marks):
        end = marks[k + 1][0] if k + 1 < len(marks) else len(lines)
        if re.match(r'^PART', head, re.I):
            cur_part = head
            continue
        body = lines[idx + 1:end]
        paras = split_paras('\n'.join(body))
        if len(paras) < 2:
            continue
        title = '%s · %s' % (cur_part, head)
        chapters.append({'t': title, 'paras': paras})

    if not chapters:
        raise SystemExit('没解析出章节')
    print('罪与罚：%d 章，%d 段，%d 词' % (
        len(chapters), sum(len(c['paras']) for c in chapters),
        sum(len(p.split()) for c in chapters for p in c['paras'])))

    entry = {
        'id': BID, 'zh': ZH, 'en': EN, 'author': AUTHOR, 'kind': 'novel',
        'chapters': chapters,
    }
    books.append(entry)
    with open(DATA, 'w', encoding='utf-8') as f:
        json.dump(books, f, ensure_ascii=False)

    # 索引条目
    idx = {'id': BID, 'zh': ZH, 'en': EN, 'author': AUTHOR, 'kind': 'novel',
           'ch': len(chapters),
           'paras': sum(len(c['paras']) for c in chapters),
           'words': sum(len(p.split()) for c in chapters for p in c['paras']),
           'tr': 0, 'titles': [c['t'] for c in chapters]}
    s = open(BOOKS_JS, encoding='utf-8').read()
    marker = '];\nwindow.CET4_SHORT='
    i = s.find(marker)
    if i < 0:
        raise SystemExit('books.js 格式不认识')
    s = s[:i] + ',' + json.dumps(idx, ensure_ascii=False) + marker
    open(BOOKS_JS, 'w', encoding='utf-8').write(s)

    for n, c in enumerate(chapters, 1):
        out = os.path.join(CHDIR, '%s_%d.js' % (BID, n))
        with open(out, 'w', encoding='utf-8') as f:
            f.write('window.__CH&&window.__CH(%s,%d,%s);\n' % (
                json.dumps(BID, ensure_ascii=False), n,
                json.dumps({'t': c['t'], 'paras': c['paras'], 'zh': []},
                           ensure_ascii=False)))

    print('已增量写入 data/books_en.json、app/books.js、app/chapters/crime_*.js')


if __name__ == '__main__':
    main()
